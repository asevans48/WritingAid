"""X.7b: an embedding model added, downloaded and chosen, as a local model is.

Made-up model folders in the test's scratch Hugging Face cache, a fake
download and a fake embedder: no model, no network.
"""

import json
import os
import sys
import time
from types import SimpleNamespace as NS

import numpy as np
import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import src.config.creativeos_config as cc
from src.ai.retrieval import embedding_models as em
from src.ai.retrieval import meaning
from src.data import model_sources as ms

BGE = "BAAI/bge-small-en-v1.5"
MEAN = [{"idx": 0, "name": "0", "path": "", "type": "sentence_transformers.models.Transformer"},
        {"idx": 1, "name": "1", "path": "1_Pooling", "type": "sentence_transformers.models.Pooling"},
        {"idx": 2, "name": "2", "path": "2_Normalize",
         "type": "sentence_transformers.models.Normalize"}]
LONG = "an-invented-organisation/an-invented-embedding-model-with-a-very-long-name-v2"


@pytest.fixture(autouse=True)
def scratch(tmp_path, monkeypatch):
    folder = tmp_path / "creativeos"
    monkeypatch.setattr(cc, "CREATIVEOS_DIR", folder)
    monkeypatch.setattr(cc, "CREATIVEOS_CONFIG_FILE", folder / "config.json")
    monkeypatch.setattr(cc, "LEGACY_WRITER_CONFIG", tmp_path / "no_legacy.json")
    monkeypatch.setattr(cc, "TRAINED_MODELS_REGISTRY", folder / "trained_models.json")
    monkeypatch.setattr(cc, "_instance", None)
    monkeypatch.setattr(ms, "servers_path", lambda: folder / "model_servers.json")
    monkeypatch.setattr(ms, "hub_cache", lambda: tmp_path / "hf_hub")     # as meaning.hub_root
    monkeypatch.setattr(ms, "size_of", lambda hf_id, timeout=15: 3000)
    import src.data.model_registry as reg
    monkeypatch.setattr(reg, "_PINNED_REGISTRY_PATH", folder / "pinned_models.json")
    import src.ui.model_picker_widget as mpw
    monkeypatch.setattr(mpw, "_custom_models_path", lambda: tmp_path / "custom_models.json")
    yield tmp_path


@pytest.fixture
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def folder(tmp, mid, modules=MEAN, pooling=None, config=None, weights=True):
    """A made-up model in the scratch cache: a finished snapshot."""
    root = tmp / "hf_hub" / ("models--" + mid.replace("/", "--"))
    snap = root / "snapshots" / "abc"
    snap.mkdir(parents=True, exist_ok=True)
    (snap / "config.json").write_text(json.dumps(config or {"architectures": ["BertModel"]}))
    if modules is not None:
        (snap / "modules.json").write_text(json.dumps(modules))
        (snap / "1_Pooling").mkdir(exist_ok=True)
        (snap / "1_Pooling" / "config.json").write_text(json.dumps(
            pooling or {"word_embedding_dimension": 384, "pooling_mode_mean_tokens": True}))
    blobs = root / "blobs"
    blobs.mkdir(exist_ok=True)
    if weights:
        (blobs / "aaa").write_bytes(b"0" * 2048)
        (snap / "model.safetensors").write_bytes(b"0" * 16)
    return snap


class Cfg(dict):
    def get(self, key, default=None):
        return dict.get(self, key, default)


class FakeEmbedder:
    name = "fake"

    def __init__(self, *_a):
        self.calls = 0

    def embed(self, texts, query=False):
        self.calls += 1
        out = []
        for t in texts:
            v = np.zeros(8, dtype=np.float32)
            if any(w in t for w in ("river", "water")):
                v[0] = 1.0
            if any(w in t for w in ("rowed", "boatman", "ferryman")):
                v[1] = 1.0
            if "baker" in t:
                v[5] = 1.0
            v[7] = 0.1
            out.append(v)
        return np.vstack(out)

    def close(self):
        pass


# ── Which models, and which the app runs right ──────────────────────────

