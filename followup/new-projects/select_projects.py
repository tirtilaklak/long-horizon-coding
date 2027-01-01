"""Freeze v2 eligibility from metadata alone. No trajectory outcomes used."""
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent
OLD_SHA = "95f7e53f3db40f3c0bde827f2328a53f9f4e4636"
V2_SHA = "766e41b3a2606f220d30b9ae27f3bb68b262c611"
TRAJ_SHA = "8069ce71b2b39bcdc89b57449602bee6b0461277"
SCORER_SHA = "b2a0620f0168a5a89681be7919a98d9a49ab22af"
HF = 'https://huggingface.co/'
DS = 'datasets/skylenage-ai/SWE-CI'
RAW = 'https://raw.githubusercontent.com/'
URLS = {
    'original': RAW + f'tirtilaklak/long-horizon-coding/{OLD_SHA}/results/runs.csv',
    'v2': HF + DS + f'/resolve/{V2_SHA}/metadata/default_v2.csv',
    'index': HF + 'api/' + DS + f'-trajectory/tree/{TRAJ_SHA}?recursive=true&limit=1000',
    'scorer': RAW + f'SKYLENAGE-AI/SWE-CI/{SCORER_SHA}/src/swe_ci/benchmark/summarize.py',
}


def parse(csv_bytes):
    return list(csv.DictReader(io.StringIO(csv_bytes.decode('utf8'))))


def project(task):
    repo, start, end = task.rsplit('__', 2)
    if not re.fullmatch('[a-zA-Z0-9_.-]+__[a-zA-Z0-9_.-]+', repo):
        raise ValueError("Unexpected project identifier")
    if not re.fullmatch('[a-f0-9]{12}', start + end):
        raise ValueError("Unexpected commit suffix")
    return repo.casefold()


def selection(original, v2):
    old = parse(original)
    new = parse(v2)
    old_projects = {r['repository'].casefold() for r in old}
    if (len(old) != 500 or len(old_projects) != 68 or len({r['task'] for r in old}) != 100
            or any(project(r['task']) != r['repository'].casefold() for r in old)):
        raise ValueError("Original history inventory")
    if len(new) != 100 or len({project(r['task_id']) for r in new}) != 100:
        raise ValueError("v2 project inventory")
    data = io.StringIO()
    writer = csv.writer(data, lineterminator='\n')
    writer.writerow(['task', 'project', 'cohort'])
    heldout = 0
    for row in sorted(new, key=lambda r: r['task_id']):
        task = row['task_id']
        repo = project(task)
        new_project = repo not in old_projects
        heldout += int(new_project)
        writer.writerow([task, repo, 'new' if new_project else 'overlap'])
    if heldout != 63:
        raise ValueError("Unexpected project overlap")
    return data.getvalue().encode('utf8')


def manifest(original, v2, index, scorer):
    listing = json.loads(index)
    files = {i['path']: i for i in listing if i['type'] == 'file'}
    if [p for p in files if p.startswith('SWECIv2_opencode_TDD/') and p.endswith('.tar.zst')] != [
            'SWECIv2_opencode_TDD/qwen3.7-max.tar.zst']:
        raise ValueError("v2 TDD archive choice changed")
    out = {key: dict(url=url) for key, url in URLS.items()}
    for key, data in (('original', original), ('v2', v2), ('scorer', scorer)):
        out[key]['sha256'] = hashlib.sha256(data).hexdigest()
    out['archives'] = {}
    for mode in ('TDD', 'RDD'):
        name = f'SWECIv2_opencode_{mode}/qwen3.7-max.tar.zst'
        meta = files[name]
        out['archives'][mode] = dict(
            url=HF + DS + f'-trajectory/resolve/{TRAJ_SHA}/' + name,
            bytes=meta['size'], sha256=meta['lfs']['oid'])
    return (json.dumps(out, indent=2, sort_keys=True) + '\n').encode('utf8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', nargs='?', type=Path, help='folder containing previously downloaded inputs')
    parser.add_argument('--out', type=Path, help='write files to a new directory instead of checking')
    args = parser.parse_args()
    if args.source:
        sources = [(args.source / f).read_bytes() for f in ('runs.csv','default_v2.csv','paths.json','summarize.txt')]
    else:
        import subprocess
        sources = [subprocess.check_output(['curl', '-qfsSL', '--proto', '=https', '--proto-redir', '=https',
                                            '--max-filesize', '5000000', url]) for url in URLS.values()]
    expected = {'inputs.json': manifest(*sources), 'selection.csv': selection(*sources[:2])}
    if args.out:
        args.out.mkdir()
        for name, content in expected.items():
            (args.out/name).write_bytes(content)
    else:
        for name, content in expected.items():
            if content != (ROOT/name).read_bytes():
                raise ValueError('Different ' + name)
        print('Verified the original 500 runs, 100 v2 projects and both archive pins.')
