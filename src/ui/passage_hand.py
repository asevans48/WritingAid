"""A.42 (5 Dec): the passage in hand.

When a message is sent the chat reads the open chapter's selection and
cursor, finds the passage the writer means (``passage_ref.resolve``),
and then:

* **sure**: keeps it as *the passage in hand* for this chapter, marks it
  in the editor (an extra selection of its own, the page's ``info_tint``),
  and says first which passage it took ("Working on paragraph 4 of The
  Pier, “Mara counted…” (86 words)", the words a go-to link);
* **not sure**: asks under the message with up to three places (and
  **None of these**); the message goes on once one is picked;
* **not found** while the message was about a piece: says why, and the
  message goes on as it does today, about the whole chapter.

The passage in hand stays for the next messages ("shorter", "again")
until the writer says "done" (or "never mind"), names another passage,
selects something else and asks, or the chapter changes. It follows the
writer's typing (a ``QTextCursor`` over it, as a revision's highlight).

The model is given the passage with what comes just before and after it
(:func:`add_to`, a call line in ``_handle_chat_message``), printed first
(:func:`chapter_section`, the call line where the chapter is printed);
a chapter too long for the model is shortened elsewhere, never where the
passage is. Private terms are taken out of the passage's block.

Write mode is left as it was, but for one thing (the writer's answer of 5
Dec, question A.42 (a)): with words selected and **Replace selection**,
the model is shown the words it is replacing. The passage in hand is
never set or used in Write mode.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

from src.ai import passage_ref as pr

_LET_GO = re.compile(r"^\s*(?:ok(?:ay)?[,.]?\s*)?(?:done|that'?s (?:all|it|enough)|never ?mind|"
                     r"forget (?:it|that)|let it go|stop)\s*[.!]*\s*$", re.I)
#: Characters of the text before and after the passage kept for the model.
AROUND = {"small": 900, "mid": 1200, "large": 3000, "frontier": 3000}
_MARK_TOKEN = "info_tint"


@dataclass
class Hand:
    chapter_id: str
    editor: Any                        # the QTextEdit the passage is in
    cursor: Any                        # a QTextCursor over it (follows typing)
    label: str
    how: str

    def span(self) -> Optional[Tuple[int, int]]:
        """(start, end) in the editor's plain text now, or None if gone."""
        try:
            from src.ai.passage_critique import qt_to_py_index
            text = self.editor.toPlainText()
            a = qt_to_py_index(text, self.cursor.selectionStart())
            b = qt_to_py_index(text, self.cursor.selectionEnd())
        except RuntimeError:
            return None
        return (a, b) if b > a else None

    def ref(self) -> Optional[pr.Ref]:
        span = self.span()
        if span is None:
            return None
        ref = pr.at(self.editor.toPlainText(), span[0], span[1], self.how)
        ref.label = self.label
        return ref


# ── The open chapter ────────────────────────────────────────────────────

def _chapter_editor(mw: Any) -> Any:
    return getattr(getattr(mw, "manuscript_editor", None), "current_chapter_editor", None)


def _editor_of(ce: Any) -> Any:
    return getattr(ce, "editor", None) if ce is not None else None


def _pane(ce: Any) -> Any:
    """The AI draft's pane when a revision is open beside the main draft
    (A.30), else None."""
    rev = getattr(ce, "_revise_review", None) if ce is not None else None
    pane = getattr(rev, "pane", None) if rev is not None else None
    return pane if _alive(pane) else None


def _target(ce: Any) -> Any:
    """Where the writer means (A.44): the AI draft's pane when its words are
    selected, else the chapter's own editor."""
    pane = _pane(ce)
    try:
        if pane is not None and pane.textCursor().hasSelection():
            return pane
    except RuntimeError:
        pass
    return _editor_of(ce)


def _alive(obj: Any) -> bool:
    try:
        from PyQt6 import sip
        return obj is not None and not sip.isdeleted(obj)
    except Exception:                                      # noqa: BLE001
        return obj is not None


