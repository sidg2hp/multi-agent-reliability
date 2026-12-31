"""One local worker at a time. Reserve seconds before work, refund unused time."""
import ctypes
import json
import shutil
import sqlite3
import subprocess
import threading
import time
from contextlib import contextmanager
from datetime import datetime, timedelta
from pathlib import Path

STATE = Path(__file__).resolve().parent / ".local"


def sample():
    memory = (ctypes.c_ulonglong * 8)()
    memory[0] = 64
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(memory)):
        raise OSError("No RAM counters")
    result = subprocess.check_output(["nvidia-smi", "-i", "0",
        "--query-gpu=memory.free,memory.used,temperature.gpu,utilization.gpu",
        "--format=csv,noheader,nounits"], text=True, timeout=6,
        creationflags=subprocess.CREATE_NO_WINDOW)
    free, used, temp, util = map(int, result.strip().split(","))
    return dict(at=time.time(), ram_free_mib=memory[2] // 2**20, vram_free_mib=free,
                vram_used_mib=used, temp_c=temp, gpu_pct=util,
                disk_free_mib=shutil.disk_usage(STATE).free // 2**20)


def validate(s):
    for key, floor in (("ram_free_mib", 512), ("disk_free_mib", 4096),
                       ("vram_free_mib", 192)):
        if s[key] < floor:
            raise RuntimeError("Low headroom: " + key)
    if s["temp_c"] >= 85:
        raise RuntimeError("Local thermal guard triggered")


def reserve(db, now, hours, chunk=15):
    if not 0 < hours <= 6:
        raise ValueError("Hours must be positive and at most six")
    day = now.date().isoformat()
    midnight = datetime.combine(now.date() + timedelta(days=1), datetime.min.time())
    db.execute("CREATE TABLE IF NOT EXISTS usage(day TEXT PRIMARY KEY, seconds REAL NOT NULL)")
    with db:
        db.execute("INSERT OR IGNORE INTO usage VALUES (?, 0)", (day,))
        used = db.execute("SELECT seconds FROM usage WHERE day=?", (day,)).fetchone()[0]
        amount = min(chunk, (midnight-now).total_seconds(), hours*3600-used)
        if amount <= 0:
            raise RuntimeError("Daily local compute limit reached")
        db.execute("UPDATE usage SET seconds=seconds+? WHERE day=?", (amount, day))
    return day, amount


class Guard:
    def __init__(self, hours, path):
        self.hours, self.path = hours, path
        self.stop = threading.Event()
        self.proc = self.error = None

    def check(self):
        if self.error:
            raise RuntimeError(str(self.error)) from self.error

    def watch(self, ready):
        db = None
        try:
            db = sqlite3.connect(STATE / "compute.sqlite")
            with self.path.open("a", encoding="utf-8") as log:
                next_sample = 0
                while not self.stop.is_set():
                    day, amount = reserve(db, datetime.now(), self.hours)
                    start = time.monotonic()
                    while not self.stop.is_set() and time.monotonic()-start < amount:
                        if time.monotonic() >= next_sample:
                            reading = sample()
                            print(json.dumps(reading), file=log, flush=True)
                            validate(reading)
                            next_sample = time.monotonic()+3
                            ready.set()
                        self.stop.wait(min(.25, max(0, amount-time.monotonic()+start)))
                    if self.stop.is_set():
                        unused = max(0, amount-(time.monotonic()-start))
                        with db:
                            db.execute("UPDATE usage SET seconds=seconds-? WHERE day=?", (unused,day))
        except Exception as exc:
            self.error = exc
            if self.proc and self.proc.poll() is None:
                self.proc.terminate()
        finally:
            ready.set()
            if db is not None:
                db.close()


@contextmanager
def monitor(path, hours=4):
    import msvcrt
    STATE.mkdir(exist_ok=True)
    with (STATE / "worker.lock").open("a+b") as lock:
        lock.seek(0)
        msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        guard = Guard(hours, path.with_suffix(".telemetry.jsonl"))
        ready = threading.Event()
        worker = threading.Thread(target=guard.watch, args=(ready,), daemon=True)
        worker.start()
        try:
            if not ready.wait(12):
                raise RuntimeError("Resource monitor unavailable")
            guard.check()
            yield guard
            guard.check()
        finally:
            guard.stop.set()
            worker.join()
