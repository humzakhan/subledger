"""Code shared by the torch backends: `local-cuda` here and `local-mlx` (SPEC-009).

Importing this package or any of its modules loads no ML library. `torch`, `transformers` and
`peft` are imported inside the functions that need them.
"""
