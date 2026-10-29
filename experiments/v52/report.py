"""Content-free report. Run from repo root: python experiments/v52/report.py."""
from __future__ import annotations

import json
from pathlib import Path

from build import OUT, sha


def main() -> None:
    manifest = json.loads((OUT/'manifest.json').read_text(encoding='utf8'))
    before = manifest['before']
    after = manifest['after']
    before_tokens = sum(v['tokens'] for v in before.values())
    lines = ['# v5.2 Together training candidate', '',
        f'Built 2026-10-29 on Windows CPU. Output: `{OUT.as_posix()}`.', '',
        f'Manifest SHA256: `{sha(OUT/"manifest.json")}`.', '',
        f'Builder SHA256: `{manifest["build_script_sha256"]}`. Dependencies: `{manifest["dependencies"]}`. Statement namespace: {manifest["statement_namespace_evidence"]}', '',
        '## Row and token mix', '',
        '| Kind | v5.1 rows | v5.1 tokens | Token share | v5.2 train rows | Train tokens | Token share | Val rows | Val tokens |',
        '| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |']
    data = []
    for kind, stat in after['train'].items():
        prior = [v for k,v in before.items() if k.split('|')[0] == kind]
        n = sum(v['rows'] for v in prior); t = sum(v['tokens'] for v in prior)
        val = after['val'][kind]
        lines.append(f"| {kind} | {n:,} | {t:,} | {t/before_tokens:.2%} | {stat['rows']:,} | {stat['tokens']:,} | {stat['tokens']/manifest['tokens']['train']:.2%} | {val['rows']:,} | {val['tokens']:,} |")
        data.append((kind,n,stat['rows']))
    lines += ['', '### Source system variants', '', '| Kind / system SHA prefix | Rows | Tokens | Token share |', '| --- | ---: | ---: | ---: |']
    for key, stat in sorted(before.items()):
        key = key.replace('|',' / ')
        lines.append(f"| {key} | {stat['rows']:,} | {stat['tokens']:,} | {stat['tokens']/before_tokens:.2%} |")
    lines += ['', '## Token calibration and projections', '',
        '| Pilot file | Local Qwen tokens | Together estimated tokens | Remote / local |',
        '| --- | ---: | ---: | ---: |']
    for split, stat in manifest['pilot_calibration'].items():
        lines.append(f"| {split} | {stat['local_tokens']:,} | {stat['together_tokens']:,} | {stat['remote_over_local']:.9f} |")
    lines += ['', f"v5.2 local train tokens: **{manifest['tokens']['train']:,}**; val: **{manifest['tokens']['val']:,}**.", '',
        f"Requested formula `max(4, 0.34 * (2*T_train + 2*T_val)/1e6)` gives **USD{manifest['projection_usd_each_model']:.8f} for 4B** and **USD{manifest['projection_usd_each_model']:.8f} for 9B**.", '',
        f"Applying separate pilot train and eval ratios gives **USD{manifest['pilot_calibrated_projection_usd_each_model']:.8f} per model**. These are projections, not Together quotes. The original pilot estimate counts and USD0.34 rate are user-supplied, with counts also recorded in the pilot launch-review.json. The pilot local files are counted independently with the pinned Qwen tokenizer and thinking disabled.", '',
        f"Full taxonomy system alone costs {manifest['full_prefix_tokens_per_100_rows']:,} local tokens per 100 rows (prefix text only), or USD{.34*2*manifest['full_prefix_tokens_per_100_rows']/1e6:.8f} for two epochs at USD0.34/M, before chat framing and user/answer tokens. Chosen full-prefix training weight: 400 rows.", '',
        'The 4B and 9B pinned tokenizer contracts have identical hashes in the source manifest; the actual local 4B tokenizer artifacts were hash-checked. No 9B weights were opened. Together’s [pricing page](https://www.together.ai/pricing) describes token-based LoRA pricing; no documented 4B/9B differential was found. The requested USD0.34 rate is used consistently. Exact quotes remain deferred until upload approval.', '',
        '## Contracts, exclusions and limits', '',
        'Full categorization uses the exact frozen benchmark cat_system. Extraction uses the benchmark system plus JSON schema, with the two benchmark demonstrations omitted to control cost. Scalar QA covers every observed benchmark scalar question kind: currency, closing balance, and signed reconciliation. Full extraction, summary and continuation preserve field maps. Answers are serialized as bare JSON; the tokenizer appends the assistant terminator. No claim of learned termination or improved accuracy is made.', '',
        'Existing source train/val pools remain separate; statement groups stay separate. Categorizer aliases, source/place/chain/repetition identities and normalized descriptors are joined into connected components across the original hash-verified fictional shards. Components touching any of the 5,000 frozen benchmark cat rows are excluded. Benchmark input hashes, statement IDs and few-shot examples are excluded. This is a conservative identity/duplicate screen, not proof against all semantic near-duplicates.', '',
        'Exclusions (guards may overlap):', '', '```json', json.dumps(manifest['exclusions'],indent=2), '```', '',
        'Input hashes, output hashes, seed, configuration, per-kind counts and row provenance are in the local manifest and source-rows.json. Validation has 1,000 rows stratified by task kind from the original validation pool; it is an in-domain development slice, not a new unseen-layout holdout. Synthetic labels and source defects are inherited, not human-adjudicated here.', '',
        'No GPU access, llama-server, inference, training, uploads, Together jobs, private data reads, new tests or full validation suite. Tokenization and dataset assembly ran locally on CPU. Exact remote quotes are unavailable under the upload prohibition. Initial tokenizer-count attempt was aborted; the r2 attempt staged files but failed on prefix-only chat templating. Those incomplete directories must not be used; the r3 attempt was stopped to freeze code provenance; the r4 directory is the completed candidate.', '']
    Path('planning/reports/2026-10-29-v52-rebalance.md').write_text('\n'.join(lines),encoding='utf8')
    bars = ''.join(f'<div class="row"><span>{k}</span><div><i style="width:{a/28000*100:.3f}%"></i><b style="width:{b/28000*100:.3f}%"></b></div><small>{a:,} → {b:,}</small></div>' for k,a,b in data)
    html = '<!doctype html><meta charset="utf-8"><style>body{font:14px var(--font-sans);color:var(--foreground);margin:0}.row{display:grid;grid-template-columns:130px 1fr 125px;gap:8px;margin:12px 0;align-items:center}.row div{height:20px}i,b{display:block;height:8px;min-width:2px;margin-bottom:3px}i{background:var(--chart-1)}b{background:var(--chart-2)}small{text-align:right}</style><p>Training row mix · v5.1 (top) → v5.2 (bottom)</p>'+bars
    (OUT/'mix.html').write_text(html,encoding='utf8')
    print(json.dumps({'tokens':manifest['tokens'],'pilot':manifest['pilot_calibration'],'projection':manifest['projection_usd_each_model'],'calibrated':manifest['pilot_calibrated_projection_usd_each_model'],'rows':{s:sum(x['rows'] for x in v.values()) for s,v in after.items()}},indent=2))


if __name__ == '__main__':
    main()
