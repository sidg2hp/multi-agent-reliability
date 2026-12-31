"""Export public synthetic screen data without process logs or private paths."""
import json
import sys
from pathlib import Path
from benchmark import summarize
from local_model import MODELS

PUBLIC = Path("results")
SCREEN_MODELS = ("q05","q15","sm17","q4")


def export():
    PUBLIC.mkdir(exist_ok=True)
    for name in SCREEN_MODELS:
        data = json.loads(Path(f"runs/{name}.json").read_text())
        if data["backend"]["model_sha256"] != MODELS[name][1]:
            raise ValueError(name)
        samples = [json.loads(l) for l in
                   Path(f"runs/{name}.telemetry.jsonl").read_text().splitlines()]
        data["device_peak_mib"] = max(x["vram_used_mib"] for x in samples)
        data["device_peak_c"] = max(x["temp_c"] for x in samples)
        for row in data["rows"]:
            del row["usage"], row["prompt"]
        target = PUBLIC / (name+".json")
        target.write_text(json.dumps(data,sort_keys=True,indent=2)+"\n")


def report():
    for name in SCREEN_MODELS:
        data = json.loads((PUBLIC/(name+".json")).read_text())
        if data["backend"]["model_sha256"] != MODELS[name][1]:
            raise ValueError(name)
        for mode, row in summarize(data).items():
            ok = row["accepted"] >= 20 and row["correct"] >= 18 and min(row["by_domain"].values()) >= 5
            print(name,mode,row["correct_calls"],row["accepted"],row["correct"],
                  row["tokens"],row["median_ms"],"pass" if ok else "fail")


if __name__ == "__main__":
    if sys.argv[1:] == ["--export"]:
        export()
    report()
