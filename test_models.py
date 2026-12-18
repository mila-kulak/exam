from dataclasses import FrozenInstanceError, replace
from datetime import date, datetime

import pytest

from errors import (
    DuplicateTrialError,
    StorageError,
    TrialNotFoundError,
    TrialStorageError,
    TrialValidationError,
)
from models import Phase, TrialRecord, TrialStatus


def make_record(**overrides) -> TrialRecord:
    fields = dict(
        trial_id="FI-001",
        title="Тест ліків від головного болю",
        phase=Phase.II,
        status=TrialStatus.ACTIVE,
        participants=120,
        start_date=date(2026, 3, 1),
    )
    fields.update(overrides)
    return TrialRecord(**fields)


def test_valid_record_keeps_values():
    record = make_record()
    assert record.trial_id == "FI-001"
    assert record.phase is Phase.II
    assert record.status is TrialStatus.ACTIVE
    assert record.participants == 120
    assert record.start_date == date(2026, 3, 1)


def test_zero_participants_is_allowed_boundary():
    assert make_record(participants=0).participants == 0


def test_records_with_same_fields_are_equal_and_hashable():
    assert make_record() == make_record()
    assert len({make_record(), make_record()}) == 1


def test_record_is_frozen():
    record = make_record()
    with pytest.raises(FrozenInstanceError):
        record.participants = 5


def test_replace_creates_new_validated_record():
    record = make_record()
    changed = replace(record, status=TrialStatus.COMPLETED)
    assert changed.status is TrialStatus.COMPLETED
    assert record.status is TrialStatus.ACTIVE
    with pytest.raises(TrialValidationError):
        replace(record, participants=-1)


@pytest.mark.parametrize(
    ("field", "bad_value"),
    [
        ("trial_id", ""),
        ("trial_id", "   "),
        ("trial_id", 42),
        ("title", ""),
        ("title", "  "),
        ("phase", "II"),
        ("phase", None),
        ("status", "active"),
        ("participants", -1),
        ("participants", "10"),
        ("participants", 10.0),
        ("participants", True),
        ("start_date", "2026-03-01"),
        ("start_date", datetime(2026, 3, 1, 12, 0)),
    ],
)
def test_invalid_value_raises_error_naming_the_field(field, bad_value):
    with pytest.raises(TrialValidationError) as exc_info:
        make_record(**{field: bad_value})
    assert exc_info.value.field == field
    assert field in str(exc_info.value)


@pytest.mark.parametrize(
    "error_type",
    [TrialValidationError, StorageError, DuplicateTrialError, TrialNotFoundError],
)
def test_all_domain_errors_share_one_base(error_type):
    assert issubclass(error_type, TrialStorageError)
