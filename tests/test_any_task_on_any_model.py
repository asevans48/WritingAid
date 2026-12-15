"""Any task on any model (piece L.1).

Fake models and a fake OpenAI-compatible server on 127.0.0.1 (shut down
after each test). No real model, no real network. The settings files are
temporary; the writer's are never read.

For each of the ten places the audit found (larger_models.md, *What was
found*): with every task's setting empty, the same model is built with the
same arguments as before L.1; with the task set to a server, the request
arrives there; with the server silent, the place's usual model stands in
and the notice names the task whose setting holds the server.
"""

import io
import json
import sys
import threading
import tokenize
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from types import SimpleNamespace as NS

import pytest

from src.ai import task_model, task_server, voice_llm, word_suggest
from src.ai.llm_client import HuggingFaceConfig, LLMProvider
from src.config import ai_config as aic
from src.config import creativeos_config as cc

ROOT = Path(__file__).resolve().parent.parent
REAL_GET_LLM = word_suggest.get_llm        # conftest stands it in with "no model"
sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(ROOT / "scripts"))


# ── Settings, the default model and the notices ──────────────────────

@pytest.fixture(autouse=True)
def cfg(tmp_path, monkeypatch):
    folder = tmp_path / "creativeos"
    monkeypatch.setattr(cc, "CREATIVEOS_DIR", folder)
    monkeypatch.setattr(cc, "CREATIVEOS_CONFIG_FILE", folder / "config.json")
    monkeypatch.setattr(cc, "LEGACY_WRITER_CONFIG", tmp_path / "no_legacy.json")
    monkeypatch.setattr(cc, "TRAINED_MODELS_REGISTRY", folder / "trained_models.json")
    monkeypatch.setattr(cc, "_instance", None)
    task_model.forget()
    yield cc.get_creativeos_config()
    task_model.forget()
    task_server.set_notifier(None)


CLOUD = {"default_llm": "claude", "prefer_local_model": False, "enable_local_models": False,
         "local_model_id": ""}
LOCAL = {"default_llm": "claude", "prefer_local_model": True, "enable_local_models": True,
         "local_model_id": "mlx-community/gemma-4-12b-it-4bit", "local_model_device": "auto",
         "local_model_quantization": "4bit", "local_model_trust_remote_code": False}


class FakeAI:
    """AI Settings: a key for Claude, models named after the provider."""

    def __init__(self, settings, keys=("claude",), off=False):
        self.settings, self.keys, self.off = dict(settings), set(keys), off

    def get_settings(self):
        return dict(self.settings)

    def get_api_key(self, name):
        return f"k-{name}" if name in self.keys else ""

    def get_model(self, name):
        return f"m-{name}"

    def is_ai_disabled(self):
        return self.off

    def get_local_model_settings(self):
        return {"quantization": "none", "trust_remote_code": True}


@pytest.fixture
def ai(monkeypatch):
    def use(settings=CLOUD, **kw):
        fake = FakeAI(settings, **kw)
        monkeypatch.setattr(aic, "_ai_config", fake)
        return fake
    use()
    return use


class Built:
    """Stands in for ``LLMClient``: records how it was built and answers."""
    made = []

    def __init__(self, provider=None, api_key="", model=None, hf_config=None, **kw):
        self.provider, self.api_key, self.hf_config, self.kw = provider, api_key, hf_config, kw
        self.model = model or getattr(hf_config, "model_id", "") or "default-model"
        self.args = {k: v for k, v in (("provider", provider), ("api_key", api_key),
                                       ("model", model),
                                       ("hf_config", vars(hf_config) if hf_config else None))
                     if v not in ("", None)}
        self.asked = []
        Built.made.append(self)

    def generate_text(self, prompt, system_prompt=None, max_tokens=0, temperature=0.7, **kw):
        self.asked.append(prompt)
        return "Answer from the usual model."


@pytest.fixture
def built(monkeypatch):
    import src.ai.llm_client as lc
    Built.made = []
    monkeypatch.setattr(lc, "LLMClient", Built)
    return Built.made


@pytest.fixture
def notices():
    said = []
    task_server.set_notifier(said.append)
    yield said
    task_server.set_notifier(None)


class FakeServer:
    def __init__(self, reply="Answer from the server."):
        self.reply, self.requests = reply, []
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def _send(self, data, code=200):
                body = json.dumps(data).encode()
                self.send_response(code)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def do_GET(self):
                self._send({"data": [{"id": "critic"}, {"id": "fast"}]})

            def do_POST(self):
                n = int(self.headers.get("Content-Length") or 0)
                outer.requests.append(json.loads(self.rfile.read(n) or b"{}"))
                self._send({"choices": [{"message": {"content": outer.reply}}]})

        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self.httpd.server_address[1]}"
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self.thread.start()

    def close(self):
        self.httpd.shutdown()
        self.httpd.server_close()
        self.thread.join(5)