def test_which_models_are_embedding_models_and_which_run_right(tmp_path):
    folder(tmp_path, "invented/mean-embed")
    folder(tmp_path, "invented/first-token", pooling={"pooling_mode_cls_token": True,
                                                       "pooling_mode_mean_tokens": False,
                                                       "include_prompt": True})
    folder(tmp_path, "invented/dense", modules=MEAN[:2] + [
        {"idx": 2, "path": "2_Dense", "type": "sentence_transformers.models.Dense"}])
    folder(tmp_path, "invented/last-token", pooling={"pooling_mode_lasttoken": True})
    folder(tmp_path, "invented/own-code", config={"auto_map": {"AutoModel": "x.Model"}})
    folder(tmp_path, "invented/chat-7b", modules=None,
           config={"architectures": ["LlamaForCausalLM"]})
    for mid in ("invented/mean-embed", "invented/first-token"):
        assert em.is_embedding(mid) and em.can_run(mid) == (True, "")
    for mid, why in (("invented/dense", "a step after the pooling"),
                     ("invented/last-token", "takes the last token"),
                     ("invented/own-code", "needs its own code")):
        ok, words = em.can_run(mid)
        assert em.is_embedding(mid) and not ok and why in words
        assert words.endswith(em.SERVER_TOO)
    assert not em.is_embedding("invented/chat-7b")
    assert em.is_embedding(BGE) and em.can_run(BGE) == (True, "")          # KNOWN, not here
    assert em.can_run("invented/not-here") == (False, "It is checked once it is downloaded.")
    assert em.runnable_here() == ["invented/first-token", "invented/mean-embed"]
    assert em.KNOWN and next(iter(em.KNOWN)) == em.FIRST == BGE


def test_its_files_win_over_how_it_was_added(tmp_path):
    from src.ui.model_picker_widget import LocalModelInfo, get_available_models, \
        save_custom_model
    folder(tmp_path, "invented/added-as-writing")
    save_custom_model(LocalModelInfo(model_id="invented/added-as-writing", display_name="x",
                                     size_gb=0.0, description="", ram_required="Unknown",
                                     best_for=""))
    assert em.is_embedding("invented/added-as-writing")
    assert "invented/added-as-writing" not in {m.model_id for m in get_available_models()}


# ── The writer's own list ───────────────────────────────────────────────

def test_the_writers_list_is_written_only_when_one_is_added(tmp_path):
    path = em.own_path()
    custom = tmp_path / "custom_models.json"
    pinned = tmp_path / "creativeos" / "pinned_models.json"
    assert em.own() == [] and not path.exists()
    em.add_own("https://huggingface.co/invented/my-embedder", "Mine", "For notes.")
    data = json.loads(path.read_text())
    assert data == {"version": 1, "models": [{"id": "invented/my-embedder", "name": "Mine",
                                               "description": "For notes."}]}
    assert em.is_embedding("invented/my-embedder") and em.name_of("invented/my-embedder") == "Mine"
    assert not custom.exists() and not pinned.exists()       # never a writing model's file
    assert em.remove_own("invented/my-embedder") and em.own() == []


def test_an_unreadable_list_is_left_as_it_is_and_said_once(capsys):
    path = em.own_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("{ not json")
    assert em.own() == [] and em.own() == []
    said = capsys.readouterr().out
    assert said.count("could not be read") == 1
    with pytest.raises(ValueError):
        em.add_own("invented/another")
    assert path.read_text() == "{ not json"                  # never written over (rule 15)


# ── Download only what is read ──────────────────────────────────────────

