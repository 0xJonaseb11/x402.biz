from dataclasses import dataclass
from typing import Any

from x402_biz.execution.hashing import content_hash
from x402_biz.execution.manifest import ExecutionManifest, build_manifest


@dataclass(frozen=True)
class ExecutionResult:
    ok: bool
    artifact_uri: str | None = None
    manifest: ExecutionManifest | None = None
    error: str | None = None

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {"ok": self.ok}
        if self.artifact_uri:
            data["artifact_uri"] = self.artifact_uri
        if self.manifest:
            data["manifest"] = self.manifest.to_dict()
        if self.error:
            data["error"] = self.error
        return data


class ExecutionRunner:
    def __init__(self, store: Any | None = None) -> None:
        self._store = store

    def _artifact_store(self) -> Any:
        if self._store is None:
            from x402_biz.storage.artifacts import get_artifact_store

            self._store = get_artifact_store()
        return self._store

    def run(
        self,
        *,
        task_id: str,
        intent: str,
        output_body: str | None,
        quote: dict[str, Any],
        provider: dict[str, Any],
    ) -> ExecutionResult:
        if not output_body or not output_body.strip():
            return ExecutionResult(ok=False, error="provider returned empty output")

        provider_url = provider.get("url") or quote.get("url") or ""
        if not provider_url:
            return ExecutionResult(ok=False, error="provider url missing from execution context")

        network = quote.get("network") or provider.get("network") or ""
        price_usdc = quote.get("price_usdc") or str(provider.get("price_usdc") or "0")
        digest = content_hash(output_body)
        manifest = build_manifest(
            task_id=task_id,
            intent=intent,
            provider_url=provider_url,
            network=network,
            price_usdc=price_usdc,
            content_hash=digest,
            output_bytes=len(output_body.encode("utf-8")),
        )

        key = f"tasks/{task_id}/{digest[:16]}.json"
        try:
            artifact_uri = self._artifact_store().put(
                key=key,
                content=output_body.encode("utf-8"),
                content_type="application/json",
            )
        except Exception as exc:
            return ExecutionResult(ok=False, error=f"artifact storage failed: {exc}"[:500])

        return ExecutionResult(ok=True, artifact_uri=artifact_uri, manifest=manifest)


_runner: ExecutionRunner | None = None


def get_execution_runner() -> ExecutionRunner:
    global _runner
    if _runner is None:
        _runner = ExecutionRunner()
    return _runner
