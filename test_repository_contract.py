import json
from collections.abc import Iterable
from datetime import date

import pytest

from errors import DuplicateTrialError, TrialNotFoundError
from models import Phase, TrialRecord, TrialStatus
from repository import (
    FileTrialRepository,
    InMemoryTrialRepository,
    TrialRepository,
)
from serialization import CsvTrialSerializer, TrialSerializer


class JsonTrialSerializer(TrialSerializer):

    def dumps(self, records: Iterable[TrialRecord]) -> str:
        return json.dumps(
            [
                {
                    "trial_id": r.trial_id,
                    "title": r.title,
                    "phase": r.phase.value,
                    "status": r.status.value,
                    "participants": r.participants,
                    "start_date": r.start_date.isoformat(),
                }
                for r in records
            ],
            ensure_ascii=False,
        )

    def loads(self, text: str) -> list[TrialRecord]:
        if not text.strip():
            return []
        return [
            TrialRecord(
                d["trial_id"],
                d["title"],
                Phase(d["phase"]),
                TrialStatus(d["status"]),
                d["participants"],
                date.fromisoformat(d["start_date"]),
            )
            for d in json.loads(text)
        ]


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


@pytest.fixture(params=["memory", "file-csv", "file-json"])
def repo(request, tmp_path) -> TrialRepository:
    if request.param == "memory":
        return InMemoryTrialRepository()
    serializer = CsvTrialSerializer() if request.param == "file-csv" else JsonTrialSerializer()
    return FileTrialRepository(tmp_path / "trials.data", serializer)


def test_abc_cannot_be_instantiated():
    with pytest.raises(TypeError):
        TrialRepository()  # type: ignore[abstract]


def test_new_repository_is_empty(repo):
    assert repo.list_all() == []


def test_add_then_get_returns_same_record(repo):
    record = make_record()
    repo.add(record)
    assert repo.get("FI-001") == record


def test_get_unknown_id_returns_none(repo):
    assert repo.get("NOPE") is None


def test_list_all_keeps_insertion_order(repo):
    records = [make_record("B"), make_record("A"), make_record("C")]
