"""The split bucket helper (SPEC-006 section 1.4).

It lives in `storage` so that `ProtectedStore` can bucket with its secret salt and never
hand the salt out. `subledger.data.split` re-exports it.
"""

from subledger.core.ids import sha256_bytes

__all__ = ["bucket"]


def bucket(salt: str, key: str) -> int:
    """Return `int(sha256(f"{salt}:{key}").hexdigest()[:8], 16) % 100`."""
    return int(sha256_bytes(f"{salt}:{key}".encode())[:8], 16) % 100
