"""The chat's new changes, applied in the window (piece A.1 part 2).

``apply`` runs one action from ``src/ai/chat_reach.py`` against the open
project: it first keeps the writer's typing (the Prose Profile's fields and
the open chapter's Planner are written to the project before the chat
changes them, so nothing typed is lost: rule 15), makes the change, redraws
the screen that shows it, and puts an **Undo** link under the chat's
reply. Removing asks first: since 3 Dec in the chat, under the reply
(``chat_confirm``: Delete or Keep it), not in a pop-up; nothing is removed
until Delete is followed.

``run_chat`` answers a typed request; ``on_link`` follows ``reach:undo:N``.
"""

from __future__ import annotations

import html
from typing import Any, Callable, Dict, List, Optional

from src.ai import chat_reach as cr

SCHEME = "reach:"


def _say_kind(mw: Any, text: str) -> str:
    try:
        from src.models import project_kind as pk
        return pk.say(getattr(mw, "current_project", None), text)
    except Exception:
        return text


def _chat(mw: Any) -> Any:
    return getattr(mw, "chat_widget", None)


def _undos(mw: Any) -> List[Dict[str, Any]]:
    if not hasattr(mw, "_reach_undo"):
        mw._reach_undo = []
    return mw._reach_undo


def ask(mw: Any, words: str) -> Optional[bool]:
    """Whether to delete (rule 15): None means "asked in the chat" (3 Dec:
    under the reply, not in a pop-up; :func:`apply` holds the change until
    it is answered). No chat on screen (tests): no (False)."""
    from src.ui import chat_confirm
    return None if chat_confirm.can_ask(_chat(mw)) else False


def _do_held(mw: Any, ch: cr.Change) -> str:
    """The held delete, made once the writer says yes."""
    if getattr(mw, "current_project", None) is None:
        return "No project is open; nothing was changed."
    done = ch.do() if ch.do is not None else cr._nothing("")
    if done.changed:
        redraw(mw, done.changed)
    if done.undo is not None:
        _offer_undo(mw, done)
    return _say_kind(mw, done.note)


# ── The open chapter ─────────────────────────────────────────────────────

def _chapter_editor(mw: Any) -> Any:
    return getattr(getattr(mw, "manuscript_editor", None), "current_chapter_editor", None)


def _chapter_id(mw: Any) -> str:
    try:
        return mw._current_chapter_id() or ""
    except Exception:
        return ""


def _open_chapter(mw: Any) -> Any:
    ce = _chapter_editor(mw)
    if getattr(ce, "chapter", None) is not None:
        return ce.chapter
    cid = _chapter_id(mw)
    return cr._chapter(mw.current_project, cid) if cid else None


def planner_dict(chapter: Any) -> Dict[str, Any]:
    """The Planner's data for a chapter, as the chapter editor loads it."""
    pl = chapter.planning
    return {
        "outline": pl.outline or getattr(chapter, "plan", ""),
        "events": [{"id": e.id, "text": e.text, "description": e.description,
                    "completed": e.completed, "stage": e.stage,
                    "arc_position": e.arc_position, "order": e.order} for e in pl.events],
        "description": pl.description,
        "todos": [{"id": t.id, "text": t.text, "completed": t.completed,
                   "priority": t.priority} for t in pl.todos],
        "notes": [s.model_dump() for s in pl.notes] if isinstance(pl.notes, list) else pl.notes,
        "subplot_notes": [s.model_dump() for s in getattr(pl, "subplot_notes", []) or []],
        "characters_featured": pl.characters_featured,
        "locations": pl.locations,
        "pov_character": pl.pov_character,
        "timeline_position": pl.timeline_position,
        # A.15: the planner's own fields, so a redraw does not blank them
        "themes": list(getattr(pl, "themes", None) or []),
        "tone": getattr(pl, "tone", ""), "voice": getattr(pl, "voice", ""),
        "style": getattr(pl, "style", ""), "pacing": getattr(pl, "pacing", ""),
    }


# ── Keeping typing, redrawing ────────────────────────────────────────────

