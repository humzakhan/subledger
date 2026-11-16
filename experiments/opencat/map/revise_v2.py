from pathlib import Path
import re,yaml,json,ast,urllib.request,hashlib
H=Path('experiments/opencat/map'); text=Path('reports/opencat/s2b-audit.md').read_text(encoding='utf-8'); blocks=[yaml.safe_load(x) for x in re.findall(r'```yaml\n(.*?)```',text,re.S)]
for s,b,n in zip(('delaware','dc','ct','la'),blocks,(39,120,93,74)):
 d=yaml.safe_load((H/f'{s}-v1.yaml').read_text(encoding='utf-8'));assert len(b['entries'])==n
 for label,e in b['entries'].items():
  assert label in d['entries']
  if s in ('delaware','dc'):assert e['guide23']==d['entries'][label]['guide23']
  d['entries'][label].update(e)
 d['version']=s+'-map-v2';d['status']='draft_pending_reaudit';d['audit_entry_edits']=n
 if s=='la':
  d.update(blocks[4]);d['secondary_entries']['SUPPLIES & OTHER SERVICES||PETROLEUM PRODUCTS'].update(schedc='U',t2125='U',rule_id='ambiguous-fuel-purpose')
  d['secondary_entries']['SUPPLIES & OTHER SERVICES||MAINTENANCE MATERIALS, SUPPLIES & SERVICES'].update(schedc='U',t2125='U',rule_id='ambiguous-supplies-or-repairs')
 (H/f'{s}-v2.yaml').write_text(yaml.safe_dump(d,allow_unicode=True,sort_keys=False),encoding='utf-8')
d=yaml.safe_load((H/'toronto-v1.yaml').read_text(encoding='utf-8'));d['version']='toronto-map-v2';(H/'toronto-v2.yaml').write_text(yaml.safe_dump(d,allow_unicode=True,sort_keys=False),encoding='utf-8')
print('Applied exact audit blocks; LA ambiguous fuel and mixed maintenance remain U.')
