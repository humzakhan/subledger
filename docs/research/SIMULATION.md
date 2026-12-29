# Simulation: accept rules with repeat payees

Synthetic numbers only. No project data was used. Run on 2026-12-28 in about 5 seconds, 400 trials per line.

**Question.** With a 3.3% limit on error among filed rows, how often does each rule break the limit, and how many rows
does it file?

- **Raw rule:** the rule in the code today (REQ-009-31). Lowest confidence whose observed error is at or under the limit.
- **Bounded rule:** walk a fixed grid of cuts from the most confident rows down. Keep going only while an exact binomial
  test shows, with 90% confidence, that the true error is under the limit. Based on Learn then Test
  ([2110.01052](https://arxiv.org/abs/2110.01052)). The grid here is a share of the calibration rows, a small shortcut.

| Repeat payees share a hidden effect | Calibration rows | Rule | Breaks the limit | Rows filed | Files nothing |
|---|---|---|---|---|---|
| no (best possible 67%) | 300 | raw | 48% | 65% | 0% |
| no | 300 | bounded | 6% | 22% | 58% |
| no | 700 | raw | 39% | 65% | 0% |
| no | 700 | bounded | 6% | 38% | 27% |
| no | 1,700 | raw | 34% | 65% | 0% |
| no | 1,700 | bounded | 8% | 51% | 10% |
| yes (best possible 58%) | 300 | raw | 54% | 59% | 0% |
| yes | 300 | bounded | 8% | 16% | 68% |
| yes | 700 | raw | 50% | 57% | 0% |
| yes | 700 | bounded | 9% | 26% | 44% |
| yes | 1,700 | raw | 49% | 57% | 0% |
| yes | 1,700 | bounded | 12% | 39% | 20% |

**What it means.**

1. The raw rule broke the limit in 34% to 54% of trials. How far it went over is not measured here.
2. In this simulation the bounded rule stayed near its allowance, but with 300 rows it filed nothing in more than half of the trials. This suggests it
   should not be the default at that size.
3. The bounded rule stayed near its 10% allowance even when rows of one payee share an effect. The 12% at 1,700 rows is within
   the noise of 400 trials. A stronger payee effect could still break it, because the test assumes unrelated rows.

**Largest number of errors that still passes**, exact binomial, limit 3.3%, 90% confidence, one fixed threshold:

| Filed rows | 70 | 117 | 200 | 300 | 500 | 1,000 | 1,700 |
|---|---|---|---|---|---|---|---|
| Errors allowed | 0 | 1 | 2 | 5 | 10 | 25 | 46 |

**Limits.** The error curve, payee sizes and payee effect are made up. The size of each effect on real rows is unknown.
Only the direction should be used.

## Script

```python
"""Toy simulation: accept rules with repeat payees. Synthetic numbers only."""
import math, random, statistics as st
LIMIT, DELTA, TRIALS = 0.033, 0.10, 400
def sig(x): return 1/(1+math.exp(-x))
def cp_ok(e, k):                      # P(Bin(k, LIMIT) <= e) <= DELTA
    return sum(math.comb(k,i)*LIMIT**i*(1-LIMIT)**(k-i) for i in range(e+1)) <= DELTA
OK = {}
def ok(e,k):
    if (e,k) not in OK: OK[e,k] = e/k <= .033 and cp_ok(e,k)
    return OK[e,k]
def draw(n, rnd, sd):                 # rows of (confidence, chance of error); sd = payee effect
    rows=[]
    while len(rows)<n:
        u=rnd.gauss(0,sd); z=rnd.gauss(1.9,1.6)
        for _ in range(min(n-len(rows), int(rnd.paretovariate(1.1)))):
            s=z+rnd.gauss(0,.4); rows.append((s, sig(-(1.35*s+u)), u))
    return [(s, rnd.random()<p) for s,p,_ in rows]
def truth(sd, seed=1):
    r=sorted(draw(200000,random.Random(seed),sd),reverse=True); s=[-a for a,_ in r]; c=[0]
    for _,e in r: c.append(c[-1]+e)
    return s,c
import bisect
def at(T,t):
    k=bisect.bisect_right(T[0],-t); return k/len(T[0]), T[1][k]/max(k,1)
def rules(rows):
    r=sorted(rows,reverse=True); e=0; raw=None; cert=None; stop=False
    n=len(r); grid={max(1,round(n*g/100)) for g in range(20,101,5)}
    for k,(s,b) in enumerate(r,1):
        e+=b
        if e/k<=LIMIT: raw=s
        if k in grid and k>=117 and not stop:
            if ok(e,k): cert=s
            else: stop=True
    return raw,cert
for sd in (0,1.0):
    T=truth(sd); best=max((at(T,t/50) for t in range(-100,400) if at(T,t/50)[1]<=LIMIT),default=(0,0))
    print(f"payee effect {sd}: best possible coverage {best[0]:.2f}")
    for n in (300,700,1700):
        rnd=random.Random(n); out=[rules(draw(n,rnd,sd)) for _ in range(TRIALS)]
        for j,name in enumerate(("raw","bounded")):
            v=[at(T,o[j]) if o[j] is not None else (0,0) for o in out]
            print(f"  n={n} {name:8} over limit {sum(x[1]>LIMIT for x in v)/TRIALS:.0%} coverage {st.mean(x[0] for x in v):.2f} files nothing {sum(o[j] is None for o in out)/TRIALS:.0%}")
```
