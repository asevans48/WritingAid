"""Settings ▸ Local Models as Cline sets up its models (2 Dec): the short
list, each model's description and uses, models added from an
OpenAI-compatible server or Hugging Face, and each model's context window,
max input and max output tokens, which the app keeps to.

A stand-in for the dialog (never a full SettingsDialog); nothing reaches
the network, a real server or the keychain.
"""

import os
from types import SimpleNamespace as NS

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import src.config.creativeos_config as cc
from src.ai import context_budget as cb, model_limits as ml
from src.ai.llm_client import LLMProvider
from src.data import model_sources as ms

GEMMA = "mlx-community/gemma-4-31b-it-4bit"
QWEN30 = "mlx-community/Qwen3-30B-A3B-4bit"


@pytest.fixture(autouse=True)
def scratch(tmp_path, monkeypatch):
    folder = tmp_path / "creativeos"
    monkeypatch.setattr(cc, "CREATIVEOS_DIR", folder)
    monkeypatch.setattr(cc, "CREATIVEOS_CONFIG_FILE", folder / "config.json")
    monkeypatch.setattr(cc, "LEGACY_WRITER_CONFIG", tmp_path / "no_legacy.json")
    monkeypatch.setattr(cc, "TRAINED_MODELS_REGISTRY", folder / "trained_models.json")
    monkeypatch.setattr(cc, "_instance", None)
    monkeypatch.setattr(ms, "servers_path", lambda: folder / "model_servers.json")
    import src.ui.model_picker_widget as mpw
    monkeypatch.setattr(mpw, "_custom_models_path", lambda: tmp_path / "custom_models.json")
    monkeypatch.setattr(mpw, "can_use_mlx", lambda: True)
    import src.ai.mlx_utils as mu
    monkeypatch.setattr(mu, "can_use_mlx", lambda: True)
    monkeypatch.setattr(mu, "_local_config", lambda mid: None)
    ml._windows.clear()
    ml._fitted.clear()
    monkeypatch.setattr(ml, "ram_bytes", lambda: 32 * ml.GB)          # a 32 GB computer
    monkeypatch.setattr(ml, "weights_bytes", lambda mid, size_gb=0.0: int(size_gb * ml.GB))
    import src.ui.per_task_model_picker as ptp
    ptp._cache_seen.clear()
    monkeypatch.setattr("src.data.model_registry._hf_cached_ids", lambda: {QWEN30})
    yield tmp_path
    ml._fitted.clear()


@pytest.fixture
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


class Fake:
    """A built model, as the guard sees one."""
    def __init__(self, provider, model, url=""):
        self.provider = provider
        self.model = model
        self.server_url = url
        self.hf_config = NS(model_id=model) if provider == LLMProvider.MLX_LOCAL else None


# ── The short list and the words ─────────────────────────────────────

def test_the_short_list_keeps_whats_here_gemma_4_cydonia_and_skyfall():
    from src.ui.model_picker_widget import MLX_MODELS
    got = [m.model_id for m in ml.shortlist(MLX_MODELS, downloaded={QWEN30})]
    assert QWEN30 in got
    assert {m.model_id for m in MLX_MODELS if "gemma-4" in m.model_id} <= set(got)
    assert "mlx-community/Cydonia-24B-v3.1-4bit" in got
    assert "darthcrawl/skyfall-31b-v4.2-mlx-4bit" in got
    assert "mlx-community/Phi-3-mini-4k-instruct-4bit" not in got
    assert len(got) < len(MLX_MODELS)
    in_use = ml.shortlist(MLX_MODELS, in_use={"mlx-community/Qwen3-4B-4bit"})
    assert "mlx-community/Qwen3-4B-4bit" in [m.model_id for m in in_use]   # a setting uses it


def test_every_short_listed_model_says_what_it_is_and_is_good_for():
    from src.ui.model_picker_widget import MLX_MODELS
    for m in ml.shortlist(MLX_MODELS):
        info = ml.about(m.model_id, m)
        assert info.what and info.uses and info.window >= 32768, m.model_id


# ── The limits and the guard ─────────────────────────────────────────

def test_a_model_here_starts_at_32k_and_8k_and_nothing_is_written():
    here = Fake(LLMProvider.MLX_LOCAL, GEMMA)
    assert cb.context_of(here) == (32768, "the model's starting figure", True)
    assert ml.output_cap(here) == 8192 and ml.input_cap(here) == 0
    assert ml.SETTING not in cc.get_creativeos_config().settings        # rule 11
    online = Fake(LLMProvider.CLAUDE, "claude-sonnet-4")
    assert ml.for_llm(online) == {} and cb.context_of(online)[0] == 200_000


def test_the_writers_limits_are_kept_to(monkeypatch):
    here = Fake(LLMProvider.MLX_LOCAL, GEMMA)
    assert ml.save(GEMMA, context=16384, input=2000, output=1000)
    assert cb.context_of(here) == (16384, "your figure", True)
    g = cb.guard(here, "Hello there.", None, [], 4000)
    assert g.max_tokens == 1000 and g.changed and not g.refused
    assert cb.room(here, 1000) == 2000                                  # the input cap
    long = "word " * 3000                                               # > 2,000 tokens
    g = cb.guard(here, long, None, [], 500)
    assert g.refused and "2,000" in g.refused
    ml.save(GEMMA, 0, 0, 0)
    assert ml.limits(GEMMA)["context"] == 32768 and not ml.limits(GEMMA)["set"]


