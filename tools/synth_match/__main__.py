"""`python -m tools.synth_match --out PATH [--cases N] [--seed S]`."""

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from subledger.core.errors import SubledgerError
from subledger.core.inputs import open_caller_output
from tools.synth_match.generator import DEFAULT_CASES, DEFAULT_SEED, generate_records, render_csv

__all__ = ["main"]


def main(argv: Sequence[str] | None = None) -> int:
    """Write one synthetic CSV to `--out`. Returns 0; argparse exits 2 on a bad argument."""
    parser = argparse.ArgumentParser(
        prog="python -m tools.synth_match",
        description="Write a synthetic transfer-matching CSV for the Match task.",
    )
    parser.add_argument("--out", type=Path, required=True, help="CSV file to write")
    parser.add_argument("--cases", type=int, default=DEFAULT_CASES, help="number of cases")
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED, help="random seed")
    args = parser.parse_args(argv)
    try:
        records = generate_records(args.cases, args.seed)
        with open_caller_output(args.out, Path.cwd()) as out:
            out.write(render_csv(records))
    except ValueError as problem:
        parser.error(str(problem))
    except SubledgerError as problem:
        parser.error(problem.message)
    return 0


if __name__ == "__main__":
    sys.exit(main())
