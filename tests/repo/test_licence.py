"""REQ-001-30 and REQ-001-40: denied and uninstalled licences, NVIDIA and other platforms."""

import tomllib
from pathlib import Path

import pytest

from tools import licence_scan

ROOT = Path(__file__).resolve().parents[2]


def _install_fake(site: Path, name: str, version: str, headers: list[str]) -> None:
    dist_info = site / f"{name.replace('-', '_')}-{version}.dist-info"
    dist_info.mkdir(parents=True)
    lines = ["Metadata-Version: 2.1", f"Name: {name}", f"Version: {version}", *headers]
    (dist_info / "METADATA").write_text("\n".join(lines) + "\n", encoding="utf-8")


def _lock(*packages: tuple[str, str]) -> str:
    return "\n".join(f'[[package]]\nname = "{n}"\nversion = "{v}"\n' for n, v in packages)


def test_req_001_30_scan_denies_agpl_gpl_unknown_and_uninstalled(tmp_path: Path) -> None:
    """REQ-001-30: AGPL, GPL, no licence and a missing install fail; LGPL and allowlist behave.
    ADR-025: no licence, a proprietary one and an unknown `LicenseRef-` need a pinned line."""
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    assert project["license"] == "Apache-2.0"
    assert "Apache License" in (ROOT / "LICENSE").read_text(encoding="utf-8")

    site = tmp_path / "site"
    _install_fake(site, "fakeagpl", "1.0", ["License-Expression: AGPL-3.0-or-later"])
    _install_fake(site, "fakegpl", "1.0", ["License-Expression: GPL-3.0-only"])
    _install_fake(site, "fakenone", "1.0", [])
    _install_fake(site, "fakelgpl", "1.0", ["License-Expression: LGPL-3.0-or-later"])
    _install_fake(site, "fakemit", "1.0", ["License-Expression: MIT"])
    _install_fake(site, "fakeold", "1.0", [])
    proprietary = "Classifier: License :: Other/Proprietary License"
    _install_fake(site, "fakeclosed", "1.0", [proprietary])
    _install_fake(site, "fakeref", "1.0", ["License-Expression: MIT AND LicenseRef-Vendor"])
    lock = _lock(
        ("fakeagpl", "1.0"),
        ("fakegpl", "1.0"),
        ("fakenone", "1.0"),
        ("fakelgpl", "1.0"),
        ("fakemit", "1.0"),
        ("fakegone", "1.0"),  # locked but not installed
        ("fakeold", "2.0"),  # installed at another version
        ("fakeclosed", "1.0"),
        ("fakeref", "1.0"),
    )
    path = [str(site)]

    codes = {f.package: f.code for f in licence_scan.scan(lock, {}, path)}
    assert codes == {
        "fakeagpl": "licence_agpl",
        "fakegpl": "licence_gpl",
        "fakenone": "licence_unknown",
        "fakegone": "licence_metadata_missing",
        "fakeold": "licence_metadata_missing",
        "fakeclosed": "licence_proprietary",
        "fakeref": "licence_unknown",
    }  # LGPL and MIT pass

    # A name line exempts GPL only: never AGPL, a missing install, or what ADR-025 pins.
    names = "".join(
        f"{name}: reviewed\n"
        for name in ("fakeagpl", "fakegpl", "fakenone", "fakegone", "fakeclosed", "fakeref")
    )
    codes = {
        f.package: f.code
        for f in licence_scan.scan(lock, licence_scan.parse_allowlist(names), path)
    }
    assert codes == {
        "fakeagpl": "licence_agpl",
        "fakenone": "licence_unknown",
        "fakegone": "licence_metadata_missing",
        "fakeold": "licence_metadata_missing",
        "fakeclosed": "licence_proprietary",
        "fakeref": "licence_unknown",
    }

    # A pinned line admits them, for its own version only, and only when its note cites an ADR.
    uncited = (
        "fakenone==1.0: none declared | reviewed\n"
        "fakeclosed==1.0: Proprietary | reviewed\n"
        "fakeref==1.0: LicenseRef-Vendor | reviewed\n"
    )
    cited = uncited.replace("| reviewed", "| reviewed, ADR-025")
    absent = {"fakegone": "licence_metadata_missing", "fakeold": "licence_metadata_missing"}
    unpinned = {
        "fakenone": "licence_unknown",
        "fakeclosed": "licence_proprietary",
        "fakeref": "licence_unknown",
    }
    expected = {
        uncited: unpinned,
        cited: {},
        cited.replace("fakeref==1.0", "fakeref==0.9"): {"fakeref": "licence_unknown"},
        # An ADR that does not exist, and a longer word that only holds the letters.
        cited.replace("ADR-025", "ADR-999"): unpinned,
        cited.replace("ADR-025", "BADR-1234x"): unpinned,
        # The citation belongs in the note, after `|`.
        cited.replace("Proprietary | reviewed, ADR-025", "Proprietary ADR-025 | reviewed"): {
            "fakeclosed": "licence_proprietary"
        },
    }
    for pins, refused in expected.items():
        allowlist = licence_scan.parse_allowlist(names + pins)
        codes = {f.package: f.code for f in licence_scan.scan(lock, allowlist, path)}
        assert codes == {"fakeagpl": "licence_agpl", **absent, **refused}

    with pytest.raises(ValueError, match="review note"):
        licence_scan.parse_allowlist("fakegpl\n")


