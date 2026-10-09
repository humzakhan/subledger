"""Optional SDK worker factory; root owns coordinator lifetime and writer lock."""

from datetime import timedelta

from temporalio.client import Client
from temporalio.worker import Worker
from temporalio.worker.workflow_sandbox import SandboxedWorkflowRunner

from finlab.orchestration.activities import Coordinator, DomainActivities
from finlab.orchestration.client import connect
from finlab.orchestration.settings import TemporalSettings
from finlab.orchestration.workflows import DatasetBatch, FormatRegistration, RealStatement, Release


def create_worker(client: Client, settings: TemporalSettings, coordinator: Coordinator) -> Worker:
    if client.namespace != settings.namespace:
        raise ValueError("namespace_mismatch")
    activities = DomainActivities(coordinator)
    return Worker(
        client, task_queue=settings.task_queue,
        identity="finlab-domain-worker-v1",
        workflows=[FormatRegistration, RealStatement, DatasetBatch, Release],
        activities=[activities.execute],
        # Use SDK default restrictions. Never unsandbox domain imports or disable
        # restrictions to mask a replay failure.
        workflow_runner=SandboxedWorkflowRunner(),
        max_concurrent_activities=settings.max_concurrent_activities,
        max_concurrent_workflow_tasks=4,
        max_cached_workflows=32,
        graceful_shutdown_timeout=timedelta(seconds=60),
    )


async def run_worker(settings: TemporalSettings, coordinator: Coordinator) -> None:
    """Run only in the main process owning the already-started coordinator.

    Root must hold its OS lock for the entire worker lifetime and await confirmed
    coordinator cleanup afterward. Do not start another worker against that root.
    Graceful Temporal shutdown duration is not a physical-job kill guarantee.
    """
    client = await connect(settings)
    worker = create_worker(client, settings, coordinator)
    await worker.run()
