import dreamstar_engine.app as engine_app


class FakeResponse:
    def __init__(self, data):
        self.data = data

    def raise_for_status(self):
        return None

    def json(self):
        return self.data


def test_provider_health_is_false_when_no_production_url(monkeypatch):
    monkeypatch.setattr(engine_app, "ENGINE_API_URL", "")
    assert engine_app.inspect_production_provider() == {
        "reachable": False, "ready": False, "model": None
    }


def test_provider_health_requires_live_provider_ready_flag(monkeypatch):
    monkeypatch.setattr(engine_app, "ENGINE_API_URL", "https://gpu.example.test")
    monkeypatch.setattr(
        engine_app.requests, "get",
        lambda *args, **kwargs: FakeResponse({
            "productionReady": True, "model": "Wan2.2-TI2V-5B"
        })
    )
    assert engine_app.inspect_production_provider() == {
        "reachable": True, "ready": True, "model": "Wan2.2-TI2V-5B"
    }


def test_provider_health_does_not_treat_reachable_but_unready_as_ready(monkeypatch):
    monkeypatch.setattr(engine_app, "ENGINE_API_URL", "https://gpu.example.test")
    monkeypatch.setattr(
        engine_app.requests, "get",
        lambda *args, **kwargs: FakeResponse({"ok": True, "productionReady": False})
    )
    assert engine_app.inspect_production_provider() == {
        "reachable": True, "ready": False, "model": None
    }


def test_provider_health_fails_closed_on_connection_error(monkeypatch):
    monkeypatch.setattr(engine_app, "ENGINE_API_URL", "https://gpu.example.test")

    def fail(*args, **kwargs):
        raise TimeoutError("provider timed out")

    monkeypatch.setattr(engine_app.requests, "get", fail)
    assert engine_app.inspect_production_provider() == {
        "reachable": False, "ready": False, "model": None
    }


def test_full_film_preflight_requires_persistent_storage(monkeypatch):
    monkeypatch.setattr(engine_app, "APP_ACCESS_KEY", "x" * 40)
    monkeypatch.setattr(engine_app, "ENGINE_API_URL", "https://gpu.example.test")
    monkeypatch.setattr(
        engine_app.requests, "get",
        lambda *args, **kwargs: FakeResponse({
            "productionReady": True, "model": "Wan2.2-TI2V-5B"
        })
    )
    monkeypatch.setattr(engine_app.shutil, "which", lambda name: "/usr/bin/ffmpeg")
    monkeypatch.setattr(engine_app.os, "access", lambda *args: True)
    monkeypatch.delenv("PERSISTENT_STORAGE_CONFIGURED", raising=False)

    blockers, provider = engine_app.production_readiness_blockers()

    assert provider["ready"] is True
    assert blockers == ["persistent storage is not confirmed"]


def test_full_film_preflight_passes_only_when_all_dependencies_are_ready(monkeypatch):
    monkeypatch.setattr(engine_app, "APP_ACCESS_KEY", "x" * 40)
    monkeypatch.setattr(engine_app, "ENGINE_API_URL", "https://gpu.example.test")
    monkeypatch.setattr(
        engine_app.requests, "get",
        lambda *args, **kwargs: FakeResponse({
            "productionReady": True, "model": "Wan2.2-TI2V-5B"
        })
    )
    monkeypatch.setattr(engine_app.shutil, "which", lambda name: "/usr/bin/ffmpeg")
    monkeypatch.setattr(engine_app.os, "access", lambda *args: True)
    monkeypatch.setenv("PERSISTENT_STORAGE_CONFIGURED", "true")

    blockers, provider = engine_app.production_readiness_blockers()

    assert provider["reachable"] is True
    assert provider["ready"] is True
    assert blockers == []
