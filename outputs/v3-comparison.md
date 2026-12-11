# NBA v2 — 합성 예시

데이터 기준 시각: 2026-11-20T23:00:00+00:00

계산 버전: 2.0.0

입력·설정 SHA256: `4804d9b52149e8762190d4b2133dffe5fc68b143fd1b67da92e21365378cd4c1`

비교 조건: 경기 시작 시각이 [평가 종료 시각-days, 평가 종료 시각]에 포함되는 기록; 실제 기록은 고정 기준 시각까지 기록·공개된 버전만; 선수 ID는 팀 이동 후에도 동일

표본 경기/선수 수: 1

S11: A0의 예정 출전 시간 36분 → 30분 (차이 -6분).

S11: C7의 예정 출전 시간 26분 → 32분 (차이 +6분).

각 경기 팀 합계는 기준안·대안 모두 240분입니다. 주전 A(A0)의 36→30분 조정으로 줄인 6분은 입력에 따라 다른 선수에게 배분됩니다.

일정·분포·벤치·백투백 근거: {"game_id": "S11", "evaluation_end": "2026-11-21T02:40:00+00:00", "end_is_assumption": true, "spacing": {"previous_game_id": "S10", "start_gap_hours": 24.0, "back_to_back": true, "timezone_rule": "두 경기 시작을 대상 경기장 시간대로 변환한 달력 날짜 차이 1일"}, "distribution": {"baseline": {"total_minutes": 240.0, "bench_minutes": 80.0, "player_shares": {"A0": 0.15, "A1": 0.142, "A2": 0.133, "A3": 0.125, "A4": 0.117, "A5": 0.117, "A6": 0.108, "C7": 0.108}, "source": "synthetic-coaching-plan-v2"}, "alternative": {"total_minutes": 240.0, "bench_minutes": 86.0, "player_shares": {"A0": 0.125, "A1": 0.142, "A2": 0.133, "A3": 0.125, "A4": 0.117, "A5": 0.117, "A6": 0.108, "C7": 0.133}, "source": "synthetic-coaching-plan-v2"}}, "sample_size": 8, "schedule_source": "synthetic-schedule-v2", "schedule_published_at": "2026-10-12T00:00:00+00:00"}

|경기|선수|기준안|대안|차이|7일 실제 관측|7일 계획 가정(기준/대안)|7일 총계(기준/대안)|완전성|
|---|---|---:|---:|---:|---:|---|---|---|
|S11|A0|36.0|30|-6.0|108.0|36.0/30.0|144.0/138.0|True|
|S11|A1|34.0|34.0|0.0|102.0|34.0/34.0|136.0/136.0|True|
|S11|A2|32.0|32.0|0.0|96.0|32.0/32.0|128.0/128.0|True|
|S11|A3|30.0|30.0|0.0|90.0|30.0/30.0|120.0/120.0|True|
|S11|A4|28.0|28.0|0.0|84.0|28.0/28.0|112.0/112.0|True|
|S11|A5|28.0|28.0|0.0|84.0|28.0/28.0|112.0/112.0|True|
|S11|A6|26.0|26.0|0.0|78.0|26.0/26.0|104.0/104.0|True|
|S11|C7|26.0|32.0|6.0|52.0|26.0/32.0|None/None|False|

## 근거·관측 범위·누락

전체 선수별 3·7·14일 값·공개 시각·출처·관측 범위·누락 및 제외 기록은 같은 이름의 JSON에 보존됩니다.

