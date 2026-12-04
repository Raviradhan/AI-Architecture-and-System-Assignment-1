"""Session-only audit event helpers for the local synthetic UI."""
from datetime import datetime, timezone


def make_audit_event(action, item, result, timestamp=None):
    """Create a compact event; caller must not pass free-text reviewer notes."""
    values = {"action": action, "item": item, "result": result}
    cleaned = {}
    for key, value in values.items():
        text = str(value).replace("\n", " ").replace("\r", " ").strip()
        if not text or len(text) > 160:
            raise ValueError(f"{key} must be 1–160 characters")
        cleaned[key] = text
    when = timestamp or datetime.now(timezone.utc)
    if when.tzinfo is None:
        raise ValueError("timestamp must include a timezone")
    when = when.astimezone(timezone.utc)
    return {
        "timestamp_utc": when.isoformat(timespec="seconds").replace("+00:00", "Z"),
        **cleaned,
    }


def append_audit_event(events, action, item, result, timestamp=None):
    """Append one safe event and return it; no source or note fields are recorded."""
    event = make_audit_event(action, item, result, timestamp=timestamp)
    events.append(event)
    return event
