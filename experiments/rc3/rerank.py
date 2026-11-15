"""rc3 H3 (plan step 6.4): local 9B reranker over the H2 candidate list for ASKED rows. Suggest-only: it only reorders what the app shows.

Model: Qwen3.5-9B Q4_K_M via the llama.cpp b11972 server already used by bench-v1 (docs/models.md, bench/LOCAL_RUNTIME.md); no new weights.
Decoding: temperature 0, seed 0, thinking off, max 8 tokens; the answer is a candidate number.
Protocol: tune asked rows are split by grp (sha256 salt) into a fixed 25% DEV subset (prompt development) and a 75% MEASURED subset.
`--mode dev` may be run any number of times on DEV rows only. `--mode freeze` writes the frozen prompt hash. `--mode measure` refuses without
a freeze, refuses a second run, and runs the MEASURED rows once. 9B prompts/outputs/logs stay under private/lab/rc3/h3/; stdout is counts/rates only.
Run: uv run --quiet python experiments/rc3/rerank.py --mode dev|freeze|measure [--prompt v1] [--limit N]
Confirm path (suggest-only; assembled = rc2 under H0 + H3 rerank): `--mode dryrun` (tune, no ticket; must reproduce the stored H0 tune records,
top-10, candidate lists and the measured 9B prompts/picks), `--mode ticket` (asserts the freeze, writes tickets/03-assembled.json + source copies),
`--mode confirm --ticket T` (ONE H0 warm replay over the full timeline; reranks EVERY asked confirm row; base and candidate share that replay).
"""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import time
import urllib.request
from datetime import datetime, timezone
import shutil

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import harness as h  # noqa: E402
from candidates import guide_defs, replay_topk, build_lists, CHAIN  # noqa: E402

H2, H3 = h.OUT / 'h2', h.OUT / 'h3'
H0_RECS_PATH = h.OUT / 'h0' / 'replay-recs-tune-rc2-h0.json'
DATA = h.OUT.parents[2]
SERVER = DATA / 'runtime/llama.cpp/b11972/llama-server.exe'
MODEL = DATA / 'models/qwen3.5-9b/Qwen3.5-9B-Q4_K_M.gguf'
PORT = 18081
GUIDE = HERE.parents[0].parent / 'docs' / 'category-guide.md'
SALT = 'rc3-h3-dev25'
FROZEN_PROMPT_SHA = '533797c38c2ffb55e085754722ddcd817797e4e4b92d21474ac97dca9d337b7c'
FROZEN_CHAIN_SHA = '8d27a7a748413e67378c3dec977f94e185d2579b210bbc8cd927454ba850981f'
sha_file = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
SETTINGS = {v: {'temperature': 0, 'seed': 0, 'max_tokens': 8, 'chat_template_kwargs': {'enable_thinking': False}} for v in ('v1', 'v2')}
SETTINGS['v3'] = {'temperature': 0, 'seed': 0, 'max_tokens': 1500, 'chat_template_kwargs': {'enable_thinking': True}}

AMBIG = GUIDE.read_text(encoding='utf-8').split('## Ambiguity', 1)[1].strip()

SYSTEM = {
    'v1': ('You categorize one bank or credit-card transaction for a personal-finance app. You are given the raw statement descriptor and a numbered '
           'list of candidate categories with short definitions. Choose the single best category from the list. Use only the evidence shown; '
           'do not invent facts about the merchant beyond what the descriptor and common knowledge of the brand support. Answer with the '
           'candidate number only.\n\nCategory guide notes:\n' + AMBIG),
}
SYSTEM['v2'] = SYSTEM['v1'].replace('Choose the single best category from the list.', 'The first candidate is the top choice of a statistical classifier that is right about half of the time on these hard rows; keep it unless the descriptor clearly points to another candidate. Choose the single best category from the list.')
SYSTEM['v3'] = SYSTEM['v2'].replace('Answer with the candidate number only.', 'Think briefly, then finish with the candidate number only.')
USER = {
    'v1': ('Descriptor: {desc}\nAmount: {amount} ({flow})\nAccount type: {acct}\nMonth: {month}\n\nCandidates:\n{cands}\n\nBest candidate number:'),
}


USER['v2'] = USER['v3'] = USER['v1']


def prompt_sha(version: str) -> str:
    return hashlib.sha256(json.dumps({'system': SYSTEM[version], 'user': USER[version], 'settings': SETTINGS[version], 'model': MODEL.name,
                                      'order': 'candidate-list as built by candidates.build_list'}, sort_keys=True).encode()).hexdigest()


