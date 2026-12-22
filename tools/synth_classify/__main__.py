"""`python -m tools.synth_classify --out PATH --rows N --seed S [--ambiguous-pct P]`."""

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from tools.synth_classify.generator import (
    DEFAULT_AMBIGUOUS_PCT,
    DEFAULT_ROWS,
    DEFAULT_SEED,
    generate_rows,
    render_csv,
)

__all__ = ["main"]


def main(argv: Sequence[str] | None = None) -> int:
    """Write one synthetic CSV to `--out`. Returns 0; argparse exits 2 on a bad argument."""
    parser = argparse.ArgumentParser(
        prog="python -m tools.synth_classify",
        description="Write a synthetic transaction CSV for the classify-expense example task.",
    )
    parser.add_argument("--out", type=Path, required=True, help="CSV file to write")
    parser.add_argument("--rows", type=int, default=DEFAULT_ROWS, help="number of rows")
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED, help="random seed")
    parser.add_argument(
        "--ambiguous-pct",
        type=int,
        default=DEFAULT_AMBIGUOUS_PCT,
        help="percent of rows with an ambiguous description and a random label",
    )
    args = parser.parse_args(argv)
    try:
        rows = generate_rows(args.rows, args.seed, args.ambiguous_pct)
    except ValueError as problem:
        parser.error(str(problem))
    args.out.write_bytes(render_csv(rows))
    return 0


if __name__ == "__main__":
    sys.exit(main())
