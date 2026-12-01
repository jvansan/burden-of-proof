import json

import pytest
from pydantic import ValidationError

from claim_checker import cache
from claim_checker.graph import build_graph
from claim_checker.models import Settings, Verdict
from claim_checker.pubmed import build_query


def test_defaults_match_today():
    s = Settings()
    assert (s.context, s.since_year, s.humans_only, s.strictness, s.max_rewrites, s.guardrail) == (
        "", None, False, "standard", 2, True)
    assert Verdict(label="Mixed", confidence="low", summary="s", citations=[]).settings == s


@pytest.mark.parametrize("bad", [
    {"context": "x" * 301}, {"since_year": 1949}, {"since_year": 2027},
    {"strictness": "harsh"}, {"max_rewrites": 4}, {"max_rewrites": -1},
])
def test_invalid_settings(bad):
    with pytest.raises(ValidationError):
        Settings(**bad)


def test_build_query():
    assert build_query("a OR b", Settings()) == "a OR b"
    assert build_query("a OR b", None) == "a OR b"
    assert build_query("a OR b", Settings(humans_only=True)) == "(a OR b) AND humans[MeSH Terms]"
    assert build_query("q", Settings(since_year=2015)) == '(q) AND ("2015"[dp] : "3000"[dp])'
    both = build_query("q", Settings(humans_only=True, since_year=2020))
    assert both == '(q) AND humans[MeSH Terms] AND ("2020"[dp] : "3000"[dp])'


def test_cache_key_includes_settings():
    base = cache._key("Creatine helps.", Settings())
    assert base == cache._key("creatine  helps", Settings())
    assert base != cache._key("creatine helps", Settings(strictness="strict"))
    assert base != cache._key("creatine helps", Settings(context="68"))


def test_build_graph_rewrite_cap():
    for n in (0, 3):
        assert build_graph(n) is not None


def test_handler_rejects_bad_settings(monkeypatch):
    import handler
    event = {"requestContext": {"http": {"method": "POST"}}, "rawPath": "/check",
             "body": json.dumps({"claim": "creatine improves memory", "settings": {"max_rewrites": 9}})}
    resp = handler.handler(event, None)
    assert resp["statusCode"] == 400 and "max_rewrites" in json.loads(resp["body"])["error"]


def test_service_blocked_not_cached(monkeypatch):
    import types
    from claim_checker import guardrail, service
    monkeypatch.setattr(guardrail, "screen",
                        lambda claim, ctx: types.SimpleNamespace(blocked=True, message="No.", claim=claim, context=ctx))
    monkeypatch.setattr(cache, "put", lambda *a: pytest.fail("cached"))
    v = service.check_claim("should I stop my metformin", Settings(context="68"))
    assert v.blocked and v.label == "Insufficient" and v.summary == "No."
