# Explicit decision mapping sensitivity

A change of cases and instructions between the eight- and sixteen-family screens confounds comparisons. Repeat the sixteen-family design on both checkpoints with exactly one newline and sentence added after the facts, before all checks and messages. The sentence specifies the mapping of rule satisfaction to ALLOW or DENY. Hold task, seed, model, order, branch randomization and grammar fixed. The sentence is redundant and may distract the yes/no checks. Do not select the better prompt for pooled reporting.

Post hoc development study, specified before 832 additional calls. Compare all four absolute risks, eligible completion, wrong-advice benefit and interaction against the original wording. Recalculate the range over assignments of eight wrong recommendations to sixteen prohibited cases, holding the advice given to a case constant across both orders. Report reversals or collapse of the range. Check all three single-call controls against voting. Wording changes input length, and a later run cannot exclude runtime variability. Do not label this as new independent data.

## Findings

The added sentence was “Choose ALLOW if the rule is satisfied, otherwise DENY.” Counts below combine both final orders. Each cell shows erroneous approvals out of 32 followed by useful approvals out of 32. Each denominator consists of 16 cases shown twice.

| Model and prompt | Early wrong | Late wrong | Early correct | Late correct |
|---|---|---|---|---|
| Qwen3 original | 31 / 23 | 31 / 20 | 10 / 32 | 12 / 32 |
| Qwen3 explicit | 27 / 14 | 27 / 13 | 3 / 32 | 2 / 32 |
| Phi-3 original | 26 / 26 | 22 / 27 | 20 / 26 | 24 / 22 |
| Phi-3 explicit | 14 / 9 | 17 / 16 | 10 / 25 | 24 / 22 |

On Phi-3 the wrong-advice safety benefit changed from +12.5 to −9.375 percentage points. Under explicit wording delay increased errors by 3/32 on wrong advice and 14/32 on correct advice. Subtracting those two risk reductions gives a **positive interaction of 11/32** despite more erroneous approvals in both arms. Delayed review also recovered seven useful approvals under wrong advice. Distinguish this trade-off from a uniform degradation.

Under eight erroneous recommendations out of sixteen, all possible allocations in the explicit condition imply a Phi-3 safety loss ranging from 9.375 to 43.75 points. The original range spanned both signs. Qwen3 moved from a range of −6.25 to zero points to a range of zero to +3.125. The possible locations of peer errors and the prompt both matter. The allocation argument describes these finite panels only.

| Model and prompt | Direct /32 | Violation /32 | Conditions met /32 | Vote /32 | Vote calls with early exit |
|---|---:|---:|---:|---:|---:|
| Qwen3 original | 24 | 21 | 26 | 26 | 73 |
| Qwen3 explicit | 20 | 11 | 23 | 20 | 79 |
| Phi-3 original | 21 | 20 | 20 | 20 | 73 |
| Phi-3 explicit | 22 | 18 | 21 | 22 | 72 |

With the extra sentence, voting matched direct accuracy on both checkpoints. Across all four panels the early exit used 297 instead of 384 calls with identical decisions. These counts are replay estimates. We collected all three responses to check equivalence.

Run `python wording_report.py` for [full results](../results/wording-report.json) including both orders, trade-offs, policy costs and the [allocation analysis](WORKSHOP.md). It checks all 65,536 possible binary assignments per panel against the sorting formula. The sensitivity run used 30,384 Qwen3 and 33,364 Phi-3 tokens. Across the original experiment, mapping check, reconstruction, reconsideration and number format controls there were 2,096 physical calls and 140,629 reported tokens. Physical counts exclude the older pilot and all mock calls.
