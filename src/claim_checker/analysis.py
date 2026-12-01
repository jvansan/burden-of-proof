from collections import Counter

from claim_checker.models import Draft, Record, Strictness

# Preset -> (strong study types, strong studies that `high` confidence needs).
PRESETS: dict[str, tuple[frozenset[str], int]] = {
    "lenient": (
        frozenset({
            "Meta-Analysis", "Systematic Review", "Randomized Controlled Trial",
            "Clinical Trial", "Controlled Clinical Trial",
        }),
        2,
    ),
    "standard": (
        frozenset({"Meta-Analysis", "Systematic Review", "Randomized Controlled Trial"}),
        3,
    ),
    "strict": (frozenset({"Meta-Analysis", "Systematic Review"}), 3),
}
STRONG_TYPES = PRESETS["standard"][0]
# "Journal Article" tags nearly every record, so it says nothing about study design.
IGNORED_TYPES = {"Journal Article"}


def count_study_types(records: list[Record]) -> dict[str, int]:
    counts: Counter[str] = Counter()
    for rec in records:
        counts.update(t for t in set(rec.pub_types) if t and t not in IGNORED_TYPES)
    return dict(counts.most_common())


def strong_count(counts: dict[str, int], strictness: Strictness = "standard") -> int:
    strong_types = PRESETS[strictness][0]
    return sum(n for t, n in counts.items() if t in strong_types)


def check_verdict(
    draft: Draft, records: list[Record], strictness: Strictness = "standard"
) -> list[str]:
    """Return the reasons to reject `draft`. An empty list means it passes."""
    reasons = []
    retrieved = {r.pmid for r in records}
    counts = count_study_types(records)
    strong = strong_count(counts, strictness)
    high_needs = PRESETS[strictness][1]

    missing = [p for p in draft.citations if p not in retrieved]
    if missing:
        reasons.append(f"Cited PMIDs were not retrieved: {', '.join(missing)}.")
    if draft.label != "Insufficient" and not draft.citations:
        reasons.append(f"Label {draft.label} has no citations.")
    if draft.label in {"Supported", "Contradicted"} and strong == 0:
        reasons.append(
            f"Label {draft.label} rests on no meta-analyses, systematic reviews or randomized trials "
            f"(strictness {strictness})."
        )
    if draft.confidence == "high" and strong < high_needs:
        reasons.append(
            f"Confidence high needs at least {high_needs} strong studies, found {strong}."
        )
    return reasons
