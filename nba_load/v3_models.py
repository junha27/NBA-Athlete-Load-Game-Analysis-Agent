from datetime import datetime
from typing import Literal
from pydantic import Field, model_validator
from .v2_models import Strict, V2Data, CompareRequest


class Venue(Strict):
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    source: str
    published_at: datetime


class V3Data(V2Data):
    venues: dict[str, Venue] = Field(default_factory=dict)


class ReviewRules(Strict):
    rest_lt_hours: float = Field(default=24, ge=0)
    player_minutes7_ge: float = Field(default=120, ge=0)
    label: str = "사용자 입력 기준"


class ScheduleQuery(Strict):
    season: str
    team_id: str
    period_start: datetime
    period_end: datetime
    as_of: datetime
    rules: ReviewRules = Field(default_factory=ReviewRules)

    @model_validator(mode="after")
    def ordered(self):
        if self.period_end < self.period_start:
            raise ValueError("기간 종료는 시작 이후여야 합니다")
        return self


class SavePlan(Strict):
    request_id: str = Field(min_length=1, max_length=200)
    plan_id: str = Field(pattern=r"^[A-Za-z0-9_-]{1,100}$")
    expected_version: int = Field(ge=0)
    game_id: str
    selected: Literal["baseline", "alternative"]
    scenario: CompareRequest
    memo: str = Field(min_length=1)


class ConfirmPlan(Strict):
    request_id: str = Field(min_length=1, max_length=200)
    version: int = Field(ge=1)
    expected_version: int = Field(ge=1)
    memo: str = Field(min_length=1)


class ReviewNote(Strict):
    request_id: str = Field(min_length=1, max_length=200)
    team_id: str
    text: str = Field(min_length=1)
    source: str = Field(min_length=1)
