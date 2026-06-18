from decimal import Decimal
from unittest.mock import MagicMock
from uuid import UUID

from x402_biz.db.repositories.contracts import ContractRepository
from x402_biz.orchestrator.runner import TaskRunner


def _mock_contract_lookup(db: MagicMock, *, data: dict | None) -> None:
    chain = db.table.return_value.select.return_value.eq.return_value
    chain.order.return_value.limit.return_value.maybe_single.return_value.execute.return_value = (
        MagicMock(data=data) if data is not None else None
    )


def test_create_from_quote_builds_row():
    db = MagicMock()
    db.table.return_value.insert.return_value.execute.return_value.data = [
        {"id": "contract-1", "provider_url": "https://example.com/api"}
    ]
    _mock_contract_lookup(db, data=None)

    repo = ContractRepository()
    repo._db = db

    task_id = UUID("00000000-0000-0000-0000-000000000001")
    quote = {
        "provider": "AgentX",
        "url": "https://example.com/api",
        "price_usdc": "5.000000",
        "network": "eip155:84532",
        "scheme": "exact",
        "rank_score": 0.9,
    }
    provider = {"service": "Research", "input_schema": {}, "output_schema": {}}

    contract = repo.create_from_quote(
        task_id,
        quote,
        intent="research solana",
        provider=provider,
    )

    assert contract["id"] == "contract-1"
    insert_call = db.table.return_value.insert.call_args[0][0]
    assert insert_call["task_id"] == str(task_id)
    assert insert_call["provider_url"] == quote["url"]
    assert insert_call["price_usdc"] == quote["price_usdc"]
    assert insert_call["network"] == quote["network"]
    assert insert_call["scope"]["intent"] == "research solana"
    assert insert_call["scope"]["service"] == "Research"
    assert insert_call["sla"]["scheme"] == "exact"


def test_create_from_quote_idempotent():
    db = MagicMock()
    existing = {"id": "existing-contract", "provider_url": "https://example.com/api"}
    _mock_contract_lookup(db, data=existing)

    repo = ContractRepository()
    repo._db = db

    task_id = UUID("00000000-0000-0000-0000-000000000002")
    quote = {
        "provider": "AgentX",
        "url": "https://example.com/api",
        "price_usdc": "5.000000",
        "network": "eip155:84532",
        "scheme": "exact",
    }

    contract = repo.create_from_quote(task_id, quote)
    assert contract == existing
    db.table.return_value.insert.assert_not_called()


def test_runner_persists_contract_on_quote():
    repo = MagicMock()
    contracts = MagicMock()
    payments = MagicMock()
    task_id = UUID("00000000-0000-0000-0000-000000000003")

    quote = {
        "provider": "AgentX",
        "url": "https://example.com/api",
        "price_usdc": "5.000000",
        "network": "eip155:84532",
        "scheme": "exact",
    }
    provider = {"service": "Research", "url": quote["url"]}
    contracts.create_from_quote.return_value = {
        "id": "contract-99",
        "provider_url": quote["url"],
        "price_usdc": Decimal("5"),
        "network": quote["network"],
    }

    runner = TaskRunner(repo=repo, payments=payments, contracts=contracts)
    runner._persist(
        task_id,
        {
            "status": "procuring",
            "intent": "test intent",
            "quote": quote,
            "selected_provider": provider,
        },
    )

    contracts.create_from_quote.assert_called_once_with(
        task_id,
        quote,
        intent="test intent",
        provider=provider,
    )
    repo.append_event.assert_any_call(
        task_id,
        "task.contract_signed",
        {
            "contract_id": "contract-99",
            "provider_url": quote["url"],
            "price_usdc": "5",
            "network": quote["network"],
        },
    )
