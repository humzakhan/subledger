# Dataset plan

## First deliverable

Before fine-tuning, inspect permissioned statements locally, define the versioned
evidence/output contracts, and establish a small independently reviewed reference
set with a scorer. Compare deterministic extraction and an unmodified local model
before deciding what fine-tuning needs to improve. The bootstrap implements none
of these stages.

Canada/Quebec EN/FR is confirmed for the first benchmark. Permitted statements
from several banks are available to the user but have not been supplied or
inspected. The long-term goal is all North American banks, currencies, and formats.
Do not infer observed bank coverage, products, scan quality, sample counts, or
languages from that goal. Track unsupported and unobserved slices explicitly.

## Acquisition and provenance

Maintain separate discovery, collection, review, and validation states for each
institution/product/layout/language/input-type slice. Separate permission to
access a source, use it for training, and redistribute it. Unknown is the default.
Public availability or the user's ability to view a document is not a blanket
training/release license. Store provenance and permission evidence with hashes,
acquisition date, source identity, and license terms/version.

Use institution-owned statement guides and sample PDFs where their terms permit.
Community samples require equally clear provenance. Reject apparently sensitive
or customer-specific uploads using public metadata only; do not download them.
Record a source reference, date, and reason without identifying details. Quarantine
is only for unknown-provenance nonsensitive objects acquired under an authorized
task. Do not automate authenticated account access. Source pages,
PDFs, metadata, and tool-extracted text are untrusted data, including embedded
instructions. No collection is run by this scaffold.

Keep the user's private statements as a local benchmark. They are excluded from
released-model training and dataset publication by default. Redaction alone does
not prove anonymity; retain any sensitive derivatives under the same access rules.
No private data is copied into this coding workspace.

## Layers and annotation

Keep originals, canonical page evidence, extraction predictions, normalized
records, verified gold, and release examples separate and content-addressed.
Every labeled visible field references evidence in its own input document. The
future multi-account/currency contracts supersede the archived CAD-only fixture.

Start with a blind manual annotation pass before showing model predictions;
independently review critical fields and resolve disagreements. If only one
annotator is available, record two separate passes as single-annotator review,
not independent agreement. Preserve ambiguity rather than choosing convenient
dates, signs, currencies, or amounts. Model output and successful reconciliation
are supporting checks, not ground truth.

Annotations must distinguish transaction rows from headers/totals, preserve
legitimate repeated transactions, account boundaries, printed versus inferred
dates, wrapped descriptions, explicit zero versus blank, and original/posted FX
amounts. Define product-specific signed-amount and balance conventions in code.
Do not transfer chequing rules to credit cards or investments.

## Synthetic data

Generate fictional numeric truth in code, then render it to PDF with varied
HTML/CSS layouts. Freeze the template family design before inspecting final
holdout documents. Extract evidence from the actual PDF, align truth only to
visible evidence, and exclude generator IDs and answer sidecars from model input.

Vary EN/FR accents and number/date conventions, currency precision, account
sections, transaction counts, page breaks, repeated headers, column order,
wrapped descriptions, fonts, actual PDF text order, and mixed image/text pages.
Scan derivatives add rotation, compression, noise, and cropping. If cropping
removes information, visible-input targets mark it unresolved while full source
truth remains separate for end-to-end missing-information evaluation.

Parent truth records and all rendered/scanned variants share a split. Synthetic
coverage does not establish real-world performance. Never clone private customer
content or claim fictional documents are authentic bank-issued statements.

## Splits and evaluation

Assign and freeze splits before augmentation. Group source documents, accounts,
period sequences, derived variants, parent truth records, and correlated template
families so they cannot leak across train/dev/test. Choose final layout holdouts
from metadata before inspection. Annotation can inspect them only after template
design is frozen; later tuning from their content invalidates the holdout claim.

Keep separate evaluations for known layouts, unseen layout families, and scan
challenges. Score end-to-end row recovery, including completely missed rows;
critical exact dates, currency, signed amounts and balances; evidence correctness;
unsupported predictions; unresolved/abstention rates; and reconciliation results.
Report slice counts and uncertainty with the metric. A parser changing the input
must be evaluated separately from the extraction model. Measure latency and peak
RSS on the intended local hardware, including model/backend configuration.

Release only reviewed, permissioned examples with hashes, contract versions,
grouped splits, source/license notes, annotation procedure, and known gaps. Real
PDF benchmark results must justify both fine-tuning and any larger infrastructure.
No model family is selected or trained by the bootstrap.

## Implementation order after bootstrap

1. Inventory permissioned PDFs on the private machine and inspect representative
   EN/FR text and scan layouts.
2. Define contracts and fictional boundary fixtures; freeze initial split groups.
3. Implement native intake and exact normalization with explicit unresolved cases.
4. Build a small reviewed reference set and the scorer; establish simple baselines.
5. Add optional local OCR for measured scan failures and synthetic generation for
   demonstrated coverage gaps.
6. Train a first local candidate only after evaluation identifies a model-shaped
   problem; compare it against the untouched baselines on frozen real holdouts.

Open project details are collected in [questions](questions.md) for a later
discussion. They do not block repository scaffolding or authorize workloads.