제외 기록: [{"game_id": "S00", "player_id": "A5", "reason": "공개 시각 불명", "recorded_at": "2026-11-01T03:00:00+00:00", "published_at": null, "source": "synthetic-generator-v1"}, {"game_id": "S11", "player_id": "A0", "reason": "기준 시각에 경기 미완료", "recorded_at": "2026-11-21T03:00:00+00:00", "published_at": "2026-11-21T03:00:00+00:00", "source": "synthetic-verified-box-v3"}, {"game_id": "S11", "player_id": "A1", "reason": "기준 시각에 경기 미완료", "recorded_at": "2026-11-21T03:00:00+00:00", "published_at": "2026-11-21T03:00:00+00:00", "source": "synthetic-verified-box-v3"}, {"game_id": "S11", "player_id": "A2", "reason": "기준 시각에 경기 미완료", "recorded_at": "2026-11-21T03:00:00+00:00", "published_at": "2026-11-21T03:00:00+00:00", "source": "synthetic-verified-box-v3"}, {"game_id": "S11", "player_id": "A3", "reason": "기준 시각에 경기 미완료", "recorded_at": "2026-11-21T03:00:00+00:00", "published_at": "2026-11-21T03:00:00+00:00", "source": "synthetic-verified-box-v3"}, {"game_id": "S11", "player_id": "A4", "reason": "기준 시각에 경기 미완료", "recorded_at": "2026-11-21T03:00:00+00:00", "published_at": "2026-11-21T03:00:00+00:00", "source": "synthetic-verified-box-v3"}, {"game_id": "S11", "player_id": "A5", "reason": "기준 시각에 경기 미완료", "recorded_at": "2026-11-21T03:00:00+00:00", "published_at": "2026-11-21T03:00:00+00:00", "source": "synthetic-verified-box-v3"}, {"game_id": "S11", "player_id": "A6", "reason": "기준 시각에 경기 미완료", "recorded_at": "2026-11-21T03:00:00+00:00", "published_at": "2026-11-21T03:00:00+00:00", "source": "synthetic-verified-box-v3"}, {"game_id": "S11", "player_id": "C7", "reason": "기준 시각에 경기 미완료", "recorded_at": "2026-11-21T03:00:00+00:00", "published_at": "2026-11-21T03:00:00+00:00", "source": "synthetic-verified-box-v3"}, {"game_id": "S11", "player_id": "B0", "reason": "기준 시각에 경기 미완료", "recorded_at": "2026-11-21T03:00:00+00:00", "published_at": "2026-11-21T03:00:00+00:00", "source": "synthetic-generator-v1"}, {"game_id": "S11", "player_id": "B1", "reason": "기준 시각에 경기 미완료", "recorded_at": "2026-11-21T03:00:00+00:00", "published_at": "2026-11-21T03:00:00+00:00", "source": "synthetic-generator-v1"}, {"game_id": "S11", "player_id": "B2", "reason": "기준 시각에 경기 미완료", "recorded_at": "2026-11-21T03:00:00+00:00", "published_at": "2026-11-21T03:00:00+00:00", "source": "synthetic-generator-v1"}, {"game_id": "S11", "player_id": "B3", "reason": "기준 시각에 경기 미완료", "recorded_at": "2026-11-21T03:00:00+00:00", "published_at": "2026-11-21T03:00:00+00:00", "source": "synthetic-generator-v1"}, {"game_id": "S11", "player_id": "B4", "reason": "기준 시각에 경기 미완료", "recorded_at": "2026-11-21T03:00:00+00:00", "published_at": "2026-11-21T03:00:00+00:00", "source": "synthetic-generator-v1"}, {"game_id": "S11", "player_id": "B5", "reason": "기준 시각에 경기 미완료", "recorded_at": "2026-11-21T03:00:00+00:00", "published_at": "2026-11-21T03:00:00+00:00", "source": "synthetic-generator-v1"}, {"game_id": "S11", "player_id": "B6", "reason": "기준 시각에 경기 미완료", "recorded_at": "2026-11-21T03:00:00+00:00", "published_at": "2026-11-21T03:00:00+00:00", "source": "synthetic-generator-v1"}, {"game_id": "S11", "player_id": "A7", "reason": "기준 시각에 경기 미완료", "recorded_at": "2026-11-21T03:00:00+00:00", "published_at": "2026-11-21T03:00:00+00:00", "source": "synthetic-generator-v1"}, {"game_id": "S10", "player_id": "A0", "reason": "기준 시각 이후 기록·공개", "recorded_at": "2026-11-25T00:00:00+00:00", "published_at": "2026-11-25T00:00:00+00:00", "source": "synthetic-correction-v2"}]

가용성: {"included": [{"game_id": "S11", "player_id": "A0", "source": "synthetic-official-availability-v3", "recorded_at": "2026-11-20T22:00:00+00:00", "published_at": "2026-11-20T22:00:00+00:00", "status": "available", "reason": null}], "excluded": []}

- S11 A0 3일: 실제 관측 36.0분, 가정 36.0분, 합계 72.0분; 관측 2026-11-01T00:00:00+00:00~2026-11-20T23:00:00+00:00; 누락 []; 범위 밖 False; 출처 [{"game_id": "S10", "player_id": "A0", "team_id": "A", "source": "synthetic-generator-v1", "as_of": "2026-11-20T03:00:00+00:00", "published_at": "2026-11-20T03:00:00+00:00", "minutes": 36.0}]

  대안 가정 30.0분, 합계 66.0분, 기준안 대비 -6.0분; 관측 불완전 시에도 계획 가정의 차이는 -6.0분입니다.

- S11 A0 7일: 실제 관측 108.0분, 가정 36.0분, 합계 144.0분; 관측 2026-11-01T00:00:00+00:00~2026-11-20T23:00:00+00:00; 누락 []; 범위 밖 False; 출처 [{"game_id": "S08", "player_id": "A0", "team_id": "A", "source": "synthetic-generator-v1", "as_of": "2026-11-16T03:00:00+00:00", "published_at": "2026-11-16T03:00:00+00:00", "minutes": 36.0}, {"game_id": "S09", "player_id": "A0", "team_id": "A", "source": "synthetic-generator-v1", "as_of": "2026-11-18T03:00:00+00:00", "published_at": "2026-11-18T03:00:00+00:00", "minutes": 36.0}, {"game_id": "S10", "player_id": "A0", "team_id": "A", "source": "synthetic-generator-v1", "as_of": "2026-11-20T03:00:00+00:00", "published_at": "2026-11-20T03:00:00+00:00", "minutes": 36.0}]

  대안 가정 30.0분, 합계 138.0분, 기준안 대비 -6.0분; 관측 불완전 시에도 계획 가정의 차이는 -6.0분입니다.