def is_dev(grp: str) -> bool:
    return int(hashlib.sha256(f'{SALT}|{grp}'.encode()).hexdigest(), 16) % 4 == 0


# ---------------------------------------------------------------- prompt


def flow_of(p: dict) -> str:
    plus = p['direction'].endswith(':+')
    card = p['account_type'] == 'credit-card'
    return 'money out (purchase/debit)' if plus == card else 'money in (credit/refund/payment)'


def render(version: str, p: dict, row: dict, defs: dict[str, str]) -> list[dict]:
    lines = []
    for i, c in enumerate(row['cand'], 1):
        tag = ' [filed for this merchant earlier]' if c in row['mem'] else ' [brand list suggests]' if c in row['prior'] and c not in row['mem'] else ''
        if version != 'v1' and i == 1 and not row['mem']:
            tag = ' [classifier top choice]' + tag
        lines.append(f'{i}. {c}: {defs[c]}{tag}')
    user = USER[version].format(desc=p['raw_description'], amount=p['amount'].lstrip('-+'), flow=flow_of(p),
                                acct='credit card' if p['account_type'] == 'credit-card' else 'chequing account', month=p['month'],
                                cands='\n'.join(lines))
    return [{'role': 'system', 'content': SYSTEM[version]}, {'role': 'user', 'content': user}]


# ---------------------------------------------------------------- server


class Server:
    def __enter__(self):
        H3.mkdir(parents=True, exist_ok=True)
        self.log = open(H3 / 'server.log', 'ab')
        self.proc = subprocess.Popen([str(SERVER), '-m', str(MODEL), '-c', '8192', '-ngl', '99', '--host', '127.0.0.1', '--port', str(PORT),
                                      '--parallel', '1', '-t', '12', '--jinja', '--no-warmup'], stdout=self.log, stderr=self.log)
        for _ in range(240):
            try:
                if urllib.request.urlopen(f'http://127.0.0.1:{PORT}/health', timeout=2).status == 200:
                    return self
            except Exception:
                time.sleep(1)
        raise RuntimeError('server did not become healthy')

    def __exit__(self, *a):
        self.proc.terminate()
        try:
            self.proc.wait(20)
        except subprocess.TimeoutExpired:
            self.proc.kill()
        self.log.close()


def ask(messages: list[dict], version: str) -> str:
    body = {'model': 'qwen3.5-9b', 'messages': messages, **SETTINGS[version]}
    req = urllib.request.Request(f'http://127.0.0.1:{PORT}/v1/chat/completions', json.dumps(body).encode(), {'Content-Type': 'application/json'})
    return json.load(urllib.request.urlopen(req, timeout=300))['choices'][0]['message']['content'] or ''


def pick_of(text: str, n: int) -> int | None:
    m = re.search(r'\d+', text)
    return int(m.group()) - 1 if m and 1 <= int(m.group()) <= n else None


def run_rows(version: str, rows: list[dict], tag: str, pool_rows: list[dict] | None = None, outdir: Path | None = None) -> list[dict]:
    defs, pool = guide_defs(), {r['id']: r for r in (pool_rows if pool_rows is not None else h.load_pool('tune'))}
    out = []
    with Server():
        for r in rows:
            msgs = render(version, pool[r['id']], r, defs)
            text = ask(msgs, version)
            i = pick_of(text, len(r['cand']))
            out.append({'id': r['id'], 'pick': r['cand'][i] if i is not None else None, 'raw': text, 'prompt': msgs})
    (outdir or H3).mkdir(parents=True, exist_ok=True)
    (outdir or H3).joinpath(f'{tag}-outputs.json').write_text(json.dumps(out), encoding='utf-8')
    return out


# ---------------------------------------------------------------- scoring


def new_sugg(row: dict, top3: list[str], pick: str | None) -> list[str]:
    """List shown after the reranker: its pick first, then the H0 suggestions (model top-3) without the pick; invalid pick -> unchanged H0."""
    return top3 if pick is None else [pick] + [c for c in top3 if c != pick]


