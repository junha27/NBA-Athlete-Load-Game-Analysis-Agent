from datetime import datetime, timedelta
from hashlib import sha256
import json
from pathlib import Path
from .service import distance, provenance
from .v2_models import CompareRequest
from .v2_service import (VERSION as ENGINE_VERSION, compare, snapshot, window, registered,
                         spacing, period_split, evidence, review as v2_review)
from .v3_models import V3Data
from .plan_store import canonical

VERSION="3.0.0"
MATCH="기준 해당"
NO_MATCH="미해당"
PENDING="판정 보류"


def load_v3(path=None):
    from .v3_sample import demo_data_v3
    return V3Data.model_validate_json(Path(path).read_text(encoding="utf-8")) if path else demo_data_v3()


def meta(as_of,kind):
    if as_of.utcoffset() is None: raise ValueError("기준 시각에 시간대가 필요합니다")
    return {"label":"합성 예시","kind":kind,"data_as_of":as_of.isoformat(),"calculation_version":VERSION,
        "engine_version":ENGINE_VERSION,"limitations":["검토 기준은 사용자 설정이며 합성 데모 값은 임상 기준이 아닙니다.",
            "출전량·일정 조건의 관찰입니다. 피로·부상 확률·출전 적합성·인과 사유를 산출하지 않습니다.",
            "관측 부분합은 확정 합계와 다릅니다. 경기장 직선 거리는 실제 이동 경로가 아닙니다."]}


def status(values):
    return MATCH if MATCH in values else PENDING if PENDING in values else NO_MATCH


def schedule_review(data,query):
    result=meta(query.as_of,"schedule-review")
    result.update(season=query.season,team_id=query.team_id,settings=query.model_dump(mode="json"),rows=[])
    ordered=sorted([g for g in data.schedule if query.team_id in (g.home,g.away)],key=lambda g:g.start)
    history={g.game_id:g for g in data.history.games}
    for g in ordered:
        if g.season!=query.season or not query.period_start<=g.start<=query.period_end: continue
        cutoff=min(query.as_of,g.start-timedelta(microseconds=1))
        if g.published_at>cutoff: continue
        selected,excluded=snapshot(data,cutoff)
        prevs=[p for p in ordered if p.start<g.start and p.published_at<=cutoff]
        previous=prevs[-1] if prevs else None
        actual_prev=history.get(previous.game_id) if previous else None
        rest=(g.start-actual_prev.end).total_seconds()/3600 if actual_prev and actual_prev.end and actual_prev.end<=cutoff and actual_prev.as_of<=cutoff else None
        interval=spacing(previous,g)
        before=data.model_copy(update={"schedule":[s for s in data.schedule if s.start<g.start]})
        players=[]
        for pid in sorted(registered(data,query.team_id,g.start,cutoff)):
            w=window(before,selected,pid,g.start,7,cutoff)
            player_status=PENDING if w["total_minutes"] is None else MATCH if w["total_minutes"]>=query.rules.player_minutes7_ge else NO_MATCH
            players.append({"player_id":pid,"value":w["total_minutes"],"observed_minutes":w["actual_observed_minutes"],
                "unit":"분","status":player_status,"window":w,"calculation_as_of":cutoff.isoformat()})
        rest_status=PENDING if rest is None else MATCH if rest<query.rules.rest_lt_hours else NO_MATCH
        load_status=status([p["status"] for p in players]) if players else PENDING
        venues=[data.venues.get(p.game_id) if p else None for p in (previous,g)]
        km=distance(*[(v.latitude,v.longitude) for v in venues]) if all(v is not None and v.published_at<=cutoff for v in venues) else None
        rules=[{"rule":"previous_end_rest_lt","threshold":query.rules.rest_lt_hours,"operator":"<","value":rest,"unit":"시간",
            "status":rest_status,"reason":"직전 실제 종료 시각 또는 당시 확인 가능한 종료 기록 없음" if rest is None else None,
            "calculation_as_of":cutoff.isoformat(),"sources":[provenance(actual_prev)] if actual_prev else []},
            {"rule":"any_player_pre7_ge","threshold":query.rules.player_minutes7_ge,"operator":">=","unit":"분/선수",
             "status":load_status,"players":players,"calculation_as_of":cutoff.isoformat()}]
        result["rows"].append({"game_id":g.game_id,"start":g.start.isoformat(),"calculation_as_of":cutoff.isoformat(),
            "status":status([rest_status,load_status]),"rules_label":query.rules.label,"rules":rules,
            "previous_end_rest_hours":rest,"start_gap_hours":interval["start_gap_hours"],"back_to_back":interval["back_to_back"],
            "straight_line_km":km,"distance_sources":[v.model_dump(mode="json") for v in venues if v],
            "players":players,"schedule_source":{"source":g.source,"published_at":g.published_at.isoformat()},
            "excluded_record_count":len(excluded),"scenario_game_id":g.game_id})
    result["sample_size"]=len(result["rows"])
    return result


