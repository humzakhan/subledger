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
5. **First useful output:** Should the first successful import produce a CSV,
   structured JSON, or records for an existing finance database? If a database,
   what input contract does it accept? Working default: reviewed CSV plus JSON
   retaining source evidence and validation results.
6. **Workload and latency:** How many statements/pages form a typical batch, and
   what processing time would be acceptable for that batch? Working default:
   asynchronous single-user processing, with latency measured before choosing a
   model or context size.
7. **Annotation capacity:** Who can verify the initial gold labels, and roughly
   how much time is available for this? Working default: a small manually verified
   reference set, with explicit ambiguity notes and review of critical fields.
8. **Experiment budget:** What total compute budget should constrain the first
   synthetic-data and fine-tuning experiments? Working default: baseline-first,
   a 500-example pilot, and no paid workloads until a budget and approved execution
   path exist.

These questions request missing project details. They are not a request to upload
private financial content to this OVH workspace or to authorize any workload.
