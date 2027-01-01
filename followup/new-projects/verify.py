"""Check the inventory, frozen designs and every derived table. No traffic unless --terms is supplied."""
import argparse
import csv
import hashlib
import re
import json
from pathlib import Path
import subprocess

from analyze import ROOT, compile_results, read_cards, validate
from model_check import check_design
from review import replay as check_review
from stopping_check import replay as check_stopping
from call_checks import check_calls
from sensitivity import replay as check_sensitivity
from snapshots import check_plan,verify as check_snapshots

def digest(data):
    return hashlib.sha256(data).hexdigest()


def inventory(base,expected):
    lines=(base/'SHA256SUMS').read_bytes()
    validate(digest(lines)==expected,'Differing release manifest')
    entries={}
    for line in lines.decode('utf-8').splitlines():
        hash_text,name=line.split('  ')
        validate(name not in entries and not Path(name).is_absolute() and '..' not in Path(name).parts,
                 'Invalid release manifest member')
        entries[name]=hash_text
    for name,hash_text in entries.items():
        path=base/name
        validate(not path.is_symlink() and path.is_file() and digest(path.read_bytes())==hash_text,
                 'Missing or changed '+name)
    return len(entries)


def verify_selection():
    with (ROOT/'selection.csv').open() as stream:
        for r in csv.DictReader(stream):
            validate(re.fullmatch(r'.+__[a-f0-9]{6}__[a-f0-9]{6}', r['task']),
                     'Unexpected project commit suffix')
            validate(r['task'][:-16].casefold() == r['project'], 'Unexpected project name')


def verify_tables():
    results=compile_results(read_cards(ROOT/'cards.jsonl.gz'))
    for name,data in results.items():
        validate((ROOT/'results'/name).read_bytes()==data,'Different '+name)
    return json.loads(results['summary.json'])


def check_terms():
    for name,row in json.loads((ROOT/'terms.json').read_bytes()).items():
        data=subprocess.check_output(['curl','-qfsSL','--proto','=https','--proto-redir','=https',
                                      '--max-filesize','1000000',row['url']])
        validate(digest(data)==row['sha256'],'Different source terms for '+name)
        print('Verified source description',name)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--manifest',help='trusted SHA-256 of SHA256SUMS for release verification')
    p.add_argument('--terms',action='store_true',help='recheck the pinned public dataset cards')
    args=p.parse_args()
    if args.manifest:
        print(inventory(ROOT,args.manifest),'files match supplied release fingerprint')
    else:
        print('Checking internal consistency only. Supply --manifest to verify a release fingerprint.')
    check_design()
    verify_selection()
    tables=verify_tables()
    check_plan()
    validate(check_snapshots(ROOT/'results')==(ROOT/'results/snapshots.json').read_bytes(),
             'Snapshot table mismatch')
    check_sensitivity(ROOT/'results')
    check_review()
    check_stopping()
    check_calls()
    if args.terms:
        check_terms()
    for mode in ['TDD','RDD']:
        counts=tables['new'][mode]['primary']
        print(mode,counts['affected'],'of',counts['eligible'],'new eligible projects with a loss')


if __name__=='__main__':
    main()
