# 통합시험 시나리오

문서 버전: 1.0 · 작성일: 2026-12-11 · 대상 코드 기준: v3 / 커밋 `171b90d`

모든 선수·경기·기준은 **합성 예시**입니다. [DB 요구사항](db-requirements.md)의 ID와 [ERD](erd.md)의 저장 구조에 따라 UI → 공통 서비스 → API/SQLite → 보고서를 검증합니다.

## 1. 시험 목적과 판정 방식

주 경로는 **일정 검토 → 기준안/대안 비교 → 버전 저장 → 확정 → 경기 후 실제 정규/연장 리뷰 → 시즌 요약/내보내기**입니다. v1·v2 호환성, 누락·시점·이력 보존을 함께 확인합니다.

- 각 시나리오의 모든 기대 결과와 DB 상태가 맞으면 PASS, 하나라도 다르면 FAIL입니다.
- 사전조건이 준비되지 않으면 BLOCKED, 실행하지 않았으면 NOT RUN입니다.
- “자동 근거”는 이미 있는 pytest/HTTP 검증의 연결입니다. 시나리오 전체를 이번 문서 작성 중 새로 수동 실행했다는 뜻이 아닙니다.
- 기존 기록: [validation.json](../outputs/validation.json)의 pytest **40 passed, 1 warning** 및 실제 HTTP 200 기록. 24개 시나리오와 자동 테스트 40개는 일대일 관계가 아닙니다.
- 수동 브라우저 시각 검수, 복구·부하·장애 주입 시험은 별도 실행 결과가 없으므로 NOT RUN으로 둡니다.

## 2. 시험 환경·데이터·격리

|항목|조건|
|---|---|
|런타임|Python 3.11 이상. 기존 검증 환경 3.14|
|구성|FastAPI, Streamlit, 공통 서비스, SQLite, pytest, httpx|
|외부 의존|스포츠 API·LLM·실데이터 없이 실행|
|입력|`synthetic-v3.json`, v2/v3 시나리오·검토 입력 JSON|
|주 경기|S11, 팀 A, player_id A0·A1|
|경기 시작|2026-11-21 00:00:00 UTC|
|계획 기준 시각|2026-11-20 23:00:00 UTC|
|합성 버전 작성|v1 23:05, v2 23:10, v2 확정 23:15 UTC|
|리뷰 기준 시각|2026-11-22 00:00:00 UTC|
|정상 기대값|A0 기준 36 → 대안/확정 30, 실제 총 38 = 정규 34 + OT 4, 편차 +4|
|불완전 기대값|A1 실제 총 38, 기간 분리 미상 → 정규/OT/편차 null|
|DB 격리|실제 사용자 DB가 아닌 새 `work/` 시험 DB 사용. 기존 이력 삭제 금지|

설치와 현 환경의 Python 경로는 [README](../README.md)를 따릅니다. 기본 준비 명령:

```powershell
python -m pip install -e ".[test]"
python -m nba_load.cli v3-demo --db work/integration-demo.sqlite3
python -m pytest -q
python scripts/verify.py
```

위 CLI 데모는 합성 모의 시계로 2개 버전과 1개 확정 이벤트를 생성합니다. 같은 DB로 재실행해도 데모 이벤트가 늘지 않아야 합니다. 새 수동 시험 실행은 새 파일명으로 격리하세요.

API와 Streamlit을 실행하는 각 터미널에 같은 DB/입력 경로를 지정합니다.

```powershell
$env:NBA_PLAN_DB = 'work/integration-api.sqlite3'
$env:NBA_V3_DATA = 'outputs/synthetic-v3.json'
python -m uvicorn nba_load.api:app --host 127.0.0.1 --port 8000
# 별도 터미널에서도 위 두 환경 변수를 동일하게 설정
python -m streamlit run nba_load/dashboard.py --global.developmentMode=false
```

과거 S11 계획을 일반 API로 지금 확정하면 경기 전 확정으로 인정하지 않습니다. 모의 시각이 필요한 경우에만 명시적 `/demo/v3` 또는 UI 합성 시간 재현을 사용합니다. 일반 요청에 작성·확정 시각을 임의로 넣지 않습니다.

