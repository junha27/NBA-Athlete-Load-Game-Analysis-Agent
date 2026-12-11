import os
import pandas as pd
import streamlit as st
from nba_load.storage import load
from nba_load.service import analyze, markdown

st.set_page_config(page_title="NBA Athlete Load", layout="wide")
st.title("NBA Athlete Load & Game Analysis")
st.warning("합성 예시 — 출전 시간은 경기 참여량입니다. 개인 피로도나 부상 위험을 산출하지 않습니다.")
data = load(os.getenv("NBA_DATA"))
season = st.selectbox("시즌", sorted({g.season for g in data.games}))
team = st.selectbox("팀", sorted({t for g in data.games if g.season == season for t in (g.home,g.away)}))
game_id = st.selectbox("경기", [g.game_id for g in data.games if g.season == season and team in (g.home,g.away)], index=None)
game_tab, trend_tab, scenario_tab, schedule_tab, history_tab = st.tabs(["경기 분석", "시즌 추세", "로테이션 비교", "일정 검토", "계획 이력"])
with game_tab:
    if game_id:
        result = analyze(data,game_id)
        info = result["teams"][team]
        st.subheader("최종 점수와 쿼터별 득실")
        st.write(result["score"])
        st.bar_chart(pd.DataFrame({"득실": info["quarter_margins"]},index=["Q1","Q2","Q3","Q4"]+[f"OT{i+1}" for i in range(len(info["quarter_margins"])-4)]))
        st.subheader("출전 시간 및 경기 전 7일 참여량")
        st.dataframe(pd.DataFrame([{"선수":p["player_id"],"출전 시간":p["minutes"],"경기 전 7일":p["windows"]["7"]["minutes"],"4쿼터":p["q4_minutes"],"연장":p["overtime_minutes"],"출처":str(p["source"])} for p in info["players"]]))
        st.subheader("팀별 경기 간격·백투백·경기장 직선 거리")
        st.json({t:v["context"] for t,v in result["teams"].items()})
        st.subheader("결장·로테이션·기록 출처")
        st.json({"주요 선수 결장":info["key_absences"],"공식 가용성":info["availability"],"로테이션":info["rotation_changes"],"출처":result["source"]})
        st.subheader("비교 경기 및 제외 사유")
        st.write(info["comparison"]["criteria"],info["comparison"]["conclusion"])
        st.dataframe(pd.DataFrame(info["comparison"]["games"]))
        st.json(info["comparison"]["excluded"])
        st.subheader("한국어 분석 및 데이터 한계")
        st.markdown(markdown(result))
        st.download_button("분석 JSON",__import__("json").dumps(result,ensure_ascii=False,indent=2),file_name=f"{game_id}.json")

from nba_load.v2_dashboard import render_v2
from nba_load.v3_dashboard import render_v3
render_v3(schedule_tab, history_tab, season, team)
render_v2(trend_tab, scenario_tab, season, team)
