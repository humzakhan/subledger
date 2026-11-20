# M4 Phase A licence ledger

Source review by GPT-6.2 Sol on 2026-11-19. The decisions below apply to the named inputs and uses. The six font binaries were verified during the smoke render. Base-model evidence is from the repository's pinned publisher receipt. The model, external vocabularies and OCR bundles were left outside the smoke runtime. Final corpus and weight publication require an owner-approved manifest.

| Input and version | Access | Use in training | Redistribution | Terms, evidence and obligations |
| --- | --- | --- | --- | --- |
| Liberation Sans Regular and Bold. Debian `1:2.1.5-3build1`. | Permitted. Packaged copies verified. | Permitted under SIL OFL 1.1 for rendering training inputs. Corpus admission remains conditional on M4 lineage and review. | PDF embedding permitted under OFL. Loose fonts may be bundled under OFL with the notice and licence. | Keep notices with font distributions, preserve OFL on the fonts, observe reserved names, and avoid selling the fonts by themselves. The OFL does not extend to documents created with the fonts. [Packaged licence](../../src/finlab/synth/assets/licenses/liberation-fonts.copyright.txt) |
| DejaVu Serif, Serif Bold, Sans and Sans Bold. Debian `2.37-8build1`. | Permitted. Packaged copies verified. | Permitted under Bitstream Vera terms for rendering training inputs. Corpus admission remains conditional on M4 lineage and review. | Permitted with notices, including the notices in a PDF/font release package. | Bitstream Vera notice and trademark/permission text travel with redistributed font copies. DejaVu changes are public domain. Observe naming restrictions for modified fonts and the standalone sale restriction. [Packaged licence](../../src/finlab/synth/assets/licenses/dejavu-fonts.copyright.txt) |
| M4-authored template, generic layout wording and fictional smoke descriptions, Phase A revision. | Permitted for this local implementation and smoke. | Phase A smoke pool and output are excluded. The layout and generic wording may proceed to Phase B review. | Pending release approval and a corpus-specific permission receipt. | Exact source hashes are in the inventory. New Phase B vocabulary, prompts and fixtures need their own pins and decision. [Inventory](generator-inventory.json), [project data policy](../../docs/northstar/04-data-privacy.md) |
| M3 public f01–f04 structural descriptors. | Permitted for the design-only projection and smoke. | Conditional on the frozen reusable design pins and the custodian's overlap receipt. | Pending corpus approval for the rendered combination. | Hash the reusable shape, positions and font identifiers. Reserved M3 materials and test data are excluded. [Public design plan](../../planning/plans/2026-11-19-m3-reading-bench.md) |
| v4 Places v1 pool and inherited places inputs. Release `2026-10-21.0` appears in provenance notes. | Historically local/public for qualifying records. Exact M4 source and record set unverified. | Unknown for the exact inherited pool. Blocked. | Unknown for the exact inherited pool. Blocked. | Row-level Overture terms mix CDLA-Permissive-2.0, Apache-2.0 and CC0-1.0. NSI/chain and Wikidata terms also require source tracking. Preserve attribution and notices for each applicable record. No direct latest Foursquare source was acquired in the historical build. [Places notes](../../experiments/statement-trial/PLACES_NOTES.md), [v4 README](../../experiments/llm-gen-v4/README.md) |
| Trial public-bank template references, historical host font faces, and v4 system font resolution. | Public reference access is documented. Exact reference and font files are unpinned here. | Unknown. Blocked. | Unknown. Blocked. | The trial docs explicitly restrict reuse of derived layouts. Generic CSS font aliases cannot establish the actual font identities or terms. [Trial README](../../experiments/statement-trial/README.md), [v4 styles](../../experiments/llm-gen-v4/layouts/__init__.py) |
| Legacy merchant vocabularies, external WordingArtifact, Synth5 and v5 lexica, and v4.3–v4.5 derived merchant decisions. | Repo source review only. | Unknown lineage and permissions. Blocked. | Unknown. Blocked. | Require exact source terms and output-use evidence for each pool and any model-generated authoring or decisions. Phase B starts with fresh fictional vocabulary. [Audit](generator-audit.md) |
| Private-derived geometry, descriptors, rates, thresholds, aggregates and other gated inputs. | Excluded from Phase A. | Prohibited for Open weights. | Prohibited for the Open corpus. | Private evaluation is governed by the project data policy. [Data privacy](../../docs/northstar/04-data-privacy.md) |
| M4 OCR recognition/detection models, dictionaries and external assets. | No bundle selected in Phase A. | Unknown. Blocked until evidenced. | Unknown. Blocked until evidenced. | Pin each code/weight/auxiliary file, exact licences and any output terms. Record offline setup and accommodation of attribution requirements. [Offline bundle interface](../../src/finlab/ocr.py#L72) |
| `Qwen/Qwen3.5-9B` publisher repository at `c202236235762e1c871ad0ccb60c8ee5ba337b9a`. | Public access documented. | Apache-2.0 permits use and adaptation. Actual SFT is a later milestone. | Apache-2.0 permits redistribution with its conditions. Approval of the tuned release remains separate. | Ship the licence, applicable NOTICE and copyright/patent/trademark attribution, and mark modified files. The existing quantized benchmark file is a separate artefact from the SFT checkpoint. [Pinned publisher evidence](../opencat/s1bc-models-r3.md) |

## SHA-256 pins

Font and licence text versions come from the [asset manifest](../../src/finlab/synth/assets.py#L39). Licence text pins below identify the Git blob bytes. The inventory pins each binary and the notice separately.

| Asset or terms | SHA-256 |
| --- | --- |
| Liberation Sans Regular | `075e71be4c58beda172ecb574a799308f04c3d054c6a5b7434954d3b0f1b28d8` |
| Liberation Sans Bold | `b72c65e551d653b54217ffad0d1454ce0657e4e8d4a28bcc79e0acd2598f4bf3` |
| Liberation terms | `f32df582a2aab128c07b2f7e36e7b928dc5f6bd82657b905c04f91459f9e5cf9` |
| DejaVu Serif Regular | `a52c2a69dfc93d0b511b98c1019a57eb3d6a62d328bdf1387f00851b02e3a315` |
| DejaVu Serif Bold | `3f704f75238454f68a8202e5098cb0687887480dd63d3dc20b34bdbdfa9d9f3f` |
| DejaVu Sans Regular | `b4c632e3cdf9acc7f28758fb5a323c8524d7fc6660d46904d9b6cbe2809c419c` |
| DejaVu Sans Bold | `e1d733afbbfce842a1b43dced0c9885a76a4e67290dc7e690c4e9b76ebfc7d23` |
| DejaVu terms | `63d3ba759d12804c5b31a9d5940d855c1820d1f5999e6b0872eb1c7ff045fbc9` |
| Qwen publisher README. Recorded at the revision above. | `c5f5a8c2dddab69cfbf05279235aa5fddb137939a06539c4c7637aa900fef6d0` |
| Qwen publisher Apache-2.0 LICENSE. Recorded at the revision above. | `bbedc3fda3305820b977265f01b8619d87570a6739de3a5582c3464840f1e57a` |

No logos, images, third-party vocabulary assets, externally supplied truth or model targets are used by the Phase A renderer. Phase B must record the exact tokenizer/chat-template pins and review its offline OCR bundle. M5 must pin the actual SFT weight files and confirm the redistribution obligations for the chosen artefacts.

## Phase B gate 2 decisions

The frozen M4 recipe records these decisions per component and denies any
unlisted input or use. Training eligibility below still requires corpus
admission. The smoke artifacts and their derivatives are permanently excluded.

| Component | Access | Training use | Redistribution | Evidence |
| --- | --- | --- | --- | --- |
| M4-authored Phase B layouts, renderer, generic EN/FR headings and transform settings | Allowed for local authoring and smoke | Eligible subject to the custodian and corpus review | Denied pending owner release approval | Authored from hand-set structures and constants. No external templates, source statements or model targets. The recipe binds the renderer and template bytes and carries the transform values. |
| M4 smoke truth, description pool and artifacts | Allowed for bounded local smoke and custody | Denied | Denied | Hand-set truth and strings pinned by the smoke source and per-fixture hashes. |
| M3 f01–f04 structural records, shared schemas, intake policy and shared system prompts | Allowed for the scoped M4 use | Eligible as design and protocol only, subject to admission | Denied pending owner release approval | Literal schema and source pins, canonical reusable records and the owner-adopted M3/M4 plan. M3 evaluation fixtures, words, questions, presets and other reserved sources remain excluded. |
| Packaged Liberation Sans and DejaVu fonts | Allowed | Allowed for rendering | Allowed with the notice and other terms above | Phase B embeds whole font faces for byte repeatability. Include the two pinned notices in any authorized distribution of the rendered PDFs or loose assets. |
| Local renderer, native extractor and recipe toolchain | Allowed under the toolchain licenses | Allowed as processing tools | Denied in the M4 corpus | Installed locked wheels record BSD terms for WeasyPrint, Jinja2 and pydyf, and MIT for fontTools, pdfplumber, pdfminer.six, PyYAML and Pydantic. The recipe pins their lock and installed license files by digest. Native libraries are environment dependencies. |
| Qwen tokenizer and embedded chat template | Allowed for the pinned local windowing protocol | Eligible for token accounting only, subject to admission | Denied in the M4 corpus | M3 intake-v1 pins the GGUF and chatting mode. The public Qwen revision and terms above are recorded. The smoke did not load or verify the GGUF. No weight or model outputs are corpus assets. |
| Exact RapidOCR v5 detection and Latin recognition weights and auxiliary dictionary, classifier and runtime closure | Denied for this gate | Denied | Denied | M3 pins three model binaries, but exact v5 terms and dictionary/auxiliary provenance are unresolved. The recipe records the expected pins and disables OCR. No model or auxiliary file was read or fetched. |
| Future training truth/vocabulary, prompt material outside the shared system prompts, history/routing fixtures, and any model-generated target | Denied until independently authored inputs are hash-pinned and approved. Model-generated targets are prohibited. | Denied | Denied | No complete training input set exists at this gate. |
