"""The packaged registry (SPEC-010 section 1.2)."""

from subledger.registry.loader import load_registry
from subledger.registry.models import ModelKind

_VERIFIED = {
    "classical-tfidf-logreg",
    "classical-rules",
    "qwen3-embedding-0.6b",
    "qwen3-embedding-4b",  # REQ-010-19
    "qwen3.5-0.8b",
    "qwen3.5-2b",
    "qwen3.5-4b",
    "qwen3-reranker-0.6b",  # REQ-010-18
    "qwen3-reranker-4b",  # REQ-016-64
    "modernbert-base",  # REQ-017-22
}
_CANDIDATES = {
    "glm-ocr-0.9b",
    "paddleocr-vl",
    "lightonocr-2-1b",
    "gte-reranker-modernbert-base",
    "classical-lightgbm",
}


def test_req_010_15_m1_verified_set() -> None:
    """REQ-010-15: The packaged registry MUST mark each of `classical-tfidf-logreg`,
    `classical-rules`, `qwen3-embedding-0.6b`, `qwen3.5-0.8b`, `qwen3.5-2b` and `qwen3.5-4b` as
    verified when its licence and size pass a check at the source on the day, and as unverified and
    reported when they do not, MUST hold every other candidate of section 1.2 as unverified, and
    MUST NOT hold `qwen3.5-9b`."""
    entries = {entry.id: entry for entry in load_registry().entries}
    assert set(entries) == _VERIFIED | _CANDIDATES
    assert {name for name, entry in entries.items() if entry.verified} == _VERIFIED
    assert "qwen3.5-9b" not in entries
    for name in _VERIFIED:
        entry = entries[name]
        if entry.source != "builtin":
            # Downloadable: pinned at a commit, with a hash for every file, weights included.
            assert entry.revision is not None
            assert len(entry.revision) == 40
            assert any(path.endswith(".safetensors") for path in entry.file_sha256)


def test_req_010_18_reranker_verified() -> None:
    """REQ-010-18: `qwen3-reranker-0.6b` MUST be verified in the packaged registry from its model
    page and its licence file, with its pinned revision, file hashes and total parameter count."""
    entry = load_registry().resolve_for_job("qwen3-reranker-0.6b")
    assert (entry.kind, entry.source) == (ModelKind.RERANKER, "hf:Qwen/Qwen3-Reranker-0.6B")
    assert entry.revision == "e61197ed45024b0ed8a2d74b80b4d909f1255473"
    assert (entry.params_total, entry.licence) == (595_776_512, "Apache-2.0")
    assert entry.licence_url is not None
    assert str(entry.revision) in entry.licence_url
    # The repository has no LICENSE file: its README holds the licence statement.
    assert {"README.md", "config.json", "model.safetensors", "tokenizer.json"} <= set(
        entry.file_sha256
    )
    assert entry.memory_mb == {"fp32": 2273, "fp16": 1137, "q8": 569, "q4": 285}  # weights only


def test_req_010_19_embedding_benchmark_verified() -> None:
    """Verify the replay candidate and register its memory at each listed precision."""
    entry = load_registry().resolve_for_job("qwen3-embedding-4b")
    assert (entry.kind, entry.source) == (ModelKind.EMBEDDING, "hf:Qwen/Qwen3-Embedding-4B")
    assert entry.revision == "5cf2132abc99cad020ac570b19d031efec650f2b"
    assert (entry.params_total, entry.licence) == (4_021_774_336, "Apache-2.0")
    assert entry.licence_url
    assert entry.revision in entry.licence_url
    assert {
        "README.md",
        "config.json",
        "tokenizer.json",
        "tokenizer_config.json",
        "model.safetensors.index.json",
        "model-00001-of-00002.safetensors",
        "model-00002-of-00002.safetensors",
    } <= entry.file_sha256.keys()
    assert entry.memory_mb == {"fp32": 15342, "fp16": 7671, "q8": 3836, "q4": 1918}
