"""Private local work diagnostics: shapes, fixed labels, counts and IDs only."""
import json
import re
import runpy
from pathlib import Path

api = runpy.run_path(str(Path(__file__).with_name('extract.py')))
root = api['ROOT']
def shape(value):
    return ''.join('9' if c.isdigit() else 'A' if c.isupper() else 'a' if c.isalpha() else c for c in value)
for r in api['load_manifest'](root):
    if r['split'] != 'work' or r['kind'] != 'pdf':
        continue
    out = json.loads((root / 'extracted' / r['bank'] / r['account'] / (r['id'] + '.json')).read_text())
    for field in ('statement_date', 'period_start', 'period_end', 'account_number', 'currency'):
        if out['statement'].get(field) is None:
            print('metadata_unresolved', r['id'], field, sep='\t')
    if r['id'] in {'021fd2dbe913', 'a5fd1b6830a8'}:
        for s in out['summary']:
            if s['page'] != 1:
                continue
            flags = [x for x in ('previous', 'new', 'balance', 'payment', 'credit', 'debit', 'interest', 'fees', 'purchases', 'cash', 'funds', 'advance', 'charge', 'limit', 'available', 'due') if x in s['label'].lower()]
            print('summary_shape', r['id'], s['field'], shape(s['label']), *flags, sep='\t')
    if r['bank'] == 'amex':
        for t in out['transactions']:
            if re.match(r'interest\b', t['description'], re.I):
                print('interest_row', r['id'], t['row_index'], t['kind'], sep='\t')