def test_the_downloader_takes_an_embedding_models_files_and_a_writing_models_whole(monkeypatch):
    import huggingface_hub
    from src.data import model_download
    got = []
    monkeypatch.setattr(huggingface_hub, "snapshot_download", lambda **kw: got.append(kw))
    monkeypatch.setattr(em, "_repo_files", lambda mid: ["config.json", "model.safetensors",
                                                         "pytorch_model.bin", "onnx/model.onnx"])
    assert model_download.main(["x", BGE]) == 0
    assert got[-1]["repo_id"] == BGE
    pats = got[-1]["allow_patterns"]
    assert "model.safetensors" in pats and "1_Pooling/*" in pats
    assert not any(em.matches(n, pats) for n in ("pytorch_model.bin", "onnx/model.onnx"))
    assert model_download.main(["x", "mlx-community/invented-chat-4bit"]) == 0
    assert got[-1] == {"repo_id": "mlx-community/invented-chat-4bit"}       # whole, as before
    assert em.files_for("x/y", ["pytorch_model.bin", "config.json"])[-1] == "pytorch_model.bin"


def test_the_size_is_of_the_files_fetched_and_on_disk_says_yes(tmp_path, monkeypatch):
    import importlib
    sources = importlib.reload(ms)                           # the real size_of
    try:
        import huggingface_hub
        files = [NS(rfilename=n, size=s) for n, s in (
            ("config.json", 1000), ("tokenizer.json", 2000), ("1_Pooling/config.json", 100),
            ("model.safetensors", 130_000_000), ("pytorch_model.bin", 130_000_000),
            ("onnx/model.onnx", 130_000_000))]

        class Api:
            def model_info(self, mid, files_metadata=False, timeout=15):
                return NS(siblings=files)
        monkeypatch.setattr(huggingface_hub, "HfApi", Api)
        assert sources.size_of(BGE) == 130_003_100
        assert sources.size_of("invented/chat") == 390_003_100
        monkeypatch.setattr(sources, "hub_cache", lambda: tmp_path / "hf_hub")
        folder(tmp_path, BGE)                                # the patterns' files only
        assert sources.on_disk(BGE) == "yes"
    finally:
        importlib.reload(ms)


# ── Settings ▸ Models ───────────────────────────────────────────────────

def _page(app, monkeypatch, cfg=None):
    from PyQt6.QtWidgets import QFormLayout, QWidget
    from tests.test_local_models_page import _write_page
    from src.ui import meaning_row
    d, p = _write_page(app, monkeypatch)
    holder = QWidget()
    meaning_row.add(d, QFormLayout(holder), cfg or Cfg())
    d._row_holder = holder
    p.refresh()
    return d, p


def _emb(p):
    return {c.entry["model_id"]: c for c in p.cards if c.entry["kind"] == "embedding"}


def _chips(card):
    return [ch for ch, _c in card.entry["chips"]]


def test_a_card_for_one_here_without_adding_it_and_its_one_button(app, monkeypatch, tmp_path):
    folder(tmp_path, "invented/mean-embed")
    folder(tmp_path, "invented/dense", modules=MEAN[:2] + [
        {"idx": 2, "path": "2_Dense", "type": "sentence_transformers.models.Dense"}])
    em.add_own("invented/not-yet")
    d, p = _page(app, monkeypatch)
    cards = _emb(p)
    assert list(cards) == ["invented/dense", "invented/mean-embed", "invented/not-yet"]
    assert BGE not in cards                                  # one is here: none offered
    here, cannot, later = cards["invented/mean-embed"], cards["invented/dense"], \
        cards["invented/not-yet"]
    assert _chips(here)[0] == "On this computer"
    assert here.entry["line"].startswith("Search by meaning")
    assert here.button.text() == "Use for search"
    assert here.button.toolTip().startswith("Use for Search by meaning")
    assert _chips(cannot)[0] == "Cannot be used yet" and cannot.button is None
    assert _chips(later)[0] == "Not downloaded" and later.button.text() == "Download"
    assert "Added" in _chips(later)
    for c in cards.values():
        assert c.button is None or c.button.text() != "Use as main model"


def test_one_card_offers_bge_small_when_none_is_here(app, monkeypatch):
    d, p = _page(app, monkeypatch)
    cards = _emb(p)
    assert list(cards) == [BGE]
    assert cards[BGE].button.text() == "Download" and "about 128 MB" in cards[BGE].entry["line"]


