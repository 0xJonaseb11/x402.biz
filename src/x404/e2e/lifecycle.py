SUCCESS_LIFECYCLE_EVENTS = (
    "task.discovered",
    "task.provider_selected",
    "task.payment_settled",
    "task.executed",
    "task.verified",
    "task.reputation_updated",
    "task.completed",
)


def missing_lifecycle_events(event_types: set[str]) -> list[str]:
    return [name for name in SUCCESS_LIFECYCLE_EVENTS if name not in event_types]


def assert_success_lifecycle(event_types: set[str]) -> None:
    missing = missing_lifecycle_events(event_types)
    if missing:
        raise AssertionError(f"missing lifecycle events: {', '.join(missing)}")
