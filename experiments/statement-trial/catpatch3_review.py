"""Bounded source and model-card inventory, not a project test suite."""
import ast,json,subprocess,importlib.metadata as md
from catpatch3_setup import ROOT,HERE,write,sha
for p in HERE.glob('catpatch3_*.py'):ast.parse(p.read_text(encoding='utf-8-sig'),filename=str(p))
readme=(ROOT/'models/multilingual-e5-small/README.md').read_text()
for phrase in ['license:','prefix','classification','average_pool','query:','model size']:
    at=readme.find(phrase)
    if at>=0:print(readme[max(0,at-80):at+280].replace('\n',' '))
write(ROOT/'reports/packages_after.json',{d.metadata['Name']:d.version for d in md.distributions()})
print('authored syntax parsed; no unit tests or project-wide checks',flush=True)