def test_a_servers_figure_and_its_too_long_correction():
    url = "http://127.0.0.1:9/v1"
    srv = Fake(LLMProvider.SERVER, "critic", url)
    assert ml.for_llm(srv) == {"context": 0, "input": 0, "output": 0, "set": False}
    ml.save(ml.server_key(url, "critic"), context=65536, output=4096)
    assert cb.context_of(srv) == (65536, "your figure", True)
    assert cb.guard(srv, "Hi.", None, [], 6000).max_tokens == 4096
    cb.lower(srv, 12000)                         # the server said "too long": that wins
    assert cb.context_of(srv)[0] == 12000


def test_a_tasks_context_reads_the_writers_figure(monkeypatch):
    ml.save(GEMMA, context=20000)
    assert cb._spec_context({"kind": "mlx", "model_id": GEMMA}) == 20000


# ── The page ─────────────────────────────────────────────────────────

def _stand(app, monkeypatch, on_disk=None):
    from PyQt6.QtWidgets import (QComboBox, QGroupBox, QLabel, QListWidget, QProgressBar,
                                 QPushButton, QVBoxLayout)
    from src.ui import local_models_page as page
    monkeypatch.setattr(page, "downloaded_text_models",
                        lambda: dict(on_disk if on_disk is not None else {QWEN30: 15.0}))
    d = NS(settings={"local_model_id": ""}, downloads=[])
    group = QGroupBox("Download Models")
    lay = QVBoxLayout(group)
    lay.addWidget(QLabel("📝 Storytelling models: …"))
    d.model_list = QListWidget()
    d.model_details_label = QLabel("")
    d.download_progress = QProgressBar()
    d.download_btn = QPushButton("Download Selected Model")
    for w in (d.model_list, d.model_details_label, d.download_progress, d.download_btn):
        lay.addWidget(w)
    d.local_model_combo = QComboBox()
    d.local_model_combo.setEditable(True)
    d._populate_model_list = lambda: page.populate(d)
    d._download_selected_model = lambda: d.downloads.append(d.model_list.currentRow())
    d.model_list.currentRowChanged.connect(lambda r: page.selected(d, r))
    page.install(d, group)
    d.group = group
    return d, page


def _row_of(d, model_id):
    from PyQt6.QtCore import Qt
    for r in range(d.model_list.count()):
        if d.model_list.item(r).data(Qt.ItemDataRole.UserRole).model_id == model_id:
            return r
    return -1


def test_the_page_lists_the_short_list_with_uses_and_every_model_on_request(app, monkeypatch):
    from src.ui.model_picker_widget import MLX_MODELS
    d, page = _stand(app, monkeypatch)
    n = d.model_list.count()
    assert n < len(MLX_MODELS)
    first = d.model_list.item(0).text()
    assert first.startswith("✓ ") and "\n" in first               # here first, uses under it
    assert _row_of(d, QWEN30) == 0
    assert _row_of(d, "mlx-community/Phi-3-mini-4k-instruct-4bit") < 0
    assert d.group.title() == "Models"
    assert d.local_model_combo.count() == n                       # the same short list
    d.show_all_models.setChecked(True)
    assert d.model_list.count() == len(MLX_MODELS)                # nothing removed
    assert _row_of(d, "mlx-community/Phi-3-mini-4k-instruct-4bit") >= 0


def test_choosing_a_model_shows_its_words_and_limits_and_save_keeps_changes_only(
        app, monkeypatch):
    d, page = _stand(app, monkeypatch)
    d.model_list.setCurrentRow(_row_of(d, GEMMA))
    words = d.model_details_label.text()
    assert "Good for:" in words and "Deep critique" in words
    fitted = ml.starting(GEMMA, 17)["context"]
    assert fitted == ml.fits(GEMMA, 17) and 32768 < fitted < 262144    # fitted to 32 GB
    assert d.limit_context.value() == fitted and d.limit_output.value() == 8192
    assert d.limit_input.text() == "Automatic"
    assert "256K" in d.limit_note.text() and "Fitted to this computer (32 GB" in d.limit_note.text()
    assert not d.limit_warning.isVisibleTo(d.group)
    assert page.save(d) == []                                     # nothing changed: nothing
    assert ml.SETTING not in cc.get_creativeos_config().settings
    d.model_list.setCurrentRow(_row_of(d, GEMMA))
    d.limit_output.setValue(2048)
    assert page.save(d) == [GEMMA]
    assert ml.saved(GEMMA) == {"output": 2048}         # the context keeps following the computer
    d.model_list.setCurrentRow(_row_of(d, GEMMA))
    assert d.limit_output.value() == 2048
    d.limit_reset.click()
    assert d.limit_output.value() == 8192
    page.save(d)
    assert ml.saved(GEMMA) == {}


