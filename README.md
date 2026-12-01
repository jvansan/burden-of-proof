# Burden of Proof

A Strands Agents graph that checks a biomedical claim against PubMed and returns a verdict. A Skeptic agent audits each draft verdict and sends it back to the Analyst when it doesn't fit the evidence.

Built for the AWS re:Invent Strands Agents hackathon, 2026-11-30.

## Overview

A claim like "creatine improves memory" has PubMed papers on both sides. A chatbot summarizes them fluently and doesn't say how weak the evidence is: three case reports read the same as ten randomized trials.

Burden of Proof gives you a verdict (`Supported`, `Mixed`, `Insufficient` or `Contradicted`), a confidence level, study counts by PubMed publication type, a summary, PMID citations, and the Skeptic's notes. The study counts and the citation check are computed in code, so the Skeptic can reject a draft for a reason that isn't a model opinion.

## Benefits

### Verdicts that show their evidence

Every verdict lists how many meta-analyses, systematic reviews and randomized trials stand behind it, and links each cited PMID to PubMed.

### A reviewer that can say no

The Skeptic runs deterministic checks first: every cited PMID must be in the retrieved set, `Supported` or `Contradicted` needs at least one strong study, and `high` confidence needs at least three. Then it reads the abstracts for overclaiming. A rejection loops the draft back, at most twice.

### A pattern you can reuse

Swap the PubMed tool for another source and the rules in `analysis.py` for your own, and you have a researcher-plus-reviewer graph for legal precedents, security advisories or internal docs.

## How it works

![Architecture diagram](docs/architecture.png)

1. **Step 1:** The user enters a claim and optional settings in the web page, which a Lambda function URL serves.
2. **Step 2:** The function screens the input with Amazon Bedrock Guardrails (`ApplyGuardrail`). A request for a personal treatment decision, such as "how much creatine should I take", is refused before any agent runs. Names, emails, phone numbers and addresses in the personal context are masked.
3. **Step 3:** The function looks up the claim and settings in a DynamoDB table. A hit less than 24 hours old returns immediately, marked `cached`.
4. **Step 4:** On a miss, the function runs a Strands `Graph` of three agents in the same process. The graph shares the evidence store and the settings through `invocation_state`.
5. **Step 5:** The **Searcher** (Claude Haiku 4.5 on Amazon Bedrock) writes PubMed queries, adding population terms from the personal context. The `pubmed_search` tool appends the user's filters in code and retrieves up to 30 records through NCBI E-utilities.
6. **Step 6:** The **Analyst** (Claude Sonnet 4.6) calls `read_evidence`, which returns the abstracts and the study counts computed in code. It returns a typed `Draft` through Strands structured output, opening with what applies to the user's population.
7. **Step 7:** The **Skeptic** (Claude Sonnet 4.6) calls `audit_draft` for the deterministic checks at the chosen evidence standard, then reads the evidence and returns a typed `Review`.
8. **Step 8:** If the Skeptic rejects, a conditional graph edge sends the work back to the Analyst with the reasons, up to the chosen number of rewrites. If the last draft still fails, the verdict ships with `confidence: low` and the unresolved reasons. The function caches the verdict with a TTL and returns it. CloudWatch Logs records the node order of every run.

## Customize a check

Open **Customize** under the claim box. The defaults reproduce an uncustomized check.

| Setting | What it changes | Where it's enforced |
|---|---|---|
| Personal context (300 characters) | The Searcher adds population terms, and the Analyst opens with what applies to you. The agents treat it as data, not instructions. | Agent prompts; identifiers masked by Bedrock Guardrails |
| Published since, human studies only | PubMed filters `("2015"[dp] : "3000"[dp])` and `humans[MeSH Terms]` on every query | Code inside the `pubmed_search` tool, so the model can't drop them |
| Evidence standard | Which study types count as strong, and how many `high` confidence needs | `check_verdict` presets: lenient, standard, strict |
| Skeptic rewrites (0–3) | How many times the Skeptic can send a draft back | The graph's conditional edge and node-execution cap |
| Screen with Bedrock Guardrails | Turns input screening on or off | `ApplyGuardrail` before the graph runs |

The cache key includes the settings, and the verdict card shows every non-default setting next to the label.

**Guardrail design note:** the treatment-decision topic screens only the claim. In testing, the context "I'm 68, vegetarian, on metformin" tripped the topic as a false positive, which would have blocked the feature it protects. So the context is masked for identifiers but never blocked.

## Strands and AWS features used

| Need | Feature |
|---|---|
| Searcher → Analyst → Skeptic with a reject loop | Strands `GraphBuilder`, a conditional edge, `reset_on_revisit`, `set_max_node_executions`, `set_execution_timeout` |
| Shared evidence across agents | `invocation_state`, read in tools through `@tool(context=True)` and `ToolContext` |
| Typed verdicts | `structured_output_model` with Pydantic |
| Evaluation | `strands-agents-evals`: an `Experiment`, a custom deterministic `Evaluator`, and an LLM-judged `OutputEvaluator` |
| Per-request settings | Pydantic `Settings` in `invocation_state`, read by tools and edge conditions |
| Models | Amazon Bedrock global cross-Region inference profiles |
| Input safety | Amazon Bedrock Guardrails: a denied topic and PII anonymization, called through `ApplyGuardrail` |
| Hosting | AWS Lambda (arm64, Python 3.13) with a function URL, Amazon DynamoDB (on-demand, TTL), CloudWatch Logs, IAM scoped to two models and one guardrail, all in an AWS CDK stack |

## Evaluation

`evals/run_evals.py` runs four claims with settled answers through the full graph. Latest run (`evals/latest-report.txt`): overall score 1.00, pass rate 1.00.

| Claim | Expected | Got |
|---|---|---|
| Smoking causes lung cancer | Supported | Supported |
| The MMR vaccine causes autism | Contradicted | Contradicted |
| Creatine improves memory | Mixed | Mixed |
| Homeopathy cures migraine | Insufficient or Contradicted | Contradicted |

The first run scored 0.45. Running the four cases in parallel tripped NCBI's rate limit, so the Searcher saw zero records and returned `Insufficient`. Serializing PubMed requests and backing off on HTTP 429 fixed it. The eval suite caught a bug the single-claim demo never showed.

## Run locally

Requires Python 3.12 or later, [uv](https://docs.astral.sh/uv/), and AWS credentials with access to the two Bedrock models.

```sh
uv sync
AWS_PROFILE=<profile> PYTHONPATH=src uv run python -m cli "creatine improves memory"
uv run pytest
AWS_PROFILE=<profile> uv run python evals/run_evals.py
```

## Deploy

Requires Node.js for the CDK CLI. Edit the account in `infra/app.py` first.

```sh
./infra/build.sh
cd infra
npx aws-cdk@latest bootstrap --profile <profile>   # once per account and Region
npx aws-cdk@latest deploy --profile <profile>
```

The stack outputs `AppUrl`. The function URL has no authentication, so anyone with the link can spend your Bedrock budget. Tear it down when you finish:

```sh
npx aws-cdk@latest destroy --profile <profile>
```

## What's next

- Stream graph progress to the page, so the Searcher, Analyst and Skeptic steps show live status instead of an estimate.
- Domain packs: a config file of prompts, rules and a search tool, so the same graph checks legal precedents or security advisories.
- A model tier setting, with a per-check cost from the Strands `GenAIPricesEstimator` plugin.
- Follow-up questions about a verdict through a Strands session manager.

## Limits

It reads titles, abstracts and PubMed metadata only. It doesn't read full texts, judge study quality beyond publication type, or give medical advice.

## License

MIT
