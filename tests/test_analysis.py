from datetime import timedelta
import pytest
from fastapi.testclient import TestClient
from streamlit.testing.v1 import AppTest
from nba_load.sample import sample
from nba_load.service import analyze, context, ratio
from nba_load.api import app


def test_overtime_missing_zero():
    d = sample()
    r = analyze(d,"S11")
    assert "OT1" in r["teams"]["A"]["periods"]
    assert r["teams"]["A"]["players"][0]["minutes"] == 0
    assert analyze(d,"S04")["teams"]["A"]["players"][7]["minutes"] is None
    assert analyze(d,"S03")["teams"]["A"]["periods"]["Q4"]["offensive_rating"] is None
    assert ratio(1,0) is None


def test_timezone_b2b_and_fallback():
    d = sample()
    g = d.games[-1]
    c = context(d,g,"A")
    assert c["back_to_back"] is True
    assert c["rest_hours"] is None
    assert c["start_gap_hours"] == 24
    # UTC midnight boundaries do not define game dates: both in New York same date.
    prev = d.games[-2]
    prev.start = g.start-timedelta(hours=2)
    prev.end = None
    prev.as_of = g.start-timedelta(hours=1)
    assert context(d,g,"A")["back_to_back"] is False


def test_no_future_leakage():
    d = sample()
    before = analyze(d,"S07")["teams"]["A"]
    d.games[-1].boxes[1].minutes = 999
    d.games[7].boxes[1].minutes = 999
    after = analyze(d,"S07")["teams"]["A"]
    assert before["pre7_minutes"] == after["pre7_minutes"]
    assert before["context"] == after["context"]
    d.games[6].boxes[1].as_of = d.games[7].start+timedelta(seconds=1)
    assert analyze(d,"S07")["teams"]["A"]["players"][1]["windows"]["7"]["minutes"] is None


def test_validation():
    raw = sample().model_dump()
    raw["games"][0]["start"] = raw["games"][0]["start"].replace(tzinfo=None)
    with pytest.raises(ValueError):
        from nba_load.models import Dataset
        Dataset.model_validate(raw)


def test_past_context_not_rewritten_by_future_results():
    d = sample()
    target = d.games[6]
    before = context(d,target,"A")
    d.games[7].score["A"] = 999
    assert context(d,target,"A") == before
    past_context = context(d,d.games[3],"A")
    d.games[5].score["A"] = 888
    assert context(d,d.games[3],"A") == past_context


def test_dst_calendar_rule():
    from datetime import datetime, timezone
    d = sample()
    prev, game = d.games[-2:]
    prev.start = datetime(2026,11,1,3,30,tzinfo=timezone.utc)
    prev.end = None
    prev.as_of = prev.start+timedelta(hours=1)
    game.start = datetime(2026,11,2,4,30,tzinfo=timezone.utc)
    # 25 elapsed hours, October 31 and November 1 local dates across DST.
    c = context(d,game,"A")
    assert c["back_to_back"] is True
    assert c["start_gap_hours"] == 25


def test_api():
    client = TestClient(app)
    assert client.get("/games/S11/analysis").json() == analyze(sample(),"S11")
    assert client.get("/games/nope/analysis").status_code == 404


def test_dashboard():
    from pathlib import Path
    at = AppTest.from_file(Path(__file__).resolve().parents[1]/"nba_load/dashboard.py").run(timeout=30)
    assert not at.exception
    at.selectbox[2].select("S11").run(timeout=30)
    assert not at.exception
