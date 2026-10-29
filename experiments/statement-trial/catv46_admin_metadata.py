from catv46_common import *
from catv46_policy import ADMIN
c=0
for line in (OUT/'merchant_parents.jsonl').open(buffering=1048576):
 p=json.loads(line);key=norm_key(p['city'])
 if re.search(r'\b(?:r\s*m|m\s*r\s*c)\b',key) and not ADMIN.search(key):c+=1
print('PUNCTUATED_RM_MRC_ADDITIONAL_MATCHES',c)
