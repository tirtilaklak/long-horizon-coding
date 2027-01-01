"""Validate the sanitized call ledger against both sets of saved prompts and numeric replies."""
from datetime import datetime
from hashlib import sha256
import csv

from analyze import ROOT, MODES, validate
from stop_packets import ARMS, FORMS, MODELS, name

MODEL_IDS = {'sol': 'gpt-6.2-sol', 'terra': 'gpt-6.1-terra'}
FIELDS = ('prompt reply model submitted_utc receipt_read_utc input_tokens output_tokens retries '
          'prompt_sha256 reply_sha256').split()


def expected_paths():
    for mode in MODES:
        for model in MODELS:
            yield f'exercise/{mode}', model
            for arm in ARMS:
                for form in FORMS:
                    yield 'stopping/' + name(mode, arm, form), model


def verify_records(rows):
    expected = {f'{stem}-{model}.txt': (stem + '.txt', MODEL_IDS[model])
                for stem, model in expected_paths()}
    for row in rows:
        validate(set(row) == set(FIELDS) and row['reply'] in expected, 'Unknown or repeated reply')
        validate(expected.pop(row['reply']) == (row['prompt'], row['model']), 'Wrong model or prompt')
        for field in ('prompt', 'reply'):
            digest = sha256((ROOT/row[field]).read_bytes()).hexdigest()
            validate(digest == row[field + '_sha256'], 'Mismatched ' + field)
        start, end = [datetime.strptime(row[k], '%Y-%m-%dT%H:%M:%SZ')
                      for k in ('submitted_utc', 'receipt_read_utc')]
        validate(start <= end, 'Inverted receipt window')
        for key in ('input_tokens', 'output_tokens', 'retries'):
            validate(row[key].isdigit() and int(row[key]) >= int(key != 'retries'), 'Invalid ' + key)
    validate(not expected, 'Incomplete call log')


def check_calls():
    with (ROOT/'calls.csv').open() as src:
        verify_records(csv.DictReader(src))
