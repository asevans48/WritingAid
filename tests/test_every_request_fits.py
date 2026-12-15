"""L.7: every request fits its model (rule L9).

The budget (``context_budget.room``), counting without a model, ``fit``'s
order, one way to shorten a chat (the screen and the saved chat keep every
turn), the last guard in both clients, a server's "too long", the Context
field in the A server… box, and, per feature, a request that fits is sent
byte for byte as before. Fake models and a stand-in server on 127.0.0.1."""

import glob
import json
import os
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from types import SimpleNamespace as NS

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT / "scripts"))

from src.ai import chat_fit, context_budget as cb, server_profiles, task_model, task_server
from src.ai.llm_client import LLMClient, LLMProvider
from src.config import creativeos_config as cc
from test_prompt_size_by_model import FEATURES, Rec, _sent, cfg  # noqa: F401 (cfg: autouse)

URL = "http://127.0.0.1:9/v1"           # never asked unless a test serves it


@pytest.fixture(autouse=True)
def _fresh():
    chat_fit.forget()
    cb._declared_seen.clear()
    cb.take_note()
    yield
    chat_fit.forget()
    cb.take_note()


def _set_up(url=URL, models=None, context=None):
    prof = {"route": "completions", "models": models or {}}
    if context:
        prof["context"] = context
    assert server_profiles.save(url, prof)


class Sized(Rec):
    """A recording model whose context is known (``context_tokens``)."""

    def __init__(self, tokens, provider=None, model="sized", reply="NONE"):
        super().__init__(provider, model, reply=reply)
        self.context_tokens = tokens


# ── room ─────────────────────────────────────────────────────────────

def test_room_for_a_server_reporting_8192_with_thinking_off_and_on():
    _set_up(context=8192, models={"critic": {"thinks": True, "thinking_off": True}})
    llm = task_server.TaskServerClient(URL, "critic")
    # thinking off (a short answer, and the setup allows it): 8192 − 1000 − a tenth
    assert cb.room(llm, 1000, thinking=False) == 8192 - 1000 - 819
    # a long answer keeps thinking on: less the thinking allowance too
    assert cb.thinks(llm, 1000) is True and cb.thinks(llm, 300) is False
    assert cb.room(llm, 1000) == 8192 - 1000 - 819 - cb.THINKING
    assert cb.context_of(llm) == (8192, "reported by the server", True)


def test_no_figure_known_gives_the_careful_figure_for_its_size():
    _set_up(models={"critic": {"prompt_size": "large"}, "fast": {"prompt_size": "compact"}})
    for name, size in (("critic", "large"), ("fast", "compact")):
        llm = task_server.TaskServerClient(URL, name)
        ctx, source, known = cb.context_of(llm)
        assert (ctx, known) == (cb.CAREFUL[size], False) and source == "a careful figure"
    never = task_server.TaskServerClient("http://127.0.0.1:8/v1", "critic")
    assert cb.context_of(never)[:1] == (cb.CAREFUL["standard"],)     # a server never set up


def test_the_writers_figure_wins_and_a_lowered_one_wins_over_both():
    _set_up(context=32768, models={"critic": {"context": 65536}})
    llm = task_server.TaskServerClient(URL, "critic")
    assert cb.context_of(llm) == (65536, "your figure", True)
    cb.lower(llm, 12000)
    assert cb.context_of(llm)[:2] == (12000, "lowered after the server said a request was "
                                             "too long")
    assert server_profiles.model(URL, "critic")["context_found"] == 12000


def test_an_online_model_and_a_model_on_this_computer(monkeypatch):
    claude = Rec(LLMProvider.CLAUDE, "claude-sonnet-4")
    assert cb.context_of(claude) == (200_000, "the published figure", True)
    assert cb.context_of(Rec(LLMProvider.CHATGPT, "gpt-4"))[0] == 8_192
    assert cb.context_of(Rec(LLMProvider.CHATGPT, "gpt-4o-mini"))[0] == 128_000
    from src.ai import mlx_utils
    monkeypatch.setattr(mlx_utils, "_local_config",
                        lambda mid: {"text_config": {"max_position_embeddings": 131072}})
    here = Rec(LLMProvider.MLX_LOCAL, "mlx-community/gemma-4-26b-a4b-it-4bit")
    # Since Settings ▸ Local Models' limits (2 Dec): a model on this computer
    # starts at its window up to 32,768 tokens, the writer's figure over it.
    assert cb.context_of(here) == (32768, "the model's starting figure", True)
    odd = Rec(LLMProvider.MLX_LOCAL, "someone/small-model")
    monkeypatch.setattr(mlx_utils, "_local_config",
                        lambda mid: {"max_position_embeddings": 8192})
    assert cb.context_of(odd)[0] == 8192                  # a smaller window is kept


# ── count ────────────────────────────────────────────────────────────

