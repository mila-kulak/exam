import logging
from datetime import date

import pytest

import repository as repository_module
from errors import StorageError
from models import Phase, TrialRecord, TrialStatus
from repository import FileTrialRepository
from serialization import CsvTrialSerializer

HEADER = "trial_id,title,phase,status,participants,start_date"


def make_record(trial_id: str = "FI-001", **overrides) -> TrialRecord:
    fields = dict(
        trial_id=trial_id,
        title="Назва",
        phase=Phase.II,
        status=TrialStatus.ACTIVE,
        participants=10,
        start_date=date(2026, 3, 1),
    )
    fields.update(overrides)
    return TrialRecord(**fields)


def open_repo(path) -> FileTrialRepository:
    return FileTrialRepository(path, CsvTrialSerializer())
-


def test_data_survives_restart(tmp_path):
    path = tmp_path / "trials.csv"
    first = open_repo(path)
    first.add(make_record("A", title="Їжак, «ґанок»"))
    first.add(make_record("B"))
    first.remove("B")

    second = open_repo(path)  # новий екземпляр = новий запуск програми
    assert second.list_all() == [make_record("A", title="Їжак, «ґанок»")]


def test_file_is_written_as_utf8_csv(tmp_path):
    path = tmp_path / "trials.csv"
    open_repo(path).add(make_record(title="Привіт"))
    lines = path.read_text(encoding="utf-8").splitlines()
    assert lines == [HEADER, "FI-001,Привіт,II,active,10,2026-03-01"]



def test_missing_file_gives_empty_repository_and_is_not_created(tmp_path):
    path = tmp_path / "nope.csv"
    assert open_repo(path).list_all() == []
    assert not path.exists()


def test_bad_rows_are_skipped_with_warning(tmp_path, caplog):
    path = tmp_path / "trials.csv"
    path.write_text(
        f"{HEADER}\nFI-001,Ok,II,active,10,2026-03-01\nFI-002,Bad,II,active,abc,2026-03-01\n",
        encoding="utf-8",
    )
    with caplog.at_level(logging.WARNING):
        repo = open_repo(path)
    assert [r.trial_id for r in repo.list_all()] == ["FI-001"]
    assert any("participants" in m for m in caplog.messages)


def test_duplicate_ids_in_file_keep_first_and_warn(tmp_path, caplog):
    path = tmp_path / "trials.csv"
    path.write_text(
        f"{HEADER}\nFI-001,Перша,II,active,10,2026-03-01\nFI-001,Друга,I,planned,5,2026-04-01\n",
        encoding="utf-8",
    )
    with caplog.at_level(logging.WARNING):
        repo = open_repo(path)
    assert repo.get("FI-001").title == "Перша"
    assert any("FI-001" in m for m in caplog.messages)


def test_wrong_header_raises_storage_error(tmp_path):
    path = tmp_path / "trials.csv"
