"""Aggregates-only command-line boundary for the local registry."""
from __future__ import annotations

import argparse
import json
import sqlite3
from pathlib import Path

from . import Registry, leakage, metadata, sample, split_real


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registry", type=Path)
    parser.add_argument("--fictional", action="store_true", help="assert all inputs are fictional; permits a temporary registry")
    commands = parser.add_subparsers(dest="command", required=True)
    for command in ("register", "patch", "materialize", "sample", "show"):
        p = commands.add_parser(command)
        p.add_argument("name")
        p.add_argument("version")
        if command == "register":
            p.add_argument("path", type=Path)
            p.add_argument("--row-id", default="id")
            p.add_argument("--group", default="group")
            p.add_argument("--split", default="split")
        if command in {"patch", "sample"}:
            p.add_argument("new_version")
        if command == "patch":
            p.add_argument("operations", type=Path)
        if command == "sample":
            p.add_argument("--n", default="tiny")
            p.add_argument("--seed", type=int, required=True)
            p.add_argument("--stratify", required=True)
            p.add_argument("--group")
            p.add_argument("--split")
    p = commands.add_parser("leakage")
    p.add_argument("train_name")
    p.add_argument("train_version")
    p.add_argument("eval_name")
    p.add_argument("eval_version")
    p = commands.add_parser("split-real")
    p.add_argument("--source", default="real-gold")
    p.add_argument("--version", required=True)
    p.add_argument("--dev-fraction", type=float, default=.3)
    p.add_argument("--seed", type=int, required=True)
    args = parser.parse_args()
    try:
        registry = Registry(args.registry, fictional=args.fictional)
        if args.command == "leakage":
            result = leakage(registry, (args.train_name, args.train_version), (args.eval_name, args.eval_version))
            print(json.dumps(result))
            return 0 if result["ok"] else 1
        if args.command == "split-real":
            m = split_real(registry, args.source, args.version, args.dev_fraction, args.seed)
        elif args.command == "register":
            m = registry.register(args.name, args.version, args.path, row_id=args.row_id, group=args.group, split=args.split)
        elif args.command == "patch":
            m = registry.patch(args.name, args.version, args.new_version, metadata(args.operations))
        elif args.command == "sample":
            m = sample(registry, args.name, args.version, args.new_version, args.n, args.seed,
                       stratify=args.stratify, group=args.group, split=args.split)
        else:
            if args.command == "materialize":
                registry.materialize(args.name, args.version)
            m = registry.show(args.name, args.version)
        print(json.dumps({"rows": m["row_count"], "patches": len(m["patches"]),
                          "receipts": [{k: r[k] for k in ("op", "rows_dropped", "rows_changed", "rows_added", "split_moves")} for r in m["patches"]]}))
        return 0
    except (ValueError, KeyError, TypeError, OSError, sqlite3.Error):
        # Never echo exceptions: they can contain row identities or private paths.
        print(json.dumps({"error": "dataset_operation_refused"}))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