- S11 A0 14일: 실제 관측 255.125분, 가정 36.0분, 합계 291.125분; 관측 2026-11-01T00:00:00+00:00~2026-11-20T23:00:00+00:00; 누락 []; 범위 밖 False; 출처 [{"game_id": "S04", "player_id": "A0", "team_id": "A", "source": "synthetic-generator-v1", "as_of": "2026-11-09T03:00:00+00:00", "published_at": "2026-11-09T03:00:00+00:00", "minutes": 36.0}, {"game_id": "S05", "player_id": "A0", "team_id": "A", "source": "synthetic-generator-v1", "as_of": "2026-11-11T03:00:00+00:00", "published_at": "2026-11-11T03:00:00+00:00", "minutes": 36.0}, {"game_id": "S06", "player_id": "A0", "team_id": "A", "source": "synthetic-generator-v1", "as_of": "2026-11-13T03:00:00+00:00", "published_at": "2026-11-13T03:00:00+00:00", "minutes": 39.125}, {"game_id": "S07", "player_id": "A0", "team_id": "A", "source": "synthetic-generator-v1", "as_of": "2026-11-14T03:00:00+00:00", "published_at": "2026-11-14T03:00:00+00:00", "minutes": 36.0}, {"game_id": "S08", "player_id": "A0", "team_id": "A", "source": "synthetic-generator-v1", "as_of": "2026-11-16T03:00:00+00:00", "published_at": "2026-11-16T03:00:00+00:00", "minutes": 36.0}, {"game_id": "S09", "player_id": "A0", "team_id": "A", "source": "synthetic-generator-v1", "as_of": "2026-11-18T03:00:00+00:00", "published_at": "2026-11-18T03:00:00+00:00", "minutes": 36.0}, {"game_id": "S10", "player_id": "A0", "team_id": "A", "source": "synthetic-generator-v1", "as_of": "2026-11-20T03:00:00+00:00", "published_at": "2026-11-20T03:00:00+00:00", "minutes": 36.0}]

  대안 가정 30.0분, 합계 285.125분, 기준안 대비 -6.0분; 관측 불완전 시에도 계획 가정의 차이는 -6.0분입니다.

- S11 A1 3일: 실제 관측 34.0분, 가정 34.0분, 합계 68.0분; 관측 2026-11-01T00:00:00+00:00~2026-11-20T23:00:00+00:00; 누락 []; 범위 밖 False; 출처 [{"game_id": "S10", "player_id": "A1", "team_id": "A", "source": "synthetic-generator-v1", "as_of": "2026-11-20T03:00:00+00:00", "published_at": "2026-11-20T03:00:00+00:00", "minutes": 34.0}]

  대안 가정 34.0분, 합계 68.0분, 기준안 대비 0.0분; 관측 불완전 시에도 계획 가정의 차이는 0.0분입니다.

- S11 A1 7일: 실제 관측 102.0분, 가정 34.0분, 합계 136.0분; 관측 2026-11-01T00:00:00+00:00~2026-11-20T23:00:00+00:00; 누락 []; 범위 밖 False; 출처 [{"game_id": "S08", "player_id": "A1", "team_id": "A", "source": "synthetic-generator-v1", "as_of": "2026-11-16T03:00:00+00:00", "published_at": "2026-11-16T03:00:00+00:00", "minutes": 34.0}, {"game_id": "S09", "player_id": "A1", "team_id": "A", "source": "synthetic-generator-v1", "as_of": "2026-11-18T03:00:00+00:00", "published_at": "2026-11-18T03:00:00+00:00", "minutes": 34.0}, {"game_id": "S10", "player_id": "A1", "team_id": "A", "source": "synthetic-generator-v1", "as_of": "2026-11-20T03:00:00+00:00", "published_at": "2026-11-20T03:00:00+00:00", "minutes": 34.0}]

  대안 가정 34.0분, 합계 136.0분, 기준안 대비 0.0분; 관측 불완전 시에도 계획 가정의 차이는 0.0분입니다.

