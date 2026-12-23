"""Quotes without a ledger (SPEC-008 REQ-008-31) and the job paths."""

import pytest

from subledger.core import ErrorCode, SubledgerError
from subledger.jobs.models import SubmitPlan, SubmitRequest
from subledger.jobs.service import submit_job
from subledger.testing.fake_backend import FakeBackend
from tests.jobs.conftest import NullRunner


def test_req_008_31_local_jobs_quote_zero(bench) -> None:
    """REQ-008-31: With no paid backend in this M1, `submit_job` MUST use a quote of 0 and write
    no ledger; a backend with a non-zero quote MUST be refused with `E_BUDGET_WOULD_EXCEED`."""

    def submit(spec, backend, *, dry_run: bool = False):
        request = SubmitRequest(run_id=spec.run_id, job_spec=spec)
        return submit_job(
            bench.project, request, bench.task, backend, NullRunner(), dry_run=dry_run
        )

    spec = bench.spec(bench.new_run())
    plan = submit(spec, FakeBackend(), dry_run=True).data
    assert plan == SubmitPlan(
        backend="fake",
        quote_micro_usd=0,
        reserve_micro_usd=0,
        allowed_micro_usd=0,
        privacy="allowed",
    )
    ledger = bench.project.protected().root
    before = {path: path.read_bytes() for path in ledger.rglob("*") if path.is_file()}
    record = submit(spec, FakeBackend()).data
    assert (record.quote_micro_usd, record.reserved_micro_usd) == (0, 0)
    assert {path: path.read_bytes() for path in ledger.rglob("*") if path.is_file()} == before
    with pytest.raises(SubledgerError) as raised:
        submit(spec, FakeBackend(quote_micro_usd=1))
    assert raised.value.code is ErrorCode.E_BUDGET_WOULD_EXCEED
    # Data a job reads stays inside the project (SPEC-001 section 1.5).
    for update in ({"train_path": "../outside.parquet"}, {"dev_path": str(bench.root.parent)}):
        with pytest.raises(SubledgerError) as raised:
            submit(spec.model_copy(update=update), FakeBackend())
        assert raised.value.code is ErrorCode.E_VALIDATION