def keep_typing(mw: Any) -> None:
    """Before the chat changes anything: the open character page's typing
    is written to the character and the page let go (it is drawn again
    from the project afterwards, so a stale page never writes old words
    over the chat's change)."""
    from PyQt6 import sip
    cw = getattr(mw, "characters_widget", None)
    page = getattr(cw, "current_character_widget", None)
    if page is not None and not sip.isdeleted(page):
        try:
            page.save_to_model()
        except RuntimeError:
            pass
        cw.current_character_widget = None
    # A.1 (c): Story Planning's own fields (the main plot, the stages), as
    # saving takes them, so the chat changes the outline the writer sees.
    sp = getattr(mw, "story_planning_widget", None)
    project = getattr(mw, "current_project", None)
    if (sp is not None and project is not None
            and not (isinstance(sp, sip.simplewrapper) and sip.isdeleted(sp))):
        try:
            from src.ui import subproject_plot_ui; subproject_plot_ui.read_back(mw)   # J.6: only into the plot it shows
        except Exception as e:                    # keep what the project holds
            print(f"[chat reach] story typing: {e}")


def _keep_typing(mw: Any, kind: str) -> None:
    project = mw.current_project
    if kind == "prose":
        w = getattr(mw, "prose_profile_widget", None)
        from src.ui import project_screens
        if w is not None and project_screens.filled(mw, project_screens.PROSE):      # SP.12
            try:
                project.prose_profile = w.get_data()
            except Exception as e:
                print(f"[chat reach] prose typing: {e}")
    elif kind == "story":
        keep_typing(mw)
    elif kind == "plan":
        ce = _chapter_editor(mw)
        if ce is not None and getattr(ce, "chapter", None) is not None:
            try:
                ce.save_to_model()
            except Exception as e:
                print(f"[chat reach] plan typing: {e}")


def redraw(mw: Any, kind: str) -> None:
    project = mw.current_project
    try:
        if kind == "prose":
            w = getattr(mw, "prose_profile_widget", None)
            if w is not None:
                w.load_data(project.prose_profile)
        elif kind == "scene":
            sw = getattr(mw, "video_studio_widget", None)
            canvas = getattr(sw, "_canvas", None)
            if canvas is not None:
                canvas.refresh_all()
        elif kind == "plan":
            ce = _chapter_editor(mw)
            if ce is not None and getattr(ce, "chapter", None) is not None:
                ce.planner_widget.set_planning_data(planner_dict(ce.chapter))
                from src.ui import planner_outline
                planner_outline.load(ce)
        elif kind == "world":
            mw._refresh_project_widgets()
        elif kind == "story":                            # A.15: promises, tensions, themes
            from src.ui import subproject_plot_ui; subproject_plot_ui.show_open(mw)   # J.6
    except Exception as e:
        print(f"[chat reach] redraw {kind}: {e}")
    try:
        mw._on_content_changed()
    except Exception:
        pass


# ── Applying ─────────────────────────────────────────────────────────────

KIND_OF = {"update_prose_profile": "prose", "create_scene": "scene", "update_scene": "scene",
           "order_scenes": "scene", "update_chapter_plan": "plan", "delete_element": "world",
           "add_encyclopedia_entry": "world", "update_promise": "story",
           "update_tension": "story", "update_theme": "story"}


def plan_chapter(mw: Any, data: Dict[str, Any]) -> tuple:
    """(the chapter a plan change is for, words when the one named is not
    found): the open chapter, or since A.15 the one ``data`` names."""
    from src.ai import plan_changes
    return plan_changes.target(getattr(mw, "current_project", None), _open_chapter(mw), data or {})


def change_for(mw: Any, tag: str, data: Dict[str, Any]) -> cr.Change:
    project = mw.current_project
    cid = _chapter_id(mw)
    if tag == "update_prose_profile":
        return cr.update_prose_profile(project, data)
    if tag == "create_scene":
        return cr.create_scene(project, cid, data)
    if tag == "update_scene":
        return cr.update_scene(project, cid, data)
    if tag == "order_scenes":
        return cr.order_scenes(project, cid, data)
    if tag == "update_chapter_plan":
        chapter, missing = plan_chapter(mw, data)
        if missing:
            return cr._nothing(missing)
        return cr.update_chapter_plan(chapter, data)
    if tag in cr.STORY_TAGS:                               # A.15
        return cr.update_story_item(project, tag, data)
    if tag == "delete_element":
        return cr.delete_element(project, data)
    if tag == "add_encyclopedia_entry":                 # A.3: from web research
        return cr.add_encyclopedia_entry(project, data)
    return cr._nothing(f"I can't do {tag.replace('_', ' ')}.")


