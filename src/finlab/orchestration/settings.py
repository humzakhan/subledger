"""Explicit connection and worker configuration; no environment reads at import."""

from dataclasses import dataclass
import re


@dataclass(frozen=True)
class TemporalSettings:
    address: str = "127.0.0.1:7233"
    namespace: str = "finlab"
    task_queue: str = "finlab-domain-v1"
    max_concurrent_activities: int = 1
    namespace_retention_days: int = 7

    def __post_init__(self) -> None:
        if not re.fullmatch(r"[A-Za-z0-9.\[\]:_-]{1,255}", self.address):
            raise ValueError("invalid_temporal_address")
        for value in (self.namespace, self.task_queue):
            if not re.fullmatch(r"[a-zA-Z0-9_-]{1,128}", value):
                raise ValueError("invalid_temporal_name")
        # The domain coordinator admits one physical job. More writers/workers
        # against its data root are forbidden, regardless of Temporal capacity.
        if type(self.max_concurrent_activities) is not int or self.max_concurrent_activities != 1:
            raise ValueError("single_writer_activity_capacity_required")
        if type(self.namespace_retention_days) is not int or not 1 <= self.namespace_retention_days <= 30:
            raise ValueError("invalid_namespace_retention")
