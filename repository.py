import contextlib
import logging
import os
from abc import ABC, abstractmethod
from pathlib import Path

from errors import DuplicateTrialError, StorageError, TrialNotFoundError
from models import TrialRecord
from serialization import TrialSerializer

logger = logging.getLogger(__name__)


class TrialRepository(ABC):

    @abstractmethod
    def add(self, record: TrialRecord) -> None:...

    @abstractmethod
    def get(self, trial_id: str) -> TrialRecord | None:...

    @abstractmethod
    def list_all(self) -> list[TrialRecord]:...

    @abstractmethod
    def remove(self, trial_id: str) -> None:...


class InMemoryTrialRepository(TrialRepository):

    def __init__(self) -> None:
        self._records: dict[str, TrialRecord] = {}

    def add(self, record: TrialRecord) -> None:
        if record.trial_id in self._records:
            raise DuplicateTrialError(f"{record.trial_id} вже існує")
        self._records[record.trial_id] = record

    def get(self, trial_id: str) -> TrialRecord | None:
        return self._records.get(trial_id)

    def list_all(self) -> list[TrialRecord]:
        return list(self._records.values())

    def remove(self, trial_id: str) -> None:
        if trial_id not in self._records:
            raise TrialNotFoundError(f"{trial_id} не знайдено")
        del self._records[trial_id]


class FileTrialRepository(TrialRepository):

    def __init__(self, path: str | Path, serializer: TrialSerializer) -> None:
        self._path = Path(path)
        self._serializer = serializer
        self._records = self._load()

    def add(self, record: TrialRecord) -> None:
        if record.trial_id in self._records:
            raise DuplicateTrialError(f"{record.trial_id} вже існує")
        self._apply({**self._records, record.trial_id: record})

    def get(self, trial_id: str) -> TrialRecord | None:
        return self._records.get(trial_id)

    def list_all(self) -> list[TrialRecord]:
        return list(self._records.values())

    def remove(self, trial_id: str) -> None:
        if trial_id not in self._records:
            raise TrialNotFoundError(f"{trial_id} не знайдено")
        self._apply({k: v for k, v in self._records.items() if k != trial_id})
