from enum import StrEnum


class Mode(StrEnum):
    """Who owns the OAuth client: the agent (relay) or the server (enterprise)."""

    RELAY = "relay"
    ENTERPRISE = "enterprise"
