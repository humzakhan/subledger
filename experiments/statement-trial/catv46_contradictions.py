from catv46_common import *
rules=json.loads((OUT/'contracts/contradictions.json').read_text());bad=[]
for line in (OUT/'merchant_parents.jsonl').open(buffering=1048576):
 p=json.loads(line)
 for rule in rules:
  if rule['l3']!='*' and p['l3'] not in rule['l3']:continue
  hit=bool(re.search(rule['pattern'],norm_key(p['name']),re.I))
  if (not hit if rule.get('require') else hit):bad.append((p['id'],p['name'],p['l3'],rule))
print(bad)
