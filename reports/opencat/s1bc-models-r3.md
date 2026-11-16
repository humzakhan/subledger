# OpenCat base-model licences and R3 candidates

Research date: 2026-11-16. Hub evidence and weights were fetched from the official `Qwen` organisation on Hugging Face, without a token. No model was loaded or run. Ledger screening used metadata and aggregate queries only; no candidate ledger was bulk-downloaded.

## Base-model licence evidence

Hub model-card metadata uses the exact field `license: apache-2.0` for all three repositories. In the cards below, no model-specific acceptable-use policy or additional use restriction was found. Apache-2.0 still requires its licence/notice and change notices to be preserved on redistribution, grants no trademark rights, includes a patent grant with a patent-litigation termination clause, and disclaims warranty. The two reranker repos do **not** contain a separate `LICENSE` file at the pinned revision; the Qwen3.5 repo does.

| Official repository | Pinned revision | License field | Saved evidence (SHA-256; bytes) | Standalone LICENSE | Apache-2.0 assessment |
|---|---|---|---|---|---|
| [Qwen/Qwen3-Reranker-0.6B](https://huggingface.co/Qwen/Qwen3-Reranker-0.6B/tree/e61197ed45024b0ed8a2d74b80b4d909f1255473) | `e61197ed45024b0ed8a2d74b80b4d909f1255473` | `apache-2.0` | [README.md](../../../finance-models-data/opencat/base/licences/Qwen/Qwen3-Reranker-0.6B/README.md) - `5bba8c734f6dd3ae48317b4139317e45a7fce48fc55e15670b23a0dd15492ab6`; 14,742 | Not present | **Confirmed by Hub card metadata**; preserve evidence that the repo lacks a standalone license text. |
| [Qwen/Qwen3-Reranker-4B](https://huggingface.co/Qwen/Qwen3-Reranker-4B/tree/22e683669bc0f0bd69640a1354a6d0aebcfeede5) | `22e683669bc0f0bd69640a1354a6d0aebcfeede5` | `apache-2.0` | [README.md](../../../finance-models-data/opencat/base/licences/Qwen/Qwen3-Reranker-4B/README.md) - `b7cf82b30d5e38cd1a02ca7cfd60c26c0e3664cb31b2c4b661550a93c9281bee`; 14,707 | Not present | **Confirmed by Hub card metadata**; preserve evidence that the repo lacks a standalone license text. |
| [Qwen/Qwen3.5-9B](https://huggingface.co/Qwen/Qwen3.5-9B/tree/c202236235762e1c871ad0ccb60c8ee5ba337b9a) | `c202236235762e1c871ad0ccb60c8ee5ba337b9a` | `apache-2.0` | [README.md](../../../finance-models-data/opencat/base/licences/Qwen/Qwen3.5-9B/README.md) - `c5f5a8c2dddab69cfbf05279235aa5fddb137939a06539c4c7637aa900fef6d0`; 77,643; [LICENSE](../../../finance-models-data/opencat/base/licences/Qwen/Qwen3.5-9B/LICENSE) - `bbedc3fda3305820b977265f01b8619d87570a6739de3a5582c3464840f1e57a`; 11,544 | Present (Apache License, Version 2.0) | **Confirmed** by both Hub card metadata and the repo's Apache-2.0 text. |

The saved cards preserve the exact front matter; the Qwen3.5 `LICENSE` is the full Hub file at its pinned revision. Hub files are linked above at immutable revisions. The 0.6B [card](https://huggingface.co/Qwen/Qwen3-Reranker-0.6B/blob/e61197ed45024b0ed8a2d74b80b4d909f1255473/README.md), 4B [card](https://huggingface.co/Qwen/Qwen3-Reranker-4B/blob/22e683669bc0f0bd69640a1354a6d0aebcfeede5/README.md), and Qwen3.5 [card](https://huggingface.co/Qwen/Qwen3.5-9B/blob/c202236235762e1c871ad0ccb60c8ee5ba337b9a/README.md) list the license field. The Qwen3.5 card links to its [LICENSE](https://huggingface.co/Qwen/Qwen3.5-9B/blob/c202236235762e1c871ad0ccb60c8ee5ba337b9a/LICENSE).

## Download manifest summary

The two requested reranker snapshots completed at the immutable revisions above. Full repository snapshots include safetensors, tokenizer/configuration, and associated repository files. SHA-256 and exact byte size are recorded for every downloaded file in [MANIFEST.json](../../../finance-models-data/opencat/base/MANIFEST.json).

| Model directory | Files | Total bytes (decimal GB) | Safetensors |
|---|---:|---:|---|
| `F:/projects/finance-models-data/opencat/base/Qwen3-Reranker-0.6B/` | 14 | 1,207,488,344 (1.207 GB) | `model.safetensors` (1,191,588,280 bytes) |
| `F:/projects/finance-models-data/opencat/base/Qwen3-Reranker-4B/` | 17 | 8,059,548,421 (8.060 GB) | Two shards: 4,058,781,760 and 3,984,833,200 bytes |

Integrity was checked against every manifest entry after download: all 31 files were present with matching recorded sizes and SHA-256. Qwen3.5-9B was inspected for licence evidence only; its weights were not requested or downloaded.

## R3 candidate screen

Pass means the public source has actual row-level transactions, date/description/vendor, amount, the publisher's own expense labels, and a licence within the requested allowlist that permits evaluation and redistribution with applicable attribution. Passing civic ledgers are real but are large municipal-government systems, not small-business/nonprofit books; the target-population gap is material. This search found no small-organization source that passed all gates.

| Candidate and source | Licence / terms evidence; evaluation and redistribution | Fields and approximate size | Distinct categories | Decision |
|---|---|---|---:|---|
| [Open Collective public GraphQL API](https://developers.opencollective.com/) and [Terms of Service](https://opencollective.com/tos) | API docs say it provides access to account financial data including expenses. Terms say: "Develop or use any third-party applications that interact with our Platform without our prior written consent". Dataset-specific reuse licence not found. **Evaluation:** no, unless written consent is obtained. **Redistribution:** no permission established. | Expense rows are available through the public API, but exact label fields, usable row count and category set were not confirmed; no extraction was made. | Unknown | **Fail.** Public API access is not a reuse licence; the terms require prior written consent for third-party apps that interact with the platform. Public expense visibility does not authorize redistribution of derived benchmark records. |
| [Toronto PCard Expenditures](https://open.toronto.ca/dataset/pcard-expenditures/) | Open Government Licence - Toronto. The licence says users may "Copy, modify, publish, translate, adapt, distribute" for lawful purposes, with source attribution and a licence link. [Licence text](https://open.toronto.ca/open-data-licence/). **Evaluation:** yes. **Redistribution:** yes with attribution; licence excludes personal information and unauthorized third-party rights. | Transaction date, merchant name, transaction amount/currency, G/L account and description, cost centre, purpose. About **866,457** rows in the official datastore. | **631** distinct G/L account descriptions (aggregate query). | **Pass.** Real City of Toronto PCard purchases with City expense-account labels and an allowlisted OGL. Civic-only domain and very large scale limit resemblance to a small business ledger. |
| [Checkbook L.A. Data](https://controllerdata.lacity.org/dataset/Checkbook-L-A-Data/pggv-e4fn) | Official dataset metadata identifies "Creative Commons Attribution 4.0 International" and links to [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/legalcode). **Evaluation:** yes. **Redistribution:** yes with attribution. | Transaction date, vendor name, dollar amount, account name/code, expenditure type, department, description, payment fields. About **6,621,747** rows; official API metadata aggregate. | **377** distinct expenditure types (aggregate query). | **Pass.** Real City of Los Angeles payments with City classifications under an allowlisted CC BY licence. Large municipal ledger, not small-organization books; short internal codes may require interpretation. |
| [Mendeley Bank Transactions Dataset](https://data.mendeley.com/datasets/dnxtg6n4rv/1) and [MoneyVis paper](https://people.cs.nott.ac.uk/blaramee/research/financeVis/firat23moneyVis.pdf) | CC BY 4.0. The paper describes bank-assigned transaction types; the repository says it is "an anonymized open bank data set". **Evaluation:** yes. **Redistribution:** yes with attribution under CC BY 4.0. | Over **6,500** real retail-bank transactions: date, description, amount/debit-credit, balance, transaction type. The paper lists **13** bank-issued transaction-type codes; author-created spending labels are a separate derived categorization. | 13 source transaction types (not organization expense categories) | **Fail for this R3 slice.** Open and real, but it is household retail-bank activity, not a small organization's ledger; the supplied labels are bank transaction types, not the organization's own expense/category labels. |
| [Atlanta Open Checkbook Ledger Dataset](https://atlanta.data.socrata.com/dataset/Open-Checkbook-Ledger-Dataset/jmke-icfi) | The official dataset metadata/API has no licence field or attached dataset terms (`license: null`). **Evaluation:** unknown. **Redistribution:** unknown. | Check date, invoice description, amount, vendor, account and `Expense_Category`. About **1,865,442** rows (public aggregate API query). | **26** distinct expense categories (public aggregate API query). | **Fail.** Strong transaction/label fit, but no allowlisted licence or permission for redistribution was identified. |

### Rejected synthetic example

[Kaggle PaySim](https://www.kaggle.com/datasets/ealaxi/paysim1/metadata) is explicitly described as a synthetic simulator output built from aggregated private transaction data. Reject it as an R3 real-ledger candidate; its fraud/type labels are not an organization's expense categories. No data was downloaded.

### Open Collective scope and reuse decision

The official [GraphQL documentation](https://developers.opencollective.com/) advertises queries for account data and expenses, so it is a plausible discovery endpoint. The current [Terms of Service](https://opencollective.com/tos) prohibit third-party applications interacting with the platform without prior written consent, including extraction scripts. Separately, expense submitter guidance says only the expense amount and description are public; this does not create an open-data licence. Treat API availability and public visibility as access only. Do not use Open Collective data in an evaluation or publish derived examples unless the platform and relevant data owners grant the needed written permission and licensing.

## Five-line summary

Apache-2.0 is confirmed by official Hub metadata for both rerankers; Qwen3.5-9B additionally has a standalone Apache-2.0 LICENSE.
The 0.6B and 4B pinned downloads completed; all 31 file hashes and sizes match MANIFEST.json; neither model was loaded.
Toronto PCard Expenditures and Los Angeles Checkbook L.A. pass the licence, row-field and own-label screen, with attribution.
Open Collective, Atlanta Checkbook and Mendeley MoneyData fail this R3 screen for permission or label/population mismatch.
PaySim is synthetic and rejected; no candidate ledger was bulk-downloaded.
