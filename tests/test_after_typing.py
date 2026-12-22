"""SP.4: what the editor does when typing stops is done once, and what it
shows is what it showed before.

The code as it was is kept here (``old_…``, ``OldEditor``) and the new is held
to it on random text, as ``tests/test_editor_performance.py`` does. Nothing
here asserts a time: the work is counted."""

from __future__ import annotations

import copy
import os
import random
import re
import sys
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

from src.ui import enhanced_text_editor as ete  # noqa: E402
from src.ui.enhanced_text_editor import CheckMode, EnhancedTextEditor  # noqa: E402
from src.utils import after_typing, overuse, proofing  # noqa: E402
from src.utils.overuse import OveruseDetector  # noqa: E402


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


@pytest.fixture(autouse=True)
def _no_languagetool(monkeypatch):
    monkeypatch.setattr(proofing.LanguageToolEngine, "ensure_started", lambda self: False)


# ── The code as it was ────────────────────────────────────────────────

def old_sentence_at(text, pos, limit=180):
    start = max(text.rfind(". ", 0, pos), text.rfind("\n", 0, pos), text.rfind("? ", 0, pos),
                text.rfind("! ", 0, pos))
    start = 0 if start < 0 else start + 1
    ends = [i for i in (text.find(". ", pos), text.find("\n", pos), text.find("? ", pos),
                        text.find("! ", pos)) if i >= 0]
    end = min(ends) + 1 if ends else len(text)
    sentence = " ".join(text[start:end].split())
    return sentence if len(sentence) <= limit else sentence[:limit - 1] + "…"


def old_sentences_with(text, word, limit=3):
    out = []
    for m in re.finditer(rf"(?<![A-Za-z']){re.escape(word)}(?![A-Za-z])", text, re.I):
        sentence = old_sentence_at(text, m.start())
        if sentence not in out:
            out.append(sentence)
        if len(out) >= limit:
            break
    return out


def old_review_items(self, limit=40):
    if not self.review_low_counts or not self._text:
        return []
    text = self._text
    items = []
    strong = self._strong()
    for word, count in self._cached_counts.items():
        if (self.threshold <= count < strong and len(word) > 2
                and word not in self.IGNORE_WORDS and word not in self._ignored_words
                and word not in self._names and word not in self._FUNCTION_WORDS
                and not self._close_echo(word)):
            items.append({"key": f"w:{word}", "text": word, "count": count,
                          "sentences": old_sentences_with(text, word),
                          "suspicion": self.heuristic_verdict(word, count)[0]})
    light = dict(self._review_pending_phrases)
    light.update(self._cached_phrase_positions)
    for phrase, positions in light.items():
        gaps = [b[0] - a[1] for a, b in zip(positions, positions[1:])]
        if gaps and min(gaps) <= self.PHRASE_ECHO_CHARS:
            continue
        if len(positions) < self.phrase_strong_threshold:
            items.append({"key": f"p:{phrase}", "text": phrase, "count": len(positions),
                          "sentences": [old_sentence_at(text, s) for s, _ in positions[:3]],
                          "suspicion": self.phrase_verdict(phrase, positions)[0]})
    items.sort(key=lambda i: not i["suspicion"])
    return items[:limit]


def old_readability(text):
    text = proofing.normalize_apostrophes(text or "")
    words = proofing._WORD_RX.findall(text)
    if len(words) < 3:
        return None
    sentences = max(1, len(proofing._SENT_RX.findall(text)) or 1)
    for para in re.split(r"\n+", text):
        p = para.strip()
        if p and not re.search(r"[.!?…][\"”’')\]]*$", p) and proofing._WORD_RX.search(p):
            sentences += 1
    syllables = sum(proofing.count_syllables.__wrapped__(w) for w in words)
    wps = len(words) / sentences
    spw = syllables / len(words)
    grade = 0.39 * wps + 11.8 * spw - 15.59
    ease = 206.835 - 1.015 * wps - 84.6 * spw
    return proofing.Readability(len(words), sentences, syllables, round(max(0.0, grade), 1),
                                round(max(0.0, min(100.0, ease)), 1))


