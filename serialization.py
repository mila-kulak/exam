import csv
import io
import logging
from abc import ABC, abstractmethod
from collections.abc import Callable, Iterable, Mapping
from datetime import date
from typing import TypeVar

from errors import StorageError, TrialValidationError
from models import Phase, TrialRecord, TrialStatus

logger = logging.getLogger(__name__)

T = TypeVar("T")


class TrialSerializer(ABC):

    @abstractmethod
    def dumps(self, records: Iterable[TrialRecord]) -> str: ...

    @abstractmethod
    def loads(self, text: str) -> list[TrialRecord]: ...


def _field(row: Mapping, name: str) -> str:
    value = row.get(name)
    if value is None:
        raise TrialValidationError(name, "відсутнє значення")
    return value


def _parse(name: str, raw: str, parser: Callable[[str], T]) -> T:
    try:
        return parser(raw)
    except ValueError as e:
        raise TrialValidationError(name, f"некоректне значення {raw!r}") from e


class CsvTrialSerializer(TrialSerializer):
    FIELDNAMES = ["trial_id", "title", "phase", "status", "participants", "start_date"]

    def to_row(self, record: TrialRecord) -> dict[str, str]:
        return {
            "trial_id": record.trial_id,
            "title": record.title,
            "phase": record.phase.value,
            "status": record.status.value,
            "participants": str(record.participants),
            "start_date": record.start_date.isoformat(),
        }

    def from_row(self, row: Mapping) -> TrialRecord:
        if None in row:
            raise TrialValidationError("row", "забагато полів")
        return TrialRecord(
            trial_id=_field(row, "trial_id"),
            title=_field(row, "title"),
            phase=_parse("phase", _field(row, "phase"), Phase),
            status=_parse("status", _field(row, "status"), TrialStatus),
            participants=_parse("participants", _field(row, "participants"), int),
            start_date=_parse("start_date", _field(row, "start_date"), date.fromisoformat),
        )

    def dumps(self, records: Iterable[TrialRecord]) -> str:
        buffer = io.StringIO()
        writer = csv.DictWriter(buffer, fieldnames=self.FIELDNAMES, lineterminator="\n")
        writer.writeheader()
        for record in records:
            writer.writerow(self.to_row(record))
        return buffer.getvalue()

    def loads(self, text: str) -> list[TrialRecord]:
        reader = csv.DictReader(io.StringIO(text, newline=""))
        try:
            header = reader.fieldnames
            if header is None:
                return []
            if list(header) != self.FIELDNAMES:
                raise StorageError(f"невірний заголовок CSV: {list(header)}")
            records: list[TrialRecord] = []
            for row in reader:
                try:
                    record = self.from_row(row)
                except TrialValidationError as e:
                    logger.warning("Рядок %d пропущено: %s", reader.line_num, e)
                else:
                    records.append(record)
            return records
        except csv.Error as e:
            raise StorageError(f"не вдалося розібрати CSV: {e}") from e
