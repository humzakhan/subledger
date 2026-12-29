"""The one refusal of the replay package. The caller maps it to its own error type."""


class ReplayError(ValueError):
    """A replay input that cannot be used. `code` is fixed and the message holds no row."""

    def __init__(self, message: str, code: str = "E_VALIDATION") -> None:
        super().__init__(message)
        self.code = code