class OldEditor(EnhancedTextEditor):
    """The editor with its three steps after a key as they were."""

    def _on_text_changed(self):
        cur = self.textCursor()
        block = cur.block()
        pos = cur.positionInBlock()
        if pos > 0 and block.text()[pos - 1:pos].isalpha():
            self.writing_highlighter.set_typing_position(block.blockNumber(), pos)
        else:
            self.writing_highlighter.set_typing_position(None)
        self._update_timer.start(1500)

    def _on_cursor_moved(self):
        hl = self.writing_highlighter
        if hl._typing is None:
            return
        cur = self.textCursor()
        if (cur.block().blockNumber(), cur.positionInBlock()) != hl._typing:
            hl.set_typing_position(None)
            b = self.document().findBlockByNumber(cur.block().blockNumber())
            if b.isValid():
                hl.rehighlightBlock(b)

    def _update_realtime_analysis(self):
        hl = self.writing_highlighter
        if hl._typing is not None:
            pending = hl._typing
            hl.set_typing_position(None)
            b = self.document().findBlockByNumber(pending[0])
            if b.isValid():
                hl.rehighlightBlock(b)
        current_text = self.toPlainText()
        current_hash = hash(current_text)
        if current_hash != self._last_text_hash:
            self._last_text_hash = current_hash
            self.overuse_detector.update_cache(current_text)
            hl.update_full_text(current_text)
            if hl.get_grammar_mode() == CheckMode.REALTIME:
                hl.request_grammar_check()
            if hl.get_overuse_mode() == CheckMode.REALTIME:
                hl.rehighlight()
            self._review_timer.start()
        self._update_phase()


# ── Random text ───────────────────────────────────────────────────────

WORDS = ("lantern pier ferry recieve the a of can can't Mara's Mara one one-half well-known "
         "harbour harbour tide tide's door opened slowly quiet quiet café ſtill ink Ink K "
         "abc1 2nd a_b rope's rope dogs' non‑stop was seen very tommorow").split()
PLAIN = [" "] * 8 + [", ", "\n", "  ", "-", " - ", "; "]
KINDS = {"full stops": PLAIN + [". "] * 2, "all marks": PLAIN + [". ", "? ", "! ", '." “', ".” "],
         "one sentence": [" "], "no space after": [" ", " ", ".", "?", "!\n"]}


def random_text(rng, words, kind):
    return "".join(rng.choice(WORDS) + rng.choice(KINDS[kind]) for _ in range(words))


def texts():
    out = ["", " ", ".", "\n", ". ", "? ", "word", ". . ", "x\n\ny", "İstanbul ıce ice. Ice ice ice."]
    for seed in range(200 - len(out)):
        rng = random.Random(seed)
        out.append(random_text(rng, rng.choice((3, 40, 300, 900)), sorted(KINDS)[seed % 4]))
    return out


TEXTS = texts()


def detector(**settings):
    d = OveruseDetector(**settings)
    d.review_low_counts = True
    return d


def test_the_sentence_at_every_place_is_the_same(monkeypatch):
    for text in TEXTS:
        every = range(len(text) + 1) if len(text) < 600 else \
            random.Random(len(text)).sample(range(len(text) + 1), 300)
        for pos in every:
            assert overuse._sentence_at(text, pos) == old_sentence_at(text, pos), (pos, text[:80])
    # A window so small that marks are cut by its edge.
    for near in (1, 2, 3, 7):
        monkeypatch.setattr(after_typing, "NEAR", near)
        for text in TEXTS[:60]:
            for pos in range(0, len(text) + 1, 3):
                assert after_typing.sentence_at(text, pos) == old_sentence_at(text, pos)


