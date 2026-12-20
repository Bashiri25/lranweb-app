"""Explicit allowlist for internal outbox event handlers.

Handlers must be idempotent: a worker can crash after performing a side effect
but before acknowledging the event. Never load handler paths from event payloads.
"""

_HANDLERS = {}


def register(event_type):
    if not isinstance(event_type, str) or not event_type.strip():
        raise ValueError("event_type must be a non-empty string")

    def decorator(handler):
        key = event_type.strip()
        if key in _HANDLERS and _HANDLERS[key] is not handler:
            raise ValueError(f"handler already registered for {key}")
        _HANDLERS[key] = handler
        return handler

    return decorator


def get_handler(event_type):
    return _HANDLERS.get(event_type)


def registered_event_types():
    return tuple(sorted(_HANDLERS))
