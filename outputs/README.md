# NBA Athlete Load & Game Analysis Agent

Python 3.11 이상. 외부 API·API 키·LLM 없이 **합성 예시**를 생성하고 분석합니다.
모든 수치는 `nba_load/service.py`에서 계산하며 CLI, FastAPI, Streamlit은 같은 서비스를 사용합니다.

## 설계·요구사항·통합시험 문서

현재 v3 구현을 기준으로 다음 문서를 제공합니다. 모든 데이터·예시는 **합성 예시**입니다.

|문서|내용|
|---|---|
|[ERD 및 데이터 사전](../docs/erd.md)|실제 SQLite 4개 업무 테이블, 복합 PK/FK, 컬럼 사전, JSON 논리 구조, 인덱스·8개 불변 트리거|
|[DB 요구사항 정의서](../docs/db-requirements.md)|DB-001~024, QR-001~008, OP-001~008의 수용 기준·구현 계층·현재 상태·시험 추적|
|[통합시험 시나리오](../docs/integration-test-scenarios.md)|IT-001~024, 사전조건·절차·기대 결과·HTTP/CLI 예시·DB 확인 쿼리·증적·미실시 항목|

물리 DB 관계의 핵심은 다음과 같습니다. 경기·선수·팀은 현재 별도 SQL 마스터가 아닌 JSON 입력·스냅샷으로 관리하며, requests/notes에 존재하지 않는 FK를 표시하지 않습니다.

```mermaid
erDiagram
    versions ||--o{ confirmations : "복합 FK로 선택 버전 참조"
    versions {
        TEXT plan_id PK
        INTEGER version PK
        TEXT game_id
        TEXT team_id
        TEXT snapshot_json
        TEXT snapshot_hash
    }
    confirmations {
        INTEGER event_id PK
        TEXT plan_id FK
        INTEGER version FK
        TEXT confirmed_at
    }
    notes {
        INTEGER event_id PK
        TEXT game_id
        TEXT team_id
        TEXT source
    }
    requests {
        TEXT request_id PK
        TEXT fingerprint
        TEXT response_json
    }
```

기존 40개 자동시험 통과 기록과 각 시나리오의 근거를 연결했습니다. 전 테이블 SQL 변경 조합, 해시/엔진 오류 강제, 장애 주입·복구·부하·수동 브라우저 검수는 추가 시험 항목으로 구분했으며, 문서 작성만으로 통과 처리하지 않습니다.

문서의 링크·요구사항/시험 ID·기존 테스트 참조·물리 ERD와 실제 데모 DB의 테이블/컬럼/FK/트리거를 확인하려면 `python scripts/check_documentation.py`를 실행하세요. 결과는 [documentation-validation.json](documentation-validation.json)에 저장합니다. 런타임 시험 재실행이나 수동 시나리오 완료 판정과는 구분합니다.

