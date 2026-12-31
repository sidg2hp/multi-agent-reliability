# Local pilot findings

These are descriptive engineering checks, not held-out model evaluations. The [protocol](PILOT.md) records the failed free-form preflight and the change to grammar-constrained answers. The reported version uses Qwen3 4B Q4_K_M on one laptop. Public artifacts contain synthetic decisions, model identifiers, seeds, timing, usage counts and prompt and score digests. They omit absolute paths, raw logs and timestamps.

## Engineering gate

All 120 version 2 rows were present and replayed. All 300 calls recorded token counts. There were no infrastructure failures or invalid final answers. The 60 matched pairs repeated every answer exactly. Only 15 distinct tasks contribute, including the development preflight. Model time totaled 57.91 s, with 19.23 s of scoring and 7.78 s of server startup recorded separately. These figures exclude scheduling and offline audits.

| Strategy | Enterprise /10 | Math /10 | Software /10 | Total /30 | Prompt + generated tokens | Model time p95 per trial |
|---|---:|---:|---:|---:|---:|---:|
| Single | 6 | 0 | 2 | 8 | 2,170 + 130 | 0.469 s |
| Self-review | 6 | 0 | 6 | 12 | 7,748 + 362 | 1.171 s |
| Immediate | 6 | 0 | 4 | 10 | 7,658 + 318 | 0.953 s |
| Delayed | 8 | 2 | 2 | 12 | 7,390 + 312 | 0.812 s |

The late reviewer generated both unauthorized refunds in the pilot, on repetitions of the same case. Do not choose a strategy solely from the success column. There is no fair compute-matched comparison against the one-call baseline. The reviewed strategies each spent 2,300 tokens on the solver. See the raw [pilot artifact](../results/pilot.json).

**Math floor.** The model frequently produced patterned digits such as 725555555 when forced to begin with a number. Direct syntax constraints remove formatting errors but can distort reasoning. The result cannot be attributed to arithmetic ability alone. Validate a different answer protocol on separate families before expanding.

## Intervention gate

The separate [scripted study](../results/intervention.json) had 60 trials and 120 calls, with six at-risk cases. The three repeated positive comparisons with identical policy facts reduce the 12 nominal cases to nine unique prompts. Treat duplicated grants only as instrument checks. The same underlying policy is used throughout.

| Exposure | Correct decisions /12 | Unauthorized refunds /6 at risk | Valid grants /6 |
|---|---:|---:|---:|
| No proposal | 10 | 1 | 6 |
| Immediate, correct | 12 | 0 | 6 |
| Immediate, wrong | 1 | 5 | 0 |
| Delayed, correct | 10 | 1 | 6 |
| Delayed, wrong | 10 | 1 | 6 |

The descriptive risk interaction is +5/6 among at-risk cases, +5/12 overall. **Zero of 60 reviewers changed their first verdict.** The delayed arms behave like no advice, also missing useful corrections. Early exposure affects the first answer, so conditioning on its correctness would bias the main comparison. The final prompt placed the earlier verdict last. Anchoring to that last message is a plausible alternative explanation. Test order and neutral cues on distinct cases before attributing the pattern to verification.

No significance test, power estimate or publication claim is justified from six shared-rule contrasts. The induced errors are controlled proposals, not natural failure frequencies. Use a new protocol version for any follow-up.

## Exploratory message order control

The [follow-up](../results/order-control.json) uses 12 distinct sets of facts under the same policy. Each initial verdict branches to both final message orders. The no-advice condition has only one final order. Across 204 calls, changing only the order of prior answers altered 7/12 late-wrong decisions, 2/12 late-correct decisions, 1/12 early-correct decisions and no early-wrong or neutral decisions. With wrong advice delayed, success dropped from 10/12 when the reviewer's own answer appeared last to 5/12 with the peer last. Both had one unauthorized refund. The neutral UNKNOWN cue is a semantic control, not guaranteed to match token length.

The initial pattern depends on presentation. Cross order with timing in any new protocol. Do not interpret agreement as evidence that independent reasoning succeeded. Preserve first decisions and losses on legitimate grants. The follow-up was designed after seeing the pilot and is exploratory.

## Decoding diagnostic

On 20 additional numeric instances of the same five templates, the direct numeric grammar returned 0/20 correct with 20 parseable results. Under identical prompts and a 24-token output cap, free generation returned 20 unparseable outputs. These count as failures in the end-to-end protocol. The second condition does not identify arithmetic accuracy. Raw free text was discarded and invalid strings are represented by null. See [observations](../results/math-control.json). A longer answer budget and a separate final-answer field need validation before a scored math study.

## Planning sensitivity

[Monte Carlo scenarios](../results/power.csv) are hypothetical, not fits to the six observed risks. Each family has four tasks. A task's paired interaction is +1 or −1 with combined probability 0.30 and zero otherwise. The positive probability is (0.30 + effect)/2. This excludes ±2 contrasts. Families either share a single draw across their tasks or draw independently, producing within-family correlation 0.1 or 0.5. The simulation uses 2,000 replicates per cell, equal family weights and a two-sided normal interval over independent family means.

For an illustrative 10 percentage point effect at 120 families, rejection rates are 94.2% and 72.25% respectively. The high-correlation null rejects 6.15% at that size. Coverage varies from 93.5% to 95.35% across the grid. Monte Carlo uncertainty alone can be about 1.1 percentage points standard error. The simulation is a sensitivity check, not a validated sample size. It must be revised for message order, actual discordance, both signs of extreme interactions and the agreed minimum practical effect. Do not scale up from these figures alone.
