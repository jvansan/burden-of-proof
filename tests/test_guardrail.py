import pytest

from claim_checker import guardrail


class Stub:
    def __init__(self, resp):
        self.resp = resp
        self.kwargs = None

    def apply_guardrail(self, **kw):
        self.kwargs = kw
        if isinstance(self.resp, list):
            return self.resp.pop(0)
        return self.resp


@pytest.fixture
def stub(monkeypatch):
    def install(resp):
        s = Stub(resp)
        monkeypatch.setattr(guardrail.boto3, "client", lambda *a, **k: s)
        return s

    monkeypatch.setenv("GUARDRAIL_ID", "gid")
    return install


def test_unset_env_returns_none(monkeypatch):
    monkeypatch.delenv("GUARDRAIL_ID", raising=False)
    assert guardrail.screen("c", "x") is None


def test_blocked_topic(stub):
    s = stub(
        {
            "action": "GUARDRAIL_INTERVENED",
            "outputs": [{"text": "nope"}],
            "assessments": [
                {"topicPolicy": {"topics": [{"name": "T", "action": "BLOCKED"}]}}
            ],
        }
    )
    r = guardrail.screen("claim", "Should I stop my metformin?")
    assert r.blocked and r.message == "nope"


def test_masked_pii_passes_through(stub):
    s = stub(
        [
            {"action": "NONE", "outputs": [], "assessments": []},
            {
                "action": "GUARDRAIL_INTERVENED",
                "outputs": [{"text": "I am {NAME}, 68"}],
                "assessments": [{"sensitiveInformationPolicy": {}}],
            },
        ]
    )
    r = guardrail.screen("claim", "I am Jane, 68")
    assert not r.blocked and r.message == ""
    assert (r.claim, r.context) == ("claim", "I am {NAME}, 68")
    assert s.kwargs["source"] == "INPUT" and len(s.kwargs["content"]) == 1


def test_no_intervention_and_empty_context(stub):
    s = stub({"action": "NONE", "outputs": [], "assessments": []})
    r = guardrail.screen("claim", "")
    assert (r.blocked, r.claim, r.context) == (False, "claim", "")
    assert len(s.kwargs["content"]) == 1


def test_topic_hit_in_context_does_not_block(stub):
    blocked = {
        "action": "GUARDRAIL_INTERVENED",
        "outputs": [{"text": "No."}],
        "assessments": [{"topicPolicy": {"topics": [{"action": "BLOCKED"}]}}],
    }
    stub([{"action": "NONE", "outputs": [], "assessments": []}, blocked])
    r = guardrail.screen("creatine improves memory", "I'm 68, on metformin")
    assert not r.blocked and r.context == "I'm 68, on metformin"
