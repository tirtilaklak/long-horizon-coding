"""Stream two pinned archives. Only compact test records go to a temporary cache."""
import csv, gzip, hashlib, json, pathlib, subprocess, sys, tempfile
import libarchive
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from scan import BASE, scan_entries
from audit import audit


class DigestStream:
    def __init__(self, pipe):
        self.pipe = pipe
        self.hash = hashlib.sha256()
        self.size = 0

    def readinto(self, buf):
        n = self.pipe.readinto(buf)
        self.hash.update(memoryview(buf)[:n])
        self.size += n
        return n

    def seekable(self):
        return False


def download(item, folder):
    model = item['name'].removesuffix('.tar.zst')
    path = folder / model
    cmd = ['curl', '-qfsSL', '--proto', '=https', '--proto-redir', '=https',
           '--max-filesize', item['bytes'], '--max-time', '1200', BASE + item['name']]
    with subprocess.Popen(cmd, stdout=subprocess.PIPE) as proc:
        stream = DigestStream(proc.stdout)
        with libarchive.stream_reader(stream, format_name='tar', filter_name='zstd',
                                      block_size=262144) as archive:
            count = scan_entries(archive, path)
        while stream.readinto(bytearray(262144)):
            pass
        if (proc.wait() or stream.hash.hexdigest() != item['sha256']
                or stream.size != int(item['bytes']) or count != 100):
            raise ValueError('Incomplete or changed archive')
    print(model, count, stream.size, stream.hash.hexdigest(), flush=True)
    return path


def summarize(path):
    out = []
    for f in sorted(path.glob('*.json.gz')):
        task = f.name.removesuffix('.json.gz')
        with gzip.open(f) as inp:
            data = json.load(inp)
        row, events = audit(path.name, task, data)
        hits = sorted({int(e['after'].split('_')[1]) for e in events})
        out.append([path.name, task, row['counts'], row['missing'],
                    ' '.join(map(str, hits)), len(events) if row['zero'] else ''])
    return out


def replay(model):
    with (HERE.parent/'archives.csv').open() as src:
        items = list(csv.DictReader(src))[7:9]
    if [i['name'] for i in items] != ['minimax-m2.1.tar.zst', 'gpt-5.4.tar.zst']:
        raise ValueError('Archive selection changed')
    with tempfile.TemporaryDirectory() as d:
        return summarize(download(items[model], pathlib.Path(d)))


if __name__ == '__main__':
    import io
    text = io.StringIO(newline='')
    writer = csv.writer(text, lineterminator='\n')
    writer.writerow(['model','task','counts','missing','positive_steps','events'])
    for i in range(2):
        writer.writerows(replay(i))
    if sys.argv[1:] == ['--write']:
        (HERE/'runs.csv').write_bytes(text.getvalue().encode())
    elif text.getvalue().encode() != (HERE/'runs.csv').read_bytes():
        raise ValueError('Holdout data disagree')
    print('Verified both 100-task releases')
