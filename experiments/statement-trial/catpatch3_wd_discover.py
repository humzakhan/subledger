"""Resolve public class names and probe SPARQL availability; never reads evaluation."""
import json,time,urllib.parse,urllib.request
from catpatch3_setup import ROOT,UA,fetch,write
terms=['streaming service','software company','insurance company','telecommunications company','electric utility','public transport operator','retail chain','supermarket chain','restaurant chain','fast food restaurant chain','gas station chain','airline']
out={}
for term in terms:
    url='https://www.wikidata.org/w/api.php?'+urllib.parse.urlencode({'action':'wbsearchentities','search':term,'language':'en','format':'json','limit':3})
    try:
        v=json.loads(fetch(url,ROOT/'sources'/('class-'+term.replace(' ','-')+'.json')))
        out[term]=[{'id':x['id'],'label':x.get('label'),'description':x.get('description')} for x in v.get('search',[])]
    except Exception as e:out[term]={'error':str(e)}
    time.sleep(1)
write(ROOT/'sources/class_discovery.json',out)
print(json.dumps(out,indent=2),flush=True)
query='SELECT ?item ?itemLabel WHERE { VALUES ?item { wd:Q1068715 wd:Q14079989 } SERVICE wikibase:label { bd:serviceParam wikibase:language "en,fr". } }'
url='https://query.wikidata.org/sparql?'+urllib.parse.urlencode({'query':query,'format':'json'})
try: print(fetch(url,ROOT/'sources/sparql-probe.json').decode(),flush=True)
except Exception as e: print('SPARQL probe',type(e).__name__,str(e),flush=True)
