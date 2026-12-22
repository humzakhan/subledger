"""REQ-001-33. All data is synthetic."""

import logging
import sqlite3
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

from subledger.testing.leakscan import scan


def test_req_001_33_finds_sentinel_in_snappy_parquet_and_sqlite(tmp_path: Path) -> None:
    """REQ-001-33: `scan` MUST decode Parquet, dump SQLite, read other files raw and check
    captured stdout, stderr, log records and warnings."""
    root = tmp_path / "scan"
    root.mkdir()
    table = pa.table({"text": ["plain " * 50, "x SENTINEL-PARQUET y" * 20]})
    pq.write_table(table, root / "rows.parquet", compression="snappy")
    con = sqlite3.connect(root / "store.sqlite")
    con.execute("CREATE TABLE t(v TEXT)")
    con.execute("INSERT INTO t VALUES ('a SENTINEL-SQLITE b')")
    con.commit()
    con.close()
    (root / "notes.bin").write_bytes(b"\x00SENTINEL-RAW\x00")
    record = logging.LogRecord("x", logging.INFO, __file__, 1, "%s", ("SENTINEL-LOG",), None)

    hits = scan(
        root,
        [
            "SENTINEL-PARQUET",
            "SENTINEL-SQLITE",
            "SENTINEL-RAW",
            "SENTINEL-OUT",
            "SENTINEL-ERR",
            "SENTINEL-LOG",
            "SENTINEL-WARN",
            "SENTINEL-ABSENT",
        ],
        stdout="SENTINEL-OUT",
        stderr="SENTINEL-ERR",
        log_records=[record],
        warnings=[UserWarning("SENTINEL-WARN")],
    )

    assert {hit.sentinel for hit in hits} == {
        "SENTINEL-PARQUET",
        "SENTINEL-SQLITE",
        "SENTINEL-RAW",
        "SENTINEL-OUT",
        "SENTINEL-ERR",
        "SENTINEL-LOG",
        "SENTINEL-WARN",
    }
