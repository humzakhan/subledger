# Surfaces

Status: planning. This is the architecture view of the three surfaces. SPEC-013
holds the exact contract (command names, flags, tool schemas, routes). Where this
file and SPEC-013 differ, SPEC-013 wins. Command, tool and route names below are
illustrative unless the brief fixes them.

Related: [overview.md](overview.md), [security-privacy.md](security-privacy.md),
[ADR-008](../adr/ADR-008-mcp-server-profiles.md),
[ADR-013](../adr/ADR-013-cli-framework.md),
[ADR-014](../adr/ADR-014-local-api-protocol.md).

## 1. One core, three surfaces

```
 coding agents      developers         MCP hosts           desktop app
      |                 |             (Claude Desktop,      (Tauri 2 shell,
      |                 |              Claude Code)          TypeScript UI)
      v                 v                  v                     v
 +---------+      +-----------+      +------------+      +---------------+
 |   CLI   |      |  Python   |      | MCP server |      |   Local API   |
 | --json  |      |  library  |      | stdio first|      | HTTP + SSE    |
 +----+----+      +-----+-----+      +-----+------+      +-------+-------+
      |                 |                  |                     |
      +-----------------+---------+--------+---------------------+
                                  v
                    +-----------------------------+
                    |  CORE API                   |
                    |  Pydantic in, Pydantic out  |
                    |  error envelope, event      |
                    |  stream, gates              |
                    +-----------------------------+
```

The Python library is the core API itself, importable. The three surfaces are
thin: they translate, they do not decide.

A surface:

- builds a Pydantic request from its own input format;
- calls one core API function;
- renders the typed result as the surface's format (stdout envelope, MCP tool
  result, HTTP JSON body);
- forwards the event stream.

A surface never:

- enforces privacy, budget or approval rules itself (the core does);
- reads files in the protected store;
- adds a capability the core does not have;
- changes a result's meaning.

A parity test asserts that for each core function the CLI, the MCP tool (if the
profile exposes it) and the local API route give equal `data` for equal input.

## 2. The result envelope

Every surface returns the same typed result. On the CLI it is the only thing on
stdout.

```json
{
  "ok": true,
  "data": {},
  "warnings": [],
  "errors": [{"code": "...", "message": "...", "hint": "..."}],
  "run_id": null,
  "job_id": null,
  "cost_usd": "0.000000"
}
```

- Logs and progress go to stderr and to `events.jsonl`, never to stdout.
- `errors[].code` is a stable machine string. `hint` tells an agent what to do
  next. Human text lives in `message`.
- `cost_usd` is a decimal string with exactly six places, built from integer micro-USD
  (for example `"0.012300"`), so no JSON float carries money. SPEC-002 fixes the format.
  See [ADR-004](../adr/ADR-004-money-as-integer-minor-units.md).
- Error codes are UPPER_SNAKE with an `E_` prefix (for example `E_PRIVACY_REFUSED`). The full
  table is in SPEC-002 section 1.3.

### Exit codes (CLI)

| Code | Meaning | Typical `errors[].code` |
|---|---|---|
| 0 | ok | - |
| 1 | internal error (an uncaught exception; the traceback goes to stderr and `events.jsonl`, never the envelope) | `E_INTERNAL` |
| 2 | usage or validation | `E_USAGE`, `E_VALIDATION` |
| 3 | check failed | `E_CHECK_FAILED` |
| 4 | gate failed | `E_GATE_FAILED`, `E_GATE_EVIDENCE_NOT_REAL` |
| 5 | budget exceeded, or would be | `E_BUDGET_EXCEEDED`, `E_BUDGET_WOULD_EXCEED` |
| 6 | needs human review | `E_NEEDS_REVIEW`, `E_APPROVAL_REQUIRED` |
| 7 | backend or transient failure, retryable | `E_BACKEND_UNAVAILABLE`, `E_JOB_TIMEOUT` |
| 8 | privacy policy refused | `E_PRIVACY_REFUSED` |

Exit 1 is not in the brief's table. It was added for uncaught exceptions only
([ADR-013](../adr/ADR-013-cli-framework.md)). SPEC-002 section 1.3 is authoritative for the
codes and their precedence.

The MCP server and the local API map the same error codes to MCP error content
and HTTP statuses. The mapping table is in SPEC-013.

## 3. CLI

Shape: `subledger <noun> <verb> [flags]`. `--json` works on every command.

Behaviours the core guarantees to the CLI:

| Behaviour | Rule |
|---|---|
| Stdout | Only the envelope when `--json` is set. |
| Stderr | Logs and progress. |
| `--dry-run` | Every costly or mutating command returns the plan and the cost estimate and changes nothing. |
| Idempotency | IDs are content-hashed, so re-imports are no-ops. `--idempotency-key` is supported on commands that create runs or jobs. |
| Long work | Returns a `job_id` immediately. `job status`, `job wait`, `job cancel` and `job events` follow it. |
| Self-description | `subledger commands --json` lists every command with its flags and schemas. `subledger schema <type>` prints the JSON Schema for a type. `subledger doctor` checks the install, hardware, backends and project. |
| Interactivity | Commands never prompt when `--json` is set, except promotion and approval, which require a human channel (see below). |

Illustrative nouns (the set is fixed in SPEC-013): `task`, `data`, `run`, `job`,
`model`, `backend`, `preset`, `project`, plus the self-description commands
`commands`, `schema` and `doctor`.

