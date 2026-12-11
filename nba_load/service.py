import math
from datetime import timedelta
from zoneinfo import ZoneInfo
import pandas as pd
from .models import Dataset, Game


def ratio(n, d, scale=1):
    return None if n is None or d is None or d == 0 else round(scale * n / d, 3)


def total(rows, key):
    values = [getattr(r, key) for r in rows]
    return None if not values or any(v is None for v in values) else sum(values)


def provenance(record):
    return {"source": record.source, "as_of": record.as_of.isoformat()}


def previous_games(data, game, team):
    # Completed records and their publication times must both precede tip-off.
    return sorted([g for g in data.games if team in (g.home, g.away) and g.start < game.start
                   and g.as_of < game.start and (g.end is None or g.end < game.start)], key=lambda g: g.start)


def context(data, game, team):
    history = previous_games(data, game, team)
    prev = history[-1] if history else None
    opponent = game.away if game.home == team else game.home
    opp_history = previous_games(data, game, opponent)
    wins = sum(g.score[opponent] > g.score[g.away if g.home == opponent else g.home] for g in opp_history)
    zone = ZoneInfo(game.timezone)
    return {"home": game.home == team, "opponent_win_pct": ratio(wins, len(opp_history)),
        "opponent_sample": len(opp_history),
        "rest_hours": (game.start - prev.end).total_seconds() / 3600 if prev and prev.end else None,
        "start_gap_hours": (game.start - prev.start).total_seconds() / 3600 if prev else None,
        "back_to_back": ((game.start.astimezone(zone).date() - prev.start.astimezone(zone).date()).days == 1) if prev else None,
        "previous_game": prev.game_id if prev else None,
        "distance_km": distance(prev.coordinates, game.coordinates) if prev else None,
        "history_evidence": [{"game_id": g.game_id, **provenance(g)} for g in history],
        "opponent_history_evidence": [{"game_id": g.game_id, **provenance(g)} for g in opp_history]}


def distance(a, b):
    if a is None or b is None:
        return None
    lat1, lon1, lat2, lon2 = map(math.radians, (*a, *b))
    h = math.sin((lat2-lat1)/2)**2 + math.cos(lat1)*math.cos(lat2)*math.sin((lon2-lon1)/2)**2
    return round(6371 * 2 * math.asin(min(1, math.sqrt(h))), 1)


