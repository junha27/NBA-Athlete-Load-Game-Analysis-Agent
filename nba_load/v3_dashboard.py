from datetime import datetime, time, timedelta, timezone
from hashlib import sha256
import json
import os
import uuid
import pandas as pd
import streamlit as st
from .plan_store import PlanStore, Conflict, canonical
from .v2_models import CompareRequest
from .v2_service import compare
from .v3_models import ScheduleQuery, ReviewRules, SavePlan, ConfirmPlan, ReviewNote, V3Data
from .v3_sample import demo_scenario
from .v3_service import load_v3, schedule_review, save_plan, saved_review, season_summary, recalculate, markdown_v3


def ui_store(request=None,confirm=False,simulation=False):
    kwargs={}
    if simulation and request:
        kwargs={"clock":lambda:request.cutoff+timedelta(minutes=15 if confirm else 10),"clock_mode":"synthetic-demo"}
    return PlanStore(os.getenv("NBA_PLAN_DB","work/plans.sqlite3"),**kwargs)


def plan_controls(request,data,prefix="v3"):
    """Shared by existing v2 comparison and v3 schedule flow."""
    st.caption("SQLite에 경기별 새 버전을 저장합니다. 수정·확정 이력과 입력 스냅샷을 보존합니다.")
    simulation=st.checkbox("합성 경기 전 시각으로 데모 재현",value=False,key=prefix+"sim")
    if simulation: st.warning("합성 시간 재현 모드 — 실제 작성 시각이 아닌 모의 경기 전 시각을 이력에 표시합니다.")
    gid=st.selectbox("저장할 적용 경기",[p.game_id for p in request.baseline.games],key=prefix+"gid")
    selected=st.selectbox("저장할 계획",["alternative","baseline"],key=prefix+"selected")
    plan_id=st.text_input("계획 ID",value=f"staff-{request.team_id}-{gid}",key=prefix+"id")
    memo=st.text_input("변경 메모",value="합성 예시: 선택한 로테이션 계획 검토",key=prefix+"memo")
    current=ui_store().history(plan_id)["versions"]
    latest=current[-1]["version"] if current else 0
    st.caption(f"현재 최신 버전: {latest}. 편집 당시의 기대 버전과 다르면 저장 충돌을 표시합니다.")
    expected=int(st.number_input("기대 버전 (새 계획은 0)",min_value=0,value=latest,step=1,key=prefix+"expected"))
    if prefix+"session" not in st.session_state: st.session_state[prefix+"session"]=uuid.uuid4().hex
    semantic=sha256(canonical({"scenario":request.model_dump(mode="json"),"game":gid,"selected":selected,
        "plan_id":plan_id,"memo":memo,"data":data.model_dump(mode="json"),"simulation":simulation}).encode()).hexdigest()
    disabled=st.session_state.get(prefix+"saved_signature")==semantic
    if st.button("선택 계획 새 버전으로 저장",key=prefix+"save",disabled=disabled):
        try:
            save=SavePlan(request_id=f"ui-save-{st.session_state[prefix+'session']}-{semantic}-{expected}",
                plan_id=plan_id,expected_version=expected,game_id=gid,selected=selected,scenario=request,memo=memo)
            saved=save_plan(data,ui_store(request,simulation=simulation),save)
            st.session_state[prefix+"saved"]=saved
            st.session_state[prefix+"saved_signature"]=semantic
            st.success(f"계획 {plan_id} 버전 {saved['version']} 저장 완료")
        except (ValueError,Conflict) as exc: st.error(f"저장 실패·동시 수정 확인: {exc}")
    saved=st.session_state.get(prefix+"saved")
    if saved and saved["plan_id"]==plan_id:
        st.write(f"저장된 버전: {saved['version']} / 작성 시각: {saved['created_at']} / 시계: {saved['clock_mode']}")
        if st.button("저장된 버전 확정",key=prefix+"confirm"):
            try:
                confirmed=ui_store(request,confirm=True,simulation=simulation).confirm(plan_id,ConfirmPlan(
                    request_id=f"ui-confirm-{st.session_state[prefix+'session']}-{saved['version']}",
                    version=saved["version"],expected_version=saved["version"],memo="스태프가 선택한 버전 확정"))
                st.success(f"버전 {confirmed['version']} 확정: {confirmed['confirmed_at']}")
            except (ValueError,KeyError) as exc: st.error(f"확정 실패·동시 수정 확인: {exc}")
    return gid


def show_review(data,store,gid,team,as_of,prefix="flow"):
    if not any(g.game_id==gid for g in data.history.games):
        st.info("실제 경기 후 기록이 아직 없습니다.");return
    result=saved_review(data,store,gid,team,as_of)
    st.subheader("확정 계획과 실제 출전 — 같은 경기 리뷰")
    st.write(result["status"])
    if result["confirmed_plan"]: st.json(result["confirmed_plan"],expanded=False)
    st.dataframe(pd.DataFrame([{"선수":r["player_id"],"확정 계획(분)":r["planned_minutes"],"실제 총계(분)":r["total"],
        "실제 정규시간(분)":r["regulation"],"실제 연장(분)":r["overtime"],"정규시간 편차(분)":r["regulation_difference"],
        "관찰":r["display"],"출처":str(r["source"])} for r in result["rows"]]))
    st.json({"경기 후 스태프 메모":result["postgame_notes"],"경기 후 계획 변경 메모":result["postgame_change_memos"],"공식 가용성":result["availability"]},expanded=False)
    st.download_button("확정 계획 리뷰 JSON",json.dumps(result,ensure_ascii=False,indent=2),"v3-postgame-review.json",key="v3review-json-"+prefix+gid)
    st.download_button("확정 계획 리뷰 Markdown",markdown_v3(result),"v3-postgame-review.md",key="v3review-md-"+prefix+gid)


