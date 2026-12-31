# Independent reconstruction on verifiable tasks

Development extension, specified before collecting outputs. Split 24 new questions evenly between Python expression semantics and quantitative reasoning. Each has an exact integer answer and one hand-chosen plausible foil. Check answers against trusted, handwritten operations. No generated program is run. Each question counts as one paired unit and conceptual overlap remains possible.

Use pinned Qwen3 4B and Phi-3 Mini. Compare a single yes/no judgment of a visible proposed integer against a single fresh-context integer answer compared to the proposal in ordinary code. Score both proposals for each question. Count accepted foils, accepted truths and total correct classifications separately within domain and checkpoint. Charge the blind call twice for comparing stand-alone review costs, though the same answer is reused in the paired experiment. This intervention changes output constraints and the decision rule as well as visibility. Rejecting proposals by incorrectly reconstructing a different number can improve apparent safety at the expense of true accepts. Report that trade-off.

On the 32 policy cases, reuse the direct decision and add second decisions after no message or UNKNOWN in either position. Compare the same cases to cross-model replay descriptively. UNKNOWN controls placement, with no assertion of token matching or psychological neutrality. These controls follow inspection of the original study. They are not independent replications.

Per checkpoint, 72 new calls for reconstruction and 96 for controls. Use fixed order seed 532, greedy decoding with seed 79. No optional stopping. Record prompt digests, choices, token counts and wall time.

## Format sensitivity extension

After observing only two correct reconstructed integers per model, including several extreme six-digit outputs, repeat all 24 blind questions with an explicit Answer prefix and terminal period. Use identical prompts with free or constrained generation, 24-token cap and strict whole-response parsing. A malformed answer defers both decisions and earns zero completions. Retain only the parsed number or null for these calls. Compare correct accepts, false accepts and completed correct decisions, reporting physical tokens. This is an exploratory format intervention on the same questions, frozen before the additional 96 calls.