def test_use_for_search_is_kept_on_save_and_not_before(app, monkeypatch, tmp_path):
    from src.ui import meaning_row
    folder(tmp_path, "invented/mean-embed")
    d, p = _page(app, monkeypatch)
    card = _emb(p)["invented/mean-embed"]
    card.button.click()
    assert meaning_row.current(d) == "hf:invented/mean-embed"
    assert cc.get_creativeos_config().get(meaning.SETTING, "") == ""        # not before Save
    card = _emb(p)["invented/mean-embed"]
    assert _chips(card)[0] == "In use" and card.button is None
    updates = {}
    meaning_row.save(d, updates, Cfg())
    assert updates == {meaning.SETTING: "hf:invented/mean-embed"}


def test_stop_using_it_sets_off_and_deletes_its_vectors(app, monkeypatch, tmp_path):
    from src.ui import meaning_row
    folder(tmp_path, "invented/mean-embed")
    spec = "hf:invented/mean-embed"
    model_dir = meaning.model_dir(spec)
    model_dir.mkdir(parents=True)
    (model_dir / "p.npz").write_bytes(b"x")
    d, p = _page(app, monkeypatch, Cfg({meaning.SETTING: spec}))
    card = _emb(p)["invented/mean-embed"]
    p.pick(card.entry)
    assert p.embedding_box.isVisibleTo(p.details) and p.embedding_box.stop_btn.isVisibleTo(p.details)
    assert not p.host.limits_box.isVisibleTo(p.details)                 # no token boxes
    words = p.embedding_box.words.text()
    assert "It cannot write" in words and "512 tokens" in words
    assert "Not measured on the app" in words
    p.embedding_box.stop_btn.click()
    assert meaning_row.current(d) == ""
    updates = {}
    meaning_row.save(d, updates, Cfg({meaning.SETTING: spec}))
    assert updates == {meaning.SETTING: ""} and not model_dir.exists()


def test_the_download_asks_and_fetches_with_the_pages_bar(app, monkeypatch):
    from PyQt6.QtCore import QObject, pyqtSignal
    from src.ui import embedding_cards, local_models_page as lmp
    started = []

    class Worker(QObject):
        progress = pyqtSignal(str, int)
        finished_ok = pyqtSignal(bool, str)

        def __init__(self, mid, token=None):
            super().__init__()
            started.append(mid)

        def start(self):
            self.finished_ok.emit(True, "done")

        def isRunning(self):
            return False
    monkeypatch.setattr(embedding_cards, "WORKER", Worker)
    asked = []
    monkeypatch.setattr(lmp, "ask", lambda dlg, words, title="": asked.append(words) or True)
    d, p = _page(app, monkeypatch)
    _emb(p)[BGE].button.click()
    assert started == [BGE] and "only the files the app reads" in asked[0]
    assert "about 128 MB" in asked[0]
    assert getattr(p, "_emb_fetch", None) is None
    from src.ui import meaning_row
    assert meaning_row.current(d) == ""                      # nothing chosen for you


def test_add_a_model_ticks_itself_for_a_known_id_and_keeps_it_apart(app, tmp_path):
    from src.ui.add_model_dialog import AddModelDialog
    box = AddModelDialog(None, first="hf")
    box.hf_id.setText("https://huggingface.co/BAAI/bge-base-en-v1.5")
    box._guess_kind()
    assert box.embedding.isChecked()
    assert not box.form.isRowVisible(box.context) and not box.form.isRowVisible(box.max_output)
    got = box.save()
    assert got == {"kind": "embedding", "key": "BAAI/bge-base-en-v1.5",
                   "name": "BAAI/bge-base-en-v1.5"}
    assert em.own_ids() == ["BAAI/bge-base-en-v1.5"]
    assert not (tmp_path / "custom_models.json").exists()
    other = AddModelDialog(None, first="hf")
    other.hf_id.setText("mlx-community/invented-chat-4bit")
    other._guess_kind()
    assert not other.embedding.isChecked() and other.form.isRowVisible(other.context)
    other.set_embedding(True)                                # the writer's own choice wins
    other._guess_kind()
    assert other.embedding.isChecked()


