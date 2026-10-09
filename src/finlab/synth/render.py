"""Bounded PDF rendering from reviewed packaged templates; runs in the render worker.

Jinja autoescape is always on and templates come only from the packaged
directory. WeasyPrint is imported lazily and may fetch only manifest-listed
local assets (see `assets.make_fetcher`). No network, no arbitrary files.
"""

from __future__ import annotations

from pathlib import Path
from collections.abc import Mapping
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


# Base body size, line height and cell vertical padding per layout (points).
_BASE = {"ledger": (9.0, 12.0, 2.5), "banded": (8.5, 11.0, 3.0), "compact": (7.5, 9.5, 1.5)}
MAX_PAGES = 40  # 400 wrapped rows stay well under this at the smallest preset
MAX_HTML_BYTES = 8_388_608


def _option_css(layout: str, options: layouts.TemplateOptions) -> Any:
    """CSS built only from allowlisted numeric presets; no truth or profile text."""
    from markupsafe import Markup

    size, line, pad = _BASE[layout]
    scale = layouts.FONT_SCALE_PRESETS[options.font_scale]
    margin = layouts.MARGIN_X_PRESETS[options.margin_x]
    vpad = pad * layouts.DENSITY_PRESETS[options.density]
    head = "table-header-group" if options.header_repeat else "table-row-group"
    return Markup(
        f"@page {{ margin: {layouts.MARGIN_TOP:.1f}pt {margin:.1f}pt "
        f"{layouts.MARGIN_BOTTOM:.1f}pt {margin:.1f}pt; }}\n"
        f"body {{ font-size: {size * scale:.2f}pt; line-height: {line * scale:.2f}pt; }}\n"
        f"table.tx td {{ padding-top: {vpad:.2f}pt; padding-bottom: {vpad:.2f}pt; }}\n"
        f"table.tx thead {{ display: {head}; }}"
    )


def _template_env() -> Any:
    from jinja2 import FileSystemLoader, StrictUndefined
    from jinja2.sandbox import SandboxedEnvironment

    return SandboxedEnvironment(
        loader=FileSystemLoader(str(assets.TEMPLATE_ROOT), followlinks=False),
        autoescape=True, undefined=StrictUndefined, trim_blocks=True, lstrip_blocks=True,
    )


def render_pdf(truth: dict[str, Any], output_path: Path, *, family_id: str,
               layout_name: str | None = None,
               template_options: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """Render one fictional statement; returns a small provenance dict (no financial data)."""
    model = SyntheticTruth.model_validate(truth)
    if model.family_id != family_id:
        raise FinlabError("family_mismatch", "Truth family differs from the render request.",
                          exit_code=2)
    verify_truth(model)
    layout = layouts.layout_for(family_id, layout_name=layout_name)
    options = layouts.template_options_from(template_options)
    printed = layouts.print_statement(model, family_id, layout_name=layout_name)
    verified = assets.verify_assets()  # hash check before any asset is used
    if output_path.exists() or not output_path.parent.is_dir():
        raise FinlabError("invalid_output", "Output must be a new file in an existing directory.",
                          exit_code=2)

    html = _template_env().get_template(f"{layout.name}.html.j2").render(
        ps=printed, lang=model.language, font_faces=_font_faces(layout.name),
        option_css=_option_css(layout.name, options))
    if len(html.encode()) > MAX_HTML_BYTES:
        raise FinlabError("render_too_large", "Rendered markup exceeds its bound.", exit_code=4)

    try:
        import weasyprint
        document = weasyprint.HTML(
            string=html, base_url=f"{assets.SCHEME}:///", url_fetcher=assets.make_fetcher(),
        ).render()
        pages = len(document.pages)
        if pages > MAX_PAGES:
            raise FinlabError("render_too_large", "Rendered page count exceeds its bound.",
                              exit_code=4)
        document.write_pdf(output_path)
    except FinlabError:
        output_path.unlink(missing_ok=True)
        raise
    except BaseException as exc:  # FatalURLFetchingError derives from BaseException
        if isinstance(exc, KeyboardInterrupt | SystemExit):
            raise
        output_path.unlink(missing_ok=True)
        raise FinlabError("render_failed", "Rendering failed; no output was accepted.",
                          exit_code=4) from exc
    return {
        "family_id": family_id, "layout": layout.name, "layout_name": layout.name,
        "template_options": options.as_dict(), "pages": pages,
        "template_version": assets.TEMPLATE_VERSION,
        "template_files": assets.template_hashes(), "assets": verified,
        "weasyprint_version": weasyprint.__version__, "truth_identity": identity(model),
    }
