"""The predictors that ship with Subledger (SPEC-007 section 1.2b, REQ-007-52).

This is the only list of them. `scorer_hash` covers this file, because the list decides which
predictor may be scored on real rows.
"""

from typing import Final

from subledger.backends.installed import installed

__all__ = ["PREDICTOR_GROUP", "is_builtin_predictor"]

PREDICTOR_GROUP: Final = "subledger.predictors"
# Each predictor name with the loader that its entry point must name.
_BUILTIN_PREDICTORS: Final = {
    "chain": "subledger.pipelines.chain:load_chain_predictor",
    "local-cpu": "subledger.backends.local_cpu.predictor:load_local_predictor",
    "local-cuda": "subledger.backends.local_cuda:load_cuda_predictor",
    "local-mlx": "subledger.backends.local_mlx:load_mlx_predictor",
    "lookup-first": "subledger.backends.lookup_first:load_lookup_first",
    "blend": "subledger.backends.blend:load_blend",
}


def is_builtin_predictor(name: str) -> bool:
    """True when `name` is ours and no installed package has put another loader behind it."""
    found = [point for point in installed(PREDICTOR_GROUP)[0] if point.name == name]
    expected = _BUILTIN_PREDICTORS.get(name)
    return bool(found) and all(point.value == expected for point in found)