def test_an_output_as_long_as_the_context_is_not_kept(app, monkeypatch):
    d, page = _stand(app, monkeypatch)
    d.model_list.setCurrentRow(_row_of(d, GEMMA))
    d.limit_output.setValue(d.limit_context.value())
    assert "less than the context window" in d.limit_note.text()
    assert page.save(d) == [] and ml.saved(GEMMA) == {}


# ── Add a model… ─────────────────────────────────────────────────────

def test_adding_an_openai_compatible_server_and_removing_it(app, monkeypatch):
    from src.ai import model_server, task_server
    from src.ui.add_model_dialog import AddModelDialog
    monkeypatch.setattr(model_server, "list_models", lambda url, key="", timeout=10:
                        ["critic", "coder", "fast"])
    d, page = _stand(app, monkeypatch)
    box = AddModelDialog()
    assert box.check().startswith("The base URL")
    box.url.setText("http://127.0.0.1:9/v1")
    box.key.setText("sk-test")
    box._list_models()
    box._listing.join(2)
    box._listing_done()
    assert [box.model_id.itemText(i) for i in range(3)] == ["critic", "coder", "fast"]
    box.model_id.setCurrentText("critic")
    box.name.setText("The box: critic")
    box.uses.setText("Whole-book critique")
    box.max_output.setValue(6000)
    assert box.check() == ""
    box.result_entry = box.save()
    got = page.add(d, box)
    key = ml.server_key("http://127.0.0.1:9/v1", "critic")
    assert got["key"] == key
    assert ms.list_servers()[0]["model"] == "critic"
    assert task_server.key_for("http://127.0.0.1:9/v1") == "sk-test"
    assert ml.saved(key)["context"] == ml.ADDED_CONTEXT and ml.saved(key)["output"] == 6000
    r = _row_of(d, key)
    assert r >= 0 and d.model_list.currentRow() == r
    assert "Whole-book critique" in d.model_list.item(r).text()
    assert not d.download_btn.isEnabled() and d.remove_model_btn.isEnabled()
    monkeypatch.setattr(page, "ask", lambda dlg, words: False)
    assert not page.remove(d) and ms.list_servers()                 # Cancel keeps it
    monkeypatch.setattr(page, "ask", lambda dlg, words: True)
    assert page.remove(d) and ms.list_servers() == []
    assert _row_of(d, key) < 0


def test_adding_from_hugging_face_lists_it_and_starts_the_download(app, monkeypatch):
    from src.ui.add_model_dialog import AddModelDialog
    from src.ui.model_picker_widget import load_custom_models
    d, page = _stand(app, monkeypatch)
    box = AddModelDialog()
    box.kind.setCurrentIndex(1)
    assert box.add_btn.text() == "Add and download"
    assert box.context.value() == 0 and box.context.text() == "Fit to this computer"
    box.hf_id.setText("https://huggingface.co/someone/Tiny-Writer-mlx-4bit/tree/main")
    box.description.setText("A tiny writer.")
    assert box.check() == ""
    box.result_entry = box.save()
    page.add(d, box)
    assert [m.model_id for m in load_custom_models()] == ["someone/Tiny-Writer-mlx-4bit"]
    r = _row_of(d, "someone/Tiny-Writer-mlx-4bit")
    assert r >= 0 and d.downloads == [r]                       # the download (it asks first)
    assert "A tiny writer." in d.model_details_label.text()
    box2 = AddModelDialog()
    box2.kind.setCurrentIndex(1)
    box2.hf_id.setText("http://10.0.0.50:4000/v1")
    assert "server" in box2.check()


# ── Fitted to this computer (2 Dec, L.9 (b)) ─────────────────────────

GEMMA_SHAPE = {"per_token": 80 * 1024, "windowed": 800 * 1024, "window": 1024}


def test_the_context_is_fitted_to_the_computers_memory(monkeypatch):
    monkeypatch.setattr(ml, "kv_shape", lambda mid: dict(GEMMA_SHAPE))
    left = 32 * ml.GB - ml.headroom(32 * ml.GB) - 17 * ml.GB - 800 * 1024 * 1024
    assert ml.fits(GEMMA, 17) == left // (80 * 1024) // 1024 * 1024
    assert ml.starting(GEMMA, 17)["context"] == ml.fits(GEMMA, 17)       # under its 256K
    ml._fitted.clear()
    monkeypatch.setattr(ml, "ram_bytes", lambda: 64 * ml.GB)
    assert ml.starting(GEMMA, 17)["context"] == 262144                  # never past its window
    ml._fitted.clear()
    monkeypatch.setattr(ml, "ram_bytes", lambda: 16 * ml.GB)
    assert ml.fits(GEMMA, 17) == 0 and ml.starting(GEMMA, 17)["context"] == ml.LEAST_CONTEXT


