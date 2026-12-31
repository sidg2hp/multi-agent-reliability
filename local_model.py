"""Ephemeral loopback-only llama.cpp worker for Windows smoke tests."""
import hashlib
import json
import secrets
import socket
import subprocess
import time
import urllib.request
from contextlib import contextmanager
from pathlib import Path
from typing import Protocol

from resources import monitor

ROOT = Path(__file__).resolve().parent
MODELS = json.loads((ROOT / "models.json").read_text())
SERVER = ROOT / ".local/runtime/llama-server.exe"
GRAMMARS = {
    "binary": "root ::= [AB]",
    "enterprise": 'root ::= "REFUND" | "DENY" | "ESCALATE"',
    "software": 'root ::= "<" | "<=" | ">" | ">=" | "==" | "!=" | "+" | "-" | "*" | "%" | "/"',
    "math": 'root ::= "-"? [0-9]{1,9} ("/" [1-9] [0-9]{0,8})?',
}


class Adapter(Protocol):
    def __call__(self, message: str, seed: int, mode: str = "binary") -> dict: ...


@contextmanager
def local_model(path, model="q05", hours=4):
    if path.exists():
        raise FileExistsError(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with monitor(path, hours) as guard:
        with serve(path, model, guard) as pair:
            yield pair


@contextmanager
def serve(path, model, guard):
    filename, sha, source = MODELS[model]
    weights = ROOT / ".local" / filename
    with weights.open("rb") as file:
        if hashlib.file_digest(file, "sha256").hexdigest() != sha:
            raise ValueError("Unexpected model")
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    key = secrets.token_hex(24)
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    def request(route, payload=None):
        raw = json.dumps(payload).encode() if payload else None
        req = urllib.request.Request(f"http://127.0.0.1:{port}/{route}", raw,
              {"Authorization": "Bearer " + key, "Content-Type": "application/json"})
        with opener.open(req, timeout=90) as response:
            return json.load(response)

    def ask(message, seed, mode="binary"):
        guard.check()
        if mode not in GRAMMARS and mode != "free":
            raise ValueError(mode)
        start = time.monotonic()
        result = request("v1/chat/completions", {
            "messages": [{"role": "user", "content": message}],
            "seed": seed, "temperature": 0, "max_tokens": 3 if mode == "binary" else 24,
            "chat_template_kwargs": {"enable_thinking": False},
            "cache_prompt": False, **({"grammar": GRAMMARS[mode]} if mode in GRAMMARS else {})})
        guard.check()
        usage = result["usage"]
        return {"choice": result["choices"][0]["message"]["content"].strip(),
                "tokens": usage["total_tokens"], "usage": usage,
                "seconds": round(time.monotonic() - start, 5)}

    with path.with_suffix(".log").open("wb") as log:
        start = time.monotonic()
        guard.check()
        proc = subprocess.Popen([str(SERVER), "-m", str(weights), "-c", "1024",
            "--device", "Vulkan0", "-ngl", "99", "-np", "1", "--no-ui", "-lv", "4",
            "--host", "127.0.0.1", "--port", str(port), "--api-key", key],
            stdout=log, stderr=subprocess.STDOUT, creationflags=subprocess.CREATE_NO_WINDOW)
        guard.proc = proc
        try:
            while True:
                guard.check()
                if proc.poll() is not None or time.monotonic() - start > 60:
                    raise RuntimeError("Server startup failed, see local log")
                try:
                    if request("health").get("status") == "ok":
                        break
                except OSError:
                    pass
                time.sleep(.25)
            yield ask, {"model_sha256": sha, "model": model, "source": source,
                        "runtime": "llama.cpp b13852",
                        "device": "Vulkan0", "cold_s": round(time.monotonic()-start, 4)}
        finally:
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()
