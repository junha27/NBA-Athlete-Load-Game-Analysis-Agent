from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from pathlib import Path
import sqlite3
import pytest
from fastapi.testclient import TestClient
from streamlit.testing.v1 import AppTest
from nba_load.api import app
from nba_load.plan_store import PlanStore, Conflict
from nba_load.v3_models import SavePlan, ConfirmPlan
from nba_load.v3_sample import demo_data_v3, demo_query, demo_scenario
from nba_load.v3_demo import seed_demo
from nba_load.v3_service import (schedule_review, save_plan, saved_review, season_summary,
                                 recalculate, MATCH, NO_MATCH, PENDING)


def save_request(data,key="one",version=0,selected="alternative",plan_id="test-plan"):
    return SavePlan(request_id=key,plan_id=plan_id,expected_version=version,game_id="S11",
        selected=selected,scenario=demo_scenario(data),memo="합성 계획 메모")


def pre_store(path,data,minutes=10):
    return PlanStore(path,clock=lambda:demo_scenario(data).cutoff+timedelta(minutes=minutes),clock_mode="test-synthetic")


def target(result,gid="S11"):
    return next(r for r in result["rows"] if r["game_id"]==gid)


def test_rule_boundaries_start_vs_end_and_missing_end():
    d=demo_data_v3();q=demo_query(d)
    g=next(g for g in d.history.games if g.game_id=="S07")
    previous=next(g for g in d.history.games if g.game_id=="S06")
    previous.end=g.start-timedelta(hours=24)
    r=target(schedule_review(d,q),"S07")
    assert r["rules"][0]["value"]==24 and r["rules"][0]["status"]==NO_MATCH
    previous.end=g.start-timedelta(hours=24)+timedelta(seconds=1)
    assert target(schedule_review(d,q),"S07")["rules"][0]["status"]==MATCH
    previous.end=g.start+timedelta(hours=1)
    assert target(schedule_review(d,q),"S07")["rules"][0]["status"]==PENDING
    r=target(schedule_review(d,q))
    assert r["previous_end_rest_hours"] is None and r["start_gap_hours"]==24
    assert r["rules"][0]["status"]==PENDING
    assert r["straight_line_km"]>0 and r["distance_sources"]
    q.rules.player_minutes7_ge=144
    p=next(p for p in target(schedule_review(d,q))["players"] if p["player_id"]=="A0")
    assert p["value"]==144 and p["status"]==MATCH
    q.rules.player_minutes7_ge=144.001
    assert next(p for p in target(schedule_review(d,q))["players"] if p["player_id"]=="A0")["status"]==NO_MATCH


def test_review_list_missing_vs_confirmed_zero():
    d=demo_data_v3();q=demo_query(d)
    a=next(a for a in d.actuals if a.game_id=="S10" and a.box.player_id=="A0")
    a.box.played=False;a.box.minutes=None
    p=next(p for p in target(schedule_review(d,q))["players"] if p["player_id"]=="A0")
    assert p["value"]==108
    assert next(e for e in p["window"]["actual_evidence"] if e["game_id"]=="S10")["minutes"]==0
    d.actuals=[a for a in d.actuals if not(a.game_id=="S10" and a.box.player_id=="A0")]
    p=next(p for p in target(schedule_review(d,q))["players"] if p["player_id"]=="A0")
    assert p["value"] is None and p["observed_minutes"]==108 and p["status"]==PENDING
    assert p["window"]["missing"][0]["game_id"]=="S10"


def test_retry_conflict_immutability_and_replay(tmp_path):
    d=demo_data_v3();s=pre_store(tmp_path/"plans.db",d);request=save_request(d)
    first=save_plan(d,s,request)
    assert save_plan(d,s,request)==first
    assert len(s.history()["versions"])==1
    changed=request.model_copy(update={"memo":"다른 내용"})
    with pytest.raises(Conflict): save_plan(d,s,changed)
    with pytest.raises(Conflict): save_plan(d,s,save_request(d,key="stale"))
    original=recalculate(s,"test-plan",1)
    d.actuals[0].box.minutes=40
    assert save_plan(d,s,request)==first  # source refresh between client retries
    assert recalculate(s,"test-plan",1)==original
    with s.connect() as conn:
        with pytest.raises(sqlite3.IntegrityError): conn.execute("UPDATE versions SET memo='overwrite'")
    assert original["analysis"]["valid"]


