"""rc2.1 household scoring for a fresh set: H0 warm replay + H3 9B rerank (suggest-only), counts and rates only.

rc2.1 = rc2 household categorizer + H0 harness (memory provenance, confirmed-only calibration) + H3 local 9B reranker, packaged and
pinned in private/lab/models/rc2.1/RC21.json (see experiments/fresh/package_rc21.py). The code that runs is the pinned rc3 code
(experiments/rc3/{harness,candidates,rerank}.py) imported unchanged; this module only builds the row population and the report.

Semantics (identical to confirm ticket 03, reports/rc3/confirm-03.md):
  * ONE H0 warm replay over the whole timeline (`candidates.TopKChain`, h0=True, rc2 A0p). Each month is fitted on EARLIER months only, with the
    labels the app would hold (gold for asked rows, its own output for silent rows); memory updates in date order. Base = rc2.1 without rerank.
  * Every ASKED evaluated row is reranked by the frozen H3 v2 prompt (temperature 0, seed 0). Candidate = the same replay with the asked rows'
    suggestion list reordered (pick first, then the model top-3). Silent rows are unchanged, so precision/coverage are identical by construction.
  * Paired by row id; cluster bootstrap CI90 by merchant key (`grp`) with the harness seed (harness.SEED = 20261114, 1,000 draws).

Warm-up rows (the only non-fresh rows the replay uses): ALL usable rows of private/lab/rc3/pool.jsonl, i.e. the rc2 fit rows (train + dev, source
`work`/`dev`) and the SPENT rc1 holdout (source `holdout`, scored once and cleared for rc3+ training by plan D6; the same rows confirm ticket 03
replayed). `warmup_rows` asserts: sources are within {work, dev, holdout}, the rc1 holdout has a score.json (spent), no pool statement belongs to
any registered fresh set, and every fresh row is later than the latest pool date and not already in the pool. Earlier SPENT fresh sets are NOT
added as warm-up (a later release may). Fresh rows with gold `unsure` are excluded from the replay (the pool does the same: usable = gold != unsure);
they are counted in the report. The replay is initialised with the pool rows only, never with fresh rows.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import sys
import time

from common import LABELS, REPO, earlier_sets, read_csv, roots, sha_file, statement_tokens

sys.path.insert(0, str(REPO / 'experiments' / 'rc3'))  # harness, candidates, rerank, pool (pinned by RC21.json)
ALLOWED_POOL_SOURCES = {'work', 'dev', 'holdout'}


def modules():
    """(harness, candidates, rerank, pool): heavy imports, deferred so register/pack/freeze stay light."""
    import candidates as cand
    import harness as h
    import pool as rc3_pool
    import rerank as rr
    return h, cand, rr, rc3_pool


# ---------------------------------------------------------------- rows


def warmup_rows(lab: Path) -> tuple[list[dict], dict]:
    """The usable pool rows (all of them) with the leakage assertions of the module docstring; returns (rows, counts-only description)."""
    h, *_ = modules()
    rows = h.load_pool('all')
    sources = Counter(r['source'] for r in rows)
    if set(sources) - ALLOWED_POOL_SOURCES:
        raise ValueError('pool_source')
    if not (lab / 'holdout' / 'rc1' / 'score.json').is_file():
        raise ValueError('rc1_holdout_not_spent')  # the holdout rows in the pool are usable only because rc1 is scored
    blocked = {tok for reg in earlier_sets(lab).values() for s in reg['statements'] for tok in statement_tokens(s)}
    if any(r['statement_id'] in blocked for r in rows):
        raise ValueError('pool_contains_fresh_statement')
    if len({r['id'] for r in rows}) != len(rows):
        raise ValueError('pool_duplicate_ids')
    return rows, {'rows': len(rows), 'by_source': dict(sources), 'first_date': min(r['date'] for r in rows),
                  'last_date': max(r['date'] for r in rows), 'statements': len({r['statement_id'] for r in rows}),
                  'rc1_holdout_spent': True, 'earlier_fresh_sets_added': 0}


def fresh_rows(queue: list[dict], pool: list[dict], statements: set[str]) -> tuple[list[dict], int]:
    """Pool-schema rows (as pool.holdout_row) for the reviewed fresh queue, source `fresh`, sp `fresh`; gold `unsure` rows are dropped and counted."""
    h, _cand, _rr, rc3_pool = modules()
    ids = {r['id'] for r in pool}
    last = max(r['date'] for r in pool)
    out, unsure = [], 0
    for q in queue:
        if q['corrected_category'] not in LABELS:
            raise ValueError('gold_labels')
        if q['statement_id'] not in statements:
            raise ValueError('statement_not_registered')
        if h.merchant_key_v2(q['raw_description']) != q['mk2']:
            raise ValueError('mk2_mismatch')
        r = rc3_pool.holdout_row(q)
        if not r['date']:
            raise ValueError('row_date_missing')
        if r['id'] in ids:
            raise ValueError('fresh_row_in_pool')
        if r['date'] <= last:
            raise ValueError('fresh_row_not_after_pool')  # a fresh row must sort after every warm-up row or warm-up rows would train on it
        if not r['usable']:
            unsure += 1
            continue
        r['source'] = 'fresh'
        out.append(r)
    if len({r['id'] for r in out}) != len(out):
        raise ValueError('fresh_duplicate_ids')
    first: dict = defaultdict(dict)
    for r in pool + out:
        d = first[r['account']]
        d[r['statement_id']] = min(d.get(r['statement_id'], '9'), r['date'])
    rank = {(a, sid): i for a, d in first.items() for i, (sid, _) in enumerate(sorted(d.items(), key=lambda kv: (kv[1], kv[0])))}
    if any((rank[(r['account'], r['statement_id'])] >= 2) != r['m3'] for r in pool):
        raise ValueError('pool_m3_changed')
    for r in out:
        r['sp'], r['grp'], r['m3'], r['rule'] = 'fresh', r['mk2'], rank[(r['account'], r['statement_id'])] >= 2, (None, None)
    return out, unsure


# ---------------------------------------------------------------- replay + rerank


def assert_frozen(h3_dir: Path | None) -> None:
    """Prompt, chain list and guide are the frozen H3 assets (as rerank.frozen_state, without the tune-only freeze.json)."""
    _h, _cand, rr, _p = modules()
    if rr.prompt_sha('v2') != rr.FROZEN_PROMPT_SHA or sha_file(rr.CHAIN) != rr.FROZEN_CHAIN_SHA:
        raise ValueError('frozen_h3_changed')
    if h3_dir is not None:
        packaged = json.loads((h3_dir / 'prompt-v2.json').read_text(encoding='utf-8'))
        if packaged['prompt_sha256'] != rr.FROZEN_PROMPT_SHA or sha_file(rr.GUIDE) != sha_file(h3_dir / 'category-guide.md'):
            raise ValueError('frozen_h3_changed')
    if rr.MODEL.name != 'Qwen3.5-9B-Q4_K_M.gguf' or rr.SETTINGS['v2'] != {'temperature': 0, 'seed': 0, 'max_tokens': 8,
                                                                        'chat_template_kwargs': {'enable_thinking': False}}:
        raise ValueError('frozen_h3_changed')


def replay_and_rerank(chain_rows: list[dict], init_rows: list[dict], eval_ids: set[str], workers: int, outdir: Path) -> dict:
    """One H0 replay over chain_rows (initialised with init_rows only), rerank every asked row of eval_ids; per-row artifacts to outdir."""
    h, cand, rr, _p = modules()
    outdir.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    with ProcessPoolExecutor(workers, initializer=cand._winit_k, initargs=('pool', init_rows, False)) as ex:
        chain = cand.TopKChain(chain_rows, 'rc2', ex, h0=True)
        recs = chain.run()
    top10 = chain.top10
    replay_seconds = round(time.time() - t0, 1)
    (outdir / 'replay-recs-h0.json').write_text(json.dumps(recs), encoding='utf-8')  # saved before anything can fail downstream
    (outdir / 'top10.json').write_text(json.dumps(top10), encoding='utf-8')
    pop = [r for r in recs if r['id'] in eval_ids]
    if len(pop) != len(eval_ids) or any(r['top1'] != top10[r['id']][0] for r in pop if r['action'] == 'ask'):
        raise ValueError('replay_population')
    lists = cand.build_lists(recs, top10, chain_rows, eval_ids)
    if len(lists) != sum(r['action'] == 'ask' for r in pop):
        raise ValueError('candidate_lists')
    saved_h3 = rr.H3
    rr.H3 = outdir  # server.log goes next to the other per-row artifacts, not into the shared rc3/h3 folder
    try:
        outs = rr.run_rows('v2', lists, 'rerank', chain_rows, outdir)
    finally:
        rr.H3 = saved_h3
    base, cand_recs, extra = rr.evaluate(pop, top10, lists, outs)
    return {'recs': recs, 'top10': top10, 'pop': pop, 'lists': lists, 'outs': outs, 'base': base, 'cand': cand_recs, 'extra': extra,
            'replay_seconds': replay_seconds}


def household_report(base: list[dict], cand_recs: list[dict], extra: dict) -> dict:
    """Counts and rates: the requested summary plus rerank.confirm_report (plan-section-7 verdicts removed: they do not apply to a fresh set)."""
    _h, _c, rr, _p = modules()
    if not base:
        raise ValueError('no_rows')
    rep = rr.confirm_report(base, cand_recs, extra)
    rep.pop('verdicts')
    b, c, pp = rep['base'], rep['candidate'], rep['paired_cand_minus_base']
    summary = {
        'rows': rep['rows'], 'asked_rows': b['asks'], 'merchant_clusters': rep['groups'],
        'top1_incl_suggestions': {'base_without_rerank': b['top1_incl_suggestions'], 'with_rerank': c['top1_incl_suggestions'],
                                  'paired_delta_pts': pp['top1']['delta'], 'ci90': pp['top1']['ci90']},
        'asked_top1': {'base': b['top1_on_asked'], 'with_rerank': c['top1_on_asked'], 'paired_delta': rep['asked_top1_delta']},
        'asked_top3_pick_first': {'base': b['top3_on_asked'], 'with_rerank': c['top3_on_asked'], 'paired_delta': rep['asked_top3_delta']},
        'burden_per_100': {'base': b['burden_per_100'], 'with_rerank': c['burden_per_100'], 'paired_delta': pp['burden_per_100'],
                           'paired_delta_rel_pct_of_base': pp['burden_rel_pct']},
        'silent': {'coverage': b['silent_coverage'], 'precision': b['silent_precision'], 'cp_lower95_two_sided': rep['gates']['silent_precision_cp_lower95_2sided'],
                   'by_source': b['by_source'], 'unchanged_by_rerank': True},
        'parse_fallbacks': extra['parse_fallbacks'], 'pick_differs_from_model_top1': extra['pick_ne_model_top1']}
    return {'summary': summary, 'detail': rep}


def score_fresh(lab: Path, pack: Path, register: dict, workers: int = 20) -> dict:
    """The rc2.1 household block of a fresh score: warm replay over pool + the set's reviewed rows, evaluated on the fresh rows only."""
    h, _cand, _rr, _p = modules()
    data, _real, _lab = roots()
    if Path(h.ca.DATA).resolve() != data.resolve():
        raise ValueError('data_root_mismatch')  # the pinned rc3 code reads the default data root
    pool, warm = warmup_rows(lab)
    statements = {tok for s in register['statements'] for tok in statement_tokens(s)}
    fresh, unsure = fresh_rows(read_csv(pack / 'category-queue.csv'), pool, statements)
    if not fresh:
        raise ValueError('no_usable_fresh_rows')
    res = replay_and_rerank(pool + fresh, pool, {r['id'] for r in fresh}, workers, pack / 'rc21')
    rep = household_report(res['base'], res['cand'], res['extra'])
    return {'warmup': warm, 'fresh_rows_replayed': len(fresh), 'fresh_rows_unsure_excluded': unsure,
            'replay_seconds': res['replay_seconds'], **rep}


