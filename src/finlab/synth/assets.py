"""Packaged licensed assets, hash verification, and the restricted render fetcher.

The fetcher serves only manifest-listed assets over the private `finlab-asset`
scheme. Every other URL (http, file, data, relative) is refused and, with
`fail_on_errors`, stops the render. WeasyPrint is imported lazily.
"""

from __future__ import annotations

import hashlib
import mimetypes
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from finlab.errors import FinlabError
from finlab.util import hash_file, identity

SCHEME = "finlab-asset"
ASSET_ROOT = Path(__file__).resolve().parent / "assets"
TEMPLATE_ROOT = Path(__file__).resolve().parent / "templates"
TEMPLATE_VERSION = "synth-templates-1"
MAX_ASSET_BYTES = 4_194_304


@dataclass(frozen=True)
class Asset:
    name: str  # also the path below ASSET_ROOT
    sha256: str
    license_id: str
    license_file: str
    source: str
    mime: str = "font/ttf"
    redistribution: bool = True
    training: bool = True


_LIB = ("OFL-1.1", "licenses/liberation-fonts.copyright.txt",
        "Debian fonts-liberation 1:2.1.5-3build1 (upstream github.com/liberationfonts)")
_DEJAVU = ("Bitstream-Vera-and-public-domain", "licenses/dejavu-fonts.copyright.txt",
           "Debian fonts-dejavu-core 2.37-8build1 (upstream dejavu-fonts.github.io)")

ASSETS: tuple[Asset, ...] = (
    Asset("fonts/LiberationSans-Regular.ttf",
          "075e71be4c58beda172ecb574a799308f04c3d054c6a5b7434954d3b0f1b28d8", *_LIB),
    Asset("fonts/LiberationSans-Bold.ttf",
          "b72c65e551d653b54217ffad0d1454ce0657e4e8d4a28bcc79e0acd2598f4bf3", *_LIB),
    Asset("fonts/DejaVuSerif.ttf",
          "a52c2a69dfc93d0b511b98c1019a57eb3d6a62d328bdf1387f00851b02e3a315", *_DEJAVU),
    Asset("fonts/DejaVuSerif-Bold.ttf",
          "3f704f75238454f68a8202e5098cb0687887480dd63d3dc20b34bdbdfa9d9f3f", *_DEJAVU),
    Asset("fonts/DejaVuSans.ttf",
          "b4c632e3cdf9acc7f28758fb5a323c8524d7fc6660d46904d9b6cbe2809c419c", *_DEJAVU),
    Asset("fonts/DejaVuSans-Bold.ttf",
          "e1d733afbbfce842a1b43dced0c9885a76a4e67290dc7e690c4e9b76ebfc7d23", *_DEJAVU),
)
_BY_NAME = {asset.name: asset for asset in ASSETS}


def asset_url(name: str) -> str:
    if name not in _BY_NAME:
        raise FinlabError("unknown_asset", "Asset is not in the reviewed manifest.", exit_code=2)
    return f"{SCHEME}:///{name}"


def _checked_path(asset: Asset) -> Path:
    path = ASSET_ROOT / asset.name
    # No symlinks anywhere below the packaged root, and the target stays inside it.
    if path.is_symlink() or path.parent.is_symlink() or not path.is_file():
        raise FinlabError("asset_unavailable", "A packaged asset is missing or a link.", exit_code=3)
    if ASSET_ROOT not in path.resolve().parents:
        raise FinlabError("asset_unavailable", "Asset path escapes the packaged root.", exit_code=3)
    return path


def verify_assets() -> dict[str, str]:
    """Stream-hash every packaged asset; any mismatch is a hard failure."""
    verified = {}
    for asset in ASSETS:
        digest, _ = hash_file(_checked_path(asset), max_bytes=MAX_ASSET_BYTES)
        if digest != asset.sha256:
            raise FinlabError("asset_hash_mismatch", "A packaged asset differs from its manifest.",
                              exit_code=3)
        verified[asset.name] = digest
    return verified


def asset_set_sha256() -> str:
    return identity({a.name: a.sha256 for a in ASSETS})


def template_hashes() -> dict[str, str]:
    """Hashes of the reviewed template files that exist in this installation."""
    if not TEMPLATE_ROOT.is_dir():
        raise FinlabError("template_unavailable", "Packaged templates are missing.", exit_code=3)
    hashes = {}
    for path in sorted(TEMPLATE_ROOT.glob("*.j2")):
        if path.is_symlink():
            raise FinlabError("template_unavailable", "Template links are not allowed.", exit_code=3)
        hashes[path.name] = hash_file(path, max_bytes=262_144)[0]
    return hashes


def template_set_sha256() -> str:
    return identity({"version": TEMPLATE_VERSION, "files": template_hashes()})


def asset_provenance() -> list[dict[str, Any]]:
    return [{"name": a.name, "sha256": a.sha256, "license": a.license_id,
             "license_file": a.license_file, "source": a.source} for a in ASSETS]


def make_fetcher() -> Any:
    """Build the allowlist fetcher. Needs the WeasyPrint >= 68 URLFetcher API."""
    try:
        from weasyprint.urls import URLFetcher, URLFetcherResponse
    except ImportError as exc:
        raise FinlabError("render_unavailable",
                          "WeasyPrint with the URLFetcher API (>=68) is required.",
                          exit_code=3) from exc

    class AssetFetcher(URLFetcher):  # type: ignore[misc]
        def __init__(self) -> None:
            super().__init__(allowed_protocols=(SCHEME,), allow_redirects=False,
                             fail_on_errors=True)
            self._cache: dict[str, bytes] = {}

        def fetch(self, url: str, headers: Any = None) -> Any:
            parts = urlsplit(url)
            asset = _BY_NAME.get(parts.path.lstrip("/"))
            if parts.scheme != SCHEME or parts.netloc or parts.query or asset is None:
                raise ValueError("URL is not a reviewed packaged asset")
            if asset.name not in self._cache:
                path = _checked_path(asset)
                payload = path.read_bytes() if path.stat().st_size <= MAX_ASSET_BYTES else b""
                if hashlib.sha256(payload).hexdigest() != asset.sha256:
                    raise ValueError("asset hash mismatch")
                self._cache[asset.name] = payload
            mime = asset.mime or mimetypes.guess_type(asset.name)[0] or "application/octet-stream"
            return URLFetcherResponse(url, self._cache[asset.name], {"Content-Type": mime})

    return AssetFetcher()
