from dataclasses import dataclass
from datetime import date, datetime
from enum import Enum

from errors import TrialValidationError


class Phase(Enum):
    I = "I"
    II = "II"
    III = "III"
    IV = "IV"


class TrialStatus(Enum):
    PLANNED = "planned"
    ACTIVE = "active"
    COMPLETED = "completed"
    SUSPENDED = "suspended"


def _require(condition: bool, field: str, message: str) -> None:
    if not condition:
        raise TrialValidationError(field, message)


@dataclass(frozen=True)
class TrialRecord:

    trial_id: str
    title: str
    phase: Phase
    status: TrialStatus
    participants: int
    start_date: date

    def __post_init__(self) -> None:
        _require(
            isinstance(self.trial_id, str) and self.trial_id.strip() != "",
            "trial_id",
            "має бути непорожнім рядком",
        )
        _require(
            isinstance(self.title, str) and self.title.strip() != "",
            "title",
            "має бути непорожнім рядком",
        )
        _require(isinstance(self.phase, Phase), "phase", "має бути Phase")
        _require(
            isinstance(self.status, TrialStatus), "status", "має бути TrialStatus"
        )
        _require(
            isinstance(self.participants, int)
            and not isinstance(self.participants, bool),
            "participants",
            "має бути цілим числом",
        )
        _require(self.participants >= 0, "participants", "не може бути від'ємним")
        _require(
            isinstance(self.start_date, date)
            and not isinstance(self.start_date, datetime),
            "start_date",
            "має бути датою (date)",
        )