def score_rows(rows: list[dict], outs: list[dict], top10: dict) -> dict:
    by = {o['id']: o for o in outs}
    res = []
    for r in rows:
        top3 = top10[r['id']][:3]
        s = new_sugg(r, top3, by[r['id']]['pick'])
        res.append({'id': r['id'], 'grp': r['grp'], 'h0_top1': r['h0_top1_ok'], 'h0_top3': r['h0_top3_ok'], 'h0_cost': r['h0_cost'],
                    'h3_top1': s[0] == r['gold'], 'h3_top3': r['gold'] in s[:3], 'h3_cost': h.ask_cost(r['gold'], s),
                    'in_list': r['in_list'], 'valid': by[r['id']]['pick'] is not None, 'pick': by[r['id']]['pick']})
    n = len(res)
    mean = lambda k: round(sum(x[k] for x in res) / n, 4)
    return {'asked_rows': n, 'h0_top1': mean('h0_top1'), 'h3_top1': mean('h3_top1'), 'h0_top3': mean('h0_top3'), 'h3_top3': mean('h3_top3'),
            'h0_burden_asked': round(sum(x['h0_cost'] for x in res) / n, 3), 'h3_burden_asked': round(sum(x['h3_cost'] for x in res) / n, 3),
            'gold_in_list': mean('in_list'), 'valid_pick_rate': mean('valid'),
            # share of asked rows whose top-1 CORRECTNESS flipped (right<->wrong); NOT the share where the pick differs from the model top-1
            'top1_correctness_flips': round(sum(x['h3_top1'] != x['h0_top1'] for x in res) / n, 4),
            'pick_ne_model_top1': round(sum(x['pick'] is not None and x['pick'] != top10[x['id']][0] for x in res) / n, 4)}, res


def paired(res: list[dict], all_recs: list[dict]) -> dict:
    """Paired bootstrap (CI90, clustered by grp) on the measured split: asked-row deltas and the overall (all rows, silent unchanged) deltas."""
    by = {x['id']: x for x in res}
    base = [r for r in all_recs if not is_dev(r['grp'])]  # every measured-split row; silent rows unchanged
    cand = []
    for r in base:
        x = by.get(r['id'])
        cand.append(r if x is None else dict(r, top1_ok=x['h3_top1'], top3_ok=x['h3_top3'], cost=x['h3_cost']))
    asked_b = [r for r in base if r['id'] in by]
    asked_c = [r for r in cand if r['id'] in by]
    out = {'overall_rows': len(base), 'asked_rows': len(asked_b)}
    out['asked_top1_delta'] = h.paired_delta(asked_c, asked_b, lambda r: r['top1_ok'], lambda r: r['top1_ok'])
    out['asked_top3_delta'] = h.paired_delta(asked_c, asked_b, lambda r: r['top3_ok'], lambda r: r['top3_ok'])
    out['overall_top1_delta'] = h.paired_delta(cand, base, lambda r: r['top1_ok'], lambda r: r['top1_ok'])
    out['burden_per_100_delta'] = h.paired_delta(cand, base, lambda r: r['cost'], lambda r: r['cost'])
    out['base_burden_per_100'] = round(100 * sum(r['cost'] for r in base) / len(base), 2)
    out['base_overall_top1'] = round(sum(r['top1_ok'] for r in base) / len(base), 4)
    return out


def split_rows() -> tuple[list[dict], list[dict]]:
    rows = json.loads((H2 / 'candidates-tune.json').read_text(encoding='utf-8'))
    return [r for r in rows if is_dev(r['grp'])], [r for r in rows if not is_dev(r['grp'])]


# ---------------------------------------------------------------- confirm path (assembled: rc2 under H0 + H3 suggest-only rerank)

TICKET_STAGE = 'confirm-use-3-assembled'
SRC_FILES = ('harness.py', 'rerank.py', 'candidates.py')


def frozen_state() -> dict:
    """Assert everything frozen (prompt, chain list); return the hashes to record/compare (guide, source blobs, config)."""
    fr = json.loads((H3 / 'freeze.json').read_text(encoding='utf-8'))
    assert fr['prompt'] == 'v2' and fr['prompt_sha256'] == FROZEN_PROMPT_SHA == prompt_sha('v2'), 'frozen prompt hash mismatch'
    assert sha_file(CHAIN) == FROZEN_CHAIN_SHA, 'chain list changed'
    return {'prompt': 'v2', 'prompt_sha256': FROZEN_PROMPT_SHA, 'chain_list_sha256': FROZEN_CHAIN_SHA, 'category_guide_sha256': sha_file(GUIDE),
            'blobs': {n: h.git_blob(HERE / n) for n in SRC_FILES}, 'config_sha256': h.config_hash(), 'freeze_json': fr}