def current(mw: Any) -> Optional[Hand]:
    """The passage in hand for the chapter open now; one for another
    chapter, or whose text is gone, is let go."""
    hand: Optional[Hand] = getattr(mw, "_passage_hand", None)
    if hand is None:
        return None
    ce = _chapter_editor(mw)
    chapter = getattr(ce, "chapter", None)
    if (chapter is None or getattr(chapter, "id", None) != hand.chapter_id
            or not _alive(hand.editor) or hand.editor not in (_editor_of(ce), _pane(ce))
            or hand.span() is None):
        let_go(mw)
        return None
    return hand


def let_go(mw: Any) -> str:
    """Let the passage in hand go (its mark too); its label, or ""."""
    hand: Optional[Hand] = getattr(mw, "_passage_hand", None)
    mw._passage_hand = None
    if hand is None:
        return ""
    _paint(hand.editor, None)
    return hand.label


def hold(mw: Any, ce: Any, ref: pr.Ref, editor: Any = None) -> Optional[Hand]:
    """Make ``ref`` (in ``ce``'s text, or ``editor``'s: the AI draft's pane)
    the passage in hand, and mark it."""
    from PyQt6.QtGui import QTextCursor
    from src.ai.passage_critique import py_to_qt_index
    editor = editor if editor is not None else _editor_of(ce)
    chapter = getattr(ce, "chapter", None)
    if editor is None or chapter is None or not ref.found:
        return None
    old: Optional[Hand] = getattr(mw, "_passage_hand", None)
    if old is not None and old.editor is not editor and _alive(old.editor):
        _paint(old.editor, None)
    text = editor.toPlainText()
    c = QTextCursor(editor.document())
    c.setPosition(py_to_qt_index(text, ref.start))
    c.setPosition(py_to_qt_index(text, ref.end), QTextCursor.MoveMode.KeepAnchor)
    hand = Hand(chapter.id, editor, c, ref.label, ref.how if ref.how != "in_hand" else "place")
    mw._passage_hand = hand
    _paint(editor, c)
    return hand


# ── The mark ────────────────────────────────────────────────────────────

def _mine() -> int:
    from PyQt6.QtGui import QTextFormat
    return int(QTextFormat.Property.UserProperty) + 89      # tags our extra selection


def _paint(editor: Any, cursor: Any) -> None:
    """Our one extra selection over ``cursor`` (None: taken away); every
    other painter's selections are kept."""
    if not _alive(editor):
        return
    try:
        from PyQt6.QtWidgets import QTextEdit
        from src.ui import theme
        others = [s for s in editor.extraSelections() if not s.format.property(_mine())]
        mine = []
        if cursor is not None:
            sel = QTextEdit.ExtraSelection()
            sel.cursor = cursor
            sel.format.setBackground(theme.paper_qcolor(_MARK_TOKEN))
            sel.format.setProperty(_mine(), True)
            mine.append(sel)
        editor.setExtraSelections(others + mine)
    except RuntimeError:
        pass


def marked(editor: Any) -> Optional[Tuple[int, int]]:
    """Where the passage's mark is drawn on ``editor`` (Qt positions), or
    None. For tests and the harness."""
    try:
        for s in editor.extraSelections():
            if s.format.property(_mine()):
                return s.cursor.selectionStart(), s.cursor.selectionEnd()
    except RuntimeError:
        pass
    return None


def repaint(mw: Any) -> None:
    """Paint the mark again (after another painter replaced the list)."""
    hand = current(mw)
    if hand is not None:
        _paint(hand.editor, hand.cursor)


# ── At send ─────────────────────────────────────────────────────────────

def _chat(mw: Any) -> Any:
    return getattr(mw, "chat_widget", None)


def _say(mw: Any, words: str) -> None:
    chat = _chat(mw)
    if chat is not None:
        try:
            chat.add_message("Assistant", words)
        except RuntimeError:
            pass


