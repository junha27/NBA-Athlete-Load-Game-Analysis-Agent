"""Explicit synthetic-clock simulation. Normal API writes always use the server clock."""
from datetime import timedelta
import json
from pathlib import Path
from .plan_store import PlanStore
from .v3_models import SavePlan, ConfirmPlan, ReviewNote
from .v3_sample import demo_data_v3, demo_query, demo_scenario
from .v3_service import save_plan, schedule_review, saved_review, season_summary, markdown_v3
from .v2_service import compare, markdown_v2


def seed_demo(path,data=None):
    data=data or demo_data_v3()
    request=demo_scenario(data)
    plan_id="demo-A-S11"
    records=[]
    for version,selected,minutes in ((1,"baseline",5),(2,"alternative",10)):
        store=PlanStore(path,clock=lambda m=minutes:request.cutoff+timedelta(minutes=m),clock_mode="synthetic-demo")
        save=SavePlan(request_id=f"v3-demo-save-{version}",plan_id=plan_id,expected_version=version-1,
            game_id="S11",selected=selected,scenario=request,memo="합성 기준안 36분" if version==1 else "합성 대안: A0 30분, C7에 6분 배분")
        records.append(save_plan(data,store,save))
    store=PlanStore(path,clock=lambda:request.cutoff+timedelta(minutes=15),clock_mode="synthetic-demo")
    confirmation=store.confirm(plan_id,ConfirmPlan(request_id="v3-demo-confirm-2",version=2,expected_version=2,memo="합성 시간 재현: 30분 대안 확정"))
    game=next(g for g in data.history.games if g.game_id=="S11")
    notes=PlanStore(path,clock=lambda:game.end+timedelta(minutes=15),clock_mode="synthetic-demo")
    notes.add_note("S11",ReviewNote(request_id="v3-demo-note",team_id="A",text="합성 스태프 메모: 출전 기록 차이를 경기 후 검토했습니다.",source="synthetic-staff-note-v3"))
    return {"label":"합성 예시","clock_mode":"synthetic-demo","saves":records,"confirmation":confirmation}


def export_result(dest,name,result):
    dest=Path(dest);dest.mkdir(parents=True,exist_ok=True)
    (dest/f"{name}.json").write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False),encoding="utf-8")
    (dest/f"{name}.md").write_text(markdown_v3(result),encoding="utf-8")


def run_demo(path,dest=None):
    data=demo_data_v3()
    seeded=seed_demo(path,data)
    store=PlanStore(path)
    result={"label":"합성 예시","clock_mode":"synthetic-demo","events":seeded,
        "schedule":schedule_review(data,demo_query(data)),"comparison":compare(data,demo_scenario(data)),
        "history":store.history("demo-A-S11"),"review":saved_review(data,store,"S11","A",data.coverage_end),
        "summary":season_summary(data,store,"2026-27","A",data.coverage_end)}
    if dest:
        dest=Path(dest);dest.mkdir(parents=True,exist_ok=True)
        (dest/"synthetic-v3.json").write_text(data.model_dump_json(indent=2),encoding="utf-8")
        (dest/"v3-schedule-input.json").write_text(demo_query(data).model_dump_json(indent=2),encoding="utf-8")
        (dest/"v3-scenario-input.json").write_text(demo_scenario(data).model_dump_json(indent=2),encoding="utf-8")
        (dest/"v3-plan-history.json").write_text(json.dumps(result["history"],ensure_ascii=False,indent=2),encoding="utf-8")
        for name,key in (("v3-schedule-review","schedule"),("v3-postgame-review","review"),("v3-season-summary","summary")):
            export_result(dest,name,result[key])
        (dest/"v3-comparison.json").write_text(json.dumps(result["comparison"],ensure_ascii=False,indent=2),encoding="utf-8")
        (dest/"v3-comparison.md").write_text(markdown_v2(result["comparison"]),encoding="utf-8")
    return result