def test_concurrent_edits_preserve_versions(tmp_path):
    d=demo_data_v3();path=tmp_path/"concurrent.db"
    s=pre_store(path,d)
    save_plan(d,s,save_request(d))
    def edit(key):
        try: return save_plan(d,pre_store(path,d,11),save_request(d,key=key,version=1))["version"]
        except Conflict: return "conflict"
    with ThreadPoolExecutor(max_workers=2) as pool: result=list(pool.map(edit,["edit-a","edit-b"]))
    assert sorted(map(str,result))==["2","conflict"]
    assert [v["version"] for v in s.history()["versions"]]==[1,2]


def test_concurrent_same_request_creates_one_version(tmp_path):
    d=demo_data_v3();path=tmp_path/"retry.db"
    request=save_request(d)
    def retry(_): return save_plan(d,pre_store(path,d),request)
    with ThreadPoolExecutor(max_workers=2) as pool: responses=list(pool.map(retry,range(2)))
    assert responses[0]==responses[1]
    assert len(PlanStore(path).history()["versions"])==1


def test_explicit_older_version_confirmation(tmp_path):
    d=demo_data_v3();s=pre_store(tmp_path/"choice.db",d)
    save_plan(d,s,save_request(d,selected="baseline"))
    save_plan(d,s,save_request(d,key="second",version=1))
    s.confirm("test-plan",ConfirmPlan(request_id="choose-one",version=1,expected_version=2,memo="명시적으로 버전 1 선택"))
    r=saved_review(d,s,"S11","A",d.coverage_end)
    assert r["confirmed_plan"]["version"]==1
    p=next(p for p in r["rows"] if p["player_id"]=="A0")
    assert p["planned_minutes"]==36 and p["regulation_difference"]==-2


def test_demo_review_and_summary(tmp_path):
    d=demo_data_v3();path=tmp_path/"demo.db"
    first=seed_demo(path,d)
    assert seed_demo(path,d)==first
    s=PlanStore(path)
    assert len(s.history()["versions"])==2 and len(s.history()["confirmations"])==1
    r=saved_review(d,s,"S11","A",d.coverage_end)
    p=next(p for p in r["rows"] if p["player_id"]=="A0")
    assert (p["planned_minutes"],p["regulation"],p["overtime"],p["regulation_difference"])==(30,34,4,4)
    assert p["display"]=="정규시간 계획 대비 +4분, 연장 출전 4분"
    unknown=next(p for p in r["rows"] if p["player_id"]=="A1")
    assert unknown["total"]==38 and unknown["regulation_difference"] is None
    assert r["postgame_notes"][0]["source"]=="synthetic-staff-note-v3" and r["availability"][0]["source"]
    summary=season_summary(d,s,"2026-27","A",d.coverage_end)
    assert summary["confirmed_games"]==1 and summary["comparable_games"]==1 and summary["fully_comparable_games"]==0
    p=next(p for p in summary["players"] if p["player_id"]=="A0")
    assert p["denominator"]==1 and p["mean_absolute_regulation_difference"]==4
    excluded=next(p for p in summary["players"] if p["player_id"]=="A1")
    assert excluded["denominator"]==0 and excluded["mean_absolute_regulation_difference"] is None
    assert any(e["player_id"]=="A1" for e in summary["exclusions"])


@pytest.mark.parametrize("offset",[0,1])
def test_at_or_after_tip_confirmation_excluded(tmp_path,offset):
    d=demo_data_v3();path=tmp_path/"late.db"
    s=pre_store(path,d)
    save_plan(d,s,save_request(d))
    game=next(g for g in d.history.games if g.game_id=="S11")
    late=PlanStore(path,clock=lambda:game.start+timedelta(seconds=offset))
    late.confirm("test-plan",ConfirmPlan(request_id="late-confirm",version=1,expected_version=1,memo="늦은 확정"))
    r=saved_review(d,s,"S11","A",d.coverage_end)
    assert r["confirmed_plan"] is None and r["status"]=="경기 전 확정 계획 없음"
    assert all(p["regulation_difference"] is None for p in r["rows"])


