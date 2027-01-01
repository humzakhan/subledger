# S-M3-32 Dedicated 4B replay reranker

- Milestone: M3
- Status: in build
- Sensitive: yes (chronological splits and local model inputs)
- Independent review reserved: R-39

## Builds

REQ-016-64, REQ-016-65 and REQ-016-66.

## Owns

- This slice and the dedicated reranker contract and acceptance lines in SPEC-016 section 1.15
- The Classify replay exception in SPEC-004 section 1.2
- The Qwen3-Reranker-4B entries in SPEC-010 section 1.2 and `src/subledger/registry/models.yaml`
- `src/subledger/api/batch.py`, `src/subledger/api/replay.py`, `src/subledger/api/replay_dedicated_rerank.py` and `src/subledger/api/features/replay.py`
- `src/subledger/backends/dedicated_rerank.py` and `src/subledger/backends/torch_common/{embedding,method,reranker}.py`
- `tests/replay/test_dedicated_rerank.py` and the affected packaged registry assertions in `tests/registry/test_models_yaml.py`

- Builder responses in [R-39](../../../reviews/R-39-s-m3-32.md)

## Reads

[SPEC-016](../../../docs/spec/SPEC-016-replay-and-label-review.md) sections 1.2, 1.14 and 1.15,
[SPEC-009](../../../docs/spec/SPEC-009-training-backends-and-conformance.md) section 1.6,
[SPEC-010](../../../docs/spec/SPEC-010-model-registry-and-hardware-profile.md) sections 1.1 to 1.3,
[ADR-010](../../../docs/adr/ADR-010-9b-parameter-cap-qwen35.md) and
[ADR-030](../../../docs/adr/ADR-030-replay-and-out-of-sample-evidence.md).

## Depends

[S-M3-30](S-M3-30-frozen-encoder-benchmark.md) and
[S-M3-31](S-M3-31-retained-shortlist-diagnostic.md), merged.

## Done when

- [ ] The three synthetic acceptance tests pass offline.
- [ ] The Windows full check runs with the GPU hidden.
- [ ] The coordinator has the local pilot commit and instructions for independent validation.

## Pilot candidate

Retain the existing reference entry. Add this item under `runs` in the local
candidate file.

```yaml
- name: dedicated-rerank
  rung: qwen3-embedding-4b
  backend: local-cuda
  lookup_first: true
  seed: 1337
  category_rerank: qwen3_4b_fp16_v1
  params:
    encoder_dtype: float16
    batch_size: 2
    max_length: 256
    c_milli: 100000
```

Use the approved local project and candidate file, the same reference and
chronological window settings as the baseline, and `--keep-heads` if head
retention is needed. Both models must already be in the verified local cache.
Report aggregate replay evidence only.
