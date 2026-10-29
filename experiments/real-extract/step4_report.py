"""Render ONLY explicitly allowlisted aggregate counts to the coding checkout."""
from __future__ import annotations

import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from categorize import CATEGORIES
from ledger_common import ROOT, ledger_accounts, read_json, safe_error


def count(value: object) -> int:
    if type(value) is not int or value < 0:
        raise ValueError('count_contract')
    return value


def render(root: Path, output: Path) -> None:
    ledger = read_json(root / 'ledger' / 'receipt.json')
    categories = read_json(root / 'labels' / 'category-report.json')
    matches = read_json(root / 'labels' / 'match-report.json')
    accounts = ledger_accounts(root)
    prior_attempt = root / 'step4-work-attempt-01' / 'aggregate.json'
    lines = ['# Step 4 local run: aggregate results', '',
             'Authorized Windows desktop / WSL run with `~/statement-trial/.venv/bin/python -I`.',
             'No commits. One local inference request at a time. No real content, model',
             'prompts or model outputs were displayed to the cloud agent. Real labels',
             'remain provisional; no real human review was performed by this task.', '',
             '## Ledgers', '',
             '| Account alias | Work | Holdout | Total | Merged PDF+CSV | PDF only | CSV only | Ambiguous secondary ref |',
             '| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |']
    for account in accounts:
        a = ledger['accounts'][account]
        values = [a['by_split'].get('work', 0), a['by_split'].get('holdout', 0), a['rows'],
                  a['merged'], a['pdf_only'], a['csv_only'], a['merge_ambiguous']]
        lines.append('| ' + account + ' | ' + ' | '.join(str(count(v)) for v in values) + ' |')
    assertions = ledger['assertions']
    passed = sum(a['pass'] is True for a in assertions)
    sections = sum(count(a['sections']) for a in assertions)
    lines.extend(['', f'Ledger balance assertions: **{passed}/{len(assertions)} PDF statements pass**,',
                  f'across **{sections} account sections**. Exact Decimal arithmetic; zero tolerance.',
                  'CSV-only cycles have no invented balance assertion. Secondary-reference',
                  'ambiguity retains transaction multiplicity and both source references.',
                  'Cards use debit-positive signs; chequing uses credit-positive signs.',
                  f'Chequing posting dates are absent on {sum(count(ledger["accounts"][a]["posting_date_missing"]) for a in accounts if a.startswith("tangerine-chequing"))} rows; transaction dates remain',
                  'the explicit fallback. Missing currencies remain unresolved.', '',
                  '## Category counts by account', '',
                  '| Category | ' + ' | '.join(accounts) + ' |',
                  '| --- | ' + ' | '.join('---:' for _ in accounts) + ' |'])
    for category in CATEGORIES:
        values = [categories['accounts'][a]['categories'].get(category, 0) for a in accounts]
        lines.append('| ' + category + ' | ' + ' | '.join(str(count(v)) for v in values) + ' |')
    lines.extend(['', '## Method and confidence', '',
                  '| Account alias | Rule | Model (two passes) | Low | Med | High |',
                  '| --- | ---: | ---: | ---: | ---: | ---: |'])
    for account in accounts:
        a = categories['accounts'][account]
        values = [a['methods'].get(k, 0) for k in ('rule', 'model')]
        values += [a['confidence'].get(k, 0) for k in ('low', 'med', 'high')]
        lines.append('| ' + account + ' | ' + ' | '.join(str(count(v)) for v in values) + ' |')
    two = categories['two_prompt']
    denominator = count(two['items'])
    lines.append('')
    for metric, title in (('agree', 'Category AND merchant agreement'),
                          ('category_agree', 'Category agreement'),
                          ('merchant_agree', 'Merchant agreement')):
        numerator = count(two[metric])
        rate = numerator / denominator * 100 if denominator else 0.0
        lines.append(f'- {title}: **{numerator}/{denominator} ({rate:.2f}%)**.')
    review = categories['review']
    lines.extend(['', f'Work review: **{count(review["work"])} rows** = '
                  f'{count(review["low_confidence_work"])} low-confidence + '
                  f'{count(review["sampled_work"])} stratified sample.',
                  f'Holdout review: **{count(review["holdout"])} rows**, every holdout transaction.',
                  'Each non-low-confidence work stratum contributes ceil(10%), so small strata',
                  'raise the realized sample rate. All disagreements force low confidence.',
                  'Neither a label nor agreement is evaluation gold without human review.', ''])
    for metric, title in (('model_seconds_total', 'Local inference request time'),
                          ('wall_seconds', 'Model stage wall time including server startup/shutdown')):
        seconds = categories[metric]
        if type(seconds) not in (int, float) or not 0 <= seconds < 604800:
            raise ValueError('duration_contract')
        lines.append(f'{title}: **{seconds:.2f} seconds ({seconds / 60:.2f} minutes)**.  ')
    if prior_attempt.exists():
        prior = read_json(prior_attempt)
        seconds = prior['inference_seconds']
        if type(seconds) not in (int, float) or not 0 <= seconds < 604800:
            raise ValueError('duration_contract')
        total = seconds + categories['model_seconds_total']
        lines.extend(['', f'The paused work-only attempt used {seconds:.2f} inference seconds.',
                      f'Recorded completed inference requests including that attempt: **{total:.2f} seconds ({total / 60:.2f} minutes)**.',
                      'It was archived after a work-only metadata check identified two distinct',
                      'deposit accounts inside the chequing PDFs. Ledgers were separated and',
                      'the same prompts were rerun after fictional verification. No holdout',
                      'classification had started in the paused attempt.'])
        print('model_inference_seconds_including_paused_work', round(total, 2), sep='\t')
    print('model_stage_wall_seconds', round(categories['wall_seconds'], 2), sep='\t')
    lines.extend(['', '## Candidate matches', '',
                  '| Type | Matched pairs | Ambiguous pairs | Out-of-coverage rows | Unmatched rows | Ambiguous transactions |',
                  '| --- | ---: | ---: | ---: | ---: | ---: |'])
    for kind in ('payment', 'transfer', 'refund'):
        a = matches['counts'][kind]
        values = [a[k] for k in ('matched', 'ambiguous', 'out_of_coverage', 'unmatched', 'ambiguous_transactions')]
        lines.append('| ' + kind + ' | ' + ' | '.join(str(count(v)) for v in values) + ' |')
    lines.extend(['', 'Matches require equal absolute amounts and a directed 0–7 day lag. Multiple',
                  'candidates stay explicit; scores are ranking heuristics, not probabilities.',
                  'A unique candidate is not human-verified. Coverage comes from statement',
                  'periods. Earlier card payments outside chequing coverage are counted as',
                  'out_of_coverage. Confirmed currency conflicts reject links; unresolved',
                  'currency remains explicit. A refund older than the seven-day matching',
                  'window stays unmatched.', '', '## Files written', '',
                  'Under `finance-models-data/private/real-v1/`:', '',
                  '- `ledger/amex-credit-card.csv` and `.jsonl`',
                  '- `ledger/tangerine-credit-card.csv` and `.jsonl`',
                  '- `ledger/tangerine-chequing-01.csv` and `.jsonl`',
                  '- `ledger/tangerine-chequing-02.csv` and `.jsonl`',
                  '- `ledger/receipt.json`',
                  '- `labels/categories.jsonl`',
                  '- `labels/review.csv`',
                  '- `labels/review_holdout.csv`',
                  '- `labels/matches.jsonl`',
                  '- `labels/categorization-freeze.json`',
                  '- `labels/model-checkpoints.jsonl`',
                  '- `labels/category-report.json`',
                  '- `labels/match-report.json`', '',
                  'The paused work attempt is retained privately in `step4-work-attempt-01/`.', '',
                  'Implementation: `ledger_common.py`, `ledger.py`, `categorize.py`,',
                  '`apply_review.py`, `match.py`, and the backward-compatible structured',
                  'extension in `localmodel.py`. Fictional exercise: `fictional_step4.py`.',
                  'Aggregate renderer: `step4_report.py`. Contract/runbook: `LEDGERS.md`.',
                  'Human review imports were exercised on fictional inputs only. Real',
                  'review corrections and reviewed holdout gold await the user.', ''])
    output.write_text('\n'.join(lines), encoding='utf-8')
    print('aggregate_report\tPASS')


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--output', type=Path, default=Path(__file__).with_name('STEP4_RESULTS.md'))
    args = parser.parse_args()
    try:
        render(args.root, args.output)
        return 0
    except Exception as exc:
        safe_error(exc, 'step4_report')
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
