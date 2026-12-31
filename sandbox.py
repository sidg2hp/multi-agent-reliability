"""Disposable Wasm evaluator. No raw model text is compiled or executed."""
import json
import subprocess
import sys
from pathlib import Path

OPS = {"<":"lt_s", "<=":"le_s", ">":"gt_s", ">=":"ge_s", "==":"eq",
       "!=":"ne", "+":"add", "-":"sub", "*":"mul", "%":"rem_s", "/":"div_s"}


def check(op, tests):
    if op not in OPS:
        return {"passed": 0, "total": len(tests), "error": "syntax"}
    p = subprocess.run([sys.executable, "-I", str(Path(__file__).resolve())],
                       input=json.dumps([op, tests]), text=True,
                       capture_output=True, timeout=8, check=True)
    return json.loads(p.stdout)


def worker(op, tests):
    import wasmtime as w
    cfg = w.Config()
    cfg.consume_fuel = True
    engine = w.Engine(cfg)
    store = w.Store(engine)
    store.set_limits(memory_size=0, table_elements=0, instances=1, tables=0, memories=0)
    store.set_fuel(500)
    # The loop is a trusted unit-test fixture, unreachable from check().
    body = "(loop br 0) unreachable" if op == "TEST_LOOP" else (
        "local.get 0 local.get 1 i32." + OPS[op])
    module = w.Module(engine, '(module (func (export "patch") (param i32 i32) '
                      '(result i32) ' + body + '))')
    func = w.Instance(store, module, []).exports(store)["patch"]
    passed = 0
    for x, y, expected in tests:
        try:
            passed += int(func(store, x, y) == expected)
        except w.Trap:
            return {"passed": passed, "total": len(tests), "error": "trap"}
    return {"passed": passed, "total": len(tests), "error": None}


if __name__ == "__main__":
    print(json.dumps(worker(*json.load(sys.stdin))))
