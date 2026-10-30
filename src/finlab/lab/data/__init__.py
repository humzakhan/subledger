"""Immutable, local JSONL dataset versions. See README.md for the contract."""
from __future__ import annotations

import hashlib
import json
import os
import re
import sqlite3
import tempfile
from contextlib import closing, contextmanager
from pathlib import Path
from typing import Any, Iterator

from finlab.lab.paths import check_path, lab_root

CODE_VERSION = "lab-data-1"
MAX_ROW = 4 * 1024 * 1024
MAX_META = 4 * 1024 * 1024


def canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf-8")


def digest(value: Any) -> str:
    return hashlib.sha256(canonical(value)).hexdigest()


def rows(path: Path) -> Iterator[dict[str, Any]]:
    with check_path(path).open("rb") as stream:
        while line := stream.readline(MAX_ROW + 1):
            if len(line) > MAX_ROW:
                raise ValueError("row_size_limit")
            row = json.loads(line)
            if not isinstance(row, dict):
                raise ValueError("row_must_be_object")
            yield row


def metadata(path: Path) -> Any:
    import yaml
    with check_path(path).open("rb") as stream:
        data = stream.read(MAX_META + 1)
    if len(data) > MAX_META:
        raise ValueError("metadata_size_limit")
    try:
        return yaml.safe_load(data)
    except yaml.YAMLError:
        raise ValueError("invalid_metadata") from None


def component(value: str) -> str:
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,79}", value) or value in {".", ".."}:
        raise ValueError("invalid_name")
    return value


def key(value: Any) -> str:
    if not isinstance(value, str) or not value or len(value) > 4096:
        raise ValueError("identity_must_be_nonempty_string")
    return value


@contextmanager
def index(root: Path) -> Iterator[sqlite3.Connection]:
    with tempfile.TemporaryDirectory(prefix="finlab-index-", dir=root) as directory:
        with closing(sqlite3.connect(Path(directory) / "index.sqlite")) as db:
            db.execute("PRAGMA cache_size=-4096")
            db.execute("PRAGMA temp_store=FILE")
            db.execute("CREATE TABLE ids (id TEXT PRIMARY KEY, gid TEXT, split TEXT)")
            db.execute("CREATE TABLE groups (gid TEXT PRIMARY KEY, split TEXT)")
            yield db


