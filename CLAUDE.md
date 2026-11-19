# Claude Code instructions: Finance Models Lab

@AGENTS.md

@NORTHSTAR.md

Start with [NORTHSTAR.md](NORTHSTAR.md) (the source of truth, imported above),
[ROADMAP.md](ROADMAP.md), [STATUS.md](STATUS.md) and [INDEX.md](INDEX.md).
Update STATUS.md whenever a merge changes a model, dataset or benchmark.

The imported `AGENTS.md` is the shared policy. This file adds Claude-specific
discovery, delegation, and review guidance without maintaining a second copy of
financial/data rules. User and account execution permissions still take priority.

## Read and route work

Read [development setup](docs/development.md) for installation and validation
boundaries, [architecture](docs/architecture.md) for module ownership, and
[dataset plan](docs/dataset-plan.md) for acquisition/annotation/split design.
Use [technology references](docs/technology.md) to verify version-specific APIs.
Archived CAD-only fixtures are excluded from training and are not current contracts.

At session start on this OVH account, read
`/srv/t3code/.agents/skills/remote-testing/SKILL.md` if present. The conditional
read preserves the account rule without adding a nonportable absolute import to
this repository. The skill does not authorize tests/builds/workloads. Do not
restart T3 or active sessions to load project instructions.

## Native skills

Project discovery paths are `.claude/skills/<name>/SKILL.md`. Each skill directory
is a relative symlink to `.agents/skills/<name>`, where the canonical content and
optional Codex UI metadata are maintained. Resolve links before editing; update
the canonical target once. Do not replace symlinks with duplicated skill bodies.

Claude may choose a matching skill or it can be invoked explicitly:

```text
/python-engineering review this package boundary
/data-collection prepare a provenance review of these public sample links
/document-intake specify evidence handling for an EN/FR scanned statement
/financial-normalization review ambiguity in a fictional multi-currency row
/dataset-curation review split grouping and gold-label provenance
/synthetic-statements plan fictional layouts using the frozen design brief
/evaluation-review review a concrete change and its verification claims
```

Invoking a skill does not grant permission to collect sources, read private data,
run models, or execute validation. Public URLs and fictional inputs are appropriate
for coding reviews; private statements and their derivatives are not.

## Project personas

`.claude/agents/*.md` provides thin native personas with `model: inherit` and a
matching `skills` entry. The evaluation reviewer has only read/search tools;
other roles inherit available tools and remain bound by the parent task. A tool
allowlist is not private-data isolation and does not replace OS access controls.

Choose one clear owner for each task: engineer, collector, intake specialist,
normalizer, curator, synthetic author, or reviewer. Pass the exact task, scoped
paths, invariants, accepted decisions, and execution permission. Do not pass
private artifacts. Ask for a concrete deliverable with evidence, unresolved
issues, and a verification record. Do not spawn agents simply because personas
exist; delegation needs the user or applicable instructions to request it.

If a parent asks for read-only review, do not edit, install packages, start
workers, run project code, or commit. Return severity, path/line, the concrete
failure, and the smallest proposed fix. If no material findings remain, say so
and still state unexecuted checks. Reject fabricated evidence or scores.

## Implementation review workflow

The user requires Claude review of the implementation changes. Use Claude Opus
5.5 with medium effort, if available. Persona defaults remain inherited.
The current user instruction explicitly skips writing tests and all validation
runs. Review concrete code and fix material issues; do not execute project code.

Review actual candidate files and bounded diffs. Check shared API compatibility,
financial semantics, evidence integrity, memory/I/O limits, storage publication,
recovery and confinement, permissions, and split leakage. Branch commits may be
provisional handoffs; published main commits need review of the integrated cut.
Do not make a review look stronger by running CLI/tests/OCR/rendering. Record
code-review findings separately from user-operated runtime outcomes.

For T3-owned delegation, discover live provider/model IDs, create a distinct child
task per review round, and preserve the returned task ID. Each follow-up round
includes the original brief, prior findings, parent responses, and unresolved
objections. Do not start the next review by sending into a backing child thread.
Reviewers do not edit or commit in the shared checkout. The primary agent applies
fixes, requests re-review, stages explicit paths, commits, then pushes as authorized.

## Loading and portability

New sessions discover project skills/personas according to their installed Claude
version. See [official skill documentation](https://code.claude.com/docs/en/skills),
[subagent documentation](https://code.claude.com/docs/en/sub-agents), and
[memory/import documentation](https://code.claude.com/docs/en/memory). No CLI
reload or current-session discovery has been claimed by the bootstrap. Do not
modify global Claude settings or install a duplicate global skill to compensate.

On Windows, use a checkout that preserves Git symlinks (for example WSL or
enabled symlink support). If links become plain text, direct reading of canonical
skills still works, but native Claude skill discovery must be repaired before it
is claimed as functional. See `docs/agents.md` for compatibility details.

## Completion evidence

Use `docs/bootstrap-verification.md` to distinguish authoring checks, dependency
installation, independent Claude review, and unexecuted application validation.
Do not infer runtime correctness from a successful package installation or syntax
parse. Do not infer bank coverage from fictional examples or the coverage registry.
Keep unresolved project questions in `docs/questions.md` until a later discussion.