def test_the_shape_is_read_from_the_models_config(monkeypatch):
    import src.ai.mlx_utils as mu
    monkeypatch.setattr(mu, "_local_config", lambda mid: {"text_config": {
        "num_hidden_layers": 4, "num_attention_heads": 8, "num_key_value_heads": 2,
        "head_dim": 64, "sliding_window": 512, "num_global_key_value_heads": 1,
        "global_head_dim": 128,
        "layer_types": ["sliding_attention"] * 3 + ["full_attention"]}})
    shape = ml.kv_shape("any/model")
    assert shape == {"per_token": 1 * 1 * 128 * 4, "windowed": 3 * 2 * 64 * 4, "window": 512}
    assert ml.kv_bytes("any/model", 2048) == 512 * 2048 + 1536 * 512


def test_warnings_when_memory_or_disk_may_be_too_little(monkeypatch):
    monkeypatch.setattr(ml, "kv_shape", lambda mid: dict(GEMMA_SHAPE))
    assert ml.memory_warning(GEMMA, 32768, 17) == ""
    words = ml.memory_warning(GEMMA, 262144, 17)
    assert "too little memory" in words and "of 32 GB" in words and "tokens fit" in words
    assert "may not fit in this computer's memory" in ml.memory_warning(GEMMA, 4096, 34)
    assert ml.memory_warning(ml.server_key("http://h/v1", "big"), 10 ** 6) == ""   # a server's
    monkeypatch.setattr(ms, "bytes_on_disk", lambda mid: 0)
    assert "too little room on the disk" in ml.disk_warning(GEMMA, 17, free=5 * ml.GB)
    assert ml.disk_warning(GEMMA, 17, free=500 * ml.GB) == ""


def test_a_servers_model_is_not_fitted_and_its_figures_are_the_writers(app, monkeypatch):
    url = "http://192.168.1.20:8080/v1"                 # on the writer's own network
    key = ml.server_key(url, "big-model")
    assert ml.starting(key) == {"context": 0, "input": 0, "output": 0}
    ms.save_server("Rack", url, "big-model")
    ml.save(key, context=200000, output=16000)
    d, page = _stand(app, monkeypatch)
    d.model_list.setCurrentRow(_row_of(d, key))
    assert d.limit_context.value() == 200000 and d.limit_output.value() == 16000
    assert "nothing is fitted" in d.limit_note.text()
    assert not d.limit_warning.isVisibleTo(d.group)
    d.limit_context.setValue(400000)
    page.save(d)
    assert ml.saved(key)["context"] == 400000 and ml.saved(key)["output"] == 16000


def test_the_page_warns_when_a_context_is_set_too_large(app, monkeypatch):
    monkeypatch.setattr(ml, "kv_shape", lambda mid: dict(GEMMA_SHAPE))
    d, page = _stand(app, monkeypatch)
    d.model_list.setCurrentRow(_row_of(d, GEMMA))
    d.limit_context.setValue(262144)
    assert d.limit_warning.isVisibleTo(d.group) and "too little memory" in d.limit_warning.text()
    assert page.save(d) == [GEMMA] and ml.saved(GEMMA)["context"] == 262144   # still the writer's


def test_a_download_with_too_little_room_asks_first(app, monkeypatch):
    d, page = _stand(app, monkeypatch)
    d.model_list.setCurrentRow(_row_of(d, "mlx-community/gemma-4-31b-it-8bit"))
    asked = []
    monkeypatch.setattr(page, "ask", lambda dlg, words, title="": asked.append(words) or False)
    assert page.room_to_download(d) is False and "may not fit" in asked[0]
    d.model_list.setCurrentRow(_row_of(d, "mlx-community/gemma-4-E2B-it-4bit"))
    monkeypatch.setattr(ms, "free_bytes", lambda where=None: 500 * ml.GB)
    assert page.room_to_download(d) is True and len(asked) == 1


# ── Per-Task Models' short list (2 Dec, L.9 (a)) ─────────────────────

def test_each_tasks_list_is_short_with_more_models_for_the_rest(app):
    from PyQt6.QtWidgets import QComboBox
    from src.ui import per_task_model_picker as ptp
    full = [s for _, s, sep in ptp.build_task_picker_options(show_all=True) if not sep]
    short = [s for _, s, sep in ptp.build_task_picker_options() if not sep]
    assert len(short) < len(full) and ptp.MORE_SENTINEL in short
    assert any(s.endswith(QWEN30) for s in short)                      # on this computer
    assert not any(s.endswith("gemma-4-31b-it-4bit") for s in short)    # N.18: not downloaded
    assert any(s.endswith("gemma-4-31b-it-4bit") for s in full)         # …behind More models…
    assert not any(s.endswith("Phi-3-mini-4k-instruct-4bit") for s in short)
    phi = "mlx:mlx-community/Phi-3-mini-4k-instruct-4bit"
    combo = QComboBox()
    state = ptp.populate_task_combo(combo, phi)                         # a task's own stays
    assert combo.currentData() == phi
    combo.currentIndexChanged.connect(ptp.attach_custom_handler(state, None))
    combo.setCurrentIndex(combo.findData(ptp.MORE_SENTINEL))
    assert combo.findData(ptp.MORE_SENTINEL) < 0 and state["show_all"]
    assert combo.currentData() == phi and ptp.read_task_combo_spec(state) == phi
    assert combo.count() >= len(full)


# ── Settings ▸ Models: one page, one list, both windows (N.18) ───────