@pytest.fixture
def server():
    s = FakeServer()
    yield s
    s.close()


def _closed_port() -> str:
    import socket
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    return f"http://127.0.0.1:{port}"


def _set(cfg, task, url, model="critic"):
    cfg.set(f"model_for_{task}", task_server.spec_for(url, model))


@pytest.fixture
def qapp():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


# ── Today's models, written out as each place built them before L.1 ──

def _today_local(s):
    return {"provider": LLMProvider.MLX_LOCAL, "hf_config": vars(HuggingFaceConfig(
        model_id=s["local_model_id"], use_local=True, device=s.get("local_model_device", "auto"),
        quantization=s.get("local_model_quantization", "none")
        if s.get("local_model_quantization") != "none" else None,
        trust_remote_code=s.get("local_model_trust_remote_code", False)))}


# L.6 (section 3 (d), 29 Nov): a server's stand-in is never an online model,
# so the tests of a silent server give this computer a model to stand in
# (local models on, not preferred: the usual model is still the cloud one).
HOME_TOO = dict(CLOUD, enable_local_models=True,
                local_model_id="mlx-community/gemma-4-12b-it-4bit")

FULL_CLOUD = {"provider": LLMProvider.CLAUDE, "api_key": "k-claude", "model": "m-claude"}
BARE_CLOUD = {"provider": LLMProvider.CLAUDE}


def _only(built):
    assert len(built) == 1, [b.args for b in built]
    return built[0].args


# ── The ten places ───────────────────────────────────────────────────
# Each entry: the task it follows, a function giving the model the place
# uses (building it as the place does), and the model it built before L.1
# for the cloud and the local settings.

def _longform():
    from src.ui.main_window import LongFormWriterWorker
    return LongFormWriterWorker._build_llm(None)


def _insertion():
    from src.ui.main_window import _InsertionEditWorker
    return _InsertionEditWorker._build_llm(None)


def _video():
    from src.ui.main_window import MainWindow
    return MainWindow._build_video_studio_llm_client(None)


def _speakers():
    from src.ui.rephrase_dialog import RephraseDialog
    return RephraseDialog._get_or_build_llm(None)


def _world_word():
    from src.ui.world_word_dialog import WorldWordDialog
    ns = NS()
    WorldWordDialog._init_llm(ns)
    return ns.llm_client


def _field_suggestions():
    from src.ai.field_synthesizer import get_llm_client
    return get_llm_client()


def _export_summary():
    return task_model.for_task("general")


BUILDERS = [
    # (name, task, builder, cloud today, local today)
    ("long-form writing", "rephrase", _longform, BARE_CLOUD, "local"),
    ("insert here", "rephrase", _insertion, BARE_CLOUD, "local"),
    ("Video Studio", "general", _video, FULL_CLOUD, "local"),
    ("Rephrase's speakers", "rephrase", _speakers, FULL_CLOUD, "speakers-local"),
    ("world-word window", "worldbuilding", _world_word, FULL_CLOUD, "local"),
    ("field suggestions", "worldbuilding", _field_suggestions, FULL_CLOUD, None),
]


@pytest.mark.parametrize("name,task,build,cloud,local", BUILDERS, ids=[b[0] for b in BUILDERS])
def test_with_every_task_empty_each_place_builds_todays_model(name, task, build, cloud, local,
                                                              ai, built):
    ai(CLOUD)
    build()
    assert _only(built) == cloud
    built.clear()
    ai(LOCAL)
    llm = build()
    if local is None:                     # the local model already in memory is used
        assert llm is None and not built
    elif local == "speakers-local":       # its own reading of "quantization"
        args = _only(built)
        assert args["hf_config"]["quantization"] == "4bit"
        assert args["provider"] == LLMProvider.MLX_LOCAL
    else:
        assert _only(built) == _today_local(LOCAL)


@pytest.mark.parametrize("name,task,build,cloud,local", BUILDERS, ids=[b[0] for b in BUILDERS])
def test_with_the_task_set_to_a_server_the_request_arrives_there(name, task, build, cloud, local,
                                                                 ai, built, server, cfg):
    _set(cfg, task, server.url)
    llm = build()
    assert isinstance(llm, task_server.TaskServerClient) and not built
    assert llm.generate_text("Hello?") == "Answer from the server."
    assert server.requests[-1]["model"] == "critic"


@pytest.mark.parametrize("name,task,build,cloud,local", BUILDERS, ids=[b[0] for b in BUILDERS])
def test_with_the_server_silent_the_usual_model_stands_in_and_the_task_is_named(
        name, task, build, cloud, local, ai, built, notices, cfg):
    _set(cfg, task, _closed_port())
    ai(HOME_TOO)                                  # L.6: the stand-in is at home
    llm = build()
    assert llm.generate_text("Hello?") == "Answer from the usual model."
    label = cc.TASK_MODEL_LABELS[f"model_for_{task}"]
    assert notices and f"“{label}”" in notices[0]
    assert task_model.stood_in(llm)
    assert task_model.made_by(llm).endswith(", standing in for the server")