_PLATFORM_LOCK = """
[[package]]
name = "proj"
version = "1"
source = { editable = "." }
dependencies = [{ name = "corelib" }]

[package.optional-dependencies]
cuda = [{ name = "nvidia-fake", marker = "sys_platform == 'linux'" }]
mlx = [{ name = "maconly", marker = "sys_platform == 'darwin'" }]

[[package]]
name = "corelib"
version = "1.0"
CORE_DEPENDENCIES

[[package]]
name = "nvidia-fake"
version = "1.0"

[[package]]
name = "maconly"
version = "1.0"
"""


def test_req_001_40_cuda_exception_and_other_platforms(tmp_path: Path) -> None:
    """REQ-001-40: The `licence` job MUST apply ADR-022: an NVIDIA-licensed package passes only
    when allowlisted and reachable from `cuda` alone, and a locked package that the current
    platform cannot install MUST have a reviewed `name==version` licence entry, else the job
    fails."""
    site = tmp_path / "site"
    _install_fake(site, "corelib", "1.0", ["License-Expression: MIT"])
    _install_fake(site, "nvidia-fake", "1.0", ["License-Expression: LicenseRef-NVIDIA-Proprietary"])
    linux = licence_scan.marker_environment("linux", "x86_64")
    cuda_only = _PLATFORM_LOCK.replace("CORE_DEPENDENCIES", "")
    nvidia = "nvidia-fake==1.0: LicenseRef-NVIDIA-Proprietary | ADR-022\n"
    maconly = "maconly==1.0: MIT | installed on macOS\n"

    def codes(lock: str, allow: str) -> dict[str, str]:
        allowed = licence_scan.parse_allowlist(allow)
        found = licence_scan.scan(lock, allowed, [str(site)], environment=linux)
        return {finding.package: finding.code for finding in found}

    assert codes(cuda_only, nvidia + maconly) == {}
    # NVIDIA: no line, a line without the ADR, and reachable from the core install.
    assert codes(cuda_only, maconly) == {"nvidia-fake": "licence_nvidia"}
    assert codes(cuda_only, "nvidia-fake: reviewed, ADR-022\n" + maconly) == {
        "nvidia-fake": "licence_nvidia"
    }
    # The citation is a whole ADR id in the note, after `|`.
    for wrong in ("| ADR-0221, ADR-025", "ADR-022 | ADR-025"):
        allow = nvidia.replace("| ADR-022", wrong) + maconly
        assert codes(cuda_only, allow) == {"nvidia-fake": "licence_nvidia"}, wrong
    from_core = _PLATFORM_LOCK.replace(
        "CORE_DEPENDENCIES", 'dependencies = [{ name = "nvidia-fake" }]'
    )
    assert codes(from_core, nvidia + maconly) == {"nvidia-fake": "licence_nvidia"}

    # Another platform: no line, a line of another version, and a line with a denied licence.
    assert codes(cuda_only, nvidia) == {"maconly": "licence_unreviewed"}
    assert codes(cuda_only, nvidia + "maconly==0.9: MIT | old\n") == {
        "maconly": "licence_unreviewed"
    }
    assert codes(cuda_only, nvidia + "maconly==1.0: AGPL-3.0 | read\n") == {
        "maconly": "licence_agpl"
    }
    assert codes(cuda_only, nvidia + "maconly==1.0: GPL-3.0 | read\n") == {"maconly": "licence_gpl"}
    # Only a licence expression the job can classify, or exactly `none declared` (case ignored).
    free = "undeclared, maybe proprietary"
    for text in ("undeclared", "none declared (metapackage)", "MIT or so", free):
        unread = f"maconly==1.0: {text} | ADR-025\n"
        assert codes(cuda_only, nvidia + unread) == {"maconly": "licence_unreviewed"}, text
    for text in ("NONE DECLARED", "(MIT OR Apache-2.0) AND Apache-2.0 WITH LLVM-exception"):
        assert codes(cuda_only, nvidia + f"maconly==1.0: {text} | ADR-025\n") == {}, text
    unread = licence_scan.parse_allowlist(nvidia + "maconly==1.0: undeclared | read\n")
    (finding,) = licence_scan.scan(cuda_only, unread, [str(site)], environment=linux)
    assert "licence expression" in finding.detail
    assert "'none declared'" in finding.detail
    # A line whose note names NVIDIA is held to ADR-022, whatever its licence text says.
    noted = "maconly==1.0: MIT | holds NVIDIA libraries\n"
    assert codes(cuda_only, nvidia + noted) == {"maconly": "licence_nvidia"}
    # ADR-025 there too: a line that records no declared licence needs an ADR.
    undeclared = "maconly==1.0: none declared | reviewed\n"
    assert codes(cuda_only, nvidia + undeclared) == {"maconly": "licence_unknown"}
    assert codes(cuda_only, nvidia + undeclared.replace("reviewed", "ADR-025")) == {}
    with pytest.raises(ValueError, match="licence \\| review note"):
        licence_scan.parse_allowlist("maconly==1.0: MIT\n")

    # ADR-025: cuda-toolkit declares no licence, and its pinned line says so. ADR-022 item 1 asks
    # for the README note.
    repository = licence_scan.parse_allowlist(
        (ROOT / "tools" / "licence_allowlist.txt").read_text(encoding="utf-8")
    )
    toolkit = [note for key, note in repository.items() if key.startswith("cuda-toolkit==")]
    assert len(toolkit) == 1
    assert toolkit[0].startswith("none declared | ADR-025")
    assert "NVIDIA" in toolkit[0]  # which holds it to the ADR-022 rule
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "NVIDIA's terms" in readme
    assert "ADR-022" in readme

    # The repository allowlist covers every package that each target platform cannot install, and
    # every NVIDIA package. Nothing is installed here, so only the metadata findings remain.
    lock = (ROOT / "uv.lock").read_text(encoding="utf-8")
    text = (ROOT / "tools" / "licence_allowlist.txt").read_text(encoding="utf-8")
    for environment in licence_scan.TARGET_ENVIRONMENTS:
        found = licence_scan.scan(
            lock, licence_scan.parse_allowlist(text), [], environment=environment
        )
        assert {f.code for f in found} == {"licence_metadata_missing"}, found
