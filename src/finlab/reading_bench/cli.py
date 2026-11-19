"""Reading benchmark, checkpoint hook, and owner-local score entry points."""
from __future__ import annotations

import json
import re
from pathlib import Path

import typer

app = typer.Typer(no_args_is_help=True, add_completion=False)


def _pinned(manifest: Path, manifest_sha256: str, split: str, predictions: Path,
            checkpoint: str, out: Path, control: Path | None = None) -> dict:
    from .freeze import load_manifest
    from .io import jsonl, read_pin, sha, write
    from .score import report

    if not re.fullmatch(r"[a-f0-9]{64}", checkpoint):
        raise ValueError("checkpoint must be the SHA-256 of the evaluated artifact")
    records, histories = load_manifest(manifest, manifest_sha256, split)
    expected = {v["id"] for r in records for v in r["variants"]}
    expected.update(q["id"] for h in histories for q in h["questions"])

    def index(path: Path) -> dict:
        values = jsonl(path)
        result = {obj["id"]: obj for obj in values}
        if len(values) != len(result) or not result.keys() <= expected:
            raise ValueError("predictions contain duplicate or unknown observation IDs")
        return result

    data = index(predictions)
    peer = index(control) if control is not None else None
    result = report(records, histories, lambda pin: read_pin(manifest.parent, pin), data, peer)
    result["version"] = "reading-v1-score"
    result["provenance"] = {"checkpoint_sha256": checkpoint, "manifest_sha256": manifest_sha256,
                            "predictions_sha256": sha(predictions), "split": split,
                            "control_predictions_sha256": sha(control) if control else None,
                            "attempted": len(data), "expected": len(expected),
                            "runtime_errors": sum(bool(x.get("error")) for x in data.values())}
    out.mkdir(parents=True, exist_ok=True)
    write(out / "score.json", result)
    primary = result["extraction"].get("overall", {})
    lines = ["# Reading benchmark", "", "| Metric | Point | CI90 |", "| --- | ---: | --- |"]
    for section in (primary, result["history"]):
        for key, record in section.get("metrics", {}).items():
            value = record["value"]
            if value is None:
                continue
            ci = record["ci90"]
            bounds = "undefined" if ci is None else f"{ci[0]:.4f} to {ci[1]:.4f}"
            lines.append(f"| {key} | {value:.4f} | {bounds} |")
    lines += ["", f"Attempted {len(data)} of {len(expected)} observations.", ""]
    (out / "score.md").write_text("\n".join(lines), encoding="utf-8")
    return result


@app.command()
def score(manifest: Path = typer.Option(...), manifest_sha256: str = typer.Option(...),
          predictions: Path = typer.Option(...), checkpoint: str = typer.Option(...),
          split: str = typer.Option("dev"), out: Path = typer.Option(...),
          control: Path | None = typer.Option(None)) -> None:
    """Score one pinned split with optional paired control predictions."""
    _pinned(manifest, manifest_sha256, split, predictions, checkpoint, out, control)


@app.command()
def baseline(manifest: Path = typer.Option(...), manifest_sha256: str = typer.Option(...),
             out: Path = typer.Option(...), arm: str = typer.Option("both")) -> None:
    """Run the pinned stock and local v5.3 dev controls, sequentially."""
    from .runner import MODELS, infer

    if arm not in {"stock", "v53", "both"}:
        raise typer.BadParameter("choose stock, v53, or both")
    arms = ["stock", "v53"] if arm == "both" else [arm]
    control = None
    for name in arms:
        adapter = MODELS[name][2]
        if adapter and not adapter.is_file():
            typer.echo("v5.3 converted adapter unavailable locally", err=True)
            continue
        prediction, identity = infer(manifest, manifest_sha256, "dev", out, name)
        _pinned(manifest, manifest_sha256, "dev", prediction, identity, prediction.parent, control)
        if name == "stock":
            control = prediction


@app.command("checkpoint")
def checkpoint_run(manifest: Path = typer.Option(...), manifest_sha256: str = typer.Option(...),
                   checkpoint: Path = typer.Option(...), checkpoint_sha256: str = typer.Option(...),
                   out: Path = typer.Option(...), control: Path | None = typer.Option(None)) -> None:
    """Checkpoint-completion hook. Errors and incomplete scores exit nonzero."""
    from .io import write
    from .runner import infer

    predictions, identity = infer(manifest, manifest_sha256, "dev", out, "checkpoint",
                                  checkpoint_path=checkpoint, checkpoint_sha=checkpoint_sha256)
    scored = _pinned(manifest, manifest_sha256, "dev", predictions, identity, predictions.parent, control)
    receipt = scored["provenance"]
    if receipt["attempted"] != receipt["expected"] or receipt["runtime_errors"]:
        raise typer.Exit(1)
    if scored["extraction"]["overall"]["metrics"]["headline"]["value"] is None:
        raise typer.Exit(1)
    write(predictions.parent / "checkpoint-scored.json", receipt)


@app.command("local-score")
def local(receipt: Path = typer.Option(...), counts_only: bool = typer.Option(False, "--counts-only"),
          offline: bool = typer.Option(False, "--offline")) -> None:
    """Print only owner-local aggregate counts and intervals."""
    from .local import local_score

    try:
        counts = local_score(receipt, counts_only=counts_only, offline=offline)
    except Exception:
        # The owner-local boundary must never render a traceback with private locals.
        typer.echo("local-score stopped before releasing counts", err=True)
        raise typer.Exit(1) from None
    typer.echo(json.dumps(counts, allow_nan=False, sort_keys=True))
