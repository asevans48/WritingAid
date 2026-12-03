"""K.1: keys in the keychain.

Every test runs with a HOME of its own and, where a keychain is wanted, a
keychain in memory (``credential_manager.MemoryKeychain``). The real
keychain is refused under pytest; one test proves nothing reaches it. No
key value is ever printed.
"""

import json
import sys
from datetime import datetime
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from src.config import credential_manager as cm
from src.config import key_store as ks

ADDRESS = "http://192.168.1.50:8080/v1"
KEYS = {"claude_api_key": "test-claude-0001", "chatgpt_api_key": "test-openai-0002",
        "gemini_api_key": "test-gemini-0003", "server_api_key": "test-server-0004"}
TASK_KEY = "test-task-0005"
ALL_VALUES = list(KEYS.values()) + [TASK_KEY]


@pytest.fixture(scope="module")
def qapp():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


@pytest.fixture
def home(tmp_path, monkeypatch):
    """Both settings files in a HOME of their own, holding keys as before K.1."""
    from src.config import ai_config, creativeos_config as cc
    monkeypatch.setenv("HOME", str(tmp_path))
    cos_dir = tmp_path / ".creativeos"
    monkeypatch.setattr(cc, "CREATIVEOS_DIR", cos_dir)
    monkeypatch.setattr(cc, "CREATIVEOS_CONFIG_FILE", cos_dir / "config.json")
    monkeypatch.setattr(cc, "LEGACY_WRITER_DIR", tmp_path / ".writer_platform")
    monkeypatch.setattr(cc, "LEGACY_WRITER_CONFIG", tmp_path / ".writer_platform" / "ai_config.json")
    monkeypatch.setattr(cc, "_instance", None)
    monkeypatch.setattr(ai_config, "_ai_config", None)
    cos_dir.mkdir()
    (tmp_path / ".writer_platform").mkdir()
    cos = dict(KEYS, default_llm="claude", model_for_voice=f"server:{ADDRESS}|qwen",
               task_server_keys={ADDRESS: TASK_KEY})
    (cos_dir / "config.json").write_text(json.dumps(cos, indent=2))
    (tmp_path / ".writer_platform" / "ai_config.json").write_text(
        json.dumps(dict(KEYS, temperature=0.7), indent=2))
    return tmp_path


def _files(home):
    return {"cos": (home / ".creativeos" / "config.json").read_bytes(),
            "ai": (home / ".writer_platform" / "ai_config.json").read_bytes()}


def _reload():
    from src.config import ai_config, creativeos_config as cc
    cc._instance = None
    ai_config._ai_config = None
    return cc.get_creativeos_config(), ai_config.get_ai_config()


def _backups(home):
    return sorted(p.name for p in home.rglob(f"*{ks.BACKUP_MARK}*"))


class _BadReadBack(cm.MemoryKeychain):
    """Takes every key but gives one back wrong."""

    def get_password(self, service, key):
        value = super().get_password(service, key)
        if key == "gemini_api_key" and value:
            return value + "-changed"
        return value


# ── The real keychain is never used under pytest ───────────────────────

def test_the_real_keychain_is_refused_under_pytest(monkeypatch):
    import keyring
    calls = []
    for name in ("get_password", "set_password", "delete_password"):
        monkeypatch.setattr(keyring, name, lambda *a, _n=name: calls.append(_n))
    monkeypatch.setattr(keyring, "get_keyring", lambda: calls.append("get_keyring"))
    cm.use_keychain(None)
    assert cm.real_keychain_refused()
    assert not cm.keychain_available()
    m = cm.CredentialManager()
    assert m.store_credential("claude_api_key", "test-x") is False
    assert m.get_credential("claude_api_key") is None
    assert m.get_huggingface_token() is None
    assert m.delete_credential("claude_api_key") is True
    assert ks.status({}) == "none"
    assert calls == []


def test_a_scratch_home_refuses_it_outside_pytest_too(monkeypatch, tmp_path):
    monkeypatch.delitem(sys.modules, "pytest")
    monkeypatch.delenv("PYTEST_CURRENT_TEST", raising=False)
    monkeypatch.setenv("HOME", str(tmp_path))
    assert cm.real_keychain_refused()               # the harness's scratch HOME
    monkeypatch.setenv("WRITINGAID_NO_KEYCHAIN", "1")
    assert cm.real_keychain_refused()


# ── Before the move: nothing changes ───────────────────────────────────

