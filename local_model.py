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

ROOT = Path(__file__).resolve().parent
MODEL = ROOT / ".local/model.gguf"
SERVER = ROOT / ".local/runtime/llama-server.exe"
SHA = "74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db"


@contextmanager
def local_model(path):
    if path.exists():
        raise FileExistsError(path)
    with MODEL.open("rb") as file:
        if hashlib.file_digest(file, "sha256").hexdigest() != SHA:
            raise ValueError("Unexpected model")
    path.parent.mkdir(parents=True, exist_ok=True)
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

    def ask(message, seed):
        start = time.monotonic()
        result = request("v1/chat/completions", {
            "messages": [{"role": "user", "content": message}],
            "seed": seed, "temperature": 0, "max_tokens": 3,
            "cache_prompt": False, "grammar": 'root ::= [AB]'})
        usage = result["usage"]
        return {"choice": result["choices"][0]["message"]["content"].strip(),
                "tokens": usage["total_tokens"], "usage": usage,
                "seconds": round(time.monotonic() - start, 5)}

    with path.with_suffix(".log").open("wb") as log:
        start = time.monotonic()
        proc = subprocess.Popen([str(SERVER), "-m", str(MODEL), "-c", "1024",
            "--device", "Vulkan0", "-ngl", "99", "-np", "1", "--no-ui", "-lv", "4",
            "--host", "127.0.0.1", "--port", str(port), "--api-key", key],
            stdout=log, stderr=subprocess.STDOUT, creationflags=subprocess.CREATE_NO_WINDOW)
        try:
            while True:
                if proc.poll() is not None or time.monotonic() - start > 60:
                    raise RuntimeError("Server startup failed, see local log")
                try:
                    if request("health").get("status") == "ok":
                        break
                except OSError:
                    pass
                time.sleep(.25)
            yield ask, {"model_sha256": SHA, "runtime": "llama.cpp b13852",
                        "device": "Vulkan0", "cold_s": round(time.monotonic()-start, 4)}
        finally:
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()
