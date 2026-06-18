from dataclasses import dataclass
from typing import Any

from x402_biz.verification.checks import (
    check_hash_integrity,
    check_output_present,
    check_payment_proof,
    check_schema_conformance,
)


@dataclass(frozen=True)
class VerificationCheck:
    name: str
    passed: bool
    detail: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {"name": self.name, "passed": self.passed, "detail": self.detail}


@dataclass(frozen=True)
class VerificationReport:
    passed: bool
    checks: list[VerificationCheck]
    manifest: dict[str, Any] | None = None

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {
            "passed": self.passed,
            "checks": [c.to_dict() for c in self.checks],
        }
        if self.manifest:
            data["manifest"] = self.manifest
        return data


class VerificationValidator:
    def validate(
        self,
        *,
        output_body: str | None,
        manifest: dict[str, Any],
        payment_receipt: dict[str, Any] | None,
        output_schema: dict[str, Any] | None = None,
    ) -> VerificationReport:
        checks: list[VerificationCheck] = []

        ok, detail = check_output_present(output_body)
        checks.append(VerificationCheck("output_present", ok, detail))
        if not ok:
            return VerificationReport(passed=False, checks=checks, manifest=manifest)

        body = output_body or ""
        expected_hash = manifest.get("content_hash") or ""
        ok, detail = check_hash_integrity(body, expected_hash)
        checks.append(VerificationCheck("hash_integrity", ok, detail))
        if not ok:
            return VerificationReport(passed=False, checks=checks, manifest=manifest)

        ok, detail = check_payment_proof(payment_receipt)
        checks.append(VerificationCheck("payment_proof", ok, detail))
        if not ok:
            return VerificationReport(passed=False, checks=checks, manifest=manifest)

        ok, detail = check_schema_conformance(body, output_schema)
        checks.append(VerificationCheck("schema_conformance", ok, detail))
        if not ok:
            return VerificationReport(passed=False, checks=checks, manifest=manifest)

        return VerificationReport(passed=True, checks=checks, manifest=manifest)


_validator: VerificationValidator | None = None


def get_verification_validator() -> VerificationValidator:
    global _validator
    if _validator is None:
        _validator = VerificationValidator()
    return _validator