def test_until_settings_saves_the_files_are_read_and_written_as_before(home):
    fake = cm.MemoryKeychain()
    cm.use_keychain(fake)
    cos, ai = _reload()
    assert ai.get_api_key("claude") == KEYS["claude_api_key"]
    assert cos.get("task_server_keys") == {ADDRESS: TASK_KEY}
    cos.save()
    ai.save_settings({})
    # Exactly what the save wrote before K.1: the settings as they are.
    assert _files(home)["cos"].decode() == json.dumps(cos.settings, indent=2, ensure_ascii=False)
    assert _files(home)["ai"].decode() == json.dumps(ai.settings, indent=2)
    assert json.loads(_files(home)["ai"])["claude_api_key"] == KEYS["claude_api_key"]
    assert fake.items == {}                          # the keychain not even read
    assert _backups(home) == []


def test_a_stale_key_in_the_keychain_is_not_read_before_the_move(home):
    fake = cm.MemoryKeychain()
    fake.set_password(cm.SERVICE_NAME, "claude_api_key", "test-stale-9999")
    cm.use_keychain(fake)
    _cos, ai = _reload()
    assert ai.get_api_key("claude") == KEYS["claude_api_key"]


# ── The move ───────────────────────────────────────────────────────────

def test_settings_save_copies_reads_back_then_removes_with_a_backup(home, capsys):
    from src.ai import task_server
    from src.ui.key_store_note import MOVED_NOTICE, after_settings_saved
    fake = cm.MemoryKeychain()
    cm.use_keychain(fake)
    before = _files(home)
    _reload()
    assert after_settings_saved(None) == MOVED_NOTICE
    held = {k: v for (_s, k), v in fake.items.items()}
    assert held == {"claude_api_key": KEYS["claude_api_key"],
                    "openai_api_key": KEYS["chatgpt_api_key"],
                    "gemini_api_key": KEYS["gemini_api_key"],
                    "server_api_key": KEYS["server_api_key"],
                    ks.TASK_PREFIX + ADDRESS: TASK_KEY}
    after = _files(home)
    for name in ("cos", "ai"):
        text = after[name].decode()
        assert not any(v in text for v in ALL_VALUES)
        data = json.loads(text)
        assert all(data[f] == "" for f in KEYS)       # the setting stays, empty
    cos_data = json.loads(after["cos"])
    assert cos_data["task_server_keys"] == {ADDRESS: ""}
    assert cos_data[ks.MOVED] is True
    assert cos_data["model_for_voice"] == f"server:{ADDRESS}|qwen"
    # Each file copied beside itself first, keys and all.
    cos_backup = list((home / ".creativeos").glob(f"config{ks.BACKUP_MARK}*.json"))
    ai_backup = list((home / ".writer_platform").glob(f"ai_config{ks.BACKUP_MARK}*.json"))
    assert len(cos_backup) == 1 and cos_backup[0].read_bytes() == before["cos"]
    assert len(ai_backup) == 1 and ai_backup[0].read_bytes() == before["ai"]
    # Read again: every key comes from the keychain.
    cos, ai = _reload()
    assert ai.get_api_key("claude") == KEYS["claude_api_key"]
    assert ai.get_api_key("openai") == KEYS["chatgpt_api_key"]
    assert ai.get_settings()["server_api_key"] == KEYS["server_api_key"]
    assert cos.shared_llm_settings()["gemini_api_key"] == KEYS["gemini_api_key"]
    assert task_server.key_for(ADDRESS) == TASK_KEY
    # Saving again takes no second backup: no key is left in the files.
    cos.save()
    ai.save_settings({})
    assert len(_backups(home)) == 2
    assert after_settings_saved(None) == ""          # already moved: said once
    out = capsys.readouterr()
    assert not any(v in out.out + out.err for v in ALL_VALUES)


def test_a_failed_read_back_leaves_the_files_untouched(home, capsys):
    from src.ui.key_store_note import FAILED_NOTICE, after_settings_saved
    fake = _BadReadBack()
    cm.use_keychain(fake)
    before = _files(home)
    _reload()
    assert after_settings_saved(None) == FAILED_NOTICE
    assert _files(home) == before
    assert _backups(home) == []
    assert fake.items == {}                          # what it took is taken out again
    cos, ai = _reload()
    assert not cos.get(ks.MOVED)
    assert ai.get_api_key("gemini") == KEYS["gemini_api_key"]
    out = capsys.readouterr()
    assert not any(v in out.out + out.err for v in ALL_VALUES)


