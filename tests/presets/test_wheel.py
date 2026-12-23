"""The presets ship in the wheel, so `preset list` works without a checkout."""

import json
import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

_ROOT = Path(__file__).resolve().parents[2]
# Run `preset list` with the unpacked wheel ahead of the source tree on the path.
_PRESET_LIST = (
    "import subledger, sys; from subledger.surfaces.launcher import main; "
    "print(subledger.__file__, file=sys.stderr); sys.argv = ['subledger', 'preset', 'list', "
    "'--json']; main()"
)


@pytest.mark.slow
def test_req_014_17_preset_list_runs_from_a_wheel(tmp_path: Path) -> None:
    """REQ-014-17: `preset list` MUST name the recipes, also from an installed wheel, which
    therefore holds every preset file."""
    uv = shutil.which("uv")
    assert uv is not None
    # No download: hatchling is locked in the dev group, so this environment builds the wheel.
    build = [uv, "build", "--wheel", "--no-build-isolation", "--offline"]
    build += ["--python", sys.executable, "--out-dir", str(tmp_path / "dist"), str(_ROOT)]
    built = subprocess.run(build, capture_output=True, text=True, check=False)
    assert built.returncode == 0, built.stderr
    (wheel,) = (tmp_path / "dist").glob("*.whl")

    installed = tmp_path / "installed"
    with zipfile.ZipFile(wheel) as archive:
        archive.extractall(installed)
    source = sorted(path for path in (_ROOT / "presets").glob("*/*.yaml"))
    assert source
    for path in source:
        packaged = installed / "subledger/presets/packages" / path.relative_to(_ROOT / "presets")
        assert packaged.read_bytes() == path.read_bytes()

    done = subprocess.run(
        [sys.executable, "-c", _PRESET_LIST],
        cwd=tmp_path,
        env={**os.environ, "PYTHONPATH": str(installed)},
        capture_output=True,
        text=True,
        check=False,
    )
    assert done.returncode == 0, done.stdout + done.stderr
    assert Path(done.stderr.splitlines()[0]).is_relative_to(installed)
    ids = [preset["id"] for preset in json.loads(done.stdout)["data"]["presets"]]
    assert ids == sorted({path.parent.name for path in source})
