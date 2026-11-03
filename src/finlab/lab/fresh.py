"""Fresh-test registry helpers shared by experiments/fresh and the training builders (stdlib only; ids and hashes, no rows).

A fresh set (private/lab/fresh/fresh-N/register.json) lists statements that arrived after everything else was fixed. Training
builders must exclude them: unspent sets always, spent sets only for a NEW release (rc3+), never for the frozen final.
"""
from __future__ import annotations

import json
from pathlib import Path
import re

from finlab.lab.paths import lab_root

SET_RE = re.compile(r'fresh-[1-9][0-9]{0,2}')
REGISTER, SPENT = 'register.json', 'SPENT'


class BlockedStatement(PermissionError):
    """A training input contains a statement registered in a fresh set that may not be trained on."""


def earlier_sets(lab: Path, exclude: str | None = None) -> dict[str, dict]:
    """Every existing fresh set (its register.json) keyed by name, with a `spent` flag."""
    root = lab / 'fresh'
    out: dict[str, dict] = {}
    if root.is_dir():
        for child in sorted(root.iterdir()):
            if child.is_dir() and SET_RE.fullmatch(child.name) and child.name != exclude and (child / REGISTER).is_file():
                reg = json.loads((child / REGISTER).read_text(encoding='utf-8'))
                reg['spent'] = (child / SPENT).is_file()
                out[child.name] = reg
    return out


def statement_tokens(statement: dict) -> set[str]:
    """Both identities a statement can carry in the ledger: manifest id (PDF) and `account:cycle` key (CSV-only)."""
    return {statement['id'], statement['key']}


def training_blocked_statements(lab: Path | None = None, *, release_is_new: bool) -> set[str]:
    blocked: set[str] = set()
    for reg in earlier_sets(lab or lab_root()).values():
        if release_is_new and reg['spent']:
            continue
        for s in reg['statements']:
            blocked |= statement_tokens(s)
    return blocked


def refuse_blocked(rows: list[dict], *, release_is_new: bool, lab: Path | None = None) -> None:
    """Raise BlockedStatement if any row (with statement_id) belongs to a blocked fresh statement. Counts only in the message."""
    blocked = training_blocked_statements(lab, release_is_new=release_is_new)
    hits = sum(1 for r in rows if r.get('statement_id') in blocked)
    if hits:
        raise BlockedStatement(f'{hits} training rows belong to blocked fresh-set statements')
