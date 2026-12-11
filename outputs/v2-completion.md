# NBA Athlete Load v2 완료 기록 — 합성 예시

기존 분석 CLI와 GET /games/{game_id}/analysis 응답은 유지합니다.

## 변경 파일

- 신규: nba_load/v2_models.py, v2_sample.py, v2_service.py, v2_storage.py, v2_dashboard.py
- 연결: nba_load/cli.py, api.py, dashboard.py
- 검증·문서: tests/test_v2.py, scripts/verify.py, README.md, pyproject.toml

## 확인한 동작

- pytest 28개 통과(기존 8개, 추가 20개). 의존성 사용 중단 예정 경고 1건.
- 실제 POST /scenarios/compare 200: 같은 일정의 기준안·대안 각각 240분, A0 −6분, C7 +6분.
- 두 번째 경기에서 첫 계획을 누적하고 7일 밖으로 빠진 S08 기록을 제외.
- 늦은 정정·가용성 제외, 공개 시각 미상·실제 결측·확인된 미출전 0분 구분.
- A7의 A→B 소속 이동을 동일 player_id로 이어 집계.
- 연장 분리가 미상인 A1은 정규시간 차이·팀 실제 점유율을 비움. 별도 S09 리뷰에서 정규시간 분포 차이 계산 확인.
- 기존 GET 분석과 Streamlit 상태 HTTP 200.
- Streamlit AppTest로 시즌 추세·로테이션 비교 탭, 합성 버튼 클릭 후 비교·리뷰 표 렌더링 확인. 수동 브라우저 시각 검수는 미실시.

## 생성 산출물

- scenario-input.json, review-plan.json, review-plan-complete.json: 저장된 경기 전 계획
- synthetic-v2.json: 원본/정정 버전·공개 시각·등록 이력·일정
- scenario-comparison.json / .md: 로테이션 비교
- postgame-review.json / .md: 연장 일부 미상 S11 리뷰
- postgame-review-complete.json / .md: 정규시간 비교 가능한 S09 대안 리뷰
- season-trends.json / .md: 시즌 추세
- api-scenario-response.json: 실제 HTTP POST 응답
- validation.json: 테스트·CLI·HTTP 검증 기록

## 실행

```powershell
python -m nba_load.cli v2-demo
python -m nba_load.cli scenario --input outputs/scenario-input.json --data outputs/synthetic-v2.json
python -m nba_load.cli review --input outputs/review-plan.json --data outputs/synthetic-v2.json --game-id S11 --as-of 2026-11-22T00:00:00+00:00
python -m streamlit run nba_load/dashboard.py --global.developmentMode=false
python -m uvicorn nba_load.api:app
python scripts/verify.py
```

설치 및 현재 환경의 Python 경로는 README.md를 참조하세요. 외부 스포츠 API·LLM·실데이터 연결은 포함하지 않았습니다. 계획 저장은 JSON 파일 다운로드/CLI 방식이며 별도 서버 DB는 없습니다. 모든 예시는 합성 데이터이며 피로·의료·승패 예측을 제공하지 않습니다.