def test_a_long_sentence_is_looked_for_until_its_ends_are_found():
    text = "First. " + "word " * 5000 + "end. Last."
    for pos in (0, 7, 100, 12000, len(text) - 12, len(text)):
        assert after_typing.sentence_bounds(text, pos)[0] == \
            (7 if text.rfind(". ", 0, pos) == 5 else text.rfind(". ", 0, pos) + 1) - \
            (1 if text.rfind(". ", 0, pos) == 5 else 0)
        assert overuse._sentence_at(text, pos) == old_sentence_at(text, pos)


def test_a_words_sentences_are_the_same():
    words = sorted({w.lower() for w in WORDS} | {"ice", "still", "k", "caf", "half", "t", "-", "'"})
    for text in TEXTS:
        for word in words:
            for limit in (1, 3):
                assert overuse._sentences_with(text, word, limit) == \
                    old_sentences_with(text, word, limit), (word, text[:80])


def test_review_items_are_the_same_in_the_same_order():
    some = 0
    for n, text in enumerate(TEXTS):
        d = detector(threshold=3, phrase_threshold=2)
        if n % 3 == 0:
            d.set_names(["Mara", "the Harbour"])
        if n % 4 == 0:
            d.apply_verdicts({"w:lantern": (True, "x"), "w:rope": (False, ""), "p:lantern pier": (True, "y")})
        d.update_cache(text)
        items = d.review_items()
        assert items == old_review_items(d)
        assert d.review_items(limit=5) == old_review_items(d, 5)
        some += len(items)
    assert some > 500                              # the texts give it something to do


def test_readability_and_syllables_are_the_same():
    for text in TEXTS:
        assert proofing.readability(text) == old_readability(text)
    for word in {w for t in TEXTS for w in re.findall(r"[^\W\d_]+(?:['’][a-z]+)*", t)} | \
            {"", "'", "created", "nation’s", "Ideas", "played", "boxes"}:
        assert proofing.count_syllables(word) == proofing.count_syllables.__wrapped__(word)
    assert proofing.readability(None) is None


# ── An answer is kept, and not for longer than it is true ─────────────

ECHO = ("A lantern hung there. " + "Nobody said a word about it at all. " * 9) * 5


def reviewed(d, monkeypatch):
    runs = []
    work = OveruseDetector._review_items
    monkeypatch.setattr(OveruseDetector, "_review_items",
                        lambda self, limit: runs.append(limit) or work(self, limit))
    d.update_cache(ECHO)
    return runs


def test_the_same_text_is_worked_out_once(monkeypatch):
    d = detector()
    runs = reviewed(d, monkeypatch)
    first = d.review_items()
    d.update_cache("".join(list(ECHO)))            # the same words, another string
    assert first and d.review_items() == first and len(runs) == 1
    first[0]["sentences"].append("changed by whoever asked")
    first.clear()
    assert d.review_items() == old_review_items(d) and len(runs) == 1


@pytest.mark.parametrize("change", [
    lambda d: setattr(d, "threshold", 4),
    lambda d: setattr(d, "strong_threshold", 4),
    lambda d: setattr(d, "phrase_strong_threshold", 9),
    lambda d: d.set_names(["Lantern"]),
    lambda d: d.ignore_word("lantern"),
    lambda d: d.ignore_phrase("lantern hung"),
    lambda d: d.apply_verdicts({"p:lantern hung": (True, "x")}),
    lambda d: d.update_cache(ECHO + " A lantern."),
    lambda d: (d.set_names(["Lantern"]), d.update_cache(ECHO)),
    lambda d: setattr(d, "review_low_counts", False),
], ids=["threshold", "strong", "strong phrase", "names", "ignored word", "ignored phrase", "verdict",
        "text", "names counted", "switched off"])
def test_a_kept_list_is_not_used_after_a_change(change, monkeypatch):
    d = detector()
    d.strong_threshold = 60
    d.phrase_strong_threshold = 60
    runs = reviewed(d, monkeypatch)
    before = d.review_items()
    change(d)
    after = d.review_items()
    assert after == old_review_items(d)
    assert len(runs) == 2 or after == []
    assert before


