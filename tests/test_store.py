from dreamstar_engine.store import JobStore


def test_restart_marks_queued_and_running_jobs_as_interrupted(tmp_path):
    db_path = tmp_path / "jobs.sqlite3"
    store = JobStore(db_path)
    store.create("queued-job", {"prompt": "queued"})
    store.create("running-job", {"prompt": "running"})
    store.update("running-job", status="running", progress=12)
    store.create("completed-job", {"prompt": "done"})
    store.update("completed-job", status="completed", progress=100)

    recovered = JobStore(db_path).mark_interrupted_jobs()

    assert recovered == 2
    assert store.get("queued-job")["status"] == "failed"
    assert store.get("running-job")["status"] == "failed"
    assert store.get("running-job")["progress"] == 12
    assert "restarted" in store.get("running-job")["error"]
    assert store.get("completed-job")["status"] == "completed"


def test_restart_recovery_is_safe_to_run_more_than_once(tmp_path):
    store = JobStore(tmp_path / "jobs.sqlite3")
    store.create("one-job", {"prompt": "test"})

    assert store.mark_interrupted_jobs() == 1
    assert store.mark_interrupted_jobs() == 0
    assert store.get("one-job")["status"] == "failed"
