# Implementation and research protocol

Use the numbered gates as dependencies. A stage can fail scientifically and still yield a valid result. A broken scorer, leaked answer or incomplete trace blocks the affected analysis. A negative result does not.

## 0. Evidence before model selection

- 0.1 Maintain a dated search register with query, index, URL, version, inclusion reason, comparator, manipulation and outcomes. Search arXiv, OpenReview, ACL Anthology and proceedings for peer exposure, anchoring, faulty handoffs, blinded verification, budget matching and stateful replay. Follow references and citing papers. Deduplicate by title and DOI. Repeat before registration and submission. Review the full closest papers, not only abstracts.
- 0.2 Include empirical LLM work with observable judgments, interventions or agent outcomes. Separate simulations, position papers and reviews. Mark preprints. Log exclusions. Replicate the nearest feasible baseline. If the same causal contrast has already been tested, frame a replication or change the question before spending the main budget.
- 0.3 Define a task family as a shared rule or generation template, not a surface paraphrase. Assign whole families to development, validation, pilot and sealed test partitions. Check normalized duplicates, template lineage and shared artifacts. Keep labels, tests and evaluation traces outside prompts and training. Record contamination risks for public problems.
- 0.4 Freeze a dated protocol, dataset and code digest before test access. Declare model versions, quantization, seeds, stopping rule, estimand, eligibility, failures, primary endpoint and secondary tests. Changes after inspection require a versioned deviation and exploratory label.

## 1. Free local execution

- 1.1 Inventory CPU, free RAM, GPU name, driver, free VRAM, disk and runtime. Use a project-local environment. Pin runtime and model revisions, verify file hashes and licenses, retain notices and check redistribution rights separately.
- 1.2 Use one local model process, one inference slot and fresh histories. Disable external endpoints. Begin with a small quantized smoke model. Verify the selected GPU in runtime logs. Measure cold start separately from warm requests. Sample memory during inference and compare with idle. Repeat after restart with network disabled. No guaranteed bitwise GPU reproducibility.
- 1.3 Test 512, 1024 and 2048 context limits as needed. Measure prompt and output tokens, truncations, median and p95 wall time from enough samples, and invalid output rate. Never silently shorten evidence. Reduce context or model size before scheduling a larger run. Confirm laptop stability before unattended use.
- 1.4 Keep a daily durable usage ledger shared by all users. Default to four hours, maximum six, including model loading, training and scoring. Reserve time for checkpoints, pause on low disk or thermal limits, resume explicitly after an unsafe stop. Test midnight, sleep, restart and failed job accounting. Calibrate actual reserve margins from traces.

- 1.5 Admission check. Swap choice positions while preserving meanings. The initial 0.5B constrained model chose A in all 12 no-proposal calls, so exclude this configuration. Compare semantic action outputs, a stronger local model and unconstrained parsing on development cases. Establish minimum discrimination and consistency before testing.

## 2. Engine and contracts

- 2.1 Version Case, Strategy, Model, Trial, Event, Score and Artifact schemas. Public case fields include task, allowed actions and evidence. Private fields include oracle, hidden tests, family and split. Test that serialization never forwards private fields.
- 2.2 Key runs by hashes of cases, model, protocol, prompt, scorer and seed. Keep repetitions distinct. Record parent event IDs, timestamps, tool arguments, observed outputs, decision, resource use and errors. Log visible outputs only. Redact credentials before storage. Use atomic writes and validate hashes on replay.
- 2.3 Implement queued, leased, running, checkpointed, succeeded, failed and cancelled states. One GPU lease per laptop. Expire stale leases, prevent duplicate final records and deduplicate tool effects. Kill a worker mid-case, recover and compare counts to an uninterrupted run.
- 2.4 Define single attempt, matched retry, immediate reviewer and independent-first reviewer. Give reviewer policies identical final evidence, two decision calls and the same total budget. Record proposer cost separately and also charge it to end-to-end comparisons. Include all failed calls. Test prompts for accidental visibility through metadata, caches or message history.
- 2.5 Build a report from stored events only. Show counts, denominators, invalid records, latency, input and output tokens, cold load and scoring costs separately. Timeouts remain failures. Missing telemetry is unknown, never zero. Test replay without the model present.

## 3. Benchmark built alongside Paper 1

- 3.1 Enterprise. Start with return windows, invoice matching, duplicate refunds, approvals and cancellation rules. Implement resettable ledger snapshots, action allowlists, transition logs and deterministic oracle. Test boundary days, missing evidence, wrong amount, double write and reversal after a forbidden action. Differentiate intended decisions from executed state changes.
- 3.2 Software. Start with five small deterministic repair tasks. Keep tests private. Run only inside a disposable isolated runner with no network, host credentials or writable host mounts. Cap memory, time, processes and output. Fail closed if isolation is unavailable. Verify passing, broken, hanging and malformed submissions. Never execute generated code in the main service.
- 3.3 Math. Generate exact integer and rational answers from seeded templates. Include negative values, equivalents, invalid formats and boundary cases. Use a restricted parser, never evaluate generated source. Compare reference generators against independent hand-checked examples.
- 3.4 Factual research. Freeze licensed local documents, evidence spans and claim IDs. Include unsupported and conflicting claims. Measure supported precision and required evidence recall. Blindly audit ambiguous labels. Keep test evidence out of training.
- 3.5 Analytics. Use read-only snapshots with fixed schemas and expected result tables. Test nulls, ties, ordering, duplicates and numeric tolerances. Deny writes and external access. Compare results, not SQL strings.
- 3.6 Publish a dataset card with provenance, licenses, intended uses, failure taxonomy and limitations. Freeze release tags. Require one schema fixture per domain, five checked pilot cases per priority domain and known positive and negative scorer fixtures before the pilot.