- S11 A1 14일: 실제 관측 241.125분, 가정 34.0분, 합계 275.125분; 관측 2026-11-01T00:00:00+00:00~2026-11-20T23:00:00+00:00; 누락 []; 범위 밖 False; 출처 [{"game_id": "S04", "player_id": "A1", "team_id": "A", "source": "synthetic-generator-v1", "as_of": "2026-11-09T03:00:00+00:00", "published_at": "2026-11-09T03:00:00+00:00", "minutes": 34.0}, {"game_id": "S05", "player_id": "A1", "team_id": "A", "source": "synthetic-generator-v1", "as_of": "2026-11-11T03:00:00+00:00", "published_at": "2026-11-11T03:00:00+00:00", "minutes": 34.0}, {"game_id": "S06", "player_id": "A1", "team_id": "A", "source": "synthetic-generator-v1", "as_of": "2026-11-13T03:00:00+00:00", "published_at": "2026-11-13T03:00:00+00:00", "minutes": 37.125}, {"game_id": "S07", "player_id": "A1", "team_id": "A", "source": "synthetic-generator-v1", "as_of": "2026-11-14T03:00:00+00:00", "published_at": "2026-11-14T03:00:00+00:00", "minutes": 34.0}, {"game_id": "S08", "player_id": "A1", "team_id": "A", "source": "synthetic-generator-v1", "as_of": "2026-11-16T03:00:00+00:00", "published_at": "2026-11-16T03:00:00+00:00", "minutes": 34.0}, {"game_id": "S09", "player_id": "A1", "team_id": "A", "source": "synthetic-generator-v1", "as_of": "2026-11-18T03:00:00+00:00", "published_at": "2026-11-18T03:00:00+00:00", "minutes": 34.0}, {"game_id": "S10", "player_id": "A1", "team_id": "A", "source": "synthetic-generator-v1", "as_of": "2026-11-20T03:00:00+00:00", "published_at": "2026-11-20T03:00:00+00:00", "minutes": 34.0}]

  대안 가정 34.0분, 합계 275.125분, 기준안 대비 0.0분; 관측 불완전 시에도 계획 가정의 차이는 0.0분입니다.

- S11 A2 3일: 실제 관측 32.0분, 가정 32.0분, 합계 64.0분; 관측 2026-11-01T00:00:00+00:00~2026-11-20T23:00:00+00:00; 누락 []; 범위 밖 False; 출처 [{"game_id": "S10", "player_id": "A2", "team_id": "A", "source": "synthetic-generator-v1", "as_of": "2026-11-20T03:00:00+00:00", "published_at": "2026-11-20T03:00:00+00:00", "minutes": 32.0}]

  대안 가정 32.0분, 합계 64.0분, 기준안 대비 0.0분; 관측 불완전 시에도 계획 가정의 차이는 0.0분입니다.

- S11 A2 7일: 실제 관측 96.0분, 가정 32.0분, 합계 128.0분; 관측 2026-11-01T00:00:00+00:00~2026-11-20T23:00:00+00:00; 누락 []; 범위 밖 False; 출처 [{"game_id": "S08", "player_id": "A2", "team_id": "A", "source": "synthetic-generator-v1", "as_of": "2026-11-16T03:00:00+00:00", "published_at": "2026-11-16T03:00:00+00:00", "minutes": 32.0}, {"game_id": "S09", "player_id": "A2", "team_id": "A", "source": "synthetic-generator-v1", "as_of": "2026-11-18T03:00:00+00:00", "published_at": "2026-11-18T03:00:00+00:00", "minutes": 32.0}, {"game_id": "S10", "player_id": "A2", "team_id": "A", "source": "synthetic-generator-v1", "as_of": "2026-11-20T03:00:00+00:00", "published_at": "2026-11-20T03:00:00+00:00", "minutes": 32.0}]

  대안 가정 32.0분, 합계 128.0분, 기준안 대비 0.0분; 관측 불완전 시에도 계획 가정의 차이는 0.0분입니다.

- S11 A2 14일: 실제 관측 227.125분, 가정 32.0분, 합계 259.125분; 관측 2026-11-01T00:00:00+00:00~2026-11-20T23:00:00+00:00; 누락 []; 범위 밖 False; 출처 [{"game_id": "S04", "player_id": "A2", "team_id": "A", "source": "synthetic-generator-v1", "as_of": "2026-11-09T03:00:00+00:00", "published_at": "2026-11-09T03:00:00+00:00", "minutes": 32.0}, {"game_id": "S05", "player_id": "A2", "team_id": "A", "source": "synthetic-generator-v1", "as_of": "2026-11-11T03:00:00+00:00", "published_at": "2026-11-11T03:00:00+00:00", "minutes": 32.0}, {"game_id": "S06", "player_id": "A2", "team_id": "A", "source": "synthetic-generator-v1", "as_of": "2026-11-13T03:00:00+00:00", "published_at": "2026-11-13T03:00:00+00:00", "minutes": 35.125}, {"game_id": "S07", "player_id": "A2", "team_id": "A", "source": "synthetic-generator-v1", "as_of": "2026-11-14T03:00:00+00:00", "published_at": "2026-11-14T03:00:00+00:00", "minutes": 32.0}, {"game_id": "S08", "player_id": "A2", "team_id": "A", "source": "synthetic-generator-v1", "as_of": "2026-11-16T03:00:00+00:00", "published_at": "2026-11-16T03:00:00+00:00", "minutes": 32.0}, {"game_id": "S09", "player_id": "A2", "team_id": "A", "source": "synthetic-generator-v1", "as_of": "2026-11-18T03:00:00+00:00", "published_at": "2026-11-18T03:00:00+00:00", "minutes": 32.0}, {"game_id": "S10", "player_id": "A2", "team_id": "A", "source": "synthetic-generator-v1", "as_of": "2026-11-20T03:00:00+00:00", "published_at": "2026-11-20T03:00:00+00:00", "minutes": 32.0}]

  대안 가정 32.0분, 합계 259.125분, 기준안 대비 0.0분; 관측 불완전 시에도 계획 가정의 차이는 0.0분입니다.