def test_new_draft_and_late_confirmation_do_not_replace_pregame_version(tmp_path):
    d=demo_data_v3();path=tmp_path/"revisions.db";seed_demo(path,d)
    game=next(g for g in d.history.games if g.game_id=="S11")
    s=PlanStore(path,clock=lambda:game.end+timedelta(minutes=1))
    req=save_request(d,key="postgame-change",version=2,plan_id="demo-A-S11")
    req.scenario.alternative.games[0].players[0].minutes=31
    req.scenario.alternative.games[0].players[-1].minutes=31
    save_plan(d,s,req)
    s.confirm("demo-A-S11",ConfirmPlan(request_id="late-three",version=3,expected_version=3,memo="경기 후 확정"))
    r=saved_review(d,s,"S11","A",d.coverage_end)
    assert r["confirmed_plan"]["version"]==2 and r["postgame_change_memos"][0]["version"]==3
    assert len(s.history()["versions"])==3 and len(s.history()["confirmations"])==2


def test_api_routes_conflicts_no_client_backdating(tmp_path,monkeypatch):
    monkeypatch.setenv("NBA_PLAN_DB",str(tmp_path/"api.db"))
    c=TestClient(app);d=demo_data_v3()
    assert c.post("/schedule/review",json=demo_query(d).model_dump(mode="json")).status_code==200
    seeded=c.post("/demo/v3");assert seeded.status_code==200
    assert seeded.json()["review"]["confirmed_plan"]["version"]==2
    req=save_request(d,key="api-save",plan_id="api-plan").model_dump(mode="json")
    saved=c.post("/plans",json=req)
    assert saved.status_code==200 and c.post("/plans",json=req).json()==saved.json()
    req["request_id"]="conflict"
    assert c.post("/plans",json=req).status_code==409
    req["created_at"]="2026-11-20T23:10:00+00:00"
    assert c.post("/plans",json=req).status_code==422
    assert c.get("/plans/api-plan").json()["versions"][0]["clock_mode"]=="server"
    assert c.get("/plans/api-plan/versions/1/recalculate").status_code==200
    confirm={"request_id":"api-confirm","version":1,"expected_version":1,"memo":"실제 서버 시각 확정"}
    assert c.post("/plans/api-plan/confirm",json=confirm).status_code==200
    response=c.get("/games/S11/plan-review",params={"team":"A","as_of":d.coverage_end.isoformat()})
    assert response.status_code==200 and response.json()["confirmed_plan"]["plan_id"]=="demo-A-S11"
    assert c.get("/seasons/2026-27/plan-summary",params={"team":"A","as_of":d.coverage_end.isoformat()}).status_code==200
    assert c.get("/plans/missing").status_code==404


def test_streamlit_schedule_to_comparison_confirmation_and_review(tmp_path,monkeypatch):
    monkeypatch.setenv("NBA_PLAN_DB",str(tmp_path/"screen.db"))
    at=AppTest.from_file(Path(__file__).resolve().parents[1]/"nba_load/dashboard.py").run(timeout=30)
    assert not at.exception
    assert [t.label for t in at.tabs][-2:]==["일정 검토","계획 이력"]
    next(b for b in at.button if b.label=="선택 경기로 v2 비교 열기").click().run(timeout=30)
    assert not at.exception
    next(x for x in at.checkbox if x.key=="v3-flow-sim").check().run(timeout=30)
    next(b for b in at.button if b.key=="v3-flow-save").click().run(timeout=30)
    assert not at.exception
    next(b for b in at.button if b.key=="v3-flow-confirm").click().run(timeout=30)
    assert not at.exception
    tables=[t.value for t in at.tabs[3].dataframe if "확정 계획(분)" in t.value.columns]
    player=tables[0].loc[tables[0]["선수"]=="A0"].iloc[0]
    assert player["확정 계획(분)"]==30 and player["실제 정규시간(분)"]==34
    assert player["실제 연장(분)"]==4 and player["정규시간 편차(분)"]==4
    assert len(at.tabs[4].dataframe[0].value)==1
