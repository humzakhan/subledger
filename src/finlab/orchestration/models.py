"""Deterministic, bounded wire contracts. Never accept paths or domain content.

IDs must refer to opaque local catalog records. Lexical checks cannot establish
that an ID is opaque: the producer remains responsible for issuing random/hash
identities rather than putting financial or personal information into IDs.
"""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import re
from typing import Any

VERSION = 1
MAX_WINDOW = 64
MAX_FANOUT = 1
MAX_WINDOWS_PER_RUN = 16
MAX_CASES_PER_RUN = 256
MAX_COUNT = 1_000_000_000
WORKFLOW_NAMES = {
    "format": "finlab.FormatRegistration.v1",
    "statement": "finlab.RealStatement.v1",
    "dataset": "finlab.DatasetBatch.v1",
    "release": "finlab.Release.v1",
}
COMMAND_FIELDS: dict[str, tuple[set[str], set[str]]] = {
    "format.register": ({"document_id"}, {"approval_artifact_sha256", "profile_artifact_sha256"}),
    "document.process": ({"document_id"}, set()),
    "recipe.freeze": ({"recipe_id"}, set()),
    "recipe.window": ({"recipe_id", "start", "limit"}, set()),
    "synth.case": ({"recipe_id", "case_index"}, set()),
    "release.shard": ({"release_id", "shard_index", "approval_artifact_sha256", "artifact_sha256"}, set()),
    "release.finalize": ({"release_id", "approval_artifact_sha256", "artifact_sha256"}, set()),
}
STATES = frozenset({
    "pending", "running", "completed", "proposed", "approved", "blocked",
    "waiting", "review_required", "cancelled", "paused", "failed", "ready", "partial",
})
ERROR_CODES = frozenset({
    "invalid_input", "permission_denied", "review_required", "storage_unavailable",
    "coordinator_busy", "store_busy", "cancelled", "termination_unconfirmed", "domain_failure",
    "invalid_result", "missing_artifact", "unsupported_command", "conflict",
})
RESULT_IDS = frozenset({
    "document_id", "profile_id", "recipe_id", "case_id", "artifact_id",
    "release_id", "shard_id", "receipt_id", "ledger_id", "attempt_id",
    "profile_artifact_id", "case_result_artifact_id", "render_manifest_id",
    "evidence_artifact_id", "draft_artifact_id", "alignment_manifest_id",
    "alignment_record_id", "shard_artifact_id", "manifest_artifact_id",
    "shard_manifest_artifact_id",
})
RESULT_HASHES = frozenset({
    "artifact_sha256", "profile_sha256", "recipe_sha256", "manifest_sha256",
    "approval_artifact_sha256", "shard_sha256", "selection_sha256",
})
RESULT_COUNTS = frozenset({
    "count", "total_count", "case_count", "completed_count", "excluded_count",
    "row_count", "page_count", "shard_count", "case_index", "shard_index",
    "eligible_count", "unresolved_count", "variant_count", "processed_count",
    "aligned_count", "failed_count",
    "selected_count",
    "missing_shard_index", "completed_shard_count", "blocked_shard_index",
    "start", "next_start", "limit",
    "completed", "failed", "excluded", "cases", "documents", "pages", "rows",
    "variants", "shards", "records", "aligned", "unresolved", "selected",
})


def opaque_id(value: Any) -> str:
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,128}", value):
        raise ValueError("invalid_opaque_id")
    return value


def sha256(value: Any) -> str:
    if not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{64}", value):
        raise ValueError("invalid_artifact_sha256")
    return value


def count(value: Any, maximum: int = MAX_COUNT) -> int:
    if type(value) is not int or not 0 <= value <= maximum:
        raise ValueError("invalid_count")
    return value


def command_payload(command: str, payload: Any) -> dict[str, Any]:
    if command not in COMMAND_FIELDS or not isinstance(payload, dict):
        raise ValueError("invalid_command")
    required, optional = COMMAND_FIELDS[command]
    if not required <= payload.keys() or payload.keys() - required - optional:
        raise ValueError("invalid_command_fields")
    clean: dict[str, Any] = {}
    for key, value in payload.items():
        if key.endswith("_id"):
            clean[key] = opaque_id(value)
        elif key.endswith("_sha256"):
            clean[key] = sha256(value)
        else:
            clean[key] = count(value, MAX_WINDOW if key == "limit" else MAX_COUNT)
    if "limit" in clean and clean["limit"] == 0:
        raise ValueError("invalid_window_limit")
    return clean


