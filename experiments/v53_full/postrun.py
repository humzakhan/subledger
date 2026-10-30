"""Post-training download/convert reuse. Never creates a training job or server."""
import sys
from pathlib import Path
from finlab.train import together as t
RUN=Path('F:/projects/finance-models-data/training/v53-full-20261029')

def main(stage):
 t.require(stage in ('download','convert'),'download/convert only')
 t.require(any(e['action']=='job-created' and e.get('job')=='full-4b' for e in t.history(RUN)),'No completed full job recorded')
 path=Path(__file__).resolve().parents[1]/'v53'/f'pilot_{stage}.py'
 text=path.read_text().replace('from pilot import RUN','')
 if stage=='download':
  text=text.replace('pilot-4b','full-4b').replace("True,True,'4',None,kind,False","False,True,'20',None,kind,False")
 else: text=text.replace('pilot-f16.gguf','full-f16.gguf')
 namespace={'RUN':RUN,'__name__':'postrun_reused','__file__':str(path)}
 exec(compile(text,str(path),'exec'),namespace)
 namespace['main']()

if __name__=='__main__': main(sys.argv[1])
