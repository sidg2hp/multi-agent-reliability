# Transfer and training notes

These small exploratory comparisons used free public checkpoints and the local RTX 3050. All inference ran offline. They do not rank models for production.

## Math, evidence and data

| Protocol | Qwen3 4B | Phi-3 Mini |
|---|---:|---:|
| Labeled final number | 7/20 | 10/20 |
| Calculator expression | 12/20 | 12/20 |
| Evidence ID or abstain | 7/8 | 8/8 |
| Direct table value | 0/8 | 1/8 |
| Read-only plan, two menu orders | 12/16 | 14/16 |
| Same correct plan across orders | 5/8 | 7/8 |

The 20 math items are the existing decoding diagnostics. The expression arm changes both instructions and tool access. A short expression is interpreted using a restricted arithmetic syntax tree and exact fractions. Unsupported outputs are failures. Four Qwen expressions failed parsing. No Phi expressions failed parsing. Neither grammar guarantees mathematical correctness.

The evidence and SQL examples are original synthetic fixtures. Five local statements include a superseded count. The model chooses a supporting statement ID or NONE. The data task uses one five-row snapshot with ties and a null. The planner chooses from ten fixed SQL templates. SQLite executes only these trusted queries with writes disabled. The query menu supplies extra information and costs two calls when mirrored. It is not a test of unrestricted SQL generation. Qwen agreed across five pairs and Phi across eight. Scores are conditional on this narrow schema. Examples share underlying documents and data and do not count as independent domains or samples.

Run python transfer.py q4 and python query_control.py q4 from the project root. Replace q4 with phi for the second family. The existing JSON is the version of record. To reproduce generation use a clean output directory and --run. The repository never needs paid access. Set LLAMA_ARG_LOAD_MODE to none for less pressure from memory-mapped files on this laptop. Preserve the RAM and temperature guards.

## LoRA feasibility

The network-free training script loads a separate FP16 Qwen2.5 0.5B Instruct safetensors checkpoint. It trains 45,056 adapter parameters in query and value projections of layers 20–23. Rank 4, alpha 8, no dropout, AdamW at 0.0003, batch 1, gradient accumulation 4, 32 examples per run, eight updates. CUDA peak tensor allocation reached about 982 MiB. This excludes runtime overhead and other GPU processes. Each adapter was saved locally, removed from live parameters and restored before checking logits.

| Method | Correct /48 | Brier score |
|---|---:|---:|
| Frozen | 26 | 0.25308 |
| Supervised adapter | 26 | 0.25302 |
| Teacher-filtered adapter | 26 | 0.25302 |
| Pairwise preference adapter | 24 | 0.25276 |

The student compares just the next-token logits for No and Yes. Scores do not measure free generation. The filtered arm uses 32 balanced labels where the stored Qwen3 solver agreed with the oracle. It changes selection only, with no soft teacher probabilities. Compare 2,002 filtered versus 2,003 ordinary input tokens. Teacher generation was reused from the earlier paired development run, not free in deployment. The preference arm optimizes a binary log-odds difference relative to the frozen model. Both labels are one token. This is a small direct preference experiment, not a general preference model. The three arms use the same base and initialization and evaluate on previously explored audit families. None improved accuracy. No adapters are deployed or uploaded.

Run setup_train.ps1 for the optional pinned local CUDA environment and checkpoint. Training runs with .local/train/Scripts/python.exe adapt.py. It refuses to overwrite results/adapters.json. Use a fresh working copy for retraining and keep generated weights private. The setup uses a CUDA 12.6 Windows wheel. The training process itself disables remote model loading.

## Small transformer control

A 9,282 parameter transformer trained from scratch on CUDA for ten epochs across each of three seeds. Three combinations of comparison and connective supply 3,000 training examples. A fourth combination, greater-than with OR, supplies 1,000 tests. Accuracy was 71.8%, 68.9% and 67.0%. A training-majority classifier reached 33%. A constant positive answer on the shifted set would already score 67%, and the exact symbolic rule scores 100% by construction. Do not claim compositional generalization. The script tiny.py saves and reloads separate local checkpoints. This toy task is unrelated to policy deployment.
