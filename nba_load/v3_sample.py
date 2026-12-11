from datetime import timedelta
from .v2_sample import demo_data, demo_request
from .v3_models import V3Data, Venue, ScheduleQuery, ReviewRules


def demo_data_v3():
    data=demo_data()
    for a in data.actuals:
        if a.game_id!="S11" or a.box.team_id!="A": continue
        if a.box.player_id=="A0":
            a.box.played=True;a.box.minutes=38;a.box.period_minutes={"OT1":4,"Q4":8}
        else:
            a.box.minutes-=38/7
            a.box.period_minutes={"OT1":3,"Q4":6}
            if a.box.player_id=="A1":
                a.box.minutes=38;a.box.period_minutes=None
            if a.box.player_id=="C7": a.box.minutes-=5/7
        a.box.source="synthetic-verified-box-v3"
    game=next(g for g in data.history.games if g.game_id=="S11")
    game.boxes=[a.box.model_copy(deep=True) for a in data.actuals if a.game_id=="S11"]
    for a in data.availability:
        if a.game_id=="S11":
            a.record.status="available";a.record.reason=None;a.record.source="synthetic-official-availability-v3"
    game.availability=[a.record for a in data.availability if a.game_id=="S11"]
    known=data.coverage_start-timedelta(days=20)
    venues={}
    for s in data.schedule:
        g=next((g for g in data.history.games if g.game_id==s.game_id),None)
        coords=g.coordinates if g else ((40.75,-73.99) if s.home=="A" else (42.36,-71.06))
        if coords: venues[s.game_id]=Venue(latitude=coords[0],longitude=coords[1],source="synthetic-arena-registry-v3",published_at=known)
    return V3Data(**data.model_dump(),venues=venues)


def demo_query(data=None):
    data=data or demo_data_v3()
    return ScheduleQuery(season="2026-27",team_id="A",period_start=data.coverage_start+timedelta(days=12),
        period_end=data.coverage_end,as_of=data.coverage_end,
        rules=ReviewRules(rest_lt_hours=24,player_minutes7_ge=120,label="합성 데모용 기준 — 임상 기준 아님"))


def demo_scenario(data=None,game_id="S11",team="A"):
    return demo_request(data or demo_data_v3(),(game_id,),team)