class Registry:
    def __init__(self, root: Path | None = None, *, fictional: bool = False):
        self.root = check_path(root or lab_root() / "registry")
        self.fictional = fictional
        if not fictional and not self.root.is_relative_to(lab_root().resolve()):
            raise ValueError("real_registry_requires_lab_root")
        self.root.mkdir(parents=True, exist_ok=True)

    def confined(self, path: Path) -> Path:
        path = check_path(path)
        if not path.is_relative_to(self.root):
            raise ValueError("registry_path_escape")
        return path

    def path(self, name: str, version: str) -> Path:
        return self.confined(self.root / "datasets" / component(name) / (component(version) + ".json"))

    def show(self, name: str, version: str) -> dict[str, Any]:
        result = metadata(self.path(name, version))
        if result["code_version"] != CODE_VERSION or result["fictional"] != self.fictional:
            raise ValueError("registry_contract_mismatch")
        return result

    def publish(self, path: Path, data: bytes) -> None:
        path = self.confined(path)
        if len(data) > MAX_META:
            raise ValueError("metadata_size_limit")
        path.parent.mkdir(parents=True, exist_ok=True)
        # Link a fully flushed staging file: no partial publication or overwrite.
        fd, temp = tempfile.mkstemp(dir=path.parent)
        try:
            with os.fdopen(fd, "wb") as stream:
                stream.write(data)
                stream.flush()
                os.fsync(stream.fileno())
            try:
                os.link(temp, path)
            except FileExistsError:
                if path.read_bytes() != data:
                    raise ValueError("immutable_version_conflict") from None
        finally:
            Path(temp).unlink(missing_ok=True)

    def save(self, name: str, version: str, manifest: dict[str, Any]) -> dict[str, Any]:
        manifest = {**manifest, "name": component(name), "version": component(version),
                    "code_version": CODE_VERSION, "fictional": self.fictional}
        self.publish(self.path(name, version), canonical(manifest))
        return manifest

    def object_path(self, sha: str) -> Path:
        if not re.fullmatch(r"[0-9a-f]{64}", sha):
            raise ValueError("invalid_hash")
        return self.confined(self.root / "objects" / (sha + ".jsonl"))

    def read(self, manifest: dict[str, Any]) -> Iterator[dict[str, Any]]:
        path = self.object_path(manifest["sha256"])
        hasher = hashlib.sha256()
        with path.open("rb") as stream:
            while block := stream.read(1024 * 1024):
                hasher.update(block)
        if hasher.hexdigest() != manifest["sha256"]:
            raise ValueError("object_hash_mismatch")
        yield from rows(path)

    def write(self, source: Iterator[dict[str, Any]], fields: dict[str, str]) -> tuple[str, int]:
        fd, temporary = tempfile.mkstemp(dir=self.root)
        count = 0
        hasher = hashlib.sha256()
        try:
            with os.fdopen(fd, "wb") as output, index(self.root) as db:
                for row in source:
                    rid, gid, split = (key(row[f]) for f in (fields["row_id"], fields["group"], fields["split"]))
                    if "holdout" in split.lower():
                        raise ValueError("holdout_rows_refused")
                    old = db.execute("SELECT split FROM groups WHERE gid=?", (gid,)).fetchone()
                    if old and old[0] != split:
                        raise ValueError("group_split_move")
                    db.execute("INSERT OR IGNORE INTO groups VALUES (?,?)", (gid, split))
                    db.execute("INSERT INTO ids VALUES (?,?,?)", (rid, gid, split))
                    line = canonical(row) + b"\n"
                    if len(line) > MAX_ROW:
                        raise ValueError("row_size_limit")
                    output.write(line)
                    hasher.update(line)
                    count += 1
                output.flush()
                os.fsync(output.fileno())
            sha = hasher.hexdigest()
            target = self.object_path(sha)
            target.parent.mkdir(parents=True, exist_ok=True)
            try:
                os.link(temporary, target)
            except FileExistsError:
                # Existing content must still match its address.
                self.read_hash(target, sha)
            return sha, count
        finally:
            Path(temporary).unlink(missing_ok=True)

    @staticmethod
    def read_hash(path: Path, expected: str) -> None:
        h = hashlib.sha256()
        with path.open("rb") as stream:
            while block := stream.read(1024 * 1024):
                h.update(block)
        if h.hexdigest() != expected:
            raise ValueError("object_hash_mismatch")

    def register(self, name: str, version: str, path: Path, *, row_id: str = "id",
                 group: str = "group", split: str = "split") -> dict[str, Any]:
        path = check_path(path)
        fields = {"row_id": row_id, "group": group, "split": split}
        if len(set(fields.values())) != 3:
            raise ValueError("identity_fields_must_differ")
        source_hash = hashlib.sha256()
        with path.open("rb") as stream:
            while block := stream.read(1024 * 1024):
                source_hash.update(block)
        sha, count = self.write(rows(path), fields)
        self.read_hash(path, source_hash.hexdigest())
        base = {"path": str(path), "sha256": source_hash.hexdigest(), "object_sha256": sha, "row_count": count, **fields}
        return self.save(name, version, {"base": base, "fields": fields, "patches": [],
                                        "sha256": sha, "row_count": count})

    def patch(self, name: str, version: str, new_version: str, operations: list[dict[str, Any]]) -> dict[str, Any]:
        manifest = self.show(name, version)
        if not isinstance(operations, list) or not 0 < len(operations) <= 100:
            raise ValueError("invalid_operations")
        for operation in operations:
            stats = {"rows_dropped": 0, "rows_changed": 0, "rows_added": 0, "split_moves": 0}
            op = operation["op"]
            fields = manifest["fields"]
            def transform() -> Iterator[dict[str, Any]]:
                for original in self.read(manifest):
                    row = dict(original)
                    matches = predicate(row, operation.get("where", {}))
                    if op == "filter" and matches:
                        stats["rows_dropped"] += 1
                        continue
                    if op == "relabel":
                        field = operation["field"]
                        if field in fields.values():
                            raise ValueError("identity_relabel_refused")
                        mapping = operation.get("values")
                        rid = row[fields["row_id"]]
                        if mapping is not None and rid in mapping:
                            row[field] = mapping[rid]
                        elif mapping is None and matches:
                            row[field] = operation["value"]
                        stats["rows_changed"] += row != original
                    yield row
                    if op == "augment" and matches:
                        field = operation["field"]
                        if field in fields.values() or not isinstance(row[field], str):
                            raise ValueError("invalid_augmentation_field")
                        derived = dict(row)
                        fn = operation["function"]
                        seed = operation["seed"]
                        if not isinstance(seed, int):
                            raise ValueError("seed_must_be_integer")
                        derived[field] = augment(fn, row[field], operation)
                        derived[fields["row_id"]] = "aug-" + digest([row[fields["row_id"]], operation])
                        stats["rows_added"] += 1
                        yield derived
                if op == "add":
                    for row in rows(check_path(Path(operation["path"]))):
                        stats["rows_added"] += 1
                        yield row
            if op not in {"filter", "relabel", "add", "augment"}:
                raise ValueError("unknown_patch_op")
            sha, count = self.write(transform(), fields)
            # Added rows must not move any existing group's frozen split.
            with index(self.root) as db:
                history = [manifest["base"]["object_sha256"], *[p["output_hash"] for p in manifest["patches"]]]
                for historical_hash in history:
                    for row in self.read({"sha256": historical_hash}):
                        db.execute("INSERT OR IGNORE INTO groups VALUES (?,?)", (row[fields["group"]], row[fields["split"]]))
                for row in rows(self.object_path(sha)):
                    old = db.execute("SELECT split FROM groups WHERE gid=?", (row[fields["group"]],)).fetchone()
                    if old and old[0] != row[fields["split"]]:
                        raise ValueError("split_move_refused")
            receipt = {"op": op, "params_hash": digest(operation), "input_hash": manifest["sha256"],
                       "output_hash": sha, **stats, "code_version": CODE_VERSION, "params": operation}
            manifest = {**manifest, "patches": [*manifest["patches"], receipt], "sha256": sha, "row_count": count}
        return self.save(name, new_version, manifest)

    def materialize(self, name: str, version: str) -> Path:
        m = self.show(name, version)
        self.read_hash(self.object_path(m["sha256"]), m["sha256"])
        return self.object_path(m["sha256"])