def _write_page(app, monkeypatch, on_disk=None):
    """Write's Settings on the L.9 stand-in, with the rest of what the page
    drives and the three old pages to fold away."""
    from PyQt6.QtWidgets import (QCheckBox, QComboBox, QFormLayout, QGroupBox, QLabel,
                                 QLineEdit, QScrollArea, QWidget)
    from src.ui import model_pages
    d, page = _stand(app, monkeypatch, on_disk)
    d.download_status_label = QLabel("")
    d.enable_local_models = QCheckBox("Enable local models")
    d.prefer_local_model = QCheckBox("Use local model instead of API")
    d.default_llm_combo = QComboBox()
    d.default_llm_combo.addItems(["Claude", "ChatGPT", "Gemini", "Server"])
    d.server_group = QGroupBox("Model server")
    form = QFormLayout(d.server_group)
    d.server_url_edit = QLineEdit()
    d.server_model_combo = QComboBox()
    d.server_model_combo.setEditable(True)
    d.server_key_edit = QLineEdit()
    for w in (d.server_url_edit, d.server_model_combo, d.server_key_edit):
        form.addRow(w)
    d.hf_api_key_edit = QLineEdit()
    for key in ("claude", "chatgpt", "gemini"):
        setattr(d, f"{key}_key_edit", QLineEdit())
    d.claude_model_combo, d.openai_model_combo, d.gemini_model_combo = \
        QComboBox(), QComboBox(), QComboBox()
    d.claude_model_combo.addItems(["claude-sonnet-4", "claude-opus-4"])
    d.openai_model_combo.addItems(["gpt-4o"])
    d.gemini_model_combo.addItems(["gemini-pro"])
    d._on_model_selected = lambda r: page.selected(d, r)
    old = []
    for name in ("Model Settings", "API Keys", "Local Models"):
        scroll = QScrollArea()
        inner = QWidget()
        lay = QFormLayout(inner)
        lay.addRow(QLabel(f"The old {name} page"))
        if name == "Model Settings":
            lay.addRow(d.server_group)
        if name == "Local Models":
            lay.addRow(d.group)
        scroll.setWidget(inner)
        old.append(scroll)
    return d, model_pages.build_write(d, *old)


def _cards(p):
    return {c.entry["id"]: c for c in p.cards}


def _chips(card):
    return [ch for ch, _c in card.entry["chips"]]


def test_one_list_local_server_and_online_with_the_button_that_applies(app, monkeypatch):
    from PyQt6.QtWidgets import QLabel
    from src.ui import model_pages
    d, p = _write_page(app, monkeypatch)
    ids = [c.entry["id"] for c in p.cards]
    assert ids[0] == "claude" and _chips(p.cards[0])[0] == "Main"      # the main one first
    assert ids[1] == QWEN30                                             # then what is here
    assert ids[2:4] == ["chatgpt", "gemini"]                            # online, always offered
    later = ids[4:]
    assert sum("gemma-4" in i for i in later) == 6
    assert any("Cydonia" in i for i in later) and any("skyfall" in i for i in later)
    cards = _cards(p)
    assert cards["claude"].button is None                               # the main one: none
    assert cards[QWEN30].button.text() == "Use as main model"
    assert cards["chatgpt"].button.text() == "Add its key…"
    assert cards[GEMMA].button.text() == "Download"
    assert "Not downloaded" in _chips(cards[GEMMA]) and "Needs a key" in _chips(cards["gemini"])
    cards[GEMMA].button.click()
    assert d.downloads == [_row_of(d, GEMMA)]                          # that model, the usual way
    assert d.hf_api_key_edit.parentWidget() is p.hf_key_card            # the key under the list
    words = " ".join(w.text() for w in p.widget.widget().findChildren(QLabel))
    for name in ("Model Settings", "API Keys", "Local Models"):
        assert f"The old {name} page" in words                         # kept, in the fold
    assert not p.fold.content.isVisible()
    assert model_pages.button_for({"kind": "server", "main": False}) == "Use as main model"


def test_a_chosen_card_opens_its_settings_under_it(app, monkeypatch):
    d, p = _write_page(app, monkeypatch)
    cards = _cards(p)
    p.pick(cards["chatgpt"].entry)
    at = p.list_box.indexOf(_cards(p)["chatgpt"])
    assert p.list_box.indexOf(p.details) == at + 1
    assert p.online_box.isVisibleTo(p.details) and not d.limits_box.isVisibleTo(p.details)
    p.key_edit.setText("sk-1")
    p.key_edit.textEdited.emit("sk-1")
    assert d.chatgpt_key_edit.text() == "sk-1"                          # the window's own field
    p.refresh()
    chatgpt = _cards(p)["chatgpt"]
    assert "Needs a key" not in _chips(chatgpt) and chatgpt.button.text() == "Use as main model"
    p.pick(_cards(p)[QWEN30].entry)
    assert d.limits_box.isVisibleTo(p.details) and "Qwen" in d.model_details_label.text()


