"""Deterministic scenario, trend and review services; no predictions."""
from datetime import timedelta
from hashlib import sha256
import json
import math
from zoneinfo import ZoneInfo
from .service import ratio, provenance
from .v2_models import CompareRequest

VERSION="2.0.0"
RULES="경기 시작 시각이 [평가 종료 시각-days, 평가 종료 시각]에 포함되는 기록; 실제 기록은 고정 기준 시각까지 기록·공개된 버전만; 선수 ID는 팀 이동 후에도 동일"


def metadata(data, cutoff, settings):
    if cutoff.utcoffset() is None: raise ValueError("기준 시각에는 UTC 오프셋이 필요합니다")
    payload=json.dumps({"data":data.model_dump(mode="json"),"settings":settings},sort_keys=True,ensure_ascii=False,separators=(",",":"))
    return {"label":"합성 예시","calculation_version":VERSION,"cutoff":cutoff.isoformat(),
        "input_sha256":sha256(payload.encode()).hexdigest(),"criteria":RULES,
        "limitations":["개인 출전량과 일정 조건만 비교합니다. 피로·부상·복귀·승패를 산출하지 않습니다.",
            "일정·등록 이력이 완전하다는 입력 범위 내 분석입니다. 관측 범위 밖과 미공개 기록은 결측입니다.",
            "시나리오 종료 시각은 일정의 가정이며 실제 경기 종료·이동 시간이 아닙니다."]}


def registered(data, team, start, cutoff):
    return {m.player_id for m in data.roster if m.team_id==team and m.start<=start and
            (m.end is None or start<m.end) and m.published_at<=cutoff}


def snapshot(data, cutoff):
    games={g.game_id:g for g in data.history.games}
    selected={}
    excluded=[]
    for index,a in enumerate(data.actuals):
        g=games.get(a.game_id)
        reason=None
        if g is None: reason="경기 없음"
        elif g.start>=cutoff or (g.end is not None and g.end>cutoff) or (g.end is None and g.as_of>cutoff): reason="기준 시각에 경기 미완료"
        elif a.published_at is None: reason="공개 시각 불명"
        elif a.box.as_of>cutoff or a.published_at>cutoff: reason="기준 시각 이후 기록·공개"
        elif a.box.as_of<g.start: reason="경기 전 사후 기록 오류"
        elif a.published_at<a.box.as_of: reason="공개 시각이 기록 시각보다 빠름"
        if reason:
            excluded.append({"game_id":a.game_id,"player_id":a.box.player_id,"reason":reason,
                "recorded_at":a.box.as_of.isoformat(),"published_at":a.published_at.isoformat() if a.published_at else None,"source":a.box.source})
            continue
        key=(a.game_id,a.box.player_id)
        rank=(a.published_at,a.box.as_of,index)
        if key not in selected or rank>selected[key][0]: selected[key]=(rank,a)
    return {k:v[1] for k,v in selected.items()},excluded


def actual_minutes(box):
    return 0 if not box.played else box.minutes


def evidence(a):
    return {"game_id":a.game_id,"player_id":a.box.player_id,"team_id":a.box.team_id,
        **provenance(a.box),"published_at":a.published_at.isoformat() if a.published_at else None}


