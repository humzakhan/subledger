"""Stable, payload-free operational errors and CLI exit codes."""


class FinlabError(Exception):
    """Expected failure; messages must not include private document content."""

    def __init__(self, code: str, message: str, *, exit_code: int = 4) -> None:
        self.code = code
        self.message = message
        self.exit_code = exit_code
        super().__init__(message)


class StorageUnavailable(FinlabError):
    def __init__(self, message: str = "Configured storage is unavailable.") -> None:
        super().__init__("storage_unavailable", message, exit_code=3)