def save_plan(data,store,request):
    old=store.cached(request.request_id,{"operation":"save","request":request.model_dump(mode="json")})
    if old is not None: return old
    validation=compare(data,request.scenario)
    if not validation["valid"]: raise ValueError(canonical(validation["validation_errors"]))
    if request.game_id not in {g.game_id for g in getattr(request.scenario,request.selected).games}:
        raise ValueError("선택한 시나리오에 적용 경기가 없습니다")
    return store.save(request,data,VERSION,ENGINE_VERSION)


def archive_inputs(row):
    if row["calculation_version"]!=VERSION or row["engine_version"]!=ENGINE_VERSION:
        raise ValueError("이 계산 버전의 재계산 엔진을 찾을 수 없습니다")
    if sha256(row["snapshot_json"].encode()).hexdigest()!=row["snapshot_hash"]:
        raise ValueError("저장된 입력 스냅샷 해시 불일치")
    return V3Data.model_validate_json(row["snapshot_json"]),CompareRequest.model_validate_json(row["scenario_json"])


def recalculate(store,plan_id,version):
    row=store.version(plan_id,version)
    data,request=archive_inputs(row)
    return {"label":"합성 예시","plan_id":plan_id,"version":version,"snapshot_hash":row["snapshot_hash"],
        "selected":row["selected"],"analysis":compare(data,request)}


def saved_review(data,store,game_id,team,as_of):
    result=meta(as_of,"saved-review")
    game=next((g for g in data.history.games if g.game_id==game_id and team in (g.home,g.away)),None)
    if not game: raise KeyError(game_id)
    selected,excluded=snapshot(data,as_of)
    row=store.pregame(game_id,team,game.start,as_of)
    result.update(game_id=game_id,team_id=team,game_start=game.start.isoformat(),rows=[],excluded_records=excluded,
        status="경기 전 확정 계획 없음",confirmed_plan=None)
    if row:
        archived,request=archive_inputs(row)
        # Validate the plan with its immutable roster/schedule; actuals are a separately dated postgame input.
        view=archived.model_copy(update={"history":data.history,"actuals":data.actuals,"availability":data.availability})
        reviewed=v2_review(view,request,game_id,as_of,row["selected"])
        if not reviewed["valid"]: raise ValueError("저장된 계획의 검증 실패")
        result.update(rows=reviewed["rows"],distribution=reviewed["distribution"],status="경기 전 확정 계획과 비교",
            confirmed_plan={k:row[k] for k in ("plan_id","version","created_at","cutoff","memo","snapshot_hash",
                "confirmed_at","confirmation_memo","clock_mode","confirmation_clock_mode","calculation_version","engine_version")},
            plan_source=reviewed["plan_source"])
    else:
        for (gid,pid),actual in sorted(selected.items()):
            if gid!=game_id or actual.box.team_id!=team: continue
            result["rows"].append({"player_id":pid,"planned_minutes":None,**period_split(game,actual.box),
                "regulation_difference":None,"directly_comparable":False,"source":evidence(actual)})
    for r in result["rows"]:
        diff=r["regulation_difference"]
        r["display"]=(f"정규시간 계획 대비 {diff:+g}분, 연장 출전 {r['overtime']:g}분" if diff is not None and r["overtime"] is not None else
            "정규시간 편차 계산 보류" if row else "경기 전 확정 계획 없음")
        r["exclusion_reason"]=None if r["directly_comparable"] else ("정규시간·연장 분리 또는 실제 기록 미상" if row else "경기 전 확정 계획 없음")
    result["availability"]=[]
    for a in data.availability:
        if a.game_id==game_id and a.record.official and a.published_at is not None and a.record.as_of<=a.published_at<=as_of:
            result["availability"].append({**a.record.model_dump(mode="json"),"published_at":a.published_at.isoformat()})
    post_start=game.end or game.as_of
    result["postgame_notes"]=[n for n in store.notes(game_id,team) if post_start<=datetime.fromisoformat(n["created_at"])<=as_of]
    result["postgame_change_memos"]=[{**v,"source":f"sqlite-plan:{v['plan_id']}:v{v['version']}"} for v in store.history(team=team)["versions"] if v["game_id"]==game_id and post_start<=datetime.fromisoformat(v["created_at"])<=as_of]
    result["sample_size"]=sum(r["directly_comparable"] for r in result["rows"])
    return result


