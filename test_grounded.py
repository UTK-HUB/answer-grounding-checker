import pathlib
from grounded import check, SUPPORTED, PARTIAL, UNSUPPORTED, CONTRADICTED

C = pathlib.Path(__file__).parent / "cases"
POLICY = (C / "policy.txt").read_text()


def verdicts(name, **kw):
    return [c["verdict"] for c in check(POLICY, (C / name).read_text(), **kw)["claims"]]


def test_supported():
    assert verdicts("supported.txt") == [SUPPORTED, SUPPORTED]


def test_unsupported():
    assert verdicts("unsupported.txt") == [UNSUPPORTED, UNSUPPORTED]


def test_mixed():
    # first claim grounded, wrong number contradicts, 24/7 support is off topic
    assert verdicts("mixed.txt") == [SUPPORTED, CONTRADICTED, UNSUPPORTED]


def test_negation_contradiction():
    r = check(POLICY, "Gift cards are refundable.")
    assert r["claims"][0]["verdict"] == CONTRADICTED


def test_omitted_required_fact():
    r = check(POLICY, "You can return unused items within 30 days of delivery.",
              required_facts=["Gift cards are non-refundable"])
    assert r["omitted_required_facts"] == ["Gift cards are non-refundable"]
