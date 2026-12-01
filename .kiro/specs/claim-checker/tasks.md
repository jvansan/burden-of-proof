# Tasks: Claim Checker

Time budget runs from 4:10 pm to 5:00 pm. Local CLI working by 4:40.

- [x] 1. Scaffold project with `uv init`, add `strands-agents`, `pydantic`, `boto3`, `httpx`, `pytest`, `aws-cdk-lib`. (4:10, 5 min)
- [x] 2. `pubmed.py`: esearch + efetch XML parsing into `Record`. Requirement 3, 8. (10 min)
- [x] 3. `analysis.py` with unit tests: `count_study_types`, `check_verdict`. Requirement 4, 5. (8 min)
- [x] 4. `agents.py` + `graph.py`: three agents, conditional skeptic loop capped at 2. Requirement 2, 5, 6. (12 min)
- [x] 5. `service.py` + `cli.py`: run "creatine improves memory" end to end. Requirement 1, 10. **Checkpoint 4:40.**
- [ ] 5b. `evals/run_evals.py` with `strands-agents-evals` (dev dependency): 4 claims with known labels, deterministic label-match evaluator plus `FaithfulnessEvaluator` for grounding. Screenshot the report. (8 min)
- [ ] 6. `cache.py` + DynamoDB table. Requirement 7. (6 min)
- [ ] 7. `handler.py` + `index.html`. Requirement 9. (8 min)
- [ ] 8. CDK stack, `cdk deploy`, curl smoke test. (10 min)
- [ ] 9. Screenshots (UI result, a Skeptic rejection in the notes, terminal), public GitHub repo, README with architecture diagram. (5 min)
- [ ] 10. Builder Center write-up: what, how, learned/next.

## Cut order if late

Drop 5b (evals), then drop 8's CDK in favour of a manual console deploy, then drop 6 (cache), then ship the CLI only. Never drop 3 or 4.