def test_a_failed_read_back_puts_back_what_the_keychain_held(home):
    from src.ui.key_store_note import after_settings_saved
    fake = _BadReadBack()
    fake.set_password(cm.SERVICE_NAME, "huggingface_token", "test-hf-0006")
    fake.set_password(cm.SERVICE_NAME, "claude_api_key", "test-old-0007")
    cm.use_keychain(fake)
    _reload()
    after_settings_saved(None)
    assert fake.get_password(cm.SERVICE_NAME, "huggingface_token") == "test-hf-0006"
    assert fake.get_password(cm.SERVICE_NAME, "claude_api_key") == "test-old-0007"


def test_no_keychain_everything_as_before(home):
    from src.ui.key_store_note import after_settings_saved
    cm.use_keychain(None)                            # refused: like a desktop with none
    before = _files(home)
    cos, ai = _reload()
    assert after_settings_saved(None) == ""
    ai.save_settings({"claude_api_key": "test-new-0008"})
    assert json.loads(_files(home)["ai"])["claude_api_key"] == "test-new-0008"
    # 2 Dec: the launcher's settings and Write's are one, so the key is
    # there too (no keychain: in the file, as before); nothing else changes
    cos_now, cos_before = json.loads(_files(home)["cos"]), json.loads(before["cos"])
    assert cos_now.pop("claude_api_key") == "test-new-0008"
    assert cos_now.pop("shared_with_write") is True
    cos_before.pop("claude_api_key", None)
    assert all(cos_now.get(k) == v for k, v in cos_before.items())   # what it held, kept
    assert _backups(home) == []
    assert ks.status() == "none"


# ── After the move ─────────────────────────────────────────────────────

def _moved(home):
    from src.ui.key_store_note import after_settings_saved
    fake = cm.MemoryKeychain()
    cm.use_keychain(fake)
    _reload()
    after_settings_saved(None)
    return fake


def test_a_key_saved_from_now_on_goes_to_the_keychain(home):
    from src.ai import task_server
    fake = _moved(home)
    cos, ai = _reload()
    ai.save_settings({"claude_api_key": "test-new-0009"})
    assert fake.get_password(cm.SERVICE_NAME, "claude_api_key") == "test-new-0009"
    assert json.loads(_files(home)["ai"])["claude_api_key"] == ""
    ai.save_settings({"gemini_api_key": ""})        # cleared in Settings
    assert fake.get_password(cm.SERVICE_NAME, "gemini_api_key") is None
    other = "http://10.0.0.2:8000/v1"
    assert task_server.remember_key(other, "test-task-0010")
    assert fake.get_password(cm.SERVICE_NAME, ks.TASK_PREFIX + other) == "test-task-0010"
    assert json.loads(_files(home)["cos"])["task_server_keys"] == {ADDRESS: "", other: ""}
    assert task_server.remember_key(other, "")       # forgotten
    assert fake.get_password(cm.SERVICE_NAME, ks.TASK_PREFIX + other) is None
    # Another settings object's old copy never writes over a newer key.
    cos.save()
    assert fake.get_password(cm.SERVICE_NAME, "claude_api_key") == "test-new-0009"
    _cos, ai = _reload()
    assert ai.get_api_key("claude") == "test-new-0009"
    assert ai.get_api_key("gemini") == ""


def test_a_key_that_does_not_read_back_later_stays_in_the_file(home):
    _moved(home)
    bad = _BadReadBack()
    for k, v in cm._stand_in.items.items():
        bad.items[k] = v
    cm.use_keychain(bad)
    _cos, ai = _reload()
    ai.save_settings({"gemini_api_key": "test-gem-0011"})
    assert json.loads(_files(home)["ai"])["gemini_api_key"] == "test-gem-0011"
    _cos, ai = _reload()
    assert ai.get_api_key("gemini") == "test-gem-0011"


def test_keep_them_in_the_file_as_well(home):
    from src.ui.key_store_note import after_settings_saved
    fake = cm.MemoryKeychain()
    cm.use_keychain(fake)
    _reload()

    class Ticked:
        class keep:
            @staticmethod
            def isChecked():
                return True
    after_settings_saved(Ticked)
    after = _files(home)
    assert json.loads(after["ai"])["claude_api_key"] == KEYS["claude_api_key"]
    assert json.loads(after["cos"])["task_server_keys"] == {ADDRESS: TASK_KEY}
    assert json.loads(after["cos"])[ks.FILE_TOO] is True
    assert fake.get_password(cm.SERVICE_NAME, "claude_api_key") == KEYS["claude_api_key"]
    assert _backups(home) == []                      # nothing left the files

    class Unticked:
        class keep:
            @staticmethod
            def isChecked():
                return False
    _reload()
    after_settings_saved(Unticked)                   # changed later: the keys leave now
    assert json.loads(_files(home)["ai"])["claude_api_key"] == ""
    assert len(_backups(home)) == 2
    kept = json.loads(next((home / ".writer_platform").glob(f"*{ks.BACKUP_MARK}*")).read_text())
    assert {f: kept[f] for f in KEYS} == KEYS        # the copy beside it holds them


