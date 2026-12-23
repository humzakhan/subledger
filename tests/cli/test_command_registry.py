"""The command tree and the command table (SPEC-013 sections 1.3 and 1.4)."""

import typer
import typer.main

from subledger.api.registry import COMMANDS, OPERATIONS
from subledger.cli.commands import build_app

# SPEC-013 section 1.3: path -> (operation, mutating, costly)
_TABLE = {
    ("project", "init"): ("project.init", True, False),
    ("data", "carve"): ("data.carve", True, False),
    ("data", "import"): ("data.import", True, False),
    ("data", "profile"): ("data.profile", False, False),
    ("data", "correct"): ("data.correct", True, False),
    ("run", "start"): ("run.start", True, False),
    ("eval", "run"): ("eval.run", True, False),
    ("model", "promote"): ("model.promote", True, False),
    ("model", "champion"): ("model.champion", False, False),
    ("predict", "run"): ("predict.run", True, False),
    ("model", "list"): ("model.list", False, False),
    ("model", "fetch"): ("model.fetch", True, False),
    ("hardware", "show"): ("hardware.show", False, False),
    ("job", "status"): ("job.status", False, False),
    ("job", "wait"): ("job.wait", False, False),
    ("job", "events"): ("job.events", False, False),
    ("job", "cancel"): ("job.cancel", True, False),
    ("job", "list"): ("job.list", False, False),
    ("preset", "list"): ("preset.list", False, False),
    ("commands",): ("meta.commands", False, False),
    ("schema",): ("meta.schema", False, False),
    ("doctor",): ("meta.doctor", False, False),
}


def _leaves(command: object, prefix: tuple[str, ...] = ()) -> set[tuple[str, ...]]:
    children = getattr(command, "commands", None)
    if children is None:
        return {prefix}
    return set().union(*(_leaves(child, (*prefix, name)) for name, child in children.items()))


def _tree(commands: object) -> set[tuple[str, ...]]:
    app = build_app(lambda *_: None, commands)  # pyright: ignore[reportArgumentType]
    return _leaves(typer.main.get_command(app))


def test_req_013_01_tree_generated_from_registry(cli) -> None:
    """REQ-013-01: The Typer/click command tree MUST be generated from `COMMANDS`, and
    `subledger commands --json` MUST return the same list, with `catalog_version = 1`."""
    extra = COMMANDS[-1].model_copy(update={"path": ["extra", "probe"]})
    assert _tree(COMMANDS) == {tuple(c.path) for c in COMMANDS}
    assert _tree((*COMMANDS, extra)) == {tuple(c.path) for c in COMMANDS} | {("extra", "probe")}

    data = cli("commands", "--json").envelope["data"]
    assert data["catalog_version"] == 1
    assert data["commands"] == [c.model_dump(mode="json") for c in COMMANDS]
    assert {c["operation"] for c in data["commands"]} == set(OPERATIONS)


def test_req_013_02_command_set_matches_table() -> None:
    """REQ-013-02: The set of command paths MUST equal the M0 table in section 1.3, and each
    command's `operation`, `mutating` and `costly` MUST match the table; `supports_dry_run` and
    `supports_idempotency` MUST be false for every M0 command."""
    found = {tuple(c.path): (c.operation, c.mutating, c.costly) for c in COMMANDS}
    assert found == _TABLE
    assert len(COMMANDS) == len(_TABLE)
    assert not any(c.supports_dry_run or c.supports_idempotency for c in COMMANDS)
