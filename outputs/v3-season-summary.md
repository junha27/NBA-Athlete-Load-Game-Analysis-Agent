# NBA v3 — 합성 예시

데이터 기준 시각: 2026-11-22T00:00:00+00:00

지표 계산 버전: 3.0.0 / v2 엔진 2.0.0

경기 전 확정 계획 1경기 / 직접 비교 가능 1경기 / 전원 비교 가능 0경기

선수별 정규시간을 직접 비교할 수 있는 확정 계획 경기만; 경기 수는 한 선수 이상 비교 가능 / 전원 비교 가능을 별도 표시

|선수|평균 절대 정규시간 편차(분)|분모(경기)|
|---|---|---|
|A0|4.0|1|
|A1|None|0|
|A2|0.2857142857142847|1|
|A3|0.2857142857142847|1|
|A4|0.2857142857142847|1|
|A5|0.2857142857142847|1|
|A6|0.2857142857142847|1|
|C7|6.428571428571431|1|

선수별 평균의 근거 출처: [{"denominator":1,"excluded_games":[],"mean_absolute_regulation_difference":4.0,"player_id":"A0","sources":[{"actual":{"as_of":"2026-11-21T03:00:00+00:00","game_id":"S11","player_id":"A0","published_at":"2026-11-21T03:00:00+00:00","source":"synthetic-verified-box-v3","team_id":"A"},"game_id":"S11","plan_id":"demo-A-S11","version":2}],"unit":"분"},{"denominator":0,"excluded_games":[{"game_id":"S11","player_id":"A1","reason":"정규시간·연장 분리 또는 실제 기록 미상"}],"mean_absolute_regulation_difference":null,"player_id":"A1","sources":[],"unit":"분"},{"denominator":1,"excluded_games":[],"mean_absolute_regulation_difference":0.2857142857142847,"player_id":"A2","sources":[{"actual":{"as_of":"2026-11-21T03:00:00+00:00","game_id":"S11","player_id":"A2","published_at":"2026-11-21T03:00:00+00:00","source":"synthetic-verified-box-v3","team_id":"A"},"game_id":"S11","plan_id":"demo-A-S11","version":2}],"unit":"분"},{"denominator":1,"excluded_games":[],"mean_absolute_regulation_difference":0.2857142857142847,"player_id":"A3","sources":[{"actual":{"as_of":"2026-11-21T03:00:00+00:00","game_id":"S11","player_id":"A3","published_at":"2026-11-21T03:00:00+00:00","source":"synthetic-verified-box-v3","team_id":"A"},"game_id":"S11","plan_id":"demo-A-S11","version":2}],"unit":"분"},{"denominator":1,"excluded_games":[],"mean_absolute_regulation_difference":0.2857142857142847,"player_id":"A4","sources":[{"actual":{"as_of":"2026-11-21T03:00:00+00:00","game_id":"S11","player_id":"A4","published_at":"2026-11-21T03:00:00+00:00","source":"synthetic-verified-box-v3","team_id":"A"},"game_id":"S11","plan_id":"demo-A-S11","version":2}],"unit":"분"},{"denominator":1,"excluded_games":[],"mean_absolute_regulation_difference":0.2857142857142847,"player_id":"A5","sources":[{"actual":{"as_of":"2026-11-21T03:00:00+00:00","game_id":"S11","player_id":"A5","published_at":"2026-11-21T03:00:00+00:00","source":"synthetic-verified-box-v3","team_id":"A"},"game_id":"S11","plan_id":"demo-A-S11","version":2}],"unit":"분"},{"denominator":1,"excluded_games":[],"mean_absolute_regulation_difference":0.2857142857142847,"player_id":"A6","sources":[{"actual":{"as_of":"2026-11-21T03:00:00+00:00","game_id":"S11","player_id":"A6","published_at":"2026-11-21T03:00:00+00:00","source":"synthetic-verified-box-v3","team_id":"A"},"game_id":"S11","plan_id":"demo-A-S11","version":2}],"unit":"분"},{"denominator":1,"excluded_games":[],"mean_absolute_regulation_difference":6.428571428571431,"player_id":"C7","sources":[{"actual":{"as_of":"2026-11-21T03:00:00+00:00","game_id":"S11","player_id":"C7","published_at":"2026-11-21T03:00:00+00:00","source":"synthetic-verified-box-v3","team_id":"A"},"game_id":"S11","plan_id":"demo-A-S11","version":2}],"unit":"분"}]

제외 사유: [{"game_id":"S00","player_id":null,"reason":"경기 전 확정 계획 없음"},{"game_id":"S01","player_id":null,"reason":"경기 전 확정 계획 없음"},{"game_id":"S02","player_id":null,"reason":"경기 전 확정 계획 없음"},{"game_id":"S03","player_id":null,"reason":"경기 전 확정 계획 없음"},{"game_id":"S04","player_id":null,"reason":"경기 전 확정 계획 없음"},{"game_id":"S05","player_id":null,"reason":"경기 전 확정 계획 없음"},{"game_id":"S06","player_id":null,"reason":"경기 전 확정 계획 없음"},{"game_id":"S07","player_id":null,"reason":"경기 전 확정 계획 없음"},{"game_id":"S08","player_id":null,"reason":"경기 전 확정 계획 없음"},{"game_id":"S09","player_id":null,"reason":"경기 전 확정 계획 없음"},{"game_id":"S10","player_id":null,"reason":"경기 전 확정 계획 없음"},{"game_id":"S11","player_id":"A1","reason":"정규시간·연장 분리 또는 실제 기록 미상"}]

## 데이터 한계

- 검토 기준은 사용자 설정이며 합성 데모 값은 임상 기준이 아닙니다.
- 출전량·일정 조건의 관찰입니다. 피로·부상 확률·출전 적합성·인과 사유를 산출하지 않습니다.
- 관측 부분합은 확정 합계와 다릅니다. 경기장 직선 거리는 실제 이동 경로가 아닙니다.