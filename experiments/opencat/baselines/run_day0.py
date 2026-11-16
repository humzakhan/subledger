"""Run Day-0 sequentially, then the shared paired scorer."""
import subprocess
import sys
from pathlib import Path
from .common import parser

def main():
    p = parser()
    a = p.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    predictions = []
    for module,system,extra in [('rerank','rerank-0.6b',['--size','0.6b']),('rerank','rerank-4b',['--size','4b']),('tfidf','tfidf',[]),('llm9b','llm9b',[])]:
        out = a.out/(system+'.jsonl')
        cmd = [sys.executable,'-m','experiments.opencat.baselines.'+module,'--set',str(a.set),'--out',str(out),*extra]
        if a.max_episodes: cmd += ['--max-episodes',str(a.max_episodes)]
        if a.resume: cmd += ['--resume']
        subprocess.run(cmd,check=True)
        predictions.append(str(out))
    subprocess.run([sys.executable,'-m','experiments.opencat.eval.score','--set',str(a.set),'--pred',*predictions,'--out',str(a.out/'scores')],check=True)
    from .report import write_report
    write_report(a.out, Path('reports/opencat/s0d-day0.md'), a.set)

if __name__ == '__main__': main()
