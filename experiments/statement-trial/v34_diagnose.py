"""Local fictional-pilot diagnostics; never reads private inputs."""
import json
from collections import Counter
from v34_run import ROOT
from v33_deadline_build import Descriptors
from v33a_policy import bad_descriptor

def main():
    policy = Descriptors(20261028)
    seen, examples, counts = set(), [], Counter()
    for path in (ROOT / 'households').glob('*/ledger.jsonl'):
        for line in path.open(encoding='utf-8'):
            row = json.loads(line)
            desc = row['description']
            issue, bad = bad_descriptor(desc), policy.bad(desc)
            if bad or issue:
                counts[(row['kind'], str(issue), str(bad))] += 1
                if desc not in seen and len(examples) < 20:
                    examples.append(dict(kind=row['kind'], description=desc,
                        descriptor=bad, v33a=issue, merchant=bool(row.get('merchant_id'))))
                    seen.add(desc)
    print(json.dumps(examples, ensure_ascii=False, indent=2))
    print(str(counts))

def input_examples():
    import re
    from v33a_policy import LINE, DATE, MONEY, csv_view, fold
    counts, seen, examples = Counter(), set(), []
    for path in (ROOT / 'tasks/llm').glob('*.jsonl'):
        for line in path.open(encoding='utf-8'):
            row = json.loads(line)
            user = row['messages'][1]['content']
            candidates = []
            parsed = csv_view(user) if row['input_format'] == 'csv' else None
            if parsed:
                candidates.extend(('csv', d.get('description') or d.get('Libell?') or '') for _, d, _ in parsed[-1])
            else:
                for _, text in LINE.findall(user):
                    issue = bad_descriptor(text)
                    if issue in ('fallback_general_store_suffix','doubled_or_truncated_doubled_token'):
                        candidates.append(('whole_line', text))
                    if MONEY.search(text) and (DATE.search(text) or re.match(r'^(?:Withdrawal|Deposit|Purchase|Refund|Retour|POS)\b', text, re.I)):
                        desc = DATE.sub('', MONEY.sub('', text))
                        candidates.append(('native_transaction_line', re.sub(r'^[\d\s,.;:$()\-]+', '', desc)))
                for txn in json.loads(row['messages'][-1]['content']).get('transactions') or []:
                    desc = txn.get('description') or ''
                    if desc and fold(desc) in fold(user):
                        candidates.append(('target_description', desc))
            for origin, desc in candidates:
                issue = bad_descriptor(desc)
                if issue:
                    counts[(row['input_format'], origin, issue)] += 1
                    if origin != 'whole_line' and desc not in seen and len(examples) < 20:
                        examples.append(dict(format=row['input_format'], origin=origin, issue=issue, text=desc))
                        seen.add(desc)
    print(json.dumps(examples, ensure_ascii=False, indent=2))
    print(str(counts))

if __name__ == '__main__':
    import sys
    input_examples() if '--inputs' in sys.argv else main()
