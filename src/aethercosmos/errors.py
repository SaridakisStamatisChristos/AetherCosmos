class ValidationError(ValueError):
    def __init__(self, path: str, code: str, message: str):
        self.path, self.code = path, code
        super().__init__(f"{path}: {code}: {message}")


class MissingCapability(RuntimeError):
    """An explicitly requested local dependency is unavailable."""