# ---------------------------------------------------------------- tune dry run


def tune_dry_run(workers: int = 20, outdir: Path | None = None) -> dict:
    """The same replay/rerank/report code on TUNE rows (rc2.1 scored on a population it already saw, nothing under private/lab/fresh/).

    Compares with the stored tune artifacts: H0 records, top-10, candidate lists, the measured 9B prompts/picks, and the paired measured-75% numbers
    of reports/rc3/h3.md (overall top-1 87.6 -> 91.9). Returns counts and rates."""
    h, _cand, rr, _p = modules()
    data, _real, _lab = roots()
    if Path(h.ca.DATA).resolve() != data.resolve():
        raise ValueError('data_root_mismatch')
    t0 = time.time()
    assert_frozen(None)
    rows = h.load_pool('tune')
    out = outdir or (h.OUT / 'h3' / 'rc21-dryrun')
    res = replay_and_rerank(rows, rows, {r['id'] for r in rows}, workers, out)
    recs, top10, lists, outs = res['recs'], res['top10'], res['lists'], res['outs']
    old = json.loads(rr.H0_RECS_PATH.read_text(encoding='utf-8'))
    meas_old = {o['id']: o for o in json.loads((rr.H3 / 'measured-outputs.json').read_text(encoding='utf-8'))}
    mine = {o['id']: o for o in outs}
    chk = {'h0_records_total': len(old),
           'h0_records_identical_all_fields': sum(a == b for a, b in zip(json.loads(json.dumps(recs)), old)) if len(recs) == len(old) else -1,
           'top10_identical': top10 == json.loads((rr.H2 / 'top10-tune.json').read_text(encoding='utf-8')),
           'candidate_lists_identical': json.loads(json.dumps(lists)) == json.loads((rr.H2 / 'candidates-tune.json').read_text(encoding='utf-8')),
           'measured_rows': len(meas_old),
           'measured_prompts_identical': sum(mine[i]['prompt'] == o['prompt'] for i, o in meas_old.items()),
           'measured_picks_identical': sum(mine[i]['pick'] == o['pick'] for i, o in meas_old.items()),
           'measured_raw_identical': sum(mine[i]['raw'] == o['raw'] for i, o in meas_old.items())}
    measured = [r for r in lists if not rr.is_dev(r['grp'])]
    m_rep, m_res = rr.score_rows(measured, outs, top10)
    paired = rr.paired(m_res, recs)
    stored = json.loads((rr.H3 / 'measured.json').read_text(encoding='utf-8'))
    chk['measured75_paired_identical_to_h3_report'] = paired == stored['paired_vs_h0']
    chk['measured75'] = {'overall_top1_base': paired['base_overall_top1'], 'overall_top1_delta_pts': paired['overall_top1_delta'],
                         'overall_rows': paired['overall_rows'], 'asked_rows': paired['asked_rows'],
                         'asked_top1': [m_rep['h0_top1'], m_rep['h3_top1']], 'burden_per_100_delta': paired['burden_per_100_delta'],
                         'stored_overall_top1_base': stored['paired_vs_h0']['base_overall_top1']}
    chk['all_tune_report'] = household_report(res['base'], res['cand'], res['extra'])['summary']
    chk['pass'] = (chk['h0_records_identical_all_fields'] == len(old) and chk['top10_identical'] and chk['candidate_lists_identical']
                   and chk['measured_prompts_identical'] == chk['measured_picks_identical'] == chk['measured_rows']
                   and chk['measured75_paired_identical_to_h3_report'])
    chk['replay_seconds'] = res['replay_seconds']
    chk['seconds'] = round(time.time() - t0, 1)
    (out / 'dryrun-rc21.json').write_text(json.dumps(chk, indent=1), encoding='utf-8')
    return chk
