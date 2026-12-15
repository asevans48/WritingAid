"""Server prompts, measured (piece 8.3).

A large model (the A server… box ▸ Prompt size ▸ Large, or a name of 100
billion and over on a server set up) reads the whole chapter, up to
``model_profile.WHOLE_CHAPTER`` words, in the story read, the chapter digest
and tension by scene, in place of the standard 3,500; always through L.7's
``shrink_size``, so a model with a known smaller context gets fewer. Every
other model is sent the prompt it was sent before, byte for byte (rule 11).
The measuring script (``scripts/measure_server_prompts.py``) is checked
without any model: its samples, its long cases, its runs never written over
an earlier one, and a key never written anywhere.

Recording fakes only; the settings file is a temporary one; nothing is sent.
"""

import json
import sys
from pathlib import Path

import pytest

from src.ai import chapter_digest, context_budget, model_profile as mp, scene_tension
from src.ai import server_profiles, story_read, task_model, task_server
from src.ai.llm_client import LLMProvider
from src.config import creativeos_config as cc
from src.models.project import Chapter, Manuscript, WriterProject

ROOT = Path(__file__).resolve().parent.parent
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
    task_model.forget()
    server_profiles.reset_memory(answered_too=True)
    yield cc.get_creativeos_config()
    task_model.forget()
    server_profiles.reset_memory(answered_too=True)
    task_server.set_notifier(None)


class Rec:
    """A recording model: every prompt it is sent."""

    def __init__(self, provider, model="critic", url="", compact=None, reply="NONE"):
        self.provider, self.model, self.reply = provider, model, reply
        if url:
            self.server_url = url
        if compact is not None:
            self.compact_prompts = compact
        self.sent = []

    def generate_text(self, prompt, system_prompt=None, *args, **kw):
        self.sent.append((prompt, system_prompt))
        return self.reply


def _set_up(size="large", context=0, name="critic"):
    setup = {"prompt_size": size}
    if context:
        setup["context"] = context
    assert server_profiles.save(URL, {"route": "completions", "models": {name: setup}})


def _chapter_text(words=6000):
    """Numbered words, so the last one sent is easy to find; the last words
    are a sentence of their own."""
    body = " ".join(f"w{n}" for n in range(words - 5))
    return body + "\n\nMara swam across the harbour."


def _project():
    p = WriterProject(name="Sample", manuscript=Manuscript(title="Sample"))
    ch = Chapter(id="c1", number=1, title="Chapter 1")
    ch.content = _chapter_text()
    p.manuscript.chapters.append(ch)
    return p, ch


def _server(size, **kw):
    _set_up(size, **kw)
    return Rec(LLMProvider.SERVER, "critic", url=URL)


# ── the size ─────────────────────────────────────────────────────────

def test_is_large_follows_the_size():
    assert mp.is_large(_server("large")) is True
    assert mp.is_large(Rec(LLMProvider.CLAUDE, "claude-sonnet")) is False
    assert mp.is_large(Rec(LLMProvider.MLX_LOCAL, "gemma-4-26b")) is False
    assert mp.is_large(None) is False


def test_chapter_words_keeps_compact_and_standard():
    big, online = _server("large"), Rec(LLMProvider.CLAUDE, "claude-sonnet")
    assert mp.chapter_words(online, False, 1500, 3500) == 3500
    assert mp.chapter_words(online, True, 1500, 3500) == 1500
    assert mp.chapter_words(big, False, 1500, 3500) == mp.WHOLE_CHAPTER
    assert mp.chapter_words(big, True, 1500, 3500) == 1500       # a caller that says compact


def test_a_120b_name_on_a_server_set_up_is_large_and_gets_the_whole_chapter():
    assert server_profiles.save(URL, {"route": "completions", "models": {}})
    llm = Rec(LLMProvider.SERVER, "qwen-3.8-120b", url=URL)
    assert mp.size(llm) == "large"
    assert mp.chapter_words(llm, False, 1500, 3500) == mp.WHOLE_CHAPTER


# ── the story read ───────────────────────────────────────────────────

def _sent_words(prompt, head="CHAPTER (Chapter 1):\n"):
    body = prompt.split(head, 1)[1].split("\n\n" + story_read.RUBRIC, 1)[0]
    return body


