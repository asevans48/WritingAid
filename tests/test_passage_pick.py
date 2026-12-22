"""A.47 (5 Dec): the model's pick first when the chat asks which passage.

Fake models on the made-up chapter 5; no real model."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import drafting_project as dp  # noqa: E402

from src.ai import passage_pick as pp, passage_ref as pr  # noqa: E402

D2 = "rework the part where the cabin-boy sings at the door"
D8 = "tighten the part where my uncle gives me the letter from Hoseason"
SONG = "“For it’s my delight, of a shiny night,"            # the right place for D2
LETTER = "“Read that,” said he, and put the"                 # the right place for D8


class Fake:
    def __init__(self, reply="NONE", fail=False):
        self.reply, self.fail = reply, fail
        self.prompts, self.systems, self.temps = [], [], []

    def generate_text(self, prompt, system_prompt="", temperature=None, **k):
        self.prompts.append(prompt)
        self.systems.append(system_prompt)
        self.temps.append(temperature)
        if self.fail:
            raise RuntimeError("down")
        return self.reply


@pytest.fixture(scope="module")
def made(tmp_path_factory):
    p = dp.build(tmp_path_factory.mktemp("pick"), faulted=True)
    ch = p.manuscript.chapters[4]
    return p, ch, ch.content


def _para_of(text, words):
    a = text.index(words)
    return next((s, e) for s, e in pr.paragraphs(text) if s <= a < e)


# ── Placing the reply ─────────────────────────────────────────────────

def test_a_reply_is_placed_inside_a_paragraph_quotes_and_case_aside(made):
    p, ch, t = made
    want = _para_of(t, LETTER)
    assert pp.place(LETTER, t) == want
    assert pp.place('"Read that," said he, and put the', t) == want
    assert pp.place("said he, and put the", t) == want             # from inside it
    assert pp.place("NONE", t) is None and pp.place("", t) is None
    assert pp.place("Words that are nowhere in this chapter at all", t) is None
    assert pp.place("and the", t) is None                          # too short to be sure of


def test_a_quote_running_into_the_next_paragraph_takes_both(made):
    """The server's model, asked for "the part where the cabin-boy sings",
    quoted the line before the song and went on into the song."""
    p, ch, t = made
    lead = _para_of(t, "“O, pleasure!” says he")
    song = _para_of(t, SONG)
    i = t.index("“O, pleasure!” says he")
    j = t.index(SONG) + len(SONG)
    assert pp.place(t[i:j], t) == (lead[0], song[1])
    assert pp.place("“O, pleasure!” says he; and then began to sing:", t) == lead


def test_a_quote_far_too_long_keeps_its_first_paragraph(made):
    p, ch, t = made
    paras = pr.paragraphs(t)
    a, b = paras[2][0], paras[8][1]
    assert pp.place(t[a:b], t) == paras[2]


def test_words_in_two_paragraphs_are_not_placed():
    t = "He said nothing at all to me.\n\nThen he said nothing at all to me."
    assert pp.place("he said nothing at all to me", t) is None


# ── Which questions go to a model ─────────────────────────────────────

def test_only_an_unsure_description_is_wanted(made):
    p, ch, t = made
    ref = pr.resolve(D8, t, project=p, chapter=ch)
    assert not ref.sure and ref.how == "described" and pp.wanted(ref)
    assert not pp.wanted(pr.resolve("tighten paragraph 3", t, project=p, chapter=ch))
    sure = pr.at(t, 0, 50, "described")
    assert not pp.wanted(sure)
    quote = pr.Ref(how="quote", sure=False, choices=[sure, sure])
    assert not pp.wanted(quote) and not pp.wanted(None)


# ── Asking ────────────────────────────────────────────────────────────

def test_ask_gives_the_paragraph_the_model_names(made):
    p, ch, t = made
    llm = Fake(LETTER)
    got = pp.ask(llm, t, D8, p)
    assert (got.start, got.end) == _para_of(t, LETTER) and got.how == "described"
    # S.23b turned rules_rewording on (round 297): the bank's line, the house rules once
    assert llm.systems == [pp.system_for(llm, p)] and llm.temps == [0.0]
    assert llm.systems[0].startswith(pp.SYSTEM) and llm.systems[0].count("=== HOUSE RULES ===") == 1
    assert "=== THE WRITER SAYS ===\n" + D8 in llm.prompts[0]


@pytest.mark.parametrize("llm", [Fake("NONE"), Fake(fail=True), Fake("Error generating text: x"),
                                 Fake("Words that are nowhere in this chapter at all")])
def test_no_pick_when_the_model_gives_none(made, llm):
    p, ch, t = made
    assert pp.ask(llm, t, D8, p) is None


def test_no_model_no_pick(made):
    p, ch, t = made
    assert pp.ask(None, t, D8, p) is None


def test_private_terms_are_not_in_the_prompt(made, monkeypatch):
    from src.ai import privacy
    p, ch, t = made
    monkeypatch.setattr(privacy, "terms", lambda project: ["Hoseason", "Ransome"])
    llm = Fake("NONE")
    pp.ask(llm, t, D8, p)
    assert "Hoseason" not in llm.prompts[0] and "Ransome" not in llm.prompts[0]


def test_a_chapter_beyond_the_models_room_is_read_in_pieces(made):
    """X.9 (round 184): before, a chapter beyond the model's room was not
    sent at all (this test's old form). Now it is read in pieces, each
    within the room, and the one place found is the pick."""
    from src.ai import context_budget as cb
    p, ch, t = made
    llm = Fake(LETTER)
    llm.context_tokens, llm.model = 2000, "fake"
    ref = pp.ask(llm, t, D8, p)
    assert len(llm.prompts) > 1
    assert all(cb.count_messages(llm, q, sysp) + pp.REPLY <= 2000 - 200     # as sent (round 297)
               for q, sysp in zip(llm.prompts, llm.systems))
    assert ref is not None and ref.text.startswith(LETTER)


# ── Ordering ──────────────────────────────────────────────────────────

def test_a_pick_among_the_places_moves_first(made):
    p, ch, t = made
    ref = pr.resolve(D8, t, project=p, chapter=ch)
    second = ref.choices[1]
    inside = pr.at(t, *_para_of(t, second.text[:40]), "described")  # a paragraph of the second
    out, model_s = pp.first(ref, inside)
    assert model_s and out.choices[0] == second                      # the rules' place, moved
    assert out.choices[1:] == [ref.choices[0]] + ref.choices[2:]
    assert "model" not in out.choices[0].label                       # the place's label stays


def test_a_pick_outside_the_places_is_added_first_and_three_stay(made):
    p, ch, t = made
    ref = pr.resolve(D2, t, project=p, chapter=ch)
    right = pr.at(t, *_para_of(t, SONG), "described")
    assert not any(c.start < right.end and right.start < c.end
                   for c in ref.choices)                             # A.46: none was right
    out, model_s = pp.first(ref, right)
    assert model_s and out.choices[0].start == right.start
    assert len(out.choices) <= pr.CHOICES
    assert [c.start for c in out.choices[1:]] == [c.start for c in ref.choices[:pr.CHOICES - 1]]


def test_no_pick_leaves_the_places_as_they_were(made):
    p, ch, t = made
    ref = pr.resolve(D8, t, project=p, chapter=ch)
    assert pp.first(ref, None) == (ref, False)


def test_the_option_says_it_is_the_models():
    assert pp.option("paragraph 12", "Read that", True) == \
        "paragraph 12 (the model's pick): “Read that”"
    assert pp.option("paragraph 12", "Read that", False) == "paragraph 12: “Read that”"


# ── In the chat ───────────────────────────────────────────────────────

@pytest.fixture
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


@pytest.fixture
def chat(app, tmp_path, monkeypatch):
    from src.ui import passage_hand
    from src.utils.proofing import LanguageToolEngine
    from src.ui.manuscript_editor import ChapterEditor
    import test_passage_hand as th
    monkeypatch.setattr(LanguageToolEngine, "ensure_started", lambda self: False)
    p = dp.build(tmp_path, faulted=True)
    ch = p.manuscript.chapters[4]
    ce = ChapterEditor(ch, project=p)
    mw = th.Stand(ce, p)
    later = []
    monkeypatch.setattr(passage_hand, "_background", lambda mw, fn, done: later.append((fn, done)))
    yield mw, ce, ch, p, later
    passage_hand.let_go(mw)
    ce.close()
    ce.deleteLater()
    app.processEvents()


def _land(later):
    fn, done = later.pop(0)
    done(fn())


def _words(mw):
    from src.ui import chat_confirm
    pending = chat_confirm._pending(mw.chat_widget)
    return pending, pending[-1]["words"] if pending else []


def test_the_chat_asks_with_the_models_pick_first(chat, monkeypatch):
    from src.ui import chat_confirm, passage_hand
    mw, ce, ch, p, later = chat
    llm = Fake(LETTER)
    monkeypatch.setattr(passage_hand, "_chat_llm", lambda mw: llm)
    mw._handle_chat_message(D8, "chapter_focus")
    assert mw.chat_widget.said[-1] == "Looking for it…" and mw.sent == []
    assert _words(mw)[1] == []                                       # not asked yet
    _land(later)
    pending, words = _words(mw)
    assert "(the model's pick)" in words[0] and "Read that" in words[0]
    assert sum("model's pick" in w for w in words) == 1 and words[-1] == "None of these"
    chat_confirm.choose(mw.chat_widget, len(pending) - 1, 0)          # nothing taken till now
    hand = passage_hand.current(mw)
    assert hand is not None and LETTER in hand.ref().text
    assert "model" not in mw.sent[0][1]["passage"]["label"]


def test_typed_meanwhile_the_rules_places_are_asked(chat, monkeypatch):
    from PyQt6.QtGui import QTextCursor
    from src.ui import passage_hand
    mw, ce, ch, p, later = chat
    monkeypatch.setattr(passage_hand, "_chat_llm", lambda mw: Fake(LETTER))
    mw._handle_chat_message(D8, "chapter_focus")
    c = QTextCursor(ce.editor.document())
    c.insertText("A new first line.\n\n")
    _land(later)
    words = _words(mw)[1]
    assert words and not any("model's pick" in w for w in words)


def test_a_chapter_closed_meanwhile_takes_nothing(chat, monkeypatch):
    from src.ui import passage_hand
    mw, ce, ch, p, later = chat
    monkeypatch.setattr(passage_hand, "_chat_llm", lambda mw: Fake(LETTER))
    mw._handle_chat_message(D8, "chapter_focus")
    mw.manuscript_editor.current_chapter_editor = None
    _land(later)
    assert "no longer open" in mw.chat_widget.said[-1] and _words(mw)[1] == []


def test_a_newer_message_drops_the_older_answer(chat, monkeypatch):
    from src.ui import passage_hand
    mw, ce, ch, p, later = chat
    monkeypatch.setattr(passage_hand, "_chat_llm", lambda mw: Fake(LETTER))
    mw._handle_chat_message(D8, "chapter_focus")
    mw._handle_chat_message(D8, "chapter_focus")
    _land(later)                                                     # the first: dropped
    assert _words(mw)[1] == []
    _land(later)
    assert "(the model's pick)" in _words(mw)[1][0]


def test_with_no_pick_the_rules_places_are_asked(chat, monkeypatch):
    from src.ui import passage_hand
    mw, ce, ch, p, later = chat
    monkeypatch.setattr(passage_hand, "_chat_llm", lambda mw: Fake("NONE"))
    mw._handle_chat_message(D8, "chapter_focus")
    _land(later)
    words = _words(mw)[1]
    assert words and not any("model's pick" in w for w in words)


def test_no_model_asks_at_once_as_before(chat, monkeypatch):
    from src.ui import passage_hand
    mw, ce, ch, p, later = chat
    monkeypatch.setattr(passage_hand, "_chat_llm", lambda mw: None)
    mw._handle_chat_message(D8, "chapter_focus")
    assert later == [] and "Looking for it…" not in mw.chat_widget.said
    assert _words(mw)[1][-1] == "None of these"


def test_a_sure_place_never_reaches_the_model(chat, monkeypatch):
    from src.ui import passage_hand
    mw, ce, ch, p, later = chat
    llm = Fake(LETTER)
    monkeypatch.setattr(passage_hand, "_chat_llm", lambda mw: llm)
    mw._handle_chat_message("tighten paragraph 3", "chapter_focus")
    mw._handle_chat_message("tighten “I have never felt such pity”", "chapter_focus")
    assert later == [] and llm.prompts == []


def test_write_mode_never_asks_the_model(chat, monkeypatch):
    from src.ui import passage_hand
    mw, ce, ch, p, later = chat
    llm = Fake(LETTER)
    monkeypatch.setattr(passage_hand, "_chat_llm", lambda mw: llm)
    assert passage_hand.at_send(mw, D8, "writer") is False
    assert later == [] and llm.prompts == []
