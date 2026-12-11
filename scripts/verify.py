import json
import os
from pathlib import Path
import subprocess
import sys
import time
from urllib.request import urlopen, Request

root = Path(__file__).resolve().parents[1]
os.chdir(root)
(root/"work").mkdir(exist_ok=True)
os.environ["PYTHONIOENCODING"] = "utf-8"
os.environ["NBA_PLAN_DB"]=str(root/"work"/"verified-plans-v3.sqlite3")
log = []
for command in (["-m", "pytest", "-q"], ["-m", "nba_load.cli", "sample"],
                ["-m", "nba_load.cli", "analyze", "S11", "--data", "outputs/synthetic.json"],
                ["-m", "nba_load.cli", "v2-demo"],
                ["-m", "nba_load.cli", "scenario", "--input", "outputs/scenario-input.json", "--data", "outputs/synthetic-v2.json"],
                ["-m", "nba_load.cli", "review", "--input", "outputs/review-plan.json", "--data", "outputs/synthetic-v2.json", "--game-id", "S11", "--as-of", "2026-11-22T00:00:00+00:00"],
                ["-m", "nba_load.cli", "trends", "--data", "outputs/synthetic-v2.json", "--season", "2026-27", "--team", "A", "--as-of", "2026-11-22T00:00:00+00:00"]):
    p = subprocess.run([sys.executable, *command], capture_output=True, text=True, encoding="utf-8", errors="replace")
    log.append({"command": command, "exit_code": p.returncode, "stdout": p.stdout, "stderr": p.stderr})
    assert p.returncode == 0, p.stdout+p.stderr
for command in (["-m","nba_load.cli","v3-demo","--db","outputs/v3-demo.sqlite3"],
                ["-m","nba_load.cli","schedule-review","--data","outputs/synthetic-v3.json","--input","outputs/v3-schedule-input.json"],
                ["-m","nba_load.cli","saved-review","--data","outputs/synthetic-v3.json","--db","outputs/v3-demo.sqlite3","--game-id","S11","--team","A","--as-of","2026-11-22T00:00:00+00:00"],
                ["-m","nba_load.cli","plan-summary","--data","outputs/synthetic-v3.json","--db","outputs/v3-demo.sqlite3","--season","2026-27","--team","A","--as-of","2026-11-22T00:00:00+00:00"]):
    p=subprocess.run([sys.executable,*command],capture_output=True,text=True,encoding="utf-8",errors="replace")
    log.append({"command":command,"exit_code":p.returncode,"stdout":p.stdout,"stderr":p.stderr})
    assert p.returncode==0,p.stdout+p.stderr
for command, url in [(["-m","uvicorn","nba_load.api:app","--port","8765"], "http://127.0.0.1:8765/games/S11/analysis"),
                     (["-m","streamlit","run","nba_load/dashboard.py","--global.developmentMode=false","--server.headless=true","--server.port=8766","--browser.gatherUsageStats=false"], "http://127.0.0.1:8766/_stcore/health")]:
    with open(root/"work"/f"server-{len(log)}.log", "w", encoding="utf-8") as out:
        p = subprocess.Popen([sys.executable,*command], stdout=out, stderr=out, creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
        try:
            deadline = time.monotonic()+40
            while True:
                try:
                    with urlopen(url, timeout=2) as response:
                        body = response.read().decode()
                        assert response.status == 200
                        log.append({"url":url,"status":response.status,"body_check":json.loads(body)["label"] if "analysis" in url else body})
                        if "analysis" in url:
                            payload=(root/"outputs"/"scenario-input.json").read_bytes()
                            request=Request("http://127.0.0.1:8765/scenarios/compare",data=payload,headers={"Content-Type":"application/json"},method="POST")
                            with urlopen(request,timeout=10) as posted:
                                data=json.loads(posted.read())
                                assert data["valid"] and data["sample_size"]==2
                                assert next(r for r in data["rows"] if r["player_id"]=="A0")["difference"]==-6
                                log.append({"method":"POST","url":request.full_url,"status":posted.status,"sample_size":data["sample_size"],"A0_difference":-6})
                                (root/"outputs"/"api-scenario-response.json").write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf-8")
                            def call(path,payload=None):
                                req=Request("http://127.0.0.1:8765"+path,data=json.dumps(payload).encode() if payload is not None else None,
                                    headers={"Content-Type":"application/json"},method="POST" if payload is not None else "GET")
                                with urlopen(req,timeout=20) as response:
                                    body=json.loads(response.read())
                                    log.append({"method":req.method,"url":req.full_url,"status":response.status})
                                    return body
                            scheduled=call("/schedule/review",json.loads((root/"outputs/v3-schedule-input.json").read_text(encoding="utf-8")))
                            assert scheduled["rows"]
                            demo=call("/demo/v3",{})
                            history=call("/plans/demo-A-S11")
                            assert len(history["versions"])==2
                            scenario=json.loads((root/"outputs/v3-scenario-input.json").read_text(encoding="utf-8"))
                            api_save={"request_id":"verify-normal-save","plan_id":"verify-normal","expected_version":0,"game_id":"S11","selected":"alternative","scenario":scenario,"memo":"합성 실제 API 저장"}
                            saved=call("/plans",api_save)
                            assert saved==call("/plans",api_save)
                            call("/plans/verify-normal/confirm",{"request_id":"verify-normal-confirm","version":1,"expected_version":1,"memo":"서버 시각 확정"})
                            replay=call("/plans/demo-A-S11/versions/2/recalculate")
                            assert replay["analysis"]["valid"]
                            reviewed=call("/games/S11/plan-review?team=A&as_of=2026-11-22T00%3A00%3A00%2B00%3A00")
                            row=next(r for r in reviewed["rows"] if r["player_id"]=="A0")
                            assert [row[k] for k in ("planned_minutes","regulation","overtime","regulation_difference")]==[30,34,4,4]
                            assert next(r for r in reviewed["rows"] if r["player_id"]=="A1")["regulation_difference"] is None
                            summary=call("/seasons/2026-27/plan-summary?team=A&as_of=2026-11-22T00%3A00%3A00%2B00%3A00")
                            assert summary["confirmed_games"]==1
                            (root/"outputs/api-v3-review-response.json").write_text(json.dumps(reviewed,ensure_ascii=False,indent=2),encoding="utf-8")
                            log.append({"v3_demo":{"plan":30,"regulation":34,"overtime":4,"difference":4,"unknown_total38_difference":None}})
                        break
                except OSError:
                    if time.monotonic()>deadline: raise
                    time.sleep(.25)
        finally:
            p.terminate()
            p.wait(timeout=10)
(root/"outputs"/"validation.json").write_text(json.dumps(log,ensure_ascii=False,indent=2),encoding="utf-8")
print(json.dumps(log,ensure_ascii=True,indent=2))
