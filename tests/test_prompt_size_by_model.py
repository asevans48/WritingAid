"""Prompt size by the model, not the place (piece L.3).

``model_profile.size`` (compact · standard · large) from the writer's choice,
the ``compact_prompts`` attribute, the context size, the size in the name,
then where the model runs; ``is_local_llm`` answers "compact"; the on-device
lock follows ``on_device``; the A server… box says what Automatic found; the
book check's estimate follows the size.

Rule 11: with no model setup changed, every feature's prompt is the text it
was before, byte for byte (each feature run with a recording fake under the
old ``is_local_llm``, kept here word for word, and under the new). Fake
models and a stand-in server on 127.0.0.1 only; the settings file is a
temporary one.
"""

import json
import sys
from pathlib import Path
from types import SimpleNamespace as NS

import pytest

from src.ai import box_route, model_profile as mp, server_profiles, task_model, task_server
from src.ai.llm_client import LLMProvider
from src.config import creativeos_config as cc

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT / "scripts"))

URL = "http://127.0.0.1:9/v1"           # never asked: the fakes record, nothing is sent


@pytest.fixture(autouse=True)
def cfg(tmp_path, monkeypatch):
    folder = tmp_path / "creativeos"
    monkeypatch.setattr(cc, "CREATIVEOS_DIR", folder)
    monkeypatch.setattr(cc, "CREATIVEOS_CONFIG_FILE", folder / "config.json")
    monkeypatch.setattr(cc, "LEGACY_WRITER_CONFIG", tmp_path / "no_legacy.json")
    monkeypatch.setattr(cc, "TRAINED_MODELS_REGISTRY", folder / "trained_models.json")
    monkeypatch.setattr(cc, "_instance", None)
    monkeypatch.setattr(box_route, "POLL_FIRST", 0.05)
    monkeypatch.setattr(box_route, "POLL_MOST", 0.1)
    from src.ai import readiness as rd
    monkeypatch.setattr(rd.Scanner, "_languagetool_ready", staticmethod(lambda: False))
    from src.utils.proofing import LanguageToolEngine
    monkeypatch.setattr(LanguageToolEngine, "ensure_started", lambda self: False)
    from src.ai import character_tests as ct
    monkeypatch.setattr(ct, "downloaded_models", lambda: [])
    monkeypatch.setattr(ct, "choice", lambda: None)
    ct.set_session(None)
    task_model.forget()
    server_profiles.reset_memory(answered_too=True)
    yield cc.get_creativeos_config()
    from src.models import project_kind as pk
    ct.set_session(None)
    pk.set_current(None)
    pk.forget()
    task_model.forget()
    server_profiles.reset_memory(answered_too=True)
    task_server.set_notifier(None)


def _set_up(url=URL, models=None, context=None):
    """The writer pressed Test (or set the models up): a stored profile."""
    prof = {"route": "completions", "models": models or {}}
    if context:
        prof["context"] = context
    assert server_profiles.save(url, prof)


def _old_is_local_llm(llm):
    """``chapter_analysis_agent.is_local_llm`` as it was before L.3, word
    for word."""
    forced = getattr(llm, "compact_prompts", None)
    if isinstance(forced, bool):
        return forced
    provider = getattr(llm, "provider", None)
    value = getattr(provider, "value", provider)
    return isinstance(value, str) and value.lower() in {"mlx_local", "huggingface_local"}


class Rec:
    """A recording model: every prompt and system prompt it is sent."""

    def __init__(self, provider, model="the-model", url="", compact=None, reply="NONE"):
        self.provider, self.model, self.reply = provider, model, reply
        if url:
            self.server_url = url
        if compact is not None:
            self.compact_prompts = compact
        self.sent = []

    def generate_text(self, prompt, system_prompt=None, *args, **kw):
        self.sent.append((prompt, system_prompt if system_prompt is not None
                          else kw.get("system")))
        return self.reply


