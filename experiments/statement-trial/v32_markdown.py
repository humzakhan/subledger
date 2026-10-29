"""Write human-readable results from measured v3.2 receipts, no workload execution."""
from __future__ import annotations
import json
from pathlib import Path

ROOT = Path('/mnt/f/projects/finance-models-data/synthetic/v3.2-full')


def percent(value: float) -> str:
    return f'{100 * value:.4f}%'


def main() -> None:
    result = json.loads((ROOT / 'reports/v32_results.json').read_text())
    manifest = json.loads((ROOT / 'tasks/manifest.json').read_text())
    realism = json.loads((ROOT / 'reports/realism.json').read_text())
    gates = result['gates']
    ocr = result['after_ocr']['all']
    counts = result['counts']
    values = {
        'G1': ('CER 9.4367%; amount 78.4863%', f'CER {percent(ocr["cer"])}; amount {ocr["amount_exact"]}/{ocr["amount_total"]} ({percent(ocr["amount_exact_match"])})'),
        'G2': ('29 PASS / 1 WARN / 4 FAIL', f'{result["realism"]["pass"]} PASS / {result["realism"]["warning"]} WARN / {result["realism"]["fail"]} FAIL'),
        'G3': ('999/1000; h00496 rejected', f'{counts["households"]}/1000; h00496 included'),
        'G4': ('available minimum 10; emitted minimum 8', f'available minimum {result["matcher_minimum_links"]}; emitted minimum {result["matcher_minimum_emitted_links"]}; zero below 12' if gates['G4'] else str(result['matcher_minimum_links'])),
        'G5': ('PASS; zero reported leakage', str(result['split_audit'])),
        'G6': ('PASS; zero forbidden reference matches', f'{result["export_guard"]}; all {result["task_reference_guard"]["files"]} task split files scanned, {result["task_reference_guard"]["forbidden_reference_matches"]} private/real reference matches' if gates['G6'] else str(result['export_guard'])),
        'G7': ('100% <=8192; max 7082', '; '.join(f'{m}: {percent(v["fraction_within_8192"])} <=8192, max {v["max"]}' for m,v in result['tokens']['models'].items())),
        'G8': ('No registered 30-LLM-example artifact', '30 fixed-seed examples; independent parent review pending'),
    }
    lines = ['# v3.2 full dataset results', '',
             'Automated gate measurements below are separate from independent human review. The parent must review the sample; no implementation self-certification of realism is made.',
             'v3.1-full was read-only. No new unit tests, full-project validation, private originals/real holdout, training or uploads. Authorized Git publication is separate.',
             '', '| Gate | v3.1 | v3.2 | Automated result |', '| --- | --- | --- | --- |']
    for gate, (before, after) in values.items():
        lines.append(f'| {gate} | {before} | {after} | {"PASS" if gates[gate] else "FAIL"} |')
    lines += ['', '## OCR by capture profile', '',
              '| Profile | v3.1 count | v3.1 CER | v3.1 amount exact | v3.2 count | v3.2 CER | v3.2 amount exact |',
              '| --- | ---: | ---: | ---: | ---: | ---: | ---: |']
    for kind in ('scan','rotated','photo','fax','all'):
        before, after = result['before_ocr'][kind], result['after_ocr'][kind]
        lines.append(f'| {kind} | {before["captures"]} | {percent(before["cer"])} | {percent(before["amount_exact_match"])} | {after["captures"]} | {percent(after["cer"])} | {percent(after["amount_exact_match"])} |')
    flags = result['capture_flags']
    lineage = result['media_selection_lineage']
    lines += ['', f'Selection lineage: {lineage["v31_backfill_PDFs_replaced"]} v3.1 backfill PDF IDs were replaced by {lineage["original_PDFs_restored"]} original IDs from {lineage["restored_households"]}. Their seeded capture counts changed from {sum(lineage["old_seeded_captures"].values())} to {sum(lineage["restored_seeded_captures"].values())}. This is frozen-selection restoration, not a capture quality filter; media_selection_lineage.json binds both plan hashes.']
    lines += ['', f'Capture flags: {flags["flagged"]}/{flags["captures"]} ({percent(flags["flagged_fraction"])}), for unresolved printed OCR amounts. Dropped: {flags["dropped"]} ({percent(flags["dropped_fraction"])}). All captures and all four profiles remain in headline CER. Unresolved fields are null with reasons; OCR failure is not proof of image illegibility. Wrong-resolved amounts: {ocr["ocr_wrong_resolved"]}.',
              '', '## Counts', '', '| Artifact | Count |', '| --- | ---: |']
    lines += [f'| {name} | {count:,} |' for name,count in counts.items()]
    lines += ['', '## Fixed causes', '',
              '- OCR: source glyph detail was lost to low DPI, fax vertical halving and capture severity; the detector also reduced images to 1600px. Tangerine-card wrapped descriptions had conflicting visual-line order and 5pt condensed text. Higher bounded source/detection resolution, bounded severity and a full-width table with a separate rates/legend page address those causes. The CER algorithm and threshold are unchanged. Difficult profiles remain represented.',
              '- CARD-PAYMENT-MIX: preserve selected minimum/partial instructions when cash is available. Versioned cumulative installments for short histories use independent amount/funds arithmetic; cash availability does not silently upgrade the holder instruction.',
              '- AMOUNT-DIGIT-REALISM: replace narrow prior ticket draws with broad category-bounded variation and a decade-spanning cafe distribution. Keep category bounds, currency units, cash denominations and fitted aggregate calibration.',
              '- DESCRIPTOR-SURFACE: larger authored merchant catalogue and less purchase-category concentration reduce the most common stem share.',
              '- DESCRIPTOR-BANK-CONVENTIONS: per-purchase USD home/travel overrides respect stable merchant-level Canadian-cross-border ownership and online-location rules. Transfer phrases remain complete, preventing a truncated dangling TO; the full world was regenerated after the one-orphan candidate failed.',
              '- PROFILE-FIT: generate the selected account jointly from sampled count/spend/median targets, instead of ignoring count/median while filling a household budget. A minimum ticket is part of generation before rows/labels exist; infeasible candidates are rejected. Existing unfitted payment-ratio bands and undefined zero-spend medians remain explicitly not evaluable, under the unchanged eligibility rules.',
              '- h00496: reserve future account debits before moving money and include committed outbound reserve/FX transfers when repricing secondary funding.',
              '- Matcher shortfalls: genuinely posted, funded installment instructions supply additional eligible links in short histories; exporter eligibility/exclusions remain unchanged and each candidate must have >=12 links.',
              '- Matcher sampling: legacy per-case caps could emit fewer than 12 links despite availability. Fill to 12 from the same eligible deduplicated choices, preserving all PairGuard/negative/hardness rules. The compatibility receipt verifies unchanged LLM/categorizer code after excluding that matcher function and normalizing the explicit summary-provenance release-name extension from v3.1-full to v3.2-full. The full provenance guard remains active.',
              '- Empty-account audit correction: the old balance auditor initialized only accounts with rows, incorrectly treating an entirely empty account as missing daily/monthly evidence. The v32 auditor carries its explicit opening through its declared life, rejects missing opening/date or undeclared row accounts, and retains every original bound/threshold/denominator. This was documented before rebuilding and requires independent parent review.',
              '', '| Previously nonpassing realism gate | v3.2 status | Measured detail |', '| --- | --- | --- |']
    for gate in realism['gates']:
        if gate['id'] not in ('CARD-PAYMENT-MIX','AMOUNT-DIGIT-REALISM','DESCRIPTOR-SURFACE','DESCRIPTOR-BANK-CONVENTIONS','PROFILE-FIT'):
            continue
        detail = {k:gate[k] for k in ('violations','units_evaluated','first_digit_mad','round_amount_share','max_merchant_stem_share','usd_location_violations','households_evaluated') if k in gate}
        lines.append(f'| {gate["id"]} | {gate["status"]} | {detail} |')
    diagnostic = ROOT.parent / 'v3.2-diagnosis/field_error_diagnosis.json'
    if diagnostic.is_file():
        if diagnostic.stat().st_size > 1024 * 1024:
            raise ValueError('field diagnostic report byte bound')
        fields = json.loads(diagnostic.read_text())
        lines += ['', '### Paired field diagnostic (selected train sample)', '',
                  'The same fixed 16-capture diagnostic is separate from the complete-population CER above. '
                  'Fields not located in the native printed reference are excluded from exactness denominators and reported separately.',
                  '', '| Version | Field | Exact / printed evaluable | Native-unlocated |',
                  '| --- | --- | ---: | ---: |']
        for group in fields['groups']:
            lines.append(f'| {group["mode"]} | {group["field"]} | {group.get("exact",0)}/{group.get("printed_evaluable",0)} | {group.get("not_located_in_native_reference",0)} |')
    lines += ['', '## Token lengths', '', 'Recommended sequence length: **8192** for both existing local Qwen tokenizers. Counts include system/user/assistant chat markers with thinking disabled.',
              '', '| Tokenizer / split | p50 | p95 | p99 | Maximum |', '| --- | ---: | ---: | ---: | ---: |']
    for model,splits in manifest['dual_token_lengths'].items():
        for split,stats in splits.items():
            lines.append(f'| {model} / {split} | {stats["p50"]} | {stats["p95"]} | {stats["p99"]} | {stats["max"]} |')
    lines += ['', 'Tokenizer-only file hashes are retained in v32_results.json and tasks/manifest.json. These are actual builder counts, not estimated lengths.',
              '', '## Review and provenance', '',
              'Review sample: `reports/review_sample.md`; identities/target hashes: `reports/review_sample_index.json`; seed 2026102830. Parent review is pending.',
              'New generation seed: 2026102832, derived alongside frozen household seeds. Frozen master/household/layer/split lineage is retained. Seeds do not guarantee bitwise PDF/OCR reproducibility.',
              'Registration: main commit 7006f3c. Experiment sources remain uncommitted. Source freeze, generator plan hashes, renderer receipts, OCR engine/model hashes, export SHA256 inventory and run times are local.',
              'The revised Tangerine table is a synthetic design adjustment. Its geometry/parser compatibility and the versioned installment verifier adapter need parent review. All 34 realism thresholds and the CER normalization are unchanged.',
              'The full synthetic gate inventory, including OOD metadata and the one offending fictional OOD transfer description, informed generator repairs. These are development measurements, not an untouched OOD evaluation. Frozen split ownership is retained; the real holdout was never read.',
              'Only the registered gates are assessed here; no real-bank accuracy, trained-model result or independent gold certification is claimed.', '']
    (ROOT / 'reports/full_report.md').write_text('\n'.join(lines), encoding='utf-8')
    print(str(ROOT / 'reports/full_report.md'))


if __name__ == '__main__':
    main()