def apply(mw: Any, tag: str, data: Dict[str, Any]) -> str:
    """Make one change; returns the words for the chat (an Undo link
    follows the reply when it can be undone)."""
    if getattr(mw, "current_project", None) is None:
        return "No project is open; nothing was changed."
    _keep_typing(mw, KIND_OF.get(tag, ""))
    ch = change_for(mw, tag, data or {})
    if ch.ask:
        question = _say_kind(mw, ch.ask)
        answer = ask(mw, question)
        if answer is None:                       # asked in the chat (3 Dec)
            from src.ui import chat_confirm
            held = ch
            chat_confirm.offer(_chat(mw), "The chat wants to (Undo puts it back while the "
                               "project is open):", [question],
                               lambda: _do_held(mw, held),
                               lambda: _say_kind(mw, held.ask.rstrip("?") + ": no, kept."),
                               yes="Delete", no="Keep it")
            return _say_kind(mw, ch.ask.rstrip("?") + ": waiting for your answer under this reply.")
        if not answer:
            return _say_kind(mw, ch.ask.rstrip("?") + ": no, kept.")
        ch = ch.do() if ch.do is not None else cr._nothing("")
    if ch.changed:
        redraw(mw, ch.changed)
    if ch.undo is not None:
        _offer_undo(mw, ch)
    return _say_kind(mw, ch.note)


def _offer_undo(mw: Any, ch: cr.Change) -> None:
    undos = _undos(mw)
    undos.append({"undo": ch.undo, "changed": ch.changed, "done": False})
    i = len(undos) - 1
    chat = _chat(mw)
    if chat is None or not hasattr(chat, "chat_history"):
        return
    from PyQt6.QtCore import QTimer
    words = html.escape(_say_kind(mw, "Undo: " + ch.note.split(":")[0].lower()))

    def put():                                # after the reply it belongs to
        from PyQt6 import sip
        try:
            if isinstance(chat, sip.simplewrapper) and sip.isdeleted(chat):
                return
            chat.chat_history.append(f"<p><a href='{SCHEME}undo:{i}'>{words}</a></p>")
        except Exception as e:                # never let a slot raise (Qt aborts)
            print(f"[chat reach] undo link: {e}")
    QTimer.singleShot(0, put)


def undo(mw: Any, i: int) -> str:
    undos = _undos(mw)
    if not (0 <= i < len(undos)) or undos[i]["done"]:
        return "That has been undone already."
    u = undos[i]
    try:
        words = u["undo"]()
    except Exception as e:
        return f"That could not be undone: {e}"
    u["done"] = True
    redraw(mw, u["changed"])
    return _say_kind(mw, words)


# ── The chat ─────────────────────────────────────────────────────────────

def _say(mw: Any, text: str, message: str = "") -> None:
    chat = _chat(mw)
    if chat is not None:
        chat.add_message("Assistant", text)
    try:
        mw._record_chat_turn(message, text)
    except Exception:
        pass


def run_chat(mw: Any, intent: Dict[str, Any], message: str) -> bool:
    kind = intent.get("kind")
    if kind == "reach_list":
        _say(mw, _say_kind(mw, cr.what_i_can_change()), message)
        return True
    if kind == "reach_generate":
        _say(mw, cr.GENERATE_WORDS, message)
        return True
    if kind == "reach" and getattr(mw, "current_project", None) is not None:
        notes, _ = mw._apply_chat_actions(intent.get("actions") or [])
        from src.ai import change_review                # the same list as a reply's (2 Dec)
        _say(mw, change_review.review((), notes) or "Nothing was changed.", message)
        return True
    return False


def on_link(chat: Any, href: str) -> bool:
    if not href.startswith(SCHEME):
        return False
    mw = chat.window()
    try:
        _s, what, idx = href.split(":", 2)
        i = int(idx)
    except ValueError:
        return True
    if what == "undo":
        _say(mw, undo(mw, i))
    return True
