"""Run a fresh local Classify replay and print suppressed selection diagnostics."""

import argparse
import json
import re
import sys
from collections.abc import Sequence
from pathlib import Path

from subledger.api.replay import ReplayEvidenceCapture, ReplayRunRequest, run_replay
from subledger.core import SubledgerError
from subledger.core.errors import OpFailure
from subledger.core.exitcodes import EXIT_FOR_ERROR, exit_code_for

__all__ = ["main"]


def main(argv: Sequence[str] | None = None) -> int:
    """Print only the local aggregate. The ordinary replay artifacts stay in the project."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, required=True)
    parser.add_argument("--task", required=True)
    parser.add_argument("--dataset", action="append", required=True)
    parser.add_argument("--file", type=Path, required=True)
    parser.add_argument(
        "--entry-index", type=int, required=True, help="One-based candidate position."
    )
    parser.add_argument("--windows", type=int, default=8)
    parser.add_argument("--tune-months", type=int, default=2)
    parser.add_argument("--min-test", type=int, default=50)
    parser.add_argument("--confirm-months", type=int, default=3)
    parser.add_argument("--reference")
    args = parser.parse_args(argv)

    capture = ReplayEvidenceCapture(args.entry_index)
    try:
        request = ReplayRunRequest(
            project=args.project,
            task=args.task,
            dataset=args.dataset,
            file=args.file,
            windows=args.windows,
            tune_months=args.tune_months,
            min_test=args.min_test,
            confirm_months=args.confirm_months,
            reference=args.reference,
        )
        run_replay(request, evidence=capture)
    except OpFailure as err:
        sys.stderr.write(f"{err.errors[0].code.value}: The replay evidence is incomplete.\n")
        if err.run_id is not None and re.fullmatch(r"run_[0-9a-f]{16}", err.run_id):
            sys.stderr.write(f"Local replay run {err.run_id}\n")
        return exit_code_for(err.errors)
    except SubledgerError as err:
        sys.stderr.write(f"{err.code.value}: The fresh replay evidence could not be collected.\n")
        return EXIT_FOR_ERROR[err.code]
    except (OSError, ValueError):
        sys.stderr.write("E_VALIDATION: The replay inputs are invalid.\n")
        return 2

    result = capture.result
    if result is None:
        sys.stderr.write("E_VALIDATION: The replay evidence is incomplete.\n")
        return 2
    counts = result.diagnostic.deferred
    bands = result.diagnostic.auc_bands
    payload = {
        "schema_version": 1,
        "evidence": "exploratory_replay_selection",
        "isolation_tier": result.isolation_tier,
        "scorer_code_hash": result.scorer_code_hash,
        "deferred": None if counts is None else {"correct": counts[0], "wrong": counts[1]},
        "discrimination_status": (
            "available" if any(band is not None for band in bands.values()) else "unavailable"
        ),
        "disclosure_limited": result.diagnostic.disclosure_limited,
        "auc_bands": {
            signal: None if band is None else {"signal": band[0], "confidence": band[1]}
            for signal, band in bands.items()
        },
    }
    sys.stdout.write(json.dumps(payload, indent=2) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