# ── Settings ▸ Task Routing: the row ────────────────────────────────────

def _row(cfg=None):
    from PyQt6.QtWidgets import QFormLayout, QWidget
    from src.ui import meaning_row
    w = QWidget()
    form = QFormLayout(w)
    dialog = NS()
    combo = meaning_row.add(dialog, form, cfg or Cfg())
    return w, form, dialog, combo


def test_the_row_is_there_off_and_offers_only_what_runs(app, tmp_path):
    from src.ui import meaning_row
    folder(tmp_path, "invented/mean-embed")
    folder(tmp_path, "invented/last-token", pooling={"pooling_mode_lasttoken": True})
    w, form, dialog, combo = _row()
    assert form.rowCount() == 1 and combo.currentData() == ""
    values = [combo.itemData(i) for i in range(combo.count())]
    assert "hf:invented/mean-embed" in values and "hf:invented/last-token" not in values
    assert "Get an embedding model in Models" in combo.toolTip()
    assert "must already be" not in combo.toolTip()
    updates = {}
    meaning_row.save(dialog, updates, Cfg())
    assert updates == {}                                     # nothing chosen: nothing written
    assert dialog._meaning_line.isHidden()


def test_the_line_under_the_row(app, tmp_path):
    from src.ui import meaning_row
    w, form, dialog, combo = _row()
    assert "No embedding model is on this computer" in dialog._meaning_line.text()
    assert "Get one in Models" in dialog._meaning_line.text()
    assert meaning_row.line_words(f"hf:{BGE}") == \
        "On the app's test set it found less than words alone: 0.80 to 0.70."
    assert meaning_row.line_words("hf:invented/x") == "Not measured on the app's test set."
    folder(tmp_path, BGE)
    w, form, dialog, combo = _row(Cfg({meaning.SETTING: f"hf:{BGE}"}))
    assert combo.currentData() == f"hf:{BGE}"
    assert "0.80 to 0.70" in dialog._meaning_line.text()
    assert meaning.MEASURED[f"hf:{BGE}"]["passed"] is False


def test_the_row_and_the_cards_fit_at_1024_by_600_and_150(app, monkeypatch, tmp_path):
    folder(tmp_path, LONG)
    w, form, dialog, combo = _row(Cfg({meaning.SETTING: f"hf:{LONG}"}))
    combo.ensurePolished()
    assert combo.sizeHint().width() < 360                    # beside its label at 1024 × 600
    line = dialog._meaning_line
    line.setText("Not measured on the app's test set.")
    assert line.wordWrap()
    d, p = _page(app, monkeypatch)
    card = _emb(p)[LONG]
    widest = max(c.minimumSizeHint().width() for c in p.cards if c.entry["kind"] != "embedding")
    assert card.minimumSizeHint().width() <= widest          # no wider than a writing model's


# ── The Local Models Hub ────────────────────────────────────────────────

@pytest.fixture
def hub(app, monkeypatch):
    from src.ui.model_hub_window import ModelHubWindow
    w = ModelHubWindow()
    yield w
    from src.ui import embedding_hub, model_hub_sources
    embedding_hub.wait(w)
    model_hub_sources.stop_download(w)
    w._tick.stop()
    w.close()
    w.deleteLater()
    app.processEvents()


def _hub_rows(hub):
    from PyQt6.QtCore import Qt
    out = {}
    for i in range(hub.registry_tree.topLevelItemCount()):
        item = hub.registry_tree.topLevelItem(i)
        out[item.data(0, Qt.ItemDataRole.UserRole).id] = item
    return out


def _settle(app, until, timeout=10):
    end = time.monotonic() + timeout
    while not until() and time.monotonic() < end:
        app.processEvents()
        time.sleep(0.02)