## 3. 정상 경로 HTTP 실행 예시

```powershell
$nbaBaseUrl = 'http://127.0.0.1:8000'
# 사용자 기준 일정 검토
Invoke-RestMethod "$nbaBaseUrl/schedule/review" -Method Post -ContentType 'application/json; charset=utf-8' -InFile outputs/v3-schedule-input.json
# v2 공통 비교
Invoke-RestMethod "$nbaBaseUrl/scenarios/compare" -Method Post -ContentType 'application/json; charset=utf-8' -InFile outputs/v3-scenario-input.json
# 고정 모의 시각으로 저장·확정된 데모 구성
Invoke-RestMethod "$nbaBaseUrl/demo/v3" -Method Post -ContentType 'application/json' -Body '{}'
Invoke-RestMethod "$nbaBaseUrl/plans/demo-A-S11"
$nbaAsOf = [uri]::EscapeDataString('2026-11-22T00:00:00+00:00')
Invoke-RestMethod "$nbaBaseUrl/games/S11/plan-review?team=A&as_of=$nbaAsOf"
Invoke-RestMethod "$nbaBaseUrl/seasons/2026-27/plan-summary?team=A&as_of=$nbaAsOf"
```

일반 API 저장·재시도 예시(서버 현재 시각을 사용하므로 S11의 경기 전 승인으로 취급하지 않음):

```powershell
$nbaScenario = Get-Content outputs/v3-scenario-input.json -Raw -Encoding utf8 | ConvertFrom-Json
$nbaSave = @{
  request_id='it-save-001'; plan_id='it-A-S11'; expected_version=0
  game_id='S11'; selected='alternative'; scenario=$nbaScenario; memo='합성 통합시험 저장'
} | ConvertTo-Json -Depth 30
Invoke-RestMethod "$nbaBaseUrl/plans" -Method Post -ContentType 'application/json; charset=utf-8' -Body ([Text.Encoding]::UTF8.GetBytes($nbaSave))
# 동일 본문·동일 request_id로 반복하여 응답과 버전 수 비교
Invoke-RestMethod "$nbaBaseUrl/plans" -Method Post -ContentType 'application/json; charset=utf-8' -Body ([Text.Encoding]::UTF8.GetBytes($nbaSave))
$nbaConfirm = @{request_id='it-confirm-001'; version=1; expected_version=1; memo='합성 확정'} | ConvertTo-Json
Invoke-RestMethod "$nbaBaseUrl/plans/it-A-S11/confirm" -Method Post -ContentType 'application/json; charset=utf-8' -Body ([Text.Encoding]::UTF8.GetBytes($nbaConfirm))
```

## 4. 시나리오 상세

### IT-001 — 시즌 일정 검토와 비교 진입

- 요구: DB-023, QR-001/004/006.
- 사전조건: v3 합성 데이터, 팀 A, 2026-27, 11/13~11/22 UTC, 데이터 as_of=11/22.
- 절차: `/schedule/review` 호출 → UI 일정 검토 탭에서 동일 기간 선택 → S11 선택 → “선택 경기로 v2 비교 열기”.
- 기대: 경기별 종료 간격·시작 간격·백투백·직선 거리와 단위, 선수별 7일 값, 기준 시각·출처 표시. 합성/데모 기준 문구 표시. 같은 경기의 기준안·대안으로 연결. 좌표가 없으면 거리 null.
- 자동 근거: `test_rule_boundaries_start_vs_end_and_missing_end`, `test_streamlit_schedule_to_comparison_confirmation_and_review`; 실제 HTTP 기록.

### IT-002 — 검토 기준 경계·종료 미상·누락/0