def safe_result(value: Any) -> dict[str, Any]:
    """Reject unknown fields, including nested artifacts, paths and free text."""
    if not isinstance(value, dict) or len(value) > 32:
        raise ValueError("invalid_result")
    clean: dict[str, Any] = {}
    for key, item in value.items():
        if key in RESULT_IDS:
            clean[key] = opaque_id(item)
        elif key in RESULT_HASHES:
            clean[key] = sha256(item)
        elif key in RESULT_COUNTS:
            clean[key] = count(item)
        elif key in {"state", "status"} and isinstance(item, str) and item in STATES:
            clean[key] = item
        elif key == "paused" and type(item) is bool:
            clean[key] = item
        elif key == "error_code" and isinstance(item, str) and item in ERROR_CODES:
            clean[key] = item
        elif key == "case_indices" and isinstance(item, list) and len(item) <= MAX_WINDOW:
            clean[key] = [count(index) for index in item]
        elif key == "counts" and isinstance(item, dict) and len(item) <= 32:
            if not item.keys() <= RESULT_COUNTS:
                raise ValueError("invalid_result_counts")
            clean[key] = {name: count(number) for name, number in item.items()}
        else:
            raise ValueError("invalid_result")
    return clean


def stage_request_id(command: str, payload: dict[str, Any]) -> str:
    """Domain stage identity is independent of workflow/run/activity IDs."""
    encoded = json.dumps([VERSION, command, payload], sort_keys=True, separators=(",", ":"))
    return "stage_" + hashlib.sha256(encoded.encode("ascii")).hexdigest()


@dataclass(frozen=True)
class CommandEnvelope:
    version: int
    command: str
    payload: dict[str, Any]
    request_id: str


def envelope(command: str, payload: dict[str, Any]) -> CommandEnvelope:
    clean = command_payload(command, payload)
    return CommandEnvelope(VERSION, command, clean, stage_request_id(command, clean))


def validate_envelope(value: CommandEnvelope) -> dict[str, Any]:
    if value.version != VERSION:
        raise ValueError("invalid_contract_version")
    clean = command_payload(value.command, value.payload)
    if value.request_id != stage_request_id(value.command, clean):
        raise ValueError("invalid_stage_identity")
    return clean


@dataclass(frozen=True)
class WorkflowRequest:
    """Single v1 input, also the bounded Continue-As-New cursor.

    Only the selected workflow's fields are meaningful. No accumulated cases,
    shard results, or receipts travel through this cursor.
    """
    version: int = VERSION
    document_id: str = ""
    recipe_id: str = ""
    release_id: str = ""
    artifact_sha256: str = ""
    approval_artifact_sha256: str = ""
    start: int = 0
    completed_count: int = 0
    shard_count: int = 0
    window_size: int = 32
    paused: bool = False

    def validate(self, kind: str) -> None:
        if self.version != VERSION or kind not in WORKFLOW_NAMES:
            raise ValueError("invalid_workflow_contract")
        if type(self.paused) is not bool:
            raise ValueError("invalid_pause_state")
        count(self.start)
        count(self.completed_count)
        count(self.shard_count)
        if not 1 <= count(self.window_size, MAX_WINDOW) <= MAX_WINDOW:
            raise ValueError("invalid_window_size")
        for key in ("document_id", "recipe_id", "release_id"):
            value = getattr(self, key)
            if value:
                opaque_id(value)
        for value in (self.artifact_sha256, self.approval_artifact_sha256):
            if value:
                sha256(value)
        if kind in {"format", "statement"}:
            opaque_id(self.document_id)
            if self.start or self.completed_count or self.recipe_id or self.release_id:
                raise ValueError("invalid_workflow_fields")
        elif kind == "dataset":
            opaque_id(self.recipe_id)
            if self.document_id or self.release_id or self.artifact_sha256:
                raise ValueError("invalid_workflow_fields")
        else:
            opaque_id(self.release_id)
            sha256(self.artifact_sha256)
            if self.start > self.shard_count or self.document_id or self.recipe_id:
                raise ValueError("invalid_workflow_fields")
