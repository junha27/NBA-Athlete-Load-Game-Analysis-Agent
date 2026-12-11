# ERD 및 데이터 사전

문서 버전: 1.0 · 작성일: 2026-12-11 · 대상: 애플리케이션 0.3.0 / 계산 3.0.0 / v2 엔진 2.0.0

모든 예시는 **합성 예시**입니다. 이 문서는 현재 코드에 구현된 저장 구조를 설명합니다. [DB 요구사항 정의서](db-requirements.md)와 [통합시험 시나리오](integration-test-scenarios.md)를 함께 참조하세요.

## 1. 저장 경계

|구분|저장 위치|내용|실제 SQL 테이블 여부|
|---|---|---|---|
|경기·일정·선수 출전·등록·공식 가용성·경기장|합성 생성기 또는 입력 JSON|v1 Dataset, v2/v3 입력 모델|아님|
|계획 버전과 당시 입력|SQLite `versions`|계획, 선수별 배분, 시나리오, 입력 전체 스냅샷|맞음|
|계획 확정 이벤트|SQLite `confirmations`|어떤 버전을 언제 확정했는지|맞음|
|스태프 메모|SQLite `notes`|경기별 출처가 있는 수동 기록|맞음|
|재시도 처리|SQLite `requests`|요청 지문과 최초 성공 응답|맞음|
|분석 결과·보고서|서비스 반환값 및 `outputs/`|JSON·한국어 Markdown|아님|

기본 DB는 `work/plans.sqlite3`, 합성 데모 DB는 `outputs/v3-demo.sqlite3`입니다. `NBA_PLAN_DB`로 변경합니다. 경기·선수·팀 마스터를 정규화한 SQL 테이블이나 별도의 `plans` 헤더 테이블은 현재 없습니다. 계획의 논리 식별자는 `versions.plan_id`, 최신 버전은 해당 ID의 최대 `version`으로 구합니다.

## 2. 물리 ERD — 현재 SQLite

```mermaid
erDiagram
    versions ||--o{ confirmations : "선택 버전의 확정 이력"

    versions {
        TEXT plan_id PK
        INTEGER version PK
        TEXT game_id
        TEXT team_id
        TEXT created_at
        TEXT cutoff
        TEXT memo
        TEXT calculation_version
        TEXT engine_version
        TEXT snapshot_hash
        TEXT snapshot_json
        TEXT scenario_json
        TEXT selected
        TEXT allocations_json
        TEXT clock_mode
    }
    confirmations {
        INTEGER event_id PK
        TEXT plan_id FK
        INTEGER version FK
        TEXT confirmed_at
        TEXT memo
        TEXT clock_mode
    }
    notes {
        INTEGER event_id PK
        TEXT game_id
        TEXT team_id
        TEXT created_at
        TEXT text
        TEXT source
        TEXT clock_mode
    }
    requests {
        TEXT request_id PK
        TEXT fingerprint
        TEXT response_json
    }
```

`confirmations.(plan_id,version)`이 `versions.(plan_id,version)`을 참조하는 **복합 외래키 한 개**입니다. `requests`와 쓰기 대상의 연결은 JSON 응답과 애플리케이션 처리로 유지하며 SQL FK가 아닙니다. `notes.game_id/team_id`도 SQL FK가 아닙니다. `sqlite_sequence`는 AUTOINCREMENT용 SQLite 내부 테이블이므로 업무 ERD에서 제외했습니다.

## 3. 테이블 정의

### 3.1 versions — 변경 불가능한 계획 버전

|컬럼|SQLite 타입|키·NULL 제약|정의·예시|
|---|---|---|---|
|plan_id|TEXT|복합 PK, NOT NULL|논리 계획 ID. 예: `demo-A-S11`|
|version|INTEGER|복합 PK, NOT NULL|앱이 1부터 순차 부여하는 버전|
|game_id|TEXT|NOT NULL|적용 경기 ID. 예: `S11`|
|team_id|TEXT|NOT NULL|적용 팀 ID. 예: `A`|
|created_at|TEXT|NOT NULL|서버 UTC ISO 8601 작성 시각|
|cutoff|TEXT|NOT NULL|시나리오 입력 데이터 기준 시각. 오프셋 보존|
|memo|TEXT|NOT NULL|작성자가 입력한 변경 메모|
|calculation_version|TEXT|NOT NULL|v3 계산 버전. 예: `3.0.0`|
|engine_version|TEXT|NOT NULL|재사용한 v2 계산 엔진 버전. 예: `2.0.0`|
|snapshot_hash|TEXT|NOT NULL|`snapshot_json` UTF-8 바이트의 SHA256 16진 문자열|
|snapshot_json|TEXT|NOT NULL|전체 입력의 canonical JSON. 당시 계산을 재현하는 원본|
|scenario_json|TEXT|NOT NULL|기준안·대안·팀·cutoff가 들어 있는 CompareRequest JSON|
|selected|TEXT|NOT NULL|앱 허용값: `baseline`, `alternative`|
|allocations_json|TEXT|NOT NULL|선택한 적용 경기의 선수 ID·예정 분·starter/bench 배열|
|clock_mode|TEXT|NOT NULL|일반 `server`, 명시적 합성 재현 `synthetic-demo`|