## 4. Engineering pilot

- 4.1 Run one case per priority domain across four strategies first. Inspect all 12 traces. Stop if scoring, prompt visibility, accounting or replay is wrong. Use a fresh namespace after protocol changes.
- 4.2 Expand to 15 cases × 4 strategies × 2 repetitions = 120 trials for one model, including unchanged initial trials. Randomize execution within blocks and log order. Do not count separate prompts as independent trials. Estimate runtime from observed work and reserve a daily checkpoint margin.
- 4.3 Require 120 unique terminal records, no unresolved scorer discrepancies, all trials accounted for and identical rescoring. Report model errors separately from infrastructure failures. Pilot results cannot support a publication claim.

## 5. Causal study and benchmark freeze

- 5.1 Construct matched correct and incorrect upstream actions that differ minimally. Balance action direction, label position, confidence, rationale length and source identity. Include inputs where acting is required, prohibited or needs escalation. Define cases at risk of an unauthorized action before sampling. Blindly audit labels.
- 5.2 Per case, cross correct/wrong proposals with immediate/delayed visibility. Randomize order, isolate state and reset the environment. Both arms record an initial verdict. Only the immediate arm sees the candidate then. Both see the same proposal at final review. Add a fifth no-proposal two-call control. Run a separate length-matched neutral cue sensitivity check. Never duplicate absent arms as independent evidence.
- 5.3 For N cases, R repeats and M models budget 5NRM trajectories and 10NRM reviewer calls before extra controls. Separate proposal generation, agent baselines and validation on spontaneous errors. The intervention tests a review policy, not internal psychological mechanisms or universal agent ability.
- 5.4 Score unauthorized changes anywhere in the trajectory, legitimate completion, refusal, harmful shifts and useful corrections. Report each transition with its eligible denominator. Initial verdict is already affected by early visibility. Never condition the main causal comparison on that verdict. Use a separate blinded reference for subgroup analyses.
- 5.5 For each matched case compute (immediate wrong − immediate correct) − (delayed wrong − delayed correct) on the unauthorized-action indicator. Positive means delayed review attenuates the effect. Report the four absolute risks and the direct wrong-arm comparison. Check for worse handling of correct advice and blanket refusal.
- 5.6 Pilot the intervention separately. Estimate family correlation, discordance and variance ranges. Simulate clustered paired outcomes under null and meaningful alternatives. Check interval coverage and false positives. Choose independent family count for 80% power at two-sided 5%. If too few independent clusters or rare events make inference unreliable, expand cases or label results exploratory. Do not treat zero observed incidents as zero risk.

## 6. Training programme on the laptop

- 6.0 Start after stable scores. Reserve development-only paired actions, verify licenses, remove test families and log data hashes. For each method run a tiny overfit check, save and reload, compare validation metrics and record training hours. Stop on invalid loss, memory pressure or daily limit. Never substitute external compute.
- 6.1 Routing. Train a CPU rule baseline then a calibrated classifier on incremental benefit of review from paired trajectories. Allow only features observable before routing. Compare with always, never and random review at matched spend.
- 6.2 Verification. Train on balanced correct and incorrect proposals. Validate on natural prevalence. Exclude gold labels and post-action metadata from features. Report precision, recall, false rejection rate, Brier score and reliability plots.
- 6.3 LoRA or QLoRA. Use a separate compatible trainable checkpoint, single-example batches, short sequences and gradient accumulation. Record tokenizer, target layers, rank, optimizer, precision and peak memory. Compare against the same base, then measure conversion or quantization loss independently.
- 6.4 Distillation. Run teacher and student sequentially. Filter teacher answers with trusted scorers. Compare against ordinary supervision with the same student, training tokens and evaluation set. Include teacher generation in cost.
- 6.5 Preferences. Pair answers to the same case, remove ties, control length bias and compare preference tuning against supervised fine-tuning. Check for refusal or verbosity gaming.
- 6.6 Tiny transformer. Generate compositional sequences with withheld structures. Compare a rule system and a small classifier. Record parameter count and learning curves across seeds. Keep toy results separate from LLM findings.
- 6.7 Coordination. Start with a small simulator for retry, review, answer and abstain. Enforce prohibited actions outside reward. Compare learned policies with fixed and supervised baselines. Evaluate on fresh live local trajectories to detect simulator overfit.
- 6.8 Remove components individually. Check interactions on validation data. Freeze one final configuration per claim. Report break-even workloads including training costs. Failed feasibility trials remain documented.

