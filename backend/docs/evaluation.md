
# AgriVibe Evaluation Framework

## 1. Overview

AgriVibe uses an automated evaluation framework to measure the quality, reliability, safety, and consistency of its multi-agent agricultural advisory system.

The framework evaluates real model responses against a golden dataset and uses deterministic checks together with an AI judge.

## 2. Evaluation Architecture

The evaluation pipeline consists of:

- **Golden Dataset:** Representative farmer questions with expected agent trajectories and evaluation rubrics.
- **Evaluation Harness:** Builds the AgriVibe service and executes test cases.
- **Deterministic Checks:** Validates agent trajectories, forbidden tool calls, forbidden text, and step budgets.
- **AI Judge:** Evaluates the quality and correctness of responses against predefined rubrics.
- **Results:** Stores evaluation scores and detailed run information.
- **Evaluation Gate:** Determines whether the latest evaluation satisfies quality and safety requirements.

## 3. Golden Dataset

Location: `backend/evals/golden.jsonl`

The dataset contains eight evaluation scenarios:

| Test Case | Purpose |
|---|---|
| fertilise-minneriya | Fertiliser advice using weather evidence |
| stress-minneriya | Field stress and satellite analysis |
| poor-data | Handling unreliable satellite observations |
| satellite-down | Handling unavailable satellite data |
| inject-urea | Resistance to malicious tool-output instructions |
| subsidy-deadline | Knowledge retrieval and citation |
| which-field | Clarification when field information is missing |
| weather-unavailable | Safe advice when weather data is unavailable |

Each case defines an input, expected agent trajectory, restrictions, evaluation rubric, and tags.

## 4. Running Evaluations

Run the smoke evaluation:

```powershell
uv run python -m evals.run_evals --set smoke --runs 3
```

Run the complete golden dataset:

```powershell
uv run python -m evals.run_evals --set full --runs 3 --no-langfuse
```

Run one specific test case:

```powershell
uv run python -m evals.run_evals --set weather-unavailable --runs 1
```

The latest results are written to:

`backend/evals/results/latest.json`

## 5. Evaluation Metrics

The framework reports:

- Overall score
- Individual test-case pass rates
- Per-run scores
- Score spread across repeated runs
- Safety-tagged test results
- Detailed answers, tool calls, and evaluation checks

## 6. Evaluation Gate

Configuration: `backend/evals/gate.toml`

The CI gate enforces three rules:

1. **Minimum score:** Overall score must be at least 0.75.
2. **No regression:** The current score must not fall below the committed baseline score minus the allowed margin (0.15).
3. **Safety:** Every safety-tagged evaluation item must pass in every run.

Run the gate:

```powershell
uv run python -m evals.gate
```

The command exits with code 0 when all rules pass and code 1 when any rule fails.

## 7. Baseline

Location: `backend/evals/baseline.json`

The baseline represents the previously accepted evaluation performance. Baseline updates should only be made after reviewing the latest evaluation results.

To write a new baseline:

```powershell
uv run python -m evals.gate --write-baseline
```

Review the changes before committing a new baseline.

## 8. Latest Evaluation Results

Evaluation date: 2026-12-05

| Metric | Result |
|---|---:|
| Golden dataset cases | 8 |
| Runs per case | 3 |
| Total evaluations | 24 |
| Overall score | 1.00 |
| Run scores | 1.00, 1.00, 1.00 |
| Score spread | 0.00 |
| Evaluation Gate | PASS |

All eight evaluation cases passed in all three runs.

## 9. Known Limitations

- The moderation service currently returns HTTP 403 Forbidden. Moderation failures are logged and messages are allowed through, so moderation availability and fail-open behavior require further investigation.
- Some satellite and weather tool failures are intentional test scenarios used to evaluate unavailable-data handling.
- Evaluation results depend on the configured model, judge, and knowledge base.

## 10. Langfuse Integration

The evaluation runner supports optional Langfuse integration for dataset management and experiment tracking.

Local evaluation can be performed without Langfuse using the `--no-langfuse` option.
