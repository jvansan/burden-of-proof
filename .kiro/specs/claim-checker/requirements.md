# Requirements: Claim Checker

A Strands agent that checks a biomedical claim against PubMed and returns an evidence-based verdict. Deadline: 5:00 pm PST, 2026-11-30.

## User story

As a person who reads a health or biomedical claim, I enter it in a web page and get a verdict with study counts and citations, so I can judge how well the literature supports it.

## Acceptance criteria (EARS)

1. WHEN a user submits a claim of 5 to 300 characters, THE SYSTEM SHALL return a JSON verdict within 120 seconds.
2. THE verdict SHALL contain: `label` (`Supported` | `Mixed` | `Insufficient` | `Contradicted`), `confidence` (`low` | `moderate` | `high`), `summary` (string), `study_counts` (object keyed by PubMed publication type), `citations` (list of PMIDs), and `skeptic_notes` (list of strings).
3. THE Searcher SHALL query PubMed E-utilities (`esearch` + `efetch`) and retrieve up to 30 records, each with PMID, title, year, abstract and publication types.
4. THE Analyst SHALL compute `study_counts` from the retrieved records' publication types in code, not by model estimate.
5. THE Skeptic SHALL reject a draft verdict WHEN any cited PMID is absent from the retrieved set, OR the label contradicts the counts (for example `Supported` with zero RCTs or meta-analyses).
6. WHEN the Skeptic rejects a draft, THE SYSTEM SHALL re-run the Analyst with the rejection reasons, at most 2 times. After that it SHALL return the last draft with `confidence: low` and the unresolved reasons in `skeptic_notes`.
7. WHEN a normalized claim was checked within the last 24 hours, THE SYSTEM SHALL return the stored verdict from DynamoDB without calling PubMed or Bedrock, and mark `cached: true`.
8. WHEN PubMed returns zero records, THE SYSTEM SHALL return `Insufficient` without calling the model.
9. THE web UI SHALL show the label, confidence, counts, summary, citations (linked to pubmed.ncbi.nlm.nih.gov) and Skeptic notes.
10. THE same agent code SHALL run from a local CLI and from the Lambda handler.

## Out of scope

Auth, user accounts, full-text PDF parsing, non-biomedical sources, streaming UI.
