"""rc3 S0 report: assemble private/lab/rc3/pilot/baselines.json and reports/rc3/pilot.md ("S0 baselines") from the run outputs. Counts only.
Run: uv run --quiet python experiments/rc3/s0_report.py
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LAB = Path('F:/projects/finance-models-data/private/lab/rc3')
REPORT = ROOT / 'reports/rc3/pilot.md'
f = lambda x: '-' if x is None else (f'{x:.3f}' if isinstance(x, float) and x <= 1.5 else str(x))
ci = lambda c: '-' if not c else f'{c[0]:.3f}-{c[1]:.3f}'


def row(label: str, a: dict) -> str:
    if not a.get('rows'):
        return f'| {label} | 0 | | | | | | | | | | |'
    return (f"| {label} | {a['rows']} | {f(a['s_seen_key_share'])} | {f(a['seen_coverage'])} | {f(a['unseen_coverage_u'])} | {f(a['silent_coverage'])} "
            f"({ci(a['silent_coverage_ci95'])}) | {f(a['silent_precision'])} (cp lb {f(a['silent_precision_cp_lower95'])}) | "
            f"{f(a['top1_incl_suggestions'])} | {f(a['top1_incl_suggestions_unseen'])} | {f(a['top3_on_asked'])} | {a['burden_per_100']} ({ci(a['burden_per_100_ci95'])}) | {a['asks']} |")


HEAD = ('| population | rows | s | seen cov | unseen u | silent cov (CI95) | silent precision | top-1 incl. sugg. | top-1 unseen | top-3 asked | burden/100 (CI95) | asks |\n'
        '| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |')


def main() -> None:
    base = json.loads((LAB / 'baseline-tune.json').read_text(encoding='utf-8'))
    g1 = json.loads((LAB / 'g1.json').read_text(encoding='utf-8'))
    split = json.loads((LAB / 'split.json').read_text(encoding='utf-8'))
    conf_p = LAB / 'confirm-use-01.json'
    conf = json.loads(conf_p.read_text(encoding='utf-8')) if conf_p.exists() else None
    ticket = LAB / 'tickets/01-baseline.json'
    import hashlib
    out = {'g1': g1, 'split': {k: v for k, v in split.items() if k != 'rows'} | {'sha256': (LAB / 'split.sha256.txt').read_text().strip()},
           'tune': base, 'confirm_use_1': conf, 'ticket_sha256': hashlib.sha256(ticket.read_bytes()).hexdigest() if ticket.exists() else None}
    (LAB / 'pilot').mkdir(exist_ok=True)
    (LAB / 'pilot/baselines.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
    cv, cs = base['tune_cv_grouped'], base['cold_start_month1']
    L = ['# rc3 pilot (S0): counts only', '', '## S0 baselines', '',
         'Counts and rates only; no descriptions, merchants, amounts or row ids. Source: `private/lab/rc3/pilot/baselines.json`.', '',
         f"- G1 (1,294 rc2 rows, frozen folds): **{g1['status']}**, unseen coverage {g1['unseen_coverage']}, precision {g1['precision']}.",
         f"- Split: cut {split['cut_date']}, split sha256 `{out['split']['sha256']}`; matcher pairs crossing the cut moved to confirm: {split['pairs_crossing_cut_moved']} of {split['matcher_pairs_found']} found.",
         '', '### Tune: grouped-by-mk2 CV (all held-out rows unseen)', '',
         '| method | rows | coverage (CI95) | precision (CI95) | CP lb95 | top-1 incl. sugg. |', '| --- | --- | --- | --- | --- | --- |']
    m = cv['rc2_method']
    L.append(f"| rc2 | {m['rows']} | {f(m['coverage'])} ({ci(m['coverage_ci95'])}) | {f(m['precision'])} ({ci(m['precision_ci95'])}) | {f(m['precision_cp_lower95'])} | {f(m['top1_incl_suggestions'])} |")
    mo = cv['memory_only']
    L.append(f"| memory-only | {mo['rows']} | {f(mo['coverage'])} | {f(mo['precision'])} | {f(mo['precision_cp_lower95'])} | - |")
    L += ['', '### Tune: forward-chained warm replay', '', HEAD]
    for meth in ('rc2', 'memory'):
        for pop, lab in (('overall', 'overall'), ('month3plus', 'month 3+')):
            L.append(row(f'{meth} {lab}', base['tune_replay'][meth][pop]))
    L += ['', '### Tune: month-1 cold start (first statement per account, empty memory, grouped-CV model)', '',
          '| rows | silent coverage | precision (cp lb95) | top-1 incl. sugg. |', '| --- | --- | --- | --- |',
          f"| {cs['rows']} | {f(cs['silent_coverage'])} | {f(cs['silent_precision'])} ({f(cs['silent_precision_cp_lower95'])}) | {f(cs['top1_incl_suggestions'])} |"]
    if conf:
        L += ['', '### Confirm use 1 of 6 (baseline, rc2 method, aggregates only)', '', f"Ticket sha256 `{out['ticket_sha256']}`.", '', HEAD]
        for pop, lab in (('overall', 'confirm overall'), ('month3plus', 'confirm month 3+')):
            L.append(row(lab, conf['confirm'][pop]))
    lp = LAB / 'levers-paired.json'
    if lp.exists():
        lv = json.loads(lp.read_text(encoding='utf-8'))
        out['levers_paired'] = lv
        (LAB / 'pilot/baselines.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
        d, r = lv['replay'], lv['replay']['rules']
        L += ['', '### Tune: levers hook (paired base vs levers, same folds and replay; levers.py as authored, not re-tuned)', '',
              '| view | base | levers | delta pts (CI90) |', '| --- | --- | --- | --- |',
              f"| grouped-CV unseen coverage | {f(lv['cv_grouped']['base']['coverage'])} | {f(lv['cv_grouped']['levers']['coverage'])} | {lv['cv_grouped']['unseen_coverage_delta']['delta_points']} ({lv['cv_grouped']['unseen_coverage_delta']['ci90']}) |",
              f"| replay overall silent coverage | {f(d['base']['overall']['silent_coverage'])} | {f(d['levers']['overall']['silent_coverage'])} | {d['overall_coverage_delta']['delta_points']} ({d['overall_coverage_delta']['ci90']}) |",
              f"| replay month 3+ silent coverage | {f(d['base']['month3plus']['silent_coverage'])} | {f(d['levers']['month3plus']['silent_coverage'])} | {d['month3plus_coverage_delta']['delta_points']} ({d['month3plus_coverage_delta']['ci90']}) |",
              f"| replay overall silent precision | {f(d['base']['overall']['silent_precision'])} | {f(d['levers']['overall']['silent_precision'])} | |",
              f"| replay overall burden/100 | {d['base']['overall']['burden_per_100']} | {d['levers']['overall']['burden_per_100']} | |", '',
              'Rule fires (correct/fires): CV ' + ', '.join(f"{k} {v['correct']}/{v['fires']}" for k, v in lv['cv_grouped']['rules'].items())
              + '; replay ' + ', '.join(f"{k} {v['correct']}/{v['fires']}" for k, v in r.items()) + '. Memory preempts most rule hits in replay.']
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text('\n'.join(L) + '\n', encoding='utf-8')
    print('written', REPORT)


if __name__ == '__main__':
    main()