class Tok:
    def __init__(self):
        self.calls = 0

    def encode(self, text):
        self.calls += 1
        return text.split()


def test_count_uses_the_loaded_tokenizer_and_never_loads_or_asks(monkeypatch):
    from src.ai import mlx_utils, model_server
    monkeypatch.setattr(mlx_utils, "load_mlx_model",
                        lambda *a, **k: pytest.fail("a model was loaded"))
    monkeypatch.setattr(model_server, "chat_data", lambda *a, **k: pytest.fail("asked"))
    monkeypatch.setattr(model_server, "chat", lambda *a, **k: pytest.fail("asked"))
    here = Rec(LLMProvider.MLX_LOCAL, "m")
    here._mlx_tokenizer = Tok()
    assert cb.count(here, "one two three four") == 4 and here._mlx_tokenizer.calls == 1
    assert cb.count(Rec(LLMProvider.MLX_LOCAL, "m"), "one two three four") == \
        cb.estimate("one two three four")                    # not loaded: the estimate
    _set_up(context=8192)
    llm = task_server.TaskServerClient(URL, "critic")
    cb.count(llm, "word " * 5000)
    cb.room(llm, 500)


TEXTS = {
    "prose": ("The lighthouse keeper's daughter rowed out before dawn, the oars knocking "
              "against the thole pins while the fog lay thick on the water. ") * 30,
    "dialogue": "\"No.\" \"Why not?\" \"Because I said so!\" She laughed. \"Then climb it.\"\n" * 40,
    "figures": "\n".join(f"[{i}] Chapter {i}: 1,{i:03d} words; 12.5% done" for i in range(1, 120)),
    "french": "L'été dernier, à l'aube, Hélène s'était réveillée : « Où es-tu ? » " * 30,
    "japanese": "灯台守の娘は夜明け前に舟を漕ぎ出した。" * 30,
    "emoji": "She sent ✨🙂🌊 and then — nothing. “quotes” ‘apostrophes’ … " * 30,
    "capitals": "THE SHIP SAILED AT DAWN. MacGregor O'Neill-Smythe's XYZ-9000. " * 30,
}


def _cached_tokenizers():
    import pwd                                   # the real home: the suite's HOME is scratch
    hub = Path(pwd.getpwuid(os.getuid()).pw_dir) / ".cache" / "huggingface" / "hub"
    found = []
    for pattern in ("models--google--gemma-4-E4B-it", "models--mlx-community--Cydonia-24B*",
                    "models--Qwen--Qwen2.5-7B-Instruct"):
        found += glob.glob(str(hub / pattern / "snapshots" / "*" / "tokenizer.json"))[:1]
    return found


def test_the_estimate_errs_high_against_a_word_count_floor():
    """Without any tokenizer: never fewer tokens than words and marks."""
    import re
    for name, text in TEXTS.items():
        floor = len(re.findall(r"\w+|[^\w\s]", text))
        assert cb.estimate(text) >= floor, name


@pytest.mark.skipif(not _cached_tokenizers(), reason="no tokenizer files cached here")
def test_the_estimate_is_never_below_a_real_tokenizers_count():
    """Read from a cached tokenizer file, only read (no model is loaded);
    skipped on a machine without one."""
    from tokenizers import Tokenizer
    for path in _cached_tokenizers():
        tok = Tokenizer.from_file(path)
        for name, text in TEXTS.items():
            true = len(tok.encode(text, add_special_tokens=False).ids)
            assert cb.estimate(text) >= true, (path, name)


def test_the_estimates_margin_on_prose_is_about_a_third():
    text = TEXTS["prose"]
    words = len(text.split())
    # English prose runs about 1.3 tokens a word on Gemma, Mistral and Qwen
    assert 1.3 * words <= cb.estimate(text) <= 2.0 * words


# ── fit ──────────────────────────────────────────────────────────────

def _parts():
    return [cb.Part("rules", "Answer in this format: X | Y.", cb.NEVER),
            cb.Part("passage", "Mara walked to the pier. " * 60, cb.WORDS, "the passage"),
            cb.Part("cards", "", cb.KNOWN, "the character cards",
                    items=[f"- Fact {i}: Mara knows the harbour {i}." for i in range(12)],
                    head="FACTS:\n"),
            cb.Part("before", "Chapter 1 text. " * 80, cb.WIDER, "the chapter before",
                    outline="Chapter 1: the boat sinks."),
            cb.Part("chat", "older talk " * 100, cb.TURNS, "earlier messages")]


def _with_items(parts):
    for p in parts:
        if p.items:
            p.text = cb._items_text(p, p.items)
    return parts


def test_parts_that_fit_come_back_byte_for_byte():
    parts = _with_items(_parts())
    got = cb.fit(parts, 100_000)
    assert got.changed is False and got.text == "\n\n".join(p.text for p in parts if p.text)
    assert got.read == "" and got.left_out == [] and got.sent_line() == ""