# ── Settings' line ─────────────────────────────────────────────────────

def test_settings_says_where_the_keys_are(qapp, home):
    from src.ui.key_store_note import LINES, KeysNote, after_settings_saved
    cm.use_keychain(None)
    _reload()
    note = KeysNote()
    assert note.line.text() == LINES["none"] and note.keep.isHidden()
    cm.use_keychain(cm.MemoryKeychain())
    _reload()
    note = KeysNote()
    assert note.line.text() == LINES["ready"]
    assert "older version" in note.line.text()
    assert not note.keep.isHidden() and not note.keep.isChecked()
    assert note.keep.toolTip().startswith("Keep them in the file as well")
    after_settings_saved(note)
    _reload()
    note = KeysNote()
    assert note.line.text() == LINES["moved"]


def test_the_api_keys_page_shows_the_line(qapp, home):
    """The page built on a stand-in for the dialog (never a whole
    SettingsDialog), as the harness builds it."""
    from src.ui.settings_dialog import SettingsDialog
    cm.use_keychain(cm.MemoryKeychain())
    _reload()

    class Host:
        settings = {}

        def __getattr__(self, name):
            if name.startswith("_"):
                return lambda *a, **k: None
            raise AttributeError(name)
    host = Host()
    page = SettingsDialog._create_api_keys_tab(host)
    assert host._keys_note.line.text().startswith("🔒")
    page.deleteLater()


# ── The safety check and the projects ──────────────────────────────────

def test_the_safety_check_counts_keys_and_never_shows_one(home, monkeypatch):
    import check_project_safety as cps
    monkeypatch.setattr(cps, "STORE_DIRS", (home / ".creativeos", home / ".writer_platform"))
    before = cps.stores()
    cos_name = next(n for n in before if n.endswith("config.json") and "creativeos" in n)
    assert before[cos_name]["keys_in_file"] == 5
    _moved(home)
    after = cps.stores()
    assert after[cos_name]["keys_in_file"] == 0 and after[cos_name]["keys_moved"]
    problems = cps.compare_stores(before, after)
    assert problems == []
    notes = cps.store_notes(before, after)
    assert any("moved to the keychain" in n for n in notes)
    assert not any(v in json.dumps(after) + " ".join(notes) for v in ALL_VALUES)
    # Keys gone from the file without the move is a problem.
    gone = json.loads(json.dumps(before))
    gone[cos_name]["keys_in_file"] = 0
    assert any("not moved" in p for p in cps.compare_stores(before, gone))


@pytest.mark.parametrize("kind", ["novel", "video_series", "podcast", "editorial_series",
                                  "journalism"])
def test_a_project_of_each_kind_is_unchanged_by_the_move(home, kind, monkeypatch, tmp_path):
    import src.models.project as model
    from kind_samples import build
    from src.models.project import WriterProject

    class Frozen(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime(2026, 11, 29, 9, 0, 0)
    monkeypatch.setattr(model, "datetime", Frozen)
    folder = tmp_path / "proj"
    p = build(kind, folder)
    WriterProject.load_project(p.project_path).save_project(p.project_path)

    def files():
        return {f: f.read_bytes() for f in folder.rglob("*") if f.is_file()}
    before = files()
    _moved(home)
    WriterProject.load_project(p.project_path).save_project(p.project_path)
    assert files() == before


def test_a_novel_from_before_opens_and_saves_byte_for_byte(home, monkeypatch):
    import shutil
    import src.models.project as model
    from test_project_compat import _v1_project_dir
    from src.models.project import WriterProject

    class Frozen(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime(2026, 11, 29, 9, 0, 0)
    monkeypatch.setattr(model, "datetime", Frozen)
    d, path = _v1_project_dir()
    try:
        WriterProject.load_project(str(path)).save_project(str(path))
        first = {f: f.read_bytes() for f in d.rglob("*") if f.is_file()}
        _moved(home)
        WriterProject.load_project(str(path)).save_project(str(path))
        assert {f: f.read_bytes() for f in d.rglob("*") if f.is_file()} == first
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_the_foot_of_settings_says_where_the_keys_are(home):
    from src.ui.key_store_note import tip
    cm.use_keychain(cm.MemoryKeychain())
    _reload()
    assert "settings file" in tip() and "encrypted" not in tip()
    _moved(home)
    assert "system keychain" in tip()
