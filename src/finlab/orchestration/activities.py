"""Coordinator-injected activity; no workflow imports and no domain startup."""

from __future__ import annotations

import asyncio
from typing import Any, Protocol

from temporalio import activity
from temporalio.exceptions import ApplicationError

from finlab.orchestration.models import (
    CommandEnvelope, ERROR_CODES, safe_result, validate_envelope,
)


class Coordinator(Protocol):
    async def execute(
        self, command: str, payload: dict[str, Any], *, request_id: str | None = None,
    ) -> dict[str, Any]:
        """Cancellation requests cleanup and awaits confirmed termination.

        An uncertain physical job must quarantine its stage, never permit another
        writer/retry to publish concurrently. The coordinator owns this guarantee.
        """
        ...


class DomainActivities:
    def __init__(self, coordinator: Coordinator) -> None:
        self._coordinator = coordinator

    @staticmethod
    async def _cancel_and_join(job: asyncio.Task[dict[str, Any]]) -> None:
        if not job.done() and not job.cancelling():
            job.cancel()
        # Further activity cancellation must not cancel cleanup a second time.
        while not job.done():
            try:
                await asyncio.shield(job)
            except asyncio.CancelledError:
                continue
            except Exception:
                raise ApplicationError(
                    "termination_unconfirmed", type="termination_unconfirmed", non_retryable=True,
                ) from None
        if not job.cancelled():
            try:
                job.result()
            except Exception:
                raise ApplicationError(
                    "termination_unconfirmed", type="termination_unconfirmed", non_retryable=True,
                ) from None

    @activity.defn(name="finlab.domain_command.v1")
    async def execute(self, request: CommandEnvelope) -> dict[str, Any]:
        try:
            payload = validate_envelope(request)
        except (ValueError, TypeError, AttributeError):
            raise ApplicationError("invalid_input", type="invalid_input", non_retryable=True) from None
        job = asyncio.create_task(self._coordinator.execute(
            request.command, payload, request_id=request.request_id,
        ))
        try:
            activity.heartbeat({"request_id": request.request_id, "state": "running"})
            while not job.done():
                # wait does not cancel the coordinator task after each heartbeat.
                await asyncio.wait({job}, timeout=5)
                activity.heartbeat({"request_id": request.request_id, "state": "running"})
            result = await job
            try:
                return safe_result(result)
            except (ValueError, TypeError):
                raise ApplicationError("invalid_result", type="invalid_result", non_retryable=True) from None
        except asyncio.CancelledError:
            # No timeout here is treated as proof of process death. Root shutdown
            # must await the coordinator's quarantine/termination protocol too.
            await self._cancel_and_join(job)
            raise
        except Exception as exc:
            # Raw exception messages, chained exceptions and local paths must not
            # be serialized or logged by Temporal. Use a finite code vocabulary.
            code = getattr(exc, "code", "domain_failure")
            if code == "request_conflict":
                code = "conflict"
            if not isinstance(code, str) or code not in ERROR_CODES:
                if isinstance(exc, ApplicationError) and exc.type in ERROR_CODES:
                    code = exc.type
                else:
                    code = "domain_failure"
            non_retryable = code not in {"coordinator_busy", "store_busy", "storage_unavailable"}
            raise ApplicationError(code, type=code, non_retryable=non_retryable) from None
        finally:
            if not job.done():
                await self._cancel_and_join(job)
