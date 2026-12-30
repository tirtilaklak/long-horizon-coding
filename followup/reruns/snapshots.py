"""Select and stage the original pycparser cases without executing any archived code."""
import argparse
import gzip
import json
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
import tarfile
import tempfile

from stream import URL, DigestStream, check_cache, compact, sha, sources

MODEL = 'glm-5.1'
CASES = {
  'eliben__pycparser__262a41__febd20': (4, 'test_nested_function_decls'),
  'eliben__pycparser__f29f92__17a0ba': (1, 'test_ambiguous_parameters'),
}
TEST_FILE = 'tests/test_c_parser.py'
TEST_CLASS = 'TestCParser_typenames'


def node(task):
    return '::'.join((TEST_FILE,TEST_CLASS,CASES[task][1]))


def stage(i):
    return f'Iter_{i:02}'


def clean(left,right):
    return (left.keys()==right.keys() and 'P' in left.values() and
            all(v!='passed' and (v!='P' or right[n]=='P') for n,v in left.items()))


def choose(task,d):
    index,method = CASES[task]
    n = node(task)
    target = d['target']
    digest = target['files'][TEST_FILE]
    if target['tests'][n]!='P':
        raise ValueError('Invalid reference')
    picks = {}
    candidates = {}
    for i in range(len(d['log'])-1):
        a,b = d[stage(i)],d[stage(i+1)]
        if a['tests'].keys()!=b['tests'].keys() or any(
             r['files'].get(TEST_FILE)!=digest for r in (a,b)):
            continue
        if a['tests'].get(n)!='P':
            continue
        if i==index and b['tests'].get(n)=='F':
            picks['flagged']=i
        elif abs(i-index)>1 and clean(a['tests'],b['tests']):
            candidates[stage(i)]=sha(f'20261230|{task}|{stage(i)}'.encode())
    if 'flagged' not in picks:
        raise ValueError('Missing archived loss')
    if candidates:
        picks['control']=int(min(candidates,key=candidates.get)[5:])
    selected = ['target'] + [stage(i+j) for i in picks.values() for j in range(2)]
    stages = {s:{k:d[s][k] for k in ('tree','report','nfiles','other','command')}
              for s in selected}
    if any(r['other'] for r in stages.values()):
        raise ValueError('Snapshots with special files are unsupported')
    return dict(test=n,test_sha256=sha(n.encode()),file_sha256=digest,
                picks=picks,control_ranks=candidates,states=stages)


def read_cases(cache):
    spec = sources()[1]
    if spec['name'] != MODEL+'.tar.zst':
        raise ValueError('Unexpected archive')
    check_cache(spec,cache)
    cases = {}
    for task in CASES:
        with gzip.open(cache/MODEL/(task+'.json.gz')) as f:
            cases[task] = choose(task,json.load(f))
    return cases


def safe(name):
    parts=PurePosixPath(name).parts
    if (not parts or any(s in ('.','..') or not re.fullmatch(r'[a-zA-Z0-9_+ .@-]+',s)
                         for s in parts) or name!='/'.join(parts)):
        raise ValueError('Unsafe member path')
    return parts


def verify(path, data, filesha):
    entries = list(path.rglob('*'))
    if any(p.is_symlink() or not (p.is_dir() or p.is_file()) for p in entries):
        raise ValueError('Special files')
    files = {p.relative_to(path).as_posix():sha(p.read_bytes())
             for p in entries if p.is_file()}
    if (files[TEST_FILE]!=filesha or sha(compact(files))!=data['tree'] or
        len(files)!=data['nfiles'] or data['other']):
        raise ValueError('Source differs from the hashed tree')


def stage_cases(cases,dest):
    import zstandard
    spec=sources()[1]
    cmd=['curl','-qfsSL','--proto','=https','--proto-redir','=https',
         '--connect-timeout','30','--max-time','900','--max-filesize',spec['bytes'],
         URL+spec['name']]
    total=0
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        root=Path(tmp)/'staged'
        with subprocess.Popen(cmd,stdout=subprocess.PIPE) as proc:
            src=DigestStream(proc.stdout)
            try:
                with zstandard.ZstdDecompressor().stream_reader(
                        src,read_across_frames=True,closefd=False) as stream:
                    with tarfile.open(mode='r|',fileobj=stream,bufsize=262144) as archive:
                        for member in archive:
                            archive.members.clear()
                            parts=member.name.split('/',4)
                            if (len(parts)!=5 or parts[0]!=MODEL or parts[1] not in cases or
                                parts[2] not in cases[parts[1]]['states'] or
                                parts[3]!='code' or member.isdir()):
                                continue
                            if not member.isreg() or member.size<0 or member.size>8*1024**2:
                                raise ValueError('Unexpected member')
                            total+=member.size
                            if total>32*1024**2:
                                raise ValueError('Snapshots exceed size limit')
                            path=root/parts[1]/parts[2]/Path(*safe(parts[4]))
                            path.parent.mkdir(parents=True,exist_ok=True)
                            with path.open('xb') as f:
                                f.write(archive.extractfile(member).read())
                    while stream.read(262144):
                        pass
                while src.read(262144):
                    pass
            finally:
                proc.stdout.close()
            if (proc.wait() or src.size!=int(spec['bytes']) or
                    src.h.hexdigest()!=spec['sha256']):
                raise ValueError('Bad archive')
        for task,c in cases.items():
            for s,state in c['states'].items():
                verify(root/task/s,state,c['file_sha256'])
        root.rename(dest)
        print('Verified archive and selected trees', total, 'bytes')


if __name__=='__main__':
    os.umask(0o077)
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('work',type=Path)
    a=p.parse_args()
    cases=read_cases(a.work/'cache')
    (a.work/'cases.json').write_text(json.dumps(cases,indent=2,sort_keys=True)+'\n')
    print({k:v['picks'] for k,v in cases.items()},flush=True)
    stage_cases(cases,a.work/'snapshots')