- S11 A3 3일: 실제 관측 30.0분, 가정 30.0분, 합계 60.0분; 관측 2026-11-01T00:00:00+00:00~2026-11-20T23:00:00+00:00; 누락 []; 범위 밖 False; 출처 [{"game_id": "S10", "player_id": "A3", "team_id": "A", "source": "synthetic-generator-v1", "as_of": "2026-11-20T03:00:00+00:00", "published_at": "2026-11-20T03:00:00+00:00", "minutes": 30.0}]

  대안 가정 30.0분, 합계 60.0분, 기준안 대비 0.0분; 관측 불완전 시에도 계획 가정의 차이는 0.0분입니다.

- S11 A3 7일: 실제 관측 90.0분, 가정 30.0분, 합계 120.0분; 관측 2026-11-01T00:00:00+00:00~2026-11-20T23:00:00+00:00; 누락 []; 범위 밖 False; 출처 [{"game_id": "S08", "player_id": "A3", "team_id": "A", "source": "synthetic-generator-v1", "as_of": "2026-11-16T03:00:00+00:00", "published_at": "2026-11-16T03:00:00+00:00", "minutes": 30.0}, {"game_id": "S09", "player_id": "A3", "team_id": "A", "source": "synthetic-generator-v1", "as_of": "2026-11-18T03:00:00+00:00", "published_at": "2026-11-18T03:00:00+00:00", "minutes": 30.0}, {"game_id": "S10", "player_id": "A3", "team_id": "A", "source": "synthetic-generator-v1", "as_of": "2026-11-20T03:00:00+00:00", "published_at": "2026-11-20T03:00:00+00:00", "minutes": 30.0}]

  대안 가정 30.0분, 합계 120.0분, 기준안 대비 0.0분; 관측 불완전 시에도 계획 가정의 차이는 0.0분입니다.

- S11 A3 14일: 실제 관측 213.125분, 가정 30.0분, 합계 243.125분; 관측 2026-11-01T00:00:00+00:00~2026-11-20T23:00:00+00:00; 누락 []; 범위 밖 False; 출처 [{"game_id": "S04", "player_id": "A3", "team_id": "A", "source": "synthetic-generator-v1", "as_of": "2026-11-09T03:00:00+00:00", "published_at": "2026-11-09T03:00:00+00:00", "minutes": 30.0}, {"game_id": "S05", "player_id": "A3", "team_id": "A", "source": "synthetic-generator-v1", "as_of": "2026-11-11T03:00:00+00:00", "published_at": "2026-11-11T03:00:00+00:00", "minutes": 30.0}, {"game_id": "S06", "player_id": "A3", "team_id": "A", "source": "synthetic-generator-v1", "as_of": "2026-11-13T03:00:00+00:00", "published_at": "2026-11-13T03:00:00+00:00", "minutes": 33.125}, {"game_id": "S07", "player_id": "A3", "team_id": "A", "source": "synthetic-generator-v1", "as_of": "2026-11-14T03:00:00+00:00", "published_at": "2026-11-14T03:00:00+00:00", "minutes": 30.0}, {"game_id": "S08", "player_id": "A3", "team_id": "A", "source": "synthetic-generator-v1", "as_of": "2026-11-16T03:00:00+00:00", "published_at": "2026-11-16T03:00:00+00:00", "minutes": 30.0}, {"game_id": "S09", "player_id": "A3", "team_id": "A", "source": "synthetic-generator-v1", "as_of": "2026-11-18T03:00:00+00:00", "published_at": "2026-11-18T03:00:00+00:00", "minutes": 30.0}, {"game_id": "S10", "player_id": "A3", "team_id": "A", "source": "synthetic-generator-v1", "as_of": "2026-11-20T03:00:00+00:00", "published_at": "2026-11-20T03:00:00+00:00", "minutes": 30.0}]

  대안 가정 30.0분, 합계 243.125분, 기준안 대비 0.0분; 관측 불완전 시에도 계획 가정의 차이는 0.0분입니다.

