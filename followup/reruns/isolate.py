"""Explore all combinations of source changes in two pycparser cases, inside WASI."""
import argparse
import difflib
import itertools
import json
import os
from pathlib import Path
import tempfile
import time
import uuid
import runner
from snapshots import CASES, read_cases, stage, verify
from stream import HERE, sha, compact

PARSER='pycparser/c_parser.py'
TABLE='yacctab.py'


def combine(before,after,mask):
    changes={p for p in before.keys()|after.keys() if before.get(p)!=after.get(p)}
    out=before.copy()
    if len(mask)==3:
        if changes!={PARSER}:
            raise ValueError('Different file changes')
        a=before[PARSER].splitlines(keepends=True)
        b=after[PARSER].splitlines(keepends=True)
        i=0
        merged=[]
        for code,x,y,u,v in difflib.SequenceMatcher(None,a,b,autojunk=False).get_opcodes():
            if code=='equal':
                merged+=a[x:y]
            elif code=='insert':
                if mask[i]=='1':
                    merged+=b[u:v]
                i+=1
            else:
                raise ValueError('Non-insertion')
        if i!=3:
            raise ValueError('Unexpected hunk count')
        out[PARSER]=b''.join(merged)
    else:
        if changes!={PARSER,TABLE} or TABLE in after or len(mask)!=2:
            raise ValueError('Different joint change')
        if mask[0]=='1':
            out[PARSER]=after[PARSER]
        if mask[1]=='1':
            del out[TABLE]
    if (set(mask)=={'0'} and out!=before) or (set(mask)=={'1'} and out!=after):
        raise ValueError('Endpoint mismatch')
    return out


def schedule():
    jobs=[]
    for task,(index,method) in CASES.items():
        width=3 if index==4 else 2
        for bits in itertools.product('01',repeat=width):
            for rep in range(1,6):
                job=dict(task=task,mask=''.join(bits),repetition=rep)
                job['order']=sha(compact(job))
                jobs.append(job)
    return sorted(jobs,key=lambda j:j['order'])


def build(cases,work,tmp):
    states={}
    for task,c in cases.items():
        i=c['picks']['flagged']
        inputs=[]
        for s in (stage(i),stage(i+1)):
            root=work/'snapshots'/task/s
            verify(root,c['states'][s],c['file_sha256'])
            inputs.append({p.relative_to(root).as_posix():p.read_bytes()
                           for p in root.rglob('*') if p.is_file()})
        for mask in sorted({j['mask'] for j in schedule() if j['task']==task}):
            files=combine(*inputs,mask)
            dest=tmp/task/mask
            for name,raw in files.items():
                p=dest/name
                p.parent.mkdir(parents=True,exist_ok=True)
                with p.open('xb') as f:
                    f.write(raw)
            hashes={k:sha(v) for k,v in files.items()}
            states[task,mask]=dict(tree=sha(compact(hashes)),nfiles=len(files),other=0)
    return states


def run(work,tmp):
    cases=read_cases(work/'cache')
    runner.compile_guest(work,tmp)
    runner.probe(work)
    states=build(cases,work,tmp)
    folder=work/'isolate'
    folder.mkdir(mode=0o700)
    jobs=schedule()
    (folder/'jobs.json').write_bytes(compact(jobs))
    script=(HERE/'guest.py').read_text()
    runtime=dict(wasm=runner.WASM,engine=runner.ENGINE,profile=runner.PROFILE,
                 options=runner.OPTIONS,guest_script=sha(script.encode()),
                 library_archive=runner.PY_ARCHIVE,compiled=runner.PROGRAM[1],
                 runner=sha((HERE/'runner.py').read_bytes()),probe='passed',
                 isolation_script=sha(Path(__file__).read_bytes()))
    (folder/'runtime.json').write_bytes(compact(runtime))
    for index,job in enumerate(jobs,1):
        task,mask=job['task'],job['mask']
        info=states[task,mask]
        path=tmp/task/mask
        verify(path,info,cases[task]['file_sha256'])
        method=CASES[task][1]
        started=time.time_ns()
        rc,out,err=runner.invoke(work,path,script,method)
        finished=time.time_ns()
        verify(path,info,cases[task]['file_sha256'])
        result=dict(result='invalid',phase='harness',error='InvalidReport')
        if rc==0:
            try:
                record=json.loads(out)
                if (record['method']==method and record['result'] in ('pass','fail','invalid')
                    and (record['result']=='invalid' or record['tests']==1)):
                    result=record
            except (ValueError,KeyError,TypeError):
                pass
        receipt=dict(**job,instance=uuid.uuid4().hex,source=info['tree'],
                     runtime=sha(compact(runtime)),started_ns=started,finished_ns=finished,
                     exitcode=rc,stdout=sha(out),stderr=sha(err),record=result)
        for ext,b in [('json',compact(receipt)),('out',out),('err',err)]:
            (folder/f'{index:02}.{ext}').write_bytes(b)
        print(index,method,mask,result['result'],result.get('error'),flush=True)


if __name__=='__main__':
    os.umask(0o077)
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('work',type=Path)
    a=p.parse_args()
    work=a.work.resolve()
    with tempfile.TemporaryDirectory(dir=work) as tmp:
        run(work,Path(tmp))
