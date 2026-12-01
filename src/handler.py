import base64
import json
import logging
from pathlib import Path

from pydantic import ValidationError

from claim_checker.models import Settings
from claim_checker.service import check_claim

logging.getLogger().setLevel(logging.INFO)
INDEX_HTML = (Path(__file__).parent / "index.html").read_text()


def _response(status: int, body: str, content_type: str = "application/json") -> dict:
    return {"statusCode": status, "headers": {"content-type": content_type}, "body": body}


def handler(event, context):
    http = event.get("requestContext", {}).get("http", {})
    method, path = http.get("method", "GET"), event.get("rawPath", "/")

    if method == "GET" and path in ("/", "/index.html"):
        return _response(200, INDEX_HTML, "text/html; charset=utf-8")

    if method == "POST" and path == "/check":
        raw = event.get("body") or "{}"
        if event.get("isBase64Encoded"):
            raw = base64.b64decode(raw).decode()
        try:
            body = json.loads(raw)
            if not isinstance(body, dict):
                raise ValueError("Request body must be a JSON object.")
            settings = Settings.model_validate(body.get("settings") or {})
            verdict = check_claim(body.get("claim", ""), settings)
        except ValidationError as exc:
            msg = "; ".join(
                f"settings.{'.'.join(str(p) for p in e['loc'])}: {e['msg']}" for e in exc.errors()
            )
            return _response(400, json.dumps({"error": f"Invalid settings: {msg}"}))
        except (ValueError, json.JSONDecodeError) as exc:
            return _response(400, json.dumps({"error": str(exc)}))
        except Exception:
            logging.exception("check failed")
            return _response(500, json.dumps({"error": "The check failed. Try again."}))
        return _response(200, verdict.model_dump_json())

    return _response(404, json.dumps({"error": "Not found"}))
