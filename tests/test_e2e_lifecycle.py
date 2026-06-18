from x402_biz.e2e.lifecycle import assert_success_lifecycle, missing_lifecycle_events


def test_missing_lifecycle_events():
    missing = missing_lifecycle_events({"task.discovered", "task.completed"})
    assert "task.payment_settled" in missing
    assert "task.reputation_updated" in missing


def test_assert_success_lifecycle_passes():
    events = {
        "task.discovered",
        "task.provider_selected",
        "task.payment_settled",
        "task.executed",
        "task.verified",
        "task.reputation_updated",
        "task.completed",
    }
    assert_success_lifecycle(events)


def test_assert_success_lifecycle_fails():
    try:
        assert_success_lifecycle({"task.completed"})
        raise AssertionError("expected failure")
    except AssertionError as exc:
        assert "missing lifecycle events" in str(exc)