def _selection(editor: Any, text: str) -> Optional[Tuple[int, int]]:
    from src.ai.passage_critique import qt_to_py_index
    c = editor.textCursor()
    if not c.hasSelection():
        return None
    return qt_to_py_index(text, c.selectionStart()), qt_to_py_index(text, c.selectionEnd())


def _cursor_at(editor: Any, text: str) -> int:
    from src.ai.passage_critique import qt_to_py_index
    return qt_to_py_index(text, editor.textCursor().position())


def announce(mw: Any, ref: pr.Ref, chapter: Any) -> str:
    """The line that says which passage was taken, with its go-to link."""
    from src.ai.text_links import make_link
    title = getattr(chapter, "title", "") or ""
    words = pr.reply_line(ref, title)
    link = make_link(getattr(chapter, "id", ""), ref.text[:300], "↗")
    return f"{words} {link}"


def at_send(mw: Any, message: str, mode: str) -> bool:
    """The call line at the top of ``_handle_chat_message``, before the
    routers. True when the message is answered here (let go, or a
    question asked) and must not go on."""
    try:
        return _at_send(mw, message, mode)
    except Exception as e:                                  # noqa: BLE001 never block the chat
        print(f"[passage] {e}")
        return False


def _at_send(mw: Any, message: str, mode: str) -> bool:
    if mode == "writer":
        return False
    from src.ui import beat_draft_ui                   # 6 Dec: a beat's answer is the beat's
    if beat_draft_ui.holds(mw, message):
        return False
    from src.ui import passage_talk_ui                 # A.59: a passage's talk takes its answers
    if passage_talk_ui.takes(mw, message):
        return True
    answered = getattr(mw, "_passage_answered", None)
    if answered is not None and answered == message:       # a place was just picked
        mw._passage_answered = None
        return False
    ce = _chapter_editor(mw)
    editor = _target(ce)
    chapter = getattr(ce, "chapter", None)
    if editor is None or chapter is None:
        return False
    job = getattr(mw, "_passage_job", None)
    if job is not None and getattr(job, "running", False):
        return False                       # A.44: work on it is running ("stop" stops that)
    hand = current(mw)
    if _LET_GO.match(message or ""):
        if hand is None:
            return False
        label = let_go(mw)
        _say(mw, f"Done with {label}.")
        return True
    if hand is not None and hand.editor is not editor and \
            _selection(editor, editor.toPlainText()) is None:
        editor = hand.editor                                  # the passage in hand's own text
    text = editor.toPlainText()
    sel = _selection(editor, text)
    in_hand = hand.ref() if hand is not None else None
    from src.ui import draft_choice                   # A.61: "Revise it" was chosen
    revising = sel is not None and draft_choice.revising(mw, draft_choice.active_chat(mw))
    if not revising and not pr.about_a_piece(message, selection=sel is not None,
                                             in_hand=in_hand is not None):
        return False
    project = getattr(ce, "project", None) or getattr(mw, "current_project", None)
    ref = pr.resolve(message, text, selection=sel, cursor=_cursor_at(editor, text),
                     in_hand=in_hand, project=project, chapter=chapter)
    if not ref.found and not ref.choices:
        if ref.why:
            _say(mw, f"I could not tell which passage you mean ({ref.why}), so I am "
                     "answering about the whole text.")
        return False
    if not ref.sure:
        if not _ask_the_model(mw, ce, ref, message, mode, editor, text, project):
            _ask(mw, ce, ref, message, mode, editor)
        return True
    if ref.how == "in_hand" and hand is not None:
        return False                                          # said when it was taken
    if draft_choice.revising(mw, draft_choice.active_chat(mw)):
        mw._draft_revise_message = message                    # A.61: taken now, to revise
    hold(mw, ce, ref, editor)
    _say(mw, announce(mw, ref, chapter))
    return False


def _chat_llm(mw: Any) -> Any:
    """The chat's own model (rule 2: the General task's), or None."""
    try:
        from src.ai import task_model
        return task_model.for_task("general")
    except Exception as e:                                  # noqa: BLE001
        print(f"[passage] chat model: {e}")
        return None


