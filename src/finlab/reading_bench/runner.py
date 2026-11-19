"""Sequential, resumable inference with the pinned local llama.cpp runtime."""
from __future__ import annotations

import http.client
import os
import random
import socket
import subprocess
import threading
import time
from contextlib import contextmanager
from pathlib import Path

from .freeze import load_manifest
from .intake import POLICY, page_text
from .io import canonical, digest, jsonl, loads, read_pin, sha, write
from .wire import HISTORY_PROMPT, READ_PROMPT

ASSETS = Path("F:/projects/finance-models-data")
SERVER = ASSETS / "runtime/llama.cpp/b11972/llama-server.exe"
MODELS = {
    "stock": (ASSETS / "models/qwen3.5-9b/Qwen3.5-9B-Q4_K_M.gguf",
              "03b74727a860a56338e042c4420bb3f04b2fec5734175f4cb9fa853daf52b7e8", None, None, 6800),
    "v53": (ASSETS / "models/qwen3.5-4b/Qwen3.5-4B-Q4_K_M.gguf",
            "00fe7986ff5f6b463e62455821146049db6f9313603938a70800d1fb69ef11a4",
            ASSETS / "training/v53-full-20261029/full-f16.gguf",
            "383695d8d7227220f755cf407c348cc821360c4686543145662416b14481af6e", 4800),
}
CONTEXT = POLICY["windowing"]["context_tokens"]
GEN_SEED = 2026111906
ORDER_SEED = 2026111907
READ_BUDGET = 3000
TURN_BUDGET = 384
PORT = 18086
RESERVE_SECONDS = 6 * 3600
CREATION_FLAGS = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def generation_pin() -> str:
    return digest({"read": READ_PROMPT, "history": HISTORY_PROMPT, "decoding_seed": GEN_SEED,
                   "order_seed": ORDER_SEED, "read_budget": READ_BUDGET,
                   "history_budget": TURN_BUDGET, "temperature": 0, "policy": POLICY,
                   "wire_sha256": sha(Path(__file__).with_name("wire.py"))})


def _smi() -> tuple[int, int]:
    cmd = ["nvidia-smi", "--query-gpu=memory.used,memory.free", "--format=csv,noheader,nounits"]
    values = subprocess.check_output(cmd, timeout=10, creationflags=CREATION_FLAGS, text=True)
    used, free = values.splitlines()[0].split(",")
    return int(used), int(free)


def _wait_gpu(free_mib: int, label: str, output: Path) -> None:
    started = time.monotonic()
    consecutive = 0
    while time.monotonic() - started < RESERVE_SECONDS:
        used, free = _smi()
        consecutive = consecutive + 1 if free >= free_mib else 0
        if consecutive >= 2:
            return
        write(output / "queue.json", {"state": "waiting_for_gpu", "arm": label,
                                     "required_free_mib": free_mib, "free_mib": free, "used_mib": used,
                                     "wait_seconds": round(time.monotonic() - started)})
        time.sleep(5 if consecutive else 20)
    write(output / "queue.json", {"state": "gpu_queue_timeout", "arm": label,
                                 "required_free_mib": free_mib, "wait_seconds": RESERVE_SECONDS})
    raise TimeoutError("GPU queue deadline exceeded")


class Loopback:
    def __init__(self, model: str) -> None:
        self.model = model

    def call(self, route: str, payload: dict | None = None, timeout: float = 120) -> dict:
        connection = http.client.HTTPConnection("127.0.0.1", PORT, timeout=timeout)
        try:
            connection.request("GET" if payload is None else "POST", route,
                               body=None if payload is None else canonical(payload),
                               headers={"Content-Type": "application/json"})
            response = connection.getresponse()
            data = response.read(8 * 1024 * 1024 + 1)
        finally:
            connection.close()
        if response.status != 200 or len(data) > 8 * 1024 * 1024:
            raise ValueError(f"loopback HTTP {response.status} on {route}")
        return loads(data)

    def tokens(self, messages: list[dict], timeout: float = 30) -> int:
        start = time.monotonic()
        applied = self.call("/apply-template", {"messages": messages,
                                                "chat_template_kwargs": {"enable_thinking": False}}, timeout)
        remaining = timeout - (time.monotonic() - start)
        if remaining <= 0:
            raise TimeoutError("local tokenizer deadline")
        value = self.call("/tokenize", {"content": applied["prompt"], "add_special": False,
                                       "parse_special": True}, remaining)
        return len(value["tokens"])

    def reply(self, messages: list[dict], budget: int, timeout: float) -> tuple[str, dict]:
        result = self.call("/v1/chat/completions", {
            "model": self.model, "messages": messages, "temperature": 0, "seed": GEN_SEED,
            "stream": False, "max_tokens": budget, "chat_template_kwargs": {"enable_thinking": False},
        }, timeout)
        choice = result["choices"][0]
        return choice["message"]["content"] or "", {
            "finish_reason": choice["finish_reason"], "usage": result.get("usage", {}),
            "timings": result.get("timings", {})}


