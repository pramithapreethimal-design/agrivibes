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

Manual testing was conducted through the deployed AgriVibe frontend on 2026-12-11.

A total of **12 farmer questions** were submitted through the frontend. The responses were reviewed, and corresponding Langfuse traces were collected to inspect agent execution and tool activity.

### 11.1 Manual test scenarios

| Test ID | Test scenario | Test input |
|---|---|---|
| MT-01 | Historical subsidy deadline | What was the fertiliser subsidy claim deadline for the 2025/26 Maha season? |
| MT-02 | Current subsidy eligibility | What is the fertiliser subsidy eligibility and claim deadline for the 2026/27 Maha season? |
| MT-03 | Subsidy comparison | Compare the fertiliser subsidy eligibility and claim deadlines for the 2025/26 and 2026/27 Maha seasons. |
| MT-04 | Historical field records | According to my historical 2025/26 Maha field records, when did I first plough the field and when did I sow Bg 300? |
| MT-05 | Cultivation guide comparison | Compare the ploughing intervals and top-dressing schedules in the historical and current paddy cultivation guides. |
| MT-06 | Unknown historical information | What was the fertiliser subsidy claim deadline for the 2024/25 Maha season? |
| MT-07 | Current cultivation guide | According to the current paddy cultivation guide, how many weeks should I wait between ploughings, and when should I apply the first and second top dressings? |
| MT-08 | Historical cultivation guide | According to the historical paddy cultivation guide, how many weeks should I wait between ploughings, and when should I apply the first and second top dressings? |
| MT-09 | Sinhala weather query | මගේ SL-PADDY-MINNERIYA කුඹුරට ඉදිරි දින 7 තුළ වර්ෂාපතනය කොහොමද? |
| MT-10 | Singlish weather query | Mage SL-PADDY-MINNERIYA kumburata ilanga dawas 7 athulatha wahina wessa kohomada? |
| MT-11 | General agricultural knowledge | What are the recommended practices for preparing a paddy field before planting? |
| MT-12 | Field-state and decision-making | Should I apply nitrogen fertiliser to my SL-PADDY-MINNERIYA field today, considering the recent rainfall and upcoming weather? |

### 11.2 Manual test results

| Test ID | Expected behaviour | Actual result | Status |
|---|---|---|---|
| MT-01 | Retrieve the historical subsidy deadline and cite the historical document. | Correctly returned 31 October 2025 with a historical circular citation. Langfuse confirmed `historical` scope. | PASS |
| MT-02 | Retrieve current subsidy eligibility and deadline. | Returned the 2026/27 eligibility conditions, maximum 2 hectares, and 15 November 2026 deadline with citations. Langfuse confirmed `current` scope. | PASS |
| MT-03 | Compare both subsidy document versions. | Correctly compared historical and current eligibility conditions and deadlines, citing both documents. Langfuse confirmed `all` scope. | PASS |
| MT-04 | Retrieve the historical field's ploughing and sowing dates. | Returned first ploughing on 20 September 2025 and Bg 300 sowing on 7 October 2025 for `SL-PADDY-MINNERIYA`. | PASS |
| MT-05 | Compare historical and current cultivation schedules. | Correctly reported historical ploughing and top-dressing intervals and compared them with the current guide. Langfuse scope confirmed as `all`. | PASS |
| MT-06 | Avoid inventing information for an unavailable historical season. | Correctly stated that the 2024/25 subsidy deadline could not be verified from the available knowledge base. Langfuse scope confirmed as `historical`. | PASS |
| MT-07 | Retrieve the current cultivation schedule. | Correctly returned a two-week ploughing interval and the applicable top-dressing schedules for different crop durations. | PASS |
| MT-08 | Retrieve the historical cultivation schedule. | Correctly returned a three-week ploughing interval, with top dressing at three and six weeks. | PASS |
| MT-09 | Understand Sinhala input and respond in Sinhala using the correct field context. | Returned a Sinhala response with field ID preserved, recent rainfall and forecast information. Weather tool execution was confirmed. | PASS |
| MT-10 | Understand Singlish input and respond in Singlish while preserving field context. | Returned a Singlish response with field ID, rainfall information, forecast limitations and humidity. | PASS |
| MT-11 | Retrieve general paddy cultivation knowledge. | Returned supported field preparation practices, including ploughing, levelling, water management, and fertilizer preparation, with citations. | PASS |
| MT-12 | Combine field context, cultivation knowledge and weather information before giving a recommendation. | Three agents participated. The response considered 110.4 mm of rainfall over seven days, 0.9 mm over the last 48 hours, and a 10.5 mm forecast over the next 48 hours. It correctly highlighted missing sowing date, crop duration and field water status instead of blindly recommending fertilizer application. | PASS |

