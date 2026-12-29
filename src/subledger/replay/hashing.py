"""The identity of a candidate's settings, used to count the different settings tried."""

import hashlib
import json
from collections.abc import Mapping

from pydantic import BaseModel

_NOT_SETTINGS = frozenset({"name", "seed"})


def settings_hash(entry: BaseModel | Mapping[str, object]) -> str:
    """Hash the canonical JSON of an entry without its `name` and `seed`.

    A model is dumped with its defaults, so give the validated model and not the raw mapping
    when a left-out value and its default must hash the same.
    """
    data = entry.model_dump(mode="json") if isinstance(entry, BaseModel) else entry
    settings = {key: value for key, value in data.items() if key not in _NOT_SETTINGS}
    text = json.dumps(
        settings, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
    )
    return hashlib.sha256(text.encode()).hexdigest()
