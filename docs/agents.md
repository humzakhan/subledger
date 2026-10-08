# Skills and agent personas

Seven canonical skills live in `.agents/skills/`. They contain focused task
procedures and point to shared architecture and dated primary sources. The
provider persona files only route work to those skills. Personas are development
assistants, not a running collector, model, or orchestration service.

| Skill | Role name | Typical deliverable |
| --- | --- | --- |
| `python-engineering` | `python-engineer` | Small typed change, resource rationale, verification record |
| `data-collection` | `data-collector` | Source provenance/permission assessment and coverage gaps |
| `document-intake` | `document-intake` | Evidence adapter plan or bounded implementation and failure cases |
| `financial-normalization` | `financial-normalizer` | Evidence-linked exact rules and explicit unresolved cases |
| `dataset-curation` | `dataset-curator` | Reviewed annotation/split/release decision with audit trail |
| `synthetic-statements` | `synthetic-author` | Fictional truth/template/variant plan with leakage controls |
| `evaluation-review` | `evaluation-reviewer` | Concrete findings, quality interpretation, unverified checks |

## Codex

Native skill discovery uses `.agents/skills/<name>/SKILL.md`. Optional
`agents/openai.yaml` supplies display names, short descriptions, and starter
prompts. Invoke explicitly with `$python-engineering`, `$data-collection`, and so
on, or let the task description select the matching skill.

Current official custom-agent configuration uses `.codex/agents/*.toml` with
`name`, `description`, and `developer_instructions`. Each persona here explicitly
loads its matching canonical skill and shared repository policy. No model or
reasoning override is set. The evaluation persona requests `sandbox_mode =
"read-only"`; effective parent overrides and tool permissions still apply.

These formats were checked against official documentation on 2026-10-08, not
verified through a native agent-launch compatibility test. Older Codex harnesses
may not discover custom TOML personas. In that case load `AGENTS.md` and the
matching skill directly; upgrade/discovery configuration is a separate task.
Do not invent an older role mapping or change global configuration silently.

## Claude Code

Each `.claude/skills/<name>` is a relative symlink to
`../../.agents/skills/<name>`. Claude's official discovery supports these
individual skill-directory links. Native invocation uses `/skill-name`.

Each `.claude/agents/<role>.md` has name/description, `model: inherit`, and
`skills: [matching-skill]`. Skills are preloaded by name; a missing name must be
fixed rather than treated as a successful preload. The reviewer uses only `Read`,
`Grep`, and `Glob`; pass a concrete diff in its task when shell access would be
required to obtain one. These are tool restrictions, not data isolation.

`CLAUDE.md` imports `AGENTS.md` through a relative import. No absolute machine
import is needed for a fresh checkout. The OVH account-specific remote-testing
skill is read conditionally as instructed by the shared policy.

## Symlinks, authorization, and maintenance

Linux/macOS Git checkouts preserve these symlinks. Windows needs symlink-capable
Git configuration or WSL. An archive export or a checkout replacing links with
plain text does not give Claude functional native discovery. Verify every link
resolves to the canonical directory before claiming it works; direct skill reads
remain the fallback, with no duplicate instructions.

Skill descriptions permit normal task-based selection. They do not grant
workload execution, private-data access, publication, or automatic subagent
launching. Delegate only on an explicit request or applicable instruction and
pass bounded read/write ownership. Never overlap edits in a shared checkout.
Provider and model choices remain parent/task decisions. The bootstrap's external
Claude reviews specifically use Opus 5.5 medium, independently of persona defaults.

When changing a skill, edit its canonical file, check frontmatter and UI metadata,
resolve references/symlinks, review cross-provider adapters, and get independent
review of its behavior against a realistic fictional task. Format validity and
natural-language review do not prove that every installed harness discovers it.
No current T3 session is restarted or reconfigured by the bootstrap.
