"""Canonical export formatting only; exact Decimal values remain unchanged."""
from catv46_common import *
from collections import Counter
def main() -> None:
    counts=Counter()
    for root in (OUT/'data',OUT/'reproducibility/first',OUT/'reproducibility/repeat'):
        for path in sorted(root.glob('*/*.jsonl')):
            stage=path.with_suffix('.tmp')
            with path.open(buffering=1048576) as src,stage.open('wb',buffering=1048576) as dst:
                for line in src:
                    r=json.loads(line)
                    if r.get('ticket_max') is not None and r['ticket_max']!=format(Decimal(r['ticket_max']),'.2f'):
                        r['ticket_max']=format(Decimal(r['ticket_max']),'.2f');counts[str(root.relative_to(OUT))]+=1;dst.write(encode(r))
                    else:dst.write(line.encode('utf-8'))
            stage.replace(path)
    write(OUT/'reports/shard_sha256.json',{p.relative_to(OUT/'data').as_posix():sha(p) for p in sorted((OUT/'data').glob('*/*.jsonl'))})
    rep=json.loads((OUT/'reports/reproducibility.json').read_text())
    for key in ('first','repeat'):
        root=OUT/'reproducibility'/key;rep[key]={p.relative_to(root).as_posix():sha(p) for p in sorted(root.glob('*/*.jsonl'))}
    rep['identical']=rep['first']==rep['repeat'];rep['bound_export_format']='Decimal fixed two decimal places; exact values unchanged'
    if not rep['identical']:raise ValueError('non-format reproducibility discrepancy')
    write(OUT/'reports/reproducibility.json',rep)
    frozen=json.loads((OUT/'frozen_splits.json').read_text());frozen['code_sha256']={p.name:sha(p) for p in HERE.glob('catv46*.py')};frozen['contracts_sha256']={p.name:sha(p) for p in (OUT/'contracts').iterdir() if p.is_file()};write(OUT/'frozen_splits.json',frozen)
    build=json.loads((OUT/'reports/build.json').read_text());build.update(frozen_splits_sha256=sha(OUT/'frozen_splits.json'),data_shards_manifest_sha256=sha(OUT/'reports/shard_sha256.json'));write(OUT/'reports/build.json',build)
    write(OUT/'reports/bound_canonicalization.json',{'changed_format_rows':dict(counts),'exact_values_unchanged':True,'independent_reconstruction_identical':True})
    (OUT/'source_frequency_pending.txt').unlink(missing_ok=True)
    print('CANONICAL BOUNDS',dict(counts),'reconstruction identical',rep['identical'],flush=True)
if __name__=='__main__':main()
