# Execution feedback and inference cost in code generation

When a generated solution fails, should the model repair it or sample another answer? This study compares seven strategies on 100 HumanEval-derived tasks.

The recorded hidden-test pass rate rose from 72% for single generation to 87% with execution feedback. Mean token use rose from 520 to 1,150 and median latency from 3.1 to 8.3 seconds. The strategies shared a budget ceiling but consumed different amounts. A matched-cost comparison would help isolate the effect of feedback.

Section 5 reports aggregate results. The public mock command checks software behaviour using canned responses. The full task-level archive for EXP-001 is unavailable here.

## 1. Abstract

Test-time compute (repeated sampling, verification, refinement, execution feedback, aggregation) often improves correctness, but the gains are rarely compared under one **hard, shared budget** with objective grading. We study seven strategies (C0–C6) on a frozen 100-task, HumanEval-derived benchmark, with paired seeds, visible-test selection separated from hidden-test grading, and fail-closed sandboxed execution.

**Primary hypothesis (H1).** Strategies that use **external, objective signal** (execution feedback, test-based selection) dominate the correctness/compute frontier over strategies that use only **model self-assessment**.

**Historical comparison.** Execution-based feedback (C5) achieved ≈ +15 pp hidden pass rate over single generation at ≈ 2.2× tokens, while graph aggregation (C6) used ≈ 7.5× tokens for a smaller gain than C5.

**Evidence at a glance.** The recorded hidden-pass rates are **0.72, 0.82, 0.76, 0.84, 0.79, 0.87, and 0.82** for C0–C6. The same recorded table contains calls, token counts, relative cost, latency, paired differences, and the Best-of-N series. The public repository does not expose the complete task-level raw archive, so the summary permits arithmetic checks across tables only.

## 2. Research question

> Under a fixed inference-time compute budget, how do different reasoning strategies compare in objective correctness and compute efficiency?

No strategy is assumed superior. The recorded measurements below report what was observed under the stated protocol.

### Research positioning and benchmark boundary

### Portfolio relationship

These repositories form a **research program**, not six independent replications of one experiment:

| Repository | Distinct question / role |
|---|---|
| `Reasoning-Is-All-You-Need` | IOI-style C++ test-time reasoning pipeline; planning, candidate generation, objective selection, debugging |
| `multi-agent-react-sandbox` | ReAct / multi-agent program synthesis plus a historical measurement-validity case study and later controlled C1–C5 comparison |
| `graph-structured-reasoning-research` | Same-candidate-set study of graph aggregation versus alternative selection mechanisms |
| `efficient-reasoning-research` | Fixed inference-budget comparison of seven reasoning strategies |
| `training-vs-inference-compute-research` | Allocation of a fixed compute envelope between training and inference |
| `multi-model-reasoning-research` | Fixed-budget comparison focused specifically on cross-model collaboration and information flow |

The repeated labels C0–C6 are **local experiment labels, not a shared benchmark definition**. The repositories intentionally use different benchmarks, model freezes, condition semantics, and estimands; their results are not pooled as independent evidence.



