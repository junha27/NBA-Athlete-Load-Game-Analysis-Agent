from datetime import datetime
import os
from fastapi import APIRouter, HTTPException
from .plan_store import PlanStore, Conflict
from .v3_models import ScheduleQuery, SavePlan, ConfirmPlan, ReviewNote
from .v3_service import load_v3, schedule_review, save_plan, saved_review, season_summary, recalculate
from .v3_demo import run_demo

router=APIRouter()


def data():
    return load_v3(os.getenv("NBA_V3_DATA"))


def store():
    return PlanStore(os.getenv("NBA_PLAN_DB","work/plans.sqlite3"))


def perform(action):
    try: return action()
    except Conflict as exc: raise HTTPException(409,str(exc))
    except KeyError as exc: raise HTTPException(404,str(exc))
    except ValueError as exc: raise HTTPException(422,str(exc))


@router.post("/schedule/review")
def schedule(query:ScheduleQuery):
    return perform(lambda:schedule_review(data(),query))


@router.post("/plans")
def save(request:SavePlan):
    return perform(lambda:save_plan(data(),store(),request))


@router.get("/plans")
def list_plans(team:str|None=None):
    return store().history(team=team)


@router.get("/plans/{plan_id}")
def history(plan_id:str):
    result=store().history(plan_id)
    if not result["versions"]: raise HTTPException(404,"계획 없음")
    return result


@router.post("/plans/{plan_id}/confirm")
def confirm(plan_id:str,request:ConfirmPlan):
    return perform(lambda:store().confirm(plan_id,request))


@router.get("/plans/{plan_id}/versions/{version}/recalculate")
def replay(plan_id:str,version:int):
    return perform(lambda:recalculate(store(),plan_id,version))


@router.get("/games/{game_id}/plan-review")
def review(game_id:str,team:str,as_of:datetime):
    return perform(lambda:saved_review(data(),store(),game_id,team,as_of))


@router.get("/seasons/{season}/plan-summary")
def summary(season:str,team:str,as_of:datetime):
    return perform(lambda:season_summary(data(),store(),season,team,as_of))


@router.post("/games/{game_id}/review-notes")
def note(game_id:str,request:ReviewNote):
    def action():
        if not any(g.game_id==game_id and request.team_id in (g.home,g.away) for g in data().history.games): raise KeyError(game_id)
        return store().add_note(game_id,request)
    return perform(action)


@router.post("/demo/v3")
def demo():
    # Explicit simulation endpoint; timestamps are fixture-defined, never client-supplied.
    return perform(lambda:run_demo(store().path))