def analyze(data: Dataset, game_id: str):
    game = next((g for g in data.games if g.game_id == game_id), None)
    if game is None:
        raise KeyError(game_id)
    result = {"label": "합성 예시", "game_id": game_id, "season": game.season,
        "start": game.start.isoformat(), "arena": game.arena, "score": game.score,
        "source": provenance(game), "teams": {}, "observations": [],
        "limitations": ["출전 시간은 경기 참여량이며 개인 피로도·부상 확률·진단·복귀 시점을 의미하지 않습니다.",
            "직선 거리는 실제 이동 경로가 아닙니다. 합성 데이터로 실전 타당성을 검증하지 않았습니다.",
            "상대 수비, 슈팅 효율, 턴오버, 결장 및 로테이션은 함께 고려할 대안 설명이며 인과 효과를 추정하지 않습니다.",
            "부분 기록 누락은 합계를 비웁니다. 과거 기록 누락·늦은 공개로 누적 참여량이 불완전할 수 있습니다."]}
    for team, opponent in ((game.home, game.away), (game.away, game.home)):
        rows = [b for b in game.boxes if b.team_id == team]
        ctx = context(data, game, team)
        hist = previous_games(data, game, team)
        fgm, fga, three = (total(rows, k) for k in ("fgm", "fga", "three_pm"))
        poss = game.possessions.get(team) if game.possessions is not None else None
        method = "provided"
        if game.possessions is None:
            vals = [total(rows, k) for k in ("fga", "offensive_rebounds", "turnovers", "fta")]
            poss = None if any(v is None for v in vals) else vals[0]-vals[1]+vals[2]+0.44*vals[3]
            method = "estimated: FGA - ORB + TOV + 0.44 * FTA"
        players = []
        for box in rows:
            p = {"player_id": box.player_id, "minutes": box.minutes, "played": box.played,
                 "source": provenance(box), "windows": {}}
            prior_appearances = [(g, b) for g in hist for b in g.boxes if b.player_id == box.player_id and b.played and b.as_of < game.start]
            last = prior_appearances[-1][0] if prior_appearances else None
            zone = ZoneInfo(game.timezone)
            p["previous_appearance"] = {"game_id": last.game_id if last else None,
                "rest_hours": (game.start-last.end).total_seconds()/3600 if last and last.end else None,
                "start_gap_hours": (game.start-last.start).total_seconds()/3600 if last else None,
                "back_to_back": (game.start.astimezone(zone).date()-last.start.astimezone(zone).date()).days == 1 if last else None,
                "source": provenance(last) if last else None}
            for days in (3, 7, 14):
                eligible = [g for g in hist if game.start-timedelta(days=days) <= g.start]
                records = [b for g in eligible for b in g.boxes if b.player_id == box.player_id and b.as_of < game.start]
                complete = len(records) == len(eligible)
                p["windows"][str(days)] = {"minutes": total(records, "minutes") if records else (0 if not eligible else None),
                    "games": sum(b.played for b in records) if complete else None,
                    "schedule_games": len(eligible), "records": len(records),
                    "evidence": [{"game_id": g.game_id, **provenance(b)} for g in eligible for b in g.boxes
                        if b.player_id == box.player_id and b.as_of < game.start]}
                if not complete:
                    p["windows"][str(days)]["minutes"] = None
            p["q4_minutes"] = box.period_minutes.get("Q4") if box.period_minutes else None
            p["overtime_minutes"] = sum(v for k,v in box.period_minutes.items() if k.startswith("OT")) if box.period_minutes and game.overtime else (0 if not game.overtime else None)
            players.append(p)
        candidates, excluded = [], []
        for past in hist:
            c = context(data, past, team)
            reasons = []
            if c["home"] != ctx["home"]: reasons.append("홈·원정 불일치")
            if c["rest_hours"] is None or ctx["rest_hours"] is None: reasons.append("종료 기반 휴식 결측")
            elif abs(c["rest_hours"]-ctx["rest_hours"]) > 24: reasons.append("휴식 차이 >24시간")
            if c["opponent_win_pct"] is None or ctx["opponent_win_pct"] is None: reasons.append("상대 당시 성적 결측")
            elif abs(c["opponent_win_pct"]-ctx["opponent_win_pct"]) > .25: reasons.append("상대 승률 차이 >0.25")
            entry = {"game_id": past.game_id, "context": c, "source": provenance(past)}
            if reasons: excluded.append({**entry, "reasons": reasons})
            else:
                entry["pre7_minutes"] = pre_minutes(data, past, team, 7)
                entry["margin"] = past.score[team] - past.score[past.away if past.home == team else past.home]
                candidates.append(entry)
        pre7 = pre_minutes(data, game, team, 7)
        comparison_mean = float(pd.Series([c["pre7_minutes"] for c in candidates], dtype=float).mean()) if candidates and all(c["pre7_minutes"] is not None for c in candidates) else None
        rotation = []
        prev = hist[-1] if hist else None
        for b in rows:
            old = next((x for x in prev.boxes if x.player_id == b.player_id and x.as_of < game.start), None) if prev else None
            rotation.append({"player_id": b.player_id, "minutes_change": b.minutes-old.minutes if old and old.minutes is not None and b.minutes is not None else None,
                             "previous_source": provenance(old) if old else None})
        periods = {}
        for idx in range(3, 4+game.overtime):
            label = "Q4" if idx == 3 else f"OT{idx-3}"
            den = (game.period_possessions or {}).get(label, {}).get(team)
            periods[label] = {"points": game.quarters[team][idx], "offensive_rating": ratio(game.quarters[team][idx], den, 100), "possessions": den}
        info = {"context": ctx, "margin": game.score[team]-game.score[opponent],
            "quarter_margins": [a-b for a,b in zip(game.quarters[team], game.quarters[opponent])],
            "turnovers": total(rows,"turnovers"), "efg": ratio(None if fgm is None or three is None else fgm+.5*three, fga),
            "possessions": poss, "possession_method": method,
            "offensive_rating": ratio(game.score[team],poss,100), "defensive_rating": ratio(game.score[opponent],poss,100),
            "periods": periods, "players": players, "pre7_minutes": pre7,
            "starter_minutes_share": ratio(total([b for b in rows if b.starter],"minutes"),total(rows,"minutes")),
            "key_absences": [b.player_id for b in rows if b.key_player and not b.played], "rotation_changes": rotation,
            "availability": [a.model_dump(mode="json") for a in game.availability if a.player_id in {b.player_id for b in rows} and a.official and a.as_of < game.start],
            "comparison": {"criteria": "홈·원정 동일, 휴식 ±24시간, 상대 경기 전 승률 ±0.25; 최소 3경기",
                "sample_size": len(candidates), "games": candidates, "excluded": excluded,
                "pre7_minutes_mean": comparison_mean, "conclusion": "비교 가능" if len(candidates)>=3 and comparison_mean is not None and pre7 is not None else "비교 결론 보류"}}
        result["teams"][team] = info
        if info["comparison"]["conclusion"] == "비교 가능":
            result["observations"].append({"team":team,
                "text":f"{team} 경기 전 7일 출전 시간은 {pre7}분, 비교군 평균은 {comparison_mean}분입니다. 결과와의 인과관계를 뜻하지 않습니다.",
                "metric":f"teams.{team}.comparison.pre7_minutes_mean", "value":comparison_mean,
                "comparison_criteria":info["comparison"]["criteria"],"sample_size":len(candidates),
                "sources":[{"game_id":c["game_id"], **c["source"]} for c in candidates], "comparison_status":"비교 가능"})
        for metric, value, text in [("margin", info["margin"], "최종 점수 차"), ("pre7_minutes", pre7, "경기 전 7일 팀 누적 출전 시간"), ("periods.Q4.offensive_rating",periods["Q4"]["offensive_rating"],"4쿼터 공격 효율")]:
            result["observations"].append({"team":team,"text":f"{team} {text}: {value if value is not None else '결측'}.",
                "metric":f"teams.{team}.{metric}", "value": value, "comparison_criteria":info["comparison"]["criteria"],
                "sample_size":len(candidates), "sources":([provenance(game)] if metric != "pre7_minutes" else
                    [{"game_id":g.game_id, **provenance(b)} for g in hist if g.start >= game.start-timedelta(days=7) for b in g.boxes if b.team_id == team and b.as_of < game.start]),
                "comparison_status":info["comparison"]["conclusion"]})
    return result


