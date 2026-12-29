"""Typed blocks, static pipelines and the frozen chain (SPEC-015).

This package sits below `scoring`. It never imports the scorer, the holdout routine or the
protected store, and it never calls `protected()` (REQ-015-07). `subledger.api.pipelines` opens
the data, submits the jobs and passes both in.
"""