def test_readability_is_counted_again_for_another_text():
    one, two = "The dog ran to the sea. It was cold.", "The dog ran to the sea. It was colder."
    first = proofing.readability(one)
    first.words = 99                               # a caller's copy is its own
    assert proofing.readability(one) == old_readability(one)
    assert proofing.readability(two) == old_readability(two)


# ── The marks after each key, and after each pause ────────────────────

START = ("She recieve the letter and and went out. It was seen by Tobbin very slowly.\n"
         "The lantern hung by the pier. The lantern hung low. A lantern hung there.\n"
         "\n"
         "Harbour lights, harbour walls. Harbour men. Tommorow the harbour closes\n"
         "He walked home. ")


def open_in(kind, text, overuse_mode, style_mode, phase="revising", focus=False):
    ed = kind()
    hl = ed.writing_highlighter
    hl._style_mode, hl._overuse_mode, hl.focus = style_mode, overuse_mode, focus
    hl.phase = phase
    ed._no_repetition_judge = True
    ed.setPlainText(text)
    ed.do_initial_check()
    ed._update_timer.stop()
    return ed


def shown(ed):
    """Every mark drawn, and every flag kept, by paragraph."""
    drawn, block = [], ed.document().begin()
    while block.isValid():
        for f in block.layout().formats():
            c = f.format
            drawn.append((block.blockNumber(), f.start, f.length, c.background().color().name(),
                          c.underlineColor().name(), c.underlineStyle(), c.fontPointSize(),
                          c.fontWeight(), c.fontItalic()))
        block = block.next()
    flags = {n: [(e.error_type, e.word, e.start, e.end, e.reason) for e in errors]
             for n, errors in ed.writing_highlighter._errors.items()}
    return drawn, flags


def pause(ed, times):
    """The waits that follow a key, let run out: at most ``times``."""
    ran = 0
    while ed._update_timer.isActive() and ran < times:
        ed._update_timer.stop()
        ed._update_realtime_analysis()
        ran += 1
    return ran


KEYS = "the lantern hung tommorow harbour. Qzx and and recieve, was seen. Very *low* "


def act(rng):
    """One thing a writer does, as (what, with what)."""
    roll = rng.random()
    if roll < 0.72:
        return "key", None
    if roll < 0.80:
        return "back", None
    if roll < 0.84:
        return "enter", None
    if roll < 0.90:
        return "cursor", rng.random()
    if roll < 0.93:
        return "arrow", rng.random() < 0.5
    if roll < 0.94:
        return "undo", None
    if roll < 0.955:
        return "redraw", None                        # a verdict came, a rule changed
    return "pause", None


def do(ed, what, value, key):
    from PyQt6.QtCore import Qt
    from PyQt6.QtTest import QTest
    if what == "key":
        QTest.keyClicks(ed, key)
    elif what == "back":
        QTest.keyClick(ed, Qt.Key.Key_Backspace)
    elif what == "enter":
        QTest.keyClick(ed, Qt.Key.Key_Return)
    elif what == "arrow":
        QTest.keyClick(ed, Qt.Key.Key_Left if value else Qt.Key.Key_Right)
    elif what == "redraw":
        ed.writing_highlighter.rehighlight()
    elif what == "undo":
        ed.undo()
    elif what == "cursor":
        cursor = ed.textCursor()
        cursor.setPosition(int(value * len(ed.toPlainText())))
        ed.setTextCursor(cursor)


@pytest.mark.parametrize("overuse_mode,style_mode", [
    (CheckMode.ON_DEMAND, CheckMode.OFF), (CheckMode.ON_DEMAND, CheckMode.ON_DEMAND),
    (CheckMode.REALTIME, CheckMode.REALTIME)])