def write_ticket() -> None:
    dst = h.OUT / 'tickets' / '03-assembled.json'
    if dst.exists():
        raise SystemExit('ticket exists; confirm use 3 is single-use')
    (h.OUT / 'tickets').mkdir(parents=True, exist_ok=True)
    st = frozen_state()
    t = {'stage': TICKET_STAGE, 'use': '3 of 6',
         'assembled': 'rc2 A0p under harness H0 (Chain h0=True, full-timeline warm replay) + H3 v2 9B rerank of every asked confirm row, suggest-only',
         'harness_file': 'experiments/rc3/harness.py', 'source_files': [f'experiments/rc3/{n}' for n in SRC_FILES], **st,
         'split_sha256': sha_file(h.SPLIT),
         'thresholds': {'CFG': h.CFG, 'MIN_PRIOR': h.MIN_PRIOR, 'FALLBACK_T': h.FALLBACK_T, 'COSTS': h.COSTS},
         'gates': {'precision': 0.950, 'precision_cp_lower': 0.93, 'top1': 0.88, 'top1_paired_gain_pts': 3, 'coverage': 0.78,
                   'burden_delta_ci90_upper_pct_of_base': 5},
         'written_utc': datetime.now(timezone.utc).isoformat(timespec='seconds')}
    dst.write_text(json.dumps(t, indent=1, sort_keys=True), encoding='utf-8')
    for n in SRC_FILES:
        shutil.copy2(HERE / n, dst.with_suffix(f'.{n}'))
    print(json.dumps({'ticket_sha256': sha_file(dst), 'blobs': st['blobs'], 'guide_sha256': st['category_guide_sha256']}))


def check_ticket(path: Path) -> dict:
    t = json.loads(path.read_text(encoding='utf-8'))
    st = frozen_state()
    assert t.get('stage') == TICKET_STAGE and t.get('use') == '3 of 6', 'wrong ticket stage'
    for k in ('prompt_sha256', 'chain_list_sha256', 'category_guide_sha256', 'blobs', 'config_sha256'):
        assert t[k] == st[k], f'ticket mismatch: {k}'
    return t


def evaluate(pop: list[dict], top10: dict, rows: list[dict], outs: list[dict]) -> tuple[list[dict], list[dict], dict]:
    """Base records (H0) and candidate records (H3 suggest-only: silent rows unchanged, asked rows take the reranked list), paired by id."""
    by = {o['id']: o for o in outs}
    cand = []
    for r in pop:
        o = by.get(r['id'])
        if o is None:
            cand.append(r)
            continue
        s = new_sugg(r, top10[r['id']][:3], o['pick'])
        cand.append(dict(r, top1=s[0], top1_ok=s[0] == r['gold'], top3_ok=r['gold'] in s[:3], cost=h.ask_cost(r['gold'], s)))
    extra = {'asked_rows': len(outs), 'parse_fallbacks': sum(o['pick'] is None for o in outs),
             'pick_ne_model_top1': sum(o['pick'] is not None and o['pick'] != top10[o['id']][0] for o in outs)}
    return pop, cand, extra


def cp_low(k: int, n: int) -> float:
    from scipy.stats import beta
    return float(beta.ppf(0.025, k, n - k + 1)) if k else 0.