def test_the_hub_adds_lists_and_will_not_load_one(hub, app, tmp_path):
    hub.pin_input.setText("https://huggingface.co/BAAI/bge-base-en-v1.5")
    hub.pin_btn.click()
    assert em.own_ids() == ["BAAI/bge-base-en-v1.5"]
    assert not (tmp_path / "creativeos" / "pinned_models.json").exists()
    rows = _hub_rows(hub)
    item = rows["BAAI/bge-base-en-v1.5"]
    assert item.text(hub.COL_KIND) == "🔎 Search by meaning"
    assert item.text(hub.COL_ON_DISK) == "No"
    hub.registry_tree.clearSelection()
    item.setSelected(True)
    assert not hub.load_btn.isEnabled() and not hub.unload_btn.isEnabled()
    assert "loaded only while it is searching" in hub.load_btn.toolTip()
    hub._on_load_clicked()
    assert "loaded only while it is searching" in hub.status_label.text()
    hub.registry_tree.clearSelection()
    next(i for k, i in _hub_rows(hub).items() if k != "BAAI/bge-base-en-v1.5").setSelected(True)
    assert hub.load_btn.isEnabled()


def test_a_pinned_id_huggingface_calls_an_embedding_model_moves_to_its_list(
        hub, app, monkeypatch, tmp_path):
    monkeypatch.setattr(em, "about_kind", lambda mid, timeout=8: "embedding")
    hub.pin_input.setText("invented/someones-embedder")
    hub.pin_btn.click()
    _settle(app, lambda: em.own_ids() == ["invented/someones-embedder"])
    assert em.own_ids() == ["invented/someones-embedder"]
    pinned = tmp_path / "creativeos" / "pinned_models.json"
    assert not pinned.exists() or "someones-embedder" not in pinned.read_text()


def test_the_hubs_test_runs_off_the_screens_thread_and_says_what_came_back(
        hub, app, monkeypatch, tmp_path):
    import threading
    from src.ui import embedding_hub
    folder(tmp_path, "invented/mean-embed")
    seen = []

    class Seen(FakeEmbedder):
        def embed(self, texts, query=False):
            seen.append(threading.current_thread() is threading.main_thread())
            return super().embed(texts, query)
    monkeypatch.setattr(embedding_hub, "EMBEDDER", Seen)
    hub._refresh_registry()
    _hub_rows(hub)["invented/mean-embed"].setSelected(True)
    hub.run_btn.click()
    _settle(app, lambda: hub.run_btn.isEnabled())
    out = hub.test_output.toPlainText()
    assert seen and not any(seen)                            # never the screen's thread
    assert "Each text became 8 numbers" in out and "nearer each other" in out
    assert "no nearer" not in out and "Test complete" in hub.status_label.text()


def test_deleting_asks_names_settings_and_removes_its_files(hub, app, monkeypatch, tmp_path):
    from src.ui import embedding_hub
    snap = folder(tmp_path, "invented/mean-embed")
    cc.get_creativeos_config().update(**{meaning.SETTING: "hf:invented/mean-embed"})
    asked = []
    monkeypatch.setattr(embedding_hub, "ask", lambda h, words: asked.append(words) or False)
    hub._refresh_registry()
    _hub_rows(hub)["invented/mean-embed"].setSelected(True)
    hub._on_delete_clicked()
    assert "chosen for Search by meaning in Settings" in asked[0] and snap.exists()
    monkeypatch.setattr(embedding_hub, "ask", lambda h, words: True)
    _hub_rows(hub)["invented/mean-embed"].setSelected(True)
    hub._on_delete_clicked()
    assert not snap.exists() and "invented/mean-embed" not in _hub_rows(hub)
    from src.ui import meaning_row
    w, form, dialog, combo = _row(Cfg({meaning.SETTING: "hf:invented/mean-embed"}))
    assert combo.currentText() == "Chosen before: hf:invented/mean-embed"


# ── Never a writing model ───────────────────────────────────────────────

