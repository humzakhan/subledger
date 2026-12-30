# Contributing to Subledger

Start with the [synthetic CPU quickstart](docs/exercises/synthetic-quickstart.md)
to see how a project, task, run and report fit together.

## Propose a change

1. Read [AGENTS.md](AGENTS.md) for repository rules and the
   [documentation index](docs/README.md) for the relevant specification and
   architecture decisions.
2. For a bug, reduce it to a synthetic example. For a new capability, describe
   the accounting task, its inputs, expected output and how to measure
   correctness. Use the [support guide](SUPPORT.md) for public reports and the
   [security policy](SECURITY.md) for vulnerabilities.
3. Keep one slice per branch when working on a planned slice. If a requirement
   changes, update its spec in the same pull request. Keep stable IDs and name
   requirement tests as described in the repository rules.

Keep client data, credentials, datasets, model weights, run directories and
protected stores out of commits, issues, pull requests and logs. Use synthetic
fixtures in tests. Tests must run without network access or spending money.

## Verify the change

Run the full check in a fresh WSL Ubuntu clone on its Linux filesystem, such
as under your home directory. Check out the commit you intend to verify.
Python 3.12 and [uv](https://docs.astral.sh/uv/) are required.

```sh
uv sync --locked --all-extras --group dev
uv run --no-sync python -m tools.check
```

The optional `cuda` extra installs software under NVIDIA's terms, which you
accept by installing it. See [ADR-022](docs/adr/ADR-022-cuda-wheel-licence-exception.md).
The default check skips GPU tests. If you choose to run GPU tests, report the
hardware and verification command with the results.

For documentation changes, also follow the changed links and run any example
commands against synthetic data. GitHub Actions is disabled. Record the local
check command, commit, result and any skipped checks in the pull request.

Submit only material you have the right to contribute. By submitting a
contribution for inclusion, you agree to license it under Apache-2.0 under the
terms in section 5 of the [licence](LICENSE). See
[ADR-011](docs/adr/ADR-011-apache-2-no-agpl.md) for the project's licence policy.

Review [third-party licensing](docs/licensing.md) before adding a dependency or
model. Follow the [code of conduct](CODE_OF_CONDUCT.md) in project discussions.