def test_rank_5_shrinks_before_4_and_4_before_3_and_rank_1_is_never_touched():
    parts = _with_items(_parts())
    whole = cb.count(None, "\n\n".join(p.text for p in parts))
    chat = cb.count(None, parts[4].text)
    got = cb.fit(parts, whole - chat // 2)
    assert got.get("chat") == "" and got.get("before") == parts[3].text   # 5 went, 4 stayed
    got = cb.fit(parts, whole - chat - 50)
    assert got.get("before") == "Chapter 1: the boat sinks." and got.get("cards") == parts[2].text
    assert "the chapter before (its outline sent in place of the text)" in got.left_out
    got = cb.fit(parts, cb.count(None, parts[0].text + parts[1].text) + 60)
    assert got.get("rules") == parts[0].text and got.get("passage") == parts[1].text
    assert got.get("before") == "" and got.get("cards") != parts[2].text
    assert any("most relevant" in x for x in got.left_out)
    assert got.fits and got.read == ""


def test_the_words_asked_about_are_cut_last_and_said():
    parts = _with_items(_parts())
    small = cb.count(None, parts[0].text) + 120
    got = cb.fit(parts, small)
    assert got.get("rules") == parts[0].text
    assert got.read.startswith("read the first ") and "of 300 words" in got.read
    assert "words left out here to fit the model" in got.get("passage")
    split = cb.fit(parts, small, split=True)
    assert split.read.startswith("read in ") and split.read.endswith(" pieces")
    assert " ".join(p for p in split.pieces).split() == parts[1].text.split()


def test_fit_only_removes_it_never_adds_anything_private():
    parts = _with_items(_parts())
    given = set("\n".join(p.text for p in parts).split())
    for limit in (2000, 600, 300, 150):
        got = cb.fit(parts, limit)
        extra = set(got.text.split()) - given
        assert extra <= set("[… words left out here to fit the model …]".split()) | {
            w for w in got.text.split() if w.replace(",", "").isdigit()}, (limit, extra)


# ── a chat ───────────────────────────────────────────────────────────

def _turns(n=40):
    out = []
    for i in range(n):
        out.append({"role": "user", "content": f"Question {i}: " + "what about the pier " * 30})
        out.append({"role": "assistant", "content": f"Answer {i}: " + "the fog lifts slowly " * 40})
    return out


def test_forty_long_turns_to_a_small_model_go_as_a_summary_and_the_last_turns():
    turns = _turns()
    saved = json.dumps(turns)
    asked = []

    def summarise(prompt):
        asked.append(prompt)
        return "They discussed the pier and the fog; Mara keeps the key."
    st = {}
    sent, how = cb.compact_chat(turns, 3000, summarise=summarise, store=st)
    assert "earliest messages summarised" in how and len(asked) == 1
    assert sent[0]["content"].startswith(cb.SUMMARY_LEAD) and sent[0]["role"] == "user"
    assert sent[-1] == turns[-1] and len(sent) < len(turns)
    assert sum(cb.count(None, t["content"]) + cb.PER_MESSAGE for t in sent) <= 3000
    assert json.dumps(turns) == saved                       # nothing changed in the chat
    again, _ = cb.compact_chat(turns, 3000, summarise=summarise, store=st)
    assert again == sent and len(asked) == 1                # made once, reused


def test_with_no_model_the_oldest_are_left_out_and_nothing_is_lost():
    turns = _turns()
    sent, how = cb.compact_chat(turns, 2000)
    assert "left out" in how and sent == turns[-len(sent):] and sent[0]["role"] == "user"
    assert len(turns) == 80


def test_a_chat_that_fits_is_sent_as_it_was():
    turns = _turns(3)
    sent, how = cb.compact_chat(turns, 100_000)
    assert sent == turns and how == ""


def test_the_assistant_chat_says_once_that_earlier_messages_are_summarised():
    llm = Sized(6000, reply="A short summary of the talk.")
    turns = _turns()
    system, sent = chat_fit.fit_history(llm, "And now?", "You help writers.", turns, 1000,
                                        "assistant")
    assert sent[0]["content"].startswith(cb.SUMMARY_LEAD) and system == "You help writers."
    assert cb.count_messages(llm, "And now?", system, sent) <= cb.room(llm, 1000)
    assert chat_fit.take_lines("assistant") == [cb.SUMMARISED_LINE]
    chat_fit.fit_history(llm, "And then?", "You help writers.", turns + _turns(1), 1000,
                         "assistant")
    assert chat_fit.take_lines("assistant") == []           # said once
    shown = []
    chat_fit._lines["assistant"] = ["x"]
    assert chat_fit.show_lines("assistant", NS(append=shown.append)) == 1 and "<i>x</i>" in shown[0]


def test_the_assistants_chapter_is_read_by_its_ends_when_even_that_will_not_fit():
    llm = Sized(3000)
    chapter = "\n\n".join(f"Paragraph {i}. " + "Mara walked the pier at night. " * 12
                          for i in range(40))
    system = f"Rules.\n=== CURRENT CHAPTER CONTENT ===\n{chapter}\n=== WRITING COVERAGE ===\nnone"
    got, sent = chat_fit.fit_history(llm, "Continue.", system, [], 500, "assistant")
    assert got.startswith("Rules.") and got.endswith("=== WRITING COVERAGE ===\nnone")
    assert "words left out here to fit the model" in got
    assert any(line.startswith("The model was given part of the chapter: it read the first")
               for line in chat_fit.take_lines("assistant"))


def test_a_model_with_no_known_context_keeps_every_chat_as_it_was():
    turns = _turns()
    system, sent = chat_fit.fit_history(Rec(None, "fake"), "q", "s", turns, 1000, "plot")
    assert sent is turns and system == "s"


# ── the planner's and Plot's fixed shortening, moved ─────────────────

def _old_fold(history, summary, keep, trigger, max_chars):
    """``_maybe_compact_history`` as it was before L.7, word for word in
    what it kept and wrote (Plot's; the planner's differed only in its
    numbers and its log line)."""
    history = list(history)
    n = len(history)
    total_chars = sum(len(t.get('content') or '') for t in history)
    if n <= trigger and total_chars <= max_chars:
        return history, summary
    cutoff = max(0, n - keep)
    if cutoff <= 0:
        return history, summary
    old_turns = history[:cutoff]
    history = history[cutoff:]
    lines = []
    for turn in old_turns:
        role = turn.get('role', '?')
        content = (turn.get('content') or '').strip()
        if not content:
            continue
        if role == 'user':
            lines.append(f"Q: {content[:240]}" + ("…" if len(content) > 240 else ""))
        else:
            body = content if len(content) <= 320 else \
                f"{content[:200].rstrip()} … {content[-100:].lstrip()}"
            lines.append(f"A: {body}")
    if lines:
        chunk = "\n".join(lines)
        summary = f"{summary}\n{chunk}" if summary else chunk
        if len(summary) > 4000:
            summary = "…[older context trimmed]…\n" + summary[-4000:]
    return history, summary


@pytest.mark.parametrize("numbers", [(6, 12, 16000), (6, 12, 12000)])
def test_the_shared_fold_sends_what_each_chat_sent_before(numbers):
    keep, trigger, chars = numbers
    old_hist, old_sum = [], ""
    full, start, new_sum = [], 0, ""
    for i in range(30):
        for t in ({"role": "user", "content": f"q{i} " + "x" * (i * 37 % 900)},
                  {"role": "assistant", "content": f"a{i} " + "y" * (i * 91 % 1500)}):
            old_hist.append(t)
            full.append(t)
            old_hist, old_sum = _old_fold(old_hist, old_sum, keep, trigger, chars)
            cut, new_sum = chat_fit.fold(full[start:], new_sum, keep_recent=keep,
                                         trigger_turns=trigger, max_chars=chars)
            start += cut
            assert full[start:] == old_hist and new_sum == old_sum
    assert len(full) == 60 and start > 0                 # every turn kept to show


def test_plots_screen_keeps_every_turn_and_sends_what_it_sent_before():
    from src.ui.plot.plot_manager import PlotManagerWidget as PlotManager
    me = NS(_ai_history=[], _ai_history_summary="", _ai_sent_from=0,
            _COMPACT_KEEP_RECENT_TURNS=6, _COMPACT_TRIGGER_TURNS=12, _COMPACT_MAX_CHARS=16000)
    old_hist, old_sum = [], ""
    for i in range(20):
        t = {"role": "user" if i % 2 == 0 else "assistant", "content": f"turn {i} " * 50}
        me._ai_history.append(t)
        old_hist.append(t)
        PlotManager._maybe_compact_history(me)
        old_hist, old_sum = _old_fold(old_hist, old_sum, 6, 12, 16000)
        assert me._ai_history[me._ai_sent_from:] == old_hist
        assert me._ai_history_summary == old_sum
    assert len(me._ai_history) == 20                      # the screen shows all twenty


def test_the_planner_keeps_its_fold():
    from src.ui.chapter_planner_widget import ChapterPlannerWidget as W
    me = NS(_ai_history=[], _ai_history_summary="", _COMPACT_KEEP_RECENT_TURNS=6,
            _COMPACT_TRIGGER_TURNS=12, _COMPACT_MAX_CHARS=12000)
    old_hist, old_sum = [], ""
    for i in range(20):
        t = {"role": "user" if i % 2 == 0 else "assistant", "content": f"turn {i} " * 90}
        me._ai_history.append(t)
        old_hist.append(t)
        W._maybe_compact_ai_history(me)
        old_hist, old_sum = _old_fold(old_hist, old_sum, 6, 12, 12000)
        assert me._ai_history == old_hist and me._ai_history_summary == old_sum


def test_the_planners_context_is_joined_as_before_unless_it_does_not_fit():
    blocks = ["PLOT MAP:\n" + "beat " * 300, "MAIN CHARACTERS (full roster):\n" + "Mara " * 200,
              "CURRENT CHAPTER OUTLINE:\n" + "event " * 100,
              "RECENT CONVERSATION TURNS:\n" + "USER: hi there, what next " * 600]
    assert chat_fit.fit_parts(blocks, "Q?", None, 4000, "planner") == "\n\n".join(blocks)
    assert chat_fit.fit_parts(blocks, "Q?", cb.Known(200_000), 4000, "planner") == \
        "\n\n".join(blocks)
    small = chat_fit.fit_parts(blocks, "Q?", cb.Known(8000), 4000, "planner")
    assert "RECENT CONVERSATION TURNS" not in small and "CURRENT CHAPTER OUTLINE" in small
    assert chat_fit.take_lines("planner")[0].startswith("To fit the model, this was shortened")


def test_the_task_context_is_read_without_building_a_model(cfg, monkeypatch):
    from src.ai import task_llm
    monkeypatch.setattr(task_llm, "build_llm_from_spec",
                        lambda *a, **k: pytest.fail("a model was built"))
    _set_up(context=8192)
    cfg.set("model_for_plot", task_server.spec_for(URL, "critic"))
    assert cb.task_context("plot") == 8192
    cfg.set("model_for_plot", "cloud:claude:claude-sonnet-4")
    assert cb.task_context("plot") == 200_000


# ── per feature: a request that fits is sent as before ───────────────

AMPLE = 1_000_000


@pytest.mark.parametrize("feature", sorted(FEATURES))
def test_each_feature_sends_the_same_text_with_ample_room(feature, tmp_path, monkeypatch):
    for provider, compact in ((LLMProvider.MLX_LOCAL, True), (LLMProvider.CLAUDE, False)):
        def plain():
            return Rec(provider, "m", compact=compact)

        def roomy():
            r = Rec(provider, "m", compact=compact)
            r.context_tokens = AMPLE
            return r
        before = _sent(feature, plain, tmp_path / "a", monkeypatch, old=False)
        after = _sent(feature, roomy, tmp_path / "b", monkeypatch, old=False)
        norm = lambda sent, d: [(p.replace(str(d), "~"), s) for p, s in sent]   # noqa: E731
        assert before and norm(before, tmp_path / "a") == norm(after, tmp_path / "b"), feature


def _long_passage(n=60):
    from src.ai import character_prompts as cp
    text = "\n".join(f"Mara walked the length of the pier for the {i}th time, and the fog "
                     f"came in over the water, grey and slow and cold." * 3 for i in range(n))
    return cp.Passage(text, 0, True, "The Pier")


def test_a_tests_tab_reading_too_long_for_the_model_reads_the_ends_and_the_card_says_so(
        tmp_path):
    from src.ai import character_tests as ct
    from src.ai import passage_pace
    from test_tone import _project
    p = _project(tmp_path)
    passage = _long_passage()
    llm = Sized(3000, LLMProvider.CLAUDE)
    try:
        res = passage_pace.model_pace(llm, p, passage, p.manuscript.chapters[1])
    except Exception:
        res = None
    prompt, system = llm.sent[0]
    reply = ct.cp.PROMPTS[passage_pace.PACE].max_tokens
    assert cb.count_messages(llm, prompt, system) <= cb.room(llm, reply)
    assert "paragraphs left out here to fit the model" in prompt
    assert "[1] " in prompt and f"[{len(passage.paragraphs)}] " in prompt  # numbers kept
    if res is not None:
        assert res["read"].startswith("read the first") and res["read"] in ct.heading(res)
    else:                                            # the fake's answer was refused: the note
        cb.note_read("read the first 10 of 20 words")
        r = ct.result(ct.EMOTION, ct.MODEL, passage, None, model="sized")
        assert r["read"] in ct.heading(r)


def test_a_card_that_read_everything_says_nothing_new(tmp_path):
    from src.ai import character_tests as ct
    from src.ai import character_prompts as cp
    r = ct.result(ct.EMOTION, ct.MODEL, cp.Passage("One. Two.", 0, True, "T"), None, model="m")
    assert "read" not in r and "read the" not in ct.heading(r)


def test_proofreading_pieces_are_as_before_with_room_and_smaller_without():
    from src.ai import proofread
    assert proofread.piece_words(Rec(LLMProvider.CLAUDE, "m")) == proofread.CHUNK_WORDS
    assert proofread.piece_words(Sized(AMPLE), compact=True) == proofread.CHUNK_WORDS_COMPACT
    assert proofread.piece_words(Sized(AMPLE)) == proofread.CHUNK_WORDS
    small = proofread.piece_words(Sized(3000))
    assert 50 <= small < proofread.CHUNK_WORDS
    assert proofread.piece_words(Sized(1500)) < proofread.CHUNK_WORDS_COMPACT


def test_proofreading_sends_the_same_pieces_with_ample_room(monkeypatch):
    from src.ai import proofread
    from src.utils import proof_store
    monkeypatch.setattr(proof_store, "has", lambda p: False)
    monkeypatch.setattr(proof_store, "put", lambda *a, **k: None)
    text = "\n".join(f"Para {i}: " + "the fog came in over the water " * 20 for i in range(40))
    a, b = Rec(LLMProvider.CLAUDE, "m"), Sized(AMPLE, LLMProvider.CLAUDE)
    proofread.proofread_text(a, text)
    proofread.proofread_text(b, text)
    assert a.sent == b.sent and len(a.sent) > 1
    c = Sized(3000, LLMProvider.CLAUDE)
    proofread.proofread_text(c, text)
    assert len(c.sent) > len(a.sent)
    assert all(cb.count_messages(c, p, s) <= cb.room(c, 700) for p, s in c.sent)


def test_the_digest_and_tension_send_the_same_text_with_room_and_say_when_cut():
    from src.ai import chapter_digest, scene_tension
    ch = NS(title="Long", id="c1")
    text = "\n\n***\n\n".join(" ".join(["word"] * 3000) for _ in range(3))
    for mod, call in ((chapter_digest, lambda llm: chapter_digest.read_chapter(llm, ch, text)),
                      (scene_tension, lambda llm: scene_tension.rate_chapter(llm, ch, text))):
        a, b = Rec(LLMProvider.CLAUDE, "m"), Sized(AMPLE, LLMProvider.CLAUDE)
        for llm in (a, b):
            try:
                call(llm)
            except RuntimeError:
                pass
        assert a.sent == b.sent, mod.__name__
        c = Sized(2500, LLMProvider.CLAUDE)
        try:
            call(c)
        except RuntimeError:
            pass
        assert cb.count(c, c.sent[0][0]) < cb.count(a, a.sent[0][0])
    good = Sized(2500, LLMProvider.CLAUDE,
                 reply='SCENE | Mara | she walks | NONE | "word word word"\nREADER | 3 | ok | NONE')
    got = chapter_digest.read_chapter(good, ch, text)
    assert got["read"].startswith("read the first") and got["read"].endswith("of 9,002 words")
    plain = chapter_digest.read_chapter(Rec(LLMProvider.CLAUDE, "m", reply=good.reply), ch, text)
    # X.10: the digest's own starting cut is said too (before, only a cut
    # below it was)
    assert plain["read"].startswith("read the first") and plain["read"].endswith("of 9,002 words")


def test_the_letter_sends_the_same_outline_with_room_and_says_when_shortened(tmp_path):
    from src.ai import readiness as rd
    from test_editorial_letter import LLM
    from test_chapter_digest import _project
    import src.ai.editorial_letter as el

    class Room(LLM):
        def __init__(self, tokens, **kw):
            super().__init__(**kw)
            self.context_tokens = tokens
    plain = LLM(unpaid="NONE")
    p = _project(tmp_path / "a")
    el.write(plain, p, None, rd.book_report(p, llm=plain))
    roomy = Room(AMPLE, unpaid="NONE")
    q = _project(tmp_path / "b")
    letter = el.write(roomy, q, None, rd.book_report(q, llm=roomy))
    assert plain.prompts[-1] == roomy.prompts[-1] and "outline" not in letter.get("note", "")
    size = cb.count(None, plain.prompts[-1]) + cb.count(None, plain.system)
    tight = Room(int((size - 60 + 1100) / 0.9) + 400, unpaid="NONE")
    r = _project(tmp_path / "c")
    rep = rd.book_report(r, llm=tight)
    tight.context_tokens = int((size - 60 + 1100) / 0.9)
    letter = el.write(tight, r, None, rep)
    assert len(tight.prompts[-1]) < len(plain.prompts[-1])
    assert "characters of the outline, to fit it" in letter["note"]


def test_plots_assistant_sends_the_same_history_with_room(monkeypatch):
    from src.ui.plot import plot_manager as pm
    from src.ai import task_llm, prompt_mends
    # the full prompt (X.13's short one leaves this history room: tests/test_x13_prompts.py)
    monkeypatch.setattr(prompt_mends, "OFF", prompt_mends.OFF | {"plot_short"})
    turns = _turns(10)
    for make in (lambda: Rec(LLMProvider.CLAUDE, "m"), lambda: Sized(AMPLE, LLMProvider.CLAUDE)):
        llm = make()
        seen = {}

        def gen(prompt, system=None, max_tokens=0, temperature=0, conversation_history=None,
                _l=llm, _s=seen):
            _s["h"] = conversation_history
            return "ok"
        llm.generate_text = gen
        monkeypatch.setattr(task_llm, "build_task_llm_override", lambda t, _l=llm: _l)
        pm._ask_plot_ai("What next?", turns, {})
        assert seen["h"] is turns
    small = Sized(9000, LLMProvider.CLAUDE, reply="Summary.")
    got = {}
    real = small.generate_text

    def gen2(prompt, system=None, max_tokens=0, temperature=0, conversation_history=None, **kw):
        if conversation_history is not None:
            got["h"] = conversation_history
        return real(prompt, system, max_tokens=max_tokens)
    small.generate_text = gen2
    monkeypatch.setattr(task_llm, "build_task_llm_override", lambda t: small)
    pm._ask_plot_ai("What next?", turns, {})
    assert len(got["h"]) < len(turns) and got["h"][0]["content"].startswith(cb.SUMMARY_LEAD)
    assert chat_fit.take_lines("plot") == [cb.SUMMARISED_LINE]


# ── the last guard ───────────────────────────────────────────────────

class Never:
    """A provider client that fails the test if it is asked anything."""
    def __init__(self):
        self.messages = NS(create=lambda **kw: pytest.fail("the request was sent"))


def _claude(model="claude-sonnet-4"):
    llm = LLMClient.__new__(LLMClient)
    llm.provider, llm.model, llm.client, llm.api_key = LLMProvider.CLAUDE, model, Never(), ""
    llm.enable_conversation_logging, llm._current_messages = False, []
    return llm


def test_an_over_long_request_from_an_unwired_caller_is_not_sent():
    llm = _claude()
    got = llm.generate_text("word " * 400_000, "sys", max_tokens=1000)
    assert got.startswith("Error generating text: This request is too long for "
                          "claude-sonnet-4")
    assert "Ask about less of the text" in got


def test_the_guard_shortens_the_history_then_the_reply_and_sends_a_fitting_one_unchanged():
    llm = _claude()
    sent = {}

    def create(**kw):
        sent.update(kw)
        return NS(content=[NS(text="fine")])
    llm.client = NS(messages=NS(create=create))
    turns = [{"role": "user" if i % 2 == 0 else "assistant", "content": "word " * 5000}
             for i in range(80)]
    assert llm.generate_text("hi", "sys", max_tokens=1000, conversation_history=turns[:2]) == "fine"
    assert sent["messages"][:2] == turns[:2] and sent["max_tokens"] == 1000   # as it was
    llm.generate_text("hi", "sys", max_tokens=1000, conversation_history=turns)
    assert 1 < len(sent["messages"]) < 81 and sent["messages"][-1]["content"] == "hi"
    g = cb.guard(Sized(10_000), "word " * 4000, None, None, 5000)
    assert g.changed and not g.refused and g.max_tokens < 5000


def test_a_model_with_no_known_context_is_never_refused_on_a_guess():
    g = cb.guard(Rec(LLMProvider.SERVER, "critic", url=URL), "word " * 100_000, "s", [], 4000)
    assert g.changed is False and g.refused == ""


# ── a server that says "too long" ────────────────────────────────────

class TooLongBox:
    """A stand-in llama.cpp behind completions: a request over ``n_ctx``
    tokens (counted as characters ÷ 4) is refused as llama.cpp refuses it."""

    def __init__(self, n_ctx=4096, silent=False):
        self.posts, outer = [], self
        self.n_ctx, self.silent = n_ctx, silent

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def _send(self, data, code=200):
                body = json.dumps(data).encode()
                self.send_response(code)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def do_POST(self):
                payload = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                outer.posts.append(payload)
                tokens = sum(len(m["content"]) for m in payload["messages"]) // 4
                if outer.silent:
                    return self._send({"choices": [{"message": {"content": "cut, said nothing"},
                                                    "finish_reason": "stop"}],
                                       "truncated": True,
                                       "usage": {"prompt_tokens": outer.n_ctx}})
                if tokens > outer.n_ctx:
                    return self._send({"error": {
                        "code": 400, "type": "exceed_context_size_error",
                        "message": "the request exceeds the available context size, try "
                                   "increasing it", "n_prompt_tokens": tokens,
                        "n_ctx": outer.n_ctx}}, 400)
                self._send({"choices": [{"message": {"content": "Fitted."},
                                         "finish_reason": "stop"}],
                            "usage": {"prompt_tokens": tokens}})
        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), H)
        self.httpd.daemon_threads = True
        self.url = f"http://127.0.0.1:{self.httpd.server_address[1]}/v1"
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self.thread.start()

    def close(self):
        self.httpd.shutdown()
        self.httpd.server_close()
        self.thread.join(5)


