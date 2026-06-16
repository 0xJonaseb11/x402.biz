from x404.execution.hashing import content_hash
from x404.execution.runner import ExecutionRunner


def test_content_hash_stable():
    assert content_hash("hello") == content_hash("hello")
    assert content_hash("hello") != content_hash("world")


def test_execution_runner_success():
    runner = ExecutionRunner()
    result = runner.run(
        task_id="task-1",
        intent="research",
        output_body='{"result":"ok"}',
        quote={
            "url": "https://api.example/v1",
            "network": "eip155:84532",
            "price_usdc": "0.010000",
        },
        provider={"url": "https://api.example/v1", "network": "eip155:84532"},
    )
    assert result.ok is True
    assert result.manifest is not None
    assert result.manifest.content_hash == content_hash('{"result":"ok"}')
    assert result.artifact_uri == f"artifact://tasks/task-1/{result.manifest.content_hash[:16]}"


def test_execution_runner_empty_output():
    runner = ExecutionRunner()
    result = runner.run(
        task_id="task-1",
        intent="research",
        output_body="  ",
        quote={"url": "https://api.example/v1", "price_usdc": "0.01"},
        provider={"url": "https://api.example/v1"},
    )
    assert result.ok is False
    assert result.error == "provider returned empty output"
