"""Remove free text, local stack paths, nested details and causes from failures."""

from typing import Any

from temporalio.converter import DefaultFailureConverter
from temporalio.exceptions import ApplicationError

from finlab.orchestration.models import ERROR_CODES


class SafeFailureConverter(DefaultFailureConverter):
    def to_failure(self, exception: BaseException, payload_converter: Any, failure: Any) -> None:
        # Build from a fresh safe exception rather than first serializing the
        # original: its details/cause may contain truth or private file paths.
        if isinstance(exception, ApplicationError):
            code = exception.type if exception.type in ERROR_CODES else "domain_failure"
            safe = ApplicationError(code, type=code, non_retryable=exception.non_retryable)
            super().to_failure(safe, payload_converter, failure)
        else:
            # Preserve cancellation/timeout/activity metadata for SDK semantics,
            # then erase every free-text/detail field before transport.
            super().to_failure(exception, payload_converter, failure)
        self._strip(failure)

    @classmethod
    def _strip(cls, failure: Any) -> None:
        failure.message = "domain_failure"
        failure.stack_trace = ""
        failure.ClearField("encoded_attributes")
        if failure.HasField("application_failure_info"):
            info = failure.application_failure_info
            if info.type not in ERROR_CODES:
                info.type = "domain_failure"
            failure.message = info.type
            info.ClearField("details")
        if failure.HasField("canceled_failure_info"):
            failure.message = "cancelled"
            failure.canceled_failure_info.ClearField("details")
        if failure.HasField("timeout_failure_info"):
            failure.timeout_failure_info.ClearField("last_heartbeat_details")
        if failure.HasField("cause"):
            cls._strip(failure.cause)
