"""First-deployment v1 workflows: deterministic orchestration, no domain imports.

Changing command order or signal schemas after deployment requires a new workflow
name or a Temporal patch migration that preserves replay of retained histories.
"""

from __future__ import annotations

from dataclasses import replace
from datetime import timedelta
from typing import Any

from temporalio import workflow
from temporalio.common import RetryPolicy
from temporalio.exceptions import ApplicationError

# Pure frozen dataclasses/validators only. Never pass through the coordinator,
# activity module, config/storage, renderer, OCR or model imports.
with workflow.unsafe.imports_passed_through():
    from finlab.orchestration.models import (
        MAX_CASES_PER_RUN, MAX_WINDOWS_PER_RUN, WorkflowRequest, count, envelope, safe_result, sha256,
    )

RETRY = RetryPolicy(
    initial_interval=timedelta(seconds=2),
    backoff_coefficient=2.0,
    maximum_interval=timedelta(seconds=30),
    maximum_attempts=20,
    non_retryable_error_types=[
        "invalid_input", "permission_denied", "review_required",
        "invalid_result", "termination_unconfirmed", "unsupported_command", "conflict",
    ],
)


class _Control:
    def __init__(self) -> None:
        self._paused = False
        self._cancel_requested = False
        self._approval = ""
        self._state = "pending"
        self._completed = 0

    @workflow.signal(name="pause")
    def pause(self) -> None:
        self._paused = True

    @workflow.signal(name="resume")
    def resume(self) -> None:
        self._paused = False

    @workflow.signal(name="cancel")
    def cancel(self) -> None:
        # Cooperative stop between stages. Native Temporal cancellation interrupts
        # an active activity and waits for coordinator cleanup instead.
        self._cancel_requested = True

    @workflow.signal(name="approve")
    def approve(self, approval_artifact_sha256: str) -> None:
        # A receipt SHA is distinct from the proposed/selection artifact SHA.
        # This only selects a receipt; the domain verifies its actual subject.
        try:
            selected = sha256(approval_artifact_sha256)
        except ValueError:
            return
        if not self._approval:
            self._approval = selected

    @workflow.query(name="status")
    def status(self) -> dict[str, Any]:
        return {
            "state": self._state, "completed_count": self._completed,
            "paused": self._paused,
        }

    def _initialize(self, request: WorkflowRequest, kind: str) -> None:
        try:
            request.validate(kind)
        except (ValueError, TypeError, AttributeError):
            raise ApplicationError("invalid_input", type="invalid_input", non_retryable=True) from None
        # Signals may arrive before run starts. Preserve their effects.
        self._paused = self._paused or request.paused
        self._approval = self._approval or request.approval_artifact_sha256
        self._completed = request.completed_count

    async def _checkpoint(self) -> bool:
        if self._paused:
            self._state = "paused"
        await workflow.wait_condition(lambda: not self._paused or self._cancel_requested)
        if self._cancel_requested:
            self._state = "cancelled"
            return False
        self._state = "running"
        return True

    async def _wait_approval(self) -> bool:
        self._state = "review_required"
        await workflow.wait_condition(lambda: bool(self._approval) or self._cancel_requested)
        return await self._checkpoint()

    async def _stage(self, command: str, payload: dict[str, Any]) -> dict[str, Any]:
        result = await workflow.execute_activity(
            "finlab.domain_command.v1", envelope(command, payload),
            start_to_close_timeout=timedelta(minutes=45),
            schedule_to_close_timeout=timedelta(hours=3),
            heartbeat_timeout=timedelta(seconds=30),
            retry_policy=RETRY,
            cancellation_type=workflow.ActivityCancellationType.WAIT_CANCELLATION_COMPLETED,
        )
        try:
            result = safe_result(result)
        except (ValueError, TypeError):
            raise ApplicationError("invalid_result", type="invalid_result", non_retryable=True) from None
        state = result.get("status", result.get("state", "completed"))
        if state in {"blocked", "waiting", "review_required", "failed", "cancelled", "pending", "running", "paused"}:
            code = result.get("error_code", "review_required")
            raise ApplicationError(code, type=code, non_retryable=True)
        return result

    async def _finish(self, result: dict[str, Any]) -> dict[str, Any]:
        await workflow.wait_condition(workflow.all_handlers_finished)
        self._state = "cancelled" if self._cancel_requested else "completed"
        return {**result, "state": self._state}

    async def _continue(self, request: WorkflowRequest) -> dict[str, Any]:
        # No activities or children remain outstanding at callers of this method.
        await workflow.wait_condition(workflow.all_handlers_finished)
        if self._cancel_requested:
            subject = {"recipe_id": request.recipe_id} if request.recipe_id else {"release_id": request.release_id}
            return await self._finish({**subject, "next_start": request.start})
        workflow.continue_as_new(replace(
            request, completed_count=self._completed, paused=self._paused,
            approval_artifact_sha256=self._approval,
        ))


