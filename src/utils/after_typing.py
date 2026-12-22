"""What the editor does when typing stops, done once (SP.4).

Typing a key was never slow; the pause came just after. The same chapter was
looked over again and again: a sentence was looked for from one end of the
chapter to the other, readability was counted again for text already counted,
and a writer who stopped in the middle of a word had the paragraph checked
every second and a half for as long as the cursor stayed there.

Nothing here changes what is marked, what a model is sent, or when:

* ``sentence_at`` and ``sentences_with`` give what ``src/utils/overuse.py``
  gave before, looking near the place first;
* ``Kept`` remembers one answer for as long as everything it was made from is
  the same;
* ``text_changed``, ``cursor_moved`` and ``settle`` are the editor's own three
  steps after a key, and ``review`` the look a model has at what they found
  (``src/ui/enhanced_text_editor.py`` calls them).

No Qt is imported: the editor and its highlighter are handed in.
"""

from __future__ import annotations

import copy
import re
from typing import Any, Callable, List, Tuple

# ── A sentence, looked for near its place first ───────────────────────

_ENDS = (". ", "\n", "? ", "! ")
NEAR = 400                      # characters to look through first; four times that next


def sentence_bounds(text: str, pos: int) -> Tuple[int, int]:
    """Where the sentence around ``pos`` starts and ends."""
    start, wide = -1, NEAR
    while start < 0:
        low = max(0, pos - wide)
        start = max(text.rfind(mark, low, pos) for mark in _ENDS)
        if low == 0:
            break
        wide *= 4
    end, wide = -1, NEAR
    while end < 0:
        high = min(len(text), pos + wide)
        # A mark of two letters cut by ``high`` starts after any found here.
        found = [i for i in (text.find(mark, pos, high) for mark in _ENDS) if i >= 0]
        if found:
            end = min(found)
        if high == len(text):
            break
        wide *= 4
    return (0 if start < 0 else start + 1), (end + 1 if end >= 0 else len(text))


def sentence_at(text: str, pos: int, limit: int = 180) -> str:
    """The sentence around ``pos`` (clipped)."""
    start, end = sentence_bounds(text, pos)
    sentence = " ".join(text[start:end].split())
    return sentence if len(sentence) <= limit else sentence[:limit - 1] + "…"


_LETTERS = frozenset("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz")
# Letters ``re.I`` takes for a plain one though ``lower()`` does not give it
# (and the Kelvin sign, which it counts among A to Z).
_ODD_LETTERS = re.compile("[\u0130\u0131\u017f\u212a]")


class Places:
    """Where words are in one text. The text is put in lower case once, and
    a word's places are looked for only until enough sentences are found."""

    def __init__(self, text: str) -> None:
        self.text = text
        self.lower = text.lower()
        self.plain = len(self.lower) == len(text) and not _ODD_LETTERS.search(text)

    def of(self, word: str):
        """Each place ``word`` stands by itself, in order."""
        if not (word and word.isascii() and self.plain):
            for m in re.finditer(rf"(?<![A-Za-z']){re.escape(word)}(?![A-Za-z])", self.text, re.I):
                yield m.start()
            return
        text, low, size, at = self.text, word.lower(), len(word), 0
        while True:
            at = self.lower.find(low, at)
            if at < 0:
                return
            end = at + size
            if ((at and (text[at - 1] in _LETTERS or text[at - 1] == "'"))
                    or (end < len(text) and text[end] in _LETTERS)):
                at += 1
                continue
            yield at
            at = end


def sentences_with(places: Places, word: str, limit: int = 3) -> List[str]:
    """The first ``limit`` different sentences ``word`` is in."""
    out: List[str] = []
    for at in places.of(word):
        sentence = sentence_at(places.text, at)
        if sentence not in out:
            out.append(sentence)
        if len(out) >= limit:
            break
    return out


# ── One answer, kept while nothing it was made from changes ───────────

class Kept:
    """The last answer and what it was made from. Whoever asks gets a copy."""

    def __init__(self) -> None:
        self._made_from: Any = None
        self._answer: Any = None

    def get(self, made_from: Any, work: Callable[[], Any]) -> Any:
        if self._made_from is None or self._made_from != made_from:
            self._answer = work()
            self._made_from = made_from
        return copy.deepcopy(self._answer)


# ── The editor's steps after a key ────────────────────────────────────

PAUSE_MS = 1500                 # as it has always been


def _word_at(cursor: Any) -> Any:
    """(paragraph, place) when the cursor is just after a letter, else None."""
    block, at = cursor.block(), cursor.positionInBlock()
    if at > 0 and block.text()[at - 1:at].isalpha():
        return block.blockNumber(), at
    return None