def test_general_reaches_an_empty_task_and_its_server_is_named_as_generals(ai, built, notices,
                                                                          cfg):
    """Plot empty, General on a server that doesn't answer: the notice names
    General, whose setting holds the server (it used to name the task)."""
    cfg.set("model_for_general", task_server.spec_for(_closed_port(), "fast"))
    llm = task_model.chosen("plot")
    assert llm.task == "general"
    llm.generate_text("x")
    assert "“General chat / lookup”" in notices[0] and "Plot" not in notices[0]


# The summary, the chat's compaction and the Assistant's chat run whole.

def _summary_handler(monkeypatch):
    from src.ui import main_window as mw
    got = {}

    class Summ:
        _ai_handler = None

        def needs_update(self, p):
            return True

        def set_ai_handler(self, fn):
            got["fn"] = fn

        def update_project_summary(self, p):
            pass
    import src.ai.project_summarizer as ps
    monkeypatch.setattr(ps, "get_project_summarizer", lambda: Summ())
    ns = NS(current_project=object())
    mw.MainWindow._update_project_summary(ns)
    ns._summary_worker.wait(5000)
    return got["fn"]


def test_the_project_summary_follows_general(ai, built, server, cfg, qapp, monkeypatch):
    handler = _summary_handler(monkeypatch)
    assert handler("Summarise.") == "Answer from the usual model."
    assert _only(built) == FULL_CLOUD
    built.clear()
    _set(cfg, "general", server.url)
    assert handler("Summarise.") == "Answer from the server." and not built


def test_shortening_a_long_chat_follows_general(ai, built, server, cfg, notices):
    ai(HOME_TOO)                                  # L.6: the stand-in is at home
    from src.ui.main_window import MainWindow
    turns = [{"role": "user", "content": "Where is Mara?"}]
    assert MainWindow._summarize_old_turns(None, turns) == "Answer from the usual model."
    assert _only(built) == FULL_CLOUD
    built.clear()
    _set(cfg, "general", server.url)
    assert MainWindow._summarize_old_turns(None, turns) == "Answer from the server."
    _set(cfg, "general", _closed_port())
    assert MainWindow._summarize_old_turns(None, turns) == "Answer from the usual model."
    assert "“General chat / lookup”" in notices[0]


def _chat(mode, message="Hi"):
    from src.ui.main_window import ChatWorker
    worker = ChatWorker(message, {}, mode)
    out = {}
    worker.finished.connect(lambda *a: out.setdefault("reply", a))
    worker.error.connect(lambda e: out.setdefault("error", e))
    worker.run()
    return out


@pytest.mark.parametrize("mode,task", [("general", "general"), ("plot", "plot"),
                                       ("writer", "rephrase")])
def test_the_assistants_chat_follows_the_task_of_its_mode(mode, task, ai, built, server, cfg,
                                                         qapp):
    _set(cfg, task, server.url)
    out = _chat(mode)
    assert "error" not in out, out
    assert server.requests and not built


def test_the_chat_with_every_task_empty_uses_todays_model(ai, built, qapp):
    out = _chat("general")
    assert "error" not in out
    assert built[0].args == FULL_CLOUD
    built.clear()
    ai(LOCAL)
    _chat("general")
    assert built[0].args == _today_local(LOCAL)
    built.clear()
    ai(CLOUD, keys=())
    out = _chat("general")                       # A.8: rule 1, an answer from the project
    assert "error" not in out and "no key for claude" in out["reply"][0]
    assert "Settings ▸ Models" in out["reply"][0]


def test_the_chat_keeps_a_trained_model_its_old_way(ai, built, cfg, tmp_path, qapp):
    model_dir = tmp_path / "mine"
    model_dir.mkdir()
    cc.save_trained_models([{"name": "mine", "path": str(model_dir)}])
    cfg.set("model_for_general", "trained:mine")
    _chat("general")
    assert built[0].args["hf_config"]["model_id"] == str(model_dir)
    assert built[0].args["hf_config"]["trust_remote_code"] is False      # the chat's own setting


def test_the_chat_with_the_server_silent_is_answered_by_the_stand_in(ai, built, cfg, notices,
                                                                     qapp):
    _set(cfg, "general", _closed_port())
    out = _chat("general")
    # A.4: the default model here is Claude, online, which never stands in
    # (L.6), and the silent server never stands in for itself: the chat
    # says the model did not answer, never shows the failure as its answer
    assert out["error"].startswith("The model did not answer")
    assert "reply" not in out
    assert built and "“General chat / lookup”" in notices[0]
    assert "Claude (online) was not asked" in notices[0]


# The Rephrase window's agent.

