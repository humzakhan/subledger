"""Bounded asynchronous bridge to one thread-affine durable store writer.

Handlers are trusted, explicitly injected application code, never discovered
from data. Handler output must be a durable, privacy-safe summary; this bridge
does not confer permission, validate financial semantics, or run startup probes.
"""

from __future__ import annotations

import asyncio
import json
import os
import re
import threading
from collections import deque
from collections.abc import Callable, Collection, Mapping
from concurrent.futures import Future
from dataclasses import dataclass, field

from finlab.config import AppConfig
from finlab.errors import FinlabError
from finlab.platforms.filesystem import decode_json
from finlab.store import LocalStore, StoreSession
from finlab.util import canonical_json, identity

Handler = Callable[[StoreSession, dict], dict]
MAX_MESSAGE_BYTES = 1_048_576
RECEIPT_VERSION = "runtime-receipt-v1"
_COMMAND = re.compile(r"[a-z][a-z0-9_.-]{0,63}\Z")
_REQUEST_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}\Z")
_INCOMPLETE = {"failed", "blocked", "cancelled", "canceled", "waiting", "review_required", "pending", "running", "paused"}


def _error(code: str, *, exit_code: int = 4) -> FinlabError:
    return FinlabError(code, "Runtime command could not complete.", exit_code=exit_code)


def _utf8_size(value: str) -> int:
    try:
        return len(value.encode("utf-8"))
    except UnicodeError:
        raise _error("invalid_command_payload", exit_code=2) from None


def _bounded_json(value: dict) -> bytes:
    """Reject oversize/deep inputs before serialization allocates their encoding."""
    if type(value) is not dict:
        raise _error("invalid_command_payload", exit_code=2)
    pending: list[tuple[object, int]] = [(value, 0)]
    count = 0
    budget = 0
    while pending:
        item, depth = pending.pop()
        count += 1
        if count > 65_536 or depth > 32:
            raise _error("command_size_limit", exit_code=2)
        if type(item) is dict:
            if len(item) > 65_536 - count - len(pending):
                raise _error("command_size_limit", exit_code=2)
            for key, child in item.items():
                if type(key) is not str:
                    raise _error("invalid_command_payload", exit_code=2)
                if len(key) > MAX_MESSAGE_BYTES:
                    raise _error("command_size_limit", exit_code=2)
                budget += _utf8_size(key) + 3
                if budget > MAX_MESSAGE_BYTES:
                    raise _error("command_size_limit", exit_code=2)
                pending.append((child, depth + 1))
        elif type(item) is list:
            if len(item) > 65_536 - count - len(pending):
                raise _error("command_size_limit", exit_code=2)
            pending.extend((child, depth + 1) for child in item)
        elif type(item) is str:
            if len(item) > MAX_MESSAGE_BYTES:
                raise _error("command_size_limit", exit_code=2)
            budget += _utf8_size(item) + 2
        elif item is None or type(item) in {bool, float}:
            budget += 8
        elif type(item) is int and item.bit_length() <= 256:
            budget += 80
        else:
            raise _error("invalid_command_payload", exit_code=2)
        if budget > MAX_MESSAGE_BYTES:
            raise _error("command_size_limit", exit_code=2)
    try:
        payload = canonical_json(value)
    except (ValueError, UnicodeError, TypeError, RecursionError):
        raise _error("invalid_command_payload", exit_code=2) from None
    if len(payload) > MAX_MESSAGE_BYTES:
        raise _error("command_size_limit", exit_code=2)
    return payload


def _receipt_metadata(session: StoreSession, sha256: str) -> dict:
    try:
        value = decode_json(session.read_bytes(sha256, max_bytes=MAX_MESSAGE_BYTES))
    except FinlabError:
        raise _error("integrity_failure") from None
    if type(value) is not dict:
        raise _error("integrity_failure")
    return value


