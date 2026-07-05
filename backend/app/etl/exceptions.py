"""Domain-specific exceptions raised by ETL validation."""


class ETLValidationError(ValueError):
    """Raised when an input dataset cannot satisfy its data contract."""
