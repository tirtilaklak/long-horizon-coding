"""macOS arm64 reproduction of the narrow, offline pycparser experiment."""
import argparse
import json
import os
import platform
from pathlib import Path
import resource
import subprocess
import tarfile
import tempfile
import time
import uuid
import zipfile

from stream import sha, compact, HERE
from snapshots import CASES, read_cases, stage, verify

VERSION='wasmtime-v52.0.1-aarch64-macos'
PY_ARCHIVE='5c16423350e8ea3fc91d197ba17a3bff79e3ff17e4378c8e47f8f69be277ae09'
WASM='2b7e7e868a882c0ab926ff1c08ac0928c1185764267a56076588e6bdbac7c091'
ENGINE='15e9eb1cb99c0bda1cf8dae1460600ce768851fb2edb2177ef2d9bff7816311d'
HOST_ARCHIVE='3b4db97627b6f58737f9fda994a861a49a38044382eaf357625233361fa57ef3'
PROFILE='(version 1) (allow default) (deny network*) (deny file-write*) (deny process-fork) (allow file-write* (subpath {scratch}))'
OPTIONS=['run','-C','cache=n',
         '-W','timeout=15s,fuel=30000000000,max-memory-size=201326592',
         '-S','inherit-network=n,tcp=n,udp=n,allow-ip-name-lookup=n,inherit-stdin=n,inherit-env=n',
         '--env','PYTHONHOME=/usr/local','--env','PYTHONHASHSEED=7']
PROBE = """
import os,sys
assert sys.platform=='wasi' and sys.version_info[:3]==(3,15,3)
assert set(os.environ)=={'PYTHONHOME','PYTHONHASHSEED'}
os.chdir('/scratch')
with open('write-test','x') as f: f.write('ok')
assert os.listdir('/scratch')==['write-test']
for f,mode in [('/work/x','x'),('/work/../outside','r'),(sys.argv[1],'r')]:
    try: open(f,mode)
    except OSError: pass
    else: raise AssertionError('unexpected access')
try:
    import socket
    socket.socket()
except (ImportError,OSError): pass
else: raise AssertionError('socket was available')
print('restricted')
"""


def fetch(url, path, size, digest):
    if not path.exists():
        subprocess.run(['curl','-qfsSL','--proto','=https','--proto-redir','=https',
                        '--max-time','180','--max-filesize',str(size),url,'-o',str(path)],
                       check=True)
    if path.stat().st_size!=size or sha(path.read_bytes())!=digest:
        raise ValueError('Unexpected runtime archive')


def prepare(work):
    archive=work/'wasmtime.tar.xz'
    fetch('https://github.com/bytecodealliance/wasmtime/releases/download/v52.0.1/'
          +VERSION+'.tar.xz',archive,9001328,HOST_ARCHIVE)
    if not (work/'wasmtime').exists():
        with tarfile.open(archive) as t:
            binary=t.extractfile(VERSION+'/wasmtime').read()
        if sha(binary)!=ENGINE:
            raise ValueError('Unexpected Wasmtime binary')
        (work/'wasmtime').write_bytes(binary)
        (work/'wasmtime').chmod(0o700)
    fetch('https://github.com/brettcannon/cpython-wasi-build/releases/download/v3.15.3/'
          'python-3.15.3-wasi_sdk-33.zip',work/'runtime.zip',15567881,PY_ARCHIVE)
    if not (work/'guest').exists():
        with zipfile.ZipFile(work/'runtime.zip') as z:
            for n in z.namelist():
                if n.startswith('lib/') or n=='python.wasm':
                    z.extract(n,work/'guest')


def validate_runtime(work):
    if (platform.system(),platform.machine())!=('Darwin','arm64'):
        raise RuntimeError('This runner needs macOS arm64')
    if (sha((work/'wasmtime').read_bytes())!=ENGINE or
        sha((work/'guest/python.wasm').read_bytes())!=WASM or
        sha((work/'runtime.zip').read_bytes())!=PY_ARCHIVE):
        raise ValueError('Runtime digest mismatch')
    with zipfile.ZipFile(work/'runtime.zip') as z:
        lib={n:sha(z.read(n)) for n in z.namelist() if n.startswith('lib/') and
             not n.endswith('/')}
    paths=list((work/'guest/lib').rglob('*'))
    if (any(p.is_symlink() for p in paths) or
        lib!={p.relative_to(work/'guest').as_posix():sha(p.read_bytes())
              for p in paths if p.is_file()}):
        raise ValueError('Changed guest library')


def limits():
    resource.setrlimit(resource.RLIMIT_CPU,(30,31))
    resource.setrlimit(resource.RLIMIT_FSIZE,(16777216,16777216))
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))


def invoke(work,tree,script,arg):
    with tempfile.TemporaryDirectory(dir=work) as tmp:
        return isolated(work,tree,script,arg,Path(tmp))