def confirm_report(base: list[dict], cand: list[dict], extra: dict) -> dict:
    n = len(base)
    sil = sum(r['action'] == 'silent' for r in base)
    ok = sum(r['correct'] for r in base)
    assert sil == sum(r['action'] == 'silent' for r in cand) and ok == sum(r['correct'] for r in cand), 'suggest-only violated'
    b1, c1 = sum(r['top1_ok'] for r in base), sum(r['top1_ok'] for r in cand)
    bb, cb = sum(r['cost'] for r in base), sum(r['cost'] for r in cand)
    ab = [r for r in base if r['action'] == 'ask']
    ac = [r for r in cand if r['action'] == 'ask']
    pp = h.paired_pr(cand, base)
    rep = {'rows': n, 'month3plus_rows': sum(r['m3'] for r in base), 'groups': len({r['grp'] for r in base}),
           'base': h.block(base), 'candidate': h.block(cand), 'paired_cand_minus_base': pp,
           'asked_top1_delta': h.paired_delta(ac, ab, lambda r: r['top1_ok'], lambda r: r['top1_ok']),
           'asked_top3_delta': h.paired_delta(ac, ab, lambda r: r['top3_ok'], lambda r: r['top3_ok']), 'h3': extra}
    g = {'silent_coverage': sil / n, 'silent_precision': ok / sil if sil else None, 'silent_precision_cp_lower95_2sided': cp_low(ok, sil),
         'top1_candidate': c1 / n, 'top1_base': b1 / n, 'top1_paired_gain_pts': 100 * (c1 - b1) / n, 'top1_gain_ci90': pp['top1']['ci90'],
         'burden_per_100_base': 100 * bb / n, 'burden_per_100_candidate': 100 * cb / n, 'burden_delta_pct_of_base': 100 * (cb - bb) / bb,
         'burden_delta_ci90_pct_of_base': pp['burden_rel_pct']['ci90']}
    rep['gates'] = g
    rep['verdicts'] = {'precision>=0.950': g['silent_precision'] >= 0.950, 'precision_lb>=0.93': g['silent_precision_cp_lower95_2sided'] >= 0.93,
                       'top1>=0.88': g['top1_candidate'] >= 0.88, 'top1_gain>=+3pts': g['top1_paired_gain_pts'] >= 3,
                       'coverage>=0.78': g['silent_coverage'] >= 0.78, 'burden_ci90_upper<=+5%': g['burden_delta_ci90_pct_of_base'][1] <= 5}
    return rep


def replay_and_rerank(scope: str, workers: int, outdir: Path):
    """scope 'tune' (dry run) or 'all' (confirm). One H0 replay; EVERY asked row of the evaluated population is reranked."""
    outdir.mkdir(parents=True, exist_ok=True)
    recs, top10, secs = replay_topk(workers, scope)
    (outdir / 'replay-recs-h0.json').write_text(json.dumps(recs), encoding='utf-8')  # saved before anything can fail downstream
    (outdir / 'top10.json').write_text(json.dumps(top10), encoding='utf-8')
    pool_rows = h.load_pool(scope)
    pop = [r for r in recs if r['sp'] == {'tune': 'tune', 'all': 'confirm'}[scope]]
    assert all(r['top1'] == top10[r['id']][0] for r in pop if r['action'] == 'ask'), 'top10[0] != recorded top1'
    rows = build_lists(recs, top10, pool_rows, {r['id'] for r in pop})
    assert len(rows) == sum(r['action'] == 'ask' for r in pop)
    outs = run_rows('v2', rows, 'rerank', pool_rows, outdir)
    return recs, pop, top10, {'replay_seconds': secs}, rows, outs


def dryrun(workers: int) -> None:
    """Tune, no ticket: the confirm code path must reproduce stored H0 tune records, top-10, candidate lists and the measured 9B prompts/picks."""
    t0 = time.time()
    frozen_state()
    out = H3 / 'dryrun'
    recs, pop, top10, info, rows, outs = replay_and_rerank('tune', workers, out)
    old = json.loads(H0_RECS_PATH.read_text(encoding='utf-8'))
    new = json.loads(json.dumps(recs))
    chk = {'h0_records_total': len(old), 'h0_records_identical_all_fields': sum(a == b for a, b in zip(new, old)) if len(new) == len(old) else -1,
           'top10_identical': top10 == json.loads((H2 / 'top10-tune.json').read_text(encoding='utf-8')),
           'candidate_lists_identical': json.loads(json.dumps(rows)) == json.loads((H2 / 'candidates-tune.json').read_text(encoding='utf-8'))}
    meas = {o['id']: o for o in json.loads((H3 / 'measured-outputs.json').read_text(encoding='utf-8'))}
    mine = {o['id']: o for o in outs}
    chk |= {'measured_rows': len(meas), 'measured_prompts_identical': sum(mine[i]['prompt'] == o['prompt'] for i, o in meas.items()),
            'measured_picks_identical': sum(mine[i]['pick'] == o['pick'] for i, o in meas.items()),
            'measured_raw_identical': sum(mine[i]['raw'] == o['raw'] for i, o in meas.items())}
    base, cand, extra = evaluate(pop, top10, rows, outs)
    chk['smoke_report_rows'] = confirm_report(base, cand, extra)['rows']
    chk['pass'] = (chk['h0_records_identical_all_fields'] == len(old) and chk['top10_identical'] and chk['candidate_lists_identical']
                   and chk['measured_prompts_identical'] == chk['measured_picks_identical'] == chk['measured_rows'])
    chk['seconds'] = round(time.time() - t0, 1)
    (out / 'dryrun.json').write_text(json.dumps(chk, indent=1), encoding='utf-8')
    print(json.dumps(chk), flush=True)


