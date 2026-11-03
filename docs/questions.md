# Questions for the first statement dataset

Canada/Quebec, English and French, and permitted access to statements from
multiple banks are already confirmed. The following is the consolidated list
of remaining information. Analysis and specification drafting can proceed with
the stated defaults; actual document annotation and hardware measurements need
the corresponding details.

1. **Bank and account coverage:** Which banks and account products should the
   first version support: personal chequing, business chequing, savings, or credit
   cards? Working default: inspect the permitted corpus first; design multi-account
   and explicit-currency contracts with separate product semantics.
2. **Statement inventory:** Approximately how many distinct statements/months
   are available per bank, how many are English/French, and which have selectable
   text versus scans? Working default: use the available corpus for exploration
   and make no assumption that it is large enough for release claims.
3. **Cross-checking exports:** Are matching CSV or OFX exports available for any
   statement periods? They can help verify transactions, while the visible PDF
   remains the reference for printed values and evidence. Working default: manual
   PDF verification.
4. **Local device and storage:** What computer will run private evaluation and
   the first app: OS, processor/chip, RAM, and any GPU? Is encrypted storage already
   configured there? Working default: the thesis's 16 GB laptop target; no verified
   hardware or storage configuration is assumed.
5. **Existing finance integration:** CSV companions plus canonical JSON are now
   the agreed first output. If an existing finance database should receive these,
   what input contract does it accept? No database integration is assumed.
6. **Workload and latency:** How many statements/pages form a typical batch, and
   what processing time would be acceptable for that batch? Working default:
   asynchronous single-user processing, with latency measured before choosing a
   model or context size.
7. **Annotation capacity:** Who can verify the initial gold labels, and roughly
   how much time is available for this? Working default: a small manually verified
   reference set, with explicit ambiguity notes and review of critical fields.
8. **Experiment budget:** What total compute budget should constrain the first
   synthetic-data and fine-tuning experiments? Working default: baseline-first,
   the authored 24-case fictional pilot, and no paid workloads until a budget and approved execution
   path exist.

The current executor supports Linux/ext4 and requires systemd user services,
delegated cgroups v2, bubblewrap, and a copied local runtime bundle. A macOS or
Windows deployment needs a later supported adapter rather than an unconfined
fallback. The packaged currency snapshot is an honestly labeled four-currency
fictional fixture; choose authoritative licensed metadata before broader real
currency/historical coverage. These are setup decisions for the user's local
pilot, not questions blocking code authoring.

These questions request missing project details. They are not a request to upload
private financial content to this OVH workspace or to authorize any workload.

## 2026-10-30: private local training

- **Local LoRA of 4B on real data?** Requires explicit user approval; default is fictional-only LLM extraction training. See [playbook](playbook.md#privacy-consequences-as-decisions).

- 2026-11-02: Onboarding must record whether a client is a business, household or mixed (sole proprietor). The business lookup gate (matcher-proof plan B-D1) depends on it; mixed clients lose household-key coverage.

## 2026-11-03: rc2 planning

- **Why did rc1 ship arm a (lookup + TF-IDF) and not the v6 PM model?** PM scored higher on real dev (0.723-0.729 @ 0.986-0.988; unseen 0.368-0.383 @ 0.950-0.961, `reports/v7-ledger-dataset.md`) but rc1 packaged the earlier `Models` arm a with no synthetic tiers. The rc2 plan scores PM as baseline A0p; record the reason when the user answers.
- **Should a frozen rc2 ever be scored on the spent holdout (D-010)?** The holdout was scored once for rc1 and its gold is Opus-labelled. Not tonight; a decision is needed before any rc2 holdout score, and the result would not be a fresh measurement.
