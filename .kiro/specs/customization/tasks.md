# Tasks: Customization

Start 4:36 pm. Workstreams A, B and C run in parallel; integrate at 4:48.

- [x] A1. Guardrail resource, Lambda env and IAM in `infra/app.py`. Requirement 6.
- [x] A2. `guardrail.py` `screen()` with a unit test (stubbed client) and a live check against the deployed guardrail: a treatment-decision request blocks, "I'm 68, vegetarian, on metformin" passes, a name and email are masked. Requirement 6.
- [x] A3. Deploy the infra change.
- [x] B1. `Settings` and `Verdict` fields. Requirement 1, 8.
- [x] B2. Strictness presets in `check_verdict`, with tests. Requirement 4.
- [x] B3. PubMed filters in `pubmed_search`, with a test of the query builder. Requirement 3.
- [x] B4. Context in the graph task and agent prompts; `build_graph(max_rewrites)`. Requirement 2, 5.
- [x] B5. Service: guardrail screening, settings-aware cache key. Handler parses `settings`. Evals call updated. Requirement 6, 7.
- [x] C1. Settings panel and settings chips in the verdict card. Blocked verdict view. Requirement 8, 9.
- [x] D1. Integrate, run tests, redeploy, smoke test with and without settings, and a blocked request.
- [x] D2. README: customization section.