def _shapes():
    """Every kind of model a feature meets, none of them set up anew."""
    return {
        "on device (Gemma 4 26B)": lambda: Rec(LLMProvider.MLX_LOCAL, "gemma-4-26b-it-4bit"),
        "on device (Hugging Face)": lambda: Rec(LLMProvider.HUGGINGFACE_LOCAL, "phi-4"),
        "online (Claude)": lambda: Rec(LLMProvider.CLAUDE, "claude-sonnet"),
        "online, small by name": lambda: Rec(LLMProvider.HUGGINGFACE, "Llama-3.1-8B-Instruct"),
        "a server never set up": lambda: Rec(LLMProvider.SERVER, "gemma-4-e4b", url=URL),
        "a fake that says compact": lambda: Rec(None, "fake", compact=True),
        "a fake that says not": lambda: Rec(None, "fake", compact=False),
        "a fake with no provider": lambda: Rec(None, "fake"),
    }


# ── size ─────────────────────────────────────────────────────────────

def test_gemma_on_device_is_compact():
    assert mp.size(Rec(LLMProvider.MLX_LOCAL, "mlx-community/gemma-4-26b-it-4bit")) == "compact"


def test_a_small_model_behind_a_server_set_up_is_compact():
    llm = task_server.TaskServerClient(URL, "gemma-4-e4b")
    assert mp.size(llm) == "standard"                 # never set up: as before
    _set_up()
    assert mp.size(llm) == "compact"
    assert mp.size(task_server.TaskServerClient(URL, "Cydonia-24B-v3")) == "compact"


def test_a_120b_model_on_a_server_is_large_and_a_middle_one_standard():
    _set_up()
    assert mp.size(task_server.TaskServerClient(URL, "qwen-3.8-120b")) == "large"
    assert mp.size(task_server.TaskServerClient(URL, "llama-3.3-70b")) == "standard"


def test_a_cloud_model_is_standard_whatever_its_name():
    assert mp.size(Rec(LLMProvider.CLAUDE, "claude-opus")) == "standard"
    assert mp.size(Rec(LLMProvider.HUGGINGFACE, "Llama-3.1-8B-Instruct")) == "standard"
    assert mp.size(Rec(LLMProvider.CHATGPT, "gpt-oss-120b")) == "standard"


def test_a_small_context_is_compact_whatever_the_name():
    _set_up(context=8000)
    assert mp.size(task_server.TaskServerClient(URL, "qwen-3.8-120b")) == "compact"
    _set_up(context=131072)
    assert mp.size(task_server.TaskServerClient(URL, "qwen-3.8-120b")) == "large"


def test_the_writers_choice_beats_everything():
    _set_up(context=8000, models={"gemma-4-e4b": {"prompt_size": "large"},
                                  "critic": {"prompt_size": "compact"}})
    big = task_server.TaskServerClient(URL, "gemma-4-e4b")
    big.compact_prompts = True                        # the attribute is step 2
    assert mp.size(big) == "large"
    assert mp.size(task_server.TaskServerClient(URL, "critic")) == "compact"


def test_a_role_name_gives_no_size_and_automatic_says_so():
    _set_up()
    assert mp.size(task_server.TaskServerClient(URL, "critic")) == "standard"
    assert mp.automatic("critic") == ("standard", "the name gives no size")
    assert mp.automatic("qwen-3.8-120b") == ("large", "from 120b")
    assert mp.automatic("gemma-4-e4b") == ("compact", "from e4b")
    assert mp.automatic("critic", 8000) == ("compact", "from a context of 8,000")


def test_the_size_in_a_name():
    cases = {"gemma-4-e4b": 4, "Gemma 4 26B": 26, "Cydonia-24B-v3.1-4bit": 24,
             "qwen-3.8-120b": 120, "Qwen3-30B-A3B": 30, "Mixtral-8x7B": 56,
             "Qwen2.5-0.5B-Instruct": 0.5, "models--mlx-community--gemma-3-27b-it-4bit": 27,
             "critic": None, "fast": None, "gpt-4o": None, "claude-3.5-sonnet": None,
             "phi-3-mini-4k": None, "Llama-3.1-405B": 405}
    for name, want in cases.items():
        got = mp.params_in(name)
        assert (got[0] if got else None) == want, name


def test_a_large_model_asks_nothing_new_yet():
    _set_up(models={"qwen-3.8-120b": {"prompt_size": "large"}})
    from src.ai.chapter_analysis_agent import is_local_llm
    llm = task_server.TaskServerClient(URL, "qwen-3.8-120b")
    assert mp.size(llm) == "large" and is_local_llm(llm) is False


