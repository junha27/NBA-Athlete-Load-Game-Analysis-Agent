# NBA v2 — 합성 예시

데이터 기준 시각: 2026-11-22T00:00:00+00:00

계산 버전: 2.0.0

입력·설정 SHA256: `3c16ad0c2c5f744b5033c74da95d5c720dfbbaa84c2bd38ea3311187a27ac56e`

비교 조건: 48분 계획 대 실제 정규시간만 직접 비교; 연장은 별도; 분리 불가 시 차이 결측

표본 경기/선수 수: 8

저장된 경기 전 계획 기준 시각: 2026-11-17T23:00:00+00:00; 출처: synthetic-coaching-plan-v2

|경기|선수|계획|실제 총계|정규시간|연장|정규시간 차이|분포 차이|
|---|---|---|---|---|---|---|---|
|리뷰|A0|30|36.0|36.0|0|6.0|0.025|
|리뷰|A1|34.0|34.0|34.0|0|0.0|0.0|
|리뷰|A2|32.0|32.0|32.0|0|0.0|0.0|
|리뷰|A3|30.0|30.0|30.0|0|0.0|0.0|
|리뷰|A4|28.0|28.0|28.0|0|0.0|0.0|
|리뷰|A5|28.0|28.0|28.0|0|0.0|0.0|
|리뷰|A6|26.0|26.0|26.0|0|0.0|0.0|
|리뷰|C7|32.0|26.0|26.0|0|-6.0|-0.025|

## 근거·관측 범위·누락

전체 선수별 3·7·14일 값·공개 시각·출처·관측 범위·누락 및 제외 기록은 같은 이름의 JSON에 보존됩니다.

제외 기록: [{"game_id": "S00", "player_id": "A5", "reason": "공개 시각 불명", "recorded_at": "2026-11-01T03:00:00+00:00", "published_at": null, "source": "synthetic-generator-v1"}, {"game_id": "S10", "player_id": "A0", "reason": "기준 시각 이후 기록·공개", "recorded_at": "2026-11-25T00:00:00+00:00", "published_at": "2026-11-25T00:00:00+00:00", "source": "synthetic-correction-v2"}]

가용성: {}

팀 분포: {'planned_total': 240.0, 'actual_regulation_total': 240.0, 'complete': True, 'planned_bench_minutes': 86.0, 'actual_bench_regulation_minutes': 80.0}

- A0 출처: {'game_id': 'S09', 'player_id': 'A0', 'team_id': 'A', 'source': 'synthetic-generator-v1', 'as_of': '2026-11-18T03:00:00+00:00', 'published_at': '2026-11-18T03:00:00+00:00'}

- A1 출처: {'game_id': 'S09', 'player_id': 'A1', 'team_id': 'A', 'source': 'synthetic-generator-v1', 'as_of': '2026-11-18T03:00:00+00:00', 'published_at': '2026-11-18T03:00:00+00:00'}

- A2 출처: {'game_id': 'S09', 'player_id': 'A2', 'team_id': 'A', 'source': 'synthetic-generator-v1', 'as_of': '2026-11-18T03:00:00+00:00', 'published_at': '2026-11-18T03:00:00+00:00'}

- A3 출처: {'game_id': 'S09', 'player_id': 'A3', 'team_id': 'A', 'source': 'synthetic-generator-v1', 'as_of': '2026-11-18T03:00:00+00:00', 'published_at': '2026-11-18T03:00:00+00:00'}

- A4 출처: {'game_id': 'S09', 'player_id': 'A4', 'team_id': 'A', 'source': 'synthetic-generator-v1', 'as_of': '2026-11-18T03:00:00+00:00', 'published_at': '2026-11-18T03:00:00+00:00'}

- A5 출처: {'game_id': 'S09', 'player_id': 'A5', 'team_id': 'A', 'source': 'synthetic-generator-v1', 'as_of': '2026-11-18T03:00:00+00:00', 'published_at': '2026-11-18T03:00:00+00:00'}

- A6 출처: {'game_id': 'S09', 'player_id': 'A6', 'team_id': 'A', 'source': 'synthetic-generator-v1', 'as_of': '2026-11-18T03:00:00+00:00', 'published_at': '2026-11-18T03:00:00+00:00'}

- C7 출처: {'game_id': 'S09', 'player_id': 'C7', 'team_id': 'A', 'source': 'synthetic-generator-v1', 'as_of': '2026-11-18T03:00:00+00:00', 'published_at': '2026-11-18T03:00:00+00:00'}

## 데이터 한계

- 개인 출전량과 일정 조건만 비교합니다. 피로·부상·복귀·승패를 산출하지 않습니다.

- 일정·등록 이력이 완전하다는 입력 범위 내 분석입니다. 관측 범위 밖과 미공개 기록은 결측입니다.

- 시나리오 종료 시각은 일정의 가정이며 실제 경기 종료·이동 시간이 아닙니다.