@pytest.fixture
def too_long_box():
    made = []

    def make(**kw):
        b = TooLongBox(**kw)
        made.append(b)
        return b
    yield make
    for b in made:
        b.close()


def test_a_server_saying_too_long_gets_one_shrunk_request_and_its_context_is_lowered(
        too_long_box):
    box = too_long_box(n_ctx=4096)
    _set_up(url=box.url, context=65536)                   # it believes 65,536
    fb = Rec(LLMProvider.CLAUDE, "standin", reply="stand-in")
    llm = task_server.TaskServerClient(box.url, "critic", fallback=lambda: fb)
    turns = [{"role": "user" if i % 2 == 0 else "assistant", "content": "w " * 2000}
             for i in range(20)]
    got = llm.generate_text("Now?", "sys", max_tokens=500, conversation_history=turns)
    assert got == "Fitted." and llm.last_used == "server"
    assert len(box.posts) == 2 and llm.last_tries <= 1       # one more, not a try
    assert len(box.posts[1]["messages"]) < len(box.posts[0]["messages"])
    assert server_profiles.model(box.url, "critic")["context_found"] == 4096
    assert fb.sent == []


def test_a_question_too_long_even_alone_is_said_plainly_not_sent_again(too_long_box):
    box = too_long_box(n_ctx=1000)
    _set_up(url=box.url, context=100_000)
    llm = task_server.TaskServerClient(box.url, "critic", fallback=lambda: None)
    got = llm.generate_text("word " * 8000, "sys", max_tokens=300)
    assert got.startswith("Error generating text: This request is too long")
    assert len(box.posts) == 1
    again = llm.generate_text("word " * 8000, "sys", max_tokens=300)   # known now: not sent
    assert again.startswith("Error generating text:") and len(box.posts) == 1


