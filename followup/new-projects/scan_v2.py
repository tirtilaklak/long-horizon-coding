"""Read a pinned trajectory as data. Only compressed call records and hashes go to a private cache."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import csv
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import re
import subprocess
import tarfile
import tempfile
import time

ROOT = Path(__file__).resolve().parent
MANIFEST = json.loads((ROOT / 'inputs.json').read_text())
PREFIX = {'TDD': 'qwen3.7-max_v2', 'RDD': 'qwen3.7-max_v2-rdd'}
BLOCK = 32 * 1024 * 1024
CHUNK = 256 * 1024


def check_freeze():
    pinned = 'ab363368235c4a9e954606f83491da1797470a3dea42cd88a8b6371875ed0fcc'
    raw = (ROOT/'freeze.sha256').read_bytes()
    if hashlib.sha256(raw).hexdigest() != pinned:
        raise ValueError('Different design manifest')
    for line in raw.decode().splitlines():
        digest, name = line.split('  ')
        if hashlib.sha256((ROOT/name).read_bytes()).hexdigest() != digest:
            raise ValueError('Different frozen file ' + name)


def roster():
    with (ROOT/'selection.csv').open() as src:
        rows = list(csv.DictReader(src))
    return checked_roster(rows)


def checked_roster(rows):
    import re
    out = {}
    for row in rows:
        key = row['task']
        project, left, right = key.rsplit('__', 2)
        if (key in out or not all(re.fullmatch('[a-f0-9]{6}', part) for part in (left,right))
                or project.casefold() != row['project'].casefold() or row['cohort'] not in ('new','overlap')):
            raise ValueError('Invalid or duplicate task')
        out[key] = row['cohort']
    return out


def download_range(meta, lo):
    hi = min(meta['bytes'], lo + BLOCK) - 1
    suffix = f"206 bytes {lo}-{hi}/{meta['bytes']}".encode()
    cmd = ['curl','-qfsSL','--proto','=https','--proto-redir','=https',
           '--connect-timeout','20','--max-time','180','--max-filesize',str(hi-lo+1),
           '--range',f'{lo}-{hi}','-w','%{http_code} %header{content-range}',meta['url']]
    for attempt in range(6):
        res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        if (res.returncode == 0 and len(res.stdout) == hi-lo+1+len(suffix)
                and res.stdout.endswith(suffix)):
            return memoryview(res.stdout)[:hi-lo+1]
        time.sleep(2 ** attempt)
    raise OSError(f'Could not verify range beginning at {lo}')


def blocks(meta):
    starts = iter(range(0, meta['bytes'], BLOCK))
    with ThreadPoolExecutor(max_workers=2) as pool:
        queue = [pool.submit(download_range, meta, x) for x in [next(starts)]]
        while queue:
            future = queue.pop(0)
            nxt = next(starts, None)
            if nxt is not None:
                queue.append(pool.submit(download_range, meta, nxt))
            yield future.result()


class VerifiedStream(io.RawIOBase):
    def __init__(self, iterable, meta):
        self.blocks = iter(iterable)
        self.data = memoryview(b'')
        self.size = 0
        self.meta = meta
        self.digest = hashlib.sha256()

    def readable(self):
        return True

    def readinto(self, b):
        if not self.data:
            self.data = memoryview(next(self.blocks, b''))
        n = min(len(self.data), len(b))
        b[:n] = self.data[:n]
        self.digest.update(self.data[:n])
        self.size += n
        self.data = self.data[n:]
        if self.size > self.meta['bytes']:
            raise ValueError('Excess archive bytes')
        return n

    def verify(self):
        while self.read(CHUNK):
            pass
        if self.size != self.meta['bytes'] or self.digest.hexdigest() != self.meta['sha256']:
            raise ValueError('Wrong archive size or checksum')


def record_report(blob):
    doc = json.loads(blob)
    rows = doc.get('tests')
    if not isinstance(rows, list):
        raise ValueError('Missing tests')
    def phase(row, key):
        p = row.get(key)
        return p.get('outcome') if isinstance(p, dict) else None
    tests = [[x.get('nodeid'), x.get('outcome'), phase(x,'setup'), phase(x,'call'), phase(x,'teardown')]
             for x in rows]
    return dict(exitcode=doc.get('exitcode'), summary=doc.get('summary'), tests=tests)


def record_log(blob):
    out = []
    for line in blob.splitlines():
        if line.strip():
            doc = json.loads(line)
            out.append(dict(gap=doc.get('gap'), pytest=doc.get('pytest')))
    return out


def read_entries(stream, prefix, selected, directory, mode):
    # Archive paths never become output paths. File names come from the checked task roster.
    lookup = {task: f'{i:03}.json.gz' for i, task in enumerate(sorted(selected))}
    done, current, item = {}, None, None
    inventory, counts = set(), Counter()
    def finish():
        if current is not None:
            path = directory / lookup[current]
            raw = json.dumps(item, sort_keys=True, separators=(',',':')).encode()
            with path.open('xb') as f:
                f.write(gzip.compress(raw, compresslevel=1, mtime=0))
            done[current] = dict(file=lookup[current], sha256=hashlib.sha256(raw).hexdigest())
            if len(done) % 10 == 0:
                print(mode, len(done), 'tasks read', flush=True)
    with tarfile.open(fileobj=stream, mode='r|', bufsize=CHUNK) as archive:
        for member in archive:
            archive.members.clear()
            parts = member.name.split('/',3)
            if len(parts) < 2:
                continue
            if parts[0] != prefix or parts[1] not in selected:
                raise ValueError('Unexpected task or model name')
            task = parts[1]
            inventory.add(task)
            if len(parts) < 3 or not member.isfile():
                continue
            stage = parts[2]
            if len(parts)==3 and stage=='iteration.jsonl':
                kind = 'log'
            elif len(parts)==4 and (stage=='target' or re.fullmatch(r'Iter_[0-9]+',stage)):
                if parts[3] == 'test_report.json':
                    kind = 'report'
                elif parts[3].startswith('code/') and parts[3].endswith('.py'):
                    kind = 'python'
                else:
                    continue
            else:
                continue
            if current != task:
                finish()
                if task in done:
                    raise ValueError('Noncontiguous task')
                current, item = task, dict(stages={})
            counts[kind] += 1
            if kind=='python':
                files = item['stages'].setdefault(stage, dict(files={}))['files']
                name = parts[3][5:]
                if name in files:
                    raise ValueError('Duplicate file')
                with archive.extractfile(member) as f:
                    hash_obj = hashlib.sha256()
                    while chunk := f.read(CHUNK):
                        hash_obj.update(chunk)
                    files[name] = hash_obj.hexdigest()
            else:
                target = item if kind=='log' else item['stages'].setdefault(stage, dict(files={}))
                if kind in target:
                    raise ValueError('Duplicate record')
                if member.size > 512 * 1024 * 1024:
                    raise ValueError('Report exceeds safe memory budget')
                with archive.extractfile(member) as f:
                    buf = io.BytesIO()
                    while chunk := f.read(CHUNK):
                        buf.write(chunk)
                    blob = buf.getvalue()
                target[kind+'_sha256'] = hashlib.sha256(blob).hexdigest()
                try:
                    target[kind] = record_report(blob) if kind=='report' else record_log(blob)
                except (ValueError, KeyError, TypeError, AttributeError):
                    target[kind] = None
                    counts['invalid_'+kind] += 1
                del blob,buf
    finish()
    if set(done) != set(selected) or inventory != set(selected):
        raise ValueError('Incomplete inventory')
    return done, dict(counts)


def scan(mode, dest, source=None):
    import zstandard
    check_freeze()
    meta = MANIFEST['archives'][mode]
    if dest.exists():
        raise FileExistsError(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        work = Path(tmp)/'unverified'
        work.mkdir(mode=0o700)
        raw = VerifiedStream(blocks(meta) if source is None else iter(lambda: source.read(CHUNK), b''), meta)
        decoder = zstandard.ZstdDecompressor(max_window_size=2**30)
        with decoder.stream_reader(raw,read_across_frames=True,closefd=False) as stream:
            index, counts = read_entries(stream, PREFIX[mode], roster(), work, mode)
            while stream.read(CHUNK):
                pass
        raw.verify()
        info = dict(mode=mode,source=meta,index=index,inventory=counts)
        (work/'index.json').write_text(json.dumps(info,indent=2,sort_keys=True)+'\n')
        work.rename(dest)
    print('Verified',mode,raw.size,raw.digest.hexdigest(),counts,flush=True)


def load_cache(cache,mode):
    check_freeze()
    desc = json.loads((cache/'index.json').read_bytes())
    if (desc['source'] != MANIFEST['archives'][mode] or desc['mode'] != mode
            or set(desc['index']) != set(roster())):
        raise ValueError('Unexpected source or cache inventory')
    for i,task in enumerate(sorted(desc['index'])):
        detail = desc['index'][task]
        if detail['file'] != f'{i:03}.json.gz':
            raise ValueError('Unexpected cache entry')
        blob = gzip.decompress((cache/detail['file']).read_bytes())
        if hashlib.sha256(blob).hexdigest() != detail['sha256']:
            raise ValueError('Cache integrity check failed')
        yield task,json.loads(blob)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=sorted(PREFIX))
    parser.add_argument('destination',type=Path)
    parser.add_argument('--source',type=argparse.FileType('rb'),help='local compressed archive')
    args = parser.parse_args()
    os.umask(0o077)
    scan(args.mode,args.destination,args.source)
