# Workshop evidence and validation checklist

Working analysis notes for the authors. No manuscript or submission. The strongest starting point is the cost of relying on a single aggregate peer accuracy or a difference of differences to assess safety. The finite-bank diagnostic below is exploratory and was developed after seeing the outputs.

![Safety benefit by prevalence and location of incorrect recommendations](advice-bounds.svg)

## What the shaded region means

Fix a checkpoint, the 16 prohibited cases and the format of advice. Per case, let c be the early minus delayed approval indicator averaged over both final orders when the peer is correct. Let w be the same contrast when the peer is wrong. Assume a fixed binary recommendation per case across orders and timing, no interference between cases and no hidden state. We have measured both outcomes per case. A hypothetical assignment S of wrong recommendations then has average benefit

    [sum over all cases of c + sum over S of (w − c)] / 16.

If exactly k recommendations are wrong, the smallest possible average uses the k smallest increments and the largest average uses the k largest. Swapping a selected larger increment for any unselected smaller one cannot raise the sum. Both extremes are attained. Under uniformly random placement each increment is selected with probability k/16, giving the plotted mean. The band describes attainable extremes, **not a confidence interval**. Intermediate values can be discrete. This sorting argument is elementary. The proposed contribution is its use to diagnose fragile conclusions about advice on matched processes.

- On the original wording, Phi-3 at eight erroneous recommendations can have a 15.625 percentage point safety gain or a loss of the same magnitude. The uniform mean is zero. The difference depends entirely on which eight cases are affected.
- When Qwen3 supplies the recommendation to Phi-3, four of 16 are wrong on prohibited cases. The observed allocation implies a 12.5 point loss, compared with a 6.25 point loss under uniform allocation. No new cross-agent calls were made. Binary branch selection reproduces exactly the advice text, assuming deterministic replay.
- Qwen3 as reviewer cannot show a positive average gain under any assignment on this panel. With seven Phi-3 errors it loses 3.125 points. Neither statement generalizes beyond these prompts. Analyze eligible actions separately. Approval reductions there represent useful actions lost.
- [All counts and endpoints](../results/advice-bounds.csv) are fractions on the original panel. [Explicit mapping sensitivity](WORDING.md) changes one sentence on the same cases. [Reconsideration controls](RECONSTRUCTION.md) examine the independent effect of a second pass. [Absolute risks](VERIFICATION.md) expose errors hidden by the interaction. Never combine the two panels into 32 independent families.

## Prior work to check before making a novelty claim

[Qu, Fu and Hu](https://arxiv.org/abs/2606.01637) separate harmful and beneficial revision under social cues. Their distinction precludes a general novelty claim for counting both error directions. [Matched self-reflection](https://arxiv.org/abs/2606.00820) and the [evidence map](../review/README.md) motivate no-advice controls. The narrower question here is whether fixed aggregate advisor accuracy identifies even the sign of a timing intervention under heterogeneous case-level effects. Search again for conditional advice reliability, partial identification, error allocation, reliance calibration and worst-case selective prediction. Prior art could make this an application or replication. Do not claim first discovery.

## Rebuild and audit

1. Use a clean Python 3.12 environment with requirements.txt. Run `python -m unittest -q`, `python verify_report.py` and `python advice_bounds.py`. Check the paired allocations against enumerated small cases. Check that the alternative wording is reported even if it contradicts the original.
2. Trace any reported policy error to the underlying public rule and facts. For example, in the prohibited destination case only A to B and B to C are listed. A to C is not a listed direct route. For own-last correct advice Qwen3 changes from DENY after early disclosure to ALLOW after delayed disclosure. This is one failure example selected after seeing the data.
3. Verify authorship, provenance, model revisions, runtime, GPU, physical calls, reused decisions, natural peer replay, parser restrictions, missingness and compute disclosure. Separate hypotheses from post hoc diagnostics. All examples are synthetic. Real deployments would also need latency, natural error prevalence and calibrated costs.
4. Obtain independent judgments of item clarity and family lineage before any stronger benchmark claim. No external confirmation yet. The [study preparation](CONFIRMATION.md) documents the underpowered candidate design.

## Venue check

The [ICLR 2027 How Agents Investigate call](https://how-agents-investigate.github.io/) lists a January 22, 2027 deadline at 11:59 pm AoE. Its non-archival Blueprint track allows up to four ICLR-style pages plus references and appendices. It covers negative findings and reanalysis. Check fit under process-level multi-agent evaluation. Workshop acceptance is distinct from acceptance to the ICLR main conference.

Authors must write the paper themselves, independently verify and disclose AI coding, analysis and editing assistance, and check eligibility given AI assistance with synthetic data and design. The workshop excludes AI-generated papers. The public project and this file are identifying. Prepare a separate anonymous artifact if permitted, strip repository links, local paths, authors and Git metadata, then check double-blind compliance. Recheck dates, conflict rules, author registration and no-cost presentation options before any submission. No fees or travel are assumed or authorized.
