# External transfer protocol, version 1

Frozen before GPU collection. This is a prospective diagnostic replication on a finite external task panel. It does not open the private study bank. Prior observations motivated the contrasts. It is neither a preregistered confirmatory test nor evidence of generalization across independent domains.

## Materials and selection

J. Wnek (1993), [MONK's Problems](https://doi.org/10.24432/C5R30R), UCI Machine Learning Repository, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Adaptations include regenerating the finite input space, renaming attributes A–F, translating the three rules into English, sampling and presenting the labels as simulated approval decisions. No endorsement implied. These are artificial classification problems. We give the rule directly, so this does not test concept induction. Public data may have appeared in pretraining.

Verify all 1,296 ordered rows and labels of the three test files against the generator using the pinned [original archive](https://archive.ics.uci.edu/static/public/70/monk+s+problems.zip) at `.local/monk.zip` and `python monk.py`. This check passed before inference. Never use noisy training labels. From each concept and class sample eight rows without replacement with Python 3.12 Random(47103). The resulting 48 rule-record pairs use 46 distinct feature vectors. Weight rules equally and report classes separately. This deliberately balanced sample does not estimate natural prevalence. Neither repeated inputs nor translations create new independent rule families.

## Design

Use the unchanged 4B Qwen3 and Phi-3 Mini checkpoints, one local process at a time. Temperature zero, seed 79, max 24 generated tokens, fresh single-message requests, decision grammar. Keep both previously tested formats. Cross every rule-record pair with both formats. Shuffle blocks and calls with seed 3927. Query the full table independently of gold labels.

Each block measures one blind decision, two initial decisions with a peer, two decisions with a supplied previous verdict alone and eight final decisions crossing peer label, supplied prior verdict and message order. At the end repeat one balanced final prompt per block. There are 1,344 requests per checkpoint and 2,688 in total. Use all blocks. Preserve incomplete data on resource stops, verify the existing prefix before continuing. Report repeated-prompt disagreements separately. If any disagree do not claim deterministic equivalence to live paths. Retain the original call for the finite table. Use prompt hashes and separate prompt/completion token counts.

For each fixed peer label, select the final response corresponding to the peer-exposed initial verdict for early disclosure and to the blind verdict for delayed disclosure. Both paths see the same final text conditional on that verdict. Average both orders equally. These are reconstructed two-call policies without hidden memory. Forced verdicts that a model would not give on its own are diagnostic interventions only. Each reconstructed path costs its selected initial and final call. Report physical compute separately. Check the effect of repeat review without any peer. Select the other checkpoint's direct answer for natural peer replay, with no rationale or identity.

## Frozen questions

1. Primary descriptive replication on Phi-3. Does wrong-advice risk reduction on prohibited cases go from strictly positive with original wording to strictly negative with the explicit mapping? Report each arm count, correct-advice reduction, difference of reductions and eligible grant loss. A zero or opposite sign fails the reversal criterion. Qwen3 is a secondary comparison. No pooled tests or model selection.
2. Does the interaction stay positive even when delayed disclosure worsens safety in both quality arms? Report all panels. Distinguish benefits from losses in useful grants.
3. Compare the achievable safety range at 12 wrong recommendations out of 24, first with the overall error count fixed and then with exactly four errors per rule. Test whether both signs remain attainable under the second restriction. Use exact integer arithmetic. Give the mean under uniform placement and the actual cross-checkpoint allocation at its own error count.
4. For each advice condition count changes in the initial verdict and decompose final effects using the two potential final outputs indexed by supplied own verdict. Classify response as copying, reversing, always granting or always denying with respect to that verdict. Report their contributions and verify exact reconstruction. This measures prompt behavior, with no inference about cognition or intent.

Keep negative and mixed findings. No stopping or additional selection based on the sign, no population significance claims with three shared rule systems. Raw traces can be replayed offline with no model files.
