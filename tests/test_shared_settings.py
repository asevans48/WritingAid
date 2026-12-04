"""The launcher's settings and Write's are one (2 Dec): a model chosen in
the launcher is not overwritten by Write's old copy, and the Hugging Face
token given in Write is not lost in the launcher.

Scratch folders for both settings files and a keychain in memory; never
the writer's own settings or keychain.
"""

import json
import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import src.config.creativeos_config as cc
from src.config import credential_manager, shared_settings


@pytest.fixture(scope="module", autouse=True)
def _one_app():
    """One QApplication for the whole file: a test that made its own and
    dropped it left the next window test with none (it aborted)."""
    from PyQt6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    yield app


@pytest.fixture
def homes(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    folder = tmp_path / ".creativeos"
    write = tmp_path / ".writer_platform" / "ai_config.json"
    monkeypatch.setattr(cc, "CREATIVEOS_DIR", folder)
    monkeypatch.setattr(cc, "CREATIVEOS_CONFIG_FILE", folder / "config.json")
    monkeypatch.setattr(cc, "LEGACY_WRITER_CONFIG", write)
    monkeypatch.setattr(cc, "TRAINED_MODELS_REGISTRY", folder / "trained_models.json")
    monkeypatch.setattr(cc, "_instance", None)
    keychain = credential_manager.MemoryKeychain()
    credential_manager.use_keychain(keychain)
    yield folder / "config.json", write
    credential_manager.use_keychain(None)


def _put(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data), encoding="utf-8")


def _write_settings():
    from src.config.ai_config import AIConfig
    return AIConfig().settings


def _fresh_launcher():
    cc._instance = None
    return cc.get_creativeos_config()


def test_the_model_added_in_the_launcher_reaches_write(homes):
    launcher, write = homes
    _put(launcher, {"local_model_id": "mlx-community/gemma-4-31b-it-4bit",
                    "enable_local_models": True, "server_url": "http://localhost:8000/v1"})
    _put(write, {"local_model_id": "mlx-community/Qwen3-4B-4bit",       # Write's old copy
                 "enable_local_models": False, "server_url": ""})
    _ages(launcher, write, launcher_newer=True)                          # chosen in the launcher
    s = _write_settings()
    assert s["local_model_id"] == "mlx-community/gemma-4-31b-it-4bit"   # the launcher's choice
    assert s["enable_local_models"] is True
    assert s["server_url"] == "http://localhost:8000/v1"


def _ages(launcher, write, launcher_newer):
    old, new = 1_700_000_000, 1_700_000_600
    os.utime(launcher, (new, new) if launcher_newer else (old, old))
    os.utime(write, (old, old) if launcher_newer else (new, new))


def test_the_newer_file_wins_until_they_have_saved_as_one(homes):
    launcher, write = homes
    _put(launcher, {"default_llm": "claude", "openai_model": "gpt-4-turbo-preview"})
    _put(write, {"default_llm": "chatgpt", "openai_model": "gpt-4o"})
    _ages(launcher, write, launcher_newer=False)                         # Write saved last
    s = _write_settings()
    assert s["default_llm"] == "chatgpt" and s["openai_model"] == "gpt-4o"
    assert json.loads(launcher.read_text())["default_llm"] == "claude"   # nothing written yet


def test_the_server_made_main_in_the_launcher_is_not_undone_by_write(homes):
    """The writer's case: the launcher (saved last) has the server as the
    main model, with "prefer local" off; Write's older file has it on."""
    launcher, write = homes
    _put(launcher, {"default_llm": "server", "server_url": "http://localhost:8000/v1",
                    "server_model": "critic", "prefer_local_model": False,
                    "enable_local_models": True})
    _put(write, {"default_llm": "claude", "server_url": "", "server_model": "",
                 "prefer_local_model": True, "enable_local_models": True})
    _ages(launcher, write, launcher_newer=True)
    s = _write_settings()
    assert (s["default_llm"], s["server_url"], s["server_model"]) == \
        ("server", "http://localhost:8000/v1", "critic")
    assert s["prefer_local_model"] is False                              # the launcher's choice