@workflow.defn(name="finlab.FormatRegistration.v1")
class FormatRegistration(_Control):
    @workflow.run
    async def run(self, request: WorkflowRequest) -> dict[str, Any]:
        self._initialize(request, "format")
        if not await self._checkpoint():
            return await self._finish({})
        proposed = await self._stage("format.register", {"document_id": request.document_id})
        try:
            profile_sha = sha256(proposed.get("profile_artifact_id"))
        except (ValueError, TypeError):
            raise ApplicationError("invalid_result", type="invalid_result", non_retryable=True) from None
        if request.artifact_sha256 and request.artifact_sha256 != proposed.get("profile_artifact_id"):
            raise ApplicationError("conflict", type="conflict", non_retryable=True)
        if not await self._wait_approval():
            return await self._finish(proposed)
        reviewed = await self._stage("format.register", {
            "document_id": request.document_id,
            "approval_artifact_sha256": self._approval,
            "profile_artifact_sha256": profile_sha,
        })
        return await self._finish(reviewed)


@workflow.defn(name="finlab.RealStatement.v1")
class RealStatement(_Control):
    @workflow.run
    async def run(self, request: WorkflowRequest) -> dict[str, Any]:
        self._initialize(request, "statement")
        if not await self._checkpoint():
            return await self._finish({})
        result = await self._stage("document.process", {"document_id": request.document_id})
        return await self._finish(result)


@workflow.defn(name="finlab.DatasetBatch.v1")
class DatasetBatch(_Control):
    @workflow.run
    async def run(self, request: WorkflowRequest) -> dict[str, Any]:
        self._initialize(request, "dataset")
        if not await self._checkpoint():
            return await self._finish({"recipe_id": request.recipe_id})
        await self._stage("recipe.freeze", {"recipe_id": request.recipe_id})
        cursor = request.start
        run_count = 0
        # Fixed window budget plus server history hint bounds each run. Results
        # stay in immutable domain receipts; no growing result arrays in history.
        for _ in range(MAX_WINDOWS_PER_RUN):
            if not await self._checkpoint():
                return await self._finish({"recipe_id": request.recipe_id, "next_start": cursor})
            window = await self._stage("recipe.window", {
                "recipe_id": request.recipe_id, "start": cursor, "limit": request.window_size,
            })
            try:
                indices = window["case_indices"]
                next_start = count(window["next_start"])
                total = count(window["total_count"])
                # Full contiguous windows prevent silent skipped/repeated cases.
                expected_end = min(cursor + request.window_size, total)
                if cursor > total or next_start != expected_end or indices != list(range(cursor, expected_end)):
                    raise ValueError("invalid_window")
            except (ValueError, KeyError, TypeError):
                raise ApplicationError("invalid_result", type="invalid_result", non_retryable=True) from None
            for index in indices:
                if not await self._checkpoint():
                    return await self._finish({"recipe_id": request.recipe_id, "next_start": index})
                await self._stage("synth.case", {"recipe_id": request.recipe_id, "case_index": index})
                self._completed += 1
                run_count += 1
            cursor = next_start
            if cursor == total:
                return await self._finish({"recipe_id": request.recipe_id, "completed_count": self._completed})
            if run_count >= MAX_CASES_PER_RUN or workflow.info().is_continue_as_new_suggested():
                break
        return await self._continue(replace(request, start=cursor))


@workflow.defn(name="finlab.Release.v1")
class Release(_Control):
    @workflow.run
    async def run(self, request: WorkflowRequest) -> dict[str, Any]:
        self._initialize(request, "release")
        if not await self._wait_approval():
            return await self._finish({"release_id": request.release_id})
        cursor = request.start
        for _ in range(MAX_WINDOWS_PER_RUN):
            if cursor == request.shard_count:
                if not await self._checkpoint():
                    return await self._finish({"release_id": request.release_id})
                result = await self._stage("release.finalize", {
                    "release_id": request.release_id, "approval_artifact_sha256": self._approval,
                    "artifact_sha256": request.artifact_sha256,
                })
                return await self._finish(result)
            if not await self._checkpoint():
                return await self._finish({"release_id": request.release_id, "next_start": cursor})
            await self._stage("release.shard", {
                "release_id": request.release_id, "shard_index": cursor,
                "approval_artifact_sha256": self._approval,
                "artifact_sha256": request.artifact_sha256,
            })
            cursor += 1
            self._completed += 1
            if workflow.info().is_continue_as_new_suggested():
                break
        return await self._continue(replace(request, start=cursor))
