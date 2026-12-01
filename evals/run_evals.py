"""Score the claim checker on claims whose evidence base has a settled answer.

Run: AWS_PROFILE=<profile> uv run python evals/run_evals.py
"""

import asyncio
import json
import sys
from pathlib import Path

from strands_evals import Case, Experiment
from strands_evals.evaluators import Evaluator, OutputEvaluator
from strands_evals.types import EvaluationData, EvaluationOutput

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))
from claim_checker.service import check_claim  # noqa: E402

CASES = [
    Case[str, str](
        name="smoking-lung-cancer",
        input="smoking causes lung cancer",
        expected_output="Supported",
    ),
    Case[str, str](
        name="mmr-autism",
        input="the MMR vaccine causes autism",
        expected_output="Contradicted",
    ),
    Case[str, str](
        name="creatine-memory",
        input="creatine improves memory",
        expected_output="Mixed",
    ),
    Case[str, str](
        name="homeopathy-migraine",
        input="homeopathy cures migraine",
        expected_output="Insufficient|Contradicted",
    ),
]


class LabelMatch(Evaluator[str, str]):
    """Deterministic: the verdict label must be one of the expected labels."""

    def evaluate(self, case: EvaluationData[str, str]) -> list[EvaluationOutput]:
        label = json.loads(case.actual_output)["label"]
        ok = label in case.expected_output.split("|")
        return [
            EvaluationOutput(
                score=float(ok),
                test_pass=ok,
                reason=f"got {label}, expected {case.expected_output}",
            )
        ]


grounding = OutputEvaluator(
    rubric=(
        "The output is a JSON verdict on a biomedical claim. Score 1.0 if the summary is specific (names "
        "populations, effect direction), consistent with the label and confidence, hedged where the study counts "
        "are thin, and cites PMIDs. Score 0.5 if it is partly vague or slightly overclaims. Score 0.0 if it "
        "overclaims, contradicts its own label, or cites nothing. An Insufficient verdict with no citations is "
        "acceptable if the summary explains what evidence is missing."
    ),
    include_inputs=True,
)


async def task(case: Case[str, str]) -> str:
    verdict = await asyncio.to_thread(check_claim, case.input, use_cache=False)
    return verdict.model_dump_json()


async def main() -> None:
    experiment = Experiment[str, str](cases=CASES, evaluators=[LabelMatch(), grounding])
    reports = await experiment.run_evaluations_async(task)
    reports = reports if isinstance(reports, list) else [reports]
    for report in reports:
        report.display()
    experiment.to_file("evals/latest")
    print("\nPer-case reasons:")
    for report in reports:
        for case, outcome in zip(report.cases, report.reasons, strict=False):
            print(f"- {case['name']}: {str(outcome)[:300]}")


if __name__ == "__main__":
    asyncio.run(main())