## 설치와 실행

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[test]" tzdata
python -m nba_load.cli sample --output outputs/synthetic.json
python -m nba_load.cli analyze S11 --data outputs/synthetic.json --output-dir outputs
python -m uvicorn nba_load.api:app --host 127.0.0.1 --port 8000
python -m streamlit run nba_load/dashboard.py --global.developmentMode=false
python -m pytest -q
```

API: `GET /games`, `GET /games/S11/analysis`, Swagger `/docs`.
API·대시보드는 기본적으로 메모리에서 동일한 합성 데이터를 생성합니다.
파일을 사용하려면 `NBA_DATA` 환경변수를 JSON 경로로 설정하세요.
입력 스키마는 `nba_load/models.py`, 생성 예제는 `outputs/synthetic.json`입니다.
화면에서 시즌→팀→경기를 선택합니다. JSON과 Markdown 보고서에 출처·기준 시각을 보존합니다.

## 지표 정의와 시간 규칙

- 입력 검증 → 경기 결과 → 경기 전 참여량·회복 여건 → 과거 비교군 → 근거가 연결된 한국어 관찰 순서입니다.
- 경기 시작·종료·기준 시각은 UTC 오프셋이 필수입니다. IANA 경기장 시간대도 보존합니다.
- 경기 전 3·7·14일은 `[대상 시작-days, 대상 시작)` 시작 시각 범위입니다. 완료되고 기록 기준 시각이 대상 시작 전인 경기만 포함합니다. 선수 기록도 기준 시각을 따로 확인합니다. 누락 기록은 0으로 채우지 않습니다.
- 백투백은 직전 경기와 대상 경기의 시작 시각을 **대상 경기장 IANA 시간대**로 변환했을 때 달력 날짜 차이가 1일인 경우입니다. NBA의 공식 운영상 경기일 판정과 다를 수 있습니다. DST도 ZoneInfo로 처리합니다. 첫 경기의 간격·백투백은 결측입니다.
- 휴식 시간은 직전 종료→대상 시작입니다. 종료가 없으면 결측으로 두고 시작→시작 간격을 별도로 제시합니다.
- 점수 차 = 해당 팀−상대 팀. 쿼터별 득실도 같은 정의입니다. Q4와 OT는 분리합니다.
- eFG = `(FGM + 0.5 × 3PM) / FGA`. 턴오버는 선수 합계입니다.
- 포제션이 제공되면 우선 사용합니다. 없으면 `FGA - ORB + TOV + 0.44 × FTA`를 사용합니다. 이는 단순 팀 추정식입니다. 공격·수비 효율은 해당 팀 포제션당 득점·실점을 100배한 값입니다. 양 팀 포제션 평균 방식과 다릅니다. 0 또는 결측 분모는 결측입니다.
- Q4·OT 효율은 해당 기간 점수/해당 기간 포제션×100입니다. 기간 포제션이나 출전 시간이 없으면 결측이며 전체 경기 값으로 대체하지 않습니다. 현재 어댑터는 기간 포제션·선수 기간별 출전 시간을 받습니다. 원시 플레이바이플레이 파서는 구현하지 않았습니다.
- 주전 집중도 = starter 표시 선수 출전 시간 합 / 팀 전체 출전 시간 합. 주요 선수는 입력 key_player 표시로 정의합니다. 로테이션 변화는 직전 경기 대비 분 차이이며 결장 효과를 추정하지 않습니다.
- 경기장 간 거리는 좌표의 Haversine 직선 거리(지구 반경 6,371km)입니다. 실제 여정·비행 거리·이동 시간은 아닙니다.
- 비교군은 동일 팀의 과거 완료 경기 중 홈·원정 일치, 종료 기반 휴식 차이 ≤24시간, 상대 당시 승률 차이 ≤0.25를 만족하는 경기입니다. 각 비교 경기의 맥락을 그 경기 시작 전 기록으로 재계산합니다. 상대 승률은 입력 데이터에 있는 이전 경기 기준이며 전체 시즌 승률이 아닐 수 있습니다. 최소 3경기 및 완전한 참여량이 없으면 비교 결론을 보류합니다. 표본·선정 조건·제외 사유를 반환합니다.
- 실제 0은 보존합니다. 부분 합계는 결측입니다. 공식 표시와 출처·시각이 있는 경기 전 가용성 기록만 결장 사유를 노출합니다. 출전 여부는 사후 박스스코어 관찰입니다.

## 범위와 한계

합성 데이터에는 연장, 백투백, 주요 선수 결장, 출전 시간·공격 리바운드·종료 시각 누락, 홈·원정 및 중립 경기장 변경이 있습니다. 실존 팀·선수의 사실이 아닙니다.

출전 시간은 경기 참여량입니다. 개인 피로도·부상 확률·의학적 진단·복귀 시점을 계산하지 않습니다. 관찰은 인과 결론이 아니며 상대 수비·슈팅·턴오버·가용성·로테이션을 대안 설명으로 함께 제시합니다. 일정의 완전성을 보증하지 못하므로 빈 과거 기간의 0은 제공된 일정 내 0입니다.

LLM 연결은 포함하지 않았고 결정론적 한국어 보고서만 제공합니다. 공개 실데이터 연결도 없습니다. 실데이터 도입 시 제공자·URL·수집 시각·원본 버전·이용 약관·재배포 및 상업 이용 허용 범위를 문서화해야 합니다. 현재 외부 스포츠 데이터 이용 조건은 적용되지 않습니다.

## 검증

`tests/test_analysis.py`: 연장과 Q4 분리, 결측/0, 분모 0, 경기장 시간대 자정 경계 백투백, 종료 시각 대체, 사후 기록 차단, 입력 검증, API 공통 결과 일치, Streamlit 첫 진입 및 경기 선택을 검사합니다.

## v2: 로테이션 비교·시즌 추세·경기 후 리뷰

기존 `analyze` CLI와 `GET /games/{game_id}/analysis` 응답은 변경하지 않습니다.
v2의 공통 서비스는 `nba_load/v2_service.py`이며 기존 지표의 비율 계산·출처 표현을 재사용합니다.
별도의 버전 입력(`v2_models.py`)에 기존 Dataset을 `history`로 포함합니다. v1 파일은 계속 원래 경로에서 사용합니다.

### 합성 예시 생성과 CLI

```powershell
# 입력 파일, 저장된 계획, 비교·리뷰·시즌 추세의 한국어 Markdown/JSON을 모두 생성
python -m nba_load.cli v2-demo
python -m nba_load.cli scenario --input outputs/scenario-input.json --data outputs/synthetic-v2.json
python -m nba_load.cli review --input outputs/review-plan.json --data outputs/synthetic-v2.json --game-id S11 --as-of 2026-11-22T00:00:00+00:00
python -m nba_load.cli trends --data outputs/synthetic-v2.json --season 2026-27 --team A --as-of 2026-11-22T00:00:00+00:00
python -m pytest -q
python scripts/verify.py
```

산출물: `outputs/scenario-comparison.{json,md}`, `postgame-review.{json,md}`, `season-trends.{json,md}`.
추가로 정규시간 분포를 완전히 비교할 수 있는 S09 대안 리뷰 `postgame-review-complete.{json,md}`와 입력 `review-plan-complete.json`도 생성합니다. S11 예시는 일부 연장 분리가 미상인 경우를 보여줍니다.
`scenario-input.json`은 기준안·대안과 기준 시각을 보존하는 계획 파일입니다. 리뷰에는 `review-plan.json`에 저장된 S11 경기 전 계획을 사용합니다. `--plan alternative`로 대안을 리뷰할 수 있습니다. `--output-dir`로 별도 저장소를 지정할 수 있습니다.

대시보드에는 **경기 분석 / 시즌 추세 / 로테이션 비교** 탭이 있습니다. 시즌·팀을 선택하고 로테이션 탭에서 향후 1~3경기를 고른 뒤 **합성 기준안·대안 불러오기**를 누르면 비교가 즉시 표시됩니다. JSON 편집으로 각 경기의 `minutes`와 선발·벤치 `role`을 변경하면 다시 검증·계산합니다. 입력 계획은 다운로드하여 보존하고 리뷰 영역에 업로드할 수 있습니다. 기본 리뷰는 합성 S11 계획입니다. 시즌 추세는 선택한 시즌·팀의 경기 소속으로 표시하며 player_id로 이전 소속의 출전 시간도 합칩니다.

### API 및 입력 예시

```powershell
python -m uvicorn nba_load.api:app --host 127.0.0.1 --port 8000
Invoke-RestMethod -Uri http://127.0.0.1:8000/scenarios/compare -Method Post -ContentType 'application/json; charset=utf-8' -InFile outputs/scenario-input.json
```

기본 v2 API와 화면은 `demo_data()`의 동일한 합성 입력을 사용합니다. 파일 입력은 `$env:NBA_V2_DATA='outputs/synthetic-v2.json'`로 지정합니다. 기존 v1의 `NBA_DATA` 설정과 독립적입니다.

최소 1경기 요청 예시(모든 등록 선수는 0분 계획도 명시):

```json
{
  "team_id": "A",
  "cutoff": "2026-11-21T23:00:00+00:00",
  "baseline": {
    "name": "기준안", "source": "synthetic-coaching-plan-v2",
    "games": [{"game_id": "F01", "players": [
      {"player_id":"A0","minutes":36,"role":"starter"},
      {"player_id":"A1","minutes":34,"role":"starter"},
      {"player_id":"A2","minutes":32,"role":"starter"},
      {"player_id":"A3","minutes":30,"role":"starter"},
      {"player_id":"A4","minutes":28,"role":"starter"},
      {"player_id":"A5","minutes":28,"role":"bench"},
      {"player_id":"A6","minutes":26,"role":"bench"},
      {"player_id":"C7","minutes":26,"role":"bench"}
    ]}]
  },
  "alternative": {
    "name": "대안", "source": "synthetic-coaching-plan-v2",
    "games": [{"game_id": "F01", "players": [
      {"player_id":"A0","minutes":30,"role":"starter"},
      {"player_id":"A1","minutes":34,"role":"starter"},
      {"player_id":"A2","minutes":32,"role":"starter"},
      {"player_id":"A3","minutes":30,"role":"starter"},
      {"player_id":"A4","minutes":28,"role":"starter"},
      {"player_id":"A5","minutes":28,"role":"bench"},
      {"player_id":"A6","minutes":26,"role":"bench"},
      {"player_id":"C7","minutes":32,"role":"bench"}
    ]}]
  }
}
```

`POST /scenarios/compare`은 `valid`, `validation_errors`, `rows`, `games`, `excluded_records`, `availability`를 반환합니다. 범위·형식 오류(음수, 48분 초과, NaN, 시각 오프셋 누락)는 HTTP 422의 `detail.loc`로 위치를 알립니다. 합계 불일치·중복·미등록·누락 선수·일정 불일치 등 의미 검증은 HTTP 200, `valid:false`와 수정할 `path`로 반환합니다. 정상 요청의 각 경기 합계는 240분입니다. OT 시간은 과거 실제 기록에만 포함합니다. 사용자 설정 선발·벤치 구분으로 벤치 시간을 계산하며 실제 박스스코어의 선발 표시로 계획을 바꾸지 않습니다.

### v2 시간·누적·누락 규칙

- `cutoff`은 첫 시나리오 경기 시작보다 앞서야 하며 데모는 시작 1시간 전입니다. 계획은 이 기준 시각을 고정합니다. 미래 일정의 `end`는 정규시간 경기의 가정된 종료 시각입니다. 실경기 종료나 승패를 예측하는 값이 아닙니다.
- 각 시나리오 경기의 가정된 **종료 시점**에서 `[종료-days, 종료]`에 시작한 경기의 3·7·14일 출전 시간을 합칩니다. v1의 경기 전 시작 시점 평가와 평가 시점이 다릅니다. 두 번째 경기에는 첫 경기 계획을 반영하며, 창 밖으로 빠진 실제/예정 경기는 제외합니다.
- 실제 기록은 `actuals`의 경기 ID와 Box로 연결합니다. Box의 `as_of`는 해당 버전의 기록 시각이고 `published_at`은 공개 시각입니다. 경기 시작·확인 가능한 종료가 기준 시각을 넘지 않고 기록 시각과 공개 시각도 모두 기준 시각 이내인 버전만 선택합니다. 종료가 누락되면 사후 박스스코어 기록 시각을 통해 확인하되 종료 기반 휴식 시간은 추정하지 않습니다.
- 정정은 원본을 덮어쓰지 않고 같은 경기·선수의 새 버전으로 추가합니다. 당시 공개된 버전 중 공개 시각→기록 시각→입력 순서가 마지막인 버전을 선택합니다. 늦은 정정은 제외 목록에 남기고 이전의 적격 버전을 사용합니다. 공개 시각을 모르면 당시 알려진 기록으로 취급하지 않습니다. 가용성도 기록·공개 시각을 확인하며 부적격 기록의 결장 사유는 노출하지 않습니다.
- 회원 등록(`roster`)은 `[start,end)` 기간입니다. 팀 이동 후에도 같은 player_id의 모든 소속 경기 참여량을 이어 합칩니다. 팀 로테이션과 실제 기록 분포는 해당 경기 team_id를 기준으로 처리합니다. 등록 기간이 겹치면 입력 오류입니다.
- 각 창에 `actual_observed_minutes`(관측된 부분합), `assumed_minutes`(계획), `total_minutes`, `actual_evidence`, `missing`, `outside_coverage`, 관측 범위가 있습니다. 누락·미공개·등록 이전 이력 불명·관측 범위 밖이면 총계를 `null`로 둡니다. `played:false`가 확인되면 0분으로 반영합니다. 실제 출전 시간이 미상일 때 0으로 대체하지 않습니다. `assumption_difference`는 실제 이력이 불완전해도 계산 가능한 계획 가정의 차이이며 총량의 차이와 구분합니다.
- 팀 일정의 백투백은 v1과 동일하게 대상 경기장 시간대로 두 시작 시각을 바꾼 달력 날짜 차이 1일입니다. `start_gap_hours`는 시작 간격이며 휴식·이동 시간과 다릅니다.
- 시즌 추세는 요청한 보고서 `as_of`까지 공개된 실제 버전을 이용한 회고 추세입니다. 이를 경기 전 지식으로 해석하지 않습니다. 경기 전 재현은 고정 `cutoff` 시나리오 경로를 사용하세요.
- 리뷰는 저장된 정규시간 계획과 실제 **정규시간**만 직접 비교합니다. 실제 OT1…OTn 시간이 모두 있으면 총계에서 빼서 정규시간을 구합니다. 연장이 없으면 총계=정규시간, OT=0입니다. OT 분리가 불가능하면 해당 선수의 정규시간 차이는 null입니다. 팀 실제 분포의 분모가 불완전하면 실제 점유율·점유율 차이도 비웁니다. 벤치 분류는 저장 계획을 사용합니다.
- 보고서마다 데이터 기준 시각, 계획 기준 시각(리뷰), 지표 계산 버전 2.0.0, 입력·설정 SHA256, 출처, 비교 규칙과 표본 수를 보존합니다. 난수·현재 시각·외부 API·LLM을 사용하지 않아 동일 입력과 설정에서 같은 결과를 냅니다.

합성 v2 데이터는 A7의 A→B 이동, C7 신규 등록, 원본/늦은 정정, 공개 시각 미상, 연장 분리 미상, 백투백 미래 일정과 결장 리뷰를 포함합니다. 합성 주전 A는 player_id `A0`를 뜻하며 실존 인물과 관련 없습니다. 의료 판정·피로 점수·부상 확률·복귀·경기 결과 예측은 구현하지 않습니다. 실데이터 연동은 여전히 미구현입니다.

### 이 작업 환경에서 바로 재실행

검증 환경은 Python 3.14이며 의존성은 프로젝트의 `work/deps`에 설치되어 있습니다. Python이 PATH에 없는 현재 환경에서는 다음과 같이 실행할 수 있습니다. 새 환경에서는 앞의 표준 venv 설치 명령을 사용하세요.

```powershell
$nbaPython = 'C:\Users\정준하\AppData\Local\Programs\Python\Python314\python.exe'
$env:PYTHONPATH = 'work\deps;.'
& $nbaPython -m nba_load.cli v2-demo
& $nbaPython -m streamlit run nba_load/dashboard.py --global.developmentMode=false
& $nbaPython scripts/verify.py
```

최종 검증: 기존 8개+추가 20개로 **28 passed**, 의존성 사용 중단 예정 경고 1건. 실제 HTTP GET 기존 분석/POST 시나리오 비교/Streamlit 상태 확인은 모두 200입니다. Streamlit AppTest로 새 탭 이름, 시즌 표, 예시 버튼 클릭, A0 −6분 비교 표와 리뷰 표의 렌더링 상태를 확인했습니다. 수동 브라우저 시각 검수는 별도로 수행하지 않았습니다. 검증 서버는 확인 후 종료합니다. 상세 실행 결과는 `outputs/validation.json`입니다.

## v3: 일정 검토 → 비교 → 버전 저장·확정 → 경기 후 리뷰

v1 경기 분석, v2 시나리오 비교 API/CLI를 유지합니다. v3는 `v3_service.py`에서 v1의 직선 거리·출처 표현과 v2의 시점별 기록 선택·누적 창·일정 간격·로테이션 비교·정규시간/연장 분리·리뷰를 재사용합니다. 계획 이력은 `plan_store.py`의 로컬 SQLite에 저장합니다. 계산 버전은 3.0.0, 재사용한 v2 엔진 버전은 2.0.0입니다.

### 실행과 내보내기

```powershell
# 기존 설치 명령을 사용합니다. 추가 패키지는 없습니다.
python -m nba_load.cli v3-demo --db outputs/v3-demo.sqlite3
python -m nba_load.cli schedule-review --input outputs/v3-schedule-input.json --data outputs/synthetic-v3.json
python -m nba_load.cli saved-review --db outputs/v3-demo.sqlite3 --data outputs/synthetic-v3.json --game-id S11 --team A --as-of 2026-11-22T00:00:00+00:00
python -m nba_load.cli plan-summary --db outputs/v3-demo.sqlite3 --data outputs/synthetic-v3.json --season 2026-27 --team A --as-of 2026-11-22T00:00:00+00:00
python -m pytest -q
python scripts/verify.py
```

각 내보내기는 `--output-dir`를 지원하며 한국어 Markdown과 JSON을 함께 저장합니다. `v3-demo`는 입력·두 계획 비교·일정 검토·확정 계획 리뷰·시즌 요약·계획 이력과 재실행 가능한 SQLite DB를 생성합니다. 재실행해도 같은 데모 요청 키로 버전이나 확정 이벤트를 추가하지 않습니다.

현재 작업 환경에서는 앞의 `$nbaPython` 및 `PYTHONPATH` 설정 후 `& $nbaPython -m nba_load.cli v3-demo --db outputs/v3-demo.sqlite3` 또는 `& $nbaPython scripts/verify.py`를 사용하세요.

### 화면 데모 순서

```powershell
# 위 CLI 데모의 DB 이력을 화면에서도 조회하려면 실행 전에 설정
$env:NBA_PLAN_DB = 'outputs/v3-demo.sqlite3'
python -m streamlit run nba_load/dashboard.py --global.developmentMode=false
```

1. 시즌 `2026-27`, 팀 `A` → **일정 검토** 탭을 엽니다. 기간과 데이터 기준 시각, `실제 종료 후 24시간 미만`, `선수별 경기 전 7일 120분 이상`을 직접 편집합니다. 두 숫자는 **합성 데모용 기준**이며 임상 기준이 아닙니다.
2. 검토 경기 `S11`을 선택하고 **선택 경기로 v2 비교 열기**를 누릅니다. 같은 탭에 v2 공통 서비스의 기준안·대안이 나타나고 기존 **로테이션 비교** 탭의 JSON에도 연결됩니다.
3. 빈 DB에서 새 흐름을 시연하려면 계획 ID를 `screen-A-S11`처럼 새 이름으로 지정합니다. **합성 경기 전 시각으로 데모 재현**을 체크하고, 선택 계획 `alternative`의 A0 30분을 확인합니다. **선택 계획 새 버전으로 저장** → **저장된 버전 확정**을 누릅니다. 기본의 실제 서버 시각 모드로 과거 경기를 지금 확정하면 경기 전 계획으로 인정하지 않습니다.
4. 바로 아래 같은 경기 리뷰에서 A0 **계획 30 / 정규 34 / 연장 4 / 정규시간 편차 +4분**을 확인합니다. A1은 총 38분만 있어 정규시간·연장·편차를 비웁니다. 분리되지 않은 시간을 추정해 채우지 않습니다.
5. **계획 이력** 탭에서 버전·확정 이벤트·입력 해시를 조회하고 저장 스냅샷으로 과거 버전을 재계산합니다. 같은 화면에서 실제 리뷰, 선수별 평균 절대 편차, 분모와 제외 사유를 봅니다. 경기 후 스태프 메모는 출처를 직접 입력하며 기록에서 사유를 추정하지 않습니다.

기존 **로테이션 비교** 탭에서도 **선택 계획을 SQLite 이력으로 저장·확정** 영역을 열어 동일 저장 서비스를 사용할 수 있습니다. 사용자 계획 입력은 모든 등록 선수의 0~48분, 팀 합계 240분이라는 v2 검증을 그대로 적용합니다.

### 검토 기준과 시간 규칙

- 검토 입력: 시즌, 팀, 기간 시작/종료(오프셋 포함), 데이터 기준 시각, `rest_lt_hours`, `player_minutes7_ge`. 화면의 기간 날짜는 UTC 기준이며 양 끝을 포함합니다. 데이터 기준 시각은 ISO 8601 오프셋을 입력합니다.
- 경기별 계산 기준 시각은 `min(보고서 기준 시각, 해당 경기 시작 직전)`입니다. 해당 경기 결과·늦게 공개된 정정·가용성 기록은 경기 전 값에 포함하지 않습니다.
- 7일은 경기 시작 기준 `[시작-7일, 시작)`입니다. 현재 등록 선수별로 v2 시점 스냅샷을 사용하고 팀 이동 이전 동일 player_id의 참여량도 합칩니다. 팀 합계 120분이 아니라 **한 명 이상 선수의 7일 출전량이 사용자 값 이상인지** 평가합니다. 선수별 값·단위·근거·표본 경기 수·관측 범위도 반환합니다.
- 직전 종료 규칙은 **실제 이전 경기 종료→대상 시작** 간격에 `<`를 적용합니다. 24시간은 `24시간 미만`에 해당하지 않습니다. 시작→시작 간격과 별도로 표시하며 실제 종료 기록이 없거나 당시 확인할 수 없으면 판정 보류입니다. 예정 종료 시각으로 대체하지 않습니다.
- 출전 기준은 `>=`입니다. 120분은 `120분 이상`에 해당합니다. 기록이 불완전하면 관측 부분합을 표시하고 확정 합계는 null, 판정은 보류입니다. 확인된 미출전 기록만 0분으로 처리합니다.
- 각 기준은 `기준 해당 / 미해당 / 판정 보류`입니다. 경기 전체는 어느 기준이라도 해당하면 해당, 해당은 없고 보류가 하나라도 있으면 보류, 모두 미해당이면 미해당입니다. 출전량 기준 내부에서도 선수별 판정을 같은 방식으로 묶습니다.
- 경기장 좌표는 별도 `venues`의 출처와 공개 시각을 확인합니다. 당시 알려진 좌표가 모두 있을 때 v1 Haversine 직선 거리(km)를 계산하며 실제 이동 경로를 뜻하지 않습니다. 백투백은 기존 대상 경기장 시간대의 달력 날짜 규칙입니다.

일정 검토 API 입력 예시는 `outputs/v3-schedule-input.json`에 생성됩니다.

```json
{
  "season":"2026-27", "team_id":"A",
  "period_start":"2026-11-13T00:00:00+00:00",
  "period_end":"2026-11-22T00:00:00+00:00",
  "as_of":"2026-11-22T00:00:00+00:00",
  "rules":{"rest_lt_hours":24,"player_minutes7_ge":120,"label":"합성 데모용 기준"}
}
```

### SQLite와 API 계약

환경 변수: `NBA_PLAN_DB`(기본 `work/plans.sqlite3`), `NBA_V3_DATA`(기본 v3 합성 입력). v1 `NBA_DATA`, v2 `NBA_V2_DATA`는 계속 독립적으로 동작합니다. DB 경로가 다른 화면·API는 이력을 공유하지 않으므로 동일 파일을 지정하세요.

|방법|경로|기능|
|---|---|---|
|POST|`/schedule/review`|사용자 기준 일정 검토|
|POST|`/plans`|선택 계획의 새 버전 저장|
|GET|`/plans?team=A`|버전·확정 이력 목록|
|GET|`/plans/{plan_id}`|계획별 이력|
|POST|`/plans/{plan_id}/confirm`|선택 버전 확정 이벤트 추가|
|GET|`/plans/{plan_id}/versions/{version}/recalculate`|고정 스냅샷으로 v2 재계산|
|GET|`/games/{game_id}/plan-review?team=A&as_of=...`|경기 전 확정 계획 대비 실제|
|GET|`/seasons/{season}/plan-summary?team=A&as_of=...`|평균 절대 편차·분모·제외 사유|
|POST|`/games/{game_id}/review-notes`|출처가 있는 수동 스태프 메모|
|POST|`/demo/v3`|고정된 합성 시간으로 버전 1→2→확정→리뷰 재현|

```json
{
  "request_id":"save-A-S11-v1", "plan_id":"staff-A-S11",
  "expected_version":0, "game_id":"S11", "selected":"alternative",
  "scenario":"이 값에는 v3-scenario-input.json의 전체 JSON 객체를 넣습니다",
  "memo":"스태프가 선택한 30분 대안"
}
```

`scenario`는 문자열이 아닌 실제 v2 CompareRequest 객체입니다. 저장 응답은 계획 ID·버전·서버 작성 시각·데이터 기준 시각·입력 해시·계산 버전을 포함합니다. 조회에는 선수별 예정 시간·선발/벤치·메모·출처 참조가 있습니다. 확정 요청 예시:

```json
{"request_id":"confirm-A-S11-v1","version":1,"expected_version":1,"memo":"버전 1 확정"}
```

- 버전은 `(plan_id,version)`으로 보존하며 수정은 append만 합니다. `expected_version=0`은 새 계획이고 이후 수정에는 현재 최신 버전을 지정합니다. 확정은 `version`으로 어떤 버전을 선택했는지 명시하고 `expected_version`으로 편집 충돌을 확인합니다. 과거 버전을 선택하는 것도 명시적으로 가능합니다.
- `BEGIN IMMEDIATE` 트랜잭션에서 기대 버전과 현재 버전을 확인합니다. 두 수정이 같은 기대 버전으로 경쟁하면 하나만 저장하고 다른 요청은 HTTP 409입니다. 기존 버전은 남습니다. UI는 최신 버전을 확인한 뒤 기대 버전을 다시 입력하여 재시도할 수 있습니다.
- `request_id`는 저장·확정·메모 전체에서 유일한 재시도 키입니다. 같은 클라이언트 요청의 재시도는 원래 응답과 처음 저장한 입력 스냅샷을 사용하며 버전/이벤트를 추가하지 않습니다. 재시도 사이 서버의 원본 데이터가 갱신되어도 처음 응답을 유지합니다. 같은 키로 다른 요청 내용을 보내면 409입니다. 경로/데이터 오류는 404/422입니다.
- 입력 전체와 시나리오를 각 버전에 보존하고 SHA256을 확인합니다. 버전·확정·메모·요청 로그에는 UPDATE/DELETE 방지 트리거를 적용합니다. 재계산 엔진 버전이 맞지 않으면 조용히 다른 계산을 하지 않고 오류를 반환합니다. DB 파일 자체에 관리자 권한으로 접근하는 사용자에 대한 인증·위변조 방지 서비스는 아닙니다.
- 일반 저장·확정·메모 시각은 서버가 기록하며 API가 임의 작성/확정 시각을 받지 않습니다. 데모 엔드포인트와 화면의 명시적 **합성 시간 재현**만 고정된 모의 시간을 사용하고 모든 이벤트에 `clock_mode=synthetic-demo`를 남깁니다. 과거 실무 승인을 소급 생성하는 기능이 아닙니다.
- 리뷰 선택은 `작성 시각 < 실제 경기 시작`, `확정 시각 < 실제 경기 시작`, `확정 시각 <= 리뷰 기준 시각`을 모두 만족하는 확정 이벤트 중 가장 최근 것입니다. 새 초안이나 경기 시작 이후 확정은 이 선택을 바꾸지 않습니다. 시작 시각과 정확히 같은 확정도 제외합니다. 적격 확정이 없으면 **경기 전 확정 계획 없음**과 실제 기록만 표시합니다.
- 계획은 저장 스냅샷에서, 실제는 리뷰 기준 시각의 새 기록에서 가져옵니다. 총 38분만 있는 연장 경기는 정규시간 차이를 비우고, 기간별 기록으로 OT 4분이 확인되면 정규 34분을 구합니다. 30분 계획과 비교한 편차는 +4분입니다.
- 시즌 요약의 대상은 입력 내 해당 시즌·팀의 실제 경기 중 보고서 기준 시각 전에 시작한 경기입니다. 확정 계획 경기 수, 한 선수 이상 비교 가능 경기 수, 전원 비교 가능 경기 수를 구분합니다. 선수별 평균 절대 편차는 직접 비교 가능한 정규시간 경기만 분모에 넣고 0건은 null/분모 0으로 표시합니다. 각 값의 실제 기록·확정 버전 출처와 제외 사유를 공개합니다.
- 실제 종료 후 작성된 계획 변경 메모와 수동 메모는 출처·작성 시각과 함께 별도로 표시합니다. 공식 가용성은 기록·공개 시각을 확인해 표시합니다. 출전 편차의 사유를 자동 추정하지 않습니다.

### v3 검증과 범위

최종 결과: **40 passed**(기존 28개 + v3 12개), 의존성 경고 1건. 실제 HTTP 기존 GET·v2 POST·v3 일정 검토·저장/재시도/확정/조회/재계산·리뷰·요약과 Streamlit 상태는 모두 200입니다. Streamlit AppTest로 일정 검토→v2 비교→30분 계획 저장·확정→정규 34·연장 4·편차 +4 표시를 실제 렌더링해 확인했습니다. 수동 브라우저 시각 검수와 실데이터 검증은 미실시입니다. 검증 서버는 확인 후 종료합니다.

기존 28개에 일정 기준 경계값, 시작/종료 구분, 누락/0, 요청 재시도·동시 수정·불변 스냅샷 재계산, 시작과 같거나 늦은 확정 배제, 30/34/4 사례, 평균의 분모·제외 사유, API 및 Streamlit 전체 데모 흐름 테스트를 추가했습니다. 실제 HTTP 호출·CLI 산출물까지 `scripts/verify.py`로 재검증합니다. 상세 결과는 `outputs/validation.json`입니다.

모든 입력·보고서·화면은 합성 예시입니다. 외부 API·LLM·실데이터 연결·임상 기준·피로 점수·부상 확률·출전 적합성 판단은 포함하지 않습니다. 현재 단일 로컬 SQLite 서비스이며 사용자 인증·권한 관리·다중 서버 배포는 구현하지 않았습니다.