- 요구: DB-018, QR-001~005.
- 사전조건: 격리 입력 복사본에서 직전 종료 간격을 정확히 24시간/24시간 미만으로 구성. 선수 누적을 정확히 120분으로 구성. 다른 선수/규칙 판정과 구분해 해당 기준을 직접 검사.
- 절차: rest_lt_hours=24, player_minutes7_ge=120으로 호출 → 실제 종료를 null로 변경 → 누적 창의 한 출전 시간을 null/행 누락으로 변경 → 별도 입력에서는 played=false로 설정.
- 기대: 24시간은 미해당, 120분은 해당. 종료 null이면 종료 기준만 보류, 시작 간격은 별도 유지. 불완전 창의 총계 null·관측 부분합·누락 경기/범위 표시. 미출전 확인은 0. 관측값 단위는 시간/분.
- 자동 근거: `test_rule_boundaries_start_vs_end_and_missing_end`는 GE 연산을 144/144.001분으로 검증하며 정확한 120분 수동 변형은 추가 확인 대상. `test_review_list_missing_vs_confirmed_zero`는 108분 부분합·S10 누락을 검증.

### IT-003 — 로테이션 배분과 연속 경기의 창 이동

- 요구: DB-004, QR-005.
- 절차: v2 데모 F01/F02를 비교 → A0 36→30분, C7 26→32분 확인 → 두 번째 경기의 7일 값을 첫 번째와 비교.
- 기대: 각 팀 합계 240, 해당 경기 A0 -6/C7 +6, 두 번째에는 첫 경기 예정 시간이 반영됨. 첫 창에 있던 S08은 둘째 창에서 제외. 실제/가정/차이를 구분하고 C7 이력 불완전은 null로 유지.
- 자동 근거: `test_redistribution_and_determinism`, `test_rolling_second_game_and_expiration`.

### IT-004 — 잘못된 계획 입력의 저장 차단

- 요구: DB-004.
- 절차: 음수·49분·NaN·선수 중복·미등록·누락 선수·팀 239분·다른 일정의 대안을 각각 입력. `/scenarios/compare`와 `/plans`를 구분해 호출.
- 기대: 형식/범위는 422와 위치 표시. v2 의미 오류는 200/valid:false, v3 저장은 422. versions·requests에 성공 행이 늘지 않음.
- 자동 근거: `test_semantic_validation`, `test_minutes_range`, `test_api_v2_and_invalid_fields`는 v2 차단을 검증. v3의 모든 변형에 대한 DB 미삽입 전수 확인은 추가 수동 대상.

### IT-005 — 정상 계획 버전 저장

- 요구: DB-001/002/016.
- 절차: 새 plan_id, expected_version=0, 유효한 scenario·선택 계획·메모로 POST `/plans` → GET 계획 → DB 읽기 확인.
- 기대: 버전 1, 적용 경기/팀, 분·role, 작성/기준 시각, 메모, 두 계산 버전과 스냅샷 해시 보존. 일반 clock_mode=server. 해당 성공 요청 캐시 1행. 임의 작성 시각은 입력 불가.
- 자동 근거: `test_retry_conflict_immutability_and_replay`, `test_api_routes_conflicts_no_client_backdating`; 실제 HTTP 저장 기록.

### IT-006 — 선택 버전 확정

- 요구: DB-007.
- 절차: 저장된 계획의 version과 현재 expected_version으로 confirm 호출 → 이력 확인 → 동일 요청 재전송.
- 기대: 해당 버전 FK를 가진 이벤트 추가. 버전 내용은 변경되지 않음. 동일 확정 요청은 같은 이벤트 응답이며 행 수 불변.
- 자동 근거: `test_demo_review_and_summary`의 데모 재실행, 실제 HTTP confirm. 일반 API 동일 confirm 본문 재시도 행 수의 독립 수동 확인 권장.

### IT-007 — 확정이 없거나 시작과 같거나 늦은 경우

- 요구: DB-009/010.
- 절차: 초안만 저장 후 리뷰 → 별도 모의 시계 시험에서 경기 시작 정각 및 1초 후 확정 → 리뷰 재호출.
- 기대: 모두 “경기 전 확정 계획 없음”, confirmed_plan=null, 실제는 표시하되 계획 편차 null. 늦은 확정 이벤트는 삭제하지 않고 이력에 남음.
- 자동 근거: `test_at_or_after_tip_confirmation_excluded[0]`, `[1]`. 초안만 있는 변형은 추가 수동 확인 대상.

### IT-008 — 저장 멱등성과 원본 갱신 사이 재시도