def test_use_as_main_model_for_each_kind(app, monkeypatch):
    from src.ui import local_models_page as lmp
    d, p = _write_page(app, monkeypatch)
    assert p.make_main(_cards(p)[QWEN30].entry)
    assert d.enable_local_models.isChecked() and d.prefer_local_model.isChecked()
    assert (d.local_model_combo.currentData() or d.local_model_combo.currentText()) == QWEN30
    assert p.cards[0].entry["id"] == QWEN30 and _chips(p.cards[0])[0] == "Main"
    assert not p.make_main(_cards(p)[GEMMA].entry)                     # download it first
    assert not p.make_main(_cards(p)["gemini"].entry)                  # no key yet
    d.gemini_key_edit.setText("AIza-1")
    p.refresh()
    assert p.make_main(_cards(p)["gemini"].entry)
    assert d.default_llm_combo.currentText() == "Gemini" and not d.prefer_local_model.isChecked()
    ms.save_server("Box", "http://192.168.1.50:4000/v1", "critic")
    lmp.refresh(d)
    p.refresh()
    key = ml.server_key("http://192.168.1.50:4000/v1", "critic")
    assert p.make_main(_cards(p)[key].entry)
    assert d.server_url_edit.text() == "http://192.168.1.50:4000/v1"
    assert d.server_model_combo.currentText() == "critic"
    assert d.default_llm_combo.currentText() == "Server"
    ids = [c.entry["id"] for c in p.cards]
    assert ids[0] == "server:http://192.168.1.50:4000/v1" and key not in ids   # one card


def test_add_a_model_online_and_a_server_and_remove_them(app, monkeypatch):
    from src.ui import local_models_page as lmp
    from src.ui.add_model_dialog import AddModelDialog
    d, p = _write_page(app, monkeypatch)
    box = AddModelDialog(online_models=lambda key: ["claude-sonnet-4"], first="online")
    assert box.kind_key() == "online"
    assert box.check() == "Give its API key."
    box.online_key.setText("sk-ant-1")
    assert box.check() == ""
    box.result_entry = box.save()
    assert p.add(box)["key"] == "claude"
    assert d.claude_key_edit.text() == "sk-ant-1" and p.chosen["id"] == "claude"
    monkeypatch.setattr(lmp, "ask", lambda *a, **k: True)
    assert not p.remove(_cards(p)["claude"].entry)                     # the main one stays
    d.chatgpt_key_edit.setText("sk-2")
    p.refresh()
    assert p.remove(_cards(p)["chatgpt"].entry) and d.chatgpt_key_edit.text() == ""
    assert "chatgpt" in _cards(p)                                       # still offered
    ms.save_server("Box", "http://192.168.1.50:4000/v1", "critic")
    key = ml.server_key("http://192.168.1.50:4000/v1", "critic")
    server_box = NS(result_entry={"kind": "server", "key": key})
    assert p.add(server_box)["key"] == key and p.chosen["id"] == key
    assert _chips(_cards(p)[key]) == ["Server", "Added"]
    assert p.remove(_cards(p)[key].entry) and ms.list_servers() == []


def test_write_settings_keeps_its_old_pages_when_a_part_is_missing(app, monkeypatch, capsys):
    from src.ui import model_pages
    d, p = _write_page(app, monkeypatch)
    del d.hf_api_key_edit
    assert model_pages.build_write(d, None, None, None) is None
    assert "missing hf_api_key_edit" in capsys.readouterr().out          # said, not silent


def test_the_launchers_settings_has_one_models_tab_and_saves_as_before(app, monkeypatch):
    from PyQt6.QtWidgets import QTabWidget
    from src.ui.creativeos_settings_dialog import CreativeOSSettingsDialog
    monkeypatch.setattr("src.ui.local_models_page.downloaded_text_models",
                        lambda: {QWEN30: 15.0})
    dlg = CreativeOSSettingsDialog()
    try:
        tabs = dlg.findChild(QTabWidget)
        assert [tabs.tabText(i) for i in range(tabs.count())] == \
            ["Models", "Per-Task Models", "Data Collection"]
        p = dlg.models_page
        ids = [c.entry["id"] for c in p.cards]
        assert ids[0] == "claude" and QWEN30 in ids and GEMMA in ids
        assert "Per-Task Models" in " ".join(
            w.text() for w in p.widget.widget().findChildren(__import__(
                "PyQt6.QtWidgets", fromlist=["QLabel"]).QLabel))
        assert dlg.hf_token.parentWidget() is p.hf_key_card
        got = {}
        monkeypatch.setattr(dlg.config, "update", lambda **kw: got.update(kw))
        monkeypatch.setattr("src.ai.task_model.forget", lambda: None)
        dlg._save_and_close()
        assert got["default_llm"] == "claude" and got["claude_api_key"] == ""
        assert got["huggingface_token"] == "" and got["server_url"] == ""
        assert got["local_model_id"] == "" and got["enable_local_models"] is False
        # a model on this computer as the main one, from the page
        dlg2 = CreativeOSSettingsDialog()
        p2 = dlg2.models_page
        assert p2.make_main(_cards(p2)[QWEN30].entry)
        got.clear()
        monkeypatch.setattr(dlg2.config, "update", lambda **kw: got.update(kw))
        dlg2._save_and_close()
        assert got["local_model_id"] == QWEN30 and got["prefer_local_model"] is True
        dlg2.close()
    finally:
        dlg.close()


