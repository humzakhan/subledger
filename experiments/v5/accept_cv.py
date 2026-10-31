import json, random, sys
from collections import defaultdict
from pathlib import Path
from finlab.lab.train.trainers import Trainer
from finlab.lab.synth5.core import rows
S = Path('F:/projects/finance-models-data/private/lab/v5/step0')
real = rows(S / sys.argv[1])
syn_all = rows(Path(sys.argv[2]) / 'categorizer/train.jsonl')
rng = random.Random(7); syn = rng.sample(syn_all, int(sys.argv[3]))
w = float(sys.argv[4])
stmts = sorted({r['statement_id'] for r in real})
per = defaultdict(lambda: {'real': [0, 0, 0], 'mixed': [0, 0, 0], 'synth': [0, 0, 0], 'backoff': [0, 0, 0]})
synth_model = Trainer('tfidf', {'C': 1., 'max_iter': 200, 'threshold': .5}, 42); synth_model.fit(syn, [1.] * len(syn))
for s in stmts:
    train = [r for r in real if r['statement_id'] != s]; held = [{**r, 'txn_id': r['id']} for r in real if r['statement_id'] == s]
    a = Trainer('tfidf', {'C': 1., 'max_iter': 200, 'threshold': .5}, 42); a.fit(train, [1.] * len(train))
    b = Trainer('tfidf', {'C': 1., 'max_iter': 200, 'threshold': .5}, 42); b.fit(train + syn, [1.] * len(train) + [w] * len(syn))
    preds = {name: [p['category'] for p in m.predict(held)] for name, m in (('real', a), ('mixed', b), ('synth', synth_model))}
    preds['backoff'] = [x if x is not None else y for x, y in zip(preds['real'], preds['synth'])]
    for name, ps in preds.items():
        for r, p in zip(held, ps):
            c = per[s][name]; c[0] += 1; c[1] += p == r['gold']; c[2] += p is not None
def acc(name, keys): n = sum(per[k][name][0] for k in keys); return sum(per[k][name][1] for k in keys) / n
out = {n: round(acc(n, stmts), 4) for n in ('real', 'mixed', 'synth', 'backoff')}
out['coverage'] = {n: round(sum(per[k][n][2] for k in stmts) / sum(per[k][n][0] for k in stmts), 3) for n in ('real', 'mixed', 'synth', 'backoff')}
br = random.Random(11); diffs = []
for _ in range(2000):
    ks = [br.choice(stmts) for _ in stmts]; diffs.append((acc('mixed', ks) - acc('real', ks), acc('backoff', ks) - acc('real', ks)))
m=sorted(d[0] for d in diffs); b=sorted(d[1] for d in diffs); out['mixed_ci95']=[round(m[50],4),round(m[1949],4)]; out['backoff_ci95']=[round(b[50],4),round(b[1949],4)]
out['precision']={n: round(sum(per[k][n][1] for k in stmts)/max(1,sum(per[k][n][2] for k in stmts)),3) for n in ('real','synth','backoff')}
print(json.dumps(out))
