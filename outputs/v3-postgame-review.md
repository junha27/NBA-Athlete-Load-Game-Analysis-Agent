# NBA v3 — 합성 예시

데이터 기준 시각: 2026-11-22T00:00:00+00:00

지표 계산 버전: 3.0.0 / v2 엔진 2.0.0

경기 전 확정 계획과 비교

확정 버전·출처: {"calculation_version":"3.0.0","clock_mode":"synthetic-demo","confirmation_clock_mode":"synthetic-demo","confirmation_memo":"합성 시간 재현: 30분 대안 확정","confirmed_at":"2026-11-20T23:15:00+00:00","created_at":"2026-11-20T23:10:00+00:00","cutoff":"2026-11-20T23:00:00+00:00","engine_version":"2.0.0","memo":"합성 대안: A0 30분, C7에 6분 배분","plan_id":"demo-A-S11","snapshot_hash":"6096dc30eb1d82729e611ae4f0b79c67f2d400ecd514b1330b19b1d9757c0bf4","version":2}

|선수|확정 계획|실제 총계|정규시간|연장|정규시간 편차|관찰|출처|
|---|---|---|---|---|---|---|---|
|A0|30.0|38.0|34.0|4.0|4.0|정규시간 계획 대비 +4분, 연장 출전 4분|{"as_of":"2026-11-21T03:00:00+00:00","game_id":"S11","player_id":"A0","published_at":"2026-11-21T03:00:00+00:00","source":"synthetic-verified-box-v3","team_id":"A"}|
|A1|34.0|38.0|None|None|None|정규시간 편차 계산 보류|{"as_of":"2026-11-21T03:00:00+00:00","game_id":"S11","player_id":"A1","published_at":"2026-11-21T03:00:00+00:00","source":"synthetic-verified-box-v3","team_id":"A"}|
|A2|32.0|35.285714285714285|32.285714285714285|3.0|0.2857142857142847|정규시간 계획 대비 +0.285714분, 연장 출전 3분|{"as_of":"2026-11-21T03:00:00+00:00","game_id":"S11","player_id":"A2","published_at":"2026-11-21T03:00:00+00:00","source":"synthetic-verified-box-v3","team_id":"A"}|
|A3|30.0|33.285714285714285|30.285714285714285|3.0|0.2857142857142847|정규시간 계획 대비 +0.285714분, 연장 출전 3분|{"as_of":"2026-11-21T03:00:00+00:00","game_id":"S11","player_id":"A3","published_at":"2026-11-21T03:00:00+00:00","source":"synthetic-verified-box-v3","team_id":"A"}|
|A4|28.0|31.285714285714285|28.285714285714285|3.0|0.2857142857142847|정규시간 계획 대비 +0.285714분, 연장 출전 3분|{"as_of":"2026-11-21T03:00:00+00:00","game_id":"S11","player_id":"A4","published_at":"2026-11-21T03:00:00+00:00","source":"synthetic-verified-box-v3","team_id":"A"}|
|A5|28.0|31.285714285714285|28.285714285714285|3.0|0.2857142857142847|정규시간 계획 대비 +0.285714분, 연장 출전 3분|{"as_of":"2026-11-21T03:00:00+00:00","game_id":"S11","player_id":"A5","published_at":"2026-11-21T03:00:00+00:00","source":"synthetic-verified-box-v3","team_id":"A"}|
|A6|26.0|29.285714285714285|26.285714285714285|3.0|0.2857142857142847|정규시간 계획 대비 +0.285714분, 연장 출전 3분|{"as_of":"2026-11-21T03:00:00+00:00","game_id":"S11","player_id":"A6","published_at":"2026-11-21T03:00:00+00:00","source":"synthetic-verified-box-v3","team_id":"A"}|
|C7|32.0|28.57142857142857|25.57142857142857|3.0|-6.428571428571431|정규시간 계획 대비 -6.42857분, 연장 출전 3분|{"as_of":"2026-11-21T03:00:00+00:00","game_id":"S11","player_id":"C7","published_at":"2026-11-21T03:00:00+00:00","source":"synthetic-verified-box-v3","team_id":"A"}|

스태프의 경기 후 메모: [{"clock_mode":"synthetic-demo","created_at":"2026-11-21T02:55:00+00:00","event_id":1,"game_id":"S11","source":"synthetic-staff-note-v3","team_id":"A","text":"합성 스태프 메모: 출전 기록 차이를 경기 후 검토했습니다."}]

경기 후 계획 변경 메모: []

공식 가용성 기록: [{"as_of":"2026-11-20T22:00:00Z","official":true,"player_id":"A0","published_at":"2026-11-20T22:00:00+00:00","reason":null,"source":"synthetic-official-availability-v3","status":"available"}]

편차 사유는 위 기록으로부터 추정하지 않습니다.

## 데이터 한계

- 검토 기준은 사용자 설정이며 합성 데모 값은 임상 기준이 아닙니다.
- 출전량·일정 조건의 관찰입니다. 피로·부상 확률·출전 적합성·인과 사유를 산출하지 않습니다.
- 관측 부분합은 확정 합계와 다릅니다. 경기장 직선 거리는 실제 이동 경로가 아닙니다.