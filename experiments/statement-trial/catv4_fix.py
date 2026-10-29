"""Complete the single pre-baseline integrity round from initial diagnostics."""
from __future__ import annotations
import json
import time
import random
from collections import Counter
from catv4_common import *
from catv4_build import Predictor, Shards

def main() -> None:
    start=time.time()
    if (OUT/'reports/alias_fix.json').exists():raise FileExistsError('integrity correction already applied')
    if (OUT/'reports/baselines.json').exists():raise ValueError('no corrections after baseline scoring')
    reports=OUT/'reports'
    initial=json.loads((reports/'readback_audit.json').read_text())
    other={k:v for k,v in initial['violations'].items() if v and k not in ('invalid_account','mojibake')}
    if other:raise ValueError('unhandled initial integrity findings; stop rather than add a fix round: '+str(other))
    if any(n for v in initial['group_overlaps'].values() for n in v.values()):raise ValueError('unexpected remaining group overlap')
    for name in ['readback_audit.json','build.json','counts.json','reproducibility.json','shard_sha256.json','integrity_fix.json','coverage.json','lookup.json','review_sample.md','review_sample.json']:
        (reports/('initial_'+name)).write_bytes((reports/name).read_bytes())
    needle=b'"account_type":"line_of_credit"';replacement=b'"account_type":"LOC"'
    # Initial readback found nine damaged descriptors from one irrecoverably
    # corrupted source locality. Drop its entire ten-variant family, without
    # inferring the municipality or changing any frozen split assignment.
    bad_place=13182041;drop_marker=b'"place_id":13182041,'
    changed={};total=0;removed=[]
    for path in sorted((OUT/'data').glob('*/*.jsonl')):
        if path.is_symlink() or not path.resolve().is_relative_to(OUT.resolve()):raise ValueError('correction path guard')
        if path.stat().st_size>128*1024**2:raise ValueError('correction bounded shard size')
        data=path.read_bytes();n=data.count(needle);drop=data.count(drop_marker)
        if not n and not drop:continue
        before=hashlib.sha256(data).hexdigest()
        if drop:
            lines=data.splitlines(keepends=True)
            removed.extend(json.loads(line) for line in lines if drop_marker in line)
            data=b''.join(line for line in lines if drop_marker not in line)
        after=data.replace(needle,replacement)
        path.write_bytes(after)
        changed[path.relative_to(OUT).as_posix()]={'LOC_alias_rows':n,'excluded_locality_rows':drop,'before_sha256':before,'after_sha256':hashlib.sha256(after).hexdigest()}
        if path.is_relative_to(OUT/'data'):total+=n
    if total!=initial['violations']['invalid_account']:raise ValueError('LOC alias repair count mismatch')
    if len(removed)!=10 or sum(bool(MOJIBAKE.search(r['descriptor'])) for r in removed)!=initial['violations']['mojibake']:
        raise ValueError('irrecoverable locality exclusion count mismatch')
    write(OUT/'contracts/invalid_locality_place_ids.json',{'place_ids':[bad_place],
      'basis':'initial integrity-only diagnostics: source locality contains irrecoverable Unicode replacement characters',
      'excluded_renderings':len(removed),'frozen_assignments_unchanged':True})
    counts=json.loads((reports/'counts.json').read_text());dims=counts['dimensions']['account_type']
    if dims.pop('line_of_credit')!=total:raise ValueError('account dimension count mismatch')
    dims['LOC']+=total
    for r in removed:
        for dim,values in counts['dimensions'].items():values[str(r[dim])]-=1
        counts['split_rows'][r['split']]-=1
        for k in ['all',r['country'],'QC','CA_fr' if r['language']=='fr' else None,
          'QC_fr' if r['language']=='fr' else None,'chain' if r['chain_id'] else 'independent']:
            if k is not None:counts['merchant'][k]-=1
        for cell in counts['joint']:
            if all(cell[k]==str(r[k]) if k=='region' else cell[k]==r[k] for k in ['split','l1','l3','region','language','client_type']):
                cell['n']-=1;break
        else:raise ValueError('joint count cell missing')
    write(reports/'counts.json',counts)
    coverage=json.loads((reports/'coverage.json').read_text())
    for r in removed:
        if r['split']=='train':coverage['train_l3_rows'][r['l3']]-=1
    write(reports/'coverage.json',coverage)
    manifest={p.relative_to(OUT/'data').as_posix():sha(p) for p in sorted((OUT/'data').glob('*/*.jsonl'))}
    write(reports/'shard_sha256.json',manifest)
    for name in ('first','repeat'):
        subroot=OUT/'reproducibility'/name
        for p in subroot.glob('*/*.jsonl'):
            if p.is_symlink() or not p.resolve().is_relative_to(subroot.resolve()):raise ValueError('subset cleanup path guard')
            p.unlink()
    first_writer=Shards(OUT/'reproducibility/first',250)
    sample={s:[] for s in SPLITS};sample_n=Counter();rng=random.Random(SEED+9)
    id_pattern=re.compile(rb'"id":"([^"]+)"')
    for split in SPLITS:
        for path in sorted((OUT/'data'/split).glob('*.jsonl')):
            with path.open('rb',buffering=4*1024**2) as stream:
                for line in stream:
                    row_id=id_pattern.search(line)[1].decode('utf-8')
                    if number('subset|'+row_id)%100==0:first_writer.put(json.loads(line))
                    sample_n[split]+=1;n=sample_n[split]
                    if len(sample[split])<30:sample[split].append(line)
                    elif (j:=rng.randrange(n))<30:sample[split][j]=line
    first=first_writer.close()
    review=['# Fixed-seed review sample','',f'Seed {SEED+9}; uniform reservoir over canonical split/shard order. Public names and fictional context; no human approval implied.','']
    for split in SPLITS:
        review+=['## '+split,'','| Descriptor | L3 | Budget | Bookkeeping | Render operations |','|---|---|---|---|---|']
        for line in sample[split]:
            r=json.loads(line);vals=[r['descriptor'],r['l3'],r['budget_view'],json.dumps(r['bookkeeping_view'],ensure_ascii=False),', '.join(r['render_ops'])]
            review.append('| '+' | '.join(v.replace('|','\\|').replace('\n',' ') for v in vals)+' |')
        review.append('')
    (reports/'review_sample.md').write_text('\n'.join(review)+'\n',encoding='utf-8')
    write(reports/'review_sample.json',{'seed':SEED+9,'order':'canonical split/shard order',
      'rows_per_split':{s:len(v) for s,v in sample.items()}})
    repeat_root=OUT/'reproducibility/repeat';repeat=Shards(repeat_root,250);pred=Predictor(NATIVE/'train_visible.sqlite')
    lookup=json.loads((reports/'lookup.json').read_text())
    for r in removed:
        prediction,method=pred.predict(r);split=r['split']
        slices=[split,split+'|merchant',split+'|'+r['language'],split+'|CA',split+'|QC']
        if r['chain_id']:slices.append(split+'|chain')
        for key in slices:
            v=lookup[key];v['n']-=1;v['covered']-=int(prediction is not None)
            v['correct_l3']-=int(prediction==r['l3'])
            for level in ('l1','l2'):
                v['correct_'+level]-=int(prediction in taxonomy()['l3'] and taxonomy()['l3'][prediction][level]==r[level])
            v['method_'+method]-=1
    for v in lookup.values():
        if not v['n']:continue
        for level in ('l1','l2','l3'):v['accuracy_'+level]=v['correct_'+level]/v['n']
        v['coverage']=v['covered']/v['n'];v['precision_l3']=v['correct_l3']/v['covered'] if v['covered'] else None
    write(reports/'lookup.json',lookup)
    contract=taxonomy();ranges=json.loads((OUT/'contracts/amount_ranges.json').read_text())
    excluded=set(json.loads((OUT/'contracts/train_descriptor_exclusions.json').read_text()))
    for line in (OUT/'merchant_parents.jsonl').open(encoding='utf-8'):
        p=json.loads(line)
        wanted={i for i in range(10) if number('subset|'+f"p{p['id']}-r{i:02d}")%100==0}
        if not wanted:continue
        for i,r in enumerate(merchant_rows(p,contract,ranges)):
            if i not in wanted:continue
            if r['split']=='train' and r['descriptor_norm'] in excluded:continue
            r['lookup_resolvable']=pred.predict(r)[0] is not None;repeat.put(r)
    for line in (OUT/'nonmerchant_parents.jsonl').open(encoding='utf-8'):
        p=json.loads(line)
        if number('subset|n-'+p['source']['id'])%100:continue
        r=nonmerchant_row(p,contract);r['lookup_resolvable']=pred.predict(r)[0] is not None;repeat.put(r)
    repeated=repeat.close();pred.lookup.close()
    write(reports/'reproducibility.json',{'fraction_rule':'SHA256(seed|subset|row_id) mod 100 = 0',
      'subset_counts':dict(repeat.count),'first':first,'repeat':repeated,'identical':first==repeated,
      'rerender_after_integrity_alias_correction':True})
    fix=json.loads((reports/'integrity_fix.json').read_text())
    fix.update(rounds_used=1,scope='single consolidated pre-baseline integrity round',
      corrections=['train normalized descriptor collision exclusions','valid-accent detector false positives','legacy account alias line_of_credit to LOC','exclude one irrecoverably damaged locality family'],
      legacy_account_alias_rows=total,excluded_locality_rows=len(removed),initial_readback_sha256=sha(reports/'initial_readback_audit.json'))
    write(reports/'integrity_fix.json',fix)
    receipt={'round':1,'basis':'initial integrity diagnostics only; no baseline fitting or accuracy-driven tuning',
      'changed_shards':changed,'LOC_alias_rows':total,'excluded_locality_rows':len(removed),'frozen_splits_sha256':sha(OUT/'frozen_splits.json'),
      'data_manifest_sha256':sha(reports/'shard_sha256.json'),'subset_identical':first==repeated,
      'wall_seconds':time.time()-start,'code_sha256':{p.name:sha(p) for p in HERE.glob('catv4*.py')}}
    write(reports/'alias_fix.json',receipt)
    build=json.loads((reports/'build.json').read_text())
    build.update(rows=build['rows']-len(removed),data_shards_manifest_sha256=sha(reports/'shard_sha256.json'),
      integrity_fix_sha256=sha(reports/'alias_fix.json'),integrity_fix_seconds=receipt['wall_seconds'])
    write(reports/'build.json',build)
    print('INTEGRITY ROUND COMPLETE',total,'LOC aliases; subset identical',first==repeated,'seconds',time.time()-start,flush=True)

if __name__=='__main__':main()
