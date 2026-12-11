from pathlib import Path
from datetime import datetime, timezone
import json
import re
import sqlite3

root=Path(__file__).resolve().parents[1]
readme=(root/"README.md").read_text(encoding="utf-8")
(root/"outputs/README.md").write_text(readme.replace("(docs/","(../docs/").replace("(outputs/","("),encoding="utf-8")
paths=[root/"README.md",root/"outputs/README.md",*(root/"docs").glob("*.md")]
link_count=0
for path in paths:
    content=path.read_text(encoding="utf-8")
    assert content.count("```")%2==0, f"unclosed code fence: {path}"
    for target in re.findall(r"\]\(([^)]+)\)",content):
        if target.startswith(("https://","http://","#")): continue
        target=target.split("#",1)[0]
        assert (path.parent/target).resolve().exists(), f"broken link: {path}: {target}"
        link_count+=1

erd=(root/"docs/erd.md").read_text(encoding="utf-8")
diagram=re.search(r"```mermaid\s+(erDiagram.*?)```",erd,re.S)[1]
declared={}
for name,fields in re.findall(r"^[ \t]*(\w+)[ \t]+\{([^}]+)\}",diagram,re.M):
    declared[name]=[(parts[1],parts[0]) for line in fields.strip().splitlines() if (parts:=line.split())]
db_path=root/"outputs/v3-demo.sqlite3"
with sqlite3.connect(db_path.as_uri()+"?mode=ro",uri=True) as conn:
    conn.row_factory=sqlite3.Row
    tables={r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")}
    assert tables==set(declared)=={"versions","confirmations","notes","requests"},(tables,declared)
    for name,fields in declared.items():
        actual=[(r["name"],r["type"]) for r in conn.execute(f"PRAGMA table_info({name})")]
        assert fields==actual,(name,fields,actual)
    fks=[dict(r) for r in conn.execute("PRAGMA foreign_key_list(confirmations)")]
    assert len(fks)==2 and len({f["id"] for f in fks})==1
    assert {(f["from"],f["to"],f["table"]) for f in fks}=={("plan_id","plan_id","versions"),("version","version","versions")}
    triggers=[r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='trigger'")]
    assert set(triggers)=={f"immutable_{t}_{op}" for t in tables for op in ("UPDATE","DELETE")}
    assert [r["name"] for r in conn.execute("PRAGMA index_info(idx_versions_game)")]==["game_id","team_id"]
    assert conn.execute("PRAGMA integrity_check").fetchone()[0]=="ok"
    row_counts={name:conn.execute(f"SELECT count(*) FROM {name}").fetchone()[0] for name in tables}
    assert row_counts=={"versions":2,"confirmations":1,"notes":1,"requests":4}

requirements=(root/"docs/db-requirements.md").read_text(encoding="utf-8")
scenarios=(root/"docs/integration-test-scenarios.md").read_text(encoding="utf-8")
db_ids=set(re.findall(r"\|DB-(\d{3})\|",requirements))
qr_ids=set(re.findall(r"\|QR-(\d{3})\|",requirements))
op_ids=set(re.findall(r"\|OP-(\d{3})\|",requirements))
it_ids=set(re.findall(r"### IT-(\d{3})",scenarios))
assert db_ids==it_ids=={f"{i:03}" for i in range(1,25)}
assert qr_ids==op_ids=={f"{i:03}" for i in range(1,9)}
for kind,defined in (("DB",db_ids),("IT",it_ids)):
    used=set(re.findall(rf"{kind}-(\d{{3}})",requirements+scenarios))
    assert used<=defined,(kind,used-defined)
test_source="\n".join(p.read_text(encoding="utf-8") for p in (root/"tests").glob("test_*.py"))
defined_tests=set(re.findall(r"def (test_\w+)\(",test_source))
cited=set(re.findall(r"`(test_\w+)(?:\[[^]]+\])?`",scenarios))
assert cited<=defined_tests,cited-defined_tests

result={"label":"합성 예시","kind":"documentation-validation","checked_at":datetime.now(timezone.utc).isoformat(),
    "documents":[str(p.relative_to(root)).replace("\\","/") for p in paths],"local_links_checked":link_count,
    "physical_erd_matches_db":True,"tables":sorted(tables),"composite_fk_count":1,"immutable_trigger_count":len(triggers),
    "demo_row_counts":row_counts,"sqlite_integrity":"ok","db_requirements":len(db_ids),"query_requirements":len(qr_ids),
    "operational_requirements":len(op_ids),"integration_scenarios":len(it_ids),"existing_test_references_checked":len(cited),
    "runtime_tests_rerun":False,"note":"문서 링크·현재 DB 구조·시나리오 ID/기존 테스트 연결을 검증. 수동 통합시험 수행 기록이 아님."}
(root/"outputs/documentation-validation.json").write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
print(json.dumps(result,ensure_ascii=True,indent=2))
