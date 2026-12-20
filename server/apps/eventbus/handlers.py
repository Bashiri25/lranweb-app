"""Application-owned outbox handler registrations.

Register handlers here with @register("event.type"). Keep each handler
idempotent and avoid network calls while holding database transactions.
"""

from .registry import register  # noqa: F401
