from x402_biz.execution.hashing import content_hash
from x402_biz.execution.runner import ExecutionRunner
from x402_biz.verification.validator import VerificationValidator


def _manifest_for(body: str, task_id: str = "task-1") -> dict:
    exec_result = ExecutionRunner().run(
        task_id=task_id,
        intent="research",
        output_body=body,
        quote={"url": "https://api.example/v1", "network": "eip155:84532", "price_usdc": "0.01"},
        provider={"url": "https://api.example/v1"},
    )
    assert exec_result.manifest is not None
    return exec_result.manifest.to_dict()


def test_verification_passes_valid_output():
    body = '{"result":"ok","status":"complete"}'
    manifest = _manifest_for(body)
    receipt = {"success": True, "tx_signature": "0xabc", "network": "eip155:84532"}

    report = VerificationValidator().validate(
        output_body=body,
        manifest=manifest,
        payment_receipt=receipt,
        output_schema={"required": ["result", "status"]},
    )
    assert report.passed is True
    assert all(c.passed for c in report.checks)


def test_verification_fails_hash_mismatch():
    body = '{"result":"ok"}'
    manifest = _manifest_for(body)
    manifest["content_hash"] = content_hash("tampered")
    receipt = {"success": True, "tx_signature": "0xabc"}

    report = VerificationValidator().validate(
        output_body=body,
        manifest=manifest,
        payment_receipt=receipt,
    )
    assert report.passed is False
    assert report.checks[1].name == "hash_integrity"
    assert report.checks[1].passed is False


def test_verification_fails_missing_payment():
    body = '{"result":"ok"}'
    manifest = _manifest_for(body)

    report = VerificationValidator().validate(
        output_body=body,
        manifest=manifest,
        payment_receipt=None,
    )
    assert report.passed is False
    assert any(c.name == "payment_proof" and not c.passed for c in report.checks)


def test_verification_fails_schema():
    body = '{"status":"complete"}'
    manifest = _manifest_for(body)
    receipt = {"success": True, "tx_signature": "0xabc"}

    report = VerificationValidator().validate(
        output_body=body,
        manifest=manifest,
        payment_receipt=receipt,
        output_schema={"required": ["result"]},
    )
    assert report.passed is False
    assert report.checks[-1].name == "schema_conformance"
