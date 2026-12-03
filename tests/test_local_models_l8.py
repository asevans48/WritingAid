"""L.8: local models added (a HuggingFace id or link, or a server's address),
downloaded in the Local Models Hub, and chosen in Write's Settings for
every task or for one task.

Nothing here reaches the network, a real server or the keychain: the size
and the download are fakes, the server box is not opened.
"""

import json
import os
import sys
import time

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import src.config.creativeos_config as cc
from src.data import model_sources as ms


@pytest.fixture(autouse=True)
def scratch(tmp_path, monkeypatch):
    folder = tmp_path / "creativeos"
    monkeypatch.setattr(cc, "CREATIVEOS_DIR", folder)
    monkeypatch.setattr(cc, "CREATIVEOS_CONFIG_FILE", folder / "config.json")
    monkeypatch.setattr(cc, "LEGACY_WRITER_CONFIG", tmp_path / "no_legacy.json")
    monkeypatch.setattr(cc, "TRAINED_MODELS_REGISTRY", folder / "trained_models.json")
    monkeypatch.setattr(cc, "_instance", None)
    monkeypatch.setattr(ms, "servers_path", lambda: folder / "model_servers.json")
    monkeypatch.setattr(ms, "hub_cache", lambda: tmp_path / "hf")
    monkeypatch.setattr(ms, "size_of", lambda hf_id, timeout=15: 3000)
    import src.data.model_registry as reg
    monkeypatch.setattr(reg, "_PINNED_REGISTRY_PATH", folder / "pinned_models.json")
    yield tmp_path


@pytest.fixture
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


# ── What the writer types ───────────────────────────────────────────────

@pytest.mark.parametrize("text, want", [
    ("mistralai/Mistral-7B-Instruct-v0.3", ("hf", "mistralai/Mistral-7B-Instruct-v0.3")),
    ("https://huggingface.co/mlx-community/gemma-3-4b-it-4bit",
     ("hf", "mlx-community/gemma-3-4b-it-4bit")),
    ("https://huggingface.co/org/name/tree/main/sub", ("hf", "org/name")),
    ("huggingface.co/models/org/name", ("hf", "org/name")),
    ("hf.co/org/name", ("hf", "org/name")),
    ("http://localhost:11434/v1/", ("server", "http://localhost:11434/v1")),
    ("http://10.0.0.50:4000", ("server", "http://10.0.0.50:4000")),
])
def test_an_id_a_link_or_an_address_is_read(text, want):
    assert ms.read_address(text) == want


@pytest.mark.parametrize("text", ["", "mistral", "https://huggingface.co/datasets/a/b",
                                  "https://huggingface.co/org", "ftp://x"])
def test_anything_else_is_refused_with_words(text):
    with pytest.raises(ValueError) as e:
        ms.read_address(text)
    assert str(e.value)


# ── Saved servers ───────────────────────────────────────────────────────

def test_servers_are_saved_listed_and_removed_and_not_written_until_used():
    assert ms.list_servers() == [] and not ms.servers_path().exists()
    ms.save_server("Ollama", "http://localhost:11434/v1/", "llama3")
    ms.save_server("Box fast", "http://10.0.0.50:4000", "fast")
    ms.save_server("Ollama here", "http://localhost:11434/v1", "llama3")   # renamed, not twice
    got = ms.list_servers()
    assert [s["name"] for s in got] == ["Box fast", "Ollama here"]
    spec = ms.server_spec(got[1])
    assert cc.parse_task_model_spec(spec) == {"kind": "server",
                                              "url": "http://localhost:11434/v1",
                                              "model": "llama3"}
    assert "key" not in ms.servers_path().read_text()            # keys are kept elsewhere
    assert ms.remove_server("http://10.0.0.50:4000", "fast")
    assert [s["name"] for s in ms.list_servers()] == ["Ollama here"]


def test_an_unreadable_servers_file_is_left_alone():
    ms.servers_path().parent.mkdir(parents=True, exist_ok=True)
    ms.servers_path().write_text("{not json")
    assert ms.list_servers() == []
    with pytest.raises(ValueError):
        ms.save_server("x", "http://h:1", "m")
    assert not ms.remove_server("http://h:1", "m")
    assert ms.servers_path().read_text() == "{not json"            # rule 15


# ── On disk ─────────────────────────────────────────────────────────────

def _fake_files(root, hf_id, done=True, half=False):
    d = ms.cache_dir(hf_id)
    (d / "blobs").mkdir(parents=True, exist_ok=True)
    (d / "blobs" / "a").write_bytes(b"x" * 1000)
    if half:
        (d / "blobs" / "b.incomplete").write_bytes(b"x" * 500)
    if done:
        (d / "snapshots" / "main").mkdir(parents=True, exist_ok=True)
        (d / "snapshots" / "main" / "config.json").write_text("{}")


