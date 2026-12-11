from datetime import timedelta
from pathlib import Path
import json
import pytest
from pydantic import ValidationError
from fastapi.testclient import TestClient
from streamlit.testing.v1 import AppTest
from nba_load.api import app
from nba_load.v2_sample import demo_data, demo_request
from nba_load.v2_models import CompareRequest
from nba_load.v2_service import compare, snapshot, review, trends, window


def test_redistribution_and_determinism():
    d=demo_data();q=demo_request(d);r=compare(d,q)
    assert r["valid"]
    rows=[x for x in r["rows"] if x["game_id"]=="F01"]
    assert next(x for x in rows if x["player_id"]=="A0")["difference"]==-6
    assert next(x for x in rows if x["player_id"]=="C7")["difference"]==6
    assert sum(x["difference"] for x in rows)==0
    assert all(x["distribution"]["baseline"]["total_minutes"]==240 for x in r["games"])
    assert r["games"][0]["distribution"]["alternative"]["bench_minutes"]==86
    assert r==compare(d,q)


def test_rolling_second_game_and_expiration():
    d=demo_data();r=compare(d,demo_request(d))
    rows=[x for x in r["rows"] if x["player_id"]=="A0"]
    first,second=[r["windows"]["7"] for r in rows]
    assert first["baseline"]["assumed_minutes"]==36
    assert second["baseline"]["assumed_minutes"]==72
    assert second["alternative"]["assumed_minutes"]==60
    assert second["difference"]==-12
    assert "S08" in {e["game_id"] for e in first["baseline"]["actual_evidence"]}
    assert "S08" not in {e["game_id"] for e in second["baseline"]["actual_evidence"]}
    assert first["baseline"]["actual_observed_minutes"]-second["baseline"]["actual_observed_minutes"]==36
    assert r["games"][1]["spacing"]["back_to_back"] is True


@pytest.mark.parametrize("kind",["sum","duplicate","unregistered","omitted","schedule","past","too_many"])
def test_semantic_validation(kind):
    d=demo_data();q=demo_request(d)
    if kind=="sum": q.baseline.games[0].players[0].minutes-=1
    if kind=="duplicate": q.baseline.games[0].players[1].player_id="A0"
    if kind=="unregistered": q.baseline.games[0].players[1].player_id="NO_PLAYER"
    if kind=="omitted": q.baseline.games[0].players.pop()
    if kind=="schedule": q.alternative.games.pop()
    if kind=="past": q.cutoff=d.schedule[-3].start
    if kind=="too_many": q.baseline.games*=2
    r=compare(d,q)
    assert not r["valid"] and r["validation_errors"][0]["path"]


@pytest.mark.parametrize("minutes",[-1,49,float("nan"),float("inf")])
def test_minutes_range(minutes):
    raw=demo_request().model_dump()
    raw["baseline"]["games"][0]["players"][0]["minutes"]=minutes
    with pytest.raises(ValidationError): CompareRequest.model_validate(raw)


def test_missing_zero_unknown_publication_and_late_correction():
    d=demo_data();q=demo_request(d);selected,excluded=snapshot(d,q.cutoff)
    assert selected[("S10","A0")].box.minutes==36
    assert any(x["source"]=="synthetic-correction-v2" for x in excluded)
    assert any(x["reason"]=="공개 시각 불명" for x in excluded)
    r=compare(d,q)
    assert not r["availability"]["included"]
    assert "reason" not in r["availability"]["excluded"][0]
    zero=selected[("S11","A0")]
    assert zero.box.played is False
    baseline=next(x for x in r["rows"] if x["player_id"]=="A0")["windows"]["7"]["baseline"]
    assert baseline["complete"]
    assert next(e for e in baseline["actual_evidence"] if e["game_id"]=="S11")["minutes"]==0
    d.actuals=[x for x in d.actuals if not(x.game_id=="S11" and x.box.player_id=="A0")]
    missing=next(x for x in compare(d,q)["rows"] if x["player_id"]=="A0")["windows"]["7"]["baseline"]
    assert missing["total_minutes"] is None and missing["missing"]


