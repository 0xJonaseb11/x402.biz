from decimal import Decimal

from x402_biz.policy.spending import classify_amount, evaluate_spend


def test_classify_level1():
    assert classify_amount(Decimal("9.99")).value == 1


def test_classify_level2():
    assert classify_amount(Decimal("10")).value == 2
    assert classify_amount(Decimal("50")).value == 2


def test_classify_level3():
    assert classify_amount(Decimal("100.01")).value == 3


def test_evaluate_auto():
    decision = evaluate_spend(Decimal("5"), Decimal("0"), Decimal("1000"))
    assert decision.allowed
    assert not decision.needs_human
    assert decision.level == 1


def test_evaluate_level3_requires_human():
    decision = evaluate_spend(Decimal("150"), Decimal("0"), Decimal("1000"))
    assert not decision.allowed
    assert decision.needs_human
    assert decision.level == 3


def test_evaluate_daily_cap_denied():
    decision = evaluate_spend(Decimal("5"), Decimal("999"), Decimal("1000"))
    assert not decision.allowed
    assert not decision.needs_human
    assert "daily cap" in (decision.reason or "")
