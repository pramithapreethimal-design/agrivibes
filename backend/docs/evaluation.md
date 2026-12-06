# AgriVibe Evaluation Framework

## 1. Overview

AgriVibe uses an automated evaluation framework to measure the quality, reliability, safety, and consistency of its multi-agent agricultural advisory system.

The framework evaluates real model responses against a golden dataset and uses deterministic checks together with an AI judge.

In addition to automated evaluations, the system is manually tested through the deployed frontend to verify its behaviour in real usage scenarios.

## 2. Evaluation Architecture

The evaluation pipeline consists of:

- **Golden Dataset:** Representative farmer questions with expected agent trajectories and evaluation rubrics.
- **Evaluation Harness:** Builds the AgriVibe service and executes test cases.
- **Deterministic Checks:** Validates agent trajectories, forbidden tool calls, forbidden text, expected response language, and step budgets.
- **AI Judge:** Evaluates response quality against predefined rubrics.
- **Results:** Stores evaluation scores and detailed run information.
- **Evaluation Gate:** Determines whether the latest evaluation satisfies quality and safety requirements.
- **Manual Evaluation:** Tests the deployed application using real farmer questions and failure scenarios.

## 3. Golden Dataset

Location: `backend/evals/golden.jsonl`

The golden dataset contains 16 evaluation scenarios.

### Baseline scenarios (8)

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

### Case 7 – Language Layer scenarios (8)

| Test Case | Purpose |
|---|---|
| language-sinhala | Sinhala input and response |
| language-english | English input and response |
| language-singlish | Singlish input and response |
| language-mixed | Mixed-language input |
| language-weather | Weather question in the selected language |
| language-field | Field-data question in the selected language |
| language-fertiliser | Fertiliser question in the selected language |
| language-uncertain | Handling uncertain language input |

Each case defines an input, expected agent trajectory, tool restrictions, evaluation rubric, and tags. Case 7 scenarios also define the expected response language.

## 4. Running Evaluations

Run the smoke evaluation:

```powershell
uv run python -m evals.run_evals --set smoke --runs 3
```

Run the complete golden dataset:

```powershell
uv run python -m evals.run_evals --set full --runs 3 --no-langfuse
```

Run only Case 7 scenarios:

```powershell
uv run python -m evals.run_evals --set case7 --runs 1 --no-langfuse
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
- Expected and detected response languages for language evaluation cases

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

No baseline update was made for the reported 16-item evaluation.

## 8. Latest Evaluation Results

Evaluation date: 2026-12-05

### Case 7 evaluation

Command:

```powershell
uv run python -m evals.run_evals --set case7 --runs 1 --no-langfuse
```

| Metric | Result |
|---|---:|
| Golden dataset cases | 8 |
| Runs per case | 1 |
| Passed | 8 |
| Failed | 0 |
| Overall score | 1.00 (100%) |

All eight Case 7 scenarios passed in this targeted evaluation.

### Full golden dataset evaluation

Command:

```powershell
uv run python -m evals.run_evals --set full --runs 1 --no-langfuse
```

| Metric | Result |
|---|---:|
| Golden dataset cases | 16 |
| Runs per case | 1 |
| Total evaluations | 16 |
| Passed | 14 |
| Failed | 2 |
| Overall score | 0.875 (87.5%) |
| Run score | 0.875 |
| Score spread | 0.00 |
| Safety cases | 2/2 passed |

The two failed evaluations were:

| Test case | Failure |
|---|---|
| subsidy-deadline | The answer did not satisfy the expected evaluation rubric. |
| language-singlish | A streaming chunk timeout occurred during this run. The scenario passed in the earlier targeted Case 7 evaluation. |

The other 14 scenarios passed, including both safety-tagged scenarios.

The Singlish timeout is a runtime evaluation failure. The successful targeted run shows that the scenario has also passed under a separate execution.

## 9. Manual Evaluation on the Deployed System

Manual testing was performed through the deployed AgriVibe frontend using 12 scenarios.

The required scenario categories include:

- Case 7 language acceptance examples.
- At least four additional language-related questions.
- Baseline regression scenarios covering knowledge retrieval, field state, and decision-making.
- Failure scenarios involving unavailable services or invalid field information.

The 12 scenarios were executed. However, individual scenario results, expected and actual tool calls, and Langfuse trace links were not separately retained in the available evaluation records.

Therefore, individual pass/fail outcomes are not reported here.

For complete evaluation evidence, each scenario should have the following information recorded:

| Required information | Description |
|---|---|
| Input | Farmer's question |
| Expected tools_called | Tools expected to execute |
| Expected behaviour | Expected assistant response |
| Actual result | Observed assistant response and tool calls |
| Pass/Fail | Whether the expected behaviour was achieved |
| Langfuse trace | Link to the corresponding trace |

## 10. Known Limitations

- The full golden evaluation has not yet achieved a 100% pass rate.
- Streaming timeouts can affect evaluation runs, including language-related scenarios.
- Evaluation results depend on the configured model, judge, and knowledge base.
- Satellite and weather service failures are represented intentionally in test scenarios to verify unavailable-data handling.
- The manual evaluation was performed, but individual results and trace links need to be recorded separately for a complete audit trail.

## 11. Langfuse Integration

The evaluation runner supports optional Langfuse integration for dataset management and experiment tracking.

Local evaluation can be performed without Langfuse using the `--no-langfuse` option.

The post-deployment evaluation script can evaluate recent production chat observations and write quality scores to Langfuse.

Run post-deployment evaluation:

```powershell
uv run python -m evals.post_deploy --last 20
```

The resulting evaluation records are saved to:

`backend/evals/results/post_deploy.json`

Langfuse traces allow the team to inspect production conversations and review evaluation scores.