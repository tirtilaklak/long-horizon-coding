"""Read pinned SWE-CI archives as data only. No extraction, imports, or test execution."""
import argparse
import csv
import gzip
import hashlib
import json
from pathlib import Path
import re
import subprocess
import tarfile
import tempfile
from collections import Counter

HERE = Path(__file__).resolve().parent
URL = ('https://huggingface.co/datasets/skylenage-ai/SWE-CI-trajectory/resolve/'
       '8069ce71b2b39bcdc89b57449602bee6b0461277/SWECIv1_iflow_TDD/')


def sha(data):
    return hashlib.sha256(data).hexdigest()


def compact(obj):
    return json.dumps(obj, sort_keys=True, separators=(',', ':')).encode()


def sources():
    with (HERE / 'archives.csv').open() as f:
        return list(csv.DictReader(f))


def eligible(log):
    if not 2 <= len(log) <= 21 or any(r['gap'] < 0 for r in log):
        return False
    cap = log[0]['gap'] + log[0]['pytest'].get('passed', 0)
    totals = [min(cap, r['pytest'].get('passed', 0)) for r in log]
    return totals == sorted(totals)


def report(data):
    obj = json.loads(data)
    calls, counts = {}, Counter()
    for row in obj.get('tests', []):
        name, status = row['nodeid'], row['outcome']
        expected = dict(setup='passed', call=status, teardown='passed')
        if not isinstance(name, str) or not name.strip() or name in calls:
            return {'invalid': 'duplicate or missing node ID'}
        if status in ('P','F') or not isinstance(status, str) or not status.strip():
            return {'invalid': 'reserved or missing status'}
        normal = status in ('passed', 'failed') and all(
            (row.get(k) or {}).get('outcome') == v for k,v in expected.items())
        calls[name] = status[0].upper() if normal else status
        counts[status] += 1
    return dict(tests=calls, summary=obj.get('summary'), exitcode=obj.get('exitcode'),
                counts=counts, report=sha(data), environment=bool(obj.get('environment')))


def save(folder, task, d):
    if not task:
        return
    if not eligible(d['log']):
        d = {'log':d['log']}
    for name, r in d.items():
        if name == 'log':
            continue
        files = r['files']
        r['tree'] = sha(compact(files))
        r['nfiles'] = len(files)
        r['files'] = {k:files[k] for k in {n.split('::',1)[0] for n in r.get('tests',{})}
                      if k in files}
    path = folder / (task + '.json.gz')
    with path.open('xb') as f:
        f.write(gzip.compress(compact(d), compresslevel=3, mtime=0))


def parse(stream, model, folder):
    current, d = None, {}
    with tarfile.open(mode='r|', fileobj=stream, bufsize=262144) as archive:
        for member in archive:
            archive.members.clear()
            parts = member.name.split('/', 3)
            if len(parts)<3 or parts[0]!=model or member.isdir():
                continue
            task, stage = parts[1:3]
            if not re.fullmatch('[a-zA-Z0-9_.-]+',task) or task in ('.','..'):
                raise ValueError('Unsafe task name')
            log = len(parts)==3 and stage=='iteration.jsonl'
            if not log and (len(parts)!=4 or
                            not re.fullmatch('target|Iter_[0-9]+',stage)):
                continue
            if current != task:
                save(folder,current,d)
                current, d = task, {}
            if member.size > 512*1024**2:
                raise ValueError('Oversized member')
            if not member.isreg():
                if not log and parts[3].startswith('code/'):
                    r = d.setdefault(stage,dict(files={},other=0))
                    r['other'] += 1
                continue
            if log:
                if 'log' in d:
                    raise ValueError('Duplicate log')
                d['log'] = [dict(pytest=a['pytest'],gap=a['gap']) for a in
                            (json.loads(line) for line in archive.extractfile(member)
                             if line.strip())]
                continue
            r = d.setdefault(stage,dict(files={},other=0))
            path = parts[3]
            if path.startswith('code/'):
                filename = path[5:]
                if filename in r['files']:
                    raise ValueError('Duplicate file')
                r['files'][filename] = sha(archive.extractfile(member).read())
            elif path == 'test_report.json':
                if 'tests' in r or 'invalid' in r:
                    raise ValueError('Duplicate test report')
                r.update(report(archive.extractfile(member).read()))
            elif path == 'test_result.json':
                if 'command' in r:
                    raise ValueError('Duplicate command')
                result = json.load(archive.extractfile(member))
                args = result.get('args',[])
                r['command'] = (sha(compact(args[args.index('pytest'):]))
                                if isinstance(args,list) and 'pytest' in args else '')
                r['status'] = result.get('returncode')
    save(folder,current,d)


class DigestStream:
    def __init__(self, f):
        self.f, self.h, self.size = f, hashlib.sha256(), 0

    def read(self,n):
        b = self.f.read(n)
        self.size += len(b)
        self.h.update(b)
        return b


def download(spec, cache):
    import zstandard
    model = spec['name'].removesuffix('.tar.zst')
    root = cache / model
    if root.exists():
        check_cache(spec,cache)
        print(model,'already verified',flush=True)
        return
    print('Reading',model,flush=True)
    cmd = ['curl','-qfsSL','--proto','=https','--proto-redir','=https',
           '--connect-timeout','30','--max-time','1200','--max-filesize',spec['bytes'],
           URL+spec['name']]
    with tempfile.TemporaryDirectory(dir=cache) as tmp:
        folder = Path(tmp) / 'reports'
        folder.mkdir()
        with subprocess.Popen(cmd,stdout=subprocess.PIPE) as proc:
            src = DigestStream(proc.stdout)
            try:
                with zstandard.ZstdDecompressor().stream_reader(src,read_across_frames=True,
                                                              closefd=False) as stream:
                    parse(stream,model,folder)
                    while stream.read(262144):
                        pass
                while src.read(262144):
                    pass
            finally:
                proc.stdout.close()
            status = proc.wait()
        digest = src.h.hexdigest()
        if status or src.size!=int(spec['bytes']) or digest!=spec['sha256']:
            raise ValueError('Archive does not match pin')
        hashes = {p.name:sha(p.read_bytes()) for p in sorted(folder.glob('*.json.gz'))}
        if len(hashes)!=100:
            raise ValueError('Expected 100 tasks')
        (folder/'receipt.json').write_bytes(compact(dict(pin=spec,files=hashes)))
        folder.rename(root)
        print('Verified',model,src.size,digest,flush=True)


def check_cache(spec, cache):
    root = cache / spec['name'].removesuffix('.tar.zst')
    receipt = json.loads((root/'receipt.json').read_bytes())
    hashes = {p.name:sha(p.read_bytes()) for p in sorted(root.glob('*.json.gz'))}
    if len(hashes)!=100 or receipt != dict(pin=spec,files=hashes):
        raise ValueError('Compact input mismatch. Regenerate from the original archive.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cache',type=Path)
    parser.add_argument('indices',nargs='*',type=int,help='One-based archive rows, default all')
    args = parser.parse_args()
    args.cache.mkdir(mode=0o700,parents=True,exist_ok=True)
    for i in args.indices or range(1,len(sources())+1):
        download(sources()[i-1],args.cache)