**Human-only actions.** Promoting a model and raising a budget are not
non-interactive `--json` commands. `subledger model promote` opens `/dev/tty` itself
(not stdin), shows the gate summary, the isolation tier and the spec hash, reads a
typed confirmation, and promotes **in the same process**. **No approval token ever
exists**, so none can be passed in a flag or printed in a log. The desktop confirmation
dialog does the same from M4. Without a terminal the command exits 6 with
`E_APPROVAL_REQUIRED`. Promotion is built in M1. The pty bypass is an accepted risk at
tiers T0 and T1 and closed at T2. Design and limits:
[security-privacy.md](security-privacy.md) section 4.

## 4. MCP server

Built in **M0** ([ADR-020](../adr/ADR-020-mcp-server-in-m0.md)). Every operation an agent may call
is one tool. The M0 gate still proves agent use with a test in which a fresh agent completes the
flow from `subledger commands --json` alone.

One server, launched with a profile. The official MCP Python SDK. Stdio
transport first.

| Profile | M0 tools | Added from M1 | For |
|---|---|---|---|
| `research` | `project_init`, `data_carve`, `task_run`, `eval_run`, `commands`, `schema`, `doctor` | `task_plan`, `task_batch`, `eval_report`, `job_*` | An agent developing a model |
| `use` | `predict` | `submit_correction` | An assistant doing daily work with a trained model |

Rules, from [ADR-008](../adr/ADR-008-mcp-server-profiles.md):

- The profile is fixed when the server starts. An agent cannot switch it.
- The server **never** exposes holdout labels, per-row holdout output, promotion,
  approval or budget increases, in any profile.
- **Resources:** JSON Schemas for types and run reports.
- **Document text** is returned in a delimited data field, for example
  `{"document": {"trust": "untrusted", "text": "..."}}`. It is never merged into
  a tool description, a prompt template or a message the host treats as an
  instruction. Tool descriptions are static.
- **Host visibility.** The agent host is usually a cloud assistant, and its
  transcript is a remote log. This applies to the CLI as much as to MCP. For tasks in
  privacy class `local_only`, results that carry client data (row contents, amounts,
  account names) are redacted by default on **both** surfaces, with row text only in a
  delimited untrusted field, unless a human has set `expose_to_host` in protected config.
  See [security-privacy.md](security-privacy.md) section 6.
- From M1, long-running tools return a `job_id` and do not block the host session. M0 has no jobs:
  `task_run` returns when training has finished.

## 5. Local API and desktop

The desktop app (M4) is a Tauri 2 shell with a TypeScript UI. The Python core
runs as a bundled **sidecar** and serves a localhost API. The proposal in
[ADR-014](../adr/ADR-014-local-api-protocol.md) is HTTP with JSON bodies and
server-sent events (SSE).

```
+------------------------+  localhost HTTP + SSE   +------------------------+
| Tauri 2 shell          |  Authorization: Bearer   | Python sidecar         |
| TypeScript UI          |  <per-session token>     | core API + services    |
| (types generated from  |<------------------------>| bound to 127.0.0.1     |
|  the JSON Schema)      |                          | random port            |
+------------------------+                          +------------------------+
        ^ spawns sidecar, passes token over stdin or an inherited descriptor
```

Rules:

- Bind to `127.0.0.1` only, on a random free port chosen at launch.
- A per-session random token, generated by the shell at launch and passed to the
  sidecar without putting it on a command line or in a URL. Every request must
  carry it. The sidecar exits when the shell dies.
- Check `Host` and `Origin` headers to defend against DNS rebinding and a hostile
  web page calling localhost.
- Event stream: SSE of the same typed events as `events.jsonl`, with
  `Last-Event-ID` resume.
- Routes map one-to-one to core functions. The OpenAPI document is generated from
  the Pydantic models.
- Training runtimes are downloaded on first use and checksummed (see
  [RISK-09](../risks.md)).
- Promotion and budget approval are confirmed in the desktop UI by the user. The
  UI sends an approval request that the sidecar validates against the shown plan hash.

## 6. What each surface can do

| Capability | CLI | MCP `use` | MCP `research` | Local API (desktop) |
|---|---|---|---|---|
| Predict with a champion | yes | yes | no | yes |
| Submit a correction | yes | yes | no | yes |
| Plan a task, dry-run | yes | no | yes | yes |
| Run a task (spends budget inside approved plan) | yes | no | yes | yes |
| Read aggregate eval report | yes | no | yes | yes |
| Read per-row dev-split output | yes (privacy class permitting) | no | yes (privacy class permitting) | yes |
| Read holdout labels or per-row holdout output | **no** | **no** | **no** | **no** |
| Approve a plan that spends money | human channel only | no | no | yes, by the user in the UI |
| Promote a model | human channel only | no | no | yes, by the user in the UI |
| Raise a budget | human channel only | no | no | yes, by the user in the UI |
| Manage jobs | yes | no | yes | yes |
| Import and review data | yes | no | no | yes |

"No" for the holdout means no surface at all. The scorer is the only reader.

## 7. Self-description

Agents should not need a manual to use the CLI. Each surface describes itself:

- CLI: `subledger commands --json`, `subledger schema <type>`, `subledger doctor`.
- MCP: tool schemas generated from the same Pydantic models; resources for
  schemas and run reports.
- Local API: an OpenAPI document and a `/schema/<type>` route.

All three come from the same model definitions
([ADR-002](../adr/ADR-002-pydantic-v2-contracts.md)), so they cannot drift apart.

## 8. Versioning

- The envelope, error codes and exit codes are versioned together. A breaking
  change needs a version bump and a changelog entry.
- Schema snapshot tests fail CI on an unversioned change.
- `subledger commands --json` includes the contract version, so an agent can
  check compatibility before use.
