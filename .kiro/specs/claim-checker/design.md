# Design: Claim Checker

## Architecture

```
Browser ──► Lambda Function URL (handler.py)
              ├─ GET /      → index.html
              └─ POST /check → check_claim()
                                 ├─ DynamoDB cache lookup (key: sha256(normalized claim))
                                 ├─ Strands Graph:
                                 │    searcher ─► analyst ─► skeptic
                                 │                  ▲           │ reject (≤2×, conditional edge)
                                 │                  └───────────┘
                                 └─ DynamoDB put (TTL 24 h)
            Searcher tool ──► PubMed E-utilities (HTTPS)
            Agents        ──► Amazon Bedrock (Claude)
```

AWS services: Lambda (function URL), Bedrock, DynamoDB, CloudWatch Logs, IAM.

## Components

| File | Role |
|---|---|
| `src/claim_checker/pubmed.py` | `search_pubmed(query, max_records)` using `esearch` then `efetch` (XML). Returns `list[Record]`. No model. |
| `src/claim_checker/analysis.py` | `count_study_types(records)` and `check_verdict(draft, records)`. Pure functions, unit-tested. The Skeptic's hard checks live here. |
| `src/claim_checker/agents.py` | Strands agents: Searcher (turns the claim into a PubMed query, calls the `search_pubmed` tool), Analyst (drafts the verdict from records and counts, structured output), Skeptic (calls `check_verdict`, adds judgment notes). |
| `src/claim_checker/graph.py` | Strands `GraphBuilder` wiring. Conditional edge skeptic→analyst while `rejected` and `loops < 2`. |
| `src/claim_checker/cache.py` | DynamoDB get/put, normalization (lowercase, collapse whitespace, strip trailing punctuation). |
| `src/claim_checker/service.py` | `check_claim(claim)`: validation, cache, graph, cache write. |
| `src/cli.py` | `python -m cli "claim"`. |
| `src/handler.py` | Lambda entry point plus `index.html` serving. |
| `infra/` | CDK (Python) stack: table, function, function URL, role with `bedrock:InvokeModel*` and table access. |

## Design decisions

- **Counts and citation checks are code, not model output.** This makes the Skeptic's rejections deterministic and demoable. The model supplies judgment only for the label, summary and confidence.
- **Models:** `global.anthropic.claude-sonnet-4-6` for Analyst and Skeptic, `global.anthropic.claude-haiku-4-5-20251001-v1:0` for Searcher. Verified present in the account via `list-inference-profiles`.
- **Region:** `us-west-2` (the `jvansan` profile default). Account `536336679493`.
- **Structured output:** Analyst returns a Pydantic `Verdict` through Strands structured output.
- **PubMed etiquette:** send `tool` and `email` parameters, keep to 3 requests/second without a key.
- **Lambda packaging:** `uv`-built zip via CDK `Code.from_asset` with bundling, arm64, 1024 MB, 120 s timeout. The function URL uses `AuthType NONE` for the demo. Note this in the write-up.
- **Cache table:** partition key `claim_hash`, TTL attribute `expires_at`, on-demand billing.

## Testing

- Unit: `count_study_types`, `check_verdict` (each rejection rule), `normalize`.
- Integration (manual): CLI on "creatine improves memory" and on a nonsense claim.
- Smoke: `curl` against the deployed function URL.