@pytest.mark.parametrize("seed", range(4))
def test_the_marks_are_the_same_after_everything_a_writer_does(app, overuse_mode, style_mode, seed):
    """Letters, spaces, new paragraphs, deleting, clicking elsewhere, undoing
    and stopping: after each, both editors show the same. The old one goes on
    checking after a pause; six of its rounds are let run."""
    rng = random.Random(seed)
    old = open_in(OldEditor, START, overuse_mode, style_mode, focus=seed == 3)
    new = open_in(EnhancedTextEditor, START, overuse_mode, style_mode, focus=seed == 3)
    assert shown(old) == shown(new)
    at = 0
    for step in range(260):
        what, value = act(rng)
        key = KEYS[at % len(KEYS)]
        if what == "key":
            at += 1
        if what == "pause":
            pause(old, 6)
            assert pause(new, 6) <= 2                # and then it is still
            assert not new._update_timer.isActive()
        else:
            for ed in (old, new):
                do(ed, what, value, key)
        assert new.toPlainText() == old.toPlainText()
        assert shown(new) == shown(old), (step, what, key)
        assert new._review_timer.isActive() == old._review_timer.isActive()
    old.deleteLater()
    new.deleteLater()


def test_200_keys_show_the_same_marks_and_draw_the_paragraph_less(app, monkeypatch):
    counted = {}
    draw = ete.WritingHighlighter.highlightBlock

    def counting(self, text):
        counted[id(self)] = counted.get(id(self), 0) + 1
        draw(self, text)
    monkeypatch.setattr(ete.WritingHighlighter, "highlightBlock", counting)
    from PyQt6.QtTest import QTest
    editors = [open_in(k, START, CheckMode.ON_DEMAND, CheckMode.OFF)
               for k in (OldEditor, EnhancedTextEditor)]
    counted.clear()
    for ed in editors:
        cursor = ed.textCursor()
        cursor.setPosition(START.index("Harbour lights"))
        ed.setTextCursor(cursor)
    for key in ("the tommorow recieve lantern hung " * 8)[:200]:
        for ed in editors:
            QTest.keyClicks(ed, key)
        assert shown(editors[0]) == shown(editors[1])
    old, new = (counted[id(ed.writing_highlighter)] for ed in editors)
    assert old > 500 and new <= 400                  # 2.6 a key, and at most two


def test_the_word_being_typed_is_not_marked_before_it_is_finished(app):
    from PyQt6.QtTest import QTest
    ed = open_in(EnhancedTextEditor, "She said. ", CheckMode.ON_DEMAND, CheckMode.OFF)
    cursor = ed.textCursor()
    cursor.movePosition(cursor.MoveOperation.End)
    ed.setTextCursor(cursor)

    def spelling():
        return [f[1] for f in shown(ed)[1].get(0, []) if f[0] == ete.ErrorType.SPELLING]
    for n, key in enumerate("tommorow"):
        QTest.keyClicks(ed, key)
        assert not spelling(), "tommorow"[:n + 1]
    pause(ed, 5)
    assert not spelling()                            # as before: the cursor is still on it
    QTest.keyClicks(ed, " ")
    assert spelling() == ["tommorow"]


def test_the_editor_is_still_after_a_stop_in_the_middle_of_a_word(app, monkeypatch):
    """It used to check the paragraph again every second and a half."""
    from PyQt6.QtTest import QTest
    for kind, most in ((OldEditor, 20), (EnhancedTextEditor, 2)):
        ed = open_in(kind, START, CheckMode.ON_DEMAND, CheckMode.OFF)
        QTest.keyClicks(ed, "Tomm")
        assert pause(ed, 20) == most
    assert not ed._update_timer.isActive()


def test_a_mark_drawn_does_not_start_the_wait_and_a_key_does(app):
    """Only where the cursor stands after a letter nobody waited for yet, as
    before: the word there is let alone, once."""
    from PyQt6.QtTest import QTest
    ed = open_in(EnhancedTextEditor, START, CheckMode.ON_DEMAND, CheckMode.OFF)
    ed.writing_highlighter.rehighlight()
    ed.writing_highlighter.rehighlightBlock(ed.document().begin())
    assert not ed._update_timer.isActive()
    QTest.keyClicks(ed, "x")
    assert ed._update_timer.isActive()
    assert ed._update_timer.interval() == 1500 and ed._review_timer.interval() == 2500