@pytest.mark.parametrize("shape,compact", [
    ("online", False), ("on device", True), ("server never set up", False),
    ("server set up as Standard", False), ("server set up as Compact", True)])
def test_the_story_read_sends_what_it_sent_before(shape, compact, monkeypatch):
    """Rule 11: every model but a large one gets the old prompt, byte for byte
    (X.13's two requests on a small model switched off: tests/test_x13_prompts.py)."""
    from src.ai import prompt_mends
    monkeypatch.setattr(prompt_mends, "OFF", prompt_mends.OFF | {"story_split"})
    p, ch = _project()
    if shape == "server set up as Standard":
        llm = _server("standard")
    elif shape == "server set up as Compact":
        llm = _server("compact")
    else:
        llm = {"online": Rec(LLMProvider.CLAUDE, "claude-sonnet"),
               "on device": Rec(LLMProvider.MLX_LOCAL, "gemma-4-26b"),
               "server never set up": Rec(LLMProvider.SERVER, "critic", url=URL)}[shape]
    found = story_read.read_chapter(llm, p, ch, ch.content, compact=compact)
    old = "\n\n".join(t for _, t in story_read.sections(p, ch, ch.content, None, compact))
    assert llm.sent[0][0] == old
    cap = story_read.MAX_WORDS_COMPACT if compact else story_read.MAX_WORDS
    assert len(_sent_words(llm.sent[0][0]).split()) == cap
    assert found["_read_words"] == cap


#: X.3: a context that is not known is now sized by the careful figure
#: (32,768 for a large model), and these numbered words ("w1234") count about
#: six tokens each, so the large model here has its context set.
KNOWN_LARGE = 262144


def test_a_large_model_reads_the_whole_chapter():
    p, ch = _project()
    llm = _server("large", context=KNOWN_LARGE)
    found = story_read.read_chapter(llm, p, ch, ch.content)
    sent = _sent_words(llm.sent[0][0])
    assert sent.endswith("Mara swam across the harbour.")
    assert len(sent.split()) == len(ch.content.split()) == 6000
    assert found["_read_words"] == found["_total_words"] == 6000


def test_a_large_model_with_a_small_known_context_reads_less_and_fits():
    p, ch = _project()
    ch.content = " ".join(["wave"] * 5995) + "\n\nMara swam across the harbour."
    llm = _server("large", context=6000)
    found = story_read.read_chapter(llm, p, ch, ch.content)
    prompt = llm.sent[0][0]
    assert story_read.MAX_WORDS_COMPACT <= found["_read_words"] < 6000
    assert context_budget.count_messages(llm, prompt, story_read.SYSTEM) <= \
        context_budget.room(llm, 1100)


def test_a_chapter_longer_than_the_whole_chapter_figure_is_cut_there():
    p, ch = _project()
    ch.content = _chapter_text(mp.WHOLE_CHAPTER + 2000)
    llm = _server("large", context=KNOWN_LARGE)
    found = story_read.read_chapter(llm, p, ch, ch.content)
    assert found["_read_words"] == mp.WHOLE_CHAPTER
    assert "Mara swam" not in llm.sent[0][0]


# ── the digest and tension by scene ──────────────────────────────────

def _digest(llm, text):
    ch = Chapter(id="c1", number=1, title="Chapter 1")
    llm.reply = "SCENE | Mara | Mara swims | 3"
    try:
        return chapter_digest.read_chapter(llm, ch, text, compact=False)
    except RuntimeError:
        return {}


def test_the_digest_reads_the_whole_chapter_only_for_a_large_model():
    text = _chapter_text()
    online = Rec(LLMProvider.CLAUDE, "claude-sonnet")
    _digest(online, text)
    assert online.sent[0][0] == chapter_digest.build_prompt(
        Chapter(id="c1", number=1, title="Chapter 1"), text, False)       # as before
    assert "Mara swam" not in online.sent[0][0]
    big = _server("large", context=KNOWN_LARGE)
    got = _digest(big, text)
    assert "Mara swam across the harbour." in big.sent[0][0]
    assert "read" not in got                                              # nothing left out


def test_a_large_models_outline_has_room_for_more_scenes():
    seen = {}

    class Allow(Rec):
        def generate_text(self, prompt, system_prompt=None, *a, **kw):
            seen[self.model] = kw.get("max_tokens")
            return super().generate_text(prompt, system_prompt, *a, **kw)
    _digest(Allow(LLMProvider.CLAUDE, "online"), _chapter_text())
    _set_up("large")
    _digest(Allow(LLMProvider.SERVER, "critic", url=URL), _chapter_text())
    assert seen == {"online": 900, "critic": chapter_digest.REPLY_LARGE}


