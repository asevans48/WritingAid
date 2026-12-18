"""Every change a chat reply makes can be undone, and the large ones are
asked first (piece A.5, 3 Dec).

The writer's decision (checklist A.5 (a)): "Undo for every change; a
question first only for delete, merge, an overwrite of more than one
field, and any change after a web page was read."

Before A.5 a reply's ``<create_*>``, ``<merge_elements>``,
``<enrich_element>``, ``update_element``, ``update_story_outline``,
``update_plot_event``, ``delete_plot_event`` and ``update_subplot`` were
made at once, with no Undo, and a merge deleted its source.

:func:`apply` is the chat's one call line in place of the two that made
them. It:

1. reads each block's JSON forgivingly (``tool_registry.loads``); a block
   that still cannot be read is not run and is listed under "Not
   changed" (before, it was only printed to the console while the reply
   said it had been added);
2. asks once, listing the changes that need it (:func:`needs_asking`):
   since 3 Dec in the chat, under the reply (``chat_confirm``), not in a
   pop-up. They are held until "Make the changes" is followed, then made
   with their own Undo; "Leave them", or no answer, changes nothing;
3. keeps a copy of the characters, the world, the plot and the chapter
   list, makes the changes as before, and offers one **Undo** under the
   reply that puts all of them back (the chat's other actions keep their
   own Undo, A.1).
"""

from __future__ import annotations

import copy
import json
import re
from typing import Any, Dict, List, Optional, Tuple

BLOCK = re.compile(r"<(?P<tag>create_\w+|merge_elements|enrich_element)>\s*(?P<body>.*?)\s*"
                   r"</(?P=tag)>", re.S | re.I)
#: Actions applied by the main window itself (no Undo of their own before A.5).
CORE = {"update_story_outline", "update_plot_event", "delete_plot_event", "update_subplot",
        "update_element", "regenerate_chapter_outline"}
NOT_CHANGES = {"run_critique", "prose_profile"}          # they read; they change nothing
#: A.9: a tag written without its ">" before the JSON (Gemma 4 26B, once in
#: fifteen): ``<create_character{...}</create_character>``.
_UNCLOSED = re.compile(r"<(create_\w+|merge_elements|enrich_element)\s*(?=\{)", re.I)


def mend(text: str) -> str:
    """The reply with each such tag's ">" put back."""
    return _UNCLOSED.sub(lambda m: f"<{m.group(1)}>", text or "")


def _n(d: Any) -> int:
    return len(d) if isinstance(d, dict) else 0


def _block_words(tag: str, data: Dict[str, Any]) -> str:
    kind = tag[len("create_"):].replace("_", " ") if tag.startswith("create_") else ""
    name = data.get("name") or data.get("title") or data.get("target_name") or ""
    if tag == "merge_elements":
        return (f"merge {data.get('element_type', 'element')} “{data.get('source_name', '?')}” "
                f"into “{data.get('target_name', '?')}” (the first is removed)")
    if tag == "enrich_element":
        n = len([k for k in data if k not in ("name", "element_type", "type")])
        return f"fill in {n} details of “{name}”"
    return f"add the {kind} “{name}”" if name else f"add a {kind}"


def _action_words(tag: str, data: Dict[str, Any], overwrite_count: int = 0) -> str:
    if tag == "delete_plot_event":
        return f"delete the plot event “{data.get('title', '?')}”"
    if tag == "regenerate_chapter_outline":
        return "rebuild the open chapter's outline (the old one is replaced)"
    if tag == "update_element":
        n = _n(data.get("set")) + (1 if data.get("rename") else 0)
        return f"change {n} detail{'s' if n != 1 else ''} of “{data.get('name', '?')}”"
    if tag == "update_story_outline":
        return f"change {len(data)} parts of the story outline"
    if tag in ("update_plot_event", "update_subplot"):
        what = "plot event" if tag == "update_plot_event" else "subplot"
        return f"change {_n(data.get('updates'))} details of the {what} “{data.get('title', '?')}”"
    if tag == "update_chapter_plan":                                       # A.15
        where = f" of chapter {data['chapter']}" if data.get("chapter") not in (None, "") else ""
        return f"write over {overwrite_count} things in the plan{where}".replace(
            "over 1 things", "over 1 thing") if overwrite_count else f"change the plan{where}"
    if tag in ("update_promise", "update_tension", "update_theme"):
        return (f"change {overwrite_count or 1} detail{'s' if overwrite_count != 1 else ''} of the "
                f"{tag[len('update_'):]} “{data.get('title', '?')}”")
    return tag.replace("_", " ")