def _rephrase_agent():
    from src.ui.rephrase_dialog import RephraseDialog

    class Radio:
        def __init__(self):
            self.text, self.enabled, self.checked = "Cloud LLM", True, False

        def setText(self, t):
            self.text = t

        def setToolTip(self, t):
            pass

        def setEnabled(self, on):
            self.enabled = on

        def setChecked(self, on):
            self.checked = on

        def setVisible(self, on):
            pass
    ns = NS(project=None, cloud_radio=Radio(), local_radio=Radio(),
            python_mode_label=NS(setText=lambda t: None, setVisible=lambda v: None))
    RephraseDialog._init_agent(ns)
    return ns


def test_the_rephrase_windows_agent_follows_writing(ai, built, server, cfg):
    ns = _rephrase_agent()
    assert _only(built) == FULL_CLOUD and ns.agent.llm is built[0]
    built.clear()
    _set(cfg, "rephrase", server.url)
    ns = _rephrase_agent()
    assert isinstance(ns.agent.llm, task_server.TaskServerClient) and not built
    assert "your Writing model" in ns.cloud_radio.text and ns.cloud_radio.enabled
    assert ns.agent.llm.generate_text("x") == "Answer from the server."


def test_the_rephrase_windows_agent_without_a_key_is_as_before(ai, built, monkeypatch):
    # A.8: no key and no local model on this computer: the Python-library
    # rewrite (it used to try a local model that was never downloaded)
    ai(CLOUD, keys=())
    ns = _rephrase_agent()
    assert ns.agent.llm is None and ns.agent.use_python_libraries
    assert not ns.cloud_radio.enabled and not ns.local_radio.enabled
    # with local models on: the model on this computer (A.8: cloud_only
    # falls back to it when there is no key)
    from src.data import model_sources
    monkeypatch.setattr(model_sources, "on_disk", lambda mid: "yes")
    ai(dict(LOCAL, prefer_local_model=False), keys=())
    ns = _rephrase_agent()
    assert not ns.agent.use_python_libraries and ns.agent.llm is not None
    assert ns.agent.llm.args["hf_config"]["model_id"] == LOCAL["local_model_id"]


def test_the_rephrase_windows_speaker_detection_follows_writing(ai, built, server, cfg):
    from src.ui.rephrase_dialog import RephraseDialog
    _set(cfg, "rephrase", server.url)
    agent = NS(_init_cloud_llm=True)
    ns = NS(agent=agent, chapter_content="Mara ran. “Run,” she said.",
            original_text="“Run,” she said.", surrounding_before="", surrounding_after="",
            project=None, chapter=None)
    RephraseDialog._detect_speaker_for_rephrase(ns)
    assert server.requests and not built


# The chapter planner (and Feedback, which asks through it).

def _planner(llm_client=None):
    from src.ui.manuscript_editor import ChapterEditor
    ns = NS(_llm_client=llm_client, _handle_local_model_request=lambda p: "LOCAL")
    return ChapterEditor._handle_planner_ai_request(ns, "Plan the chapter.", "Auto")


def test_the_planners_cloud_path_works_now(ai, built):
    """It read ``_llm_client._provider`` and called ``.generate``, neither of
    which exists, so with a cloud key it failed before any model was asked."""
    from src.ai import default_models
    client = default_models.cloud_only()
    assert client.args == FULL_CLOUD
    assert _planner(client) == "Answer from the usual model."


def test_the_planner_follows_plot(ai, built, server, cfg, notices):
    ai(HOME_TOO)                                  # L.6: the stand-in is at home
    _set(cfg, "plot", server.url)
    assert _planner() == "Answer from the server."
    _set(cfg, "plot", _closed_port())
    assert _planner() == "Answer from the usual model."
    assert "“Plot / outline generation”" in notices[0]


def test_the_planner_with_every_task_empty_is_as_before(ai, built):
    assert _planner() == "LOCAL"                 # no client given: the local model, as before


# A character's Personality assessment and Strengthen profile, Worldbuilding's
# Strengthen: their windows are large, so the call line is read.

CALL_LINES = [
    ("src/ui/characters_widget.py", 'task_model.for_task("character", default_models.personality)'),
    ("src/ui/characters_widget.py", 'task_model.for_task("character", default_models.standard)'),
    ("src/ui/worldbuilding/strengthen_element.py", "get_llm_client()"),
    ("src/ai/field_synthesizer.py", "task_model.for_task(task, default_models.field_synth)"),
    ("src/ai/field_synthesizer.py", 'llm_client = get_llm_client("character")'),
    ("src/ui/export_summary_dialog.py", 'task_model.for_task("general")'),
    ("src/ui/main_window.py", 'task_model.for_task("rephrase", default_models.bare, unless_off=True)'),
    ("src/ui/main_window.py", 'task_model.for_task("general", default_models.video, unless_off=True)'),
    ("src/ui/main_window.py", 'task_model.for_task("general", default_models.standard)'),
    ("src/ui/manuscript_editor.py", 'task_model.chosen("plot")'),
    ("src/ui/scorecard_widget.py", "book_llm(grader._analysis_model_spec())"),
]