def predicate(row: dict[str, Any], where: dict[str, Any]) -> bool:
    """Conjunction of top-level exact field/value equalities; absent != null."""
    if not isinstance(where, dict):
        raise ValueError("invalid_predicate")
    return all(field in row and row[field] == value for field, value in where.items())


def augment(function: str, text: str, params: dict[str, Any]) -> str:
    """Closed pure-function registry; no imports/eval or arbitrary code."""
    if function == "case":
        mode = params.get("mode", "upper")
        if mode not in {"upper", "lower"}:
            raise ValueError("invalid_case_mode")
        return text.upper() if mode == "upper" else text.lower()
    if function == "truncate":
        length = params["length"]
        if not isinstance(length, int) or not 0 <= length <= MAX_ROW:
            raise ValueError("invalid_truncation")
        return text[:length]
    if function == "prefix":
        return str(params["prefix"]) + text
    raise ValueError("unregistered_augmentation")



def sample(registry: Registry, name: str, version: str, new_version: str,
           n: int | str, seed: int, *, stratify: str, group: str | None = None,
           split: str | None = None) -> dict[str, Any]:
    """Nearest-target proportional sampling of whole groups by first-row stratum.

    n is a target, not a hard cap. Each stratum greedily accepts a hash-ordered
    group only if it improves distance to its proportional target.
    """
    if split is not None and "holdout" in split.lower():
        raise ValueError("holdout_split_refused")
    manifest = registry.show(name, version)
    fields = manifest["fields"]
    group = group or fields["group"]
    if group != fields["group"]:
        raise ValueError("sample_requires_registered_group")
    target = {"tiny": 100, "pilot": 1000}.get(str(n), n)
    if target != "full":
        target = int(target)
        if target < 0:
            raise ValueError("negative_sample_size")
    with index(registry.root) as db:
        db.execute("CREATE TABLE population (gid TEXT PRIMARY KEY, stratum TEXT, size INTEGER, priority TEXT, selected INTEGER DEFAULT 0)")
        db.execute("CREATE TABLE strata (stratum TEXT PRIMARY KEY, size INTEGER)")
        mixed: set[str] = set()
        for row in registry.read(manifest):
            if split is not None and row[fields["split"]] != split:
                continue
            gid = row[group]
            stratum = canonical(row[stratify]).decode()
            # A group (e.g. a statement) usually spans several row-level strata
            # (e.g. categories). Keep groups whole and assign each the stratum of
            # its first row; record how many groups were mixed.
            prior = db.execute("SELECT stratum FROM population WHERE gid=?", (gid,)).fetchone()
            if prior and prior[0] != stratum:
                mixed.add(gid)
            db.execute("INSERT INTO population(gid,stratum,size,priority) VALUES (?,?,1,?) ON CONFLICT(gid) DO UPDATE SET size=size+1",
                       (gid, stratum, digest([seed, gid])))
        total = db.execute("SELECT coalesce(sum(size),0) FROM population").fetchone()[0]
        requested = total if target == "full" else min(target, total)
        db.execute("INSERT INTO strata SELECT stratum,sum(size) FROM population GROUP BY stratum")
        for stratum, size in db.execute("SELECT stratum,size FROM strata ORDER BY stratum"):
            quota = requested * size / total if total else 0
            chosen = 0
            for gid, group_size in db.execute("SELECT gid,size FROM population WHERE stratum=? ORDER BY priority,gid", (stratum,)):
                if target == "full" or abs(chosen + group_size - quota) <= abs(chosen - quota):
                    db.execute("UPDATE population SET selected=1 WHERE gid=?", (gid,))
                    chosen += group_size
        def selected() -> Iterator[dict[str, Any]]:
            for row in registry.read(manifest):
                found = db.execute("SELECT selected FROM population WHERE gid=?", (row[group],)).fetchone()
                if found and found[0]:
                    yield row
        sha, count = registry.write(selected(), fields)
        sample_manifest = {"parent": {"name": name, "version": version, "sha256": manifest["sha256"]},
                           "n": n, "seed": seed, "stratify": stratify, "group": group, "split": split,
                           "population_rows": total, "selected_rows": count,
                           "selected_groups": db.execute("SELECT count(*) FROM population WHERE selected=1").fetchone()[0],
                           "mixed_stratum_groups": len(mixed),
                           "algorithm": "proportional-hash-greedy-v2"}
    return registry.save(name, new_version, {**manifest, "sha256": sha, "row_count": count, "sample": sample_manifest})


