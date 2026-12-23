# ADR-024 T2 isolation on Windows (WSL) and macOS (separate users)

- Status: accepted
- Date: 2026-12-23
- Deciders: project owner
- Serves: OUT-04, OUT-05
- Related: ADR-017, ADR-021, ADR-023, SPEC-001, SPEC-007, RISK-02

## Context

ADR-017 defines T2: the scorer and the holdout run under a separate OS user, container
or VM, and the engineer agent runs where the protected store is not readable. This M1
needs it on the owner's Windows machine and Mac. The agent still needs to train and to
ask for a holdout evaluation without reading the holdout.

## Options considered

| Option | For | Against |
|---|---|---|
| A. A second OS user plus a `sudo` guard that runs a fixed list of commands | No service to build; the same on WSL and macOS | Needs a one-time setup with administrator rights |
| B. A scorer daemon with a local socket | Fine-grained | A new service, protocol and failure modes |
| C. A container per role | Strong | GPU access differs per platform; none on macOS for MLX |
| D. The owner runs every holdout step by hand | No mechanism | The agent cannot finish the loop |

## Decision

Take option A.

1. Two OS users: the **store user** owns the protected store, the binding records, the
   installed `subledger` and the project's `data/` and `runs/` directories. The
   **agent user** is a dedicated account that setup creates on both platforms. It runs
   the coding agent, is in none of `admin`, `sudo` and `wheel`, can write `tasks/` and
   read `runs/`, and cannot write the guard's interpreter or anything it imports.
2. The agent user may run only `subledger-guard` as the store user. The guard runs an
   allowlist: the MCP server and the agent-safe commands. It sets `SUBLEDGER_AGENT=1`.
   It never runs `model promote`, a real `data carve` or `data import`. It runs by an
   absolute interpreter path with `-I`, in a cleared environment, with a `sys.path`
   that only the store user or root can write. The `sudo` rule never carries `SETENV`.
3. An input or output path from the agent must resolve inside the project and outside
   the protected store, so the store user cannot be used to read the holdout for the
   agent or to write over a protected or installed file.
4. **Windows:** both users live in one WSL2 distro. Windows interop is off
   (`[interop] enabled = false`, `appendWindowsPath = false`) and Windows drives are
   not mounted (`[automount] enabled = false`), because a mounted drive acts with the
   Windows user's rights. The agent runs inside WSL as the agent user.
5. **macOS:** the store user is a separate account. The agent runs as the agent user.
6. The owner promotes at a terminal as the store user.
7. Each platform has a test, run as the agent user, that fails to read the protected
   store and the installed scorer and fails to promote.
8. A report is stamped `T2` only when the store records an agent user different from
   the process user, that agent is not an administrator and cannot write the
   interpreter path, and, on WSL, there is at run time no `WSLInterop` binfmt_misc
   entry and no Windows drive mount (`drvfs`, or `9p`/`virtiofs` of `drvfs`). The
   read-only GPU driver share at `/usr/lib/wsl/drivers` is not a drive mount. Native
   Windows is never stamped `T2`.

## Consequences

- **`wsl.exe -u root` from Windows bypasses WSL users.** Any process that runs as the
  owner's Windows user can read the distro. The holdout lock therefore does not rely
  on the Windows user. T2 on Windows holds only for an agent confined inside WSL as
  the agent user. An agent that runs on the Windows side is T1 at most.
- The stamp checks the running system, not the settings file, so a distro whose
  interop or drive mounts are still active is reported T1. Another distro in the same
  WSL2 VM may register the interop entry; the report is then T1 too.
- An administrator or root on either platform can read everything. That is accepted.
- The setup is a script the owner runs once. Without it the project stays T1.