@pytest.mark.parametrize("path,line", CALL_LINES)
def test_each_place_asks_for_its_tasks_model(path, line):
    assert line in (ROOT / path).read_text(encoding="utf-8")


def test_the_personality_assessment_model_is_todays_with_character_empty(ai, built, monkeypatch):
    from src.ai import default_models
    import src.ai.mlx_utils as mu
    task_model.for_task("character", default_models.personality)
    assert _only(built) == {"provider": LLMProvider.CLAUDE, "api_key": "k-claude"}
    built.clear()
    ai(LOCAL, keys=())
    monkeypatch.setattr(mu, "can_use_mlx", lambda: True)
    task_model.for_task("character", default_models.personality)
    assert _only(built) == {"provider": LLMProvider.MLX_LOCAL, "model": LOCAL["local_model_id"]}


def test_the_strengthen_profile_follows_character(ai, built, server, cfg):
    from src.ai import default_models
    task_model.for_task("character", default_models.standard)
    assert _only(built) == FULL_CLOUD
    _set(cfg, "character", server.url)
    llm = task_model.for_task("character", default_models.standard)
    assert llm.generate_text("x") == "Answer from the server."


def test_export_summary_follows_general(ai, built, server, cfg, monkeypatch):
    from src.ai import task_llm
    sentinel = object()
    monkeypatch.setattr(task_llm, "build_default_llm", lambda: sentinel)
    assert task_model.for_task("general") is sentinel       # as before: the default model
    _set(cfg, "general", server.url)
    assert isinstance(task_model.for_task("general"), task_server.TaskServerClient)


def test_ai_turned_off_still_means_no_model_where_it_did(ai, built, server, cfg):
    _set(cfg, "rephrase", server.url)
    _set(cfg, "general", server.url)
    ai(CLOUD, off=True)
    assert _longform() is None and _insertion() is None and _video() is None


def test_the_choosers_keep_their_chains(ai, built, cfg, monkeypatch):
    """for_task calls the existing choosers; their chains are unchanged."""
    from src.ai import adaptation, task_llm
    marks = {"crit": object(), "ws": object(), "ad": object()}
    monkeypatch.setattr(task_llm, "build_critique_llm", lambda spec="": marks["crit"])
    monkeypatch.setattr(word_suggest, "get_llm", lambda: marks["ws"])
    monkeypatch.setattr(adaptation, "get_llm", lambda: marks["ad"])
    assert task_model.for_task("critique") is marks["crit"]
    assert task_model.for_task("rephrase") is marks["ws"]
    assert task_model.for_task("adaptation") is marks["ad"]
    assert task_model.chosen("voice") is None             # empty: the voice jobs' own models


# ── Book check & long reads ──────────────────────────────────────────

def test_the_new_task_has_its_row_after_critique():
    keys = cc.TASK_MODEL_KEYS
    assert keys.index("model_for_book") == keys.index("model_for_critique") + 1
    assert cc.TASK_MODEL_LABELS["model_for_book"] == "Book check & long reads"
    assert "Critique & analysis" in cc.TASK_MODEL_HELP["model_for_book"]
    assert cc.SHARED_LLM_DEFAULTS["model_for_book"] == ""


def test_book_empty_uses_the_critique_model(ai, built, cfg, monkeypatch):
    from src.ai import task_llm
    crit = object()
    monkeypatch.setattr(task_llm, "build_critique_llm", lambda spec="": crit)
    assert task_model.book_llm() is crit


def test_book_with_only_a_default_model_uses_it(ai, built):
    """Section 3 (b): the book check falls back to the default model."""
    llm = task_model.book_llm()
    assert llm is built[0] and built[0].args == FULL_CLOUD
    assert task_model.book_llm(include_default=False) is None


def test_book_set_is_used_by_the_book_check_and_not_by_the_improve_windows_critique(
        ai, built, server, cfg, monkeypatch):
    _set(cfg, "book", server.url)
    cfg.set("model_for_critique", "cloud:claude")
    llm = task_model.book_llm()
    assert isinstance(llm, task_server.TaskServerClient) and llm.task == "book"
    assert llm.generate_text("Read the book.") == "Answer from the server."
    # The Improve window's critique keeps the Critique model.
    from src.ui import passage_critique_dialog as pcd
    critique, _error = pcd._build_llm()
    assert critique is not llm and getattr(critique, "args", {}).get("provider") == LLMProvider.CLAUDE


