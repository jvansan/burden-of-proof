# Burden of Proof

An agent that checks a biomedical claim against PubMed and returns a verdict. A second agent, the Skeptic, audits the first agent's draft and sends it back when the draft doesn't match the evidence.

Built for the AWS re:Invent Strands Agents hackathon, 2026-11-30.

> **Status:** in progress. The design is in [`.kiro/specs/claim-checker/`](.kiro/specs/claim-checker/). This README describes the target build and will be updated with screenshots when it runs.

## The problem

A claim like "creatine improves memory" has PubMed papers on both sides. A chatbot summarizes them fluently and doesn't say how weak the evidence is. A verdict that rests on three case reports reads the same as one backed by ten randomized trials.

## What it does

You enter a claim. You get back:

- A verdict: `Supported`, `Mixed`, `Insufficient`, or `Contradicted`.
- A confidence level: `low`, `moderate`, or `high`.
- Study counts by PubMed publication type (meta-analysis, randomized controlled trial, case report, and so on).
- A summary and PMID citations that link to PubMed.
- The Skeptic's notes, including why it rejected an earlier draft.

## How it works

```
Browser ──► Lambda function URL
              ├─ DynamoDB cache lookup
              └─ Strands Graph
                   Searcher ─► Analyst ─► Skeptic
                                 ▲           │ reject (at most 2 times)
                                 └───────────┘
              Searcher ──► PubMed E-utilities
              Agents   ──► Amazon Bedrock (Claude)
```

1. **Searcher** turns the claim into a PubMed query and retrieves up to 30 records.
2. **Analyst** counts studies by publication type in code, then drafts the verdict.
3. **Skeptic** rejects the draft if a cited PMID wasn't retrieved, or if the label contradicts the counts (for example `Supported` with no randomized trials or meta-analyses). A rejection sends the draft back to the Analyst with the reasons.

The counts and citation checks are plain Python, so a rejection is deterministic and not a model opinion.

## AWS services

AWS Lambda (function URL), Amazon Bedrock, Amazon DynamoDB, Amazon CloudWatch Logs, AWS IAM. Agents use [Strands Agents](https://strandsagents.com).

## Run locally

Requires Python 3.12 or later, [uv](https://docs.astral.sh/uv/), and AWS credentials with Bedrock model access.

```sh
uv sync
AWS_PROFILE=<your-profile> uv run python -m cli "creatine improves memory"
```

## Deploy

```sh
cd infra
uv run cdk deploy
```

The demo function URL has no authentication. Delete the stack when you finish.

## Limits

It reads titles, abstracts and PubMed metadata only. It doesn't read full texts, judge study quality beyond publication type, or give medical advice.

## License

MIT
