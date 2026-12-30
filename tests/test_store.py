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


def test_failed_job_can_be_resumed_with_original_payload(tmp_path):
    store = JobStore(tmp_path / 'resume.sqlite3')
    payload = {'prompt': 'A story', 'storyDurationMinutes': 10}
    store.create('resume-job', payload)
    store.update('resume-job', status='failed', error='temporary provider error')

    assert store.resume('resume-job') == payload
    state = store.get('resume-job')
    assert state['status'] == 'queued'
    assert state['error'] is None
    assert state['videoUrl'] is None


def test_only_failed_jobs_can_be_resumed_and_resume_is_single_claim(tmp_path):
    store = JobStore(tmp_path / 'single-claim.sqlite3')
    store.create('active-job', {'prompt': 'Active'})
    assert store.resume('active-job') is None
    store.update('active-job', status='failed')
    assert store.resume('active-job') == {'prompt': 'Active'}
    assert store.resume('active-job') is None


def test_interrupted_job_preserves_completed_scene_count_for_resume(tmp_path):
    store = JobStore(tmp_path / 'interrupted.sqlite3')
    store.create('interrupted-job', {'prompt': 'Interrupted'})
    store.update('interrupted-job', status='running', completedScenes=4, totalScenes=10)
    assert store.mark_interrupted_jobs() == 1
    state = store.get('interrupted-job')
    assert state['status'] == 'failed'
    assert state['completedScenes'] == 4
    assert store.resume('interrupted-job') == {'prompt': 'Interrupted'}