def window(data, selected, pid, end, days, cutoff, assumptions=()):
    lower=end-timedelta(days=days)
    actual=0.0
    planned=0.0
    missing=[]
    observed=[]
    assumed=[]
    planned_ids={g.game_id for g,_ in assumptions}
    for g in data.schedule:
        if not lower<=g.start<=end or g.game_id in planned_ids: continue
        membership=[m for m in data.roster if m.player_id==pid and m.start<=g.start and
            (m.end is None or g.start<m.end) and m.team_id in (g.home,g.away) and m.published_at<=cutoff]
        if not membership: continue
        row=selected.get((g.game_id,pid))
        if row is None:
            missing.append({"game_id":g.game_id,"reason":"기록 누락·미공개 또는 기준 시각 이후"})
        elif row.box.team_id not in {m.team_id for m in membership}:
            missing.append({"game_id":g.game_id,"reason":"등록 팀과 실제 기록 불일치"})
        elif actual_minutes(row.box) is None:
            missing.append({"game_id":g.game_id,"reason":"출전 시간 결측"})
        else:
            actual+=actual_minutes(row.box)
            observed.append({**evidence(row),"minutes":actual_minutes(row.box)})
    for g,players in assumptions:
        if lower<=g.start<=end:
            p=next((p for p in players if p.player_id==pid),None)
            if p:
                planned+=p.minutes
                assumed.append({"game_id":g.game_id,"minutes":p.minutes,"source":"scenario-plan"})
    history_end=min(end,cutoff)
    memberships=[m for m in data.roster if m.player_id==pid and m.published_at<=cutoff]
    registration_start=min((m.start for m in memberships),default=cutoff)
    effective_start=max(data.coverage_start,registration_start)
    uncovered=lower<effective_start or history_end>data.coverage_end
    return {"actual_observed_minutes":actual,"assumed_minutes":planned,
        "total_minutes":None if missing or uncovered else actual+planned,
        "complete":not missing and not uncovered,"missing":missing,"outside_coverage":uncovered,
        "window_start":lower.isoformat(),"window_end":end.isoformat(),
        "coverage_start":effective_start.isoformat(),"coverage_end":min(cutoff,data.coverage_end).isoformat(),
        "observed_games":len(observed),"assumed_games":len(assumed),"actual_evidence":observed,"assumptions":assumed}


def validate_plans(data, req):
    errors=[]
    schedule={g.game_id:g for g in data.schedule}
    ids=[g.game_id for g in req.baseline.games]
    if not 1<=len(ids)<=3: errors.append({"path":"baseline.games","message":"1~3경기를 선택하세요"})
    if ids!=[g.game_id for g in req.alternative.games]: errors.append({"path":"alternative.games","message":"기준안과 같은 일정·순서를 입력하세요"})
    if len(ids)!=len(set(ids)): errors.append({"path":"baseline.games","message":"경기 중복"})
    starts=[schedule[i].start for i in ids if i in schedule]
    if starts!=sorted(starts): errors.append({"path":"baseline.games","message":"경기 시간 순서로 입력하세요"})
    for name in ("baseline","alternative"):
        for i,plan in enumerate(getattr(req,name).games):
            path=f"{name}.games.{i}"
            g=schedule.get(plan.game_id)
            if not g:
                errors.append({"path":path+".game_id","message":"등록되지 않은 경기"});continue
            if g.start<=req.cutoff or g.published_at>req.cutoff or req.team_id not in (g.home,g.away):
                errors.append({"path":path+".game_id","message":"기준 시각 이후 경기·당시 공개된 일정·소속 팀을 확인하세요"})
            pids=[p.player_id for p in plan.players]
            allowed=registered(data,req.team_id,g.start,req.cutoff)
            if len(pids)!=len(set(pids)): errors.append({"path":path+".players","message":"선수 중복"})
            for j,p in enumerate(plan.players):
                if p.player_id not in allowed: errors.append({"path":f"{path}.players.{j}.player_id","message":"당시 등록된 선수가 아닙니다"})
            if set(pids)!=allowed: errors.append({"path":path+".players","message":"모든 등록 선수의 시간을 명시하세요(미출전 계획은 0)","missing_players":sorted(allowed-set(pids))})
            minutes=sum(p.minutes for p in plan.players)
            if not math.isclose(minutes,240,abs_tol=1e-6): errors.append({"path":path+".players","message":"팀 합계는 240분이어야 합니다","actual":minutes,"difference":minutes-240})
    return errors


def spacing(previous, game):
    return {"previous_game_id":previous.game_id if previous else None,
        "start_gap_hours":(game.start-previous.start).total_seconds()/3600 if previous else None,
        "back_to_back":(game.start.astimezone(ZoneInfo(game.timezone)).date()-previous.start.astimezone(ZoneInfo(game.timezone)).date()).days==1 if previous else None,
        "timezone_rule":"두 경기 시작을 대상 경기장 시간대로 변환한 달력 날짜 차이 1일"}


