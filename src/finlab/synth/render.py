"""Bounded PDF rendering from reviewed packaged templates; runs in the render worker.

Jinja autoescape is always on and templates come only from the packaged
directory. WeasyPrint is imported lazily and may fetch only manifest-listed
local assets (see `assets.make_fetcher`). No network, no arbitrary files.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from finlab.errors import FinlabError
from finlab.synth import assets, layouts
from finlab.synth.truth import SyntheticTruth, verify_truth
from finlab.util import identity

# CSS family name, regular asset, bold asset per layout.
_FONTS = {
    "ledger": ("LedgerSans", "fonts/LiberationSans-Regular.ttf", "fonts/LiberationSans-Bold.ttf"),
    "banded": ("BandSerif", "fonts/DejaVuSerif.ttf", "fonts/DejaVuSerif-Bold.ttf"),
    "compact": ("CompactSans", "fonts/DejaVuSans.ttf", "fonts/DejaVuSans-Bold.ttf"),
}


def _font_faces(layout: str) -> Any:
    from markupsafe import Markup

    family, regular, bold = _FONTS[layout]
    rules = [
        f'@font-face {{ font-family: "{family}"; font-weight: {weight}; '
        f'src: url("{assets.asset_url(name)}"); }}'
        for weight, name in ((400, regular), (700, bold))
    ]
    return Markup("\n".join(rules))  # constants only; no truth text reaches CSS


def _template_env() -> Any:
    from jinja2 import FileSystemLoader, StrictUndefined
    from jinja2.sandbox import SandboxedEnvironment

    return SandboxedEnvironment(
        loader=FileSystemLoader(str(assets.TEMPLATE_ROOT), followlinks=False),
        autoescape=True, undefined=StrictUndefined, trim_blocks=True, lstrip_blocks=True,
    )


def render_pdf(truth: dict[str, Any], output_path: Path, *, family_id: str) -> dict[str, Any]:
    """Render one fictional statement; returns a small provenance dict (no financial data)."""
    model = SyntheticTruth.model_validate(truth)
    if model.family_id != family_id:
        raise FinlabError("family_mismatch", "Truth family differs from the render request.",
                          exit_code=2)
    verify_truth(model)
    layout = layouts.layout_for(family_id)
    printed = layouts.print_statement(model, family_id)
    verified = assets.verify_assets()  # hash check before any asset is used
    if output_path.exists() or not output_path.parent.is_dir():
        raise FinlabError("invalid_output", "Output must be a new file in an existing directory.",
                          exit_code=2)

    html = _template_env().get_template(f"{layout.name}.html.j2").render(
        ps=printed, lang=model.language, font_faces=_font_faces(layout.name))

    try:
        import weasyprint
        document = weasyprint.HTML(
            string=html, base_url=f"{assets.SCHEME}:///", url_fetcher=assets.make_fetcher(),
        ).render()
        pages = len(document.pages)
        document.write_pdf(output_path)
    except FinlabError:
        raise
    except BaseException as exc:  # FatalURLFetchingError derives from BaseException
        if isinstance(exc, KeyboardInterrupt | SystemExit):
            raise
        output_path.unlink(missing_ok=True)
        raise FinlabError("render_failed", "Rendering failed; no output was accepted.",
                          exit_code=4) from exc
    return {
        "family_id": family_id, "layout": layout.name, "pages": pages,
        "template_version": assets.TEMPLATE_VERSION,
        "template_files": assets.template_hashes(), "assets": verified,
        "weasyprint_version": weasyprint.__version__, "truth_identity": identity(model),
    }