- 요구: DB-011/012.
- 절차: 같은 request_id·본문으로 순차/동시 저장 → 서버 원본 실제 기록을 갱신한 뒤 같은 클라이언트 요청 재시도.
- 기대: 모두 최초 응답과 같은 plan_id/version/created_at/hash. versions 1행과 성공 requests 1행 유지. 최초 스냅샷은 바뀌지 않음.
- 자동 근거: `test_retry_conflict_immutability_and_replay`, `test_concurrent_same_request_creates_one_version`; 실제 HTTP 동일 저장 재시도 기록.

### IT-009 — 요청 키 재사용 오류

- 요구: DB-012/013.
- 절차: 이미 성공한 request_id를 그대로 쓰되 memo 또는 선택 계획 변경 → 별도 새 키로 오래된 expected_version 저장.
- 기대: 409. 최초 응답 캐시·모든 기존 버전 보존. 실패 요청 때문에 새 버전이 생기지 않음.
- 자동 근거: `test_retry_conflict_immutability_and_replay`, `test_api_routes_conflicts_no_client_backdating`.

### IT-010 — 수정 이력·동시 수정·적용 대상 불변

- 요구: DB-001/003/013.
- 절차: 버전 1 이후 서로 다른 request_id로 expected_version=1의 두 수정 동시 실행 → 추가 요청에서 같은 plan_id의 game_id 또는 team_id 변경.
- 기대: 두 수정 중 하나만 버전 2로 성공, 나머지는 충돌. 버전 1/2 보존. 적용 경기/팀 변경은 409이며 기존 이력 불변.
- 자동 근거: `test_concurrent_edits_preserve_versions`. 적용 경기/팀 변경 거부의 독립 시험은 추가 수동 대상.

### IT-011 — 스냅샷 재계산

- 요구: DB-005/006.
- 절차: 버전 1 재계산 응답 저장 → 외부 실제 입력 파일의 과거 분 수정 → 동일 버전 재계산 → 새 버전은 별도로 저장해 비교.
- 기대: 과거 버전은 처음 입력과 같은 분석 값·해시를 반환. 새 저장은 새 스냅샷을 가질 수 있으나 옛 내용을 덮어쓰지 않음.
- 자동 근거: `test_retry_conflict_immutability_and_replay`; 실제 HTTP recalculate.

### IT-012 — 최신 버전과 확정 버전 분리

- 요구: DB-008, QR-008.
- 절차: v1 기준 36분, v2 대안 30분 저장 → expected_version=2 상태에서 명시적으로 version=1 확정.
- 기대: 리뷰는 버전 1의 36분을 사용해 A0 정규시간 34분과 -2분 비교. 최신 초안 v2를 자동 선택하지 않음.
- 자동 근거: `test_explicit_older_version_confirmation`.

### IT-013 — 경기 후 수정·확정 및 시계 위조 입력

- 요구: DB-009/016, QR-008.
- 절차: 경기 전 v2 확정 후 경기 종료 뒤 v3 저장·확정 → 리뷰. 일반 API에 created_at/confirmed_at 필드 추가. 리뷰 as_of를 이벤트 이전으로 변경.
- 기대: 경기 전 v2를 계속 비교하고 경기 후 v3는 변경 메모/이력에서만 확인. 임의 시각 필드는 422. as_of 이후 이벤트는 선택하지 않음.
- 자동 근거: `test_new_draft_and_late_confirmation_do_not_replace_pregame_version`, `test_api_routes_conflicts_no_client_backdating`. 다중 plan_id·확정 시각 동률의 event_id 선택과 as_of 경계의 독립 시험은 추가 수동 대상.

### IT-014 — 정정·공개 시각·과거 구간 결측

- 요구: DB-017/018.
- 절차: S10 A0 원본 36분과 cutoff 후 정정 40분을 함께 제공. 공개 시각 미상 또는 기록/공개 시각 중 하나가 cutoff 후인 입력으로 변경.
- 기대: 당시 적격 원본만 사용. 정정·미공개 제외 사유와 출처 보존. 가용성의 늦은 결장 사유는 경기 전 결과에 노출하지 않음. 불완전 합계는 null.
- 자동 근거: `test_missing_zero_unknown_publication_and_late_correction`, `test_both_recorded_and_published_clocks`, `test_no_future_leakage`.