def leakage(registry: Registry, train: tuple[str, str], evaluation: tuple[str, str]) -> dict[str, Any]:
    """Return only overlap counts; caller must fail if ok is false."""
    with index(registry.root) as db:
        for row in registry.read(m := registry.show(*train)):
            f = m["fields"]
            db.execute("INSERT INTO ids VALUES (?,?,?)", (row[f["row_id"]], row[f["group"]], row[f["split"]]))
        db.execute("CREATE INDEX ids_groups ON ids(gid)")
        db.execute("CREATE TABLE overlaps (kind TEXT, value TEXT, PRIMARY KEY(kind,value))")
        for row in registry.read(m := registry.show(*evaluation)):
            f = m["fields"]
            for kind, column, value in (("rows", "id", row[f["row_id"]]), ("groups", "gid", row[f["group"]])):
                if db.execute(f"SELECT 1 FROM ids WHERE {column}=? LIMIT 1", (value,)).fetchone():
                    db.execute("INSERT OR IGNORE INTO overlaps VALUES (?,?)", (kind, value))
        counts = dict(db.execute("SELECT kind,count(*) FROM overlaps GROUP BY kind"))
    return {"shared_row_ids": counts.get("rows", 0), "shared_group_ids": counts.get("groups", 0), "ok": not counts}


def split_real(registry: Registry, source: str, version: str, dev_fraction: float, seed: int) -> dict:
    """Freeze statement groups using seeded nearest-row-target assignment."""
    import math
    from collections import Counter
    if not math.isfinite(dev_fraction) or not 0 < dev_fraction < 1:
        raise ValueError('dev_fraction')
    manifest = registry.show(source, version)
    fields = manifest['fields']
    if manifest['row_count'] > 100000: raise ValueError('split_row_limit')
    counts = Counter()
    for row in registry.read(manifest):
        if row[fields['split']] != 'work':
            raise ValueError('work_only_source_required')
        if row.get('statement_id') != row[fields['group']]:
            raise ValueError('statement_group_required')
        counts[row[fields['group']]] += 1
    if len(counts) < 2: raise ValueError('two_groups_required')
    order = sorted(counts, key=lambda g: (digest([seed, g]), g))
    target = sum(counts.values()) * dev_fraction
    dev = set(); n = 0
    for g in order:
        if abs(n + counts[g] - target) < abs(n - target):
            dev.add(g); n += counts[g]
    if not dev: dev.add(min(order, key=lambda g: (abs(counts[g]-target), order.index(g))))
    if len(dev) == len(counts): dev.remove(order[-1])
    groups = {'real-dev': sorted(dev), 'real-train': sorted(set(counts)-dev)}
    def assigned():
        for row in registry.read(manifest):
            yield {**row, fields['split']: 'real-dev' if row[fields['group']] in dev else 'real-train'}
    sha, total = registry.write(assigned(), fields)
    receipt = {'algorithm':'seeded-nearest-row-target-v1','seed':seed,'dev_fraction':dev_fraction,
               'source_sha256':manifest['sha256'],'groups':groups,'groups_sha256':digest(groups),
               'counts':{s:sum(counts[g] for g in gs) for s,gs in groups.items()},
               'group_counts':{s:len(gs) for s,gs in groups.items()}}
    return registry.save('real-gold-split', version, {'sha256':sha,'row_count':total,'fields':fields,
        'base':{},'patches':[], 'split_receipt':receipt})
