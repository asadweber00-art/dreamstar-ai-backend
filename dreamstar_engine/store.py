import json, sqlite3, threading, time
from pathlib import Path

class JobStore:
    def __init__(self, db_path):
        self.db_path = str(db_path)
        self.lock = threading.RLock()
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as db:
            db.execute("CREATE TABLE IF NOT EXISTS jobs (job_id TEXT PRIMARY KEY, payload TEXT NOT NULL, state TEXT NOT NULL, updated REAL NOT NULL)")

    def _connect(self):
        db = sqlite3.connect(self.db_path, timeout=30)
        db.row_factory = sqlite3.Row
        return db

    def create(self, job_id, payload):
        record = {"jobId":job_id,"status":"queued","progress":0,"completedScenes":0,
                  "totalScenes":0,"message":"Queued; waiting for a GPU provider", "videoUrl":None,
                  "error":None,"createdAt":time.time()}
        with self.lock, self._connect() as db:
            db.execute("INSERT INTO jobs VALUES (?,?,?,?)", (job_id,json.dumps(payload),json.dumps(record),time.time()))
        return record

    def update(self, job_id, **changes):
        with self.lock, self._connect() as db:
            row=db.execute("SELECT state FROM jobs WHERE job_id=?",(job_id,)).fetchone()
            if not row: return
            state=json.loads(row["state"]); state.update(changes)
            db.execute("UPDATE jobs SET state=?, updated=? WHERE job_id=?",(json.dumps(state),time.time(),job_id))

    def mark_interrupted_jobs(self):
        """Mark in-flight jobs as resumable failures after a process restart."""
        now = time.time()
        with self.lock, self._connect() as db:
            rows = db.execute(
                "SELECT job_id, state FROM jobs WHERE json_extract(state, '$.status') IN ('queued', 'running')"
            ).fetchall()
            for row in rows:
                state = json.loads(row["state"])
                state.update({
                    "status": "failed",
                    "error": "Backend restarted before this job finished. Resume to continue from saved scenes.",
                    "message": "Generation paused by backend restart. Completed scenes were retained when persistent storage is available."
                })
                db.execute(
                    "UPDATE jobs SET state=?, updated=? WHERE job_id=?",
                    (json.dumps(state), now, row["job_id"])
                )
            return len(rows)

    def resume(self, job_id):
        """Atomically re-queue a failed job and return its original request payload."""
        with self.lock, self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row=db.execute("SELECT payload, state FROM jobs WHERE job_id=?",(job_id,)).fetchone()
            if not row:
                return None
            state=json.loads(row["state"])
            if state.get("status") != "failed":
                return None
            state.update({
                "status":"queued",
                "error":None,
                "message":"Resume queued; checking saved scenes before rendering missing scenes.",
                "videoUrl":None
            })
            db.execute("UPDATE jobs SET state=?, updated=? WHERE job_id=?",
                       (json.dumps(state),time.time(),job_id))
            return json.loads(row["payload"])

    def get(self, job_id):
        with self.lock, self._connect() as db:
            row=db.execute("SELECT state FROM jobs WHERE job_id=?",(job_id,)).fetchone()
            return json.loads(row["state"]) if row else None