def render_v3(schedule_tab,history_tab,season,team):
    data=load_v3(os.getenv("NBA_V3_DATA"))
    store=ui_store()
    with schedule_tab:
        st.subheader("일정 검토 — 합성 예시")
        st.caption("예시 기준 24시간 미만·선수별 7일 120분 이상은 데모용입니다. 사용자가 변경할 수 있습니다.")
        dates=st.date_input("검토 기간",value=(data.coverage_start.date()+timedelta(days=12),data.coverage_end.date()))
        as_text=st.text_input("v3 데이터 기준 시각",value=data.coverage_end.isoformat())
        rest=st.number_input("직전 실제 종료 후 간격 미만 (시간)",min_value=0.0,value=24.0)
        minutes=st.number_input("선수별 경기 전 7일 출전 이상 (분)",min_value=0.0,value=120.0)
        try:
            as_of=datetime.fromisoformat(as_text)
            if len(dates)!=2: st.info("검토 시작일과 종료일을 선택하세요.");return
            query=ScheduleQuery(season=season,team_id=team,
                period_start=datetime.combine(dates[0],time.min,timezone.utc),
                period_end=datetime.combine(dates[1],time.max,timezone.utc),as_of=as_of,
                rules=ReviewRules(rest_lt_hours=rest,player_minutes7_ge=minutes,label="합성 데모용 기준 (사용자 편집 가능)"))
            result=schedule_review(data,query)
        except ValueError as exc: st.error(str(exc));return
        st.dataframe(pd.DataFrame([{"경기":r["game_id"],"판정":r["status"],"종료→시작(시간)":r["previous_end_rest_hours"],
            "시작 간격(시간)":r["start_gap_hours"],"백투백":r["back_to_back"],"직선 거리(km)":r["straight_line_km"],
            "계산 기준 시각":r["calculation_as_of"],"출처":str(r["schedule_source"])} for r in result["rows"]]))
        with st.expander("기준별 관측값·단위·판정 보류·7일 누락 범위·출처"):
            st.json(result["rows"])
        st.download_button("일정 검토 JSON",json.dumps(result,ensure_ascii=False,indent=2),"v3-schedule-review.json")
        st.download_button("일정 검토 Markdown",markdown_v3(result),"v3-schedule-review.md")
        ids=[r["game_id"] for r in result["rows"]]
        if not ids: st.info("선택 기간의 일정이 없습니다.");return
        gid=st.selectbox("검토 경기에서 비교로 연결",ids,index=ids.index("S11") if "S11" in ids else 0)
        if st.button("선택 경기로 v2 비교 열기"):
            request=demo_scenario(data,gid,team)
            st.session_state["v3_scenario_json"]=request.model_dump_json(indent=2)
            st.session_state["scenario_json"]=request.model_dump_json(indent=2)
        if "v3_scenario_json" in st.session_state:
            st.subheader("선택 경기 v2 로테이션 비교")
            text=st.text_area("연결된 기준안·대안 JSON",key="v3_scenario_json",height=180)
            try:
                request=CompareRequest.model_validate_json(text)
                comparison=compare(data,request)
                if not comparison["valid"]: st.json(comparison["validation_errors"])
                else:
                    st.dataframe(pd.DataFrame([{k:r[k] for k in ("game_id","player_id","baseline_minutes","alternative_minutes","difference")} for r in comparison["rows"]]))
                    target=plan_controls(request,data,"v3-flow-")
                    show_review(data,store,target,request.team_id,as_of)
            except ValueError as exc: st.error(str(exc))
    with history_tab:
        st.subheader("계획 이력 — 합성 예시")
        history=store.history(team=team)
        st.dataframe(pd.DataFrame(history["versions"]))
        st.json(history["confirmations"],expanded=False)
        if history["versions"]:
            choice=st.selectbox("과거 버전 재계산",[(r["plan_id"],r["version"]) for r in history["versions"]])
            if st.button("저장 스냅샷으로 재계산"):
                st.json(recalculate(store,*choice),expanded=False)
        text=st.text_input("계획 이력 리뷰 기준 시각",value=data.coverage_end.isoformat())
        try:
            summary=season_summary(data,store,season,team,datetime.fromisoformat(text))
            st.write(f"경기 전 확정 계획 {summary['confirmed_games']}경기 / 한 선수 이상 직접 비교 {summary['comparable_games']}경기 / 전원 비교 {summary['fully_comparable_games']}경기")
            st.dataframe(pd.DataFrame(summary["players"]))
            st.json({"분모 정의":summary["denominator_rule"],"제외 사유":summary["exclusions"]},expanded=False)
            games=[g.game_id for g in data.history.games if g.season==season and team in (g.home,g.away)]
            if games:
                gid=st.selectbox("계획 이력에서 경기 후 리뷰",games,index=games.index("S11") if "S11" in games else 0)
                show_review(data,store,gid,team,datetime.fromisoformat(text),"history")
                note=st.text_input("경기 후 스태프 메모 (사유를 직접 기록)")
                source=st.text_input("스태프 메모 출처",value="staff-input")
                if st.button("경기 후 메모 저장"):
                    try:
                        saved=store.add_note(gid,ReviewNote(request_id="ui-note-"+uuid.uuid4().hex,team_id=team,text=note,source=source))
                        st.success(f"메모 저장 시각: {saved['created_at']} (리뷰 기준 시각 이내일 때 표시)")
                    except ValueError as exc: st.error(str(exc))
        except ValueError as exc: st.error(str(exc))