### IT-015 — 팀 이동·자정·DST

- 요구: DB-019, QR-007.
- 절차: A7의 A→B 이동을 포함한 7/14일 추세 조회 → UTC 자정 경계·DST 전환 시작 시각 조합으로 백투백 확인.
- 기대: 선수 누적은 같은 ID의 두 소속 기록을 합산, 팀 로테이션에는 당시 소속만 표시. 백투백은 대상 경기장 달력 날짜 규칙을 따르고 단순 UTC 날짜 또는 경과 24시간으로 대체하지 않음.
- 자동 근거: `test_transfer_and_coverage`, `test_timezone_b2b_and_fallback`, `test_dst_calendar_rule`.

### IT-016 — 확정 30 / 정규 34 / 연장 4

- 요구: DB-020.
- 절차: `/demo/v3`로 고정 모의 시간 경로 구성 → S11 plan-review → Markdown/JSON 확인.
- 기대: A0 planned_minutes=30, total=38, regulation=34, overtime=4, regulation_difference=4. “정규시간 계획 대비 +4분, 연장 출전 4분”. 총계 38과 계획 30의 +8분으로 오표시하지 않음.
- 자동 근거: `test_demo_review_and_summary`, 실제 HTTP와 CLI 산출물.

### IT-017 — 총 38분만 있는 연장 기록

- 요구: DB-020.
- 절차: S11 A1의 total=38, period_minutes 미상 상태로 리뷰.
- 기대: regulation/overtime/regulation_difference=null, “정규시간 편차 계산 보류”. 분포 분모가 불완전하므로 팀 실제 점유율을 임의 계산하지 않음.
- 자동 근거: `test_demo_review_and_summary`, `test_ot_review_no_total_vs_regular_substitution`; 실제 HTTP 응답.

### IT-018 — 시즌 평균의 분모·제외 사유

- 요구: DB-021.
- 절차: 데모 DB로 2026-27/A 시즌 요약 요청.
- 기대: 확정 계획 1경기, 한 선수 이상 비교 가능 1경기, 전원 비교 가능 0경기. A0 평균 절대 편차 4/분모 1; A1 null/분모 0. 나머지 계획 없는 경기와 A1 분리 불가의 제외 사유, 실제/확정 버전 출처 제공.
- 자동 근거: `test_demo_review_and_summary`; 실제 HTTP summary.

### IT-019 — 메모와 공식 가용성 구분

- 요구: DB-022.
- 절차: 출처를 직접 입력한 경기 후 review-notes 저장 → 동일 요청 재시도 → 리뷰. 메모 시각이 리뷰 as_of 이후인 경우도 조회.
- 기대: 수동 메모/계획 변경 메모/공식 가용성을 별도 표시. 리뷰 시각 이후 메모는 제외. 사유 자동 생성 없음. 출처와 작성/공개 시각 보존.
- 자동 근거: `test_demo_review_and_summary`는 모의 postgame note와 공식 출처를 확인. 일반 notes API 재시도·시간 필터의 전수 조합은 추가 수동 대상.

### IT-020 — 화면 전체 흐름 및 내보내기

- 요구: DB-023.
- 절차: 일정 검토 → S11 비교 연결 → 새 plan_id → 합성 재현 모드 → alternative 저장·확정 → 같은 화면 리뷰 → 계획 이력 재계산 → CLI JSON/Markdown 생성.
- 기대: A0 30/34/4/+4와 A1 보류, DB 버전·확정 이벤트 표시. 보고서에 합성·기준 시각·버전·출처와 표가 존재. UI와 API/CLI가 같은 서비스를 호출.
- 자동 근거: `test_streamlit_schedule_to_comparison_confirmation_and_review`, `scripts/verify.py`. 수동 브라우저 레이아웃·다운로드 조작은 NOT RUN.

### IT-021 — v1·v2 회귀 호환성

- 요구: DB-024.
- 절차: 기존 analyze CLI, GET `/games/S11/analysis`, POST `/scenarios/compare`와 기존 대시보드 실행.
- 기대: 기존 분석 결과와 의미 검증 계약 유지. Q4/OT와 결측/0, 미래 기록 차단도 유지.
- 자동 근거: `tests/test_analysis.py`, `tests/test_v2.py`, `scripts/verify.py`.

