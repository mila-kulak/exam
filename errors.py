
class TrialStorageError(Exception): ...

class TrialValidationError(TrialStorageError):

    def __init__(self, field: str, message: str) -> None:
        super().__init__(f"{field}: {message}")
        self.field = field


class StorageError(TrialStorageError):...


class DuplicateTrialError(TrialStorageError):...


class TrialNotFoundError(TrialStorageError):...