def confirm(workers: int, ticket: Path | None) -> None:
    if ticket is None:
        raise SystemExit('--ticket required')
    check_ticket(ticket)  # asserts chain list / prompt / guide / source blobs / config BEFORE any confirm row is read
    out = H3 / 'confirm03'
    if (out / 'confirm-03.json').exists():
        raise SystemExit('confirm use 3 already spent')
    t0 = time.time()
    recs, pop, top10, info, rows, outs = replay_and_rerank('all', workers, out)
    base, cand, extra = evaluate(pop, top10, rows, outs)
    rep = confirm_report(base, cand, extra) | {'confirm_use': '3 of 6 (assembled)', 'ticket': ticket.name, 'ticket_sha256': sha_file(ticket), **info,
                                              'runtime_seconds': round(time.time() - t0, 1)}
    (out / 'confirm-03.json').write_text(json.dumps(rep, indent=1), encoding='utf-8')
    print(json.dumps(rep), flush=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument('--mode', choices=('dev', 'freeze', 'measure', 'dryrun', 'ticket', 'confirm'), required=True)
    ap.add_argument('--prompt', default='v1')
    ap.add_argument('--limit', type=int)
    ap.add_argument('--ticket', type=Path)
    ap.add_argument('--workers', type=int, default=20)
    a = ap.parse_args()
    H3.mkdir(parents=True, exist_ok=True)
    if a.mode == 'dryrun':
        return dryrun(a.workers)
    if a.mode == 'ticket':
        return write_ticket()
    if a.mode == 'confirm':
        return confirm(a.workers, a.ticket)
    dev, meas = split_rows()
    top10 = json.loads((H2 / 'top10-tune.json').read_text(encoding='utf-8'))
    allrecs = json.loads((h.OUT / 'h0' / 'replay-recs-tune-rc2-h0.json').read_text(encoding='utf-8'))
    freeze_path = H3 / 'freeze.json'
    if a.mode == 'freeze':
        if freeze_path.exists():
            raise SystemExit('already frozen')
        fr = {'prompt': a.prompt, 'prompt_sha256': prompt_sha(a.prompt), 'rerank_py_sha256': sha_file(__file__), 'guide_sha256': sha_file(GUIDE),
              'dev_rows': len(dev), 'measured_rows': len(meas), 'time': time.strftime('%Y-%m-%dT%H:%M:%S')}
        freeze_path.write_text(json.dumps(fr, indent=1), encoding='utf-8')
        print(json.dumps(fr))
        return
    t0 = time.time()
    if a.mode == 'dev':
        if freeze_path.exists():
            raise SystemExit('frozen: dev runs are closed')
        rows = dev[:a.limit] if a.limit else dev
        outs = run_rows(a.prompt, rows, f'dev-{a.prompt}')
        rep, res = score_rows(rows, outs, top10)
        rep |= {'prompt': a.prompt, 'prompt_sha256': prompt_sha(a.prompt), 'split': 'dev25', 'seconds': round(time.time() - t0, 1)}
        (H3 / f'dev-{a.prompt}.json').write_text(json.dumps(rep, indent=1), encoding='utf-8')
    else:
        fr = json.loads(freeze_path.read_text(encoding='utf-8'))
        assert fr['prompt_sha256'] == prompt_sha(fr['prompt']), 'prompt changed after freeze'
        assert fr['rerank_py_sha256'] == sha_file(__file__), 'rerank.py changed after freeze'
        assert fr.get('guide_sha256', sha_file(GUIDE)) == sha_file(GUIDE), 'category guide changed after freeze'
        if (H3 / 'measured.json').exists():
            raise SystemExit('measured split already run (measure once)')
        outs = run_rows(fr['prompt'], meas, 'measured')
        rep, res = score_rows(meas, outs, top10)
        rep |= {'prompt': fr['prompt'], 'prompt_sha256': fr['prompt_sha256'], 'split': 'measured75', 'seconds': round(time.time() - t0, 1)}
        rep['paired_vs_h0'] = paired(res, allrecs)
        (H3 / 'measured.json').write_text(json.dumps(rep, indent=1), encoding='utf-8')
    print(json.dumps(rep), flush=True)


if __name__ == '__main__':
    main()
