import json,subprocess,sys
from pathlib import Path
from experiments.opencat.frozen import verify_frozen
D=Path('F:/projects/finance-models-data/opencat')
verify_frozen()
subprocess.run([sys.executable,'-m','experiments.opencat.episodes.build','--mode','train','--full-corpus','--out',str(D/'train-v1-sealed')],check=True)
verify_frozen()
subprocess.run([sys.executable,'-m','experiments.opencat.pairs.build','--set',str(D/'train-v1-sealed/train'),'--reserved',str(D/'train-v1-sealed/reserved.json'),'--out',str(D/'pairs-v1')],check=True)
