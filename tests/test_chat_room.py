"""A.2 (2 Dec): the chat's room grows with the model; tools to read a long
manuscript in chunks; the rules; the right tools for each message; and
compacting while the reading grows. Fake models only."""

import os
from types import SimpleNamespace as NS

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from src.ai import chat_room, manuscript_tools as mt
from src.ai import project_lookup as pl


@pytest.fixture(scope="module", autouse=True)
def _one_app():
    """One QApplication for the whole file: a test that made its own and
    dropped it left the next window test with none (it aborted)."""
    from PyQt6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    yield app


class Fake:
    """A model the budget knows the context of."""
    def __init__(self, context, replies=()):
        self.context_tokens = context
        self.replies = list(replies)
        self.prompts = []

    def generate_text(self, prompt="", system_prompt="", max_tokens=0, temperature=0.7,
                      conversation_history=None, continue_if_truncated=False, **kw):
        self.prompts.append((prompt, list(conversation_history or [])))
        return self.replies.pop(0) if self.replies else "Done."


def _project(n=5, words=3000):
    chapters = []
    for i in range(1, n + 1):
        body = "\n\n".join(f"Paragraph {p} of chapter {i}. " + "word " * 100
                           for p in range(words // 100))
        if i == 3:
            body += "\n\nShe hid the brass key under the stair."
        chapters.append(NS(number=i, title=f"Night {i}", content=body,
                           planning=NS(description=f"Chapter {i} plan.", outline="",
                                       pov_character="Mara")))
    return NS(manuscript=NS(chapters=chapters))


# ── The room ─────────────────────────────────────────────────────────

def test_a_small_or_unknown_model_keeps_todays_budgets():
    assert chat_room.scale(Fake(16_384), 2000) == 1.0
    assert chat_room.scale(None, 2000) == 1.0
    assert chat_room.grow(1.0, 3000, 8000) == (3000, 8000)


def test_a_200k_model_gets_many_times_the_context():
    s = chat_room.scale(Fake(200_000), 2000)
    assert s > 10                                              # 200K: about eleven times
    mid = chat_room.scale(Fake(65_536), 2000)
    assert 2.5 < mid < 4.0
    assert chat_room.grow(mid, 15000)[0] > 37_500
    assert chat_room.part_chars(Fake(200_000), 2000) > chat_room.part_chars(Fake(16_384), 2000)


def test_the_right_tools_for_the_message():
    assert chat_room.tools_for("What should I call the cat?", "general", 1.0) == (False, False)
    assert chat_room.tools_for("Check continuity across the chapters", "general", 1.0) == \
        (True, True)
    assert chat_room.tools_for("Write the next scene", "writer", 12.0) == (True, False)
    assert chat_room.tools_for("Where does Mara lose the key?", "plot", 1.0) == (True, True)
    assert chat_room.tools_for("Make it darker", "general", 12.0) == (True, True)  # large model
    assert chat_room.rounds(1.0, False) == 2 and chat_room.rounds(12.0, True) == 12


def test_the_rules_carry_this_models_figures():
    block = chat_room.reading_block(Fake(200_000), 2000)
    assert "<manuscript_map>" in block and "<read_chapter>" in block
    assert "NOTES" in block and "Never say you read a chapter you did not fetch" in block
    words = int(block.split("You can hold about ")[1].split(" words")[0].replace(",", ""))
    assert words > 100_000


# ── The reading tools ────────────────────────────────────────────────

def test_the_map_lists_every_chapter():
    out = mt.handle_manuscript_map({}, _project())
    assert "5 chapters" in out and "Ch3: Night 3" in out and "POV Mara" in out
    assert "Chapter 3 plan." in out


def test_a_chapter_is_read_in_parts_with_the_next_tag():
    mt.set_part_chars(6_000)
    try:
        first = mt.handle_read_chapter({"ref": "Ch3"}, _project())
        assert first.startswith("CHAPTER 3: Night 3 · part 1 of ")
        assert '"part": 2' in first
        last_part = int(first.split("part 1 of ")[1].split(" ")[0])
        last = mt.handle_read_chapter({"ref": "3", "part": last_part}, _project())
        assert "brass key" in last and "(End of the chapter.)" in last
        assert "no chapter matched" in mt.handle_read_chapter({"ref": "Ch9"}, _project())
    finally:
        mt.set_part_chars(mt.DEFAULT_PART_CHARS)


def test_find_in_manuscript():
    out = mt.handle_find_in_manuscript({"query": "brass key"}, _project())
    assert out.startswith("'brass key' appears 1 time") and "Ch3:" in out
    assert "is not in the manuscript" in mt.handle_find_in_manuscript({"query": "zeppelin"},
                                                                      _project())


def test_the_lookup_loop_knows_the_reading_tags():
    calls = pl.extract_lookup_calls('<manuscript_map>{}</manuscript_map>\n'
                                    '<read_chapter>{"ref": "2"}</read_chapter>')
    assert [c["tool"] for c in calls] == ["manuscript_map", "read_chapter"]
    got = pl.dispatch_lookups(calls, _project())
    assert got[0]["result"].startswith("MANUSCRIPT MAP") and "CHAPTER 2" in got[1]["result"]


def test_a_long_reading_run_in_chunks_compacted_as_it_grows():
    llm = Fake(200_000, replies=[
        "Plan: map, then chapters 1 to 3.\n<manuscript_map>{}</manuscript_map>",
        'NOTES: 5 chapters.\n<read_chapter>{"ref": "1"}</read_chapter>\n'
        '<read_chapter>{"ref": "2"}</read_chapter>',
        'NOTES: Ch1, Ch2 read.\n<read_chapter>{"ref": "3"}</read_chapter>',
        "Answer: the key is hidden in Ch 3."])
    fitted = []

    def fit(prompt, history):
        fitted.append(len(history))
        return history[-4:]                                    # older rounds compacted
    reply, log = pl.run_with_lookups(llm, "Where is the key?", "system", _project(),
                                     max_lookup_rounds=chat_room.rounds(12.0, True), fit=fit)
    assert reply == "Answer: the key is hidden in Ch 3."
    assert len(log) == 3 and fitted == [2, 4, 6]               # offered for compacting each round
    assert len(llm.prompts[3][1]) == 4                         # and sent compacted
    assert "more rounds" in llm.prompts[1][0]                  # it is told how many are left


# ── The chat's prompt grows with the room ────────────────────────────

def test_the_open_chapter_is_sent_whole_to_a_large_model(qapp=None):
    from PyQt6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    from src.ui.main_window import ChatWorker
    long_chapter = "Line of the open chapter. " * 2_500             # about 65,000 characters
    ctx = {"current_chapter_content": long_chapter, "current_chapter_title": "Night"}
    small = ChatWorker("Hi", dict(ctx), "chapter_focus")
    small._room = 1.0
    assert "abridged" in small._build_context_prompt()
    large = ChatWorker("Hi", dict(ctx), "chapter_focus")
    large._room = chat_room.MAX_SCALE
    built = large._build_context_prompt()
    assert "abridged" not in built and long_chapter.strip() in built
    assert app is not None