def test_on_disk_says_yes_part_or_no(scratch):
    assert ms.on_disk("org/none") == "no" and ms.bytes_on_disk("org/none") == 0
    _fake_files(scratch, "org/done")
    _fake_files(scratch, "org/half", done=False, half=True)
    assert ms.on_disk("org/done") == "yes"
    assert ms.on_disk("org/half") == "part" and ms.bytes_on_disk("org/half") == 1500
    assert ms.size_words(3 * 1024 ** 3) == "3.0 GB" and ms.size_words(0) == "unknown size"


# ── Every task ──────────────────────────────────────────────────────────

def test_every_task_comes_after_the_tasks_own_and_before_general():
    c = cc.get_creativeos_config()
    assert c.resolve_task_model("plot")["source"] == "fallback"
    c.settings["model_for_general"] = "cloud:claude"
    assert c.resolve_task_model("plot")["source"] == "general"
    c.settings[cc.EVERY_TASK_KEY] = "server:http://localhost:11434/v1|llama3"
    res = c.resolve_task_model("plot")
    assert res["source"] == "every" and res["spec"]["model"] == "llama3"
    assert c.resolve_task_model("general")["source"] == "task"       # General's own still wins
    c.settings["model_for_plot"] = "cloud:gemini"
    assert c.resolve_task_model("plot")["source"] == "task"
    assert cc.EVERY_TASK_KEY not in cc.TASK_MODEL_KEYS               # not a task


def test_an_old_settings_file_is_as_before(tmp_path):
    old = {"model_for_rephrase": "", "model_for_general": "cloud:claude"}
    cc.CREATIVEOS_CONFIG_FILE.parent.mkdir(parents=True, exist_ok=True)
    cc.CREATIVEOS_CONFIG_FILE.write_text(json.dumps(old))
    c = cc.get_creativeos_config()
    assert c.resolve_task_model("rephrase")["source"] == "general"


def test_the_every_task_row_is_first_saved_and_kept_out_until_used(app):
    from PyQt6.QtWidgets import QComboBox, QFormLayout, QWidget
    from src.ui import every_task_row
    from src.ui.per_task_model_picker import populate_task_combo, read_task_combo_spec
    ms.save_server("Ollama", "http://localhost:11434/v1", "llama3")
    holder = QWidget()
    form = QFormLayout(holder)
    holder._per_task_states = {}
    for key in ("model_for_rephrase", "model_for_plot"):
        combo = QComboBox()
        holder._per_task_states[key] = populate_task_combo(combo, "")
        form.addRow(key, combo)
    c = cc.get_creativeos_config()
    combo = every_task_row.add(holder, form, c)
    assert list(holder._per_task_states)[0] == cc.EVERY_TASK_KEY
    assert form.itemAt(0, QFormLayout.ItemRole.FieldRole).widget() is combo
    assert combo.itemText(0) == every_task_row.NONE_WORDS
    rows = holder._per_task_states
    assert rows["model_for_plot"]["combo"].itemText(0) == every_task_row.DEFAULT_WORDS
    texts = [combo.itemText(i) for i in range(combo.count())]
    assert any("Your servers" in t for t in texts) and any("llama3 at" in t for t in texts)
    updates = {k: read_task_combo_spec(s) for k, s in rows.items()}
    every_task_row.keep_unused_out(updates, c)
    assert cc.EVERY_TASK_KEY not in updates                       # not written until used
    spec = ms.server_spec(ms.list_servers()[0])
    combo.setCurrentIndex(next(i for i in range(combo.count()) if combo.itemData(i) == spec))
    updates = {k: read_task_combo_spec(s) for k, s in rows.items()}
    every_task_row.keep_unused_out(updates, c)
    assert updates[cc.EVERY_TASK_KEY] == spec
    holder.deleteLater()


def test_the_lists_say_when_a_local_model_is_not_downloaded(scratch):
    from src.data.model_registry import register_pretrained_id
    from src.ui.per_task_model_picker import build_task_picker_options
    register_pretrained_id("org/fresh-7b")
    _fake_files(scratch, "org/here-7b")
    register_pretrained_id("org/here-7b")
    labels = [label for label, _spec, _sep in build_task_picker_options(show_all=True)]
    assert any("org/fresh-7b" in t and "(not downloaded)" in t for t in labels)
    assert any("org/here-7b" in t and "downloaded)" not in t for t in labels)
    short = [label for label, _spec, _sep in build_task_picker_options()]   # N.18: what is here
    assert not any("org/fresh-7b" in t for t in short)


# ── The Hub ─────────────────────────────────────────────────────────────

@pytest.fixture
def hub(app, monkeypatch):
    from src.ui.model_hub_window import ModelHubWindow
    w = ModelHubWindow()
    yield w
    from src.ui import model_hub_sources
    model_hub_sources.stop_download(w)
    w._tick.stop()
    w.close()
    w.deleteLater()
    app.processEvents()


