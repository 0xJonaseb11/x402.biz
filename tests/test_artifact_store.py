from unittest.mock import MagicMock

from x402_biz.storage.artifacts import (
    NullArtifactStore,
    SupabaseStorageArtifactStore,
)


def test_null_store_returns_opaque_uri():
    store = NullArtifactStore()
    uri = store.put(key="tasks/abc/123.json", content=b"{}")
    assert uri == "artifact://tasks/abc/123.json"


def test_supabase_store_uploads_and_returns_url(monkeypatch):
    bucket_api = MagicMock()
    bucket_api.get_public_url.return_value = "https://cdn.example/tasks/abc/123.json"
    supabase = MagicMock()
    supabase.storage.from_.return_value = bucket_api

    monkeypatch.setattr("x402_biz.db.client.get_supabase", lambda: supabase)

    store = SupabaseStorageArtifactStore("artifacts")
    uri = store.put(key="tasks/abc/123.json", content=b'{"x":1}')

    supabase.storage.from_.assert_called_once_with("artifacts")
    bucket_api.upload.assert_called_once()
    assert uri == "https://cdn.example/tasks/abc/123.json"
