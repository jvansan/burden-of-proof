import hashlib
import os
import time

import boto3

from claim_checker.models import Settings, Verdict

TABLE = os.environ.get("CACHE_TABLE")
TTL_SECONDS = 24 * 3600


def normalize(claim: str) -> str:
    return " ".join(claim.lower().split()).rstrip(".?!")


def _key(claim: str, settings: Settings) -> str:
    return hashlib.sha256((normalize(claim) + settings.model_dump_json()).encode()).hexdigest()


def _table():
    return boto3.resource("dynamodb").Table(TABLE) if TABLE else None


def get(claim: str, settings: Settings) -> Verdict | None:
    table = _table()
    if table is None:
        return None
    item = table.get_item(Key={"claim_hash": _key(claim, settings)}).get("Item")
    if not item or int(item["expires_at"]) < time.time():
        return None
    return Verdict.model_validate_json(item["verdict"])


def put(claim: str, settings: Settings, verdict: Verdict) -> None:
    table = _table()
    if table is None:
        return
    table.put_item(Item={
        "claim_hash": _key(claim, settings),
        "claim": normalize(claim),
        "verdict": verdict.model_dump_json(),
        "expires_at": int(time.time()) + TTL_SECONDS,
    })
