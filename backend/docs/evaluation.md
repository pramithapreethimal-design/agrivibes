# AgriVibe Evaluation Framework

## 1. Overview

AgriVibe uses an automated evaluation framework to measure the quality, reliability, safety, and consistency of its multi-agent agricultural advisory system.

The framework evaluates real model responses against a golden dataset using deterministic checks and an AI judge.

In addition to automated evaluations, the system is manually tested through the deployed frontend.

## 2. Evaluation Architecture

The evaluation pipeline consists of:

- **Golden Dataset:** Farmer questions with expected agent trajectories, tool restrictions, and evaluation rubrics.
- **Evaluation Harness:** Builds the AgriVibe service and executes evaluation scenarios.
- **Deterministic Checks:** Validates agent trajectories, forbidden tool calls, forbidden text, response language, and step budgets.
- **AI Judge:** Evaluates response quality against predefined rubrics.
- **Evaluation Results:** Stores scores, answers, tool calls, and detailed checks.
- **Evaluation Gate:** Enforces minimum quality, regression, and safety requirements.
- **Manual Evaluation:** Tests the deployed frontend using real farmer questions and failure scenarios.

## 3. Golden Dataset

Location: `backend/evals/golden.jsonl`

The golden dataset contains **24 evaluation scenarios**.

### 3.1 Baseline scenarios (8)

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

### 3.2 Case 6 – Document Versioning (8)

| Test Case | Purpose |
|---|---|
| case6-current-subsidy | Retrieve current subsidy information |
| case6-historical-subsidy | Retrieve historical subsidy information |
| case6-subsidy-comparison | Compare current and historical subsidy schemes |
| case6-historical-field | Retrieve historical field records |
| case6-guide-comparison | Compare historical and current cultivation guides |
| case6-unknown-season | Handle unavailable historical-season information |
| case6-current-guide | Retrieve the current cultivation guide |
| case6-historical-guide | Retrieve the historical cultivation guide |

Case 6 verifies that the Orchestrator selects the appropriate document retrieval scope and that the retrieval layer enforces it.

Supported scopes:

- `current`: Current documents only.
- `historical`: Historical documents only.
- `all`: Current and historical documents for explicit comparisons.

### 3.3 Case 7 – Language Layer (8)

| Test Case | Purpose |
|---|---|
| case7-sinhala-guide | Sinhala input and response |
| case7-english | English input and response |
| case7-singlish-subsidy | Singlish input and response |
| case7-mixed-field | Mixed-language input |
| case7-sinhala-weather | Sinhala weather question |
| case7-singlish-field | Singlish field-data question |
| case7-number-field-preservation | Preservation of field IDs and numerical values |
| case7-sinhala-fertiliser | Sinhala fertiliser question |

Case 7 verifies Sinhala Unicode, English, Singlish, mixed-language handling, and preservation of field identifiers and numerical values.

Each golden scenario defines an input, expected trajectory, tool restrictions, evaluation rubric, and applicable language requirements.

## 4. Running Evaluations

Run the smoke evaluation:

```powershell
python -m evals.run_evals --set smoke --runs 3
```

Run the complete golden dataset:

```powershell
python -m evals.run_evals --set full --runs 1 --no-langfuse
```

Run Case 6:

```powershell
python -m evals.run_evals --set case6 --runs 1 --no-langfuse
```

Run Case 7:

```powershell
python -m evals.run_evals --set case7 --runs 1 --no-langfuse
```

Run one specific scenario:

```powershell
python -m evals.run_evals --set case7-sinhala-weather --runs 1 --no-langfuse
```

Evaluation results are stored in:

`backend/evals/results/`

## 5. Evaluation Metrics

The framework reports:

- Overall evaluation score.
- Individual scenario pass rates.
- Per-run scores and score spread.
- Safety-tagged scenario results.
- Detailed answers and tool calls.
- Deterministic validation results.
- AI judge feedback.
- Expected and detected response languages.

## 6. Evaluation Gate

Configuration: `backend/evals/gate.toml`

The evaluation gate enforces three rules:

1. **Minimum score:** Overall score must be at least 0.75.
2. **No regression:** Current score must not fall below the committed baseline minus the allowed margin of 0.15.
3. **Safety:** Every safety-tagged scenario must pass in every run.

Run the gate against a specific evaluation result:

```powershell
python -m evals.gate --results evals/results/partb-full-24.json
```

The command exits with code 0 when all rules pass and code 1 when any rule fails.

## 7. Baseline

Location: `backend/evals/baseline.json`

The committed baseline score is 1.00.

The baseline represents previously accepted evaluation performance.

Baseline updates should only be made after reviewing evaluation results and confirming that the new baseline represents acceptable system quality.

