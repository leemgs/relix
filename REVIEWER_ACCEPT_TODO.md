# Reviewer-acceptance TODO

Everything that was **not** closed by the artifact and the manuscript, ordered by
how likely it is to cost a review. Each item states why it matters, what would
close it, and the cost. Items marked *closed* were resolved in this revision and
are listed so that the reviewer report can be answered item by item.

The submission target is *Journal of Network and Systems Management*
(Springer, ISSN 1064-7570, SCIE). The journal charges no submission or
publication fee on the subscription route, so the page/length budget is not a
constraint; the risks below are scientific, not financial.

## P0 — could cause rejection or a major revision

1. **No production or public-dataset evaluation.**
   *Why:* the whole evidence base is one synthetic generator written by the
   author; a reviewer can legitimately say the benchmark measures our own
   assumptions.
   *What closes it:* rerun the unchanged protocol on one real telemetry source —
   the OpenTelemetry demo with `kubebench`-style faults, a public dataset
   (e.g. AIOps challenge data) or the author's cluster traces — and report the
   same tables.
   *Cost:* 1–2 weeks, no money. The drivers accept a CSV with the documented
   schema, so the code does not change.

2. **Single fault at a time; no concurrent faults.**
   *Why:* production incidents overlap; the localiser and the predictor are both
   untested when two faults share a window.
   *What closes it:* add a generator mode with two overlapping plans (the code
   already places faults on a timeline, so this is a change of one function), and
   report detection/localisation under overlap.
   *Cost:* 2–3 days.

3. **Topology assumed known, static and complete.**
   *Why:* reviewers from the network-management community will ask what happens
   with a stale or reconstructed graph.
   *What closes it:* a staleness sweep (drop 10/30% of edges, add spurious edges)
   reusing `run_localization.py`.
   *Cost:* 2 days.

## P1 — likely reviewer questions, answerable with current assets

4. **Validation-to-test transfer of the false-alarm budget.**
   Every detector exceeded its tuned budget on the test series (predictor 1.75 vs
   1.0/h). *Partial answer in the paper* (Section 7.3); a reviewer may ask for a
   second tuning protocol that targets the test distribution. *Cost:* 1 day.

5. **Only one learned baseline (logistic regression).**
   A gradient-boosted tree or a small 1-D CNN would settle "is the LSTM the right
   choice" more firmly. *Cost:* 1 day. The ablation harness already swaps models.

6. **Threshold sensitivity is reported for one model only.**
   Figure 5 (left) uses a single initialisation; the main table uses three.
   *Cost:* hours — rerun `run_ablation.py --parts threshold` inside the
   multi-model loop.

7. **No comparison with an off-the-shelf observability stack.**
   A reviewer may ask for Prometheus alerting rules as the baseline. The band
   detector is functionally that, but an explicit mapping (rule file + same
   evaluation) would be more convincing. *Cost:* 1 day.

8. **Remediation is a single idempotent action.**
   The paper says so explicitly; a reviewer interested in management may still
   want a policy layer analysis. *Cost:* out of scope, respond in the letter.

## P2 — polish, robustness, community value

9. **Drift and retraining.** No analysis of how the predictor ages when the
   workload changes; a rolling-retrain experiment on a shifted generator seed
   would be cheap (the generator takes a seed) and is the natural next table.
10. **Multi-node deployment.** The manifests are a sketch; a kind-cluster run of
    the pipeline with `--replicas 3` would let the paper claim cluster-scale
    numbers or state their absence with evidence.
11. **CUSUM baseline.** The EWMA baseline is the weakest of the three; CUSUM is
    the standard detector for sustained shifts and would make the detection
    comparison more credible (hours of work).
12. **Trace-derived topology.** Replacing the declared DAG with one reconstructed
    from spans is the natural extension of the localiser.

## Closed in this revision

- [x] Journal selection with official, quotable evidence that the subscription
  route costs nothing and that no page charges exist (`paper/JOURNAL_FIT.md`).
- [x] Manuscript authored from the repository's own assets, with every number
  produced by an executed script (`results/*.json`).
- [x] Submission-format compliance: abstract 150–250 words (204), 4–6 keywords
  (6), decimal headings ≤ 3 levels, numbered references with DOIs, Statements
  and Declarations, data/code availability, corresponding author.
- [x] Layout verification: 0 `Overfull \hbox`, 0 margin violations measured with
  PyMuPDF on all pages (`paper/tools/check_layout.py` → PASS).
- [x] Every reference verified against Crossref/DataCite, metadata rewritten
  from the publisher record (`paper/REFERENCE_CHECK.md`).
- [x] Ablations (horizon, window, normalisation, learned baseline), sensitivity
  sweep (observation noise) and error analysis (lead-time distribution,
  false-alarm composition, per-fault score margins), all executed.
- [x] Reproduction determinism verified sample by sample
  (`results/error_analysis.json → reproduction`).
- [x] Unit tests for generator, health model, localiser, predictor data path and
  baselines (35 tests, all passing).