def test_tension_reads_the_whole_chapter_only_for_a_large_model():
    text = _chapter_text()
    ch = Chapter(id="c1", number=1, title="Chapter 1")
    for llm, whole in ((Rec(LLMProvider.CLAUDE, "claude-sonnet"), False),
                       (_server("large", context=KNOWN_LARGE), True)):
        llm.reply = "TENSION | 1 | 3 | why"
        try:
            scene_tension.rate_chapter(llm, ch, text)
        except RuntimeError:
            pass
        assert ("harbour." in llm.sent[0][0]) is whole
        if not whole:
            from src.ai.reverse_outline import split_scenes
            assert llm.sent[0][0] == scene_tension.build_prompt(
                ch, text, split_scenes(text, ()), False)


# ── the box's "too long" (measured: 49,152 tokens) ───────────────────

def test_the_boxs_too_long_names_its_context():
    from src.ai.model_server import ServerError
    words = ("litellm.ContextWindowExceededError: litellm.BadRequestError: "
             "ContextWindowExceededError: OpenAIException - request (300052 tokens) exceeds "
             "the available context size (49152 tokens), try increasing it")
    err = ServerError(words)
    err.kind = "bad"
    assert context_budget.is_too_long(err)
    assert context_budget.figure_in(err) == 49152


# ── the measuring script ─────────────────────────────────────────────

def test_a_sample_is_spread_over_the_file_and_keeps_the_rest():
    import measure_server_prompts as msp
    data = {"passages": list(range(20)), "other": "kept"}
    got = msp.sample(data, 4)
    assert got["passages"] == [0, 5, 10, 15] and got["other"] == "kept"
    assert msp.sample(data, 0) == data and msp.sample(data, 40) == data


def test_the_long_cases_put_the_planted_words_past_the_standard_cut():
    import measure_server_prompts as msp
    for case in msp.long_cases(3800, 4):
        last = case["chapters"][-1]
        assert last.endswith(case["last"])
        if case["expect"]:
            before = last[:last.find(case["expect"])]
            assert len(before.split()) > story_read.MAX_WORDS
        assert len(last.split()) < mp.WHOLE_CHAPTER


def test_a_run_never_writes_over_an_earlier_one(tmp_path, monkeypatch):
    import measure_server_prompts as msp
    monkeypatch.setattr(msp, "RUNS", tmp_path / "runs")
    first = msp._out_path("critic")
    first.write_text("{}")
    second = msp._out_path("critic")
    assert second != first and not second.exists()


def test_the_key_goes_to_the_connection_and_nowhere_else(tmp_path):
    import measure_server_prompts as msp
    key = "sk-not-a-real-key-8-3"
    llm = msp.box_model("critic", key, "off", "large", URL)
    assert llm.api_key == key and llm.for_job is True
    assert mp.size(llm) == "large"
    setup = server_profiles.model(URL, "critic")
    assert setup["always_off"] is True and setup["thinking_off"] is True
    written = "".join(f.read_text() for f in (tmp_path / "creativeos").rglob("*") if f.is_file())
    assert key not in written
    on = msp.box_model("critic", key, "on", "standard", URL)
    assert task_server.thinking_always_on(server_profiles.model(URL, "critic"))
    assert mp.size(on) == "standard"


def test_an_online_model_is_built_with_the_key_given_and_no_keychain(monkeypatch):
    import measure_server_prompts as msp
    import keyring
    monkeypatch.setattr(keyring, "get_password", lambda *a: pytest.fail("keychain read"))
    llm = msp.online_model("claude:claude-sonnet-4-5", "sk-given")
    assert llm.provider is LLMProvider.CLAUDE and llm.api_key == "sk-given"
    assert llm.model == "claude-sonnet-4-5"


def test_the_runs_written_carry_no_key():
    runs = ROOT / "docs" / "publishing" / "server_prompts_runs"
    for f in runs.glob("*.json") if runs.is_dir() else []:
        text = f.read_text()
        assert "Bearer" not in text and "api_key" not in text
        json.loads(text)