def isolated(work,tree,script,arg,scratch):
    if tree.is_symlink() or not tree.is_dir():
        raise ValueError('Invalid source root')
    compiled,digest = PROGRAM
    if sha(compiled.read_bytes())!=digest:
        raise ValueError('Local compiled interpreter changed')
    cmd=['/usr/bin/sandbox-exec','-p',PROFILE.format(scratch=json.dumps(str(scratch))),
         str(work/'wasmtime'),*OPTIONS,'--allow-precompiled','--dir',str(scratch)+'::/scratch',
         '--dir',str(work/'guest/lib')+'::/usr/local/lib','--dir',str(tree)+'::/work',
         str(compiled),'-B','-S','-c',script,arg]
    with tempfile.TemporaryFile(dir=work) as out,tempfile.TemporaryFile(dir=work) as err:
        try:
            p=subprocess.run(cmd,env={},cwd=work,stdin=subprocess.DEVNULL,
                             stdout=out,stderr=err,timeout=42,preexec_fn=limits)
            rc=p.returncode
        except subprocess.TimeoutExpired:
            rc=-999
        out.seek(0)
        err.seek(0)
        return rc,out.read(65536),err.read(65536)


def compile_guest(work,tmp):
    # Only compile the verified interpreter here, never accept a precompiled input.
    global PROGRAM
    validate_runtime(work)
    artifact=Path(tmp)/'python.cwasm'
    subprocess.run([str(work/'wasmtime'),'compile','-C','cache=n','-W',OPTIONS[4]+',epoch-interruption=y',
                    '-o',str(artifact),str(work/'guest/python.wasm')],
                   check=True,env={},timeout=90)
    artifact.chmod(0o400)
    PROGRAM=(artifact,sha(artifact.read_bytes()))


def probe(work):
    with tempfile.TemporaryDirectory(dir=work) as tmp:
        parent=Path(tmp)
        root=parent/'empty'
        root.mkdir()
        (parent/'outside').write_text('sentinel')
        rc,out,err=invoke(work,root,PROBE,str(parent/'outside'))
        if rc or out.strip()!=b'restricted' or err or any(root.iterdir()):
            raise RuntimeError('Isolation probe failed',rc,out,err)
        print('Isolation probe passed',flush=True)


def schedule(cases):
    jobs=[]
    for task,c in cases.items():
        for kind,i in c['picks'].items():
            for role,s in [('before',stage(i)),('after',stage(i+1)),('reference','target')]:
                for rep in range(1,6):
                    job=dict(task=task,arm=kind,role=role,stage=s,repetition=rep)
                    job['order']=sha(compact(job))
                    jobs.append(job)
    return sorted(jobs,key=lambda j:j['order'])


def run(work,folder):
    cases=read_cases(work/'cache')
    jobs=schedule(cases)
    validate_runtime(work)
    probe(work)
    folder.mkdir(mode=0o700)
    (folder/'jobs.json').write_bytes(compact(jobs))
    script=(HERE/'guest.py').read_text()
    runtime=dict(wasm=WASM,engine=ENGINE,profile=PROFILE,options=OPTIONS,
                 guest_script=sha(script.encode()),library_archive=PY_ARCHIVE,
                 runner=sha(Path(__file__).read_bytes()),probe='passed',compiled=PROGRAM[1])
    (folder/'runtime.json').write_bytes(compact(runtime))
    for index,job in enumerate(jobs,1):
        task=job['task']
        c=cases[task]
        s=job['stage']
        path=work/'snapshots'/task/s
        verify(path,c['states'][s],c['file_sha256'])
        method=CASES[task][1]
        started=time.time_ns()
        rc,out,err=invoke(work,path,script,method)
        finished=time.time_ns()
        verify(path,c['states'][s],c['file_sha256'])
        result=dict(result='invalid',phase='harness',error='InvalidReport')
        if rc==0:
            try:
                record=json.loads(out)
                if (record['method']==method and record['result'] in ('pass','fail','invalid')
                    and (record['result']=='invalid' or record['tests']==1)):
                    result=record
            except (ValueError,KeyError,TypeError):
                pass
        receipt=dict(**job,instance=uuid.uuid4().hex,source=c['states'][s]['tree'],
                     runtime=sha(compact(runtime)),started_ns=started,finished_ns=finished,
                     exitcode=rc,stdout=sha(out),stderr=sha(err),record=result)
        for ext,b in [('json',compact(receipt)),('out',out),('err',err)]:
            (folder/f'{index:02}.{ext}').write_bytes(b)
        print(index,method,job['arm'],job['role'],result['result'],result.get('error'),
              round((finished-started)/1e9,2),flush=True)


if __name__=='__main__':
    os.umask(0o077)
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('work',type=Path)
    p.add_argument('command',choices=['prepare','probe','run'])
    p.add_argument('--name',default='reruns',choices=['reruns','second','third'])
    a=p.parse_args()
    root=a.work.resolve()
    if a.command=='prepare':
        prepare(root)
        validate_runtime(root)
    else:
        with tempfile.TemporaryDirectory(dir=root) as tmp:
            compile_guest(root,tmp)
            if a.command=='probe':
                probe(root)
            else:
                run(root,root/a.name)
