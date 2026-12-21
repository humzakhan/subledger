# ADR-014 Local API protocol

- Status: accepted (applies from M4; nothing is built before then)
- Date: 2026-12-21
- Deciders: project owner and coordinator (`plans/planning-brief.md` section 14, D5). Recommended by the planning run, accepted 2026-12-21 **for M4**.
- Serves: OUT-05, OUT-07
- Related: ADR-002, ADR-009, ADR-015, SPEC-013, SPEC-014

## Context

The desktop app (M4) is a Tauri 2 shell with a TypeScript UI that talks to the
Python core running as a sidecar on localhost. The protocol must:

1. Map one to one onto core API functions, with the same envelope.
2. Stream typed events (progress, metric, cost, log, state) for long jobs, and
   survive a dropped connection without losing events.
3. Generate TypeScript types and a client from the Pydantic models (ADR-002).
4. Be safe on a shared machine: bind to localhost, require a per-session token,
   resist a web page calling localhost (DNS rebinding, cross-origin requests).
5. Be debuggable with ordinary tools (curl, browser dev tools).
6. Be simple. No platform before proof (RISK-06).

The desktop UI is one client. Other local tools might use the API later.

## Options considered

| Option | For | Against |
|---|---|---|
| A. **HTTP with JSON bodies plus Server-Sent Events** for event streams, served by an ASGI app | Plain and well understood. OpenAPI generated from Pydantic gives the TS client. SSE gives one-way event streams with built-in `Last-Event-ID` resume, which fits an append-only `events.jsonl`. Easy to test and to debug. Works with the Tauri web view with no extra libraries | One-way streams only (fine, since commands are separate requests). Needs care for token and origin checks. Long polling for old clients not needed |
| B. **JSON-RPC 2.0 over a WebSocket** (or over stdio) | One bidirectional channel, matches MCP's style. Natural for request and notification mix | Tooling is weaker (no OpenAPI, so hand-built or generated clients). Reconnect and resume have to be built. Harder to curl. WebSocket auth and origin handling is more subtle |
| C. **gRPC** | Typed streaming, codegen | Heavy for a Tauri web view (needs a proxy), poor fit with Pydantic and JSON-first design |
| D. **Tauri IPC commands to Rust that shell out to the CLI** | No network port | Puts a Rust layer between UI and core. Duplicates the contract. Event streaming awkward. Does not help other local clients |
| E. **Unix domain socket or named pipe** with HTTP on top | No TCP port. File permissions give access control | Windows named pipes complicate it (M5). Web views and ordinary tools handle it poorly |

## Decision

Use **HTTP/1.1 with JSON bodies and SSE**, served by an ASGI application (the
framework, FastAPI or plain Starlette, is chosen in SPEC-013), bound to
`127.0.0.1` on a random port.

- **Routes mirror core functions.** One route per function, request and response
  are the Pydantic models, and the response body is the standard envelope. The
  route names follow the CLI nouns and verbs (exact table in SPEC-013).
- **Events:** `GET .../jobs/{job_id}/events` returns `text/event-stream`. Each
  event has an ID taken from its line position in `events.jsonl`, so a client
  resumes with `Last-Event-ID` and gets exactly the events it missed.
- **Security:** `Authorization: Bearer <session token>` on every request. The token
  is random per launch and passed from the shell to the sidecar over stdin or an
  inherited descriptor, never on a command line or in a URL. The server rejects
  requests whose `Host` or `Origin` is not the expected local value and sets no
  permissive CORS headers. The sidecar exits when the shell exits.
- **Contract:** an OpenAPI document is generated from the models. The TS client
  and types are generated from it in the desktop build.
- **Version:** the path prefix carries the contract version (`/v1/`).

## Consequences

- The same envelope, error codes and event types serve CLI, MCP, API and UI.
- Event delivery is durable because `events.jsonl` is the source and SSE is a view
  of it. A UI that was closed while a job ran catches up when it reopens.
- The API is local only. A remote or multi-user API would need new authentication
  and its own ADR.
- Tests: a contract test asserts every core function has a route and every route
  maps to a core function. A security test asserts missing token, wrong token,
  bad `Origin` and bad `Host` all fail.
- If bidirectional streaming turns out to be needed (for example live
  collaboration while reviewing), add a WebSocket route for that one feature. Do
  not replace the base protocol.

## Open questions

- FastAPI or Starlette (and uvicorn settings). Owner: SPEC-013 author, due before
  M4 planning.
- Whether to also expose the API on a Unix domain socket for non-browser local
  clients. Owner: SPEC-013 author, due M4.
