import json
import pandas as pd
import streamlit as st
from pydantic import ValidationError
from .v2_models import CompareRequest
from .v2_storage import load_v2
from .v2_sample import demo_request
from .v2_service import compare, trends, review, markdown_v2
import os


def render_v2(trend_tab,scenario_tab,season,team):
    data=load_v2(os.getenv("NBA_V2_DATA"))
    with trend_tab:
        st.subheader("시즌 추세 — 합성 예시")
        st.caption(f"기준 시각: {data.coverage_end.isoformat()} / player_id로 팀 이동 전후를 이어서 집계")
        result=trends(data,season,team,data.coverage_end)
        st.dataframe(pd.DataFrame([{"경기":r["game_id"],"선수":r["player_id"],"경기 소속":r["team_id"],
            "출전 시간":r["total"],"연장":r["overtime"],"7일":r["windows"]["7"]["total_minutes"],
            "14일":r["windows"]["14"]["total_minutes"],"7일 완전성":r["windows"]["7"]["complete"],
            "로테이션 변화":r["rotation_change_minutes"],"출처":str(r["source"])} for r in result["rows"]]))
        st.json(result["games"],expanded=False)
        st.download_button("시즌 추세 JSON",json.dumps(result,ensure_ascii=False,indent=2),"season-trends.json")
    with scenario_tab:
        st.subheader("로테이션 비교 — 합성 예시")
        st.caption("정규시간 240분 계획입니다. 일정의 종료 시각은 가정이며 피로·부상·승패를 예측하지 않습니다.")
        future=[g.game_id for g in data.schedule if g.start>=data.coverage_end]
        ids=st.multiselect("향후 일정 1~3경기",future,default=future[:2],max_selections=3)
        if st.button("합성 기준안·대안 불러오기"):
            if ids:
                request=demo_request(data,tuple(ids),team)
                st.session_state["scenario_json"]=request.model_dump_json(indent=2)
        if "scenario_json" not in st.session_state:
            st.info("버튼 한 번으로 주전 A(A0) 36→30분 합성 예시를 불러오세요.")
            return
        text=st.text_area("계획 JSON 편집 (선수별 minutes·role, cutoff, 경기 ID)",key="scenario_json",height=240)
        try:
            req=CompareRequest.model_validate_json(text)
            result=compare(data,req)
        except (ValidationError,ValueError) as exc:
            st.error(f"수정할 입력 항목: {exc}");return
        if not result["valid"]:
            st.dataframe(pd.DataFrame(result["validation_errors"]));return
        st.success("기준안·대안: 각 경기 240분 검증 완료")
        st.dataframe(pd.DataFrame([{"경기":r["game_id"],"선수":r["player_id"],"기준안":r["baseline_minutes"],
            "대안":r["alternative_minutes"],"차이":r["difference"],"7일 실제 관측":r["windows"]["7"]["baseline"]["actual_observed_minutes"],
            "7일 가정(기준)":r["windows"]["7"]["baseline"]["assumed_minutes"],"7일 가정(대안)":r["windows"]["7"]["alternative"]["assumed_minutes"],
            "7일 합계(대안)":r["windows"]["7"]["alternative"]["total_minutes"],"7일 완전성":r["windows"]["7"]["alternative"]["complete"]} for r in result["rows"]]))
        st.json(result["games"],expanded=False)
        st.json({"가용성":result["availability"],"제외 기록":result["excluded_records"]},expanded=False)
        with st.expander("전체 3·7·14일 누적·근거·누락 상태"):
            st.json(result["rows"])
        for observation in result["observations"]: st.write(observation)
        st.download_button("시나리오 입력 저장",req.model_dump_json(indent=2),"scenario-input.json")
        st.download_button("시나리오 결과 JSON",json.dumps(result,ensure_ascii=False,indent=2),"scenario-comparison.json")
        st.download_button("시나리오 한국어 보고서",markdown_v2(result),"scenario-comparison.md")
        from .v3_dashboard import plan_controls
        from .v3_models import V3Data
        with st.expander("선택 계획을 SQLite 이력으로 저장·확정"):
            plan_controls(req,V3Data(**data.model_dump()),"v2-save-")
        st.subheader("저장된 경기 전 계획과 경기 후 리뷰")
        upload=st.file_uploader("저장한 계획 JSON",type=["json"])
        try:
            saved=CompareRequest.model_validate_json(upload.getvalue()) if upload else demo_request(data,("S11",),team)
        except ValidationError as exc:
            st.error(f"저장 계획 수정 항목: {exc}");return
        completed=[p.game_id for p in saved.baseline.games if p.game_id in {g.game_id for g in data.history.games}]
        if completed:
            gid=st.selectbox("리뷰 경기",completed)
            try:
                reviewed=review(data,saved,gid,data.coverage_end)
            except ValueError as exc:
                st.error(str(exc));return
            if not reviewed["valid"]:
                st.json(reviewed["validation_errors"]);return
            st.caption(f"계획 기준 시각: {saved.cutoff.isoformat()} / 리뷰 기준 시각: {data.coverage_end.isoformat()}")
            st.dataframe(pd.DataFrame(reviewed["rows"]))
            st.json(reviewed["distribution"])
            st.download_button("경기 후 리뷰 JSON",json.dumps(reviewed,ensure_ascii=False,indent=2),"postgame-review.json")