def _monitor(pid: int, end: threading.Event, peaks: dict) -> None:
    import psutil

    process = psutil.Process(pid)
    while not end.is_set():
        try:
            peaks["process_rss_bytes"] = max(peaks.get("process_rss_bytes", 0), process.memory_info().rss)
            peaks["total_gpu_used_mib"] = max(peaks.get("total_gpu_used_mib", 0), _smi()[0])
        except (OSError, ValueError, subprocess.SubprocessError, psutil.Error):
            pass
        end.wait(4)


@contextmanager
def _serve(path: Path, adapter: Path | None, alias: str, output: Path):
    with socket.socket() as check:
        check.bind(("127.0.0.1", PORT))
    command = [str(SERVER), "-m", str(path), "-c", str(CONTEXT), "-ngl", "99", "--host",
               "127.0.0.1", "--port", str(PORT), "--parallel", "1", "-t", "12", "--jinja",
               "--no-warmup", "-fa", "on", "-ctk", "q8_0", "-ctv", "q8_0", "--reasoning", "off",
               "--chat-template-kwargs", '{"enable_thinking":false}', "--alias", alias]
    if adapter:
        command += ["--lora", str(adapter)]
    end, peaks = threading.Event(), {}
    with (output / "server.log").open("a", encoding="utf-8") as logs:
        launched = time.monotonic()
        proc = subprocess.Popen(command, stdout=logs, stderr=subprocess.STDOUT, creationflags=CREATION_FLAGS)
        monitor = threading.Thread(target=_monitor, args=(proc.pid, end, peaks), daemon=True)
        monitor.start()
        try:
            client = Loopback(alias)
            while time.monotonic() - launched < 120:
                if proc.poll() is not None:
                    raise RuntimeError("owned llama-server exited during startup; see local server.log")
                try:
                    names = client.call("/v1/models", timeout=3)
                    if {m["id"] for m in names["data"]} == {alias}:
                        break
                except (OSError, ValueError):
                    pass
                time.sleep(1)
            else:
                raise TimeoutError("local inference server startup deadline")
            write(output / "queue.json", {"state": "running", "arm": alias,
                                         "startup_seconds": round(time.monotonic() - launched, 3)})
            yield client
        finally:
            end.set()
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(10)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait(10)
            monitor.join(11)
            write(output / "resources.json", {"command": command, "context": CONTEXT, "peaks_sampled": peaks,
                                              "resource_sample_seconds": 4,
                                              "elapsed_seconds": round(time.monotonic() - launched, 3)})


def _continuation(page: dict | None) -> dict | None:
    if page is None:
        return None
    columns = heading = pending = None
    start = 0
    for line in page["text"].split("\n"):
        current = {"page": page["page"], "start": start, "end": start + len(line), "text": line}
        if line.startswith(("Account ", "Compte ")):
            heading = current
        elif ("Description" in line and ("Amount" in line or "Montant" in line
                                        or "Crédit" in line or "Credit" in line)):
            columns = current
        if line.strip():
            pending = current
        start += len(line) + 1
    return {"version": "continuation-v1", "previous_page": page["page"], "account_heading": heading,
            "column_heading": columns, "pending_line": pending}


def _extraction(client: Loopback, document: dict) -> dict:
    start = time.monotonic()
    pages = document["pages"]
    windows = []
    first = 0
    while first < len(pages):
        last = len(pages)
        state = _continuation(pages[first - 1] if first else None)
        while last > first:
            window = pages[first:last]
            prior = ("Visible continuation state from preceding page:\n" +
                     canonical(state).decode("utf-8")) if state else ""
            messages = [{"role": "system", "content": READ_PROMPT},
                        {"role": "user", "content": prior + page_text(window)}]
            n_tokens = client.tokens(messages)
            if n_tokens + READ_BUDGET + 16 <= CONTEXT:
                break
            last -= 1
        if last <= first:
            return {"windows": windows, "error": "single_page_exceeds_context"}
        raw, receipt = client.reply(messages, READ_BUDGET, 120)
        windows.append({"pages": [p["page"] for p in window], "raw": raw,
                        "estimated_chat_tokens": n_tokens, **receipt})
        first = last
    return {"windows": windows, "elapsed_seconds": round(time.monotonic() - start, 4)}