- S11 A4 3일: 실제 관측 28.0분, 가정 28.0분, 합계 56.0분; 관측 2026-11-01T00:00:00+00:00~2026-11-20T23:00:00+00:00; 누락 []; 범위 밖 False; 출처 [{"game_id": "S10", "player_id": "A4", "team_id": "A", "source": "synthetic-generator-v1", "as_of": "2026-11-20T03:00:00+00:00", "published_at": "2026-11-20T03:00:00+00:00", "minutes": 28.0}]

  대안 가정 28.0분, 합계 56.0분, 기준안 대비 0.0분; 관측 불완전 시에도 계획 가정의 차이는 0.0분입니다.

- S11 A4 7일: 실제 관측 84.0분, 가정 28.0분, 합계 112.0분; 관측 2026-11-01T00:00:00+00:00~2026-11-20T23:00:00+00:00; 누락 []; 범위 밖 False; 출처 [{"game_id": "S08", "player_id": "A4", "team_id": "A", "source": "synthetic-generator-v1", "as_of": "2026-11-16T03:00:00+00:00", "published_at": "2026-11-16T03:00:00+00:00", "minutes": 28.0}, {"game_id": "S09", "player_id": "A4", "team_id": "A", "source": "synthetic-generator-v1", "as_of": "2026-11-18T03:00:00+00:00", "published_at": "2026-11-18T03:00:00+00:00", "minutes": 28.0}, {"game_id": "S10", "player_id": "A4", "team_id": "A", "source": "synthetic-generator-v1", "as_of": "2026-11-20T03:00:00+00:00", "published_at": "2026-11-20T03:00:00+00:00", "minutes": 28.0}]

  대안 가정 28.0분, 합계 112.0분, 기준안 대비 0.0분; 관측 불완전 시에도 계획 가정의 차이는 0.0분입니다.

- S11 A4 14일: 실제 관측 199.125분, 가정 28.0분, 합계 227.125분; 관측 2026-11-01T00:00:00+00:00~2026-11-20T23:00:00+00:00; 누락 []; 범위 밖 False; 출처 [{"game_id": "S04", "player_id": "A4", "team_id": "A", "source": "synthetic-generator-v1", "as_of": "2026-11-09T03:00:00+00:00", "published_at": "2026-11-09T03:00:00+00:00", "minutes": 28.0}, {"game_id": "S05", "player_id": "A4", "team_id": "A", "source": "synthetic-generator-v1", "as_of": "2026-11-11T03:00:00+00:00", "published_at": "2026-11-11T03:00:00+00:00", "minutes": 28.0}, {"game_id": "S06", "player_id": "A4", "team_id": "A", "source": "synthetic-generator-v1", "as_of": "2026-11-13T03:00:00+00:00", "published_at": "2026-11-13T03:00:00+00:00", "minutes": 31.125}, {"game_id": "S07", "player_id": "A4", "team_id": "A", "source": "synthetic-generator-v1", "as_of": "2026-11-14T03:00:00+00:00", "published_at": "2026-11-14T03:00:00+00:00", "minutes": 28.0}, {"game_id": "S08", "player_id": "A4", "team_id": "A", "source": "synthetic-generator-v1", "as_of": "2026-11-16T03:00:00+00:00", "published_at": "2026-11-16T03:00:00+00:00", "minutes": 28.0}, {"game_id": "S09", "player_id": "A4", "team_id": "A", "source": "synthetic-generator-v1", "as_of": "2026-11-18T03:00:00+00:00", "published_at": "2026-11-18T03:00:00+00:00", "minutes": 28.0}, {"game_id": "S10", "player_id": "A4", "team_id": "A", "source": "synthetic-generator-v1", "as_of": "2026-11-20T03:00:00+00:00", "published_at": "2026-11-20T03:00:00+00:00", "minutes": 28.0}]

  대안 가정 28.0분, 합계 227.125분, 기준안 대비 0.0분; 관측 불완전 시에도 계획 가정의 차이는 0.0분입니다.

- S11 A5 3일: 실제 관측 28.0분, 가정 28.0분, 합계 56.0분; 관측 2026-11-01T00:00:00+00:00~2026-11-20T23:00:00+00:00; 누락 []; 범위 밖 False; 출처 [{"game_id": "S10", "player_id": "A5", "team_id": "A", "source": "synthetic-generator-v1", "as_of": "2026-11-20T03:00:00+00:00", "published_at": "2026-11-20T03:00:00+00:00", "minutes": 28.0}]

  대안 가정 28.0분, 합계 56.0분, 기준안 대비 0.0분; 관측 불완전 시에도 계획 가정의 차이는 0.0분입니다.

