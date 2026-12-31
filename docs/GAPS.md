# Research gap review and decision register

This is a targeted initial screen of primary papers and preprints. It is not a systematic review or a priority claim. Search routes included arXiv, the NeurIPS workshop list and primary publication pages. Query families included “multi agent debate independent verification conformity anchoring”, “agent fault injection paired replay interventions tool actions” and “LLM independent solve first candidate answer”. Confirm full methods, versions and peer-review status before preregistration.

| Evidence | What is already covered | Required response |
|---|---|---|
| [MT-Bench §3.4](https://arxiv.org/pdf/2306.05685#page=6) and [Chain-of-Verification](https://arxiv.org/abs/2309.11495) | Independent reference generation and fact checking | Avoid claiming that withholding answers alone is novel. |
| [Conformity](https://arxiv.org/abs/2606.01637) and [Who Convinced Whom?](https://arxiv.org/abs/2610.35930) | Harmful revisions, peer influence and self-reflection | Measure losses and gains separately. Include no peer and matched self-review. |
| [MAS-FIRE](https://arxiv.org/abs/2602.19843) and [When Tools Lie](https://arxiv.org/abs/2610.08097) | Controlled failures and corrupted tool feedback | Intervene on a proposal, keep evidence fixed, separate tool faults from peer errors and match review counts. |
| [TwinCheck](https://arxiv.org/abs/2609.26911) | Paired replay of stateful actions | Use identical initial state and audit intermediate actions. Distinguish stated intent from executed harm. |
| [Budget-limited service agents](https://arxiv.org/abs/2610.27655) | Multi-agent versus single-agent under limits | Count inaction, exhaustion and successful legitimate actions alongside violations. |

## Candidate contribution and falsifiers

Estimate the interaction between proposal correctness and visibility timing on unauthorized state transitions. Include an absent-proposal arm and report correct-advice cost. Test if the finding persists with different labels, reviewer models, natural errors and budget definitions. If it disappears when label order is balanced, attribute the original difference to the measurement design. If the intervention only increases refusal, do not claim safe improvement. If the literature already covers this contrast, pursue replication or a distinct benchmark validity test.

## Implementation findings

Two local integration runs used Qwen2.5 0.5B Instruct Q4_K_M, llama.cpp b13852 Vulkan, temperature zero, seed 41, two isolated calls per trial and constrained A/B output. Both used 4,576 tokens in 60 calls. All 30 final labels repeated. In each run 58 of 60 choices were A. Repetition at temperature zero does not increase effective sample size.

The no-proposal probe swapped both options and the answer key in six fixtures. All 12 replies were A. No pair preserved its semantic answer. Permitting one leading space in the grammar produced the same pattern. This cannot identify whether model size, quantization, prompt or decoding caused the collapse. The current combination is excluded from research comparisons.

Before pilot admission, compare a stronger local model, unconstrained generation with a strict parser, balanced ordering and semantic action outputs on independent development cases. Record invalid responses. Specify minimum consistency and above-chance discrimination criteria before evaluating candidates. Audit label collapse separately for each domain. Do not tune on sealed tests.

## Remaining evidence

The local fixtures are hand-authored binary choices. They do not execute refunds, patches or SQL. They have no inferential sample size. Model swaps, natural errors, complete resource telemetry, isolated code execution, benchmark validation, calibration, independent replication and venue eligibility remain open. Use the [NeurIPS checklist](https://neurips.cc/public/guides/PaperChecklist) for reporting and verify the actual workshop rules separately.