@pytest.fixture
def everywhere(tmp_path, monkeypatch):
    """An embedding model on disk, added as a writing model and pinned
    (as an app from before could), and chosen for Search by meaning."""
    from src.data.model_registry import register_pretrained_id
    from src.ui.model_picker_widget import LocalModelInfo, save_custom_model
    folder(tmp_path, BGE)
    em.add_own("invented/added-embedder")
    folder(tmp_path, "invented/added-embedder")
    save_custom_model(LocalModelInfo(model_id=BGE, display_name="bge", size_gb=0.1,
                                     description="", ram_required="Unknown", best_for=""))
    register_pretrained_id("invented/added-embedder")
    cc.get_creativeos_config().update(**{meaning.SETTING: f"hf:{BGE}"})
    monkeypatch.setattr("src.ui.local_models_page.downloaded_text_models",
                        lambda: {BGE: 0.1, "invented/added-embedder": 0.1})
    monkeypatch.setattr("src.data.model_registry._hf_cached_ids",
                        lambda: {BGE, "invented/added-embedder"})
    import src.ui.per_task_model_picker as ptp
    ptp._cache_seen.clear()
    return {BGE, "invented/added-embedder"}


def test_never_in_use_as_a_writing_model(everywhere):
    from src.ai import model_limits
    from src.ui import local_models_page as lmp
    assert not (lmp.in_use() & everywhere)
    assert not (model_limits.in_use_ids() & everywhere)


def test_never_in_the_models_list_or_the_active_local_model(app, everywhere):
    from src.ui import local_models_page as lmp
    ids = {m.model_id for m, _h in lmp.rows(show_all=True)}
    assert not (ids & everywhere)


def test_never_in_every_task_or_a_tasks_list_or_more_models(everywhere):
    from src.ui import per_task_model_picker as ptp
    for kw in ({}, {"show_all": True}):
        specs = [s or "" for _l, s, sep in ptp.build_task_picker_options(**kw) if not sep]
        assert not any(s.endswith(m) for s in specs for m in everywhere)


def test_never_in_the_registry_the_critique_and_the_chat_read(everywhere):
    from src.data.model_registry import list_models
    from src.ui.model_picker_widget import get_available_models
    assert not ({e.id for e in list_models()} & everywhere)
    assert not ({m.model_id for m in get_available_models()} & everywhere)


def test_never_use_as_main_model(app, monkeypatch, everywhere):
    from src.ui import model_pages
    d, p = _page(app, monkeypatch)
    for c in p.cards:
        if c.entry.get("model_id") in everywhere or c.entry["id"] in everywhere:
            assert c.entry["kind"] == "embedding"
            assert model_pages.button_for(c.entry) != "Use as main model"
            assert not p.make_main(c.entry)


def test_a_search_with_meaning_off_still_imports_no_torch():
    code = ("import sys; from src.ai.retrieval import embedding_models as em; "
            "em.is_embedding('BAAI/bge-small-en-v1.5'); em.can_run('x/y'); "
            "print('torch' in sys.modules, 'transformers' in sys.modules)")
    out = __import__("subprocess").run([sys.executable, "-c", code], capture_output=True,
                                       text=True, cwd=os.getcwd())
    assert out.stdout.strip().splitlines()[-1] == "False False"


def test_the_launchers_settings_has_the_row_and_the_cards(app, monkeypatch, tmp_path):
    from src.ui import meaning_row
    from src.ui.creativeos_settings_dialog import CreativeOSSettingsDialog
    monkeypatch.setattr("src.ui.local_models_page.downloaded_text_models", lambda: {})
    monkeypatch.setattr("src.ai.task_model.forget", lambda: None)
    folder(tmp_path, "invented/mean-embed")
    dlg = CreativeOSSettingsDialog()
    try:
        got = {}
        monkeypatch.setattr(dlg.config, "update", lambda **kw: got.update(kw))
        assert meaning_row.current(dlg) == ""
        dlg._save_and_close()
        assert meaning.SETTING not in got                    # untouched: nothing new written
        dlg2 = CreativeOSSettingsDialog()
        card = _emb(dlg2.models_page)["invented/mean-embed"]
        card.button.click()
        got.clear()
        monkeypatch.setattr(dlg2.config, "update", lambda **kw: got.update(kw))
        dlg2._save_and_close()
        assert got[meaning.SETTING] == "hf:invented/mean-embed"
        dlg2.close()
    finally:
        dlg.close()
