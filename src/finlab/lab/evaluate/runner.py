"""Public evaluation boundary; CLI never exposes the release gate."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
import subprocess
from typing import Callable
from uuid import uuid4
from finlab.lab.paths import check_path, check_split, real_root, lab_root, data_root
from . import adapters
from .io import Inputs, ledgers, REPO
from .metrics import summarize, SEED, ITERATIONS


def evaluate(component: str, predictions: Path | Callable, *, root: Path | None = None,
             out: Path, baseline: str | None = None, keep_private_details: bool = False,
             predictor_version: str | None = None, gate: bool = False,
             current: Callable | None = None) -> dict:
    check_split('holdout' if gate else 'work', gate=gate)
    root = check_path(root or real_root(), gate=gate)
    out = check_path(out)
    inputs = Inputs(gate=gate)
    source = ledgers(root, inputs)
    if callable(predictions):
        if component != 'categorizer' or not predictor_version:
            raise ValueError('callable_requires_categorizer_and_version')
        inputs.hashes['predictor_version'] = hashlib.sha256(predictor_version.encode()).hexdigest()
        values = predictions
    else:
        values = inputs.read(predictions, 'predictions')
    base = None
    notes = []
    if component == 'categorizer':
        gold = adapters.reviewed(root,source,inputs)
        rows = adapters.categorizer(gold,values)
        if current is not None:
            base = adapters.categorizer(gold,current)
        if baseline == 'places':
            from .places import predict
            places_predictions = predict(gold,inputs)
            if places_predictions is None:
                notes.append('places_skipped_database_missing')
            else:
                base = adapters.categorizer(gold,places_predictions)
        if baseline == 'no_ml':
            base = adapters.categorizer(gold,list({'txn_id':k,**v} for k,v in adapters.no_ml(gold).items()))
    elif component == 'matcher':
        rows = adapters.matcher(root,source,values,inputs)
        if current is not None:
            base = adapters.matcher(root,source,current(root, source, inputs),inputs)
    elif component == 'extraction':
        rows = adapters.extraction(source,values)
    elif component == 'end_to_end':
        # One bundle per statement; extraction transactions, category predictions,
        # and pair predictions use the same contracts as individual adapters.
        extraction = adapters.extraction(source,[v['extraction'] for v in values])
        cats = adapters.categorizer(adapters.reviewed(root,source,inputs),[p for v in values for p in v['categories']])
        pairs = adapters.matcher(root,source,[p for v in values for p in v['pairs']],inputs)
        if len(cats) != len(source):
            raise ValueError('end_to_end_requires_all_rows_reviewed')
        rows = []
        for row in extraction:
            statement = row['group']
            relevant = [r for r in cats if adapters.statement(r)==statement]
            # Pair-connected group failures apply to every statement in that group.
            connected = {r['group'] for r in pairs if statement in r['affected_statements']}
            relevant += [r for r in pairs if r['group'] in connected]
            rows.append({**row,'group':min(connected) if connected else row['group'], 'correct':row['correct'] and all(r['correct'] for r in relevant)})
    else:
        raise ValueError('unknown_component')
    if baseline and component != 'categorizer':
        raise ValueError('baseline_requires_categorizer')
    from .taxonomy import L3_TO_REAL
    report = {'taxonomy_unmapped_classes':[k for k,v in L3_TO_REAL.items() if v is None],
              'schema':'lab-evaluate-v1','component':component,'split':'holdout' if gate else 'work',
              'seed':SEED,'bootstrap_iterations':ITERATIONS,'bootstrap_unit':'statement_or_pair_connected_statements',
              'input_sha256':inputs.hashes,'code_version':subprocess.check_output(['git','rev-parse','HEAD'],cwd=REPO,text=True).strip(),
              'code_sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in [*sorted(Path(__file__).parent.glob('*.py')), REPO/'src/finlab/bench/score.py', REPO/'src/finlab/lab/paths.py', *[REPO/'experiments/real-extract'/n for n in ('categorize.py','ledger_common.py','apply_review.py')], REPO/'experiments/statement-trial/eval_protocol.py']},
              'notes':notes,'results':summarize(rows,component,base)}
    if component == 'extraction':
        report['notes'].append('parser_reference_is_not_independent_human_gold')
    out.mkdir(parents=True,exist_ok=True)
    rendered = json.dumps(report,indent=2,ensure_ascii=False)
    (out/'report.json').write_text(rendered+'\n',encoding='utf-8')
    (out/'report.md').write_text('# Work evaluation (aggregates only)\n\n```json\n'+rendered+'\n```\n',encoding='utf-8')
    if keep_private_details:
        private = check_path(lab_root() / 'runs' / uuid4().hex / 'private')
        private.mkdir(parents=True)
        (private/'details.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows),encoding='utf-8')
    return report