def test_a_server_that_cuts_the_prompt_silently_is_believed_next_time(too_long_box):
    box = too_long_box(n_ctx=2048, silent=True)
    _set_up(url=box.url)
    llm = task_server.TaskServerClient(box.url, "critic")
    llm.generate_text("word " * 3000, "sys", max_tokens=200)
    assert server_profiles.model(box.url, "critic")["context_found"] == 2048
    assert cb.context_of(llm)[:1] == (2048,)


# ── the A server… box ────────────────────────────────────────────────

@pytest.fixture
def qapp():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def test_the_box_shows_the_context_and_the_writers_figure_is_kept(qapp):
    from src.ui.task_server_dialog import TaskServerDialog
    _set_up(context=32768, models={"critic": {"context_found": 8192}})
    dlg = TaskServerDialog("Critique & analysis", task_server.spec_for(URL, "critic"))
    try:
        dlg.models.setCurrentRow(0)
        assert dlg.context.specialValueText() == "As reported: 32,768"
        assert dlg.context.value() == 0 and not dlg.context_hint.isHidden()
        assert dlg.context_hint.text().startswith("Lowered to 8,192 after the server said")
        dlg.context.setValue(16384)
        setup = dlg.profile()["models"]["critic"]
        assert setup["context"] == 16384 and "context_found" not in setup
        assert dlg.context_hint.isHidden()
    finally:
        dlg.deleteLater()


