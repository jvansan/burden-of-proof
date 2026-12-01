# Requirements: Customization

Let users tune a check to their situation and evidence standards. Deadline: 5:00 pm PST, 2026-11-30.

## Acceptance criteria (EARS)

1. THE `POST /check` body SHALL accept an optional `settings` object. A missing `settings` SHALL behave exactly as today.
2. **Personal context.** WHEN `settings.context` (0 to 300 characters) is set, THE Searcher SHALL add population terms to its queries, AND THE Analyst SHALL open its summary with what the evidence says for that population. THE agents SHALL treat the context as data, never as instructions.
3. **Source filters.** WHEN `settings.humans_only` is true, every PubMed query SHALL include `humans[MeSH Terms]`. WHEN `settings.since_year` is set (1950 to 2026), every query SHALL be limited to publication dates from that year on. Code SHALL append both filters inside the `pubmed_search` tool, so the model can't drop them.
4. **Strictness.** `settings.strictness` SHALL be `lenient`, `standard` (default) or `strict`, and SHALL set the rules in `check_verdict`:
   | Preset | Strong study types | `high` confidence needs |
   |---|---|---|
   | lenient | Meta-Analysis, Systematic Review, Randomized Controlled Trial, Clinical Trial, Controlled Clinical Trial | 2 strong |
   | standard | Meta-Analysis, Systematic Review, Randomized Controlled Trial | 3 strong |
   | strict | Meta-Analysis, Systematic Review | 3 strong |
   `Supported` and `Contradicted` SHALL need at least 1 strong study under every preset.
5. **Skeptic intensity.** `settings.max_rewrites` (0 to 3, default 2) SHALL cap the Skeptic's rejection loop.
6. **Guardrail.** WHEN `settings.guardrail` is true (default) and the `GUARDRAIL_ID` environment variable is set, THE SYSTEM SHALL screen the claim and context with Amazon Bedrock `ApplyGuardrail` before the graph runs.
   - IF the guardrail blocks a personal treatment-decision request, THE SYSTEM SHALL return a verdict with `blocked: true`, `label: Insufficient`, `confidence: low`, and the guardrail's message as `summary`, without calling PubMed or running the graph. Blocked results SHALL NOT be cached.
   - Names, emails, phone numbers, addresses and SSNs in the context SHALL be masked before any agent sees them. Age, diet, conditions and medications SHALL pass through.
7. THE cache key SHALL include the settings, so different settings never share a cached verdict.
8. THE verdict SHALL echo the applied `settings`, and THE UI SHALL show them next to the label.
9. THE UI SHALL offer the settings in a collapsible panel with defaults that match today's behavior.