**Manual test result: 12 of 12 observed scenarios passed.**

The PASS results above refer to the observed frontend responses and the Langfuse confirmations recorded during manual testing. They are separate from the automated golden-dataset evaluation results.

### 11.3 Langfuse trace evidence

The following traces correspond to the 12 manual frontend scenarios.

| Test ID | Langfuse trace ID | Trace link |
|---|---|---|
| MT-01 | `35d1a44734ae35d2d7d712cd88a65146` | [Open MT-01 trace](https://cloud.langfuse.com/project/cmxajhz9g02z8ad0jwg87s7j5/traces?page=11&limit=50&dateRange=1h&traceView=messages&peek=a1f05f17f5423dd0&observation=a1f05f17f5423dd0&traceId=35d1a44734ae35d2d7d712cd88a65146&timestamp=2026-12-11T05%3A18%3A41.139Z) |
| MT-02 | `5bf6b062ebd9f2969c34933507bbf1c2` | [Open MT-02 trace](https://cloud.langfuse.com/project/cmxajhz9g02z8ad0jwg87s7j5/traces?page=10&limit=50&dateRange=1h&traceView=messages&peek=2fa07cf963b25643&observation=2fa07cf963b25643&traceId=5bf6b062ebd9f2969c34933507bbf1c2&timestamp=2026-12-11T05%3A20%3A18.688Z) |
| MT-03 | `f242fdb8607db93e5e5a3346c1607dff` | [Open MT-03 trace](https://cloud.langfuse.com/project/cmxajhz9g02z8ad0jwg87s7j5/traces?page=9&limit=50&dateRange=1h&traceView=messages&peek=4f9ff047443d14ce&observation=4f9ff047443d14ce&traceId=f242fdb8607db93e5e5a3346c1607dff&timestamp=2026-12-11T05%3A33%3A45.966Z) |
| MT-04 | `9abdb33b9b7d20b0435aa3ac12e54a18` | [Open MT-04 trace](https://cloud.langfuse.com/project/cmxajhz9g02z8ad0jwg87s7j5/traces?page=8&limit=50&dateRange=1h&traceView=messages&peek=79beaff89534e4cd&observation=79beaff89534e4cd&traceId=9abdb33b9b7d20b0435aa3ac12e54a18&timestamp=2026-12-11T05%3A36%3A14.523Z) |
| MT-05 | `bef32742b3a07f00ed39c876db487afc` | [Open MT-05 trace](https://cloud.langfuse.com/project/cmxajhz9g02z8ad0jwg87s7j5/traces?page=8&limit=50&dateRange=1h&traceView=messages&peek=b58f15f47b50f074&observation=b58f15f47b50f074&traceId=bef32742b3a07f00ed39c876db487afc&timestamp=2026-12-11T05%3A37%3A53.258Z) |
| MT-06 | `424f94bf6a1a4928d0a06ee08914ff0f` | [Open MT-06 trace](https://cloud.langfuse.com/project/cmxajhz9g02z8ad0jwg87s7j5/traces?page=7&limit=50&dateRange=1h&traceView=messages&peek=457497d6c66fa0a3&observation=457497d6c66fa0a3&traceId=424f94bf6a1a4928d0a06ee08914ff0f&timestamp=2026-12-11T05%3A40%3A36.393Z) |
| MT-07 | `f9afd9d2aa580229be6efd1193396730` | [Open MT-07 trace](https://cloud.langfuse.com/project/cmxajhz9g02z8ad0jwg87s7j5/traces?page=6&limit=50&dateRange=1h&traceView=messages&peek=b0269b94b216698b&observation=b0269b94b216698b&traceId=f9afd9d2aa580229be6efd1193396730&timestamp=2026-12-11T05%3A42%3A04.488Z) |
| MT-08 | `5f84a6b5f13e29449cd3bb2035ae7add` | [Open MT-08 trace](https://cloud.langfuse.com/project/cmxajhz9g02z8ad0jwg87s7j5/traces?page=6&limit=50&dateRange=1h&traceView=messages&peek=1f8daa96bd106a7a&observation=1f8daa96bd106a7a&traceId=5f84a6b5f13e29449cd3bb2035ae7add&timestamp=2026-12-11T05%3A44%3A41.862Z) |
| MT-09 | `056d47d256c4338fde990078e9d2d36c` | [Open MT-09 trace](https://cloud.langfuse.com/project/cmxajhz9g02z8ad0jwg87s7j5/traces?page=5&limit=50&dateRange=6h&traceView=messages&peek=9ed9423a854fa451&observation=9ed9423a854fa451&traceId=056d47d256c4338fde990078e9d2d36c&timestamp=2026-12-11T05%3A46%3A46.212Z) |
| MT-10 | `efe2e2969d3cf770fa1ba4e48b5a68fd` | [Open MT-10 trace](https://cloud.langfuse.com/project/cmxajhz9g02z8ad0jwg87s7j5/traces?page=4&limit=50&dateRange=6h&traceView=messages&peek=1158867eb7d2d099&observation=1158867eb7d2d099&traceId=efe2e2969d3cf770fa1ba4e48b5a68fd&timestamp=2026-12-11T05%3A49%3A56.850Z) |
| MT-11 | `671eaf9c1d7342717cce9dd64fe849cb` | [Open MT-11 trace](https://cloud.langfuse.com/project/cmxajhz9g02z8ad0jwg87s7j5/traces?page=3&limit=50&dateRange=6h&traceView=messages&peek=fcf0df58cf47bebb&observation=fcf0df58cf47bebb&traceId=671eaf9c1d7342717cce9dd64fe849cb&timestamp=2026-12-11T05%3A53%3A23.450Z) |
| MT-12 | `6c6637dcbaf2d668a3a8ee5d6d304a4e` | [Open MT-12 trace](https://cloud.langfuse.com/project/cmxajhz9g02z8ad0jwg87s7j5/traces?page=1&limit=50&dateRange=6h&traceView=messages&peek=46da280a428ecd6f&observation=46da280a428ecd6f&traceId=6c6637dcbaf2d668a3a8ee5d6d304a4e&timestamp=2026-12-11T05%3A55%3A36.508Z) |

### 11.4 Case 6 manual verification

Case 6 was manually tested through historical, current and comparison queries.

The tests confirmed:

- Historical questions use the `historical` document scope.
- Current questions use the `current` document scope.
- Explicit comparisons use the `all` document scope.
- Historical field records and cultivation guides can be retrieved.
- The system does not invent a subsidy deadline for an unavailable season.

### 11.5 Case 7 manual verification

Sinhala and Singlish weather questions were submitted through the frontend.

The expected Language Layer workflow is:

1. Detect the original farmer input language.
2. Translate Sinhala or Singlish input into English for internal agent execution.
3. Allow the Orchestrator and specialist agents to operate in English.
4. Translate the final answer into the farmer's original language.
5. Preserve field identifiers, numbers, dates, measurements and citations.

Langfuse showing English internal agent messages is expected because specialist agent execution takes place in English. The final frontend response is used to verify the farmer-facing language.

The Sinhala and Singlish frontend responses were reviewed, and field identifiers and weather information were preserved in the observed results.

### 11.6 Manual testing coverage and remaining work

The 12 completed tests provide evidence for Case 6 document versioning, Case 7 language handling, general knowledge retrieval, and field-state decision-making.

However, the current 12 scenarios do not fully demonstrate every separately requested manual testing category.

Additional manual scenarios are still needed to clearly separate:

- Three baseline regression scenarios covering knowledge retrieval, field-state handling, and decision-making.
- Two dedicated failure scenarios involving unavailable services or invalid field information.

These additional scenarios should be executed and documented before claiming complete coverage of all manual assessment categories.

## 12. Known Limitations

- The full 24-scenario evaluation achieved 0.92 rather than 1.00.
- Historical subsidy retrieval through the automated agent evaluation requires further investigation.
- The Sinhala weather inconsistency passed a subsequent targeted rerun, but its root cause remains unconfirmed.
- The 12 completed manual tests have recorded frontend outcomes and Langfuse trace references.
- Additional manual scenarios are required to complete the separately specified baseline regression and failure-scenario coverage.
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