def test_size_never_raises_and_none_is_standard(monkeypatch):
    assert mp.size(None) == "standard"
    monkeypatch.setattr(server_profiles, "has", lambda url: 1 / 0)
    assert mp.size(task_server.TaskServerClient(URL, "gemma-4-e4b")) == "standard"


# ── on_device ────────────────────────────────────────────────────────

def test_on_device_is_false_for_a_server_of_any_size():
    _set_up(models={"tiny-1b": {"prompt_size": "compact"}})
    for name in ("tiny-1b", "gemma-4-e4b", "qwen-3.8-120b", "critic"):
        llm = task_server.TaskServerClient(URL, name)
        assert mp.on_device(llm) is False
    assert mp.size(task_server.TaskServerClient(URL, "tiny-1b")) == "compact"
    assert mp.on_device(Rec(LLMProvider.MLX_LOCAL)) and mp.on_device(
        Rec(LLMProvider.HUGGINGFACE_LOCAL))
    assert not mp.on_device(Rec(LLMProvider.CLAUDE)) and not mp.on_device(None)
    assert mp.on_device(Rec(None, compact=True))      # a fake, as before


def test_a_compact_server_never_takes_the_on_device_lock():
    import threading
    from src.ai import submission_package as sp
    from src.ai import voice_naming as vn
    from src.ai.mlx_utils import MLX_GENERATE_LOCK
    _set_up(models={"gemma-4-e4b": {"prompt_size": "compact"}})
    llm = Rec(LLMProvider.SERVER, "gemma-4-e4b", url=URL, reply="NAME: x")
    assert mp.size(llm) == "compact"
    held = threading.Event()
    release = threading.Event()

    def other():
        with MLX_GENERATE_LOCK:
            held.set()
            release.wait(5)
    t = threading.Thread(target=other)
    t.start()
    held.wait(5)
    try:                                   # another feature generating on-device
        assert vn.ask(llm, "Name it", wait=0) == "NAME: x"
        assert sp.generate(llm, "Draft it", 50) == "NAME: x"
    finally:
        release.set()
        t.join()


# ── Rule 11: every caller sees what it saw before ────────────────────

#: Every module that decides "compact" for a feature, and the function it
#: calls to decide (directly, or through its own small wrapper).
DECIDERS = {
    "src.ai.chapter_analysis_agent": "is_local_llm",
    "src.ai.analysis_reports": "is_local_llm",
    "src.ai.claims_report": "is_local_llm",
    "src.ai.hook_report": "is_local_llm",
    "src.ai.character_tests": "is_compact",
    "src.ai.submission_package": "_is_local",
    "src.ai.voice_naming": "_is_local",
    "src.ai.overdescription": "_is_local",
    "src.ai.adaptation": "_is_local",
    "src.ai.media_package": "_is_local",
    "src.ai.readiness_checks.editor": "_compact",
}

#: Every file that asks, so a new caller is added here (and to the Outcome).
CALLERS = {
    "src/ui/passage_critique_dialog.py", "src/ui/overdescription_panel.py",
    "src/ui/title_variants_ui.py", "src/ai/reader_eye.py", "src/ui/next_fixes.py",   # P.7
    "src/ai/passage_pace.py", "src/ai/who_said_it.py", "src/ai/who_knows.py",
    "src/ai/character_interview.py", "src/ai/editorial_letter.py", "src/ai/passage_tone.py",
    "src/ai/whose_head.py", "src/ai/emotion_report.py", "src/ai/analysis_reports.py",
    "src/ai/voice_profiles.py", "src/ai/character_tests.py", "src/ai/reader_engagement.py",
    "src/ai/submission_package.py", "src/ai/chapter_analysis_agent.py",
    "src/ai/claims_report.py", "src/ai/series_recap.py", "src/ai/hook_opening.py",
    "src/ai/report_fit.py",                         # X.10: the overall summary
    "src/ai/article_package.py", "src/ai/voice_profile.py", "src/ai/character_analysis.py",
    "src/ai/setups_payoffs.py", "src/ai/overdescription.py", "src/ai/callbacks.py",
    "src/ai/guest_questions.py", "src/ai/facts_check.py", "src/ai/media_package.py",
    "src/ai/voice_naming.py", "src/ai/hook_report.py", "src/ai/continuity_analysis.py",
    "src/ai/readiness.py", "src/ai/adaptation.py", "src/ai/wants_subtext.py",
    "src/ai/readiness_checks/story.py", "src/ai/whose_narration.py", "src/ai/senses.py",
    "src/ai/cold_read.py", "src/ai/readiness_checks/editor.py",
    "src/ai/readiness_checks/opening.py",
    "src/ai/relations.py",                                                            # C.10
    "src/ai/subproject_context.py",                                                   # J.10
    "src/ai/studio_context.py",                                                      # B.9 (J.10's _compact)
}