def compare(data, req:CompareRequest):
    result=metadata(data,req.cutoff,req.model_dump(mode="json"))
    errors=validate_plans(data,req)
    result.update(valid=not errors,validation_errors=errors,team_id=req.team_id,rows=[],games=[])
    if errors: return result
    selected,excluded=snapshot(data,req.cutoff)
    result["excluded_records"]=excluded
    result["availability"]={"included":[],"excluded":[]}
    chosen={g.game_id for g in req.baseline.games}
    for a in data.availability:
        if a.game_id not in chosen: continue
        included=a.published_at is not None and a.record.as_of<=a.published_at<=req.cutoff and a.record.official
        entry={"game_id":a.game_id,"player_id":a.record.player_id,"source":a.record.source,
            "recorded_at":a.record.as_of.isoformat(),"published_at":a.published_at.isoformat() if a.published_at else None}
        if included: entry.update(status=a.record.status,reason=a.record.reason)
        else: entry["exclusion_reason"]="기준 시각 이후·공개 시각 불명·비공식 기록"
        result["availability"]["included" if included else "excluded"].append(entry)
    schedule={g.game_id:g for g in data.schedule}
    history=[g for g in data.schedule if req.team_id in (g.home,g.away) and g.start<req.cutoff and g.published_at<=req.cutoff]
    previous=max(history,key=lambda g:g.start) if history else None
    accumulated={"baseline":[],"alternative":[]}
    for base,alt in zip(req.baseline.games,req.alternative.games):
        g=schedule[base.game_id]
        base_by={p.player_id:p for p in base.players}
        alt_by={p.player_id:p for p in alt.players}
        for name,plan in (("baseline",base),("alternative",alt)): accumulated[name].append((g,plan.players))
        distributions={}
        for name,plan in (("baseline",base),("alternative",alt)):
            distributions[name]={"total_minutes":sum(p.minutes for p in plan.players),
                "bench_minutes":sum(p.minutes for p in plan.players if p.role=="bench"),
                "player_shares":{p.player_id:ratio(p.minutes,240) for p in plan.players},
                "source":getattr(req,name).source}
        result["games"].append({"game_id":g.game_id,"evaluation_end":g.end.isoformat(),"end_is_assumption":True,
            "spacing":spacing(previous,g),"distribution":distributions,"sample_size":len(base.players),
            "schedule_source":g.source,"schedule_published_at":g.published_at.isoformat()})
        for pid in sorted(base_by):
            b,a=base_by[pid],alt_by[pid]
            windows={}
            for days in (3,7,14):
                bw=window(data,selected,pid,g.end,days,req.cutoff,accumulated["baseline"])
                aw=window(data,selected,pid,g.end,days,req.cutoff,accumulated["alternative"])
                windows[str(days)]={"baseline":bw,"alternative":aw,
                    "difference":None if bw["total_minutes"] is None or aw["total_minutes"] is None else aw["total_minutes"]-bw["total_minutes"],
                    "assumption_difference":aw["assumed_minutes"]-bw["assumed_minutes"]}
            result["rows"].append({"game_id":g.game_id,"player_id":pid,"baseline_minutes":b.minutes,
                "alternative_minutes":a.minutes,"difference":a.minutes-b.minutes,"baseline_role":b.role,"alternative_role":a.role,"windows":windows})
        previous=g
    result["sample_size"]=len(req.baseline.games)
    result["observations"]=[f"{r['game_id']}: {r['player_id']}의 예정 출전 시간 {r['baseline_minutes']:g}분 → {r['alternative_minutes']:g}분 (차이 {r['difference']:+g}분)." for r in result["rows"] if r["difference"]]
    result["observations"].append("각 경기 팀 합계는 기준안·대안 모두 240분입니다. 주전 A(A0)의 36→30분 조정으로 줄인 6분은 입력에 따라 다른 선수에게 배분됩니다." if any(r["player_id"]=="A0" and r["baseline_minutes"]==36 and r["alternative_minutes"]==30 for r in result["rows"]) else "차이는 입력한 계획의 산술적 비교이며 결과 예측이 아닙니다.")
    return result


def period_split(game, box):
    minutes=actual_minutes(box)
    if not game.overtime: return {"total":minutes,"regulation":minutes,"overtime":0}
    if not box.played: return {"total":0,"regulation":0,"overtime":0}
    periods=box.period_minutes or {}
    keys=[f"OT{i+1}" for i in range(game.overtime)]
    ot=sum(periods[k] for k in keys) if all(k in periods for k in keys) else None
    if ot is not None and (ot<0 or ot>5*game.overtime or (minutes is not None and ot>minutes)): ot=None
    regular=minutes-ot if minutes is not None and ot is not None else None
    return {"total":minutes,"regulation":regular,"overtime":ot}