def _overwrites(mw: Any, tag: str, data: Dict[str, Any]) -> int:
    """A.15: what a plan, promise, tension or theme change writes over."""
    if mw is None:
        return 0
    try:
        from src.ai import plan_changes
        if tag == "update_chapter_plan":
            from src.ui import chat_reach_ui
            chapter, _missing = chat_reach_ui.plan_chapter(mw, data)
            return plan_changes.overwrites(getattr(chapter, "planning", None), data)
        if tag in ("update_promise", "update_tension", "update_theme"):
            return plan_changes.story_overwrites(getattr(mw, "current_project", None), tag, data)
    except Exception as e:
        print(f"[reply changes] overwrites: {e}")
    return 0


def needs_asking(blocks: List[Tuple[str, Dict[str, Any]]],
                 actions: List[Tuple[str, Dict[str, Any]]], web: bool, mw: Any = None
                 ) -> Tuple[List[int], List[int], List[str]]:
    """(blocks to ask about, actions to ask about, the words for each)."""
    ask_b: List[int] = []
    ask_a: List[int] = []
    words: List[str] = []
    for i, (tag, data) in enumerate(blocks):
        big = tag == "merge_elements" or (
            tag == "enrich_element"
            and len([k for k in data if k not in ("name", "element_type", "type")]) >= 2)
        if web or big:
            ask_b.append(i)
            words.append(_block_words(tag, data))
    for i, (tag, data) in enumerate(actions):
        if tag in NOT_CHANGES or tag == "delete_element":      # delete_element asks itself
            continue
        over = _overwrites(mw, tag, data)                 # A.15: plan, promise, tension, theme
        big = (over >= 2
               or tag in ("delete_plot_event", "regenerate_chapter_outline")
               or (tag == "update_element"
                   and _n(data.get("set")) + (1 if data.get("rename") else 0) >= 2)
               or (tag == "update_story_outline" and len(data) >= 2)
               or (tag in ("update_plot_event", "update_subplot") and _n(data.get("updates")) >= 2))
        if web or big:
            ask_a.append(i)
            words.append(_action_words(tag, data, over))
    return ask_b, ask_a, words


def ask(mw: Any, words: List[str], web: bool) -> Optional[bool]:
    """Whether to make them: None means "asked in the chat" (3 Dec: the
    question goes under the reply, not in a pop-up; :func:`apply` holds
    the changes until it is answered). Never asked without a chat on
    screen (tests): then nothing big is made (False)."""
    from src.ui import chat_confirm
    return None if chat_confirm.can_ask(getattr(mw, "chat_widget", None)) else False


def _lead(web: bool) -> str:
    return (("The chat read a web page, so it asks before changing anything. " if web else "")
            + "The chat wants to (Undo under the result puts it back while the project is open):")


def _make_held(mw: Any, texts: List[str], actions: List[Tuple[str, Dict[str, Any]]],
               scope: Any = None) -> str:
    """The held changes, made once the writer says yes: as the reply would
    have made them, with their own Undo."""
    project = getattr(mw, "current_project", None)
    if project is None:
        return "No project is open; nothing was changed."
    try:
        from src.ui import chat_reach_ui
        chat_reach_ui.keep_typing(mw)
    except Exception as e:
        print(f"[reply changes] typing: {e}")
    from src.ui import subproject_plot_ui as spu          # J.6: into the plot it was asked for
    scope = spu.UNSET if scope is None else scope
    text, actions, way = spu.sort_out(mw, scope, "\n".join(texts), actions)
    with spu.landing(mw, scope, way):
        snap = _snapshot(project)
        _shown, created = mw._parse_and_create_elements(text) if text else ("", [])
        notes, deferred = mw._apply_chat_actions(actions) if actions else ([], [])
    if created or any(tag in CORE for tag, _d in actions):
        try:
            from src.ai.chat_reach import Change
            from src.ui import chat_reach_ui
            chat_reach_ui._offer_undo(mw, Change(note="These changes",
                                                 undo=lambda: _restore(mw, project, snap),
                                                 changed="world"))
        except Exception as e:
            print(f"[reply changes] no Undo offered: {e}")
    if created:
        try:
            mw._refresh_project_widgets()
        except Exception as e:
            print(f"[reply changes] redraw: {e}")
    for intent in deferred:
        try:
            mw._run_chat_intent(intent, "")
        except Exception as e:
            print(f"[reply changes] {intent}: {e}")
    from src.ai import change_review
    return change_review.under("Done.", created, list(notes))