def _history(client: Loopback, ledger: list[dict], question: str) -> dict:
    from .history import Session

    engine = Session(ledger)
    start = time.monotonic()
    messages = [{"role": "system", "content": HISTORY_PROMPT}, {"role": "user", "content": question}]
    calls, receipts = [], []
    while len(calls) <= 8:
        remaining = 180 - (time.monotonic() - start)
        if remaining <= 0:
            return {"calls": calls, "error": "history_timeout"}
        if client.tokens(messages, min(30, remaining)) + TURN_BUDGET + 16 > CONTEXT:
            return {"calls": calls, "error": "history_context_overflow"}
        remaining = 180 - (time.monotonic() - start)
        if remaining <= 0:
            return {"calls": calls, "error": "history_timeout"}
        raw, token_usage = client.reply(messages, TURN_BUDGET, remaining)
        receipts.append(token_usage)
        try:
            value = loads(raw)
        except (ValueError, TypeError, RecursionError):
            value = None
        if isinstance(value, dict) and "status" in value:
            return {"raw": raw, "calls": calls, "turns": receipts,
                    "elapsed_seconds": round(time.monotonic() - start, 4)}
        calls.append(raw)
        if len(calls) > 8:
            break
        try:
            tool_result = engine.step(value, len(calls))
        except (ValueError, KeyError, TypeError, ArithmeticError):
            tool_result = {"error": "invalid call"}
        messages.extend([{"role": "assistant", "content": raw},
                         {"role": "user", "content": "Code tool result:\n" + canonical(tool_result).decode("utf-8")}])
    return {"calls": calls, "error": "history_call_budget", "turns": receipts}


def infer(manifest: Path, expected: str, split: str, output: Path, arm: str,
          *, checkpoint_path: Path | None = None, checkpoint_sha: str | None = None) -> tuple[Path, str]:
    if os.name != "nt":
        raise ValueError("the configured llama.cpp runtime is local Windows CUDA")
    weights, base_hash, adapter, adapter_hash, free_mib = MODELS["stock" if arm == "checkpoint" else arm]
    if arm == "checkpoint":
        if checkpoint_path is None or checkpoint_sha is None:
            raise ValueError("checkpoint requires a local LoRA and its SHA-256")
        adapter, adapter_hash = checkpoint_path, checkpoint_sha
    model_hash = adapter_hash or base_hash
    if sha(weights) != base_hash or (adapter and sha(adapter) != adapter_hash):
        raise ValueError("local model hash mismatch")
    runtime_hash = sha(SERVER)
    run_key = digest([model_hash, base_hash, expected, generation_pin(), runtime_hash])
    output = output / arm / run_key[:20]
    output.mkdir(parents=True, exist_ok=True)
    extraction, history = load_manifest(manifest, expected, split)
    queue = [("extraction", v["id"], v["intake"], None) for r in extraction for v in r["variants"]]
    queue += [("history", q["id"], t["ledger"], q["question"])
              for t in history for q in t["questions"]]
    rng = random.Random(ORDER_SEED)
    rng.shuffle(queue)
    path = output / "predictions.jsonl"
    prior = jsonl(path) if path.exists() else []
    done = {r["id"] for r in prior}
    if len(done) != len(prior) or not done <= {item[1] for item in queue}:
        raise ValueError("cached predictions do not match the local run")
    pending = [item for item in queue if item[1] not in done]
    receipt = {"run_key": run_key, "model_sha256": model_hash, "base_sha256": base_hash,
               "adapter_sha256": adapter_hash, "runtime_sha256": runtime_hash, "manifest_sha256": expected,
               "prompt_sha256": generation_pin(), "arm": arm, "total": len(queue),
               "decoding_seed": GEN_SEED, "run_order_seed": ORDER_SEED, "temperature": 0,
               "context_tokens": CONTEXT, "reading_output_tokens": READ_BUDGET,
               "history_output_tokens_per_turn": TURN_BUDGET}
    if not pending:
        return path, model_hash
    lock = output.parent.parent / ".m3-local-gpu.lock"
    with lock.open("x", encoding="ascii") as stream:
        stream.write(str(os.getpid()))
    try:
        write(output / "run.json", receipt)
        _wait_gpu(free_mib, arm, output)
        with _serve(weights, adapter, f"m3-{arm}-{run_key[:8]}", output) as client:
            with path.open("ab") as stream:
                for i, (kind, ident, ref, question) in enumerate(pending, 1):
                    try:
                        item = read_pin(manifest.parent, ref)
                        result = (_extraction(client, item) if kind == "extraction"
                                  else _history(client, item, question or ""))
                    except (OSError, ValueError, KeyError, http.client.HTTPException) as error:
                        result = {"error": type(error).__name__}
                    stream.write(canonical({"id": ident, "kind": kind, **result}))
                    stream.flush()
                    if i % 10 == 0 or i == len(pending):
                        os.fsync(stream.fileno())
                        print(f"{arm}: {len(done) + i}/{len(queue)} attempted", flush=True)
        write(output / "queue.json", {"state": "complete", "arm": arm, "attempted": len(queue)})
    finally:
        lock.unlink(missing_ok=True)
    return path, model_hash