def test_every_caller_is_known_and_asks_through_is_local_llm():
    import re
    asks = re.compile(r"\b(is_local_llm|is_compact|_is_local|_compact)\(")
    found = set()
    for path in (ROOT / "src").rglob("*.py"):
        rel = path.relative_to(ROOT).as_posix()
        if rel in ("src/ai/model_profile.py",):
            continue
        code = "\n".join(line.split("#", 1)[0] for line in path.read_text("utf-8").splitlines())
        if asks.search(code):
            found.add(rel)
    assert found == CALLERS
    # Nothing outside the profile picks a prompt by the provider's name.
    for rel in CALLERS - {"src/ai/chapter_analysis_agent.py"}:
        text = (ROOT / rel).read_text("utf-8")
        assert "mlx_local" not in text and "huggingface_local" not in text, rel


@pytest.mark.parametrize("module,name", sorted(DECIDERS.items()))
def test_each_callers_decision_is_what_it_was(module, name):
    import importlib
    decide = getattr(importlib.import_module(module), name)
    for shape, make in _shapes().items():
        llm = make()
        assert bool(decide(llm)) == _old_is_local_llm(llm), (module, shape)
    assert bool(decide(None)) is False


def test_is_local_llm_matches_the_old_one_for_real_clients():
    from src.ai.chapter_analysis_agent import is_local_llm
    for provider in LLMProvider:
        for name in ("gemma-4-e4b", "qwen-3.8-120b", "critic", ""):
            fake = Rec(provider, name, url=URL if provider is LLMProvider.SERVER else "")
            assert is_local_llm(fake) == _old_is_local_llm(fake), (provider, name)
    client = task_server.TaskServerClient(URL, "gemma-4-e4b")
    assert is_local_llm(client) is False == _old_is_local_llm(client)


# Features run end to end with a recording fake.

def _tone_project(tmp_path):
    from test_tone import _project
    return _project(tmp_path)


def _passage_feature(module, fn):
    def run(llm, tmp_path):
        import importlib
        from test_tone import _passage
        p = _tone_project(tmp_path)
        getattr(importlib.import_module(module), fn)(llm, p, _passage(), p.manuscript.chapters[1])
    return run


def _character_feature(module, fn):
    def run(llm, tmp_path):
        import importlib
        p = _tone_project(tmp_path)
        if fn == "ask":
            getattr(importlib.import_module(module), fn)(
                llm, p, p.characters[0], None, "c2", [], "What do you fear?")
        else:
            getattr(importlib.import_module(module), fn)(llm, p, p.characters[0],
                                                         p.manuscript.chapters[1])
    return run


def _arc(llm, tmp_path):
    from src.ai import emotion_report
    p = _tone_project(tmp_path)
    emotion_report.model_arc(llm, p, p.manuscript.chapters[1], p.manuscript.chapters[1].content)


def _who(llm, tmp_path):               # needs earlier speakers: its own test's book
    import test_who_said_it as tw
    from src.ai import who_said_it
    p = tw._project(tmp_path)
    who_said_it.model_who(llm, p, tw._passage(), p.manuscript.chapters[1], text=tw.PIER)


def _narration(llm, tmp_path):
    import test_whose_narration as tn
    from src.ai import character_prompts as cp
    from src.ai import whose_narration
    p = tn._project(tmp_path)
    ch = p.manuscript.chapters[-1]
    passage = cp.Passage("\n".join(ch.content.split("\n")[:3]), 0, True, ch.title)
    whose_narration.model_narration(llm, p, passage, ch, text=ch.content)


def _voice(llm, tmp_path):            # needs a speaker's lines elsewhere
    import test_tests_tab as tt
    from src.ai import character_prompts as cp
    from src.ai import character_tests
    p = tt._project(tmp_path)
    for ch in p.manuscript.chapters:
        try:
            character_tests.model_voice(llm, p, cp.Passage(ch.content, 0, True, ch.title), ch)
        except Exception:
            pass


