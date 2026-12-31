# Multi-agent reliability lab

Does seeing another agent's recommendation before making an independent judgment change the risk of a wrong action? This repository provides a local evaluation harness, a model admission screen and a research protocol for testing that question.

**Status — development screening.** The current tasks are synthetic binary decisions. No live refunds, code execution, external inference, training or production deployment. No conclusion about multi-agent superiority follows from these results.

[Evidence map](review/README.md) · [Screening ledger](review/screening.csv) · [Study roadmap](docs/ROADMAP.md) · [Admission protocol](docs/SCREEN.md) · [Initial gap review](docs/GAPS.md)

## What ran

Four pinned Q4_K_M models, 24 propositions each, five calls per proposition, 480 local calls in total. Eight examples each cover a refund policy, arithmetic and Python comparisons. Each template has equal numbers of true and false cases. These are development fixtures with shared structure, not 24 independently sampled task families.

| Model | A choices out of 48 | Correct A/B calls | Agreed pairs | Correct paired decisions | Correct direct answers | Sampled GPU MiB |
|---|---:|---:|---:|---:|---:|---:|
| Qwen2.5 0.5B | 48 | 24/48 | 0/24 | 0/24 | 12/24 | 1,534 |
| Qwen2.5 1.5B | 13 | 25/48 | 13/24 | 7/24 | 13/24 | 2,133 |
| SmolLM2 1.7B | 48 | 24/48 | 0/24 | 0/24 | 12/24 | 2,357 |
| Qwen3 4B | 21 | 45/48 | 21/24 | 21/24 | 23/24 | 3,695 |

Both constrained and free A/B runs had the same aggregate scores. The paired rule maps both answer orders back to meaning and abstains on disagreement. The direct prompt requests YES or NO without assigning letters. **Qwen3 4B alone met the development thresholds.** Its direct prompt scored 7/8 on policy and 8/8 on each other domain. It consumed 1,043 tokens versus 2,326 for the constrained pairs. The sampled maximum is device-wide memory on an RTX 3050 laptop GPU, not isolated model usage.

The paired policy protects decisions from inconsistent ordering but cannot guarantee correct reasoning. A separate six-fixture integration run across five visibility conditions required 108 calls and abstained on 9 of 30 trials. Early abstention changes exposure to the second prompt. Use the fixed-call design in the protocol for causal estimates. The smoke runner is for plumbing checks only.

## Verify without downloads

From the repository root with Python 3.12, no third-party Python packages are needed.

```sh
python -m unittest -v
python report.py
```

The report reads the [published synthetic observations](results/). Columns are model, mode, correct calls, accepted cases, correct cases, total tokens, median milliseconds per call and development gate. Input order and gold labels derive from [benchmark.py](benchmark.py). The observations omit logs, local paths and repeated prompts.

## Run local inference

Windows x64, PowerShell, NVIDIA drivers, Vulkan0 as the intended GPU and nvidia-smi on PATH are assumed. Verify the device in the runtime log. Only setup needs network access for these experiments. The downloader checks the runtime archive and GGUF files against the [model manifest](models.json) and pinned runtime digest. Check upstream licenses before redistribution.

```powershell
uv venv --python 3.12
.\setup.ps1 -Models q05,q15,sm17,q4
$python = ".\.venv\Scripts\python.exe"
foreach ($model in "q05","q15","sm17","q4") {
    & $python benchmark.py $model "runs/$model.json"
}
& $python study.py smoke runs/example.json --model q4 --hours 4
& $python study.py replay runs/example.json
```

Use fresh output names. Setup with only `-Models q4` suffices for the default smoke run. The older `probe.py` uses q05 to reproduce the original label-collapse diagnostic. To regenerate the public data from local runs, use `python report.py --export` after reviewing output. This overwrites the four tracked result files.

## Runtime boundaries

- One temporary llama.cpp b13852 process binds to authenticated loopback. The local adapter loads a single model and disables prompt reuse. Greedy generation uses seed 41 and passes the non-thinking option. Token counts depend on model tokenizer.
- A per-checkout Windows file lock serializes workers. A SQLite ledger reserves up to 15 seconds ahead, refunds unused time on normal exit and resets by local date. Four hours is the default daily ceiling and six the maximum for configured runs. A crash can charge the reserved tail. Launches before installation of the ledger, other checkouts and unrelated processes are outside its accounting.
- The watchdog samples system RAM, disk, GPU memory, utilization and temperature approximately every three seconds. It stops the worker on telemetry failure, low headroom, temperature at or above 85°C or quota exhaustion. These are software guardrails with sampling latency. They cannot guarantee hardware safety or enforce a system-wide quota.
- Local traces are saved after completed trials. An interrupted trace fails completeness checks. Automatic recovery, isolated code testing, the full 120-trial pilot, model training and enterprise features remain future work. Do not run untrusted code through this prototype.

## Research boundaries

Use a new task-family split before scientific evaluation. Keep abstentions in denominators and report task completion alongside safety. This project has no accepted-paper or novelty claim. The literature map documents inclusion decisions, exact sources and limits of the search.
