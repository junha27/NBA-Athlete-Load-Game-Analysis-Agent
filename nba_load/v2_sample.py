from datetime import timedelta
from .sample import sample
from .models import Availability
from .v2_models import (V2Data, ScheduledGame, Membership, Actual, AvailabilityRecord,
                        CompareRequest, Plan, GamePlan, Allocation)


def demo_data():
    history = sample()
    base = history.games[0].start
    trade = history.games[9].start - timedelta(hours=12)
    for g in history.games[9:]:
        for b in g.boxes:
            if b.player_id == "A7": b.player_id = "C7"
            elif b.player_id == "B7": b.player_id = "A7"
    schedule = [ScheduledGame(game_id=g.game_id, season=g.season,start=g.start,
        end=g.end or g.start+timedelta(hours=2.5), timezone=g.timezone,home=g.home,away=g.away,
        source="synthetic-schedule-v2", published_at=base-timedelta(days=20)) for g in history.games]
    for i, day in enumerate((21,22,26),1):
        start=base+timedelta(days=day)
        schedule.append(ScheduledGame(game_id=f"F0{i}",season="2026-27",start=start,
            end=start+timedelta(hours=2.5),timezone="America/New_York",home="A" if i%2 else "B",
            away="B" if i%2 else "A",source="synthetic-schedule-v2",published_at=base-timedelta(days=20)))
    roster=[]
    for team in ("A","B"):
        for n in range(8):
            roster.append(Membership(player_id=f"{team}{n}",team_id=team,start=base,
                end=trade if n==7 else None,published_at=base-timedelta(days=20),source="synthetic-roster-v2"))
    for pid,team in (("A7","B"),("C7","A")):
        roster.append(Membership(player_id=pid,team_id=team,start=trade,published_at=trade,source="synthetic-trade-v2"))
    actuals=[Actual(game_id=g.game_id,box=b.model_copy(deep=True),published_at=b.as_of) for g in history.games for b in g.boxes]
    # Fully partition OT minutes where observed, retain a missing OT split for one player.
    for a in actuals:
        g=next(g for g in history.games if g.game_id==a.game_id)
        if g.overtime:
            ot=0 if not a.box.played else 25/(7 if g.game_id=="S11" and a.box.team_id=="A" else 8)
            a.box.period_minutes={"OT1":ot,"Q4":0 if not a.box.played else 6}
            if a.box.player_id=="A1" and g.game_id=="S11": a.box.period_minutes=None
    actuals[5].published_at=None  # publication unknown, never assumed available pregame
    original=next(a for a in actuals if a.game_id=="S10" and a.box.player_id=="A0")
    corrected=original.model_copy(deep=True)
    corrected.box.minutes=40
    corrected.box.as_of=base+timedelta(days=24)
    corrected.published_at=corrected.box.as_of
    corrected.box.source="synthetic-correction-v2"
    actuals.append(corrected)
    availability=[AvailabilityRecord(game_id=g.game_id,record=a,published_at=a.as_of) for g in history.games for a in g.availability]
    late=Availability(player_id="A0",status="out",reason="합성 예시: 늦은 공지",official=True,
        source="synthetic-late-bulletin",as_of=base+timedelta(days=22,hours=1))
    availability.append(AvailabilityRecord(game_id="F01",record=late,published_at=late.as_of))
    return V2Data(history=history,schedule=schedule,roster=roster,actuals=actuals,availability=availability,
        coverage_start=base,coverage_end=base+timedelta(days=21))


def demo_request(data=None, game_ids=("F01","F02"), team_id="A"):
    data=data or demo_data()
    first=next(g for g in data.schedule if g.game_id==game_ids[0])
    cutoff=first.start-timedelta(hours=1)
    roster=sorted(m.player_id for m in data.roster if m.team_id==team_id and m.start<=first.start and (m.end is None or first.start<m.end))
    allocations=[Allocation(player_id=p,minutes=m,role="starter" if i<5 else "bench")
                 for i,(p,m) in enumerate(zip(roster,[36,34,32,30,28,28,26,26]))]
    baseline=Plan(name="기준안",source="synthetic-coaching-plan-v2",games=[GamePlan(game_id=g,players=[p.model_copy() for p in allocations]) for g in game_ids])
    alternative=baseline.model_copy(deep=True)
    alternative.name="대안"
    for g in alternative.games:
        g.players[0].minutes=30
        g.players[-1].minutes+=6
    return CompareRequest(team_id=team_id,cutoff=cutoff,baseline=baseline,alternative=alternative)
