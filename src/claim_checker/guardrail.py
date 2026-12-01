"""Input screening with Amazon Bedrock Guardrails (ApplyGuardrail)."""

import os
from dataclasses import dataclass

import boto3


@dataclass
class Screen:
    blocked: bool
    message: str  # guardrail's blocked message, "" if not blocked
    claim: str  # claim after masking
    context: str  # context after masking


def _blocked(resp: dict) -> bool:
    return any(
        t.get("action") == "BLOCKED"
        for a in resp.get("assessments", [])
        for t in a.get("topicPolicy", {}).get("topics", [])
    )


def _masked(resp: dict, original: str) -> str:
    outputs = resp.get("outputs", [])
    if _blocked(resp):
        # A topic block replaces the text with the blocked message and skips masking.
        return original
    if resp.get("action") == "GUARDRAIL_INTERVENED" and len(outputs) == 1:
        return outputs[0].get("text", original)
    return original


def screen(claim: str, context: str) -> Screen | None:
    """Return None when GUARDRAIL_ID is unset."""
    gid = os.environ.get("GUARDRAIL_ID")
    if not gid:
        return None
    client = boto3.client(
        "bedrock-runtime", region_name=os.environ.get("AWS_REGION", "us-west-2")
    )

    def apply(text: str) -> dict:
        return client.apply_guardrail(
            guardrailIdentifier=gid,
            guardrailVersion=os.environ.get("GUARDRAIL_VERSION", "DRAFT"),
            source="INPUT",
            content=[{"text": {"text": text}}],
        )

    claim_resp = apply(claim)
    if _blocked(claim_resp):
        outputs = claim_resp.get("outputs", [])
        return Screen(
            True, outputs[0].get("text", "") if outputs else "", claim, context
        )
    # The treatment-decision topic applies to the claim only. Personal context such as
    # "I'm 68, on metformin" trips it as a false positive, so context is masked, never blocked.
    masked_context = _masked(apply(context), context) if context else ""
    return Screen(False, "", _masked(claim_resp, claim), masked_context)