def review(data,req,game_id,as_of,plan_name="baseline"):
    validation=compare(data,req)
    result=metadata(data,as_of,{"plan":req.model_dump(mode="json"),"game_id":game_id,"as_of":as_of.isoformat(),"plan_name":plan_name})
    result.update(plan_cutoff=req.cutoff.isoformat(),plan_name=plan_name,valid=False,rows=[])
    if not validation["valid"]:
        result["validation_errors"]=validation["validation_errors"];return result
    if plan_name not in ("baseline","alternative"): raise ValueError("잘못된 계획 이름")
    plan=next((p for p in getattr(req,plan_name).games if p.game_id==game_id),None)
    game=next((g for g in data.history.games if g.game_id==game_id),None)
    if not plan or not game or as_of<req.cutoff: raise ValueError("저장 계획·완료 경기·리뷰 기준 시각을 확인하세요")
    selected,excluded=snapshot(data,as_of)
    result["excluded_records"]=excluded
    team_actual={pid:a for (gid,pid),a in selected.items() if gid==game_id and a.box.team_id==req.team_id}
    allocations={p.player_id:p for p in plan.players}
    for pid in sorted(set(allocations)|set(team_actual)):
        p=allocations.get(pid)
        a=team_actual.get(pid)
        split=period_split(game,a.box) if a else {"total":None,"regulation":None,"overtime":None}
        result["rows"].append({"player_id":pid,"planned_minutes":p.minutes if p else None,"planned_role":p.role if p else None,
            **split,"regulation_difference":split["regulation"]-p.minutes if p and split["regulation"] is not None else None,
            "directly_comparable":p is not None and split["regulation"] is not None,
            "source":evidence(a) if a else None,"missing":not a or split["regulation"] is None})
    rows=result["rows"]
    complete=bool(rows) and all(r["directly_comparable"] for r in rows)
    denominator=sum(r["regulation"] for r in rows) if complete else None
    for row in rows:
        row["planned_share"]=ratio(row["planned_minutes"],240)
        row["actual_regulation_share"]=ratio(row["regulation"],denominator)
        row["share_difference"]=None if row["actual_regulation_share"] is None or row["planned_share"] is None else round(row["actual_regulation_share"]-row["planned_share"],3)
    result.update(valid=True,sample_size=len(rows),comparison_conditions="48분 계획 대 실제 정규시간만 직접 비교; 연장은 별도; 분리 불가 시 차이 결측",
        distribution={"planned_total":sum(p.minutes for p in plan.players),"actual_regulation_total":denominator,
            "complete":complete,"planned_bench_minutes":sum(p.minutes for p in plan.players if p.role=="bench"),
            "actual_bench_regulation_minutes":sum(r["regulation"] for r in rows if r["planned_role"]=="bench") if complete else None},
        overtime=game.overtime,plan_source=getattr(req,plan_name).source)
    return result


def trends(data,season,team,as_of):
    result=metadata(data,as_of,{"season":season,"team":team,"as_of":as_of.isoformat()})
    selected,excluded=snapshot(data,as_of)
    result.update(season=season,team_id=team,rows=[],games=[],excluded_records=excluded)
    games=sorted([g for g in data.history.games if g.season==season and team in (g.home,g.away) and g.start<as_of],key=lambda g:g.start)
    previous=None
    last_minutes={}
    for g in games:
        pids=registered(data,team,g.start,as_of)|{pid for (gid,pid),a in selected.items() if gid==g.game_id and a.box.team_id==team}
        changes=[]
        for pid in sorted(pids):
            a=selected.get((g.game_id,pid))
            split=period_split(g,a.box) if a else {"total":None,"regulation":None,"overtime":None}
            delta=split["total"]-last_minutes[pid] if split["total"] is not None and last_minutes.get(pid) is not None else None
            row={"game_id":g.game_id,"player_id":pid,"team_id":team,**split,
                "windows":{str(days):window(data,selected,pid,g.end or g.as_of,days,as_of) for days in (7,14)},
                "source":evidence(a) if a else None,"rotation_change_minutes":delta,"absent":not a.box.played if a else None}
            result["rows"].append(row)
            changes.append({"player_id":pid,"minutes_change":delta,"absent":row["absent"]})
            last_minutes[pid]=split["total"]
        result["games"].append({"game_id":g.game_id,"spacing":spacing(previous,g),"overtime":g.overtime,
            "rotation_changes":changes,"source":provenance(g)})
        previous=g
    result["sample_size"]=len(games)
    return result