앱은 같은 `plan_id`의 경기·팀 변경을 허용하지 않습니다. 각 버전은 전체 스냅샷을 별도로 갖고 스냅샷 공유 테이블은 없습니다. `snapshot_hash`는 입력 JSON만 검증하며 `scenario_json`이나 DB 전체의 전자서명은 아닙니다.

### 3.2 confirmations — 확정 이벤트

|컬럼|SQLite 타입|키·NULL 제약|정의|
|---|---|---|---|
|event_id|INTEGER|PK, AUTOINCREMENT|확정 이벤트 식별자|
|plan_id|TEXT|복합 FK, NOT NULL|확정한 계획 ID|
|version|INTEGER|복합 FK, NOT NULL|사용자가 명시적으로 선택한 버전|
|confirmed_at|TEXT|NOT NULL|서버 UTC ISO 8601 확정 시각|
|memo|TEXT|NOT NULL|확정 메모|
|clock_mode|TEXT|NOT NULL|서버 시각 또는 합성 재현 시각 구분|

한 버전에 여러 확정 이벤트가 있을 수 있습니다. 기존 이벤트를 수정해 최신 상태로 덮어쓰지 않습니다. 최신 버전과 확정 버전은 다를 수 있습니다.

### 3.3 notes — 경기 후 수동 메모

|컬럼|SQLite 타입|키·NULL 제약|정의|
|---|---|---|---|
|event_id|INTEGER|PK, AUTOINCREMENT|메모 식별자|
|game_id|TEXT|NOT NULL, SQL FK 없음|대상 경기|
|team_id|TEXT|NOT NULL, SQL FK 없음|대상 팀|
|created_at|TEXT|NOT NULL|서버 UTC ISO 8601 작성 시각|
|text|TEXT|NOT NULL|스태프가 직접 입력한 내용|
|source|TEXT|NOT NULL|작성자가 제공한 출처|
|clock_mode|TEXT|NOT NULL|서버 또는 합성 시간 구분|

API에서 입력 데이터의 경기·팀 존재를 확인합니다. 저장소 메서드 자체에는 경기 마스터 FK 검사가 없습니다. 리뷰에는 실제 종료 이후부터 리뷰 기준 시각까지의 메모만 표시하며, 종료 시각이 없으면 경기 기록의 `as_of`를 표시 범위 시작으로 사용합니다.

### 3.4 requests — 멱등성 요청 로그

|컬럼|SQLite 타입|키·NULL 제약|정의|
|---|---|---|---|
|request_id|TEXT|PK; DDL에 명시적 NOT NULL 없음|저장·확정·메모 전역에서 공유하는 클라이언트 재시도 키. 앱은 필수 비어 있지 않은 문자열 검증|
|fingerprint|TEXT|NOT NULL|operation과 클라이언트 요청 canonical JSON의 SHA256|
|response_json|TEXT|NOT NULL|최초 성공 응답. 재시도 시 동일 응답 반환|

SQLite의 일반 TEXT PK는 명시적 NOT NULL과 동일하지 않으므로, SQL에 직접 NULL을 넣는 경우까지 차단한다고 간주하면 안 됩니다. 정상 API에서는 Pydantic이 이를 차단합니다. 실패 요청은 롤백되므로 이 테이블에 실패 응답 로그가 남는 구조는 아닙니다. 별도 요청 시각·업무 엔터티 FK 컬럼도 없습니다.

## 4. 인덱스·트리거·트랜잭션

|항목|현재 구현|
|---|---|
|기본/고유 인덱스|`versions(plan_id,version)`, `requests(request_id)`의 PK 인덱스|
|업무 인덱스|`idx_versions_game ON versions(game_id,team_id)`|
|외래키|저장소 연결마다 `PRAGMA foreign_keys=ON`|
|불변 트리거|4개 테이블 각각 BEFORE UPDATE, BEFORE DELETE — 총 8개|
|트리거 이름|`immutable_{테이블}_{UPDATE 또는 DELETE}`|
|쓰기 트랜잭션|`BEGIN IMMEDIATE` → 요청 키 조회 → 업무 INSERT → requests INSERT → COMMIT|
|실패 처리|예외 시 ROLLBACK. 업무 행과 성공 응답 캐시가 함께 반영되거나 함께 취소|
|동시 수정|`expected_version`을 트랜잭션 안에서 현재 최대 버전과 비교. 불일치 시 409|
|연결 대기|`sqlite3.connect(..., timeout=10, isolation_level=None)`|
|저널 모드|앱에서 WAL을 별도로 설정하지 않음|