# ── Each task's list follows the Models list (N.18, 2 Dec) ───────────

def _task_specs(ptp, **kw):
    return [s for _l, s, sep in ptp.build_task_picker_options(**kw) if not sep]


def test_a_tasks_list_offers_what_models_has_ready(app, monkeypatch):
    from src.ui import per_task_model_picker as ptp
    d, p = _write_page(app, monkeypatch)
    p.widget.show()                                            # an open Settings window
    try:
        specs = _task_specs(ptp)
        assert any(s.endswith(QWEN30) for s in specs)          # on this computer
        assert not any(s.endswith("gemma-4-31b-it-4bit") for s in specs)   # not downloaded
        assert "cloud:claude" not in specs and "cloud:server" not in specs  # no key, no address
        assert ptp.MORE_SENTINEL in specs
        d.claude_key_edit.setText("sk-ant-1")                  # typed on Models, not saved
        d.server_url_edit.setText("http://localhost:8000/v1")
        specs = _task_specs(ptp)
        assert "cloud:claude" in specs and "cloud:server" in specs
        assert "cloud:gemini" not in specs and "cloud:gemini" in _task_specs(ptp, show_all=True)
        assert "cloud:gemini" in _task_specs(ptp, keep={"cloud:gemini"})   # a task's own stays
    finally:
        p.widget.close()
    assert ptp._open_page() is None                            # closed: the saved settings decide


def test_the_task_lists_refresh_and_keep_their_choice(app, monkeypatch):
    from PyQt6.QtWidgets import QComboBox
    from src.ui import per_task_model_picker as ptp
    d, p = _write_page(app, monkeypatch)
    p.widget.show()
    try:
        combo = QComboBox()
        state = ptp.populate_task_combo(combo, "mlx:" + QWEN30)
        combo.setItemText(0, "(none — each task as below)")
        assert combo.findData("cloud:chatgpt") < 0
        d.chatgpt_key_edit.setText("sk-2")
        ptp.refresh_rows({"model_for_plot": state})
        assert combo.findData("cloud:chatgpt") >= 0
        assert combo.currentData() == "mlx:" + QWEN30
        assert combo.itemText(0) == "(none — each task as below)"
    finally:
        p.widget.close()


def test_the_launchers_task_tab_follows_its_models_tab(app, monkeypatch):
    from PyQt6.QtWidgets import QTabWidget
    from src.ui.creativeos_settings_dialog import CreativeOSSettingsDialog
    monkeypatch.setattr("src.ui.local_models_page.downloaded_text_models",
                        lambda: {QWEN30: 15.0})
    dlg = CreativeOSSettingsDialog()
    dlg.show()
    try:
        tabs = dlg.findChild(QTabWidget)
        row = next(iter(dlg.task_rows.values()))
        assert row["combo"].findData("cloud:gemini") < 0
        dlg.gemini_key.setText("AIza-1")                       # given on the Models tab
        tabs.setCurrentIndex(1)                                # Per-Task Models
        assert tabs.tabText(1) == "Per-Task Models"
        assert row["combo"].findData("cloud:gemini") >= 0
    finally:
        dlg.close()


# ── Added models are saved, under the names they use (N.18, 2 Dec) ──

def test_an_online_model_is_saved_under_its_name(app, monkeypatch):
    from src.ui import per_task_model_picker as ptp
    from src.ui.add_model_dialog import AddModelDialog
    d, p = _write_page(app, monkeypatch)
    box = AddModelDialog(online_models=lambda key: ["claude-sonnet-4"], first="online")
    box.online_model.setCurrentText("claude-opus-4-7")          # not in Write's fixed list
    box.online_key.setText("sk-ant-1")
    box.name.setText("Night editor")
    box.uses.setText("Line edits at night")
    box.result_entry = box.save()
    p.add(box)
    assert d.claude_model_combo.currentText() == "claude-opus-4-7"   # kept, not dropped
    assert d.claude_key_edit.text() == "sk-ant-1"                    # saved with Settings
    assert ml.name_of(ml.online_key("claude", "claude-opus-4-7")) == "Night editor"
    card = _cards(p)["claude"]
    assert card.entry["name"] == "Night editor" and "Line edits at night" in card.entry["line"]
    from src.ui import model_pages
    again = model_pages.ModelsPage(p.c)                              # Settings opened again
    assert _cards(again)["claude"].entry["name"] == "Night editor"
    again.widget.show()
    try:
        labels = [l for l, _s, sep in ptp.build_task_picker_options() if not sep]
        assert any("Night editor" in l and "Claude" in l for l in labels)
    finally:
        again.widget.close()


