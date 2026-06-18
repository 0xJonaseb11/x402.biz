from x402_biz.execution.hashing import content_hash
from x402_biz.execution.runner import ExecutionRunner
from x402_biz.storage.artifacts import NullArtifactStore


def test_content_hash_stable():
    assert content_hash("hello") == content_hash("hello")
    assert content_hash("hello") != content_hash("world")


def test_execution_runner_success():
    runner = ExecutionRunner(store=NullArtifactStore())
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
    assert result.artifact_uri == f"artifact://tasks/task-1/{result.manifest.content_hash[:16]}.json"


def test_execution_runner_empty_output():
    runner = ExecutionRunner(store=NullArtifactStore())
    result = runner.run(
        task_id="task-1",
        intent="research",
        output_body="  ",
        quote={"url": "https://api.example/v1", "price_usdc": "0.01"},
        provider={"url": "https://api.example/v1"},
    )
    assert result.ok is False
    assert result.error == "provider returned empty output"


def test_execution_runner_uploads_to_store():
    class RecordingStore:
        def __init__(self):
            self.calls = []

        def put(self, *, key, content, content_type="application/json"):
            self.calls.append((key, content, content_type))
            return f"https://cdn.example/{key}"

    store = RecordingStore()
    runner = ExecutionRunner(store=store)
    result = runner.run(
        task_id="task-9",
        intent="research",
        output_body='{"result":"ok"}',
        quote={"url": "https://api.example/v1", "network": "eip155:84532", "price_usdc": "0.01"},
        provider={"url": "https://api.example/v1", "network": "eip155:84532"},
    )
    assert result.ok is True
    assert result.artifact_uri.startswith("https://cdn.example/tasks/task-9/")
    assert len(store.calls) == 1
    key, content, content_type = store.calls[0]
    assert content == b'{"result":"ok"}'
    assert content_type == "application/json"


def test_execution_runner_storage_failure():
    class FailingStore:
        def put(self, *, key, content, content_type="application/json"):
            raise RuntimeError("bucket down")

    runner = ExecutionRunner(store=FailingStore())
    result = runner.run(
        task_id="task-1",
        intent="research",
        output_body='{"result":"ok"}',
        quote={"url": "https://api.example/v1", "price_usdc": "0.01"},
        provider={"url": "https://api.example/v1"},
    )
    assert result.ok is False
    assert "artifact storage failed" in (result.error or "")
