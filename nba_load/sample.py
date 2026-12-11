from datetime import datetime, timedelta, timezone
from .models import Box, Game, Dataset, Availability


def sample() -> Dataset:
    games = []
    base = datetime(2026, 11, 1, 0, tzinfo=timezone.utc)
    for i, day in enumerate([0, 2, 4, 6, 8, 10, 12, 13, 15, 17, 19, 20]):
        start = base + timedelta(days=day)
        home, away = ("A", "B") if i % 3 else ("B", "A")
        ot = int(i in (6, 11))
        quarters = {"A": [25, 26, 24, 20] + ([8] if ot else []), "B": [24, 24, 25, 22] + ([12] if ot else [])}
        boxes = []
        for team in ("A", "B"):
            for n in range(8):
                absent = team == "A" and n == 0 and i == 11
                minutes = 0 if absent else ([36, 34, 32, 30, 28, 28, 26, 26][n] + (25 / 8 if ot else 0))
                if i == 11 and team == "A" and not absent:
                    minutes += (36 + 25 / 8) / 7
                boxes.append(Box(player_id=f"{team}{n}", team_id=team, played=not absent,
                    starter=n < 5, key_player=n == 0, minutes=None if i == 4 and n == 7 else minutes,
                    points=0 if absent else 12, fgm=0 if absent else 4, fga=0 if absent else 10,
                    three_pm=0 if absent else 2, fta=0 if absent else 2, rebounds=4,
                    offensive_rebounds=None if i == 2 else 1, assists=3, turnovers=0 if absent else 2,
                    fouls=2, period_minutes={"Q4": 0 if absent else 6, "OT1": 0 if absent else 3} if ot else None,
                    as_of=start + timedelta(hours=3)))
        for team in ("A", "B"):
            active = [b for b in boxes if b.team_id == team and b.played]
            for j, box in enumerate(active):
                box.points = sum(quarters[team]) // len(active) + int(j < sum(quarters[team]) % len(active))
                box.fgm = box.points // 2
                box.three_pm = box.points % 2
                box.fga = box.fgm + 5
        games.append(Game(game_id=f"S{i:02}", season="2026-27", start=start,
            end=None if i == 10 else start + timedelta(hours=2, minutes=40 if ot else 15),
            timezone="America/New_York", home=home, away=away,
            arena="Neutral Arena" if i == 11 else f"{home} Arena",
            coordinates=(41.88, -87.63) if i == 11 else ((40.75, -73.99) if home == "A" else (42.36, -71.06)),
            score={t: sum(q) for t, q in quarters.items()}, quarters=quarters, overtime=ot, boxes=boxes,
            possessions={"A": 99, "B": 100} if i % 2 else None,
            period_possessions={"Q4": {"A": 24, "B": 25}, "OT1": {"A": 10, "B": 10}} if ot else None,
            availability=[Availability(player_id="A0", status="out", reason="합성 공식 기록: 개인 사유",
                official=True, source="synthetic-official-bulletin", as_of=start - timedelta(hours=2))] if i == 11 else [],
            as_of=start + timedelta(hours=3)))
    return Dataset(games=games)