def test_automatic_still_goes_back_to_revising_when_the_writer_is_still(app, monkeypatch):
    """With Automatic on, three minutes' rest in the middle of a word ended
    drafting, because the editor never stopped looking."""
    import time
    from PyQt6.QtTest import QTest
    clock = [1000.0]
    monkeypatch.setattr(time, "monotonic", lambda: clock[0])
    for kind in (OldEditor, EnhancedTextEditor):
        clock[0] = 1000.0
        ed = open_in(kind, START, CheckMode.ON_DEMAND, CheckMode.OFF)
        ed.phase_setting = "auto"
        cursor = ed.textCursor()
        cursor.movePosition(cursor.MoveOperation.End)
        ed.setTextCursor(cursor)
        ed._update_phase()
        QTest.keyClicks(ed, "one two three four five six seven eight nine ten eleven twelve "
                            "thirteen fourtee")
        looks, drafted = 0, False
        while ed._update_timer.isActive() and clock[0] < 1400 and looks < 400:
            clock[0] += ed._update_timer.interval() / 1000
            ed._update_timer.stop()
            ed._update_realtime_analysis()
            looks += 1
            drafted = drafted or ed.writing_highlighter.phase == "drafting"
            if drafted and ed.writing_highlighter.phase == "revising":
                break
        assert drafted and ed.writing_highlighter.phase == "revising"
        assert 1180 <= clock[0] <= 1190
    assert looks < 10                                # 120 before


# ── A pause in a chapter of 5,000 words ───────────────────────────────

@pytest.fixture
def chapter_editor(app, monkeypatch):
    """The sample's own chapter open, with a model that finds nothing wrong."""
    import speed_samples
    from src.models.project import Chapter, WriterProject
    from src.ui.manuscript_editor import ChapterEditor
    for worker in (ete._RepetitionWorker, ete._FlagReviewWorker):
        monkeypatch.setattr(worker, "run", lambda self: self.done.emit({}, False))
    text = speed_samples.ordinary_text(5000, ["Mara Venn", "Tobin Quill"], random.Random(7))
    made = ChapterEditor(Chapter(id="c1", number=1, title="One", content=text),
                         project=WriterProject(name="t"))
    made.resize(1200, 800)
    let_finish(made, app)
    for timer in (made.editor._update_timer, made.editor._review_timer, made._readability_timer):
        timer.stop()
    yield made
    try:
        let_finish(made, app)
        made.deleteLater()
    except RuntimeError:
        pass                                         # the test deleted it


def let_finish(made, app):
    for worker in (made.editor._review_worker, made.editor._flag_worker):
        if worker is not None:
            worker.wait(5000)
    app.processEvents()


def test_a_pause_looks_the_chapter_over_once(app, chapter_editor, monkeypatch):
    from PyQt6.QtTest import QTest
    ed, counted = chapter_editor.editor, {}

    def count(owner, name):
        real = getattr(owner, name)

        def counting(*a, **k):
            counted[name] = counted.get(name, 0) + 1
            return real(*a, **k)
        monkeypatch.setattr(owner, name, counting)
    count(OveruseDetector, "_review_items")
    count(OveruseDetector, "_index_phrase_positions")
    count(EnhancedTextEditor, "_start_flag_review")
    count(chapter_editor, "_update_readability")
    began = proofing._readability.cache_info().misses
    cursor = ed.textCursor()
    cursor.setPosition(ed.toPlainText().index(" ", 9000))
    ed.setTextCursor(cursor)
    QTest.keyClicks(ed, " the rain kept on and nobody had thou")
    # What the six seconds after would bring, in the order their waits end.
    reviews = 0
    for _ in range(8):
        chapter_editor._update_readability()
        if not pause(ed, 1) and not ed._review_timer.isActive():
            break
        if ed._review_timer.isActive() and not ed._update_timer.isActive():
            ed._review_timer.stop()
            ed._review_in_steps()
            assert ed._repeats_timer.isActive()
            let_finish(chapter_editor, app)          # the second step runs here
            assert not ed._repeats_timer.isActive()
            let_finish(chapter_editor, app)
            reviews += 1
    assert reviews == 1 and counted["_start_flag_review"] == 1
    assert counted["_review_items"] == 1 and counted["_index_phrase_positions"] == 1
    assert counted["_update_readability"] > 1        # asked more than once …
    assert proofing._readability.cache_info().misses == began + 1    # … and counted once
    assert not ed._update_timer.isActive() and not ed._review_timer.isActive()


