"""Generate one fictional statement per profile, render it, and compare to the public reference.

Usage (Ubuntu): .venv/bin/python -I run.py OUT_DIR SAMPLES_DIR [profile ...] [--seed N] [--compare]
                [--seeds K]   # also stress K extra seeds per profile (verify + render + score)
Each profile's seed is derived from (base seed, profile name), so it does not depend on
which other profiles are selected or their order.
"""
from __future__ import annotations

import argparse
import hashlib
import sys
from pathlib import Path
from statistics import mean

sys.path.insert(0, str(Path(__file__).resolve().parent))

import gen  # noqa: E402
import render  # noqa: E402

PROFILES = {
    "rbc-chequing": {
        "template": "rbc_chequing.html.j2",
        "reference": "canada/rbc/rbc-chequing-estatement-sample-en.pdf",
        "generator": "chequing", "params": {},
    },
    "rbc-visa": {
        "template": "rbc_visa.html.j2",
        "reference": "canada/rbc/rbc-visa-platinum-avion-estatement-sample-en.pdf",
        "generator": "card",
        "params": {"region": "ca", "min_floor": 1000, "min_pct": "0.03", "grace": 21, "n_range": (5, 7)},
    },
    "amex-ca-fr": {
        "template": "amex_ca_fr.html.j2",
        "reference": "canada/american-express/american-express-online-statement-sample-fr.pdf",
        "generator": "card",
        "params": {"language": "fr", "region": "ca", "min_floor": 1000, "min_pct": "0.03", "grace": 21,
                   "n_range": (6, 10)},
    },
    "chase-card": {
        "template": "chase_card.html.j2",
        "reference": "united-states/chase/chase-credit-card-sample-statement-en.pdf",
        "generator": "card",
        "params": {"region": "us", "min_floor": 2500, "min_pct": "0.01", "grace": 25, "n_range": (6, 12)},
    },
}


def profile_seed(base: int, name: str) -> int:
    return int.from_bytes(hashlib.sha256(f"{base}:{name}".encode()).digest()[:8], "big")


def make(name: str, seed: int, out_pdf: Path) -> dict:
    p = PROFILES[name]
    truth = getattr(gen, p["generator"])(seed, **p["params"])
    gen.verify(truth)
    meta = {"profile": name, "seed": seed, "generator": p["generator"],
            "params": {k: list(v) if isinstance(v, tuple) else v for k, v in p["params"].items()}}
    render.render(p["template"], truth, out_pdf, meta)
    return truth


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("out", type=Path)
    ap.add_argument("samples", type=Path)
    ap.add_argument("profiles", nargs="*")
    ap.add_argument("--seed", type=int, default=20261019)
    ap.add_argument("--compare", action="store_true")
    ap.add_argument("--seeds", type=int, default=0)
    a = ap.parse_args()
    names = a.profiles or list(PROFILES)
    results = []
    for name in names:
        p = PROFILES[name]
        pdf = a.out / f"{name}-synthetic.pdf"
        truth = make(name, profile_seed(a.seed, name), pdf)
        print(f"rendered {pdf}")
        if a.compare:
            import compare
            base = a.out / "baseline" / f"{name}-generic.pdf"
            render.render("generic.html.j2", truth, base, {"profile": name, "baseline": True})
            results.append(compare.compare(name, a.samples / p["reference"], pdf, truth, a.out, base))
            f = results[-1]["fit"]
            print(f"  overall {f['overall']:.2f} (baseline {results[-1]['baseline']['overall']:.2f}), "
                  f"amount lexemes present {results[-1]['recovery']:.0%}")
        if a.seeds:
            import compare
            scores, recs = [], []
            for k in range(a.seeds):
                s = profile_seed(a.seed + 1 + k, name)
                spdf = a.out / "seeds" / f"{name}-{k:03d}.pdf"
                t = make(name, s, spdf)
                scores.append(compare.score_pair(name, a.samples / p["reference"], spdf)["overall"])
                recs.append(compare.truth_recovery(spdf, t)[0])
            print(f"  {a.seeds} seeds: verify ok, overall mean {mean(scores):.3f} "
                  f"[{min(scores):.3f}, {max(scores):.3f}], amount lexemes min {min(recs):.0%}")
    if a.compare:
        import compare
        compare.write_report(results, a.out / "report.html")
        print(f"report {a.out / 'report.html'}")


if __name__ == "__main__":
    main()