def _background(mw: Any, fn, done) -> None:
    from src.ui.draft_worker import run
    run(mw, fn, done)


def _ask_the_model(mw: Any, ce: Any, ref: pr.Ref, message: str, mode: str, editor: Any,
                   text: str, project: Any) -> bool:
    """A.47: for a description the rules are not sure of, the chat's model
    is asked which paragraph is meant, off the main thread; the places are
    then asked with its pick first. False when no model is set (asked at
    once, as before)."""
    from src.ai import passage_pick as pp
    if not pp.wanted(ref):
        return False
    llm = _chat_llm(mw)
    if llm is None:
        return False
    chapter = getattr(ce, "chapter", None)
    token = object()
    mw._passage_looking = token
    _say(mw, "Looking for it…")

    def landed(picked: Any) -> None:
        if getattr(mw, "_passage_looking", None) is not token:
            return                                       # a newer message asked since
        mw._passage_looking = None
        live = _chapter_editor(mw)
        if live is not ce or getattr(live, "chapter", None) is not chapter:
            _say(mw, "That chapter is no longer open; nothing was taken.")
            return
        ed = editor if editor is not None and _alive(editor) else _editor_of(ce)
        if ed is None:
            return
        if ed.toPlainText() != text:                     # typed meanwhile: the rules' places
            _ask(mw, ce, ref, message, mode, editor)
            return
        ordered, model_s = pp.first(ref, picked if isinstance(picked, pr.Ref) else None)
        _ask(mw, ce, ordered, message, mode, editor, model_first=model_s)
    _background(mw, lambda: pp.ask(llm, text, message, project), landed)
    return True


def _ask(mw: Any, ce: Any, ref: pr.Ref, message: str, mode: str, editor: Any = None,
         model_first: bool = False) -> None:
    """The places to choose from, under the writer's message (A.47: the
    first marked as the model's pick when it is)."""
    from src.ai import passage_pick as pp
    from src.ui import chat_confirm
    chat = _chat(mw)
    if chat is None:
        return
    chapter = getattr(ce, "chapter", None)

    def pick(choice: Optional[pr.Ref]):
        def go():
            if choice is not None:
                live = _chapter_editor(mw)
                if live is not ce or getattr(live, "chapter", None) is not chapter:
                    return "That chapter is no longer open; nothing was taken."
                ed = editor if editor is not None and _alive(editor) else _editor_of(ce)
                text = ed.toPlainText()
                if text[choice.start:choice.end] != choice.text:
                    return "That passage has changed since; ask again."
                hold(mw, ce, choice, ed)
                _say(mw, announce(mw, choice, chapter))
            mw._passage_answered = message
            mw._handle_chat_message(message, mode)
            return ""
        return go

    options = [(pp.option(c.label, c.first_words(6), model_first and i == 0), pick(c))
               for i, c in enumerate(ref.choices[:pr.CHOICES])]
    if ref.how != "quote" or len(ref.choices) < 2:
        options.append(("None of these", pick(None)))
    lead = f"Which passage do you mean? ({ref.why})" if ref.why else "Which passage do you mean?"
    chat_confirm.choices(chat, lead, options)


# ── What the model is given ─────────────────────────────────────────────

def add_to(mw: Any, context: Dict[str, Any], mode: str, insert_mode: str = "") -> None:
    """The call line after the context is built: the passage in hand (not
    in Write mode), or in Write mode the selected words it replaces."""
    try:
        ce = _chapter_editor(mw)
        editor = _editor_of(ce)
        if editor is None:
            return
        project = getattr(ce, "project", None) or getattr(mw, "current_project", None)
        from src.ai import privacy
        private = privacy.terms(project)

        def clean(s: str) -> str:
            return privacy.redact(s, private) if private else s
        if mode == "writer":
            if insert_mode == "replace_selection":
                c = editor.textCursor()
                if c.hasSelection():
                    words = c.selectedText().replace(" ", "\n").replace(" ", "\n")
                    if words.strip():
                        context["replacing_text"] = clean(words)
            return
        hand = current(mw)
        ref = hand.ref() if hand is not None else None
        text = (hand.editor if ref is not None else editor).toPlainText()
        chapter = getattr(ce, "chapter", None)
        if ref is None:
            _remember(project, chapter, text, None)
            return
        most = max(AROUND.values())
        context["passage"] = {
            "label": ref.label, "text": clean(ref.text),
            "before": clean(text[max(0, ref.start - most):ref.start]),
            "after": clean(text[ref.end:ref.end + most]),
            "start": ref.start, "end": ref.end,
        }
        _remember(project, chapter, text, context["passage"])
    except Exception as e:                                  # noqa: BLE001
        print(f"[passage] context: {e}")


