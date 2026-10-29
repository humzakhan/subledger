import urllib.request,zipfile,io,csv,json
from pathlib import Path
url='https://www2.census.gov/geo/docs/maps-data/data/gazetteer/2025_Gazetteer/2025_Gaz_cousubs_national.zip'
try:
 with urllib.request.urlopen(url,timeout=60) as f:data=f.read(20000000)
 with zipfile.ZipFile(io.BytesIO(data)) as z:
  text=z.read(z.namelist()[0]).decode('utf-8-sig')
 records=[{k.strip():v.strip() for k,v in r.items()} for r in csv.DictReader(text.splitlines(),delimiter='|')]
 records=[r for r in records if 'township' in r.get('NAME','').lower() or 'district' in r.get('NAME','').lower()]
 Path('/mnt/f/projects/finance-models-data/synthetic/categorizer-v4.7/contracts/us_admin_units.json').write_text(json.dumps({'url':url,'records':records}))
 print('US administrative units',len(records))
except Exception as e:print(type(e).__name__,str(e));raise


