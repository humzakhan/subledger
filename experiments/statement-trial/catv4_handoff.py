"""Fill result sections and append-only journal from measured local receipts."""
from __future__ import annotations
from catv4_common import *

def main() -> None:
    work=Path('/mnt/f/projects/fml-catv4-wt');plan=work/'planning/plans/2026-10-27-categorizer-dataset-v4.md'
    read=lambda n:json.loads((OUT/'reports'/n).read_text())
    q=read('quality.json');b=read('baselines.json');a=read('readback_audit.json');c=read('coverage.json')
    lookup=read('lookup.json');repro=read('reproducibility.json');integ=read('integrity.json')
    fix=read('integrity_fix.json')
    result='done' if q['overall_pass'] else 'failed';root='F:/projects/finance-models-data/synthetic/categorizer-v4/'
    disk=sum(p.stat().st_size for p in OUT.rglob('*') if p.is_file())
    gates='; '.join(k+' '+('PASS' if v['pass'] else 'FAIL') for k,v in q['gates'].items())
    lines=['## 9. Results (filled after execution)','',f'**Overall {"PASS" if q["overall_pass"] else "FAIL"}: {gates}.**','',
      'Registration `3313cbe` was pushed before generation. Local root:',f'`{root}`. Code and CATV4_NOTES.md stay uncommitted in the original experiment checkout.','',
      f"Generated {a['rows']:,} rows from {a['source_place_count']:,} observed source places and {a['source_chain_count']:,} recognized chain components. Frozen selection: 140,689 merchant parents, 272,360 nonmerchant parents. Maximum repetition {a['max_rows_per_place']} rows/place and {a['max_rows_per_chain']} rows/chain.",'',
      '| Split | Rows |','|---|---:|']
    lines += [f'| {s} | {q["rows_per_split"].get(s,0)} |' for s in SPLITS]
    lines+=['',f"Shares: `{json.dumps(q['shares'],sort_keys=True)}`. CA/QC denominators are merchant rows; French means generated-wrapper language.",'',
      f"L3 coverage: {c['source_l3_at_200']}/{c['all_source_l3']} source leaves have >=200 train rows ({c['fraction']:.8%}); {q['coverage']['observed_l3']}/{q['coverage']['taxonomy_l3']} taxonomy leaves occur anywhere. Q1 independently counts all mapped source places, including locality/disagreement exclusions. Full counts are in reports/coverage.json. Thin/missing leaves:",'']
    lines += [f"- {leaf}: {v['train_rows']}; {v['reason']}." for leaf,v in sorted(c['thin_or_missing'].items())]
    lines+=['',f"Readback: {sum(a['violations'].values())} integrity violations; {a['shards_verified']} shard hashes verified. Group overlaps: `{json.dumps(a['group_overlaps'],sort_keys=True)}`. Merchant descriptor overlaps: `{json.dumps(a['merchant_descriptor_overlap'],sort_keys=True)}`. Generic nonmerchant descriptor overlaps: `{json.dumps(a['generic_nonmerchant_descriptor_overlap'],sort_keys=True)}`.",'',
      f"One integrity fix round removed {integ['excluded_train_variant_rows']} train variants colliding with 214 evaluation normalized descriptor keys. Split assignments, labels and evaluation rows remained fixed. No final accuracy/error-driven changes.",'',
      f"That same pre-baseline round normalized {fix.get('legacy_account_alias_rows',0)} source account aliases from line_of_credit to LOC and excluded {fix.get('excluded_locality_rows',0)} variants from one irrecoverably corrupted source locality. Initial readback and before/after hashes remain in initial_readback_audit.json and alias_fix.json; the frozen parent/split assignments were preserved. No locality spelling was invented.",'',
      '| Split | Lookup L1 / L2 / L3 | Char L1 / L2 / L3 | Shuffle L3 / majority |','|---|---|---|---|']
    for s in SPLITS:
        l=lookup[s];char=b['char_logistic'].get(s);control=b['label_shuffle'].get(s)
        lv=' / '.join(f"{l['accuracy_'+k]:.6f}" for k in ['l1','l2','l3'])
        cv=' / '.join(f"{char['accuracy_'+k]:.6f}" for k in ['l1','l2','l3']) if char else 'train fit only'
        sv=f"{control['accuracy_l3']:.6f} / {control['majority_rate']:.6f}" if control else 'n/a'
        lines.append(f'| {s} | {lv} | {cv} | {sv} |')
    lines+=['',
      f"Lookup covers the complete emitted population and CA/QC/language/chain/nonmerchant slices in reports/lookup.json. Character/shuffle fitting uses fixed-seed caps of 120,000 train and 10,000 per evaluation split; actual samples/populations and ID hashes are in reports/baselines.json. Descriptor text only; fixed char 3–5 TF-IDF/20k features and one-vs-rest liblinear logistic. No settings search or production artifact. Train times seconds: `{json.dumps(b['train_seconds'],sort_keys=True)}`; peak process RSS {b['max_rss_bytes']:,} bytes; {len(b['warnings'])} recorded warnings.",'',
      'Overture 2026-10-21.0 repaired Canada snapshot, record-level CDLA-Permissive-2.0 / Apache-2.0 / CC0-1.0; NSI snapshot c4d1e8aa2ecfff47a41bba346cfbfe69ba1f770d, BSD-3-Clause; Wikidata CC0-1.0. Sources, input hashes and original attribution/NOTICE/LICENSE text are local. Canada unknown operating status remains NULL. No new acquisition.',
      f"Reproducibility: {sum(repro['subset_counts'].values())} hash-selected 1% rows, {len(repro['first'])} identical subset shard SHA-256s after independent rerender from frozen parents and unchanged index. Review file has 30 fixed-seed rows per split; human gold review is not claimed.",'',
      f"Build wall {q['build_seconds']:.3f}s; integrity correction {q.get('integrity_fix_seconds',0):.3f}s; baseline phase {q['baseline_seconds']:.3f}s. Root size {disk:,} bytes ({disk/1024**3:.6f} GiB), including index, provenance, reports and subset copies; native train-index replica is additional. At most two heavy processes, native threads capped at four. No packages changed, unit tests, full-project validation, PDF/OCR, production training or private data access.",'',
      '| Artifact | SHA-256 |','|---|---|']
    for name in ['frozen_splits.json','sources.json','reports/shard_sha256.json','train_visible.sqlite','reports/quality.json','reports/baselines.json','reports/readback_audit.json','reports/reproducibility.json','reports/artifacts.json']:
        lines.append(f'| {name} | `{sha(OUT/name)}` |')
    lines+=['','## 10. Expected vs actual','','| Gate | Expected | Actual | Verdict |','|---|---|---|---|']
    for k,v in q['gates'].items():
        if k=='Q1':actual=f"{c['source_l3_at_200']}/{c['all_source_l3']} = {c['fraction']:.8%}"
        elif k=='Q2':actual=json.dumps(a['merchant_descriptor_overlap'],sort_keys=True)+'; group counts above'
        elif k=='Q3':actual=f"{a['rows']} rows; {sum(a['violations'].values())} violations"
        elif k=='Q4':actual=json.dumps(q['shares'],sort_keys=True)
        elif k=='Q5':actual='L1/L2/L3 and shuffle/majority values above; full split/slice reports local'
        elif k=='Q6':actual='30 random rows per split, fixed seed'
        elif k=='Q7':actual=f"{len(repro['first'])} identical subset shard hashes"
        else:actual='datasheet, full marginal/joint counts, sources/licenses written'
        lines.append(f'| {k} | {v["target"]} | {actual} | {"PASS" if v["pass"] else "FAIL"} |')
    lines+=['','## 11. Deviations and follow-ups','',
      '- Actual size is source-constrained rather than exactly 1.8M, within the requested 1.5–2.5M band. Unseen-chain/FR-QC parent quotas are smaller than planned after complete identity/city intersections and caps. No split rules relaxed.',
      '- A pre-freeze sampler authoring attempt was stopped to correct redundant hashing of identical identity keys and inclusion of reference destinations. It published no frozen manifest or descriptors. One later integrity-only collision fix; section 5 unchanged.',
      '- The one consolidated pre-baseline integrity round also normalized legacy LOC aliases and excluded a ten-variant family with irrecoverable locality encoding damage. The split manifest hash remained unchanged. No correction followed final baseline scoring.',
      f"- The same integrity round narrowed a legacy character-only encoding detector: {a['legacy_encoding_false_positives']} valid-accent false positives were separated from actual damaged UTF-8 patterns. Valid French Â/Portuguese Ã remain unchanged. The initial sampler used the conservative legacy detector, which can exclude valid uppercase-accent source names; no resampling after split freeze. Builder integrity.json preserves the initial overbroad diagnostic; readback_audit.json supplies the final encoding result.",
      '- Reference-destination leaves are retained for literal source-place coverage, without asserting a transaction occurred. Amount bands are broad authored fictional priors, not learned spending distributions.',
      '- No government_taxes rows exist in v3.1 inputs; none were invented. Ambiguous legacy rows are excluded and counted. Exact source amounts/date/currency are absent: generated bucket-bounded amounts, CAD/date context are marked explicitly.',
      '- Chain rows are sourced physical chain locations whose unambiguous NSI tags agree with the source L3. Uncertain coarse brands are not forced into fine leaves. Unrecorded identity aliases and unresolved municipal aliases remain limits.',
      '- The train-visible index contains selected train places/aliases only. Every evaluation slice also has unseen cities/businesses. lookup_resolvable means accepted mapped category, not a known-correct prediction.',
      '- Character/shuffle baselines use the preregistered bounded samples; lookup and integrity cover every row. No synthetic/public-name metric establishes real-statement accuracy, deductibility or reviewed gold. No final tuning or production model; stop here.']
    old=plan.read_text(encoding='utf-8');section5=old.split('## 5.')[1].split('## 6.')[0]
    new=(old.split('## 9. Results')[0]+'\n'.join(lines)+'\n').replace('- Status: ready','- Status: '+result,1)
    if new.split('## 5.')[1].split('## 6.')[0]!=section5:raise ValueError('section 5 changed')
    plan.write_text(new,encoding='utf-8')
    index=work/'planning/plans/README.md';text=index.read_text(encoding='utf-8')
    if '2026-10-27-categorizer-dataset-v4.md' not in text:
        index.write_text(text.rstrip()+f'\n| 2026-10-27 | [Categorizer dataset v4](2026-10-27-categorizer-dataset-v4.md) | {result} |\n',encoding='utf-8')
    journal=work/'notebook';evidence='[v4 plan](../planning/plans/2026-10-27-categorizer-dataset-v4.md); `'+root+'reports/quality.json` (local, not in repo)'
    def append(name: str,text: str) -> None:
        p=journal/name;p.write_text(p.read_text(encoding='utf-8').rstrip()+'\n\n'+text.rstrip()+'\n',encoding='utf-8')
    if (journal/'README.md').exists():
        append('timeline.md',f'''### 2026-10-27: categorizer dataset v4
- **What:** Built {a['rows']:,} public-name/synthetic transaction rows under taxonomy v2; frozen city/business/chain/household groups and train-only lookup/character/shuffle sanity baselines.
- **Why:** Source-mapped L3/budget/bookkeeping data with unseen identities, without production training.
- **Outcome:** {gates}; source L3 at 200 train rows {c['source_l3_at_200']}/{c['all_source_l3']}. No private data.
- **Links:** registration `3313cbe`; {evidence}.''')
        append('datasets-and-sources.md',f'''## 2026-10-27: categorizer dataset v4

Derived local root `{root}` (local, not in repo): {a['rows']:,} rows, {a['source_place_count']:,} observed source places, {a['source_chain_count']:,} recognized chain components. Inputs: repaired Overture 2026-10-21.0 CA/US snapshot; catpatch3 NSI/Wikidata lookup; 272,360 crosswalked v3.1-full fictional nonmerchant rows. Overture record licenses CDLA-Permissive-2.0 / Apache-2.0 / CC0-1.0; NSI BSD-3-Clause; Wikidata CC0-1.0. Sources/hash/attribution receipts: local sources.json and licenses/. Weak labels, not reviewed transaction gold. Overall {result}; {evidence}.''')
        table=['## 2026-10-27: v4 dataset and report-only sanity fits','','| Technique | Result | Verdict | Evidence |','|---|---|---|---|',
          f"| Frozen geographic/identity sampling and EN/FR augmentation | {a['rows']:,} rows; Q1 {c['source_l3_at_200']}/{c['all_source_l3']}; {len(repro['first'])} identical subset hashes | {'works' if q['overall_pass'] else 'failed'} (registered conjunction) | {evidence} |"]
        for s,v in b['char_logistic'].items():
            table.append(f"| Train-only char TF-IDF/logistic; {s}, n={v['n']} | L1 {v['accuracy_l1']:.6f}; L2 {v['accuracy_l2']:.6f}; L3 {v['accuracy_l3']:.6f} | untested for production; report-only | {evidence} |")
        append('techniques.md','\n'.join(table))
        if q['gates']['Q2']['pass'] and q['gates']['Q3']['pass']:
            append('what-worked.md',f"- **2026-10-27 v4 integrity.** {a['rows']:,} rows, zero train/evaluation group/merchant-text overlap and zero readback integrity violations; {len(repro['first'])} identical subset hashes. Evidence: {evidence}. Lesson: freeze groups and retain measured collision exclusions; synthetic integrity is not real-statement accuracy.")
        failed=[k for k,v in q['gates'].items() if not v['pass']]
        if failed:append('what-failed.md',f"- **2026-10-27 v4 registered targets.** {', '.join(failed)} failed; Q1 {c['source_l3_at_200']}/{c['all_source_l3']} source L3s reached 200 train rows. Evidence: {evidence}. Lesson: source scarcity after strict group exclusion remains a coverage limitation; no target or split relaxation.")
    notes=['# Categorizer dataset v4 handoff','',f'Registration: 3313cbe. Overall {"PASS" if q["overall_pass"] else "FAIL"}: {gates}.',f'Output: {root}',
      f'Rows: {json.dumps(q["rows_per_split"],sort_keys=True)}',f'Shares: {json.dumps(q["shares"],sort_keys=True)}',f'Root bytes: {disk}']
    notes += [f'{n} SHA-256: {sha(OUT/n)}' for n in ['reports/quality.json','frozen_splits.json','reports/shard_sha256.json','reports/artifacts.json']]
    notes+=['See quality.md, datasheet.md, readback_audit.json and baselines.json for all measured values/limitations.',
      'At most two heavy local WSL processes; no private roots, tests, full project checks, PDF/OCR, production training or final-error tuning.',
      'Code/notes stay uncommitted. Only results plan/index and notebook appendices published.',
      'Deviations: source-limited chain/FR quotas; no source government_taxes rows; generated amount/date/CAD context; bounded sanity samples; broad fictional amount priors and unresolved aliases.',
      'Stopped after dataset and requested sanity baselines.']
    (HERE/'CATV4_NOTES.md').write_text('\n'.join(notes)+'\n',encoding='utf-8')
    print('Handoff authored; section 5 unchanged; root bytes',disk,flush=True)

if __name__=='__main__':main()
