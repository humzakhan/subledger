"""Drive `subledger mcp serve` over real stdio pipes. All data is synthetic."""

import csv
import datetime as dt
import json
import os
import queue
import subprocess
import sys
import threading
from collections.abc import Callable, Iterator, Sequence
from pathlib import Path
from typing import IO, Any

import pytest

from subledger.cli.main import main
from subledger.testing.project import make_project
from tests.cli.conftest import TASK, write_task

_SHOPS = ("ash", "birch", "cedar", "dune", "elm", "fir", "gale", "holm", "iris", "jade", "kelp")
_N_ROWS = 400
_FIRST_HOLDOUT_ROW = 340  # a time split of 70/15/15 puts the newest 15 percent in the holdout
_LAUNCH = "import sys\nfrom subledger.surfaces.launcher import main\nsys.exit(main())\n"


class Server:
    """One server process and a minimal JSON-RPC client. Every byte it sends is kept."""

    def __init__(
        self, args: Sequence[str], cwd: Path, stderr_path: Path, *, prelude: str = ""
    ) -> None:
        self.lines: list[str] = []
        self._stderr_path = stderr_path
        self._stderr = stderr_path.open("wb")
        self._process = subprocess.Popen(
            [sys.executable, "-c", prelude + _LAUNCH, "mcp", "serve", *args],
            cwd=cwd,
            env=dict(os.environ),
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=self._stderr,
        )
        self._queue: queue.Queue[bytes] = queue.Queue()
        self._reader = threading.Thread(target=self._read, daemon=True)
        self._reader.start()
        self._id = 0
        params = {
            "protocolVersion": "2025-06-18",
            "capabilities": {},
            "clientInfo": {"name": "test", "version": "0"},
        }
        assert "result" in self.request("initialize", params)
        self.send_line(json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}))

    def _read(self) -> None:
        stream: IO[bytes] | None = self._process.stdout
        assert stream is not None
        for line in stream:
            self._queue.put(line)

    def send_line(self, line: str) -> None:
        assert self._process.stdin is not None
        self._process.stdin.write(line.encode() + b"\n")
        self._process.stdin.flush()

    def receive(self) -> dict[str, Any]:
        """Return the next message. Every line on stdout must be a protocol message."""
        # A `run start` call trains four rungs in worker processes before it answers.
        line = self._queue.get(timeout=180).decode("utf-8")
        self.lines.append(line)
        message = json.loads(line)
        assert message["jsonrpc"] == "2.0"
        return message

    def request(self, method: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        self._id += 1
        message: dict[str, Any] = {"jsonrpc": "2.0", "id": self._id, "method": method}
        if params is not None:
            message["params"] = params
        self.send_line(json.dumps(message))
        while True:
            reply = self.receive()
            if reply.get("id") == self._id:
                return reply

    def call(self, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        """Call a tool and return its envelope."""
        reply = self.request("tools/call", {"name": name, "arguments": arguments})
        result = reply["result"]
        envelope = json.loads(result["content"][0]["text"])
        assert result["isError"] is not envelope["ok"]
        return envelope

    def close(self) -> str:
        """Close stdin, wait for the exit and return stderr."""
        assert self._process.stdin is not None
        self._process.stdin.close()
        assert self._process.wait(timeout=60) == 0
        self._reader.join(timeout=60)
        while not self._queue.empty():
            self.receive()
        self._stderr.close()
        return self._stderr_path.read_text(encoding="utf-8")

    def kill(self) -> None:
        if self._process.poll() is None:
            self._process.kill()
            self._process.wait(timeout=60)
        self._stderr.close()


Serve = Callable[..., Server]


@pytest.fixture
def serve(tmp_path: Path) -> Iterator[Serve]:
    """Start a server process. Arguments are those of `mcp serve`."""
    started: list[Server] = []

    def start(*args: str, cwd: Path | None = None, prelude: str = "") -> Server:
        stderr_path = tmp_path / f"stderr-{len(started)}.txt"
        server = Server(args, cwd or tmp_path, stderr_path, prelude=prelude)
        started.append(server)
        return server

    yield start
    for server in started:
        server.kill()


def write_rows(path: Path, labels: Sequence[str], *, train: str = "", holdout: str = "") -> Path:
    """One row per day. Each marker is put in the text of its rows only."""
    start = dt.date(2024, 1, 1)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["date", "description", "category"])
        for i in range(_N_ROWS):
            label = labels[i % len(labels)]
            marker = holdout if i >= _FIRST_HOLDOUT_ROW else train
            day = (start + dt.timedelta(days=i)).isoformat()
            text = f"{label} {_SHOPS[i % len(_SHOPS)]} memo {marker}".strip()
            writer.writerow([day, text, label])
    return path


def trained_project(
    tmp_path: Path, name: str, privacy_class: str, labels: Sequence[str]
) -> tuple[Path, str]:
    """Carve and train one task through the command line. Return the project and the run id."""
    root = make_project(tmp_path, name=name).root
    write_task(root, labels, privacy_class)
    source = write_rows(tmp_path / f"{name}.csv", labels)
    project = ["--project", str(root), "--json"]
    carve = ["data", "carve", "--task", TASK, str(source), "--provenance", "synthetic"]
    assert main([*carve, *project]) == 0
    dataset = next((root / "data" / TASK).rglob("ds_*")).name
    assert main(["run", "start", "--task", TASK, "--dataset", dataset, *project]) == 0
    run_id = next((root / "runs").glob("run_*")).name
    assert main(["eval", "run", "--task", TASK, "--run", run_id, *project]) == 0
    return root, run_id