def test_a_setup_saved_without_touching_context_writes_no_new_key(qapp):
    from src.ui.task_server_dialog import TaskServerDialog
    _set_up(models={"critic": {"tries": 3}})
    dlg = TaskServerDialog("Critique & analysis", task_server.spec_for(URL, "critic"))
    try:
        dlg.models.setCurrentRow(0)
        assert dlg.context.specialValueText() == "Not reported" and dlg.context_hint.isHidden()
        dlg.tries.setValue(4)
        setup = dlg.profile()["models"]["critic"]
        assert "context" not in setup and "context_found" not in setup
    finally:
        dlg.deleteLater()


# ── projects and chats from before ───────────────────────────────────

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
    _set_up(context=4096, models={"critic": {"context": 4096, "context_found": 2048}})
    for key in cc.TASK_MODEL_KEYS:
        cfg.set(key, task_server.spec_for(URL, "critic"))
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
        _set_up(context=4096)
        cfg.set("model_for_general", task_server.spec_for(URL, "critic"))
        WriterProject.load_project(str(path)).save_project(str(path))
        assert {f: f.read_bytes() for f in d.rglob("*") if f.is_file()} == first
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_an_interview_from_before_reads_and_a_fitted_answer_says_so(tmp_path):
    from src.ai import character_interview as ci
    from test_tone import _project
    p = _project(tmp_path)
    old = [{"question": f"Q{i}? " + "why " * 300, "answer": "Because. " * 300}
           for i in range(30)]
    roomy = Rec(LLMProvider.CLAUDE, "m", reply="I fear the sea.")
    got = ci.ask(roomy, p, p.characters[0], None, "c2", old, "What do you fear?")
    assert "fitted" not in got
    small = Sized(6000, LLMProvider.CLAUDE, reply="I fear the sea.")
    got = ci.ask(small, p, p.characters[0], None, "c2", old, "What do you fear?")
    assert got["fitted"] in (cb.SUMMARISED_LINE, chat_fit.LEFT_OUT_LINE)
    assert len(old) == 30
