"""Public-only patch3 setup, immutable input copies and bounded pinned encoder download."""
from __future__ import annotations
import hashlib, importlib.metadata as md, json, shutil, subprocess, urllib.request
from pathlib import Path

HERE=Path(__file__).resolve().parent
BASE=Path('/mnt/f/projects/finance-models-data/synthetic')
OLD=BASE/'v3.1-catpatch2'; ROOT=BASE/'v3.1-catpatch3'
MODEL='intfloat/multilingual-e5-small'
UA='FinanceModelsLab-catpatch3/1.0 (public offline categorizer research)'

def sha(path: Path) -> str:
    h=hashlib.sha256()
    with path.open('rb') as f:
        while b:=f.read(8*1024**2):h.update(b)
    return h.hexdigest()

def write(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')

def fetch(url: str, path: Path, cap: int=20_000_000) -> bytes:
    path.parent.mkdir(parents=True,exist_ok=True)
    req=urllib.request.Request(url,headers={'User-Agent':UA})
    with urllib.request.urlopen(req,timeout=120) as response, path.with_suffix(path.suffix+'.part').open('wb') as f:
        n=0
        while chunk:=response.read(1024**2):
            n+=len(chunk)
            if n>cap:raise ValueError('public download byte cap')
            f.write(chunk)
    path.with_suffix(path.suffix+'.part').replace(path)
    return path.read_bytes() if cap<100_000_000 else b''

def main() -> None:
    ROOT.mkdir(exist_ok=False)
    for name in ('reports','models','sources','cache'): (ROOT/name).mkdir()
    copies={}
    for rel in ['brands.json','lookup_brands.json','ambiguous_brands.json','nsi-raw.json','mapping.json','mapping.md','heldout_val.jsonl','f3_test.jsonl','cues.json','manifest.json']+['tasks/categorizer/'+s+'.jsonl' for s in ('train','val','test','ood_test')]:
        dst=ROOT/rel;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(OLD/rel,dst)
        copies[rel]={'source_sha256':sha(OLD/rel),'copy_sha256':sha(dst),'bytes':dst.stat().st_size}
        if copies[rel]['source_sha256']!=copies[rel]['copy_sha256']:raise ValueError('copy mismatch')
    shutil.copyfile(OLD/'sources/transactions-synthetic.csv',ROOT/'sources/transactions-synthetic.csv')
    # No external descriptions or probe are inspected during setup/training.
    write(ROOT/'reports/input_copies.json',copies)
    for name in ('normalize.py','lookup.py'):shutil.copyfile(HERE/name,HERE/('catpatch2_frozen_'+name))
    versions={d.metadata['Name']:d.version for d in md.distributions()}
    write(ROOT/'reports/packages_before.json',versions)
    print('packages', {k:v for k,v in versions.items() if any(s in k.lower() for s in ('torch','transform','hugging','scikit','numpy'))},flush=True)
    info=json.loads(fetch('https://huggingface.co/api/models/'+MODEL,ROOT/'sources/embedding-info.json'))
    revision=info['sha']; modeldir=ROOT/'models/multilingual-e5-small';modeldir.mkdir()
    names={s['rfilename'] for s in info['siblings']}
    files=['config.json','tokenizer.json','tokenizer_config.json','special_tokens_map.json','sentencepiece.bpe.model','README.md']
    files += ['model.safetensors' if 'model.safetensors' in names else 'pytorch_model.bin']
    files += [n for n in ('LICENSE','LICENSE.txt') if n in names]
    provenance=[]
    for name in files:
        if name not in names:continue
        url=f'https://huggingface.co/{MODEL}/resolve/{revision}/{name}'
        cap=500_000_000 if name.endswith(('.bin','.safetensors')) else 20_000_000
        fetch(url,modeldir/name,cap)
        provenance.append({'url':url,'file':name,'sha256':sha(modeldir/name),'bytes':(modeldir/name).stat().st_size})
        print('downloaded',name,(modeldir/name).stat().st_size,flush=True)
    license=info.get('cardData',{}).get('license')
    if license not in ('mit','apache-2.0'):raise ValueError('encoder license not permissive')
    total=sum(p.stat().st_size for p in modeldir.iterdir() if p.is_file())
    if total>500_000_000:raise ValueError('encoder snapshot exceeds 500MB')
    write(ROOT/'sources/embedding.json',{'model':MODEL,'revision':revision,'license':license,'total_bytes':total,'files':provenance,'corpus_overlap_unknown':True})
    # Verify registration copied F1-F6 byte-for-byte (line endings ignored).
    plan=Path('/mnt/f/projects/fml-catpatch3-main/planning/plans/2026-10-27-categorizer-patch-3.md').read_text()
    prior=subprocess.check_output(['git','show','main:planning/plans/2026-10-27-categorizer-patch-2.md'],cwd=HERE).decode('utf-8-sig')
    old=prior.split('## 5.')[1].split('## 6.')[0].strip()
    new=plan.split('## 5.')[1].split('- F7:')[0].strip()
    if old!=new:raise ValueError('registered F1-F6 differs from catpatch2')
    print('setup complete, F1-F6 verbatim',flush=True)

if __name__=='__main__':main()