def test_the_scorecards_book_check_letter_and_proofreading_use_the_book_task(
        ai, built, server, cfg, qapp):
    """The scorecard's one model factory serves the book check (with the
    proofreading inside it) and the editorial letter."""
    from src.ui import scorecard_widget as sw
    from PyQt6.QtWidgets import QGroupBox, QVBoxLayout, QWidget
    _set(cfg, "book", server.url)
    host = QWidget()
    lay = QVBoxLayout(host)
    group = QGroupBox("Set-up")
    lay.addWidget(group)
    from PyQt6.QtCore import QObject, pyqtSignal

    class Grader(QObject):
        expand_statement_requested = pyqtSignal(str)
    grader = Grader()
    grader._analysis_model_spec = lambda: ""
    try:
        card = sw.install_scorecard(grader, lay, [group])
        llm = card.llm_factory()
        assert isinstance(llm, task_server.TaskServerClient) and llm.task == "book"
        card._bg_timer.stop()
    finally:
        host.deleteLater()


def test_a_silent_book_server_hands_over_to_the_critique_and_says_book(ai, built, cfg, notices):
    ai(HOME_TOO)                                  # L.6: the stand-in is at home
    _set(cfg, "book", _closed_port())
    llm = task_model.book_llm()
    assert llm.generate_text("x") == "Answer from the usual model."
    assert "“Book check & long reads”" in notices[0]


def test_the_critiques_own_server_is_named_as_the_critiques(ai, built, cfg, notices):
    from src.ai import task_llm
    cfg.set("model_for_critique", task_server.spec_for(_closed_port(), "critic"))
    task_llm.build_critique_llm().generate_text("x")
    assert "“Critique & analysis”" in notices[0]


# ── An older settings file ───────────────────────────────────────────

def test_an_older_settings_file_opens_unchanged(tmp_path, monkeypatch):
    folder = tmp_path / "old"
    folder.mkdir()
    old = {"default_llm": "claude", "model_for_critique": "cloud:claude",
           "model_for_general": ""}
    path = folder / "config.json"
    text = json.dumps(old, indent=2)
    path.write_text(text, encoding="utf-8")
    monkeypatch.setattr(cc, "CREATIVEOS_DIR", folder)
    monkeypatch.setattr(cc, "CREATIVEOS_CONFIG_FILE", path)
    monkeypatch.setattr(cc, "_instance", None)
    c = cc.get_creativeos_config()
    assert c.get("model_for_book") == ""
    assert path.read_text(encoding="utf-8") == text            # opening writes nothing


# ── Use this server for… ─────────────────────────────────────────────

def _box(qapp, task_label="Voice profiling", current=None, answer=True, asked=None):
    from src.ui.task_server_dialog import TaskServerDialog

    def confirm(text):
        if asked is not None:
            asked.append(text)
        return answer
    return TaskServerDialog(task_label, "", None, current=current, confirm=confirm)


def test_the_box_ticks_the_task_being_set_and_greys_it(qapp):
    dlg = _box(qapp, "Plot / outline generation")
    try:
        box = dlg.ticks["model_for_plot"]
        assert box.isChecked() and not box.isEnabled()
        assert len(dlg.ticks) == len(cc.TASK_MODEL_KEYS)
        assert dlg.also() == []
        dlg.every.setChecked(True)
        assert set(dlg.also()) == set(cc.TASK_MODEL_KEYS) - {"model_for_plot"}
        dlg.ticks["model_for_general"].setChecked(False)
        assert not dlg.every.isChecked()
    finally:
        dlg.deleteLater()


def test_ticking_three_tasks_writes_three_settings_and_no_others(qapp, cfg, server):
    from src.ui import per_task_model_picker as pk
    from PyQt6.QtWidgets import QComboBox
    cfg.set("model_for_plot", "cloud:claude")
    cfg.save()
    before = json.loads(cc.CREATIVEOS_CONFIG_FILE.read_text(encoding="utf-8"))
    combo = QComboBox()
    state = pk.populate_task_combo(combo, "")
    spec = task_server.spec_for(server.url, "critic")
    asked = []

    def ask(label, start, parent):
        dlg = _box(qapp, label, current=pk._current_specs(None), asked=asked)
        dlg.url.setText(server.url)
        dlg.model.setCurrentText("critic")
        for key in ("model_for_plot", "model_for_worldbuilding", "model_for_book"):
            dlg.ticks[key].setChecked(True)
        dlg._ok()
        try:
            return (dlg.spec(), dlg.also()) if dlg.result() else None
        finally:
            dlg.deleteLater()
    pk.open_server_dialog(state, None, "Voice profiling", ask=ask)
    assert pk.read_task_combo_spec(state) == spec            # the row itself, saved with Settings
    after = json.loads(cc.CREATIVEOS_CONFIG_FILE.read_text(encoding="utf-8"))
    changed = {k for k in after if after[k] != before.get(k)}
    assert changed == {"model_for_plot", "model_for_worldbuilding", "model_for_book"}
    assert all(after[k] == spec for k in changed)
    assert list(after) == list(before)                         # the rest as it was, in order
    # One question, naming the one task whose model it replaces.
    assert asked == ["Plot / outline generation uses claude now. Use the server instead?"]


