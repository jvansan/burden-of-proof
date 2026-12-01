import logging

from claim_checker import cache
from claim_checker.agents import RunState
from claim_checker.analysis import check_verdict, count_study_types
from claim_checker.graph import analyst_runs, build_graph, structured
from claim_checker.models import Verdict

logger = logging.getLogger(__name__)


def check_claim(claim: str, use_cache: bool = True) -> Verdict:
    claim = " ".join(claim.split())
    if not 5 <= len(claim) <= 300:
        raise ValueError("Claim must be 5 to 300 characters.")

    if use_cache and (hit := cache.get(claim)):
        return hit.model_copy(update={"cached": True})

    run = RunState()
    graph = build_graph()
    result = graph(f"Claim: {claim}", invocation_state={"run": run})
    records = run.record_list
    counts = count_study_types(records)

    draft = structured(result, "analyst")
    review = structured(result, "skeptic")
    rewrites = analyst_runs(result) - 1
    notes = [f"Searched PubMed: {q}" for q in run.queries]
    if rewrites:
        notes.append(f"The skeptic rejected {rewrites} earlier draft(s) before this one.")

    if draft is None or not records:
        verdict = Verdict(label="Insufficient", confidence="low", citations=[], study_counts=counts,
                          summary="PubMed returned no usable evidence for this claim.", skeptic_notes=notes)
    else:
        verdict = Verdict(**draft.model_dump(), study_counts=counts, skeptic_notes=notes)
        if review:
            verdict.skeptic_notes += review.notes
        unresolved = check_verdict(draft, records)
        if (review and review.reject) or unresolved:
            verdict.confidence = "low"
            verdict.skeptic_notes += [f"Unresolved: {r}" for r in unresolved]
            verdict.skeptic_notes.append("The skeptic still rejected the final draft, so confidence is low.")

    logger.info("claim=<%s> label=<%s> nodes=<%s>", claim, verdict.label,
                [n.node_id for n in result.execution_order])
    if use_cache:
        cache.put(claim, verdict)
    return verdict
