"""Prepare only measured result documentation in an explicit main worktree.

Git fetch/worktree/review/commit/push are separate operator actions. No data or
experiment source is copied into the publication worktree.
"""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path('/mnt/f/projects/finance-models-data/synthetic/v3.2-full')
HERE = Path(__file__).resolve().parent
PLAN = 'planning/plans/2026-10-28-llm-dataset-v3-2.md'
SECTION_HASH = 'cfdd7bde0484ce1f5828fba0a12032b5457a0ed6d6e62df91718aab654222155'


def section_hash(text: str) -> str:
    return hashlib.sha256(text.split('## 5.')[1].split('## 6.')[0].encode()).hexdigest()


def append(path: Path, text: str) -> None:
    old = path.read_text(encoding='utf-8')
    if 'v3.2 full dataset measured results' in old:
        raise ValueError('duplicate notebook result entry')
    separator = '' if old.endswith('\n\n') else '\n' if old.endswith('\n') else '\n\n'
    path.write_text(old + separator + text.rstrip() + '\n', encoding='utf-8')


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument('--worktree', type=Path, required=True)
    args = parser.parse_args()
    worktree = args.worktree.resolve()
    if worktree == HERE.parents[1] or not (worktree / '.git').is_file():
        raise ValueError('explicit temporary git worktree required')
    result = json.loads((ROOT / 'reports/v32_results.json').read_text())
    if result['all_automated_gates_pass'] is not True:
        raise ValueError('all measured release gates must pass before results publication')
    local = HERE.parents[1] / PLAN
    text = local.read_text(encoding='utf-8')
    if section_hash(text) != SECTION_HASH or section_hash((worktree / PLAN).read_text()) != SECTION_HASH:
        raise ValueError('registered section5 changed')
    report = (ROOT / 'reports/full_report.md').read_text(encoding='utf-8')
    text = text.replace('- Status: registered; implementation pending',
                        '- Status: automated gates complete; independent parent review pending')
    # Keep the published registration and all pre-build amendments intact.
    results = report.split('\n',1)[1].replace('\n## ', '\n### ')
    text = text.replace('## 9. Results (filled after execution)\n\nPending.',
                        '## 9. Results (filled after execution)\n\n' + results.strip())
    text = text.replace('Pending; section 5 remains immutable.',
        'All eight registered automated gates met their measured conditions. Section 5 is unchanged. '
        'The selected OCR probe was diagnostic only; G1 uses the complete seeded capture population. '
        'Independent parent review of the 30 examples and the documented checker correction is pending; '
        'the implementation does not certify realism or reviewed gold.')
    text += ('\n\nFinal execution notes: R3 reached 33 PASS / 0 WARN / 1 FAIL, with a single '
        'third-party transfer truncated to INTERAC E-TRANSFER TO. The generator now keeps complete '
        'transfer phrases; all 1000 households were regenerated under a new source identity before '
        'media creation. No gate threshold was relaxed. Exact source snapshots and failed receipts '
        'remain local. The final task-dependent HARD-NEGATIVE-TIGHT gate was re-executed after export; '
        'the other 33 actual pre-task measurements were reused only after exact world/profile/checker '
        'input hashes were verified unchanged. The receipt explicitly records that scope. '
        'Rendering began with one worker; after the user clarified the machine-wide cap of four '
        'heavy processes and two per child, it resumed from verified receipts with two workers. '
        'Native threads remained one per worker; GPU OCR used a single process. '
        'Task generation also used two isolated household-shard workers with at most two pending shards, '
        'followed by the unchanged ordered merge. A pre-export source review extended the exact '
        'v3.1 summary-provenance release-name guard to v3.2; incomplete earlier task attempts were '
        'retained and rebuilt under new source identities. Prompts, labels, serialization and '
        'categorizer logic remain unchanged, as recorded by the scoped AST compatibility receipt. '
        'G6 also scans all twelve actual task split files for private/real references and verifies '
        'their merged-manifest hashes; the existing strict messages-only LLM export guard is unchanged. '
        'The first post-task finalizer stopped before rechecking because its identity allowlist '
        'omitted the original gate inputs _receipt.json and _schema.json. The corrected finalizer '
        'hashes the four known aggregate profiles and those two existing metadata files, requires '
        'the exact original pre-task identity, and retains the failed receipt before resuming. '
        'An early read-only verifier attempt retained three inherited shards; it was interrupted '
        'and rerun with two balanced shards for the two workers, without changing any comparison predicate. '
        'No new unit tests or full-project validation were run. '
        'The existing modified layout.py, scan.py and family template were preserved. '
        'Synthetic OOD metadata and the one fictional orphan descriptor informed repairs; this is '
        'not an untouched OOD evaluation. Frozen split ownership remains unchanged, and the real '
        'holdout was never read.\n')
    if section_hash(text) != SECTION_HASH:
        raise ValueError('section5 mutation during result authoring')
    local.write_text(text, encoding='utf-8')
    (worktree / PLAN).write_text(text, encoding='utf-8')
    counts = result['counts']
    ocr = result['after_ocr']['all']
    flags = result['capture_flags']
    short = (f"{counts['households']:,} households; {counts['llm']:,} LLM examples; "
             f"{counts['categorizer']:,} categorizer rows; {counts['matcher']:,} matcher pairs; "
             f"{counts['pdfs']:,} PDFs; {counts['captures']:,} captures")
    measured = (f"CER {ocr['cer']:.6%}; amount exact {ocr['amount_exact']}/{ocr['amount_total']} "
                f"({ocr['amount_exact_match']:.6%}); realism 34 PASS / 0 WARN / 0 FAIL; "
                f"minimum eligible/emitted matcher links {result['matcher_minimum_links']}/"
                f"{result['matcher_minimum_emitted_links']}; zero split leakage/export forbidden matches; "
                f"capture flags {flags['flagged']}/{flags['captures']}, dropped {flags['dropped']}")
    append(worktree / 'notebook/timeline.md',
        '### 2026-10-28: v3.2 full dataset measured results\n'
        f'- **What:** {short}. v3.1-full untouched.\n'
        f'- **Outcome:** G1-G8 automated PASS. {measured}. Both existing Qwen tokenizers meet the 8192-token gate. '
        'Independent parent review of 30 fixed-seed LLM examples and checker correction pending.\n'
        '- **Links:** registration `7006f3c`; [v3.2 plan](../'+PLAN+'); '
        'local `DATA/synthetic/v3.2-full/reports/full_report.md` and `reports/review_sample.md`. '
        'No private originals/holdout, training or data uploads; experiment code uncommitted.')
    append(worktree / 'notebook/what-worked.md',
        '- **2026-10-28 — v3.2 full dataset measured results:** Bounded source/detection resolution and capture '
        'severity plus legible full-width Tangerine descriptions reduced OCR error without removing hard profiles. '
        'Joint count/spend/median generation, preserved minimum/partial payment instructions, future-debit reserves, '
        'stable USD merchant locations and complete transfer phrases met all 34 realism gates. Genuine funded '
        'installments and sampling from unchanged eligible choices met both matcher availability/emission minima. '
        'Exact provenance supports scoped post-task remeasurement. See [plan](../'+PLAN+'). '
        'Parent review remains separate from automated gates.')
    append(worktree / 'notebook/what-failed.md',
        '- **2026-10-28 — v3.2 full dataset measured results:** Resolution alone left the tiny/wrapped Tangerine '
        'layout unreadable. Independent univariate calibration targets could be jointly infeasible; installment '
        'metadata initially used the wrong contract; an empty declared account exposed a carry-forward audit defect; '
        'and a rare transfer phrase still ended in dangling TO. Those stopped candidates were retained, corrected '
        'and rebuilt. Legacy matcher per-case caps also under-emitted genuine links. No threshold was relaxed. '
        'See [plan](../'+PLAN+'); checker/geometry/installment changes and 30 examples await independent parent review.')
    path = worktree / 'notebook/datasets-and-sources.md'
    old = path.read_text(encoding='utf-8')
    if '| v3.2-full |' in old:
        raise ValueError('duplicate dataset row')
    boundary = old.index('\nRules that apply to all fictional sets:')
    row = (f"| v3.2-full | {short} | train, eval splits (parent review pending) | "
           f"G1-G8 automated PASS; {measured}. Sequence length 8192. "
           "`DATA/synthetic/v3.2-full/reports/full_report.md`; [plan](../"+PLAN+"). |\n")
    prefix = old[:boundary]
    path.write_text(prefix + ('' if prefix.endswith('\n') else '\n') + row + old[boundary:],encoding='utf-8')
    print(json.dumps({'prepared_paths':[PLAN,'notebook/timeline.md','notebook/what-worked.md',
        'notebook/what-failed.md','notebook/datasets-and-sources.md'], 'registered_section5_sha256':SECTION_HASH,
        'independent_parent_review':'pending'}))


if __name__ == '__main__':
    main()
