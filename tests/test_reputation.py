from decimal import Decimal

from x402_biz.reputation.agent import ReputationAgent
from x402_biz.reputation.keys import DEFAULT_SCORE
from x402_biz.reputation.scoring import apply_outcome, calculate_score, initial_metrics


def test_calculate_score_neutral_when_empty():
    assert calculate_score(initial_metrics()) == DEFAULT_SCORE

def test_calculate_score_perfect_delivery():
    metrics = initial_metrics()
    metrics["completed"] = 10
    metrics["verification_passed"] = 10
    assert calculate_score(metrics) == 100.0


def test_calculate_score_mixed_outcomes():
    metrics = apply_outcome(
        initial_metrics(),
        success=True,
        verification_passed=True,
        price_usdc=Decimal("1"),
    )
    metrics = apply_outcome(
        metrics,
        success=False,
        verification_passed=False,
        price_usdc=Decimal("0"),
    )
    score = calculate_score(metrics)
    assert 40.0 < score < 60.0


def test_reputation_agent_records_success():
    class FakeRepo:
        def __init__(self):
            self.rows = {}

        def get(self, key):
            return self.rows.get(key)

        def get_many(self, keys):
            return {k: self.rows[k] for k in keys if k in self.rows}

        def upsert(self, **kwargs):
            key = kwargs["provider_key"]
            self.rows[key] = kwargs
            return kwargs

    agent = ReputationAgent(FakeRepo())
    record = agent.record_outcome(
        provider_url="https://api.example/v1/research",
        network="eip155:84532",
        success=True,
        verification_passed=True,
        price_usdc=Decimal("0.05"),
    )
    assert record.sample_size == 1
    assert record.score == 100.0
    assert "eip155:84532" in record.networks


def test_blend_prefers_local_history():
    class FakeRepo:
        def get(self, key):
            return {
                "provider_key": key,
                "score": 90.0,
                "sample_size": 5,
                "networks": [],
                "metrics": {},
            }

        def get_many(self, keys):
            return {}

        def upsert(self, **kwargs):
            return kwargs

    agent = ReputationAgent(FakeRepo())
    blended = agent.blend_score("https://api.example/v1", catalog_score=50.0)
    assert blended == 74.0