def test_the_model_is_sent_what_it_was_sent(app, chapter_editor, monkeypatch):
    ed, sent = chapter_editor.editor, []
    init = ete._RepetitionWorker.__init__
    monkeypatch.setattr(ete._RepetitionWorker, "__init__",
                        lambda self, items, context="": sent.append(copy.deepcopy(items))
                        or init(self, items, context))
    ed._start_repetition_review()
    let_finish(chapter_editor, app)
    assert sent == [old_review_items(ed.overuse_detector)] and len(sent[0]) == 40


def test_words_typed_between_the_two_steps_of_a_review_start_it_again(app, chapter_editor,
                                                                     monkeypatch):
    """The second step is not finished on a text that is gone, and not lost."""
    from PyQt6.QtTest import QTest
    ed, asked = chapter_editor.editor, []
    work = OveruseDetector.review_items
    monkeypatch.setattr(OveruseDetector, "review_items",
                        lambda self, limit=40: asked.append(self._text) or work(self, limit))
    ed._review_in_steps()
    QTest.keyClicks(ed, "x")
    let_finish(chapter_editor, app)
    assert not ed._repeats_timer.isActive() and asked == []
    assert ed._review_timer.isActive()               # all of it, when the wait is over
    pause(ed, 3)
    ed._review_timer.stop()
    ed._review_in_steps()
    let_finish(chapter_editor, app)
    assert asked == [ed.toPlainText()]


def test_a_chapter_left_or_closed_by_the_window_between_the_steps(app, chapter_editor):
    """Qt deletes the editor when it next can: its timers go with it."""
    from PyQt6 import sip
    from PyQt6.QtCore import QEvent
    ed = chapter_editor.editor
    ed._review_in_steps()
    worker = ed._flag_worker
    chapter_editor.deleteLater()
    app.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)
    assert sip.isdeleted(ed)
    if worker is not None:
        worker.wait(5000)
    app.processEvents()


@pytest.mark.parametrize("when", ["typing", "pause", "review"])
def test_a_chapter_closed_at_any_moment_raises_nothing(app, chapter_editor, when, monkeypatch):
    """Nothing is left to run on an editor that is gone."""
    from PyQt6 import sip
    from PyQt6.QtTest import QTest
    raised = []
    monkeypatch.setattr(sys, "excepthook", lambda *a: raised.append(a))
    ed = chapter_editor.editor
    QTest.keyClicks(ed, "Tomm")
    if when != "typing":
        pause(ed, 1)
    if when == "review":
        ed._review_in_steps()
    for timer in (ed._update_timer, ed._review_timer, ed._repeats_timer):
        if timer.isActive():
            timer.setInterval(0)
    workers = [w for w in (ed._review_worker, ed._flag_worker) if w is not None]
    sip.delete(chapter_editor)
    for worker in workers:
        worker.wait(5000)
    QTest.qWait(30)
    assert raised == []


def test_what_is_typed_is_in_the_chapter_at_once(app, chapter_editor):
    """Nothing about the words waits for the look-over: a save straight after
    a key has the key in it."""
    from PyQt6.QtTest import QTest
    ed = chapter_editor.editor
    cursor = ed.textCursor()
    cursor.setPosition(0)
    ed.setTextCursor(cursor)
    QTest.keyClicks(ed, "Zqx")
    assert ed._update_timer.isActive()               # the look-over has not run
    chapter_editor.save_to_model()
    assert chapter_editor.chapter.content.startswith("Zqx")
    assert chapter_editor.chapter.word_count == len(ed.toPlainText().split())