def _report(rt_name):
    def run(llm, tmp_path):
        from test_critique_canon_reports import _run
        from src.ai.chapter_analysis_agent import ReportType
        _run(ReportType[rt_name], llm)
    return run


def _submission(kind):
    def run(llm, tmp_path):
        from src.ai import submission_package as sp
        from test_submission_package import _project
        sp.draft(llm, kind, _project(tmp_path))
    return run


FEATURES = {
    **{f"{m}.{fn}": _passage_feature(f"src.ai.{m}", fn) for m, fn in (
        ("passage_pace", "model_pace"),
        ("who_knows", "model_knows"), ("passage_tone", "model_tone"),
        ("whose_head", "model_pov"), ("reader_engagement", "model_engage"),
        ("hook_opening", "model_hook"), ("setups_payoffs", "model_setups"),
        ("facts_check", "model_facts"), ("wants_subtext", "model_wants"),
        ("senses", "model_senses"),
        ("cold_read", "model_cold"), ("character_tests", "model_emotion"),
        ("character_tests", "model_personality"))},
    "who_said_it.model_who": _who,
    "whose_narration.model_narration": _narration,
    "character_tests.model_voice": _voice,
    "character_tests.model_test": _character_feature("src.ai.character_tests", "model_test"),
    "character_interview.ask": _character_feature("src.ai.character_interview", "ask"),
    "emotion_report.model_arc": _arc,
    **{f"critique.{rt}": _report(rt) for rt in (
        "PACING", "VOICE", "TENSION", "PLOT", "DIALOG", "STYLE", "CANON", "GRAMMAR",
        "CHARACTER", "WORLDBUILDING")},
    **{f"submission_package.{k}": _submission(k) for k in ("synopsis", "query", "blurb")},
}

_PATCHED = ("src.ai.chapter_analysis_agent", "src.ai.analysis_reports",
            "src.ai.claims_report", "src.ai.hook_report")


def _sent(feature, make, tmp_path, monkeypatch, old):
    import importlib
    with monkeypatch.context() as m:
        if old:
            for mod in _PATCHED:
                m.setattr(importlib.import_module(mod), "is_local_llm", _old_is_local_llm)
        llm = make()
        try:
            FEATURES[feature](llm, tmp_path)
        except Exception:
            pass                           # a reply the parser refuses: the prompt was sent
        return llm.sent


@pytest.mark.parametrize("feature", sorted(FEATURES))
def test_each_feature_sends_what_it_sent_before(feature, tmp_path, monkeypatch):
    shapes = _shapes()
    for shape in ("on device (Gemma 4 26B)", "online (Claude)", "online, small by name",
                  "a server never set up"):
        before = _sent(feature, shapes[shape], tmp_path / "a", monkeypatch, old=True)
        after = _sent(feature, shapes[shape], tmp_path / "b", monkeypatch, old=False)
        assert before, (feature, shape)
        assert [(p.replace(str(tmp_path / "a"), "~"), s) for p, s in before] == \
            [(p.replace(str(tmp_path / "b"), "~"), s) for p, s in after], (feature, shape)


@pytest.mark.parametrize("feature", sorted(FEATURES))
def test_a_large_model_gets_the_standard_prompt_and_a_compact_one_the_compact(
        feature, tmp_path, monkeypatch):
    """L1: no large prompt exists yet, so large is standard; a small server
    set up gets exactly what a small model on this computer gets."""
    name = "gemma-4-e4b"
    _set_up(models={name: {"prompt_size": "large"}})
    large = _sent(feature, lambda: Rec(LLMProvider.SERVER, name, url=URL), tmp_path / "a",
                  monkeypatch, old=False)
    standard = _sent(feature, lambda: Rec(LLMProvider.CLAUDE, name), tmp_path / "b",
                     monkeypatch, old=False)
    norm = lambda sent, d: [(p.replace(str(d), "~"), s) for p, s in sent]   # noqa: E731
    assert norm(large, tmp_path / "a") == norm(standard, tmp_path / "b")
    _set_up(models={name: {"prompt_size": "compact"}})
    small = _sent(feature, lambda: Rec(LLMProvider.SERVER, name, url=URL), tmp_path / "c",
                  monkeypatch, old=False)
    here = _sent(feature, lambda: Rec(LLMProvider.MLX_LOCAL, name), tmp_path / "d",
                 monkeypatch, old=False)
    assert norm(small, tmp_path / "c") == norm(here, tmp_path / "d")