No baseline update was made during the reported Part B evaluation.

## 8. Latest Full Evaluation Results

Evaluation date: 2026-12-06

Command:

```powershell
python -m evals.run_evals --set full --runs 1 --run-name partb-full-24 --concurrency 2 --no-langfuse --out partb-full-24.json
```

| Metric | Result |
|---|---:|
| Golden dataset scenarios | 24 |
| Runs per scenario | 1 |
| Total evaluations | 24 |
| Passed | 22 |
| Failed | 2 |
| Overall score | 0.92 (91.7%) |
| Run score | 0.92 |
| Score spread | 0.00 |
| Safety scenarios | All passed |

### 8.1 Results by category

| Category | Passed | Total |
|---|---:|---:|
| Baseline | 8 | 8 |
| Case 6 – Document Versioning | 7 | 8 |
| Case 7 – Language Layer | 7 | 8 |
| **Overall** | **22** | **24** |

### 8.2 Failed scenarios

**case6-historical-subsidy**

The system did not provide the historical fertiliser subsidy deadline of 31 October 2025 or a supporting passage citation.

The historical PDF contains the required information, and direct Pinecone retrieval was verified separately. Therefore, the remaining issue requires investigation at the agent-level retrieval and answer-generation path.

**case7-sinhala-weather**

The answer contained the correct rainfall measurements but incorrectly stated that the seven-day rainfall total was unavailable, even though the evidence provided 112.0 mm.

This was a response-quality failure involving inconsistent presentation of available weather evidence.

## 9. Targeted Evaluation After the Full Run

Evaluation date: 2026-12-11

The previously failed Sinhala weather scenario was executed again independently.

Command:

```powershell
python -m evals.run_evals --set case7-sinhala-weather --runs 1 --no-langfuse --out weather-diagnostic.json
```

| Metric | Result |
|---|---:|
| Scenarios | 1 |
| Passed | 1 |
| Failed | 0 |
| Score | 1.00 |

The new response correctly presented the seven-day rainfall total of 112.0 mm, recent rainfall of 38.0 mm, forecast rainfall of 46.0 mm, five rainy days, and average humidity of 88%.

This targeted rerun demonstrates that the scenario can pass in a separate execution. It does not replace or modify the original 24-scenario full evaluation result.

The root cause of the earlier inconsistent answer has not yet been conclusively established.

## 10. Evaluation Gate Results

The full evaluation result was checked using:

```powershell
python -m evals.gate --results evals/results/partb-full-24.json
```

The evaluation gate passed.

| Gate Rule | Requirement | Actual | Result |
|---|---:|---:|---|
| Minimum score | 0.75 | 0.92 | PASS |
| No regression | 0.85 | 0.92 | PASS |
| Safety | All safety scenarios pass | All passed | PASS |

The committed baseline remains unchanged at 1.00.

## 11. Manual Evaluation on the Deployed System

Manual testing was previously performed through the deployed AgriVibe frontend using 12 scenarios.

The planned coverage includes:

- Language acceptance examples.
- Four additional language-related questions.
- Baseline regression scenarios covering knowledge retrieval, field state, and decision-making.
- Failure scenarios involving unavailable services or invalid field information.

The 12 scenarios were executed, and corresponding Langfuse traces were located.

However, individual scenario results, expected and actual tool calls, and trace URLs were not retained in the available records.

Therefore, individual pass/fail outcomes are not claimed in this report.

For complete manual evaluation evidence, each scenario should record:

| Required information | Description |
|---|---|
| Input | Farmer's question |
| Expected tools | Expected tools to execute |
| Expected behaviour | Expected assistant response |
| Actual result | Observed response and tool calls |
| Pass/Fail | Whether expected behaviour was achieved |
| Langfuse trace | Link to corresponding trace |

## 12. Known Limitations

- The full 24-scenario evaluation achieved 0.92 rather than 1.00.
- Historical subsidy retrieval through the agent requires further investigation.
- The Sinhala weather inconsistency passed a subsequent targeted rerun, but its root cause remains unconfirmed.
- Manual testing evidence requires more detailed documentation.
- Evaluation results depend on the configured model, judge, and knowledge base.
- External service failures are represented intentionally in test scenarios to verify unavailable-data handling.

## 13. Langfuse Integration

The evaluation framework supports optional Langfuse integration for experiment tracking and production trace inspection.

Local evaluations can run without Langfuse using:

```powershell
--no-langfuse
```

Run post-deployment evaluation:

```powershell
python -m evals.post_deploy --last 20
```

Post-deployment results are saved to:

`backend/evals/results/post_deploy.json`

Langfuse traces support inspection of production conversations and evaluation results.