UPDATE/DELETE 트리거는 일반 SQL 변경 실수를 방지하지만 파일 소유자가 트리거를 제거하는 행위까지 방어하는 보안 기능은 아닙니다.

## 5. 입력 JSON의 논리 관계 — SQL 테이블과 구분

```mermaid
flowchart LR
    I["V3Data 입력 JSON"] --> H["history: v1 Dataset"]
    H --> G["경기 Game: game_id"]
    G --> B["Box: player_id / team_id"]
    I --> S["schedule: ScheduledGame"]
    I --> M["roster: Membership 기간 이력"]
    I --> A["actuals: Actual 버전 목록"]
    I --> AV["availability: 공식 기록 버전"]
    I --> V["venues: 경기별 좌표·출처"]
    A -. "game_id" .-> G
    A --> B
    S -. "game_id 일치" .-> G
    M -. "player_id로 팀 이동 연결" .-> B
    C["CompareRequest: 기준안·대안"] --> P["Plan → GamePlan → Allocation"]
    I --> SNAP["versions.snapshot_json"]
    C --> SCEN["versions.scenario_json"]
    P --> ALLOC["versions.allocations_json"]
```

|논리 객체|식별·참조|주요 시간/결측 규칙|
|---|---|---|
|Game|`game_id`, home/away|실제 start/end, 경기장 시간대, source/as_of. end는 누락 가능|
|ScheduledGame|`game_id`|start, 가정 end, published_at. 가정 end로 실제 휴식 시간을 대체하지 않음|
|Membership|player_id·team_id·기간|`[start,end)`, end=None은 종료 미정. 등록 기간 중복 금지|
|Actual|game_id·Box.player_id·기록 버전|Box.as_of와 published_at을 모두 확인. 공개 시각 미상은 경기 전 지식에서 제외|
|AvailabilityRecord|game_id·record.player_id|공식 여부·기록/공개 시각을 확인하고 미적격 사유를 추정하지 않음|
|Venue|venues의 game_id 키|좌표와 공개 시각을 확인한 직선 거리|
|Allocation|GamePlan 내 player_id|예정 minutes 0~48, role starter/bench. 선수 중복·미등록·팀 240분 불일치 거부|

선수 마스터는 별도 객체가 아니라 입력 ID와 등록 이력으로 표현합니다. 같은 player_id는 팀 이동 후에도 같은 선수로 누적하고 팀 로테이션은 경기 당시 team_id로 집계합니다.

## 6. 확정 계획 선택 규칙

1. 대상 경기·팀의 확정 이벤트를 계획 버전과 복합 키로 결합합니다.
2. `created_at < 실제 시작`, `confirmed_at < 실제 시작`, `confirmed_at <= 리뷰 as_of`를 모두 만족해야 합니다.
3. 적격 이벤트 중 `(confirmed_at, event_id)`가 가장 최근인 것을 선택합니다. 최대 버전 자체를 자동 선택하지 않습니다.
4. 해당 이벤트가 없으면 “경기 전 확정 계획 없음”입니다. 경기 후 작성·확정 이벤트는 이력을 유지하되 경기 전 비교에서 제외합니다.
5. 저장 입력으로 계획을 재현하고 리뷰 기준 시각까지 공개된 실제 기록으로 정규시간/연장 편차를 계산합니다.

## 7. 구현과 설계상 보완 항목

현재 DB에는 JSON 유효성, 양수 버전, selected/clock_mode 값, 선수 240분 등을 강제하는 SQL CHECK가 없습니다. 앱 검증과 서비스 트랜잭션이 해당 규칙을 담당합니다. 사용자 인증·작성자 계정 마스터, 경기·팀 SQL 마스터 FK, 스키마 마이그레이션, 자동 백업/보존 기한, 대량 이력 조회의 페이지네이션은 미구현입니다. 이를 구현 완료된 테이블이나 기능으로 표시하지 않습니다.

구현 근거: [plan_store.py](../nba_load/plan_store.py), [v2_models.py](../nba_load/v2_models.py), [v3_models.py](../nba_load/v3_models.py), [v3_service.py](../nba_load/v3_service.py).