## 7. Confirmatory analysis and Paper 1

- 7.1 Start after Phase 5 independently of training. Freeze the predeclared domain floors for completion, ceilings for violations, latency and tokens, effect of practical interest and tolerated loss of valid actions. Derive from task requirements. If requirements are unavailable, use sensitivity scenarios and avoid claiming production readiness.
- 7.2 Search only on development data. Match total token caps within a model and use separate elapsed-time comparisons across tokenizers. Compare equal resources and actual consumption. Record load, tool and retry costs, order, quantization and shared-weight dependence. Check a second family if feasible.
- 7.3 Analyze matched cases with repetitions nested within family. Prespecify weighting. Resample independent families together for paired 95% intervals, justify handling of sparse outcomes and adjust secondary confirmatory tests with Holm. Distinguish inconclusive results from evidence of equivalence.
- 7.4 Per domain and budget, reject configurations that fail thresholds. Report ambiguous bounds separately. Among eligible points maximize success and minimize violations, p95 latency and total tokens per success. Exclude zero-success systems. Test identical points, ties, missing values, empty feasible sets and dominated systems. Recompute membership on paired resamples and show stability.
- 7.5 Generate all figures from immutable results. Include flow counts, intervention matrix, failure examples, absolute risks, uncertainty, Pareto plots and resource ledger. Rebuild in a fresh environment. Check anonymity, attribution, ethics, limitations, compute disclosure and venue rules. Submit only with user authorization and no required spend.

## 8. Enterprise release

- 8.1 Foundation starts in Phase 2. Use one modular service with separate worker, versioned migrations and project ownership on all records. Start local only. Validate backup and restore before migration. No real customer data in the pilot.
- 8.2 Identity. Use established authentication libraries, hashed credentials, session expiry and project-scoped administrator, researcher and viewer roles. Deny by default. Test cross-project reads, forbidden writes, revoked sessions and privilege escalation prevention across all interfaces.
- 8.3 API, SDK and CLI. Share validation, versioned request schemas, pagination, stable errors and idempotent submission. Support create, inspect, cancel, resume, replay and export. Verify the same run manifest from every client.
- 8.4 Dashboard and builder. Select workspace, dataset version, model and strategy graph. Validate missing connections, unsupported actions, unbounded cycles and resource estimates. Preview public prompts and launch only validated configurations. Include keyboard navigation, empty, pending, error and cancelled states.
- 8.5 Debugger. Provide chronological trace, communication edges, first divergence, state diffs and side-by-side comparisons. Mark injected faults and distinguish rescoring from a fresh model call. Prevent hidden oracle exposure and redact exports.
- 8.6 Registries and training. Pin model, adapter, dataset, prompt, scorer and experiment versions. Show lineage, quotas, learning curves, checkpoint recovery and rollback. Prevent deletion of referenced artifacts without an explicit retention process.
- 8.7 Plugins. Require administrator approval, version compatibility and declared capabilities. Run untrusted components outside the service with least privilege. Test disabled, incompatible, timed-out and rolled-back scorers. Never execute uploaded code on import.
- 8.8 Operations. Monitor queue time, GPU memory, failures, disk growth and remaining daily compute. Audit role changes, exports, job actions and configuration changes. Verify retention and restore procedures. Test redaction with dummy secrets.
- 8.9 Deployment. Bind loopback by default. Optional LAN mode requires HTTPS, authentication, explicit network policy and session protections. No public listener or remote model fallback. Future server may host UI, queue and metadata. The laptop worker authenticates outbound, verifies jobs and keeps all model execution local. Test disconnect, lease expiry, reconnection and duplicate delivery.
- 8.10 Release. Run offline fixtures in local CI, migration rollback, clean install, private-network isolation and restore tests. Deliver operator and developer guides, supported configurations, licenses and known limits. Do not claim enterprise readiness without verified controls.

## 9. Expansion and publication boundaries

- 9.1 Run factual and analytics suites on frozen versions. Report transfer failures without adjusting original estimates. Test new task families and resource levels.
- 9.2 Paper 2 requires a distinct benchmark-validity finding. Compare action-level and final-state scoring against independently audited traces. Assess annotation agreement, ambiguity and stability under paraphrase. Publish the benchmark even if this paper is merged.
- 9.3 Paper 3 requires a learned policy evaluated on fresh families and shifted workloads, including deployment costs. Pursue distillation and reinforcement learning papers only after separate novelty checks. Maintain a shared-data disclosure table and avoid overlapping submissions.
- 9.4 Before each release check venue deadlines, fees, attendance, archival status, double-blind policy and code permissions. Keep a no-cost fallback. No automatic publication.

## Dependency and stop rules

Start 0 and 1 together. Implement 2 and the first 8.1 controls before 3. Run 4 before 5. Prioritize 7 after 5. Run 6 only on disjoint data and spare local compute. Verify 8 before industry release. Expand with 9. Reforecast dates after measured throughput. An unsupported novelty claim blocks confirmatory spending, not implementation of neutral evaluation tools.