def _remember(project: Any, chapter: Any, text: str, passage: Optional[Dict[str, Any]]) -> None:
    """A.45: what the model's passage tools may read for this message."""
    try:
        from src.ai import passage_tools
        passage_tools.remember(project, chapter, text, passage)
    except Exception as e:                                  # noqa: BLE001
        print(f"[passage] tools: {e}")


def passage_block(passage: Dict[str, Any], tier: str = "mid") -> str:
    """The prompt's block for the passage in hand."""
    n = AROUND.get(tier, AROUND["mid"])
    before = (passage.get("before") or "")[-n:]
    after = (passage.get("after") or "")[:n]
    parts = [f"=== THE PASSAGE IN HAND: {passage.get('label') or 'the passage'} ===",
             "The writer's message is about this passage of the open chapter. Answer about "
             "it; quote it word for word when you quote it; never change the text before "
             "or after it."]
    if before.strip():
        parts += ["--- just before it (not to be changed) ---", before.strip()]
    parts += ["--- the passage ---", (passage.get("text") or "").strip()]
    if after.strip():
        parts += ["--- just after it (not to be changed) ---", after.strip()]
    return "\n".join(parts)


def chapter_section(context: Dict[str, Any], content: str, most: int,
                    tier: str = "mid") -> List[str]:
    """What is printed for the chapter: as before when nothing is in
    hand; with a passage in hand, its block first and a chapter too long
    for the model shortened away from the passage."""
    out: List[str] = []
    passage = context.get("passage") if isinstance(context, dict) else None
    replacing = context.get("replacing_text") if isinstance(context, dict) else None
    if passage:
        out.append("\n" + passage_block(passage, tier))
    if len(content) <= most:
        out.append(f"\n=== CURRENT CHAPTER CONTENT ===\n{content}")
    elif passage and passage.get("end", 0) > most // 2:
        out.append(_around(content, passage, most))
    else:
        half = most // 2
        out.append(
            f"\n=== CURRENT CHAPTER CONTENT (abridged — chapter is very long) ==="
            f"\n{content[:half]}"
            f"\n\n…[middle of chapter omitted for length]…\n\n"
            f"{content[-half:]}")
    if replacing:
        out.append("\n=== THE TEXT YOU ARE REPLACING (the writer selected it; your prose "
                   f"takes its place) ===\n{replacing}")
    return out


def _around(content: str, passage: Dict[str, Any], most: int) -> str:
    """The chapter shortened to ``most`` characters around the passage:
    its opening, then the stretch that holds the passage."""
    a, b = int(passage.get("start", 0)), int(passage.get("end", 0))
    head = most // 4
    room = most - head
    mid = (a + b) // 2
    lo = max(head, mid - room // 2)
    hi = min(len(content), lo + room)
    lo = max(head, hi - room)
    if a < lo:                                      # a passage longer than the room
        lo, hi = a, min(len(content), a + room)
    parts = [f"\n=== CURRENT CHAPTER CONTENT (abridged — chapter is very long; the part "
             f"around the passage in hand is kept) ===", content[:head]]
    if lo > head:
        parts.append("\n…[part of the chapter omitted for length]…\n")
    parts.append(content[lo:hi])
    if hi < len(content):
        parts.append("\n…[rest of the chapter omitted for length]…")
    return "\n".join(parts)