def season_summary(data,store,season,team,as_of):
    result=meta(as_of,"plan-summary")
    games=[g for g in data.history.games if g.season==season and team in (g.home,g.away) and g.start<as_of]
    reviews=[saved_review(data,store,g.game_id,team,as_of) for g in games]
    values={}
    sources={}
    exclusions=[]
    for review in reviews:
        if review["confirmed_plan"] is None:
            exclusions.append({"game_id":review["game_id"],"player_id":None,"reason":"경기 전 확정 계획 없음"});continue
        for row in review["rows"]:
            values.setdefault(row["player_id"],[])
            if row["directly_comparable"]:
                values[row["player_id"]].append(abs(row["regulation_difference"]))
                sources.setdefault(row["player_id"],[]).append({"game_id":review["game_id"],"actual":row["source"],
                    "plan_id":review["confirmed_plan"]["plan_id"],"version":review["confirmed_plan"]["version"]})
            else: exclusions.append({"game_id":review["game_id"],"player_id":row["player_id"],"reason":row["exclusion_reason"]})
    result.update(season=season,team_id=team,total_games=len(games),
        confirmed_games=sum(r["confirmed_plan"] is not None for r in reviews),
        comparable_games=sum(any(p["directly_comparable"] for p in r["rows"]) for r in reviews),
        fully_comparable_games=sum(bool(r["rows"]) and all(p["directly_comparable"] for p in r["rows"]) for r in reviews),
        players=[{"player_id":pid,"mean_absolute_regulation_difference":sum(v)/len(v) if v else None,"denominator":len(v),"unit":"분",
                  "sources":sources.get(pid,[]),"excluded_games":[e for e in exclusions if e["player_id"]==pid]} for pid,v in sorted(values.items())],
        exclusions=exclusions,denominator_rule="선수별 정규시간을 직접 비교할 수 있는 확정 계획 경기만; 경기 수는 한 선수 이상 비교 가능 / 전원 비교 가능을 별도 표시")
    return result


def markdown_v3(result):
    lines=["# NBA v3 — 합성 예시","",f"데이터 기준 시각: {result['data_as_of']}","",
        f"지표 계산 버전: {result['calculation_version']} / v2 엔진 {result['engine_version']}",""]
    if result["kind"]=="schedule-review":
        lines += [f"사용자 검토 기준: {canonical(result['settings']['rules'])}","", "|경기|판정|실제 종료→시작(시간)|시작 간격(시간)|백투백|직선 거리(km)|계산 기준 시각|","|---|---|---|---|---|---|---|"]
        for r in result["rows"]: lines.append(f"|{r['game_id']}|{r['status']}|{r['previous_end_rest_hours']}|{r['start_gap_hours']}|{r['back_to_back']}|{r['straight_line_km']}|{r['calculation_as_of']}|")
        for r in result["rows"]:
            lines += ["",f"## {r['game_id']} 기준별 근거",f"출처: {canonical(r['schedule_source'])}",f"실제 종료 규칙: {canonical(r['rules'][0])}","",
                "|선수|7일 확정 합계(분)|관측 부분합(분)|판정|누락·관측 범위|출처|","|---|---|---|---|---|---|"]
            for p in r["players"]:
                w=p["window"]
                lines.append(f"|{p['player_id']}|{p['value']}|{p['observed_minutes']}|{p['status']}|{canonical({'missing':w['missing'],'outside_coverage':w['outside_coverage'],'start':w['coverage_start'],'end':w['coverage_end']})}|{canonical(w['actual_evidence'])}|")
    elif result["kind"]=="saved-review":
        lines += [result["status"],"",f"확정 버전·출처: {canonical(result['confirmed_plan'])}","", "|선수|확정 계획|실제 총계|정규시간|연장|정규시간 편차|관찰|출처|", "|---|---|---|---|---|---|---|---|"]
        for r in result["rows"]: lines.append(f"|{r['player_id']}|{r['planned_minutes']}|{r['total']}|{r['regulation']}|{r['overtime']}|{r['regulation_difference']}|{r['display']}|{canonical(r['source'])}|")
        lines += ["",f"스태프의 경기 후 메모: {canonical(result['postgame_notes'])}","",f"경기 후 계획 변경 메모: {canonical(result['postgame_change_memos'])}","",f"공식 가용성 기록: {canonical(result['availability'])}","", "편차 사유는 위 기록으로부터 추정하지 않습니다."]
    else:
        lines += [f"경기 전 확정 계획 {result['confirmed_games']}경기 / 직접 비교 가능 {result['comparable_games']}경기 / 전원 비교 가능 {result['fully_comparable_games']}경기", "",result['denominator_rule'],"",
            "|선수|평균 절대 정규시간 편차(분)|분모(경기)|","|---|---|---|"]
        for p in result["players"]: lines.append(f"|{p['player_id']}|{p['mean_absolute_regulation_difference']}|{p['denominator']}|")
        lines += ["",f"선수별 평균의 근거 출처: {canonical(result['players'])}"]
        lines += ["",f"제외 사유: {canonical(result['exclusions'])}"]
    lines += ["","## 데이터 한계","",*[f"- {s}" for s in result["limitations"]]]
    return "\n".join(lines)
