# Efficient Reasoning in Language Models

## Research Question

Does execution feedback improve code-generation accuracy compared with other inference-time reasoning strategies, and how much additional computation does it require?

## Methods

- **C0 — Single generation:** Generate one solution with no feedback.
- **C1 — Best-of-N:** Generate four independent solutions and select using visible tests.
- **C2 — Self-refinement:** Ask the same model to revise its previous solution for three rounds, without test feedback.
- **C3 — Multi-model selection:** Generate one solution from each of two models and select using visible tests.
- **C4 — Multi-model chain:** Have a second model revise the first model's solution.
- **C5 — Execution feedback:** Run visible tests and give the pass count to the model for up to three attempts.
- **C6 — Graph aggregation:** Generate four solutions and select the most text-similar candidate using a TF-IDF cosine-similarity graph.

Visible tests can guide C1, C3, and C5. Hidden tests are used only for final evaluation and are never included in model prompts.

## Experimental Setup

The repository includes 100 HumanEval-derived tasks in `benchmarks/programming/exp001_v1/tasks.jsonl`. Solutions and tests run in Docker containers with no network access, limited memory, CPU time, and process count. Model calls use the OpenAI-compatible Chat Completions API.

Set `OPENAI_API_KEY` before running. `MODEL_NAME`, `SECONDARY_MODEL_NAME`, and `OPENAI_BASE_URL` can be set in the environment. The default experiment uses all seven methods and makes real, potentially billable API calls.

`MAX_TOKENS` is the maximum output allowed for one model call, not tokens the model must consume or a total experiment limit. CSV token counts sum the actual input and output usage reported by the provider for every call in a problem-method run.

## Results

These are historical reported hidden-test pass rates from the original study, not results reproduced by this rewrite. The original task-level raw experiment CSV files are not available in the repository.

| Method | Historical hidden-test pass rate | Historical token cost relative to C0 |
|---|---:|---:|
| C0 | 72% | — |
| C1 | 82% | — |
| C2 | 76% | — |
| C3 | 84% | — |
| C4 | 79% | — |
| C5 | 87% | Approximately 2.2× |
| C6 | 82% | — |

New measurements are saved to `results/results.csv`. The three plots are generated from that CSV; historical values are not inserted into new result files.

## How to Run

Install the plotting dependency with `pip install -r requirements.txt`, set `OPENAI_API_KEY`, then run:

```bash
python main.py --limit 5
python main.py --limit 100
python plot.py
```

Use `python main.py --limit 5 --method C0` to run a single method. Results are appended to the CSV file.

## Limitations

The benchmark is HumanEval-derived and may be affected by contamination and limited test coverage. Provider token counts and model behavior can change over time. The historical summary cannot be independently recomputed without the original raw runs; only new executions produce reproducible CSV measurements.

## References

- Chen et al. “Evaluating Large Language Models Trained on Code.” arXiv:2107.03374, 2021.
- Madaan et al. “Self-Refine: Iterative Refinement with Self-Feedback.” arXiv:2303.17651, 2023.
