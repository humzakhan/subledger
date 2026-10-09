"""Usable async bootstrap/client functions for the root's optional local CLI."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

from google.protobuf.duration_pb2 import Duration
from temporalio.api.workflowservice.v1 import DescribeNamespaceRequest, RegisterNamespaceRequest
from temporalio.client import Client, WorkflowHandle
from temporalio.common import WorkflowIDReusePolicy
from temporalio.converter import DataConverter
from temporalio.service import RPCError, RPCStatusCode

from finlab.orchestration.models import WORKFLOW_NAMES, WorkflowRequest, opaque_id, sha256
from finlab.orchestration.privacy import SafeFailureConverter
from finlab.orchestration.settings import TemporalSettings


async def connect(settings: TemporalSettings) -> Client:
    return await Client.connect(
        settings.address, namespace=settings.namespace,
        identity="finlab-local-client-v1",
        data_converter=DataConverter(failure_converter_class=SafeFailureConverter),
    )


async def bootstrap_namespace(settings: TemporalSettings) -> Client:
    """Explicit operator action; connect/worker startup never creates a namespace.

    Existing namespaces are preserved. Retention is set only on first creation;
    changing retention on existing state requires a separate operator decision.
    """
    client = await connect(settings)
    try:
        await client.workflow_service.describe_namespace(
            DescribeNamespaceRequest(namespace=settings.namespace),
        )
    except RPCError as exc:
        if exc.status != RPCStatusCode.NOT_FOUND:
            raise
        try:
            await client.workflow_service.register_namespace(RegisterNamespaceRequest(
                namespace=settings.namespace,
                workflow_execution_retention_period=Duration(
                    seconds=settings.namespace_retention_days * 86400,
                ),
            ))
        except RPCError as register_error:
            if register_error.status != RPCStatusCode.ALREADY_EXISTS:
                raise
    return client


async def start_workflow(
    client: Client, kind: str, request: WorkflowRequest, workflow_id: str,
    settings: TemporalSettings,
) -> WorkflowHandle[Any, dict[str, Any]]:
    request.validate(kind)
    opaque_id(workflow_id)
    if client.namespace != settings.namespace:
        raise ValueError("namespace_mismatch")
    return await client.start_workflow(
        WORKFLOW_NAMES[kind], request, id=workflow_id, task_queue=settings.task_queue,
        id_reuse_policy=WorkflowIDReusePolicy.REJECT_DUPLICATE,
        # Activities have finite attempts. Workflow auto-retry is deliberately
        # disabled; domain receipts support a separately authorized new execution.
        task_timeout=timedelta(seconds=10),
    )


async def signal_workflow(
    client: Client, workflow_id: str, signal: str, *, approval_artifact_sha256: str = "",
) -> None:
    opaque_id(workflow_id)
    handle = client.get_workflow_handle(workflow_id)
    if signal == "approve":
        await handle.signal("approve", sha256(approval_artifact_sha256))
    elif signal in {"pause", "resume", "cancel"} and not approval_artifact_sha256:
        await handle.signal(signal)
    else:
        raise ValueError("invalid_workflow_signal")


async def query_workflow(client: Client, workflow_id: str) -> dict[str, Any]:
    opaque_id(workflow_id)
    return await client.get_workflow_handle(workflow_id).query("status")


async def cancel_workflow(client: Client, workflow_id: str) -> None:
    """Request active cancellation. This acknowledgement is not process death."""
    opaque_id(workflow_id)
    await client.get_workflow_handle(workflow_id).cancel()
