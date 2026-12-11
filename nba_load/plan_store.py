"""SQLite append-only history, transactional idempotency and optimistic concurrency."""
from contextlib import contextmanager
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
import json
import sqlite3


class Conflict(ValueError):
    pass


def canonical(value):
    return json.dumps(value,sort_keys=True,ensure_ascii=False,separators=(",",":"),allow_nan=False)


class PlanStore:
    def __init__(self,path="work/plans.sqlite3",clock=None,clock_mode="server"):
        self.path=str(path)
        self.clock=clock or (lambda:datetime.now(timezone.utc))
        self.clock_mode=clock_mode
        Path(path).parent.mkdir(parents=True,exist_ok=True)
        with self.connect() as conn:
            conn.executescript('''
            CREATE TABLE IF NOT EXISTS versions(
              plan_id TEXT NOT NULL, version INTEGER NOT NULL, game_id TEXT NOT NULL,
              team_id TEXT NOT NULL, created_at TEXT NOT NULL, cutoff TEXT NOT NULL,
              memo TEXT NOT NULL, calculation_version TEXT NOT NULL, engine_version TEXT NOT NULL,
              snapshot_hash TEXT NOT NULL, snapshot_json TEXT NOT NULL, scenario_json TEXT NOT NULL,
              selected TEXT NOT NULL, allocations_json TEXT NOT NULL, clock_mode TEXT NOT NULL,
              PRIMARY KEY(plan_id,version));
            CREATE TABLE IF NOT EXISTS confirmations(
              event_id INTEGER PRIMARY KEY AUTOINCREMENT, plan_id TEXT NOT NULL, version INTEGER NOT NULL,
              confirmed_at TEXT NOT NULL, memo TEXT NOT NULL, clock_mode TEXT NOT NULL,
              FOREIGN KEY(plan_id,version) REFERENCES versions(plan_id,version));
            CREATE TABLE IF NOT EXISTS notes(
              event_id INTEGER PRIMARY KEY AUTOINCREMENT, game_id TEXT NOT NULL, team_id TEXT NOT NULL,
              created_at TEXT NOT NULL, text TEXT NOT NULL, source TEXT NOT NULL, clock_mode TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS requests(
              request_id TEXT PRIMARY KEY, fingerprint TEXT NOT NULL, response_json TEXT NOT NULL);
            CREATE INDEX IF NOT EXISTS idx_versions_game ON versions(game_id,team_id);
            ''')
            for table in ("versions","confirmations","notes","requests"):
                for operation in ("UPDATE","DELETE"):
                    conn.execute(f"CREATE TRIGGER IF NOT EXISTS immutable_{table}_{operation} BEFORE {operation} ON {table} BEGIN SELECT RAISE(ABORT,'immutable audit record'); END")

    @contextmanager
    def connect(self):
        conn=sqlite3.connect(self.path,timeout=10,isolation_level=None)
        conn.row_factory=sqlite3.Row
        conn.execute("PRAGMA foreign_keys=ON")
        try: yield conn
        finally: conn.close()

    def now(self):
        value=self.clock()
        if value.utcoffset() is None: raise ValueError("서버 시계에 시간대가 필요합니다")
        return value.astimezone(timezone.utc).isoformat()

    def transact(self,request_id,payload,operation):
        fingerprint=sha256(canonical(payload).encode()).hexdigest()
        with self.connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            try:
                old=conn.execute("SELECT * FROM requests WHERE request_id=?",(request_id,)).fetchone()
                if old:
                    if old["fingerprint"]!=fingerprint: raise Conflict("같은 요청 키에 다른 입력이 있습니다")
                    response=json.loads(old["response_json"])
                else:
                    response=operation(conn,self.now())
                    conn.execute("INSERT INTO requests VALUES(?,?,?)",(request_id,fingerprint,canonical(response)))
                conn.execute("COMMIT")
                return response
            except Exception:
                conn.execute("ROLLBACK")
                raise

    def cached(self,request_id,payload):
        """Retry identity is client input; source refreshes cannot alter an accepted request."""
        with self.connect() as conn:
            row=conn.execute("SELECT * FROM requests WHERE request_id=?",(request_id,)).fetchone()
        if row is None: return None
        fingerprint=sha256(canonical(payload).encode()).hexdigest()
        response=json.loads(row["response_json"])
        if row["fingerprint"]!=fingerprint:
            # Read compatibility for snapshots produced by the first v3 development build.
            if payload.get("operation")=="save" and "plan_id" in response and "version" in response:
                version=self.version(response["plan_id"],response["version"])
                original={**payload,"data":json.loads(version["snapshot_json"])}
                if sha256(canonical(original).encode()).hexdigest()==row["fingerprint"]: return response
            raise Conflict("같은 요청 키에 다른 입력이 있습니다")
        return response

    def save(self,request,data,calculation_version,engine_version):
        payload={"operation":"save","request":request.model_dump(mode="json")}
        encoded=canonical(data.model_dump(mode="json"))
        digest=sha256(encoded.encode()).hexdigest()
        plan=getattr(request.scenario,request.selected)
        allocations=next(p for p in plan.games if p.game_id==request.game_id).players
        def insert(conn,now):
            latest=conn.execute("SELECT * FROM versions WHERE plan_id=? ORDER BY version DESC LIMIT 1",(request.plan_id,)).fetchone()
            version=latest["version"] if latest else 0
            if version!=request.expected_version: raise Conflict(f"동시 수정 충돌: 기대 {request.expected_version}, 현재 {version}")
            if latest and (latest["game_id"]!=request.game_id or latest["team_id"]!=request.scenario.team_id):
                raise Conflict("계획 ID의 적용 경기·팀은 바꿀 수 없습니다")
            if latest and now<latest["created_at"]: raise Conflict("서버 시계가 이전 버전보다 빠릅니다")
            if request.scenario.cutoff>datetime.fromisoformat(now): raise ValueError("입력 기준 시각이 작성 시각 이후입니다")
            values=(request.plan_id,version+1,request.game_id,request.scenario.team_id,now,
                request.scenario.cutoff.isoformat(),request.memo,calculation_version,engine_version,digest,
                encoded,request.scenario.model_dump_json(),request.selected,
                canonical([p.model_dump() for p in allocations]),self.clock_mode)
            conn.execute("INSERT INTO versions VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",values)
            return {"plan_id":request.plan_id,"version":version+1,"game_id":request.game_id,
                "created_at":now,"cutoff":request.scenario.cutoff.isoformat(),"snapshot_hash":digest,
                "calculation_version":calculation_version,"clock_mode":self.clock_mode}
        return self.transact(request.request_id,payload,insert)

    def confirm(self,plan_id,request):
        def insert(conn,now):
            versions=conn.execute("SELECT * FROM versions WHERE plan_id=? ORDER BY version",(plan_id,)).fetchall()
            if not versions: raise KeyError(plan_id)
            if versions[-1]["version"]!=request.expected_version: raise Conflict(f"확정 충돌: 현재 버전 {versions[-1]['version']}")
            version=next((v for v in versions if v["version"]==request.version),None)
            if not version: raise KeyError(request.version)
            if now<version["created_at"]: raise ValueError("작성 시각 이전에는 확정할 수 없습니다")
            cursor=conn.execute("INSERT INTO confirmations(plan_id,version,confirmed_at,memo,clock_mode) VALUES(?,?,?,?,?)",
                (plan_id,request.version,now,request.memo,self.clock_mode))
            return {"event_id":cursor.lastrowid,"plan_id":plan_id,"version":request.version,"confirmed_at":now,
                "memo":request.memo,"clock_mode":self.clock_mode}
        return self.transact(request.request_id,{"operation":"confirm","plan_id":plan_id,"request":request.model_dump()},insert)

    def version(self,plan_id,version):
        with self.connect() as conn:
            row=conn.execute("SELECT * FROM versions WHERE plan_id=? AND version=?",(plan_id,version)).fetchone()
        if not row: raise KeyError((plan_id,version))
        return dict(row)

    def history(self,plan_id=None,team=None):
        with self.connect() as conn:
            rows=conn.execute("SELECT * FROM versions ORDER BY plan_id,version").fetchall()
            events=conn.execute("SELECT * FROM confirmations ORDER BY event_id").fetchall()
        rows=[dict(r) for r in rows if (plan_id is None or r["plan_id"]==plan_id) and (team is None or r["team_id"]==team)]
        for row in rows:
            row["allocations"]=json.loads(row.pop("allocations_json"))
            row.pop("snapshot_json");row.pop("scenario_json")
        ids={r["plan_id"] for r in rows}
        return {"label":"합성 예시","versions":rows,"confirmations":[dict(e) for e in events if e["plan_id"] in ids]}

    def pregame(self,game_id,team,start,as_of):
        with self.connect() as conn:
            rows=conn.execute('''SELECT v.*,c.event_id,c.confirmed_at,c.memo AS confirmation_memo,
                c.clock_mode AS confirmation_clock_mode FROM confirmations c JOIN versions v
                ON v.plan_id=c.plan_id AND v.version=c.version WHERE v.game_id=? AND v.team_id=?''',(game_id,team)).fetchall()
        eligible=[r for r in rows if datetime.fromisoformat(r["confirmed_at"])<start and
                  datetime.fromisoformat(r["created_at"])<start and datetime.fromisoformat(r["confirmed_at"])<=as_of]
        return dict(max(eligible,key=lambda r:(datetime.fromisoformat(r["confirmed_at"]),r["event_id"]))) if eligible else None

    def add_note(self,game_id,request):
        def insert(conn,now):
            cursor=conn.execute("INSERT INTO notes(game_id,team_id,created_at,text,source,clock_mode) VALUES(?,?,?,?,?,?)",
                (game_id,request.team_id,now,request.text,request.source,self.clock_mode))
            return {"event_id":cursor.lastrowid,"game_id":game_id,"team_id":request.team_id,"created_at":now,
                "text":request.text,"source":request.source,"clock_mode":self.clock_mode}
        return self.transact(request.request_id,{"operation":"note","game_id":game_id,"request":request.model_dump()},insert)

    def notes(self,game_id,team):
        with self.connect() as conn:
            return [dict(r) for r in conn.execute("SELECT * FROM notes WHERE game_id=? AND team_id=? ORDER BY event_id",(game_id,team))]
