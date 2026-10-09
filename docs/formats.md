# Local reference formats and optional OCR

Reference formats are proposed from registered, immutable PDF evidence on the
operator's local runtime. No real reference PDF was supplied or inspected during
this implementation. No bank coverage, OCR accuracy or runtime success is claimed.
No tests were authored and no application, OCR, rendering or validation workloads
were run. Source/SDK review and syntax authoring inspection are separate evidence.

## Reference format registration

`finlab.formats.propose_profile(session, document_id) -> ArtifactRef` requires
current access permission and a successful/partial registered stage with an
`evidence` artifact for the exact original. It verifies both original and evidence
hashes. A `format-profile-v1` proposal contains page dimensions, rotation, crop,
content bounds, fixed spatial occupancy counts, table geometry/column bands,
row/column/token counts, backend version and opaque provenance hashes. It contains
no words, financial values, account labels, source paths, institution names,
permission prose, executable HTML/CSS or model prompts. Geometry can still be
sensitive: profiles remain local private derivatives, not public anonymized data.

Exactly one evidence revision is selected. If several completed stages contain
different evidence objects, the local coordinator must explicitly register one
with `session.put_named('format-evidence', document_id, evidence_ref)`. That
selection must still belong to a completed stage for this document. Existing
proposals are immutable and remain pinned to their initial evidence. A changed
permission fingerprint blocks reuse; this version does not implement replacement
proposal or approval revisions. Permission to train or redistribute is separate
and is never granted by this mapping.

`approve_profile(session, profile_artifact_id, *, reviewer_id, template_layout,
group_id, visible_layout_checked, permission_checked, template_family_id=None)
-> ArtifactRef` records an explicit local operator review. Both checked flags
must be literally true. `template_layout` is one of `ledger`, `banded`, `compact`;
it chooses trusted packaged code, never arbitrary reference-derived code.
The default opaque template family is the profile digest; operators should supply
a shared family ID when multiple documents share a correlated template design.
Review IDs, family IDs and group IDs must be opaque code-like identifiers.

The distinct `format-approval-v1` receipt binds document, original, profile,
permission fingerprint, reviewer, layout, template family and correlation group.
It is registered in `format-approvals` by receipt SHA and in
`format-profile-approvals` by profile SHA. Immutable `format-family-links` and
`format-document-links` prevent changing a reviewed family/document's mapping or
group. The caller owns any frozen recipe/split membership: **all correlated
profiles, template families, parent records and variants must stay together**.
The receipt is a visible-layout mapping review, not gold review or publication
permission. Registration records are crash-retryable but multiple catalog writes
are not one SQLite transaction; incomplete linkage is rejected until retried.

`validate_approval(session, approval_artifact_id, *, document_id,
profile_artifact_id, template_layout=None, template_family_id=None, group_id=None)`
returns `FormatApproval` only for a registered selected receipt whose exact
subjects and linkage match. Recipe consumers must pass their layout/family/group
expectations, not merely test whether a digest exists.

`register_format(session, payload) -> dict[str, str]` is the root command-map
helper. The strict payload contains `document_id` and optionally
`approval_artifact_sha256`. It returns opaque IDs and `status='proposed'` or
`'approved'`; approved output also contains the trusted layout/family/group.
Root must first arrange confined intake when evidence is absent. This helper
does not decode PDFs or manufacture human approval from a workflow signal.

## Optional local OCR

Model files, the manifest and every model directory must belong to root or the
runtime user, with group/world write bits unset. The manifest requires Heron's
`preprocessor_config.json` in addition to configuration and weights. These setup
checks reduce substitution risk; keep the entire runtime unchanged during use.
The host checks ownership before launch. Confined workers repeat all mode/hash
checks but skip uid comparison because user namespaces map host root to an
overflow uid; direct adapter calls retain ownership checking by default.

`finlab.ocr.extract_ocr(path: Path, *, document_id, original_sha256,
limits: Limits, artifacts_path: Path) -> EvidenceDocument` is an explicit confined
worker task. Import it only for `ocr_backend=docling`; existing native intake
remains available. Root uses it for selected `needs_ocr` inputs, not every PDF.
It requires Docling **2.135.0** and prefetched CPU EasyOCR EN/FR, Heron layout and
accurate TableFormer weights. The fixed pipeline uses real backend text regions
and table-cell geometry, zero-based page indices, top-left points, raw original
text and native/OCR token origin. Region strings stay indivisible: word boxes are
never fabricated by splitting text. Cell text is supported only by actually
contained tokens; a region spanning columns does not become invented cell text.