def test_in_settings_the_other_rows_show_the_server_and_nothing_is_written_yet(qapp, cfg,
                                                                              server):
    from src.ui import per_task_model_picker as pk
    from PyQt6.QtWidgets import QComboBox
    cfg.save()
    before = cc.CREATIVEOS_CONFIG_FILE.read_bytes()
    rows = {k: pk.populate_task_combo(QComboBox(), cfg.get(k, "")) for k in cc.TASK_MODEL_KEYS}
    spec = task_server.spec_for(server.url, "fast")
    pk.open_server_dialog(rows["model_for_voice"], None, "Voice profiling",
                          ask=lambda *a: (spec, ["model_for_plot", "model_for_general"]),
                          rows=rows)
    for key in ("model_for_voice", "model_for_plot", "model_for_general"):
        assert pk.read_task_combo_spec(rows[key]) == spec
    assert pk.read_task_combo_spec(rows["model_for_critique"]) == ""
    assert cc.CREATIVEOS_CONFIG_FILE.read_bytes() == before   # Settings' Save writes them


def test_cancel_and_no_write_nothing(qapp, cfg, server):
    from src.ui import per_task_model_picker as pk
    from PyQt6.QtWidgets import QComboBox
    cfg.set("model_for_plot", "cloud:claude")
    before = cc.CREATIVEOS_CONFIG_FILE.read_bytes()
    state = pk.populate_task_combo(QComboBox(), "")
    pk.open_server_dialog(state, None, "Voice profiling", ask=lambda *a: None)     # Cancel
    assert pk.read_task_combo_spec(state) == ""
    # "No" to the question: the box stays open and nothing is written.
    asked = []
    dlg = _box(qapp, "Voice profiling", current={"model_for_plot": "cloud:claude"},
               answer=False, asked=asked)
    try:
        dlg.url.setText(server.url)
        dlg.key.setText("a-new-key")
        dlg.ticks["model_for_plot"].setChecked(True)
        dlg._ok()
        assert asked and dlg.result() == 0
    finally:
        dlg.deleteLater()
    assert cc.CREATIVEOS_CONFIG_FILE.read_bytes() == before
    assert task_server.key_for(server.url) == ""


def test_no_question_when_nothing_is_replaced(qapp, server):
    asked = []
    dlg = _box(qapp, "Voice profiling", current={}, asked=asked)
    try:
        dlg.url.setText(server.url)
        dlg.ticks["model_for_plot"].setChecked(True)
        dlg._ok()
        assert not asked and dlg.result() == 1
    finally:
        dlg.deleteLater()


def test_the_question_names_each_task_and_its_model():
    from src.ui.task_server_dialog import question
    assert question([("Plot / outline generation", "Cydonia 24B")]) == \
        "Plot / outline generation uses Cydonia 24B now. Use the server instead?"
    two = question([("Plot / outline generation", "Cydonia 24B"), ("Worldbuilding", "claude")])
    assert two.endswith("Use the server for them instead?") and "Worldbuilding uses claude" in two


def test_the_key_stays_under_its_address(qapp, cfg, server):
    dlg = _box(qapp, "Voice profiling", current={})
    try:
        dlg.url.setText(server.url)
        dlg.key.setText("secret-1")
        dlg.every.setChecked(True)
        dlg._ok()
    finally:
        dlg.deleteLater()
    assert task_server.key_for(server.url) == "secret-1"
    assert "secret" not in dlg.spec()


# ── A changed setting is picked up without a restart ─────────────────

def test_a_changed_server_address_reaches_word_suggestions_without_a_restart(ai, built, cfg,
                                                                            monkeypatch):
    monkeypatch.setattr(word_suggest, "get_llm", REAL_GET_LLM)
    first, second = FakeServer("first"), FakeServer("second")
    try:
        _set(cfg, "rephrase", first.url)
        assert word_suggest.get_llm().generate_text("x") == "first"
        _set(cfg, "rephrase", second.url)
        assert word_suggest.get_llm().generate_text("x") == "first"     # kept until…
        task_model.forget()                                            # …Settings saves
        assert word_suggest.get_llm().generate_text("x") == "second"
    finally:
        first.close()
        second.close()


def test_saving_settings_or_the_box_forgets_the_kept_clients():
    for path in ("src/ui/settings_dialog.py", "src/ui/creativeos_settings_dialog.py",
                 "src/ui/task_server_dialog.py"):
        assert "task_model.forget()" in (ROOT / path).read_text(encoding="utf-8"), path


def test_forget_drops_every_kept_client(monkeypatch):
    from src.ai import character_tests
    word_suggest._LLM["llm"] = object()
    voice_llm._clients[("x", "")] = object()
    character_tests.set_session("cloud:claude")
    task_model.forget()
    assert not word_suggest._LLM and not voice_llm._clients
    assert character_tests.session_spec() is None