def _read_blocks(text: str) -> Tuple[str, List[Tuple[str, Dict[str, Any], str]], List[str]]:
    """(text with every readable block's JSON tidied and unreadable ones
    taken out, the blocks, the words for those not read)."""
    from src.ai.tool_registry import loads
    blocks: List[Tuple[str, Dict[str, Any], str]] = []
    failed: List[str] = []
    out = text or ""
    for m in list(BLOCK.finditer(text or "")):
        tag = m.group("tag").lower()
        data = loads(m.group("body"))
        if data is None:
            out = out.replace(m.group(0), "", 1)
            what = tag.replace("create_", "").replace("_", " ")
            failed.append(f"A <{tag}> block could not be read, so the {what} was not added. "
                          "Nothing was changed.")
            continue
        tidy = f"<{tag}>{json.dumps(data, ensure_ascii=False)}</{tag}>"
        out = out.replace(m.group(0), tidy, 1)
        blocks.append((tag, data, tidy))
    return out, blocks, failed


def _snapshot(project: Any) -> Dict[str, Any]:
    snap = {"characters": copy.deepcopy(project.characters),
            "worldbuilding": copy.deepcopy(project.worldbuilding),
            "story_planning": copy.deepcopy(project.story_planning)}
    from src.ui import subproject_plot_ui; snap["plot_scope"] = subproject_plot_ui.holder_of(project)   # J.6
    try:
        snap["chapters"] = list(project.manuscript.chapters)
    except Exception:
        pass
    return snap


def _restore(mw: Any, project: Any, snap: Dict[str, Any]) -> str:
    project.characters = snap["characters"]
    project.worldbuilding = snap["worldbuilding"]
    try:                                         # J.6: back into the plot it was taken from
        from src.ui import subproject_plot_ui as spu
        spu.put_back(mw, snap.get("plot_scope", spu.UNSET), snap["story_planning"])
    except Exception as e:
        print(f"[reply changes] plot not redrawn: {e}")
    chapters = snap.get("chapters")
    if chapters is not None and list(project.manuscript.chapters) != chapters:
        project.manuscript.chapters = list(chapters)
        me = getattr(mw, "manuscript_editor", None)
        if me is not None:
            try:
                me.load_manuscript(project.manuscript)
            except Exception as e:
                print(f"[reply changes] chapters not redrawn: {e}")
    return "The reply's changes are undone."


def apply(mw: Any, text: str, actions: List[Tuple[str, Dict[str, Any]]]
          ) -> Tuple[str, List[Tuple[str, str]], List[str], List[Dict[str, Any]]]:
    """(the reply to show, the elements made, the actions' words, the
    long-running actions to start), as the two calls it replaces gave."""
    project = getattr(mw, "current_project", None)
    worker = getattr(mw, "_chat_worker", None)
    web = bool(getattr(worker, "read_web", False))
    text = mend(text)
    from src.ui import subproject_plot_ui as spu          # J.6: asked in a subproject now gone?
    scope = spu.asked(worker)
    text, actions, way = spu.sort_out(mw, scope, text, list(actions or []))
    from src.ui import plan_told_ui; text = plan_told_ui.hold_chapter_json(mw, text)   # A.37
    from src.ui import revise_tools_ui; text, revised = revise_tools_ui.take(mw, text)   # A.35: the revision's tags, asked first
    text, blocks, failed = _read_blocks(text)
    ask_b, ask_a, words = needs_asking([(t, d) for t, d, _r in blocks], list(actions or []), web,
                                       mw)
    declined: List[str] = []
    answer = ask(mw, words, web) if words else True
    if words and answer is not True:
        held_texts = [blocks[i][2] for i in ask_b]
        held_actions = [a for j, a in enumerate(actions or []) if j in set(ask_a)]
        for i in sorted(ask_b, reverse=True):
            text = text.replace(blocks[i][2], "", 1)
        actions = [a for j, a in enumerate(actions or []) if j not in set(ask_a)]
        if answer is False:
            declined = [f"{w[0].upper()}{w[1:]}: you said no, so it was not done." for w in words]
        else:                                    # asked in the chat: made on "Make the changes"
            from src.ui import chat_confirm
            chat_confirm.offer(mw.chat_widget, _lead(web), words,
                               lambda: _make_held(mw, held_texts, held_actions, scope),
                               lambda: "Left as it was: " + "; ".join(words) + ".")
            declined = [f"{w[0].upper()}{w[1:]}: waiting for your answer under this reply."
                        for w in words]
    with spu.landing(mw, scope, way):                     # J.6: into the plot it was asked for
        snap = _snapshot(project) if project is not None else None
        shown, created = mw._parse_and_create_elements(text)
        notes, deferred = mw._apply_chat_actions(actions)
    changed = bool(created) or any(tag in CORE for tag, _d in (actions or []))
    if changed and snap is not None:
        try:
            from src.ai.chat_reach import Change
            from src.ui import chat_reach_ui
            chat_reach_ui._offer_undo(mw, Change(note="All of this reply's changes",
                                                 undo=lambda: _restore(mw, project, snap),
                                                 changed="world"))
        except Exception as e:
            print(f"[reply changes] no Undo offered: {e}")
    return shown, created, list(notes) + failed + declined + revised, deferred
