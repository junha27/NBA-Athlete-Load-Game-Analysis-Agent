from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field, model_validator


class Record(BaseModel):
    source: str = "synthetic-generator-v1"
    as_of: datetime

    @model_validator(mode="after")
    def aware(self):
        for name in ("as_of", "start", "end"):
            value = getattr(self, name, None)
            if value is not None and value.utcoffset() is None:
                raise ValueError(f"{name}: timezone required")
        return self


class Box(Record):
    player_id: str
    team_id: str
    played: bool
    starter: bool = False
    key_player: bool = False
    minutes: float | None = Field(default=None, ge=0)
    points: int | None = Field(default=None, ge=0)
    fgm: int | None = Field(default=None, ge=0)
    fga: int | None = Field(default=None, ge=0)
    three_pm: int | None = Field(default=None, ge=0)
    fta: int | None = Field(default=None, ge=0)
    rebounds: int | None = Field(default=None, ge=0)
    offensive_rebounds: int | None = Field(default=None, ge=0)
    assists: int | None = Field(default=None, ge=0)
    turnovers: int | None = Field(default=None, ge=0)
    fouls: int | None = Field(default=None, ge=0)
    period_minutes: dict[str, float] | None = None


class Availability(Record):
    player_id: str
    status: str
    reason: str | None = None
    official: bool = False


class Game(Record):
    game_id: str
    season: str
    start: datetime
    end: datetime | None = None
    timezone: str
    home: str
    away: str
    arena: str
    coordinates: tuple[float, float] | None = None
    score: dict[str, int]
    quarters: dict[str, list[int]]
    overtime: int = Field(default=0, ge=0)
    boxes: list[Box]
    possessions: dict[str, float] | None = None
    period_possessions: dict[str, dict[str, float]] | None = None
    availability: list[Availability] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_game(self):
        from zoneinfo import ZoneInfo
        ZoneInfo(self.timezone)
        if self.home == self.away or (self.end and self.end <= self.start):
            raise ValueError("invalid teams or times")
        if set(self.score) != {self.home,self.away} or set(self.quarters) != {self.home,self.away}:
            raise ValueError("score teams mismatch")
        for team in (self.home, self.away):
            if any(n < 0 for n in self.quarters[team]):
                raise ValueError("negative period score")
            if len(self.quarters[team]) != 4 + self.overtime:
                raise ValueError("period count mismatch")
            if sum(self.quarters[team]) != self.score[team]:
                raise ValueError("score mismatch")
        for b in self.boxes:
            if b.team_id not in (self.home, self.away):
                raise ValueError("unknown team")
            if b.minutes is not None and b.minutes > 48 + 5 * self.overtime:
                raise ValueError("minutes exceed duration")
            if not b.played and b.minutes not in (None, 0):
                raise ValueError("DNP minutes")
            if b.fgm is not None and b.fga is not None and b.fgm > b.fga:
                raise ValueError("FGM exceeds FGA")
            if b.three_pm is not None and b.fgm is not None and b.three_pm > b.fgm:
                raise ValueError("3PM exceeds FGM")
        if len({b.player_id for b in self.boxes}) != len(self.boxes):
            raise ValueError("duplicate player")
        return self


class Dataset(BaseModel):
    kind: Literal["synthetic"] = "synthetic"
    games: list[Game]

    @model_validator(mode="after")
    def unique(self):
        if len({g.game_id for g in self.games}) != len(self.games):
            raise ValueError("duplicate game_id")
        return self