def test_writes_save_reaches_the_launcher_and_the_launchers_later_choice_wins(homes):
    from src.config.ai_config import AIConfig
    launcher, write = homes
    _put(launcher, {})
    ai = AIConfig()
    ai.save_settings({"local_model_id": "mlx-community/gemma-4-E4B", "default_llm": "chatgpt"})
    on_disk = json.loads(launcher.read_text())
    assert on_disk["local_model_id"] == "mlx-community/gemma-4-E4B"
    assert on_disk["default_llm"] == "chatgpt" and on_disk[shared_settings.MARK] is True
    _fresh_launcher().update(local_model_id="darthcrawl/skyfall-31b-v4.2-mlx-4bit",
                             default_llm="claude")                       # back to the default
    s = _write_settings()
    assert s["local_model_id"] == "darthcrawl/skyfall-31b-v4.2-mlx-4bit"
    assert s["default_llm"] == "claude"                                  # Write's old copy loses


def test_write_reads_the_launcher_again_before_its_settings_open(homes):
    launcher, write = homes
    _put(launcher, {shared_settings.MARK: True, "claude_model": "claude-opus-4-7"})
    stale = dict(_write_settings())
    _put(launcher, {shared_settings.MARK: True, "claude_model": "claude-sonnet-4-5"})
    assert shared_settings.fresh(stale)["claude_model"] == "claude-sonnet-4-5"


def test_one_hugging_face_token_for_both_windows(homes):
    launcher, write = homes
    _put(launcher, {"huggingface_token": ""})
    m = credential_manager.get_credential_manager()
    assert m.store_huggingface_token("hf_given_in_write")                 # Write's Save
    assert shared_settings.hf_token() == "hf_given_in_write"             # the launcher shows it
    # the launcher's Save keeps it, and never copies it into its file
    assert shared_settings.store_hf_token("hf_given_in_write", "", "hf_given_in_write") == ""
    assert m.get_huggingface_token() == "hf_given_in_write"
    # an empty box that never showed a token clears nothing
    assert shared_settings.store_hf_token("", "", "") == ""
    assert m.get_huggingface_token() == "hf_given_in_write"
    # cleared by the writer: cleared
    shared_settings.store_hf_token("", "", "hf_given_in_write")
    assert not m.get_huggingface_token()


def test_a_token_kept_only_in_writes_file_reaches_the_launcher(homes):
    launcher, write = homes
    _put(launcher, {})
    _put(write, {"huggingface_api_key": "hf_in_write_file"})
    assert _fresh_launcher().settings["huggingface_token"] == "hf_in_write_file"
    assert shared_settings.hf_token() == "hf_in_write_file"


def test_the_launchers_window_shows_writes_token_and_does_not_lose_it(homes, monkeypatch):
    from PyQt6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    launcher, write = homes
    _put(launcher, {"local_model_id": "mlx-community/gemma-4-31b-it-4bit"})
    credential_manager.get_credential_manager().store_huggingface_token("hf_from_write")
    monkeypatch.setattr("src.ui.local_models_page.downloaded_text_models", lambda: {})
    from src.ui.creativeos_settings_dialog import CreativeOSSettingsDialog
    dlg = CreativeOSSettingsDialog()
    try:
        assert dlg.hf_token.text() == "hf_from_write"
        assert dlg.local_model_id.text() == "mlx-community/gemma-4-31b-it-4bit"
        monkeypatch.setattr("src.ai.task_model.forget", lambda: None)
        dlg._save_and_close()
        on_disk = json.loads(launcher.read_text())
        assert on_disk["huggingface_token"] == ""                        # not copied into the file
        assert on_disk["local_model_id"] == "mlx-community/gemma-4-31b-it-4bit"
        assert credential_manager.get_credential_manager().get_huggingface_token() == \
            "hf_from_write"
        s = _write_settings()
        assert s["local_model_id"] == "mlx-community/gemma-4-31b-it-4bit"
    finally:
        dlg.close()
    assert app is not None
