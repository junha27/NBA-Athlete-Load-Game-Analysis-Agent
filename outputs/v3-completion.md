# NBA Athlete Load v3 완료 기록 — 합성 예시

v1 경기 분석과 v2 시나리오 비교의 API/CLI 호환성을 유지했습니다. 공통 계산 서비스를 재사용하고 로컬 SQLite 계획 이력을 추가했습니다.

## 변경 파일

- 신규: `nba_load/plan_store.py`, `v3_models.py`, `v3_sample.py`, `v3_service.py`, `v3_demo.py`, `v3_api.py`, `v3_dashboard.py`
- 연결: `nba_load/api.py`, `cli.py`, `dashboard.py`, `v2_dashboard.py`
- 검증·문서: `tests/test_v3.py`, `tests/conftest.py`, `tests/test_v2.py`의 탭 확장 확인, `scripts/verify.py`, `README.md`, `pyproject.toml`

## 검증 결과

- **40개 통과**: 기존 28개와 v3 12개. Starlette/httpx 의존성 사용 중단 예정 경고 1건.
- 검토 기준 `<24시간`, `>=120분`의 경계, 시작/종료 간격, 종료 시각 결측, 누락과 확인된 미출전 0분을 검증했습니다.
- 동일 저장 요청의 순차·동시 재시도는 1개 버전만 생성합니다. 재시도 사이 원본 데이터가 바뀌어도 최초 응답을 유지합니다.
- 같은 기대 버전의 동시 수정은 하나만 성공하고 다른 요청은 충돌합니다. 이전 버전·입력 스냅샷과 확정 이벤트를 보존합니다.
- 명시적으로 선택한 과거 버전의 확정도 재현됩니다. 경기 시작과 같거나 이후인 확정은 리뷰에서 제외합니다. 경기 후 새 버전이 경기 전 확정 버전을 대체하지 않습니다.
- 합성 A0: 확정 계획 30분 / 실제 정규 34분 / 실제 연장 4분 / 정규시간 편차 +4분.
- 합성 A1: 실제 총계 38분만 있어 정규시간·연장·정규시간 편차는 null. 평균 절대 편차도 분모 0/null로 표시합니다.
- 실제 HTTP로 기존 경기 분석, v2 비교, v3 일정 검토·저장·재시도·확정·조회·과거 버전 재계산·리뷰·요약의 200 응답을 확인했습니다.
- Streamlit AppTest로 일정 검토→v2 비교→합성 시간 재현→30분 대안 저장·확정→같은 화면의 정규시간 +4분 표와 계획 이력 표 렌더링을 확인했습니다. Streamlit 서버 상태도 HTTP 200입니다.

## 생성 산출물

- `v3-schedule-review.md` / `.json`: 기준별 검토 목록, 관측 부분합·누락 범위·출처
- `v3-comparison.md` / `.json`: v2 서비스로 계산한 동일 일정 기준안·대안
- `v3-postgame-review.md` / `.json`: 경기 전 확정 계획과 실제 정규/연장 리뷰
- `v3-season-summary.md` / `.json`: 확정·비교 가능 경기 수, 선수별 평균 절대 편차·분모·제외 사유
- `v3-demo.sqlite3`: 변경 불가능한 입력 스냅샷, 36분 버전 1, 30분 버전 2, 버전 2 확정 이벤트, 출처가 있는 경기 후 메모
- `v3-plan-history.json`, `synthetic-v3.json`, `v3-schedule-input.json`, `v3-scenario-input.json`: 이력 및 재실행 입력
- `api-v3-review-response.json`: 실제 HTTP 리뷰 응답
- `validation.json`: 테스트·CLI·HTTP 검증 기록

## 재실행

```powershell
python -m nba_load.cli v3-demo --db outputs/v3-demo.sqlite3
python -m nba_load.cli schedule-review --input outputs/v3-schedule-input.json --data outputs/synthetic-v3.json
python -m nba_load.cli saved-review --db outputs/v3-demo.sqlite3 --data outputs/synthetic-v3.json --game-id S11 --team A --as-of 2026-11-22T00:00:00+00:00
$env:NBA_PLAN_DB = 'outputs/v3-demo.sqlite3'
python -m streamlit run nba_load/dashboard.py --global.developmentMode=false
python -m uvicorn nba_load.api:app
python scripts/verify.py
```

설치 및 현재 환경의 Python 경로는 README.md를 참조하세요. UI 데모는 **일정 검토 → S11 → 선택 경기로 v2 비교 열기 → 합성 경기 전 시각으로 데모 재현 → 새 계획 ID → 대안 저장 → 저장 버전 확정 → 아래 리뷰** 순서입니다. `synthetic-demo` 이벤트는 모의 시각임을 명시합니다. 일반 API 저장·확정은 서버 시각을 사용하며 소급 작성 시각을 받지 않습니다.

## 미검증·미구현 범위

수동 브라우저 시각 검수와 실데이터 타당성 검증은 수행하지 않았습니다. 외부 API·LLM·실데이터 연동은 없습니다. 모든 데이터와 기준 값은 합성 예시입니다. 임상 기준·피로 점수·부상 확률·출전 적합성 판단은 구현 범위에 포함하지 않습니다.