- S11 A5 7일: 실제 관측 84.0분, 가정 28.0분, 합계 112.0분; 관측 2026-11-01T00:00:00+00:00~2026-11-20T23:00:00+00:00; 누락 []; 범위 밖 False; 출처 [{"game_id": "S08", "player_id": "A5", "team_id": "A", "source": "synthetic-generator-v1", "as_of": "2026-11-16T03:00:00+00:00", "published_at": "2026-11-16T03:00:00+00:00", "minutes": 28.0}, {"game_id": "S09", "player_id": "A5", "team_id": "A", "source": "synthetic-generator-v1", "as_of": "2026-11-18T03:00:00+00:00", "published_at": "2026-11-18T03:00:00+00:00", "minutes": 28.0}, {"game_id": "S10", "player_id": "A5", "team_id": "A", "source": "synthetic-generator-v1", "as_of": "2026-11-20T03:00:00+00:00", "published_at": "2026-11-20T03:00:00+00:00", "minutes": 28.0}]

  대안 가정 28.0분, 합계 112.0분, 기준안 대비 0.0분; 관측 불완전 시에도 계획 가정의 차이는 0.0분입니다.

- S11 A5 14일: 실제 관측 199.125분, 가정 28.0분, 합계 227.125분; 관측 2026-11-01T00:00:00+00:00~2026-11-20T23:00:00+00:00; 누락 []; 범위 밖 False; 출처 [{"game_id": "S04", "player_id": "A5", "team_id": "A", "source": "synthetic-generator-v1", "as_of": "2026-11-09T03:00:00+00:00", "published_at": "2026-11-09T03:00:00+00:00", "minutes": 28.0}, {"game_id": "S05", "player_id": "A5", "team_id": "A", "source": "synthetic-generator-v1", "as_of": "2026-11-11T03:00:00+00:00", "published_at": "2026-11-11T03:00:00+00:00", "minutes": 28.0}, {"game_id": "S06", "player_id": "A5", "team_id": "A", "source": "synthetic-generator-v1", "as_of": "2026-11-13T03:00:00+00:00", "published_at": "2026-11-13T03:00:00+00:00", "minutes": 31.125}, {"game_id": "S07", "player_id": "A5", "team_id": "A", "source": "synthetic-generator-v1", "as_of": "2026-11-14T03:00:00+00:00", "published_at": "2026-11-14T03:00:00+00:00", "minutes": 28.0}, {"game_id": "S08", "player_id": "A5", "team_id": "A", "source": "synthetic-generator-v1", "as_of": "2026-11-16T03:00:00+00:00", "published_at": "2026-11-16T03:00:00+00:00", "minutes": 28.0}, {"game_id": "S09", "player_id": "A5", "team_id": "A", "source": "synthetic-generator-v1", "as_of": "2026-11-18T03:00:00+00:00", "published_at": "2026-11-18T03:00:00+00:00", "minutes": 28.0}, {"game_id": "S10", "player_id": "A5", "team_id": "A", "source": "synthetic-generator-v1", "as_of": "2026-11-20T03:00:00+00:00", "published_at": "2026-11-20T03:00:00+00:00", "minutes": 28.0}]

  대안 가정 28.0분, 합계 227.125분, 기준안 대비 0.0분; 관측 불완전 시에도 계획 가정의 차이는 0.0분입니다.

- S11 A6 3일: 실제 관측 26.0분, 가정 26.0분, 합계 52.0분; 관측 2026-11-01T00:00:00+00:00~2026-11-20T23:00:00+00:00; 누락 []; 범위 밖 False; 출처 [{"game_id": "S10", "player_id": "A6", "team_id": "A", "source": "synthetic-generator-v1", "as_of": "2026-11-20T03:00:00+00:00", "published_at": "2026-11-20T03:00:00+00:00", "minutes": 26.0}]

  대안 가정 26.0분, 합계 52.0분, 기준안 대비 0.0분; 관측 불완전 시에도 계획 가정의 차이는 0.0분입니다.

- S11 A6 7일: 실제 관측 78.0분, 가정 26.0분, 합계 104.0분; 관측 2026-11-01T00:00:00+00:00~2026-11-20T23:00:00+00:00; 누락 []; 범위 밖 False; 출처 [{"game_id": "S08", "player_id": "A6", "team_id": "A", "source": "synthetic-generator-v1", "as_of": "2026-11-16T03:00:00+00:00", "published_at": "2026-11-16T03:00:00+00:00", "minutes": 26.0}, {"game_id": "S09", "player_id": "A6", "team_id": "A", "source": "synthetic-generator-v1", "as_of": "2026-11-18T03:00:00+00:00", "published_at": "2026-11-18T03:00:00+00:00", "minutes": 26.0}, {"game_id": "S10", "player_id": "A6", "team_id": "A", "source": "synthetic-generator-v1", "as_of": "2026-11-20T03:00:00+00:00", "published_at": "2026-11-20T03:00:00+00:00", "minutes": 26.0}]

  대안 가정 26.0분, 합계 104.0분, 기준안 대비 0.0분; 관측 불완전 시에도 계획 가정의 차이는 0.0분입니다.

