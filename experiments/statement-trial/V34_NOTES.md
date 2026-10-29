# v3.4 incremental pilot

Implementation is uncommitted on experiment/statement-trial. Plan publication:
4943ca3 on main. Local execution is authorized on Humza-Desktop.

The v34 modules are isolated adaptations of the v33 pipeline. The accepted
v3.3b-full layer and v3.2 source are read-only. v34_prepare.py registers 50
households and hashes every accepted-parent file. v34_batch_world.py loads
hash-verified fictional checkpoints, repairs the selected households and writes
only their statement truths into v3.4-full/batches/pilot-001.

Merchant display corrections preserve the original merchant-ID derivation and
reserved split identities. Complete names and suffix tokens replace character
truncation; repeated identity tokens are corrected at catalogue construction.
Rendered accounts are masked, Canadian institutions receive Canadian mailing
locations, and interest is repriced using the existing actual/365 product rules.
Legacy gratuitous installment schedules are collapsed; future generation keeps
the existing 3% eligibility rule with dates at least seven days apart.

v34_pipeline.py runs rendering, local prefetched GPU OCR, task construction,
evidence-label policy repair/audits and the existing realism checker sequentially.
Rendering uses two workers with one native thread each. OCR has one GPU owner.
Only the existing PROFILE-FIT checker reads the four authorized aggregate JSONs;
no bounds are printed. No private originals, hosted inference or uploads.

v34_finish.py does not filter examples. It writes all policy failures, full-chat
token counts, a messages-only export and 30 complete review examples with at
least half non-CSV. Parent hashes must still match. Independent review remains
pending; no later household batch is authorized by this entry point.

Source review and syntax parsing are separate from actual dataset gates. No new
tests or project-wide validation are authored. Runtime reports belong under the
pilot's reports directory. Failed gates must not be described as a passing or
accepted batch, and the pilot does not establish the final 1000-household targets.
