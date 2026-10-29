"""Publish only the pre-registered v4.2 plan through an origin/main worktree."""
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parents[2]
WT=ROOT.parent/'fml-catv42-publication'
REL='planning/plans/2026-10-27-categorizer-dataset-v4-2.md'
TRAILER='Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>'
PLAN='''# Categorizer dataset v4.2

- Status: registered
- Written: 2026-10-27 by Codex implementation sub-agent
- Executor: Codex on Humza-Desktop
- Related: [v4.1](2026-10-27-categorizer-dataset-v4-1.md)

## 1. Problem

V4.1 failed label realism: self-review 11.25%, independent 20-row spot check
approximately 25% wrong. Overture category mapping alone is insufficient L3 truth.

## 2. First principles

Precision before coverage. Public names and fictional transactions remain weak
supervision, not reviewed gold. Drop unsupported labels; do not pad with weak labels.
Preserve inherited weights, bookkeeping uncertainty and whole identity splits.

## 3. Decisions

Seed 202610276, assignment lineage 202610274. Reuse frozen v4.1 source candidates,
contracts and bounded renderer/baselines in new catv42 files. Accept merchants only
by consistent NSI/Wikidata chain identity, authored EN/FR per-L3 confirming lexicon,
or recorded high Overture confidence with every source category mapping to one L2.
Contradictions and nonbusiness names veto every path. High-confidence acceptance
will use >=0.999; unknown alternate mappings fail. Author consumer utility,
telecom and insurance billers with public source URLs; exclude arbitrary places
for those leaves. Freeze acceptance and amount tables before rendering/scoring.
Preserve source identity partitions and caps (10 designs, 1000/place, 2000/chain).
Source-availability resampling can restore frequency targets within those caps.
Report any remaining frequency, geography or coverage failures without weakening
acceptance. Amounts are fictional ranges, never claimed current tariffs.

## 4. Scope and constraints

Local Windows/WSL Python builds, diagnostics and capped baselines explicitly
authorized. No new unit tests, full-project validation, private data, PDF/OCR,
services or production training. At most two heavy processes, native threads <=4.
Places SQLite read-only. Web access only public consumer-biller pages. V4/v4.1
untouched. Experiment code and notes uncommitted. Only this plan and append-only
notebook results published through temporary origin/main worktrees with the
requested co-author trailer. No commits on experiment/statement-trial.

## 5. Expected outcomes (pre-registered, do not edit after start)

- Q1: >=95% of L3s with accepted sources reach 200 train rows; list retained/thin, absent leaves and literal v4.1 coverage denominator. Accepted evaluation-only sources remain in the denominator.
- Q2: zero train/evaluation place, chain, business, normalized-name, held-out-city and household overlap; zero merchant normalized-descriptor overlap. Generic nonmerchant overlaps reported separately.
- Q3: zero mojibake/export-guard/invalid Decimal/label-source/taxonomy-parent/budget/bookkeeping inconsistencies; every emitted amount within its recorded per-L3 range, including towncar/limo minimums.
- Q4: CA >=40%, QC >=15% of physical merchants; French >=50% QC and >=15% CA merchants.
- Q5: full-population lookup and capped character TF-IDF/logistic L1/L2/L3; row and macro L3 and L2 accuracy, v4.1 comparison, majority rates; shuffled-label L3 <=2x population majority per split. Fixed v4.1 caps/settings: 120k train, 10k per evaluation split, char 3-5, 20k features, liblinear one-vs-rest, no search.
- Q6: separate informational self-review of 40 fixed-seed rows per split, actually read, with every unrealistic row/reason recorded. Self-review cannot satisfy R6b.
- Q7: independent deterministic 1% rerender with identical shard SHA-256s.
- Q8: datasheet/sources with URLs, retrieval date, licenses/attribution, full split/L1/L3/region/language/client counts, assumptions/floor effects/limitations/intended use; acceptance counts by path and L3.
- R1: actual top-10 merchant L2 shares within +/-30% relative of inherited l3_weights.csv frequency targets; list source shortfalls.
- R2: zero denylisted-category rows and zero processor/L2 implausibilities; recurring/PAD renders only recurring-plausible leaves.
- R3: 100% rows carry per-L3 bookkeeping rule id; all 338 taxonomy rules retained and uncertain leaves listed.
- R4: no individual store-number or terminal token exceeds 0.1% of all rows; report top-20 non-name tokens before/after, separating structural words from identifiers.
- R5: >=5000 government/tax rows, CA federal/QC/three other provinces and US federal/three states, EN/FR bill/PAD descriptors and explicit taxonomy mapping.
- R6b: INDEPENDENT label-precision review of 300 fixed-seed random merchant rows, 50 per split; reports/precision_sample.jsonl records descriptor, L3, acceptance path and provenance. Implementation agent does not judge this sample. Parent supplies independent reviewer. Target <=5% wrong; pending independent review is not PASS.
- R7: zero intersection/address-pattern merchant names; zero utility/telecom/insurance bill rows outside authored sourced biller list.

## 6. Procedure

1. Push registration before v4.2 implementation/build; inventory existing sources.
2. Read public biller pages; author keyword/contradiction/nonbusiness/biller/range
   contracts and bounded v4.1 adaptation; freeze before augmentation and scoring.
3. Build new root, measure full-population integrity/leakage/acceptance/coverage,
   source shortfalls and geography. No final-test-informed rule changes.
4. Run same capped baselines, train-only lookup and deterministic 1% rerender.
5. Prepare independent merchant precision sample without judging it. Separately
   read informational self-review sample and record reasons; no subsequent tuning.
6. Write reports/datasheet/hashes and sections 9-11; append notebook results;
   publish only authorized documents and remove temporary publication worktree.

## 7. Acceptance gates

All Q1-Q8 and R1-R5/R6b/R7 required. Missing measurement FAIL. R6b remains pending
until parent independent review; no overall acceptance before that verdict.
Section 5 must remain byte-identical. Failed gates stay visible.

## 8. Deliverables

F:/projects/finance-models-data/synthetic/categorizer-v4.2/ shards, frozen parents,
train index, inherited and new contracts, receipts/hashes, acceptance/drop/amount/
coverage/leakage/token/frequency diagnostics, comparison baselines, self-review,
precision_sample.jsonl and datasheet. Uncommitted catv42_*.py/CATV42_NOTES.md.
Registration and results commit SHAs. Independent verdict supplied by parent.
'''

def git(*args: str) -> str:
    return subprocess.check_output(['git','-C',str(ROOT),*args],text=True).strip()

def main() -> None:
    if WT.exists():raise FileExistsError(WT)
    git('fetch','origin','main')
    git('worktree','add','--detach',str(WT),'origin/main')
    p=WT/REL;p.write_text(PLAN,encoding='utf-8',newline='\n')
    subprocess.run(['git','-C',str(WT),'add',REL],check=True)
    subprocess.run(['git','-C',str(WT),'commit','-m','Register precision-first categorizer v4.2 plan','-m',TRAILER],check=True)
    subprocess.run(['git','-C',str(WT),'fetch','origin','main'],check=True)
    subprocess.run(['git','-C',str(WT),'rebase','origin/main'],check=True)
    subprocess.run(['git','-C',str(WT),'push','origin','HEAD:main'],check=True)
    sha=subprocess.check_output(['git','-C',str(WT),'rev-parse','HEAD'],text=True).strip()
    (ROOT/'experiments/statement-trial/catv42_registration.txt').write_text(sha+'\n',encoding='utf-8')
    git('worktree','remove',str(WT))
    print('REGISTRATION',sha)

if __name__=='__main__':main()