def test_most_features_have_a_compact_prompt_at_all(tmp_path, monkeypatch):
    """The comparison above means something: compact and standard differ."""
    differ = 0
    for feature in FEATURES:
        a = _sent(feature, lambda: Rec(LLMProvider.MLX_LOCAL, "m"), tmp_path / "a",
                  monkeypatch, old=False)
        b = _sent(feature, lambda: Rec(LLMProvider.CLAUDE, "m"), tmp_path / "b",
                  monkeypatch, old=False)
        differ += a != b
    assert differ >= len(FEATURES) * 2 // 3


# ── Through a stand-in server ────────────────────────────────────────

def test_a_small_model_on_a_stand_in_server_is_sent_the_compact_prompt(tmp_path, monkeypatch):
    from test_server_as_connection import Box
    from test_tone import REPLY, _passage
    from src.ai import passage_tone as pt
    box = Box(models=("gemma-4-e4b", "critic"), reply=REPLY)
    try:
        def reached(name):
            box.requests.clear()
            p = _tone_project(tmp_path / name)
            pt.model_tone(task_server.TaskServerClient(box.url, name), p, _passage(),
                          p.manuscript.chapters[1])
            msgs = [r[3] for r in box.requests if r[1] == "/v1/chat/completions"
                    and isinstance(r[3], dict) and r[3].get("messages")]
            return msgs[-1]["messages"][-1]["content"]
        untested = reached("gemma-4-e4b")
        assert task_server.examine(box.url, model="gemma-4-e4b")["ok"]   # Test: set up
        small = reached("gemma-4-e4b")
        critic = reached("critic")
        here = _sent("passage_tone.model_tone", lambda: Rec(LLMProvider.MLX_LOCAL, "g"),
                     tmp_path / "d", monkeypatch, old=False)[-1][0]
        online = _sent("passage_tone.model_tone", lambda: Rec(LLMProvider.CLAUDE, "g"),
                       tmp_path / "e", monkeypatch, old=False)[-1][0]
        assert untested == online             # before Test: as before
        assert small == here != online        # after Test: compact, from e4b
        assert critic == online               # a role name: standard
    finally:
        box.close()


# ── The A server… box says what Automatic found ──────────────────────

@pytest.fixture
def qapp():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def test_the_box_says_what_automatic_found(qapp):
    from src.ui.task_server_dialog import TaskServerDialog
    dlg = TaskServerDialog("Critique & analysis", task_server.spec_for(URL, "qwen-3.8-120b"))
    try:
        dlg.show_result({"ok": True, "message": "Connected.", "models": [
            "qwen-3.8-120b", "critic", "gemma-4-e4b"], "profile": {
            "route": "completions", "listed": ["qwen-3.8-120b", "critic", "gemma-4-e4b"],
            "models": {"qwen-3.8-120b": {}}}})
        dlg.models.setCurrentRow(0)
        assert dlg.prompt_size.itemText(0) == "Automatic: large, from 120b"
        assert dlg.size_hint.isHidden()
        dlg.models.setCurrentRow(1)
        assert dlg.prompt_size.itemText(0) == "Automatic: standard"
        assert not dlg.size_hint.isHidden()
        assert "Choose Large for a large model" in dlg.size_hint.text()
        dlg.prompt_size.setCurrentIndex(dlg.prompt_size.findData("large"))
        assert dlg.size_hint.isHidden()
        assert dlg.profile()["models"]["critic"]["prompt_size"] == "large"
        dlg.models.setCurrentRow(2)
        assert dlg.prompt_size.itemText(0) == "Automatic: compact, from e4b"
        assert [dlg.prompt_size.itemText(i) for i in (1, 2, 3)] == ["Compact", "Standard",
                                                                    "Large"]
    finally:
        dlg.deleteLater()


# ── The book check's estimate ────────────────────────────────────────

