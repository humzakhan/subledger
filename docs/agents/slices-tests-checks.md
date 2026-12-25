# Slices, tests, checks and git

Full text of AGENTS.md sections 5, 6, 11, 12, moved here so the always-loaded file stays short. The rules are unchanged. [AGENTS.md](../../AGENTS.md) wins if the two ever disagree.

Read this file when: you pick up a slice, write a test, run the checks, commit or open a pull request.

## 5. How to pick up a slice

A slice file (for example `plans/M0-foundation/S-M0-04-...md`) is your brief. It
has: what it builds (REQ IDs), what it owns (paths), what it reads, what it
depends on, its size, its team and a "done when" list.

1. Confirm every slice named under "depends" is merged. If not, stop, unless the
   milestone plan records an owner-authorised execution override. Then build against
   the pushed interface commits and the spec contracts. Merges still follow
   dependency order, each with its own review and a green Linux verify.
2. Read the SPECs and ADRs the slice cites. Read only the REQs the slice builds,
   plus the SPEC's Contract section.
3. Work only inside the paths under "owns". If you need a change outside them,
   do not make it. Add a note to the slice or a finding to the open review, and
   ask the owner of those paths.
4. Write the test first for each REQ (section 6). Then the code.
5. Run the checks (section 11). All of them must pass.
6. Check "done when" line by line. Quote the evidence in your hand-off note.
7. Do not mark your own slice as reviewed. A reviewer other than the author
   does that, and the result is recorded under `reviews/`.

If a requirement is unclear, that is a spec bug. Report it. Do not guess and
do not widen the scope.

## 6. Tests are named by requirement

Every test that proves a requirement is named
`test_req_<spec>_<req>_<what>`, where `<spec>` and `<req>` are the numbers in
`REQ-<spec>-<req>`.

```python
# REQ-007-03: the scorer checks every output field, including the sign.
def test_req_007_03_sign_field_is_scored() -> None: ...
```

- Write the minimum. A builder writes exactly the tests that the AC lines name, and no others. One test may hold
  several assertions for its REQ. Do not add property, fuzz, parametrised-matrix or "nice to have" tests. A test
  helper (a fixture or a builder function) is fine. A REQ has more than one test only when its AC line names more
  than one. Every test proving a REQ carries its prefix. A reviewer flags an extra test as a finding to remove, and a
  missing AC test as a blocker.
- The AC table in the SPEC maps `AC-nnn-nn` to a test path. Keep it in step with
  the tests.
- Tests use synthetic fixtures only (section 8). They make no network calls and
  spend no money. Backend tests run against the fake server and recorded HTTP
  fixtures.
- A failing test is never "fixed" by loosening a threshold, a check or the
  scorer. Fix the code, or change the requirement through the spec process.

## 11. Running checks

The tooling arrives in S-M0-01. After it lands, run all of these before you hand
off work, and fix what they report:

```
uv sync
uv run python -m tools.check        # the one-command full check: every job below, and more
uv run ruff format --check
uv run ruff check
uv run pyright                      # strict
uv run lint-imports                 # package layers and forbidden imports (SPEC-001 section 1.2)
uv run pytest
uv run python -m tools.spec_check   # docs-as-spec consistency
```

`python -m tools.check` is the one-command full check. GitHub Actions is disabled by owner decision. "CI" in this
repository means that runner, run on a fresh ext4 clone in WSL Ubuntu ([SPEC-001](../spec/SPEC-001-project-layout-and-storage.md) section 1.4).

Before S-M0-01 lands there is no code to run. For documents, check by hand that
every ID you cite exists, every relative link resolves, and no placeholder text
(TODO, TBD, lorem) remains outside an "Open questions" section.

## 12. Git and review

- One slice per branch. Small commits, in Conventional Commits form:
  `<type>(<scope>): <summary>`. Types: `feat`, `fix`, `docs`, `test`, `refactor`,
  `chore`, `ci`, `build`, `perf`. The scope is the slice ID (`S-M0-04`) or an area
  (`spec`, `skills`, `plan`). The IDs a commit serves go in the subject or the body
  (for example `feat(S-M0-04): add run store (REQ-001-07)`).
- Do not rewrite shared history. Do not commit secrets, `.env` files, models,
  datasets or run directories.
- Reviews are files under `reviews/` (see [reviews/README.md](../../reviews/README.md)).
  A finding is closed only as fixed, accepted risk (and added to
  [docs/risks.md](../risks.md)) or rejected with a reason.
- Cost: do not spend money, call a paid API or start a cloud job without an
  explicit instruction and a USD cap in the task. CI never spends money.
