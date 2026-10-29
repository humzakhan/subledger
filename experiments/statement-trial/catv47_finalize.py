"""Finalize documentation formatting and code provenance; no data mutation."""
from catv47_patch import *
def main():
 p=OUT/'reports/datasheet.md';p.write_text(p.read_text().replace('\\n\\n','\n\n'),encoding='utf-8')
 code={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in Path(__file__).resolve().parent.glob('catv47_*.py')};dump(OUT/'reports/code_sha256.json',code)
 receipt=json.loads((OUT/'reports/patch_receipt.json').read_text());receipt['code_sha256']=code;dump(OUT/'reports/patch_receipt.json',receipt)
 print('FINALIZED',sum(c['after'] for c in json.loads((OUT/'reports/counts.json').read_text()).values()),'rows; sample',json.loads((OUT/'reports/precision_sample_receipt.json').read_text())['rows'],flush=True)
if __name__=='__main__':main()