def pre_minutes(data, game, team, days):
    games = [g for g in previous_games(data,game,team) if g.start >= game.start-timedelta(days=days)]
    rows = [b for g in games for b in g.boxes if b.team_id == team]
    if any(b.as_of >= game.start for b in rows): return None
    return total(rows,"minutes") if rows else 0


def markdown(result):
    lines = [f"# NBA Athlete Load & Game Analysis — 합성 예시", f"경기: {result['game_id']} | {result['start']}",
        f"최종 점수: {result['score']}", f"출처: {result['source']}"]
    for obs in result["observations"]:
        lines.append(f"- {obs['text']} 근거 `{obs['metric']}`; 비교: {obs['comparison_criteria']}; n={obs['sample_size']}; {obs['comparison_status']}; 출처 {obs['sources']}")
    for team, info in result["teams"].items():
        lines.extend([f"\n## {team} 비교 및 가용성", f"조건: {info['comparison']['criteria']}",
            f"eFG: {info['efg']}; 턴오버: {info['turnovers']}; 공격 효율: {info['offensive_rating']}; 수비 효율: {info['defensive_rating']}; 포제션: {info['possessions']} ({info['possession_method']})",
            f"기간 지표(Q4/OT 분리): {info['periods']}", f"회복 여건: {info['context']}",
            f"선수별 참여량 및 근거: {info['players']}",
            pd.DataFrame(info["comparison"]["games"]).to_json(force_ascii=False,orient="records"),
            f"제외 사유: {info['comparison']['excluded']}", f"공식 가용성: {info['availability']}",
            f"로테이션 변화: {info['rotation_changes']}"])
    lines += ["\n## 데이터 한계", *[f"- {s}" for s in result["limitations"]]]
    return "\n\n".join(lines)
