"""Exceptions describing unavailable analytics persistence resources."""


class AnalyticsDataUnavailable(RuntimeError):
    """Raised when a required processed analytics table does not exist."""
