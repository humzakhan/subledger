# Licensing

Subledger's source code is licensed under Apache-2.0. This repository
contains the [licence](../LICENSE), [notice](../NOTICE) and
[third-party inventory](../THIRD_PARTY_NOTICES.md). The inventory records the
currency table's provenance and the declared licences of the locked Python
dependencies, including each optional and development group.

## Dependencies and CUDA

Installers obtain dependencies separately from their package indexes. Each
component remains under its own licence. For a downstream bundle, review the
actual artifacts for licence text, notices and any additional requirements.

`subledger[cuda]` installs NVIDIA software under its applicable terms. Subledger
packages contain the integration code and install NVIDIA components separately.
The project allows NVIDIA-licensed dependencies only through the `cuda` extra.
The `cuda-toolkit` metapackage declares no licence in its package metadata and
has a reviewed exception on the same terms. [CUDA licence exception](https://github.com/humzakhan/subledger/blob/main/docs/adr/ADR-022-cuda-wheel-licence-exception.md),
[`cuda-toolkit` exception](https://github.com/humzakhan/subledger/blob/main/docs/adr/ADR-025-cuda-toolkit-undeclared-licence.md),
[NVIDIA CUDA Toolkit terms](https://docs.nvidia.com/cuda/eula/).

## Model downloads

The distribution includes the [model registry](../src/subledger/registry/models.yaml).
Verified external weights are fetched separately at pinned revisions. The registry
records the following declarations at those revisions.

| Verified external model | Declared licence | Source at pinned revision |
| --- | --- | --- |
| Qwen3-Embedding-0.6B | Apache-2.0 | [Model card](https://huggingface.co/Qwen/Qwen3-Embedding-0.6B/blob/97b0c614be4d77ee51c0cef4e5f07c00f9eb65b3/README.md) |
| Qwen3.5-0.8B | Apache-2.0 | [Licence](https://huggingface.co/Qwen/Qwen3.5-0.8B/blob/2fc06364715b967f1860aea9cf38778875588b17/LICENSE) |
| Qwen3.5-2B | Apache-2.0 | [Licence](https://huggingface.co/Qwen/Qwen3.5-2B/blob/15852e8c16360a2fea060d615a32b45270f8a8fc/LICENSE) |
| Qwen3.5-4B | Apache-2.0 | [Licence](https://huggingface.co/Qwen/Qwen3.5-4B/blob/851bf6e806efd8d0a36b00ddf55e13ccb7b8cd0a/LICENSE) |
| ModernBERT-base | Apache-2.0 | [Model card](https://huggingface.co/answerdotai/ModernBERT-base/blob/8949b909ec900327062f0ebf497f51aef5e6f0c8/README.md) |
| Qwen3-Reranker-0.6B | Apache-2.0 | [Model card](https://huggingface.co/Qwen/Qwen3-Reranker-0.6B/blob/e61197ed45024b0ed8a2d74b80b4d909f1255473/README.md) |

The current candidates are `glm-ocr-0.9b`, `paddleocr-vl`, `lightonocr-2-1b`,
`gte-reranker-modernbert-base`, `qwen3-reranker-4b` and `classical-lightgbm`.
Subledger refuses jobs that request an unverified candidate. Adding one to the
verified registry requires a review of its source, size and licence.

## Training data and adapters

Before using training data, confirm you have the right to use it for that task.
Before sharing an adapter, merged model or dataset, review the base model terms,
the data rights and any privacy obligations. Keep the base model revision and
licence with the artifact's lineage and include required licences and notices
when redistributing. [Subledger's model licensing policy](https://github.com/humzakhan/subledger/blob/main/docs/adr/ADR-011-apache-2-no-agpl.md).