- S11 A6 14일: 실제 관측 185.125분, 가정 26.0분, 합계 211.125분; 관측 2026-11-01T00:00:00+00:00~2026-11-20T23:00:00+00:00; 누락 []; 범위 밖 False; 출처 [{"game_id": "S04", "player_id": "A6", "team_id": "A", "source": "synthetic-generator-v1", "as_of": "2026-11-09T03:00:00+00:00", "published_at": "2026-11-09T03:00:00+00:00", "minutes": 26.0}, {"game_id": "S05", "player_id": "A6", "team_id": "A", "source": "synthetic-generator-v1", "as_of": "2026-11-11T03:00:00+00:00", "published_at": "2026-11-11T03:00:00+00:00", "minutes": 26.0}, {"game_id": "S06", "player_id": "A6", "team_id": "A", "source": "synthetic-generator-v1", "as_of": "2026-11-13T03:00:00+00:00", "published_at": "2026-11-13T03:00:00+00:00", "minutes": 29.125}, {"game_id": "S07", "player_id": "A6", "team_id": "A", "source": "synthetic-generator-v1", "as_of": "2026-11-14T03:00:00+00:00", "published_at": "2026-11-14T03:00:00+00:00", "minutes": 26.0}, {"game_id": "S08", "player_id": "A6", "team_id": "A", "source": "synthetic-generator-v1", "as_of": "2026-11-16T03:00:00+00:00", "published_at": "2026-11-16T03:00:00+00:00", "minutes": 26.0}, {"game_id": "S09", "player_id": "A6", "team_id": "A", "source": "synthetic-generator-v1", "as_of": "2026-11-18T03:00:00+00:00", "published_at": "2026-11-18T03:00:00+00:00", "minutes": 26.0}, {"game_id": "S10", "player_id": "A6", "team_id": "A", "source": "synthetic-generator-v1", "as_of": "2026-11-20T03:00:00+00:00", "published_at": "2026-11-20T03:00:00+00:00", "minutes": 26.0}]

  대안 가정 26.0분, 합계 211.125분, 기준안 대비 0.0분; 관측 불완전 시에도 계획 가정의 차이는 0.0분입니다.

- S11 C7 3일: 실제 관측 26.0분, 가정 26.0분, 합계 52.0분; 관측 2026-11-17T12:00:00+00:00~2026-11-20T23:00:00+00:00; 누락 []; 범위 밖 False; 출처 [{"game_id": "S10", "player_id": "C7", "team_id": "A", "source": "synthetic-generator-v1", "as_of": "2026-11-20T03:00:00+00:00", "published_at": "2026-11-20T03:00:00+00:00", "minutes": 26.0}]

  대안 가정 32.0분, 합계 58.0분, 기준안 대비 6.0분; 관측 불완전 시에도 계획 가정의 차이는 6.0분입니다.

- S11 C7 7일: 실제 관측 52.0분, 가정 26.0분, 합계 None분; 관측 2026-11-17T12:00:00+00:00~2026-11-20T23:00:00+00:00; 누락 []; 범위 밖 True; 출처 [{"game_id": "S09", "player_id": "C7", "team_id": "A", "source": "synthetic-generator-v1", "as_of": "2026-11-18T03:00:00+00:00", "published_at": "2026-11-18T03:00:00+00:00", "minutes": 26.0}, {"game_id": "S10", "player_id": "C7", "team_id": "A", "source": "synthetic-generator-v1", "as_of": "2026-11-20T03:00:00+00:00", "published_at": "2026-11-20T03:00:00+00:00", "minutes": 26.0}]

  대안 가정 32.0분, 합계 None분, 기준안 대비 None분; 관측 불완전 시에도 계획 가정의 차이는 6.0분입니다.

- S11 C7 14일: 실제 관측 52.0분, 가정 26.0분, 합계 None분; 관측 2026-11-17T12:00:00+00:00~2026-11-20T23:00:00+00:00; 누락 []; 범위 밖 True; 출처 [{"game_id": "S09", "player_id": "C7", "team_id": "A", "source": "synthetic-generator-v1", "as_of": "2026-11-18T03:00:00+00:00", "published_at": "2026-11-18T03:00:00+00:00", "minutes": 26.0}, {"game_id": "S10", "player_id": "C7", "team_id": "A", "source": "synthetic-generator-v1", "as_of": "2026-11-20T03:00:00+00:00", "published_at": "2026-11-20T03:00:00+00:00", "minutes": 26.0}]

  대안 가정 32.0분, 합계 None분, 기준안 대비 None분; 관측 불완전 시에도 계획 가정의 차이는 6.0분입니다.

## 데이터 한계

- 개인 출전량과 일정 조건만 비교합니다. 피로·부상·복귀·승패를 산출하지 않습니다.

- 일정·등록 이력이 완전하다는 입력 범위 내 분석입니다. 관측 범위 밖과 미공개 기록은 결측입니다.

- 시나리오 종료 시각은 일정의 가정이며 실제 경기 종료·이동 시간이 아닙니다.