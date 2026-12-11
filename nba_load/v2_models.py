"""Versioned inputs; v1 Dataset and its API contract remain unchanged."""
from datetime import datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, model_validator
from .models import Dataset, Box, Availability


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

    @model_validator(mode="after")
    def aware(self):
        for value in self.__dict__.values():
            if isinstance(value, datetime) and value.utcoffset() is None:
                raise ValueError("시각에는 UTC 오프셋이 필요합니다")
        return self


class ScheduledGame(Strict):
    game_id: str
    season: str
    start: datetime
    end: datetime  # planned end, explicitly an assumption for future games
    timezone: str
    home: str
    away: str
    source: str
    published_at: datetime

    @model_validator(mode="after")
    def valid(self):
        from zoneinfo import ZoneInfo
        ZoneInfo(self.timezone)
        if self.end <= self.start or self.home == self.away:
            raise ValueError("잘못된 일정")
        return self


class Membership(Strict):
    player_id: str
    team_id: str
    start: datetime
    end: datetime | None = None
    published_at: datetime
    source: str


class Actual(Strict):
    game_id: str
    box: Box
    published_at: datetime | None


class AvailabilityRecord(Strict):
    game_id: str
    record: Availability
    published_at: datetime | None


class V2Data(Strict):
    label: Literal["합성 예시"] = "합성 예시"
    history: Dataset
    schedule: list[ScheduledGame]
    roster: list[Membership]
    actuals: list[Actual]
    availability: list[AvailabilityRecord] = Field(default_factory=list)
    coverage_start: datetime
    coverage_end: datetime

    @model_validator(mode="after")
    def unique(self):
        ids = [g.game_id for g in self.schedule]
        if len(ids) != len(set(ids)):
            raise ValueError("일정 경기 ID 중복")
        for m in self.roster:
            if m.end and m.end <= m.start:
                raise ValueError("선수 등록 기간 오류")
        if self.coverage_end < self.coverage_start:
            raise ValueError("관측 범위 오류")
        schedules={g.game_id:g for g in self.schedule}
        history={g.game_id:g for g in self.history.games}
        for gid,g in history.items():
            s=schedules.get(gid)
            if not s or (s.start,s.home,s.away,s.season)!=(g.start,g.home,g.away,g.season):
                raise ValueError("과거 경기와 일정이 일치하지 않습니다")
        for a in self.actuals:
            g=history.get(a.game_id)
            if not g or a.box.team_id not in (g.home,g.away):
                raise ValueError("실제 기록의 경기·팀 참조 오류")
            if a.box.minutes is not None and a.box.minutes>48+5*g.overtime:
                raise ValueError("실제 출전 시간이 경기 길이를 초과합니다")
        for i,m in enumerate(self.roster):
            for other in self.roster[i+1:]:
                if m.player_id==other.player_id and (m.end is None or other.start<m.end) and (other.end is None or m.start<other.end):
                    raise ValueError("선수 등록 기간이 겹칩니다")
        return self


class Allocation(Strict):
    player_id: str
    minutes: float = Field(ge=0, le=48)
    role: Literal["starter", "bench"]


class GamePlan(Strict):
    game_id: str
    players: list[Allocation]


class Plan(Strict):
    name: str
    source: str
    games: list[GamePlan]


class CompareRequest(Strict):
    team_id: str
    cutoff: datetime
    baseline: Plan
    alternative: Plan
