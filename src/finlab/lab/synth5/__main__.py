"""Counts/metrics only; all row outputs require explicit destinations."""
import argparse
import json
from pathlib import Path
import sys
from .core import blind, gate, generate, realism, sample_raw


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest='cmd',required=True)
    g = sub.add_parser('generate')
    g.add_argument('--profile',type=Path,required=True)
    g.add_argument('--persons',type=int,required=True)
    g.add_argument('--months',type=int,required=True)
    g.add_argument('--seed',type=int,required=True)
    g.add_argument('--out',type=Path,required=True)
    g = sub.add_parser('gate'); g.add_argument('--out',type=Path,required=True); g.add_argument('--leak',type=Path); g.add_argument('--scrub',type=Path)
    for cmd in ('realism','blind-sample'):
        g = sub.add_parser(cmd)
        g.add_argument('--real',type=Path,required=True); g.add_argument('--out',type=Path,required=True); g.add_argument('--seed',type=int,required=True)
        if cmd=='blind-sample': g.add_argument('--dest',type=Path,required=True)
        else: g.add_argument('--report',type=Path)
    g = sub.add_parser('sample-raw')
    g.add_argument('--out', type=Path, required=True)
    g.add_argument('--n', type=int, default=20)
    g.add_argument('--seed', type=int, required=True)
    a = p.parse_args()
    try:
        if a.cmd=='generate': result=generate(a.profile,a.persons,a.months,a.seed,a.out)
        elif a.cmd=='sample-raw': result=sample_raw(a.out,a.n,a.seed)
        elif a.cmd=='gate': result=gate(a.out,a.leak,a.scrub)
        elif a.cmd=='blind-sample': result=blind(a.real,a.out,a.dest,a.seed)
        else:
            result=realism(a.real,a.out,a.seed)
            if a.report:
                from .core import write
                write(a.report,result)
        print(json.dumps(result,allow_nan=False,sort_keys=True))
        if a.cmd=='gate' and result['flagged']: return 1
        if a.cmd=='realism' and not (result['masked_gate'] and result['js_gate']): return 1
    except (OSError,ValueError,TypeError,KeyError,ArithmeticError,ImportError):
        print('synth5_failed: invalid input, unavailable dependency, or output refused',file=sys.stderr)
        return 2
    return 0

if __name__=='__main__': raise SystemExit(main())
