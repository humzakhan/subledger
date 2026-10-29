import urllib.request,urllib.parse,json
from pathlib import Path
url='https://geo.statcan.gc.ca/geo_wa/rest/services/2025/lcsd000a25s_e/MapServer/0/query'
q={'where':"CSDTYPE IN ('MU','TP','RM','MD','CT','CU')",'outFields':'CSDUID,CSDNAME,CSDTYPE,PRUID','returnGeometry':'false','f':'json','orderByFields':'CSDUID','resultRecordCount':2000}
with urllib.request.urlopen(url+'?'+urllib.parse.urlencode(q),timeout=60) as f:r=json.load(f)
assert 'features' in r and not r.get('exceededTransferLimit'),r
p=Path('/mnt/f/projects/finance-models-data/synthetic/categorizer-v4.7/contracts/canadian_admin_units.json');p.write_text(json.dumps({'url':url,'query':q,'response':r},ensure_ascii=False))
print('official administrative units',len(r['features']))