@dataclass
class _Request:
    command: str
    payload: bytes
    request_name: str | None
    fingerprint: str
    result: Future[dict] = field(default_factory=Future)
    cancelled: threading.Event = field(default_factory=threading.Event)
    inspect: bool = False


class RuntimeCoordinator:
    """One owner thread, one session per request, one physical worker at a time.

    Admission is immediate: at most ``max_pending`` active-plus-queued requests;
    callers retry ``coordinator_busy`` with bounded application backoff. Startup
    opens an existing store only, and never initializes absent storage. Closing
    cancels requests and waits for the owner to finish scoped worker cleanup.
    """

    def __init__(self, config: AppConfig, handlers: Mapping[str, Handler], *, max_pending: int = 8,
                 domain_receipt_commands: Collection[str] = ("release.shard", "release.finalize")) -> None:
        if type(max_pending) is not int or not 1 <= max_pending <= 1024:
            raise _error("invalid_coordinator_capacity", exit_code=2)
        if not handlers or len(handlers) > 64 or any(
            type(command) is not str or _COMMAND.fullmatch(command) is None or not callable(handler)
            for command, handler in handlers.items()
        ):
            raise _error("invalid_command_registry", exit_code=2)
        self._config = config.model_copy(deep=True)
        self._handlers = dict(handlers)
        if len(domain_receipt_commands) > 64 or any(
            type(command) is not str or _COMMAND.fullmatch(command) is None
            for command in domain_receipt_commands
        ):
            raise _error("invalid_command_registry", exit_code=2)
        # Release owns streamed, hash-verified domain receipts. A second flat
        # ledger would accumulate every case in a whole dataset and exceed its
        # 4096-object bound. Their handlers run on replay to recheck current gates.
        self._domain_receipts = frozenset(domain_receipt_commands)
        self._max_pending = max_pending
        self._condition = threading.Condition()
        self._queue: deque[_Request] = deque()
        self._active: _Request | None = None
        self._state = "new"
        self._thread: threading.Thread | None = None
        self._started: Future[None] = Future()
        self._failure: str | None = None

    def start(self) -> RuntimeCoordinator:
        with self._condition:
            if self._state == "new":
                self._state = "starting"
                self._thread = threading.Thread(target=self._run, name="finlab-store-owner", daemon=False)
                self._thread.start()
            elif self._state not in {"starting", "ready"}:
                raise _error("coordinator_closed")
        self._started.result()
        return self

    async def astart(self) -> RuntimeCoordinator:
        # Only the lifetime wait runs in the asyncio executor; SQLite never does.
        task = asyncio.create_task(asyncio.to_thread(self.start))
        try:
            return await asyncio.shield(task)
        except asyncio.CancelledError:
            await _wait_for_cleanup(task, propagate_cancel=False)
            await self.aclose()
            raise

    def close(self) -> None:
        with self._condition:
            if self._thread is threading.current_thread():
                raise _error("coordinator_owner_close")
            if self._state == "new":
                self._state = "closed"
                return
            if self._state in {"starting", "ready"}:
                self._state = "closing"
            if self._active is not None:
                self._active.cancelled.set()
            for request in self._queue:
                request.cancelled.set()
            self._condition.notify_all()
            thread = self._thread
        if thread is not None:
            thread.join()  # No timeout can honestly establish worker termination.
        with self._condition:
            if self._failure == "recovery_blocked":
                raise _error("recovery_blocked")

    async def aclose(self) -> None:
        task = asyncio.create_task(asyncio.to_thread(self.close))
        cancelled = await _wait_for_cleanup(task, propagate_cancel=False)
        task.result()
        if cancelled:
            raise asyncio.CancelledError

    def __enter__(self) -> RuntimeCoordinator:
        return self.start()

    def __exit__(self, *_: object) -> None:
        self.close()

    async def __aenter__(self) -> RuntimeCoordinator:
        return await self.astart()

    async def __aexit__(self, *_: object) -> None:
        await self.aclose()

    def status(self) -> dict:
        """Memory-only capacity status, never a confinement inspection claim."""
        with self._condition:
            pending = len(self._queue) + int(self._active is not None)
            return {"state": self._state, "worker_capacity": 1, "active": int(self._active is not None),
                    "pending": pending, "max_pending": self._max_pending,
                    "accepting": self._state == "ready" and pending < self._max_pending,
                    "readiness": "NOT_INSPECTED", "failure_code": self._failure}

    async def inspect_readiness(self) -> dict:
        """Explicit bounded metadata inspection; no worker or probe is launched."""
        return await self._submit(_Request("", b"{}", None, "", inspect=True))

    async def execute(self, command: str, payload: dict, *, request_id: str | None = None) -> dict:
        if type(command) is not str or command not in self._handlers:
            raise _error("unknown_command", exit_code=2)
        if request_id is not None and (type(request_id) is not str or _REQUEST_ID.fullmatch(request_id) is None):
            raise _error("invalid_request_id", exit_code=2)
        encoded = _bounded_json(payload)
        fingerprint = identity({"version": RECEIPT_VERSION, "command": command,
                                "payload": json.loads(encoded)})
        request = _Request(command, encoded, None if request_id is None else identity({"id": request_id}), fingerprint)
        return await self._submit(request)

    async def _submit(self, request: _Request) -> dict:
        with self._condition:
            if self._state != "ready":
                raise _error("coordinator_unavailable")
            if len(self._queue) + int(self._active is not None) >= self._max_pending:
                raise _error("coordinator_busy")
            self._queue.append(request)
            self._condition.notify()
        future = asyncio.wrap_future(request.result)
        try:
            return await asyncio.shield(future)
        except asyncio.CancelledError:
            request.cancelled.set()
            # Repeated task cancellation must not release the activity early.
            await _wait_for_cleanup(future, propagate_cancel=False)
            failure = future.exception()
            if isinstance(failure, FinlabError) and failure.code == "recovery_blocked":
                # Terminal cancellation would imply death that was not proved.
                raise _error("recovery_blocked") from None
            raise

    def _run(self) -> None:
        lease_fd: int | None = None
        try:
            # Check existing binding at startup, then release the OS lock while
            # idle so local operator approval commands can publish their artifacts.
            with LocalStore(self._config).session(write=True) as session:
                lease_fd = session.acquire_coordinator_lease()
            with self._condition:
                if self._state == "starting":
                    self._state = "ready"
                self._started.set_result(None)
            while True:
                with self._condition:
                    while not self._queue and self._state == "ready":
                        self._condition.wait()
                    if not self._queue:
                        break
                    request = self._queue.popleft()
                    self._active = request
                fatal = False
                error: FinlabError | None = None
                result: dict = {}
                try:
                    with LocalStore(self._config).session(write=True) as session:
                        session.cancellation_event = request.cancelled
                        result = self._execute(session, request)
                    # Session/SQLite/OS lock are closed before terminal delivery.
                except BaseException as exc:
                    # Never forward exception strings, causes or tracebacks.
                    code = "command_failed"
                    exit_code = 4
                    if isinstance(exc, FinlabError):
                        if exc.code in {"request_conflict", "command_cancelled", "recovery_blocked",
                                        "recovery_required", "storage_unavailable", "integrity_failure",
                                        "permission_denied", "command_size_limit", "invalid_command_payload",
                                        "store_busy", "storage_capacity_low"}:
                            code = exc.code
                        exit_code = exc.exit_code
                    fatal = not isinstance(exc, Exception) or code in {
                        "recovery_blocked", "storage_unavailable", "integrity_failure"}
                    error = _error(code, exit_code=exit_code)
                finally:
                    with self._condition:
                        self._active = None
                        if fatal:
                            self._state = "blocked"
                            self._failure = code
                if error is not None:
                    request.result.set_exception(error)
                else:
                    request.result.set_result(result)
                if fatal:
                    break
        except BaseException:
            with self._condition:
                self._state = "blocked"
                self._failure = "coordinator_start_or_storage_failed"
                if not self._started.done():
                    self._started.set_exception(_error("coordinator_unavailable"))
        finally:
            if lease_fd is not None:
                os.close(lease_fd)
            with self._condition:
                while self._queue:
                    self._queue.popleft().result.set_exception(_error("coordinator_unavailable"))
                if self._state != "blocked":
                    self._state = "closed"
                self._condition.notify_all()

    def _execute(self, session: StoreSession, request: _Request) -> dict:
        session.check_cancelled()
        session.guard(write=True)
        if request.inspect:
            from finlab.platforms.runtime import readiness
            inspection = readiness(session)
            session.check_cancelled()
            return {key: inspection[key] for key in ("status", "configured", "verified",
                    "policy_fingerprint", "runtime_identity", "job_inspection_required")}
        if request.request_name is not None:
            binding = session.get_named("runtime-requests-v1", request.request_name)
            expected = {"version": RECEIPT_VERSION, "fingerprint": request.fingerprint}
            if binding is None:
                ref = session.publish_bytes(canonical_json(expected), "application/json")
                session.put_named("runtime-requests-v1", request.request_name, ref)
            elif _receipt_metadata(session, binding.sha256) != expected:
                raise _error("request_conflict", exit_code=2)
            receipt = (session.get_named("runtime-receipts-v1", request.request_name)
                       if request.command not in self._domain_receipts else None)
            if receipt is not None:
                cached = _receipt_metadata(session, receipt.sha256)
                if (set(cached) != {"version", "fingerprint", "result", "objects"}
                        or cached["version"] != RECEIPT_VERSION or cached["fingerprint"] != request.fingerprint):
                    raise _error("integrity_failure")
                objects = cached["objects"]
                if (type(objects) is not list or len(objects) > 4096
                        or any(type(item) is not str or re.fullmatch(r"[0-9a-f]{64}", item) is None for item in objects)):
                    raise _error("integrity_failure")
                for sha256 in objects:
                    session.check_cancelled()
                    session.verify_object(sha256)
                _bounded_json(cached["result"])
                session.check_cancelled()
                return cached["result"]
        if request.command not in self._domain_receipts:
            session.track_receipt_dependencies()
        result = self._handlers[request.command](session, json.loads(request.payload))
        encoded = _bounded_json(result)
        result = json.loads(encoded)  # Detach mutable handler references.
        session.check_cancelled()
        session.guard(write=True)
        if "status" in result and type(result["status"]) is not str:
            raise _error("invalid_command_payload", exit_code=2)
        if (request.request_name is not None and request.command not in self._domain_receipts
                and result.get("status") not in _INCOMPLETE):
            objects = session.receipt_dependencies()
            for sha256 in objects:
                session.check_cancelled()
                session.verify_object(sha256)
            receipt = canonical_json({"version": RECEIPT_VERSION, "fingerprint": request.fingerprint,
                                      "objects": objects, "result": result})
            # Envelope overhead is included in the same durable metadata bound.
            if len(receipt) > MAX_MESSAGE_BYTES:
                raise _error("command_size_limit", exit_code=2)
            ref = session.publish_bytes(receipt, "application/json")
            session.check_cancelled()
            session.put_named("runtime-receipts-v1", request.request_name, ref)
        return result


async def _wait_for_cleanup(future: asyncio.Future, *, propagate_cancel: bool = True) -> bool:
    """Wait through repeated cancellation, consuming payload-free job errors."""
    cancelled = False
    while not future.done():
        try:
            await asyncio.shield(future)
        except asyncio.CancelledError:
            cancelled = True
        except Exception:
            break
    # Retrieve the exception to prevent unhandled-future diagnostics. The caller
    # already has its cancellation; shutdown likewise must not print job errors.
    if not future.cancelled():
        future.exception()
    if cancelled and propagate_cancel:
        raise asyncio.CancelledError
    return cancelled