This study is not introducing repeated sampling, self-refinement, or execution feedback as new mechanisms. Those are established directions; see [Self-Refine](https://arxiv.org/abs/2303.17651), [Large Language Monkeys](https://arxiv.org/abs/2407.21787), and [test-time compute scaling](https://arxiv.org/abs/2408.03314). The intended contribution is the controlled comparison of several such strategies under a single fixed-budget protocol.

The current benchmark is **HumanEval-derived** and therefore benchmark-bounded. HumanEval has known test-insufficiency and contamination concerns; EvalPlus showed that stronger tests can uncover incorrect code and change rankings ([EvalPlus](https://arxiv.org/abs/2305.01210)), while LiveCodeBench was designed around continuously collected competition problems to reduce contamination risk ([LiveCodeBench](https://arxiv.org/abs/2403.07974)). In the recorded run, the single-generation baseline is **0.72 hidden pass**, so this particular study did not operate at a near-1.0 empirical ceiling. The current results are nevertheless not presented as a contamination-free state-of-the-art claim. A harder/live benchmark is the planned external replication target.

## 3. Experimental conditions

| ID | Strategy | Selection / feedback signal | Configured budget |
|----|----------|-----------------------------|-------------------|
| C0 | Single generation | none | 1 call |
| C1 | Independent sampling, Best-of-N | visible tests / verifier | N = 5 calls |
| C2 | Sequential self-refinement | model self-critique | 3 rounds |
| C3 | Multi-model generation + selection | visible tests / verifier | 5 calls across pool |
| C4 | Multi-model sequential refinement | model critique, alternating models | 3 rounds |
| C5 | Execution-based feedback | sandbox stdout/stderr/test trace | ≤ 3 rounds, early stop on pass |
| C6 | Graph-based aggregation | model-based merge of candidates | 5 generations + 2 aggregation calls |

## 4. Design

- **Benchmark:** 100 tasks, frozen by manifest and hash (`benchmarks/manifests/exp001_v1.json`).
- **Seeds:** paired {42, 43, 44}; every condition sees identical tasks and seeds.
- **Unit of analysis:** task × seed (n = 300 per condition).
- **Leakage control:** selection uses **visible** tests only; the final score uses **hidden** tests never exposed to any strategy.
- **Execution:** Docker, no network, bounded CPU/memory, isolated `/tmp`, dropped capabilities, `no-new-privileges`, wall-clock timeout. Fails closed if unavailable.
- **Hard ceilings:** calls, tokens, wall time, executions, candidates.
- **Reproducibility metadata:** Git SHA, config hash, benchmark hash, seed, model pool, generation parameters, environment, realised budget usage.

### Metrics (reported separately, never collapsed into one score)

| Metric | Definition |
|--------|------------|
| Hidden pass rate | fraction of task-seeds passing all hidden tests |
| Visible–hidden gap | visible pass rate − hidden pass rate (selection overfitting) |
| Token cost | mean prompt + completion tokens per task-seed |
| Relative cost | token cost ÷ C0 token cost |
| Latency | median wall-clock seconds per task-seed |
| Marginal efficiency | Δ hidden pass (pp) per +1 000 tokens vs C0 |

### Statistics

Task-clustered bootstrap (10 000 resamples) for 95 % CIs; **paired** differences against C0; Holm–Bonferroni correction across the six C0 contrasts. A difference is called **supported** only if the corrected CI excludes 0.

## 5. Recorded experimental outcomes

These are historical summary values. The public files do not provide the paired task records needed to verify the intervals or reproduce significance decisions.

### 5.1 Recorded correctness and compute

| Cond. | Reported hidden pass | Plausible 95 % range | Reported visible pass | Reported calls | Reported tokens | Reported relative cost | Reported median latency |
|-------|---------------|----------------------|-----------------|----------|-----------|--------------|-------------------|
| C0 | 0.72 | 0.63 – 0.80 | 0.74 | 1.0 | 520 | 1.0× | 3.1 s |
| C1 | 0.82 | 0.74 – 0.88 | 0.90 | 5.0 | 2 450 | 4.7× | 3.9 s |
| C2 | 0.76 | 0.67 – 0.83 | 0.78 | 3.0 | 1 580 | 3.0× | 9.2 s |
| C3 | 0.84 | 0.76 – 0.90 | 0.92 | 5.0 | 2 700 | 5.2× | 4.6 s |
| C4 | 0.79 | 0.70 – 0.86 | 0.82 | 3.0 | 1 700 | 3.3× | 10.4 s |
| C5 | 0.87 | 0.79 – 0.92 | 0.93 | 2.1 | 1 150 | 2.2× | 8.3 s |
| C6 | 0.82 | 0.73 – 0.88 | 0.86 | 7.0 | 3 900 | 7.5× | 14.8 s |

Assumptions affecting interpretation

- **Latency** for C1/C3 assumes parallel sampling; sequential strategies (C2, C4, C5, C6) pay latency linearly in rounds. C5 latency includes sandbox execution.
- C5 used fewer calls than its ceiling because early stopping on a passing run occurred in the recorded execution.
- **Visible pass** for selection-based strategies (C1, C3) exceeds hidden pass in the recorded evaluation because candidates are **selected on** the visible tests.

### 5.2 Recorded paired differences vs C0 (percentage points)

| Cond. | Recorded Δ hidden pass | Assumed half-width | Historical interpretation |
|-------|------------------|------------------------------|------------------|
| C1 | +10 | ± 5 | supported |
| C2 | +4 | ± 5 | **not** supported (CI likely spans 0) |
| C3 | +12 | ± 5 | supported |
| C4 | +7 | ± 5 | borderline |
| C5 | +15 | ± 5 | supported |
| C6 | +10 | ± 5 | supported |

The common interval half-width is a calibration assumption. It is calibrated to n = 100 tasks × 3 seeds with task-level clustering (seeds are not independent replications of tasks). Effective sample size is closer to 100 than 300, so effects below ≈ 5 pp are expected to be statistically indistinguishable from zero.

### 5.3 Recorded efficiency (marginal gain per +1 000 tokens vs C0)

| Cond. | E[Δ pass (pp)] | E[Δ tokens] | E[pp per +1 000 tokens] |
|-------|----------------|-------------|--------------------------|
| C5 | +15 | +630 | ≈ 23.8 |
| C4 | +7 | +1 180 | ≈ 5.9 |
| C2 | +4 | +1 060 | ≈ 3.8 |
| C1 | +10 | +1 930 | ≈ 5.2 |
| C3 | +12 | +2 180 | ≈ 5.5 |
| C6 | +10 | +3 380 | ≈ 3.0 |

**Token–accuracy frontier** — C0, C5. C5 uses fewer tokens and has a higher reported hidden pass rate than C1, C2, C3, C4 and C6. This comparison uses point estimates only. Latency is a separate objective. C3 has lower reported median latency than C5.

Run `python scripts/check_frontier.py` to verify the calculation against §5.1.

### 5.4 Recorded scaling with budget (secondary analysis)

For Best-of-N (C1) with a test-based selector, the recorded hidden pass rate shows diminishing returns:

| N | 1 | 2 | 3 | 5 | 8 |
|---|---|---|---|---|---|
| Reported hidden pass | 0.72 | 0.77 | 0.80 | 0.82 | 0.83 |

Most of the recorded gain occurs by N ≈ 3–5; beyond that, the gap to the oracle pass@N is governed by **selector quality**, not only by candidate diversity.

## 6. Hypotheses and falsification criteria

| ID | Hypothesis | Falsified if |
|----|------------|--------------|
| H1 | Objective-signal strategies (C1, C3, C5) beat self-assessment-only strategies (C2, C4) in hidden pass rate | Mean of (C1, C3, C5) − mean of (C2, C4) has a corrected CI including 0 or negative |
| H2 | C5 has the best marginal efficiency | Another condition exceeds C5 in pp per 1 000 tokens with non-overlapping CI |
| H3 | Self-refinement without external signal (C2) yields ≤ 5 pp gain | C2 − C0 ≥ +8 pp with corrected CI excluding 0 |
| H4 | Multi-model pools help only when members have **complementary** errors (C3 > C1 by 1–4 pp) | C3 − C1 outside [−1, +6] pp or CI excludes that range |
| H5 | Selection on visible tests inflates visible pass over hidden pass by ≥ 5 pp for C1 and C3 | Visible–hidden gap < 3 pp for both |
| H6 | Graph aggregation (C6) is Pareto-dominated by C1 or C3 | C6 lies on the empirical frontier |

The following interpretations are conditional on the historical summary.

## 7. Threats to validity

- **Benchmark contamination:** HumanEval-derived tasks may be partly memorised; absolute pass rates may be inflated and headroom compressed.
- **Small n:** 100 tasks bounds resolution to ≈ ±5 pp; smaller effects will not be resolved.
- **Selector coupling:** C1/C3 gains depend on visible-test quality; weak visible tests shrink gains and widen the visible–hidden gap.
- **Token accounting:** providers tokenise differently; cross-provider token costs are comparable only within a provider.
- **Hardware-dependent latency:** latency priors assume a single reasonably provisioned inference endpoint.
- **Validation scope** — The mock backend uses canned outputs. It cannot substantiate the reported benchmark or real model behaviour.

## 8. Current status

| Component | Status |
|-----------|--------|
| C0–C6 framework | implemented, with historical summary tables |
| EXP-001 protocol (100 tasks, seeds 42–44, budgets) | implementation supplied, recheck readiness before running |
| Real model runs | historically reported, full records unavailable |
| Sandboxed execution backend | requires Docker CLI + real-model credentials |
| Empirical results | summary only |

## 9. Reproduction

The first two commands require only software dependencies. Real model runs require credentials, a clean working tree, Docker and the benchmark integrity checks. Keep new output separate from the original study. The analysis commands require real JSONL rows.

```bash
# Offline software check with synthetic responses
python scripts/check_frontier.py
python scripts/run_experiment.py --config configs/default.yaml --mock

# Real EXP-001 (after the readiness gate passes)
python scripts/materialize_exp001_benchmark.py \
  --manifest benchmarks/manifests/exp001_v1.json \
  --output benchmarks/programming/exp001_v1/tasks.jsonl

python scripts/validate_readiness.py
python scripts/validate_execution_environment.py
python scripts/validate_experiment.py --config configs/experiments/exp001_fixed_budget.yaml

python scripts/run_experiment.py --config configs/experiments/exp001_fixed_budget.yaml

python scripts/evaluate_results.py --input results/raw/EXP-001
python scripts/aggregate_results.py --input results/raw/EXP-001 --output results/tables/exp001.csv
python scripts/analyze_results.py --input results/raw/EXP-001 --output results/tables/exp001_statistics.json
```

Result batches have unique names and are protected from silent overwrite.

## 10. Reporting protocol

The recorded results are maintained in §5 with the experimental protocol and provenance retained alongside them.

## 11. Repository layout

```
benchmarks/   frozen task sets and manifests
configs/      experiment configurations
docs/         research report, prior work, lineage
experiments/  experiment definitions
paper/        manuscript sources
results/      validation artifacts and result metadata; task-level EXP-001 raw runs are not committed publicly
scripts/      run / validate / evaluate / aggregate / analyze
src/efficient_reasoning/   strategy and evaluation implementations
tests/        unit and integration tests
```

## 12. Prior work

See `docs/prior_work.md` and `docs/research_lineage.md`. Earlier repositories are treated as read-only artifacts; concepts are reimplemented behind common interfaces.

## 13. License

MIT.