def markdown_v2(result):
    lines=["# NBA v2 — 합성 예시",f"데이터 기준 시각: {result['cutoff']}",f"계산 버전: {result['calculation_version']}",
        f"입력·설정 SHA256: `{result['input_sha256']}`",f"비교 조건: {result.get('comparison_conditions',result['criteria'])}",f"표본 경기/선수 수: {result.get('sample_size',0)}"]
    if not result.get("valid",True): lines.append(f"수정 항목: {result['validation_errors']}")
    lines+=result.get("observations",[])
    if result.get("plan_cutoff"): lines.append(f"저장된 경기 전 계획 기준 시각: {result['plan_cutoff']}; 출처: {result['plan_source']}")
    for game in result.get("games",[]): lines.append(f"일정·분포·벤치·백투백 근거: {json.dumps(game,ensure_ascii=False)}")
    rows=result.get("rows",[])
    if rows and "baseline_minutes" in rows[0]:
        lines += ["|경기|선수|기준안|대안|차이|7일 실제 관측|7일 계획 가정(기준/대안)|7일 총계(기준/대안)|완전성|", "|---|---|---:|---:|---:|---:|---|---|---|"]
        for r in rows:
            w=r["windows"]["7"];b=w["baseline"];a=w["alternative"]
            lines.append(f"|{r['game_id']}|{r['player_id']}|{r['baseline_minutes']}|{r['alternative_minutes']}|{r['difference']}|{b['actual_observed_minutes']}|{b['assumed_minutes']}/{a['assumed_minutes']}|{b['total_minutes']}/{a['total_minutes']}|{b['complete']}|")
    elif rows:
        lines += ["|경기|선수|계획|실제 총계|정규시간|연장|정규시간 차이|분포 차이|", "|---|---|---|---|---|---|---|---|"]
        for r in rows: lines.append(f"|{r.get('game_id','리뷰')}|{r['player_id']}|{r.get('planned_minutes')}|{r.get('total')}|{r.get('regulation')}|{r.get('overtime')}|{r.get('regulation_difference')}|{r.get('share_difference')}|")
    lines += ["## 근거·관측 범위·누락", "전체 선수별 3·7·14일 값·공개 시각·출처·관측 범위·누락 및 제외 기록은 같은 이름의 JSON에 보존됩니다.",
        f"제외 기록: {json.dumps(result.get('excluded_records',[]),ensure_ascii=False)}",
        f"가용성: {json.dumps(result.get('availability',{}),ensure_ascii=False)}"]
    if "distribution" in result: lines.append(f"팀 분포: {result['distribution']}")
    for r in rows:
        if "windows" in r:
            windows=r["windows"]
            for days,w in windows.items():
                observed=w.get("baseline",w)
                lines.append(f"- {r.get('game_id','')} {r['player_id']} {days}일: 실제 관측 {observed['actual_observed_minutes']}분, 가정 {observed['assumed_minutes']}분, 합계 {observed['total_minutes']}분; 관측 {observed['coverage_start']}~{observed['coverage_end']}; 누락 {observed['missing']}; 범위 밖 {observed['outside_coverage']}; 출처 {json.dumps(observed['actual_evidence'],ensure_ascii=False)}")
                if "alternative" in w:
                    alternative=w["alternative"]
                    lines.append(f"  대안 가정 {alternative['assumed_minutes']}분, 합계 {alternative['total_minutes']}분, 기준안 대비 {w['difference']}분; 관측 불완전 시에도 계획 가정의 차이는 {w['assumption_difference']}분입니다.")
        elif r.get("source"): lines.append(f"- {r['player_id']} 출처: {r['source']}")
    lines += ["## 데이터 한계",*[f"- {s}" for s in result["limitations"]]]
    rendered=""
    previous_table=False
    for line in lines:
        table=line.startswith("|")
        rendered+=("\n" if table and previous_table else "\n\n")+line
        previous_table=table
    return rendered.lstrip()