### IT-022 — SQL 제약과 불변성 직접 검사

- 요구: DB-007/015.
- 사전조건: 반드시 별도 시험 DB. 앱과 같은 연결에 `PRAGMA foreign_keys=ON` 설정.
- 절차: versions UPDATE·DELETE 시도 → confirmations/notes/requests에도 반복 → 존재하지 않는 복합 버전을 참조하는 confirmations INSERT 시도.
- 기대: 변경 트리거와 FK 오류. 원본 행 수/내용 불변. FK를 끈 직접 연결이나 파일 관리자 권한까지 보호한다고 주장하지 않음.
- 자동 근거: `test_retry_conflict_immutability_and_replay`의 versions UPDATE 거부만 자동 확인. 나머지 7개 UPDATE/DELETE 조합·직접 FK INSERT는 NOT RUN.

### IT-023 — 입력 해시·계산 버전 불일치

- 요구: DB-006.
- 사전조건: 운영 DB를 수정하지 말고 조회 행의 메모리 복사본으로 강제 입력하거나 격리 테스트 하네스 사용.
- 절차: snapshot_json만 바꿔 저장 해시와 불일치 구성 → 별도 행에서 calculation_version/engine_version을 지원하지 않는 값으로 구성 → archive_inputs 실행.
- 기대: 해시/지원 엔진 오류로 중단. 잘못된 새 수치를 정상 결과로 반환하지 않음. 원본 행 보존.
- 자동 상태: 현재 자동 예외 케이스 없음, NOT RUN.

### IT-024 — 트랜잭션 실패·롤백

- 요구: DB-014.
- 사전조건: 격리 DB와 장애 주입용 테스트 하네스. 제품 코드나 실제 DB를 변경하지 않음.
- 절차: 업무 INSERT 직후 requests INSERT/COMMIT 전 예외 발생 → 조회 → 같은 요청 재시도.
- 기대: 실패 시 업무/요청 캐시 모두 0행, 재시도에서 정상 1회 반영. 실패 응답을 성공 요청으로 캐시하지 않음.
- 자동 상태: 일반 충돌 롤백은 기존 테스트로 간접 확인. 해당 지점의 장애 주입·프로세스 강제 종료·디스크 부족 시험은 NOT RUN.

## 5. DB 확인용 읽기 쿼리

```sql
SELECT plan_id, version, game_id, team_id, created_at, cutoff, selected, clock_mode
FROM versions ORDER BY plan_id, version;

SELECT event_id, plan_id, version, confirmed_at, clock_mode
FROM confirmations ORDER BY event_id;

SELECT COUNT(*) AS request_count FROM requests;
SELECT name, type FROM sqlite_master WHERE type IN ('table','index','trigger') ORDER BY type,name;
PRAGMA foreign_key_list(confirmations);
PRAGMA integrity_check;
```

기본 합성 seed만 실행한 새 DB의 기대 업무 행 수는 versions=2, confirmations=1, notes=1, requests=4입니다. 일반 저장/추가 메모 시험을 실행한 DB에는 이 숫자를 그대로 적용하지 않습니다. 내부 sqlite_sequence는 별도입니다.

## 6. 시험 결과 기록 양식과 종료 기준

|실행 ID|시나리오 ID|환경·코드 SHA|실행 시각/담당자|입력·DB 경로|실제 결과·증적|판정|결함 ID|
|---|---|---|---|---|---|---|---|
|작성 시 입력|IT-xxx|기록|기록|격리 경로 기록|응답·스크린샷·DB 조회·로그 링크|NOT RUN|해당 시 기록|

종료 기준은 P1 경로의 자동 시험 통과, 필수 수동 항목의 판정 기록, 실패 원인과 미실시 항목 공개입니다. 현재 문서의 기준선은 기존 40개 자동 시험과 HTTP 기록이며, 새로 정의한 수동/장애/복구/부하 항목이 모두 승인되었다고 간주하지 않습니다. 외부 실데이터·인증·다중 서버·백업 복구·장시간 부하 시험은 별도 계획이 필요합니다.
