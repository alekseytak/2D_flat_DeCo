from __future__ import annotations

import sys
import types

import pytest

import app.engine as engine
from app.core.config import settings


@pytest.fixture
def resolver_settings(monkeypatch):
    monkeypatch.setattr(settings, "KEM_PROFILE", "tda")
    monkeypatch.setattr(settings, "KEM_LITERTLM_ENABLED", True)
    monkeypatch.setattr(settings, "KEM_LITERTLM_PATH", "")
    monkeypatch.setattr(settings, "KEM_LITERTLM_BASE", "")
    return settings


class TestResolveLitertlmPath:
    def test_explicit_path_has_highest_priority(self, resolver_settings, monkeypatch):
        monkeypatch.setattr(settings, "KEM_LITERTLM_PATH", "/explicit/dir/model.litertlm")
        monkeypatch.setattr(settings, "KEM_LITERTLM_BASE", "/base")
        p = engine.resolve_litertlm_path("tda")
        assert str(p) == "/explicit/dir/model.litertlm"

    def test_base_plus_profile(self, resolver_settings, monkeypatch):
        monkeypatch.setattr(settings, "KEM_LITERTLM_PATH", "")
        monkeypatch.setattr(settings, "KEM_LITERTLM_BASE", "/base")
        p = engine.resolve_litertlm_path("chrono")
        assert p.name == "qwen3-0.6b-kem-chrono.litertlm"
        assert str(p).startswith("/base")

    def test_default_project_root(self, resolver_settings, monkeypatch):
        monkeypatch.setattr(settings, "KEM_LITERTLM_PATH", "")
        monkeypatch.setattr(settings, "KEM_LITERTLM_BASE", "")
        monkeypatch.setattr(settings, "KEM_PROFILE", "ethics")
        p = engine.resolve_litertlm_path()
        assert p.name == "qwen3-0.6b-kem-ethics.litertlm"

    def test_unknown_profile_raises(self, resolver_settings, monkeypatch):
        monkeypatch.setattr(settings, "KEM_PROFILE", "bogus")
        with pytest.raises(ValueError):
            engine.resolve_litertlm_path()

    def test_unknown_profile_explicit_arg_raises(self, resolver_settings):
        with pytest.raises(ValueError):
            engine.resolve_litertlm_path("nope")

    def test_disabled_raises_runtimeerror(self, resolver_settings, monkeypatch):
        monkeypatch.setattr(settings, "KEM_LITERTLM_ENABLED", False)
        with pytest.raises(RuntimeError):
            engine.resolve_litertlm_path("tda")


class TestEngineLoadLifecycle:
    def test_disabled_engine_reports_disabled(self, resolver_settings, monkeypatch):
        monkeypatch.setattr(settings, "KEM_LITERTLM_ENABLED", False)
        eng = engine._Engine()
        eng._ensure_loaded()
        assert eng._status == "disabled"
        assert eng.status()["mode"] == "disabled"
        # does not attempt a (potentially expensive) model load
        assert eng._load_attempted is True

    def test_unavailable_import_does_not_crash(self, resolver_settings):
        # On platforms without litert-lm (e.g. macOS), the engine must
        # degrade to status "unavailable" without raising.
        eng = engine._Engine()
        eng._ensure_loaded()
        assert eng._load_failed is True
        assert eng.status()["mode"] == "unavailable"

    def test_failure_does_not_repeat_load(self, resolver_settings, monkeypatch):
        # Make litert_lm importable so the resolver path is exercised.
        monkeypatch.setitem(sys.modules, "litert_lm", types.ModuleType("litert_lm"))
        monkeypatch.setattr(settings, "KEM_LITERTLM_PATH", "/nonexistent/model.litertlm")
        calls = {"n": 0}
        orig = engine.resolve_litertlm_path

        def counting(*a, **k):
            calls["n"] += 1
            return orig(*a, **k)

        monkeypatch.setattr(engine, "resolve_litertlm_path", counting)
        eng = engine._Engine()
        eng._ensure_loaded()
        eng._ensure_loaded()  # second call must be a no-op
        assert eng._load_failed is True
        assert eng.status()["mode"] == "unavailable"
        # the resolver (and thus the load attempt) ran exactly once
        assert calls["n"] == 1

    def test_get_engine_status_returns_dict(self, resolver_settings):
        status = engine.get_engine_status()
        assert isinstance(status, dict)
        assert "mode" in status
