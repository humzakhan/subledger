"""The packaged registry (SPEC-010 section 1.2)."""

from subledger.registry.loader import load_registry

_VERIFIED = {
    "classical-tfidf-logreg",
    "classical-rules",
    "qwen3-embedding-0.6b",
    "qwen3.5-0.8b",
    "qwen3.5-2b",
    "qwen3.5-4b",
    "modernbert-base",  # REQ-017-22
}
_CANDIDATES = {
    "glm-ocr-0.9b",
    "paddleocr-vl",
    "lightonocr-2-1b",
    "gte-reranker-modernbert-base",
    "qwen3-reranker-0.6b",
    "qwen3-reranker-4b",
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