def test_both_recorded_and_published_clocks():
    d=demo_data();q=demo_request(d)
    original=next(a for a in d.actuals if a.game_id=="S10" and a.box.player_id=="A0")
    original.box.as_of=q.cutoff+timedelta(seconds=1)
    assert ("S10","A0") not in snapshot(d,q.cutoff)[0]
    original.box.as_of=q.cutoff-timedelta(hours=1)
    original.published_at=q.cutoff+timedelta(seconds=1)
    assert ("S10","A0") not in snapshot(d,q.cutoff)[0]


def test_ot_review_no_total_vs_regular_substitution():
    d=demo_data();q=demo_request(d,("S11",));r=review(d,q,"S11",d.coverage_end)
    assert r["valid"]
    unknown=next(x for x in r["rows"] if x["player_id"]=="A1")
    assert unknown["total"] is not None and unknown["regulation_difference"] is None
    assert unknown["overtime"] is None and unknown["actual_regulation_share"] is None
    known=next(x for x in r["rows"] if x["player_id"]=="A2")
    assert known["total"]==known["regulation"]+known["overtime"]
    assert known["regulation_difference"]==known["regulation"]-known["planned_minutes"]
    assert not r["distribution"]["complete"]
    assert next(x for x in r["rows"] if x["player_id"]=="A0")["regulation"]==0


def test_review_complete_distribution():
    d=demo_data();q=demo_request(d,("S09",))
    r=review(d,q,"S09",d.coverage_end,"alternative")
    assert r["distribution"]["complete"]
    assert r["distribution"]["actual_regulation_total"]==240
    player=next(x for x in r["rows"] if x["player_id"]=="A0")
    assert player["regulation_difference"]==6
    assert player["share_difference"]==.025
    assert all(x["overtime"]==0 for x in r["rows"])


def test_transfer_and_coverage():
    d=demo_data();r=trends(d,"2026-27","B",d.coverage_end)
    row=next(x for x in r["rows"] if x["game_id"]=="S09" and x["player_id"]=="A7")
    assert row["team_id"]=="B"
    assert {x["team_id"] for x in row["windows"]["7"]["actual_evidence"]}=={"A","B"}
    a=trends(d,"2026-27","A",d.coverage_end)
    assert not any(x["game_id"]=="S09" and x["player_id"]=="A7" for x in a["rows"])
    assert next(x for x in a["rows"] if x["game_id"]=="S00")["windows"]["14"]["outside_coverage"]
    scenario=compare(d,demo_request(d))
    newcomer=next(x for x in scenario["rows"] if x["player_id"]=="C7")
    assert newcomer["windows"]["14"]["baseline"]["total_minutes"] is None


def test_api_v2_and_invalid_fields():
    c=TestClient(app);q=demo_request()
    r=c.post("/scenarios/compare",json=q.model_dump(mode="json"))
    assert r.status_code==200 and r.json()==compare(demo_data(),q)
    raw=q.model_dump(mode="json");raw["baseline"]["games"][0]["players"][0]["minutes"]=-1
    bad=c.post("/scenarios/compare",json=raw)
    assert bad.status_code==422 and "minutes" in str(bad.json())


def test_new_tabs_demo_button_and_review():
    at=AppTest.from_file(Path(__file__).resolve().parents[1]/"nba_load/dashboard.py").run(timeout=30)
    assert [t.label for t in at.tabs][:3]==["경기 분석","시즌 추세","로테이션 비교"]
    assert len(at.tabs[1].dataframe)>0
    next(b for b in at.button if b.label=="합성 기준안·대안 불러오기").click().run(timeout=30)
    assert not at.exception
    assert at.tabs[2].success[0].value=="기준안·대안: 각 경기 240분 검증 완료"
    table=at.tabs[2].dataframe[0].value
    assert table.loc[table["선수"]=="A0","차이"].tolist()==[-6,-6]
    assert len(at.tabs[2].dataframe)==2
