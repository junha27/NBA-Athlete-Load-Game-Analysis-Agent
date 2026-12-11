import os
from fastapi import FastAPI, HTTPException
from .storage import load
from .service import analyze
from .v2_models import CompareRequest
from .v2_storage import load_v2
from .v2_service import compare

app = FastAPI(title="NBA Athlete Load & Game Analysis — 합성 예시")
from .v3_api import router as v3_router
app.include_router(v3_router)


@app.get("/games")
def games():
    return [{"game_id":g.game_id,"season":g.season,"home":g.home,"away":g.away} for g in load(os.getenv("NBA_DATA")).games]


@app.get("/games/{game_id}/analysis")
def analysis(game_id: str):
    try:
        return analyze(load(os.getenv("NBA_DATA")),game_id)
    except KeyError:
        raise HTTPException(status_code=404, detail="Unknown game")


@app.post("/scenarios/compare")
def compare_scenarios(request: CompareRequest):
    return compare(load_v2(os.getenv("NBA_V2_DATA")),request)