def text_changed(editor: Any) -> None:
    """Qt says the text changed. It says so too when only a mark was drawn;
    that starts the wait for a pause only when it finds the cursor on a word
    not waited for yet (``settle`` sees to its own)."""
    hl = editor.writing_highlighter
    edited, hl.edited = hl.edited, False
    # The word at the cursor is still being typed: don't underline it
    # until the writer moves on (space, punctuation, click away).
    word, before = _word_at(editor.textCursor()), hl._typing
    if word is not None:
        hl.set_typing_position(*word)
    else:
        hl.set_typing_position(None)
    editor._mark_drawn = True
    if edited or (not editor._settling and word is not None and word != before):
        # A long wait (1.5 s) so rapid typing never meets the look-over.
        editor._update_timer.start(PAUSE_MS)


def cursor_moved(editor: Any) -> None:
    """The cursor is somewhere else: by a key typed (the word goes on), or
    without typing (the pending word is finished)."""
    hl = editor.writing_highlighter
    if hl._typing is None:
        return
    cursor = editor.textCursor()
    block = cursor.block()
    here = (block.blockNumber(), cursor.positionInBlock())
    if here == hl._typing:
        return
    if hl.edited and hl._typing[0] == here[0]:
        # A key in the same paragraph. The paragraph was drawn for the place
        # before it; once more, for this one, is enough (it was twice).
        hl._typing = _word_at(cursor)
        hl.rehighlightBlock(block)
        return
    hl.set_typing_position(None)
    if block.isValid():
        hl.rehighlightBlock(block)


def settle(editor: Any) -> None:
    """Typing paused: finish the pending word, refresh statistics, and
    (REALTIME grammar) check edited paragraphs with LanguageTool.

    Drawing a mark makes Qt say the text changed, and each time that started
    the wait again, for as long as the cursor stood after a letter. One more
    look is wanted, for the marks that go by the new figures; no third."""
    hl = editor.writing_highlighter
    pending, phase = hl._typing, hl.phase
    editor._settling, editor._mark_drawn = True, False
    try:
        if pending is not None:
            hl.set_typing_position(None)
            block = editor.document().findBlockByNumber(pending[0])
            if block.isValid():
                hl.rehighlightBlock(block)
        counted = _count_again(editor)
        editor._update_phase()
    finally:
        editor._settling = False
    if editor._mark_drawn and (counted or hl.phase != phase):
        editor._update_timer.start(PAUSE_MS)
    elif pending is not None:
        _look_again_at_the_phase(editor)


def _count_again(editor: Any) -> bool:
    """The chapter's figures, only if its text really changed."""
    from src.utils.editor_flags import CheckMode
    hl = editor.writing_highlighter
    text = editor.toPlainText()
    now = hash(text)
    if now == editor._last_text_hash:
        return False
    editor._last_text_hash = now
    editor.first_check.finish()            # by the figures it was opened with (SP.5)
    editor.overuse_detector.update_cache(text)
    hl.update_full_text(text)
    if hl.get_grammar_mode() == CheckMode.REALTIME:
        hl.request_grammar_check()
    # Overuse counts span the whole document — redraw in realtime.
    if hl.get_overuse_mode() == CheckMode.REALTIME:
        hl.rehighlight()
    editor._review_timer.start()
    return True


def review(editor: Any) -> None:
    """The text has settled: the flags near the writer are sent to be judged,
    and, in a step of its own, the light repeats. Each lets Python clear up
    first (so a worker never frees a Qt object), and that is most of the
    wait: one after the other they were one pause, now a key can come
    between them."""
    try:
        editor._start_flag_review()
    except Exception as e:
        print(f"[flags] {e}")
    editor._reviewed_text = hash(editor.toPlainText())
    editor._repeats_timer.start(0)


def review_repeats(editor: Any) -> None:
    """The second step. Words typed since the first: the whole review is
    asked for again, not finished on a text that is gone."""
    if hash(editor.toPlainText()) != editor._reviewed_text:
        editor._review_timer.start()
        return
    editor._start_repetition_review(flags=False)
    check = getattr(editor, "first_check", None)
    if check is not None and not check.active:
        check._keep()                                # SP.14: kept, if every paragraph is current


def _look_again_at_the_phase(editor: Any) -> None:
    """"Automatic" goes back to revising when a writer who was adding words
    has been still, in the middle of a word, for three minutes. That was
    noticed because the editor never stopped looking; now it looks when the
    oldest of its counts of words is old enough to be let go."""
    if (editor.phase_setting != "auto" or editor._update_timer.isActive()
            or editor.writing_highlighter.phase != "drafting"):
        return
    import time
    samples = editor.__dict__.get("_phase_samples") or []
    if samples:
        left = samples[0][0] + editor.PHASE_WINDOW_S - time.monotonic()
        editor._update_timer.start(max(PAUSE_MS, int(left * 1000) + 50))