def test_the_hub_adds_a_link_as_a_model_and_an_address_as_a_server(hub, monkeypatch):
    from src.ui import model_hub_sources as mhs
    assert hub.pin_btn.text() == "➕ Add" and "Pin" in hub.pin_btn.toolTip()
    hub.pin_input.setText("https://huggingface.co/org/linked-3b")
    hub.pin_btn.click()
    names = [hub.registry_tree.topLevelItem(i).text(0)
             for i in range(hub.registry_tree.topLevelItemCount())]
    assert "org/linked-3b" in names and hub.pin_input.text() == ""
    asked = []
    monkeypatch.setattr(mhs, "ask_server", lambda h, url="": asked.append(url) or
                        ("My Ollama", url, "llama3"))
    hub.pin_input.setText("http://localhost:11434/v1")
    hub.pin_btn.click()
    assert asked == ["http://localhost:11434/v1"]
    assert [s["name"] for s in ms.list_servers()] == ["My Ollama"]
    assert hub.server_list.count() == 1 and "llama3" in hub.server_list.item(0).text()
    hub.pin_input.setText("not a model")
    hub.pin_btn.click()
    assert "Not a HuggingFace id" in hub.status_label.text()


def test_removing_a_server_asks_first(hub, monkeypatch):
    from src.ui import model_hub_sources as mhs
    ms.save_server("Box", "http://10.0.0.50:4000", "fast")
    mhs.refresh_servers(hub)
    hub.server_list.setCurrentRow(0)
    monkeypatch.setattr(mhs, "confirm_remove", lambda h, label: False)
    hub.remove_server_btn.click()
    assert len(ms.list_servers()) == 1
    monkeypatch.setattr(mhs, "confirm_remove", lambda h, label: True)
    hub.remove_server_btn.click()
    assert ms.list_servers() == [] and hub.server_list.count() == 0


def _select(hub, hf_id):
    for i in range(hub.registry_tree.topLevelItemCount()):
        item = hub.registry_tree.topLevelItem(i)
        if item.text(0) == hf_id:
            hub.registry_tree.setCurrentItem(item)
            item.setSelected(True)
            return item
    raise AssertionError(f"{hf_id} not listed")


FAKE_DOWNLOAD = """
import sys, pathlib, time
d = pathlib.Path(sys.argv[1])
(d / "blobs").mkdir(parents=True, exist_ok=True)
(d / "blobs" / "a").write_bytes(b"x" * 3000)
(d / "snapshots" / "main").mkdir(parents=True, exist_ok=True)
(d / "snapshots" / "main" / "config.json").write_text("{}")
print("done", flush=True)
"""


def _wait(app, hub, seconds=20):
    end = time.time() + seconds
    while hub._download is not None and time.time() < end:
        app.processEvents()
        time.sleep(0.02)
    assert hub._download is None, "the download never finished"


def test_download_fetches_the_model_and_says_it_is_on_disk(hub, app, monkeypatch, scratch):
    from src.data.model_registry import register_pretrained_id
    register_pretrained_id("org/small-1b")
    hub._refresh_registry()
    item = _select(hub, "org/small-1b")
    assert item.text(hub.COL_ON_DISK) == "No"
    script = scratch / "fake_download.py"
    script.write_text(FAKE_DOWNLOAD)
    monkeypatch.setattr(ms, "download_command", lambda hf_id: [
        sys.executable, str(script), str(ms.cache_dir(hf_id))])
    hub.download_btn.click()
    _wait(app, hub)
    assert "Downloaded org/small-1b" in hub.status_label.text()
    assert _select(hub, "org/small-1b").text(hub.COL_ON_DISK) == "Yes"
    assert hub.download_btn.isEnabled() and not hub.stop_btn.isVisible()


def test_stop_ends_the_download_and_keeps_what_came(hub, app, monkeypatch, scratch):
    from src.data.model_registry import register_pretrained_id
    register_pretrained_id("org/slow-1b")
    hub._refresh_registry()
    _select(hub, "org/slow-1b")
    script = scratch / "slow.py"
    script.write_text("import time\ntime.sleep(60)\n")
    monkeypatch.setattr(ms, "download_command", lambda hf_id: [sys.executable, str(script)])
    hub.download_btn.click()
    end = time.time() + 10
    while (hub._download is None or hub._download.process is None) and time.time() < end:
        app.processEvents()
        time.sleep(0.02)
    hub.stop_btn.click()
    _wait(app, hub)
    assert "Stopped org/slow-1b" in hub.status_label.text()


def test_too_little_room_asks_and_a_no_downloads_nothing(hub, app, monkeypatch):
    from src.data.model_registry import register_pretrained_id
    from src.ui import model_hub_sources as mhs
    register_pretrained_id("org/huge-70b")
    hub._refresh_registry()
    _select(hub, "org/huge-70b")
    monkeypatch.setattr(ms, "free_bytes", lambda where=None: 100)
    seen = []
    monkeypatch.setattr(mhs, "room_ok", lambda h, need, free: seen.append((need, free)) or False)
    monkeypatch.setattr(ms, "download_command", lambda hf_id: pytest.fail("downloaded"))
    hub.download_btn.click()
    _wait(app, hub)
    assert seen == [(3000, 100)] and "not enough room" in hub.status_label.text()


def test_a_trained_model_is_not_downloaded(hub):
    hub.registry_tree.clearSelection()
    hub.download_btn.click()
    assert "Select a built-in or added" in hub.status_label.text()