# ── A result made by a stand-in says so (L4) ─────────────────────────

def test_a_stand_ins_test_card_says_it_stood_in(ai, built, cfg):
    ai(HOME_TOO)                                  # L.6: the stand-in is at home
    _set(cfg, "character", _closed_port())
    llm = task_model.chosen("character")
    llm.generate_text("x")
    res = task_model.say_stood_in(llm, {"short": "Gemma 4 12B", "model": "gemma"})
    assert res["short"] == "Gemma 4 12B, standing in for the server" and res["model"] == "gemma"
    plain = task_model.say_stood_in(Built(), {"short": "Gemma 4 12B"})
    assert plain["short"] == "Gemma 4 12B"


# ── The guard (L3): no feature builds its own client ─────────────────

ALLOWED = {
    "src/ai/task_llm.py", "src/ai/task_model.py", "src/ai/default_models.py",
    "src/ai/agent_suite.py",
    # images, video, speech: not writing tasks
    "src/ai/image_generation_agent.py",
    "src/ui/export_audio_dialog.py", "src/services/tts_service.py",
    # Dataset Curation (the Training Studio until decision 38), the Model
    # Builder and its corpus: not writing tasks
    "src/ui/dataset_curation_window.py", "src/ai/model_builder_agent.py",
    "src/data/corpus_adapters.py",
}


def builds_a_client(source: str) -> bool:
    """True when ``LLMClient(`` is called in the code (not a comment or a
    string)."""
    names = [t for t in tokenize.generate_tokens(io.StringIO(source).readline)
             if t.type in (tokenize.NAME, tokenize.OP)]
    return any(a.string == "LLMClient" and b.string == "("
               for a, b in zip(names, names[1:]))


def offenders(root: Path, allowed=ALLOWED):
    out = []
    for f in sorted((root / "src").rglob("*.py")):
        rel = f.relative_to(root).as_posix()
        if rel not in allowed and builds_a_client(f.read_text(encoding="utf-8")):
            out.append(rel)
    return out


def test_no_feature_builds_its_own_model_client():
    assert offenders(ROOT) == []


def test_the_guard_finds_a_planted_client(tmp_path):
    (tmp_path / "src" / "ui").mkdir(parents=True)
    (tmp_path / "src" / "ui" / "fine.py").write_text(
        '# LLMClient(provider) in a comment\ns = "LLMClient(x)"\n', encoding="utf-8")
    assert offenders(tmp_path) == []
    (tmp_path / "src" / "ui" / "planted.py").write_text(
        "from src.ai.llm_client import LLMClient\nllm = LLMClient (provider=None)\n",
        encoding="utf-8")
    assert offenders(tmp_path) == ["src/ui/planted.py"]


# ── Projects are not touched (rule 11) ───────────────────────────────

@pytest.mark.parametrize("kind", ["novel", "video_series", "podcast", "editorial_series",
                                  "journalism"])
def test_a_project_of_each_kind_opens_and_saves_unchanged(kind, cfg, tmp_path, monkeypatch,
                                                          server):
    from datetime import datetime
    import src.models.project as model
    from kind_samples import build
    from src.models.project import WriterProject

    class Frozen(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime(2026, 11, 30, 9, 0, 0)
    monkeypatch.setattr(model, "datetime", Frozen)
    folder = tmp_path / "proj"
    p = build(kind, folder)
    WriterProject.load_project(p.project_path).save_project(p.project_path)

    def files():
        return {f: f.read_bytes() for f in folder.rglob("*") if f.is_file()}
    before = files()
    for key in cc.TASK_MODEL_KEYS:                    # every task on a server, the book's too
        cfg.set(key, task_server.spec_for(server.url, "critic"))
    task_model.forget()
    WriterProject.load_project(p.project_path).save_project(p.project_path)
    assert files() == before


def test_a_novel_from_before_opens_and_saves_byte_for_byte(cfg, monkeypatch, server):
    import shutil
    from datetime import datetime
    import src.models.project as model
    from test_project_compat import _v1_project_dir
    from src.models.project import WriterProject

    class Frozen(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime(2026, 11, 30, 9, 0, 0)
    monkeypatch.setattr(model, "datetime", Frozen)
    d, path = _v1_project_dir()
    try:
        WriterProject.load_project(str(path)).save_project(str(path))
        first = {f: f.read_bytes() for f in d.rglob("*") if f.is_file()}
        cfg.set("model_for_book", task_server.spec_for(server.url, "critic"))
        WriterProject.load_project(str(path)).save_project(str(path))
        assert {f: f.read_bytes() for f in d.rglob("*") if f.is_file()} == first
    finally:
        shutil.rmtree(d, ignore_errors=True)
