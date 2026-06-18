"""Artifact storage for execution outputs.

Render's filesystem is ephemeral, so artifacts must live in object storage. We
use Supabase Storage (S3-compatible) when a bucket is configured; otherwise we
fall back to an opaque `artifact://` URI (MVP, content not persisted) so local
dev and tests run without a bucket.
"""

import logging
from typing import Protocol

from x402_biz.config import get_settings

logger = logging.getLogger(__name__)


class ArtifactStore(Protocol):
    def put(self, *, key: str, content: bytes, content_type: str = "application/json") -> str:
        """Persist artifact bytes and return a retrievable URI."""
        ...


class NullArtifactStore:
    """Fallback store that returns an opaque URI without persisting content."""

    def put(self, *, key: str, content: bytes, content_type: str = "application/json") -> str:
        return f"artifact://{key}"


class SupabaseStorageArtifactStore:
    def __init__(self, bucket: str) -> None:
        self._bucket = bucket

    def put(self, *, key: str, content: bytes, content_type: str = "application/json") -> str:
        from x402_biz.db.client import get_supabase

        storage = get_supabase().storage.from_(self._bucket)
        storage.upload(
            path=key,
            file=content,
            file_options={"content-type": content_type, "upsert": "true"},
        )
        return storage.get_public_url(key)


_store: ArtifactStore | None = None


def get_artifact_store() -> ArtifactStore:
    global _store
    if _store is None:
        bucket = get_settings().artifact_bucket
        _store = SupabaseStorageArtifactStore(bucket) if bucket else NullArtifactStore()
    return _store


def reset_artifact_store() -> None:
    global _store
    _store = None