Evidence always remains `partial` (or `failed` without pages): `ocr_unreviewed`,
low confidence, missing geometry, missing pages, spanning cells, unsupported
multipage-table provenance and unsupported cell text remain explicit issues.
This evidence does not become gold. The legacy word contract has no per-token
confidence scalar; low confidence is retained as a page issue, not rounded into
a false correctness claim. Backend scalar options include the model manifest
SHA, language, engine/device, region unit, raster scale and algorithm flags.

Input bytes/hash, page count, page dimensions, embedded-image pixels, 3x raster
pixels, retained token/cell counts, table dimensions and serialized evidence bytes
are bounded. Native/parser allocations happen before Python can count output;
the confined worker must enforce RSS, CPU/tasks/open-file limits and wall time,
and kill the whole scoped job on cancellation. Queues/batches and parser/native
threads are fixed to one. PDF/file contexts and retained page resources close.
Default page crop/origin is required for OCR in this version; nondefault PDF
CropBox/origin fails with `ocr_crop_geometry_unsupported` instead of claiming a
coordinate transform. Native intake still records its existing crop geometry.
Raster crop variants encoded into a default-page PDF are distinct from CropBox.

Downloads, remote services, external plugins, picture/code/formula enrichment,
GPU use and model compilation are disabled. `HF_HUB_OFFLINE=1` and
`TRANSFORMERS_OFFLINE=1` are set before heavy imports. These are defense in depth;
root must mount `/runtime` read-only and deny outbound network at the OS boundary.
No direct Tesseract executable is invoked. Missing models/dependencies/version
mismatches produce payload-free typed `FinlabError` codes. No backend exception
text is exposed by the adapter.

## Model bundle contract and prefetch recipe

Root config supplies `ocr_artifacts_subdir: models/docling` and pins
`ocr_manifest_sha256`; the worker receives `/runtime/models/docling`.
`inspect_model_bundle(artifacts_path: Path, *, expected_manifest_sha256=None)
-> dict` hashes the manifest and **all** declared files before backend import.
It rejects duplicate/traversing paths, symlinks, special files, nested mounts,
undeclared files and file/hash/size mismatches. Manifest limit is 1 MiB, 4096 model
files, 20 GiB total, with at most 12 relative path components. Returned metadata:
`backend='docling'`, `backend_version='2.135.0'`, `manifest_sha256`, `file_count`,
`size_bytes`, and `backend_options` (flat scalar values). Root includes these in
stage dependencies and compares evidence options with its selected bundle.
Adapter repeats inspection before heavy load; this is intentionally conservative
and may require a later measured optimization for large pinned bundles.

`manifest.json` is UTF-8 JSON, with strict keys:

```json
{
  "contract_version": "docling-models-v1",
  "backend": "docling",
  "backend_version": "2.135.0",
  "files": [
    {
      "path": "EasyOcr/latin_g2.pth",
      "sha256": "<actual 64 lowercase hex characters>",
      "size_bytes": 1,
      "license": "<verified license identifier or local provenance reference>"
    }
  ]
}
```

This is a schema illustration, **not a valid provisioned manifest**. Include
every real bundle file with its actual digest/size/license. Directory layout:

```text
models/docling/
  manifest.json
  EasyOcr/craft_mlt_25k.pth
  EasyOcr/latin_g2.pth
  docling-project--docling-layout-heron/
    config.json
    preprocessor_config.json
    ... actual Transformers weights and other prefetched files ...
  docling-project--docling-models/model_artifacts/tableformer/accurate/
    tm_config.json
    tableformer_*.safetensors
    ... actual auxiliary files ...
```

On the operator's separately authorized networked setup machine, use the pinned
SDK utility (never in private processing):

```sh
docling-tools models download layout tableformer easyocr \
  --easyocr-lang en --easyocr-lang fr --output-dir /local/prefetch/docling
```

Record upstream model revisions and licenses, hash every prefetched file into
the manifest, pin the manifest hash, and install the complete bundle under the
read-only runtime root. Prefetch may download additional language/engine/model
files; either include every retained file in the manifest or remove unused files
on the setup machine. The joint EN/FR reader uses the Latin recognition network.
No dependency/model prefetch command was executed for this implementation.

Docling's [official offline/resource options](https://docling-project.github.io/docling/usage/advanced_options/)
explain prefetching and distinguish disabled remote services from model download
control. APIs were compared with the restored 2.135.0 SDK source, including
`DocumentStream`'s required `BytesIO`, `EasyOcrOptions.download_enabled`, retained
`Page.cells`, TableFormer page-coordinate conversion and parser thread options.
This source inspection does not establish runtime behavior or isolation.