def test_the_estimate_follows_the_size():
    from src.ai import proofread
    from src.ui import scorecard_model_run as smr
    assert (smr.CHUNK_WORDS, smr.CHUNK_WORDS_COMPACT) == (proofread.CHUNK_WORDS,
                                                          proofread.CHUNK_WORDS_COMPACT)
    small = smr.estimate(10, 40, "compact", "server")
    assert "about 130 requests" in small and "pieces of 350 words" in small
    assert "on your server" in small
    big = smr.estimate(10, 40, "large", "server")
    assert "about 70 requests" in big and "pieces of 1,200 words" in big
    here = smr.estimate(10, 40, "compact", "device")
    assert "on this computer" in here and "350" in here
    online = smr.estimate(10, 40, "standard", "online")
    assert "online" in online and "1,200" in online
    assert smr.estimate(10, 40) == smr.estimate(10, 40, None, "")    # unknown: as before
    assert "with a cloud model, or" in smr.estimate(10, 40)


def test_the_book_checks_size_is_read_without_building_a_model(cfg, monkeypatch):
    from src.ai import task_llm
    monkeypatch.setattr(task_llm, "_build_local_llm", lambda *a, **k: 1 / 0)
    cfg.set("model_for_critique", "mlx:mlx-community/gemma-4-26b-it-4bit")
    assert mp.book_size() == ("compact", "device")
    cfg.set("model_for_book", task_server.spec_for(URL, "qwen-3.8-120b"))
    assert mp.book_size() == ("standard", "server")        # never set up
    _set_up()
    assert mp.book_size() == ("large", "server")
    cfg.set("model_for_book", "cloud:claude")
    assert mp.book_size() == ("standard", "online")
    cfg.set("model_for_book", "")
    assert mp.book_size("server:" + URL + "|gemma-4-e4b") == ("compact", "server")


def test_the_scorecard_passes_the_size_to_the_question(qapp, monkeypatch):
    from src.ui import scorecard_model_run as smr
    from src.ui.scorecard_widget import ScorecardWidget
    from src.ai import readiness as rd
    asked = []
    monkeypatch.setattr(smr, "confirm", lambda parent, todo, total, sized=(None, ""):
                        asked.append(sized) or (False, False))
    monkeypatch.setattr(rd, "model_work", lambda *a, **k: (3, 9))
    sc = ScorecardWidget()
    try:
        sc.project = NS()
        sc._live = lambda: ({}, None)
        sc.scope = lambda: None
        sc.model_size = lambda: ("compact", "server")
        sc.start_model_check()
        assert asked == [("compact", "server")]
    finally:
        sc._bg_timer.stop()
        sc.deleteLater()


# ── Nothing stored changes (rule 11) ─────────────────────────────────

def test_the_settings_file_is_not_written_by_asking_the_size(cfg):
    cfg.set("model_for_plot", task_server.spec_for(URL, "gemma-4-e4b"))
    before = cc.CREATIVEOS_CONFIG_FILE.read_bytes()
    for _ in range(3):
        mp.size(task_server.TaskServerClient(URL, "gemma-4-e4b"))
        mp.book_size()
    assert cc.CREATIVEOS_CONFIG_FILE.read_bytes() == before
    assert "task_server_profiles" not in json.loads(before)


@pytest.mark.parametrize("kind", ["novel", "video_series", "podcast", "editorial_series",
                                  "journalism"])
def test_a_project_of_each_kind_opens_and_saves_unchanged(kind, cfg, tmp_path, monkeypatch):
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
    _set_up(models={"qwen-3.8-120b": {"prompt_size": "large"}})
    for key in cc.TASK_MODEL_KEYS:
        cfg.set(key, task_server.spec_for(URL, "qwen-3.8-120b"))
    task_model.forget()
    WriterProject.load_project(p.project_path).save_project(p.project_path)
    assert files() == before


def test_a_novel_from_before_opens_and_saves_byte_for_byte(cfg, monkeypatch):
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
        _set_up(models={"gemma-4-e4b": {"prompt_size": "compact"}})
        cfg.set("model_for_book", task_server.spec_for(URL, "gemma-4-e4b"))
        WriterProject.load_project(str(path)).save_project(str(path))
        assert {f: f.read_bytes() for f in d.rglob("*") if f.is_file()} == first
    finally:
        shutil.rmtree(d, ignore_errors=True)
