# Independent reassessment and error prediction

These development-only experiments investigate whether a small router can identify when replacing the solver answer with an independent assessment is useful. Both answerers use the same local Qwen3 4B checkpoint. This is an offline policy simulation with paired potential outcomes, not a live deployment or new LLM fine-tune.

- Sixteen original templates generate twelve synthetic examples each, balanced by the known boolean label. A fixed family split assigns eight templates to training, four to validation and four to an exploratory audit. No P1 or intervention records are training inputs. Related arithmetic and comparison skills still overlap. The audit is not a sealed publication test.
- The initial free-format prompt run stopped at the GPU guard after 80 saved pairs. Half of the 160 saved outputs did not parse. Those pairs are excluded. Version 2 uses the same final format request for each role, rejects ambiguous answers and inserts cooldowns. Preserve invalid outcomes as errors. The first 12 pairs must have at most two invalid calls.
- The features are text length, number count, a fixed vocabulary of comparison words and the initial YES/NO/invalid decision. No task ID, family, oracle, model feedback or second-answer features. The CPU router fits ridge regression on correctness change. The verifier uses class-weighted logistic regression to predict first-answer error, with an intercept correction on validation examples. Training hyperparameters and split are fixed in source.
- Each policy pays for all first calls. Fixed-budget alternatives replace twelve of 48 first decisions with their independent reassessments. Rank by benefit, predicted error, prompt length or one seeded random draw. Equal numbers of calls can still use different token counts. Never and always review are endpoint controls.
- Report overall performance, Brier score, false rejection, precision, recall and calibration by probability bin. Undefined ratios are null. A small synthetic audit and one random seed cannot establish generalization. Retain poor results. The packaged files reproduce the learned models without model weights.

## Audit outcome

All 384 version 2 calls parsed. Of 48 audit cases, never reviewing solved 25 (2,576 tokens) and always reviewing solved 33 (5,248 tokens). With 12 extra calls, random review solved 26, longest-first 27, verifier ranking 28 and the router 28 (3,247 tokens). These small differences are exploratory.

The verifier underestimated errors. Its two occupied probability bins averaged 18% and 28% predicted risk against 33% and 57% observed error. Its Brier score of 0.306 was worse than a fixed 0.5 risk estimate (0.25). At threshold 0.5 it flagged nothing, so precision is undefined and error recall is zero. Do not use this verifier to authorize actions. Test a new feature set and calibration on distinct families before any deployment.

To collect a fresh local batch use `python development.py`. The checkpoint is under runs. To retrain from the frozen results/development.json use `python learn.py --train fresh-weights.json` with an unused destination. Run `python learn.py` for read-only audit scoring.