def test_a_server_model_is_saved_under_its_name(app, monkeypatch):
    from src.ui import local_models_page as lmp
    from src.ui import model_pages
    from src.ui.add_model_dialog import AddModelDialog
    d, p = _write_page(app, monkeypatch)
    box = AddModelDialog(first="server")
    box.url.setText("http://192.168.1.50:4000/v1")
    box.model_id.setCurrentText("critic")
    box.name.setText("Box critic")
    box.result_entry = box.save()
    p.add(box)
    assert [s["name"] for s in ms.list_servers()] == ["Box critic"]   # on disk at once
    key = ml.server_key("http://192.168.1.50:4000/v1", "critic")
    assert _cards(p)[key].entry["name"] == "Box critic"
    lmp.refresh(d)
    again = model_pages.ModelsPage(p.c)                              # Settings opened again
    assert _cards(again)[key].entry["name"] == "Box critic"
    assert again.make_main(_cards(again)[key].entry)
    first = again.cards[0].entry
    assert first["kind"] == "server" and first["name"] == "Box critic"   # one card, its name


def test_a_hugging_face_model_is_saved_under_its_name(app, monkeypatch):
    from src.ui import local_models_page as lmp
    from src.ui import model_pages
    from src.ui.add_model_dialog import AddModelDialog
    d, p = _write_page(app, monkeypatch)
    d.no_download = True
    box = AddModelDialog(first="hf")
    box.hf_id.setText("https://huggingface.co/org/story-7b-mlx")
    box.name.setText("Story 7B")
    box.result_entry = box.save()
    p.add(box)
    from src.ui.model_picker_widget import load_custom_models
    assert [(m.model_id, m.display_name) for m in load_custom_models()] == \
        [("org/story-7b-mlx", "Story 7B")]
    lmp.refresh(d)
    again = model_pages.ModelsPage(p.c)
    card = _cards(again)["org/story-7b-mlx"]
    assert card.entry["name"] == "Story 7B" and "Added" in _chips(card)


def test_the_launcher_saves_an_added_online_model(app, monkeypatch):
    from src.ui.add_model_dialog import AddModelDialog
    from src.ui.creativeos_settings_dialog import CreativeOSSettingsDialog
    monkeypatch.setattr("src.ui.local_models_page.downloaded_text_models", lambda: {})
    dlg = CreativeOSSettingsDialog()
    try:
        p = dlg.models_page
        box = AddModelDialog(online_models=p.c.online_models, first="online")
        box.provider.setCurrentIndex(box.provider.findData("gemini"))
        box.online_model.setCurrentText("gemini-2.5-pro")
        box.online_key.setText("AIza-1")
        box.name.setText("Long reader")
        box.result_entry = box.save()
        p.add(box)
        assert _cards(p)["gemini"].entry["name"] == "Long reader"
        got = {}
        monkeypatch.setattr(dlg.config, "update", lambda **kw: got.update(kw))
        monkeypatch.setattr("src.ai.task_model.forget", lambda: None)
        dlg._save_and_close()
        assert got["gemini_api_key"] == "AIza-1" and got["gemini_model"] == "gemini-2.5-pro"
    finally:
        dlg.close()


# ── A.4: the writer's tier for a model, in Settings ▸ Models ─────────

def test_the_tier_is_chosen_beside_the_limits_and_kept_on_save(app, monkeypatch):
    from src.ai import model_tier
    d, p = _write_page(app, monkeypatch)
    here = next(c.entry for c in p.cards if c.entry["id"] == QWEN30)
    p.pick(here)
    assert d.limit_tier.currentData() == model_tier.AUTOMATIC
    d.limit_tier.setCurrentIndex(d.limit_tier.findData("large"))
    assert ml.saved(QWEN30).get("tier") is None                    # not until Save
    page_mod = __import__("src.ui.local_models_page", fromlist=["save"])
    assert QWEN30 in page_mod.save(d)
    assert ml.saved(QWEN30)["tier"] == "large" and model_tier.chosen(QWEN30) == "large"
    claude = next(c.entry for c in p.cards if c.entry["id"] == "claude")
    p.pick(claude)
    p.online_tier.setCurrentIndex(p.online_tier.findData("mid"))
    page_mod.save(d)
    key = ml.online_key("claude", d.claude_model_combo.currentText())
    assert model_tier.chosen(key) == "mid"
    p.pick(claude)
    assert p.online_tier.currentData() == "mid"                    # shown again
    p.pick(here)
    d.limit_tier.setCurrentIndex(d.limit_tier.findData(model_tier.AUTOMATIC))
    page_mod.save(d)
    assert "tier" not in ml.saved(QWEN30)


def test_the_launchers_save_keeps_a_models_limits_and_tier(app, monkeypatch):
    from src.ui.creativeos_settings_dialog import CreativeOSSettingsDialog
    monkeypatch.setattr("src.ui.local_models_page.downloaded_text_models",
                        lambda: {QWEN30: 15.0})
    monkeypatch.setattr("src.ai.task_model.forget", lambda: None)
    dlg = CreativeOSSettingsDialog()
    try:
        p = dlg.models_page
        p.pick(next(c.entry for c in p.cards if c.entry["id"] == QWEN30))
        host = p.host
        host.limit_tier.setCurrentIndex(host.limit_tier.findData("mid"))
        host.limit_output.setValue(4096)
        dlg._save_and_close()
        assert ml.saved(QWEN30).get("tier") == "mid"
        assert ml.saved(QWEN30).get("output") == 4096           # before A.4 these were lost
    finally:
        dlg.close()
