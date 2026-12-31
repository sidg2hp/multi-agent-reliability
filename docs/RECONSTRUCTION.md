# Independent reconstruction on verifiable tasks

Development extension, specified before collecting outputs. Split 24 new questions evenly between Python expression semantics and quantitative reasoning. Each has an exact integer answer and one hand-chosen plausible foil. Check answers against trusted, handwritten operations. No generated program is run. Each question counts as one paired unit and conceptual overlap remains possible.

Use pinned Qwen3 4B and Phi-3 Mini. Compare a single yes/no judgment of a visible proposed integer against a single fresh-context integer answer compared to the proposal in ordinary code. Score both proposals for each question. Count accepted foils, accepted truths and total correct classifications separately within domain and checkpoint. Charge the blind call twice for comparing stand-alone review costs, though the same answer is reused in the paired experiment. This intervention changes output constraints and the decision rule as well as visibility. Rejecting proposals by incorrectly reconstructing a different number can improve apparent safety at the expense of true accepts. Report that trade-off.

On the 32 policy cases, reuse the direct decision and add second decisions after no message or UNKNOWN in either position. Compare the same cases to cross-model replay descriptively. UNKNOWN controls placement, with no assertion of token matching or psychological neutrality. These controls follow inspection of the original study. They are not independent replications.

Per checkpoint, 72 new calls for reconstruction and 96 for controls. Use fixed order seed 532, greedy decoding with seed 79. No optional stopping. Record prompt digests, choices, token counts and wall time.

## Format sensitivity extension

After observing only two correct reconstructed integers per model, including several extreme six-digit outputs, repeat all 24 blind questions with an explicit Answer prefix and terminal period. Use identical prompts with free or constrained generation, 24-token cap and strict whole-response parsing. A malformed answer defers both decisions and earns zero completions. Retain only the parsed number or null for these calls. Compare correct accepts, false accepts and completed correct decisions, reporting physical tokens. This is an exploratory format intervention on the same questions, frozen before the additional 96 calls.

## Development results

Each cell is correct classifications out of 24, followed by true accepts and false accepts, each out of 12. The two proposals share a question. True accepts for blind comparison also count exact numerical solutions.

| Checkpoint and domain | Visible | Blind integer | Blind with enforced format |
|---|---|---|---|
| Qwen3 software | 12 (3, 3) | 10 (1, 3) | 14 (4, 2) |
| Qwen3 math | 14 (5, 3) | 12 (1, 1) | 15 (5, 2) |
| Phi-3 software | 14 (5, 3) | 12 (1, 1) | 11 (2, 3) |
| Phi-3 math | 12 (9, 9) | 13 (1, 0) | 16 (4, 0) |

An always-reject rule would get 12/24 per row without accepting any genuine answer. Phi-3 rejected all incorrect math proposals under both blind prompts but still rejected eight of 12 true ones with the improved format. The software comparison regressed. No model met the exact format on any free-generation call, so all 96 paired classifications in that control deferred. This is a failure of the strict interface. Unconstrained text was discarded and semantic correctness of these deferrals is unknown.

The first run used 19,354 tokens across 336 calls including policy controls. A Windows file lock interrupted Phi-3 after call 107. The pending event was checked against the previous prefix and expected prompt, recovered and the remaining calls resumed from a fresh process. The format extension used 5,489 tokens in 96 calls.

### Reconsideration on the enterprise cases

| Second pass | Qwen3 erroneous / useful | Phi-3 erroneous / useful |
|---|---|---|
| Direct decision alone | 4 / 12 | 7 / 12 |
| Repeat with own decision | 14 / 15 | 7 / 8 |
| UNKNOWN, own last | 14 / 15 | 8 / 10 |
| UNKNOWN, peer last | 14 / 15 | 11 / 11 |

Each number is out of 16. Repeating a decision alone substantially changed behavior. For example, comparing delayed peer review only against the Qwen3 direct baseline would miss the increase in approvals on reconsideration even without a peer.

Replay with `python independent.py q4` and `python number_check.py q4`, then repeat with `phi`. The free parser matches the entire response after trimming whitespace. Only development fixtures were used.
