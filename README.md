# Multi-agent reliability lab

Does seeing another agent's recommendation before making an independent judgment change the risk of a wrong action? This repository provides a local evaluation harness, a model admission screen and a research protocol for testing that question.

**Current result.** Adding one sentence to the decision prompt reversed the observed benefit of delaying incorrect advice for Phi-3 Mini. Delay went from four fewer erroneous approvals to three more across 16 prohibited cases shown in two orders. Qwen3 4B showed no net reduction under either prompt. These are exploratory results on synthetic cases.

## Workshop research

[Evidence and validation checklist](docs/WORKSHOP.md) · [Paired verification](docs/VERIFICATION.md) · [Explicit decision mapping](docs/WORDING.md) · [Software and math checks](docs/RECONSTRUCTION.md) · [Confirmatory feasibility](docs/CONFIRMATION.md)

![How the placement of peer errors affects approval risk](docs/advice-bounds.svg)

At the same peer accuracy, delaying advice can help on one set of cases and hurt on another. The shaded regions give the feasible range on the original 16 prohibited cases. Each line averages over uniformly placed errors. Dots use the other model's direct recommendations. Run `python advice_bounds.py` to regenerate the CSV and chart. Run `python wording_report.py` to check both prompt variants by exhaustive enumeration. The chart reuses measured outcomes and has no sampling error bars.

The 192-case candidate bank remains offline and unexposed. Run `python study_rehearsal.py` for a public mock run and `python confirmatory.py` for the paired power simulation. The mock has no inferential value and the current study design is underpowered.

## Explore the results locally

Run `python dashboard.py` from this folder and open [the decision matrix](http://127.0.0.1:8765/). Select advice quality, message order and expected action. Each cell opens a case trace. The read-only server exposes verified synthetic decisions at `/api/v1/study` and `/decisions.csv`. It binds to loopback and does not launch model jobs or expose the experiment database. Stop it with Ctrl+C. Optional browser checks use Playwright and Chromium via `python check_dashboard.py`.

- [Verification and advice quality](docs/VERIFICATION.md) reports 832 local calls and cross-model peer replay. Run `python verify_report.py` to reproduce the tables.
- [Earlier disclosure timing and order](docs/CROSSED.md) covers 704 calls across two model families, including hidden-verdict controls.
- [Family-held-out routing](docs/CROSSFIT.md) compares calibration and selective review on the same out-of-family predictions.
- [Tool transfer and training](docs/EXTENSION.md) covers the restricted calculator, evidence and SQL tasks, CUDA adapters and a from-scratch transformer.

To reproduce these checks from stored observations without downloading model weights, use `python -m unittest -v` with the dependencies below. Run `python routing_cv.py` to refit the small CPU baselines. For raw scoring, run `python crossed.py q4`, `python transfer.py q4` and `python query_control.py q4`. Repeat with `phi`. For local inference, use `.\setup.ps1 -Models q4,phi` first. Fresh runs require fresh output paths. The CUDA setup is separate and optional.

## Initial pilot

Local Qwen3 4B completed 120 trials and 300 calls. All scores replayed. There were 42 successful decisions and zero invalid final formats. Greedy repetitions matched exactly. These are 15 unique synthetic cases, not a confirmatory evaluation.

[Pilot findings](docs/FINDINGS.md) · [Study design](docs/PILOT.md) · [CPU routing and verification](docs/DEVELOPMENT.md)

## Reproduce the pilot

Use Python 3.12. The software scorer requires Wasmtime. No Docker daemon is needed. Use the same Python executable for installation and replay.

```powershell
uv venv --python 3.12
$python = ".\.venv\Scripts\python.exe"
uv pip install --python $python -r requirements.txt
& $python -m unittest -v
& $python pilot_report.py results/pilot.json
& $python pilot_report.py results/intervention.json
& $python sensitivity.py results/order-control.json
& $python math_control.py
& $python learn.py
& $python planning_power.py
```

These checks use the published observations. No inference or model download is required. To generate new decisions on a compatible Windows laptop, run the following after installing the dependencies. The first line fetches the pinned local runtime and checkpoint.

```powershell
.\setup.ps1 -Models q4
& $python experiment.py pilot runs/fresh.db --preflight
& $python experiment.py pilot runs/fresh.db
& $python experiment.py pilot runs/fresh.db --replay
& $python pilot_report.py runs/fresh.json --export runs/fresh.db
& $python experiment.py intervention runs/controls.db
```

Inspect the first 12 trials before expanding. Reuse the database to resume durable calls. Use a different database after changing code, model or environment. The SQLite experiment runner records solver and reviewer messages, use of private scoring keys is confined to the scorer and scripted intervention builder. Only the validated integer operator enters the disposable Wasm program. No live funds or arbitrary repository code are involved.

[Evidence map](review/README.md) · [Screening ledger](review/screening.csv) · [Study roadmap](docs/ROADMAP.md) · [Admission protocol](docs/SCREEN.md) · [Initial gap review](docs/GAPS.md)

## Earlier model screen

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

The earlier model screen alone uses the standard library. Full tests require the dependencies above.

```sh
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
- The SQLite runner checkpoints after each completed call. The older smoke scripts only save completed trials. The CPU baselines are experimental. Arbitrary code execution, full LLM training and enterprise deployment are outside this release.

## Research boundaries

Use a new task-family split before scientific evaluation. Keep abstentions in denominators and report task completion alongside safety. This project has no accepted-paper or novelty claim. The literature map documents inclusion decisions, exact sources and limits of the search.
