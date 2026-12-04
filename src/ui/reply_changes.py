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
2. asks once, listing the changes that need it (:func:`needs_asking`);
   Cancel is the default; those the writer declines are not made and are
   listed under "Not changed";
3. keeps a copy of the characters, the world, the plot and the chapter
   list, makes the changes as before, and offers one **Undo** under the
   reply that puts all of them back (the chat's other actions keep their
   own Undo, A.1).
"""

from __future__ import annotations

import copy
import json
import re
from typing import Any, Dict, List, Tuple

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


def _action_words(tag: str, data: Dict[str, Any]) -> str:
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
    return tag.replace("_", " ")


def needs_asking(blocks: List[Tuple[str, Dict[str, Any]]],
                 actions: List[Tuple[str, Dict[str, Any]]], web: bool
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
        big = (tag in ("delete_plot_event", "regenerate_chapter_outline")
               or (tag == "update_element"
                   and _n(data.get("set")) + (1 if data.get("rename") else 0) >= 2)
               or (tag == "update_story_outline" and len(data) >= 2)
               or (tag in ("update_plot_event", "update_subplot") and _n(data.get("updates")) >= 2))
        if web or big:
            ask_a.append(i)
            words.append(_action_words(tag, data))
    return ask_b, ask_a, words


def ask(mw: Any, words: List[str], web: bool) -> bool:
    """One question for all of them; Cancel is the default. Never asked
    without an application (tests): then nothing big is made."""
    from PyQt6.QtWidgets import QApplication, QMessageBox
    if QApplication.instance() is None:
        return False
    box = QMessageBox(mw if hasattr(mw, "isVisible") else None)
    box.setIcon(QMessageBox.Icon.Question)
    box.setWindowTitle("Make these changes?")
    lead = ("The chat read a web page, so it asks before changing anything. "
            if web else "")
    box.setText(lead + "The chat wants to:\n\n" + "\n".join(f"• {w}" for w in words))
    box.setInformativeText("Undo under the reply puts them back while the project is open.")
    box.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel)
    box.setDefaultButton(QMessageBox.StandardButton.Cancel)
    box.button(QMessageBox.StandardButton.Yes).setText("Make the changes")
    return box.exec() == QMessageBox.StandardButton.Yes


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
    try:
        snap["chapters"] = list(project.manuscript.chapters)
    except Exception:
        pass
    return snap


def _restore(mw: Any, project: Any, snap: Dict[str, Any]) -> str:
    project.characters = snap["characters"]
    project.worldbuilding = snap["worldbuilding"]
    project.story_planning = snap["story_planning"]
    sp = getattr(mw, "story_planning_widget", None)
    if sp is not None:
        try:
            sp.load_data(project.story_planning)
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
    text, blocks, failed = _read_blocks(text)
    ask_b, ask_a, words = needs_asking([(t, d) for t, d, _r in blocks], list(actions or []), web)
    declined: List[str] = []
    if words and not ask(mw, words, web):
        for i in sorted(ask_b, reverse=True):
            text = text.replace(blocks[i][2], "", 1)
        actions = [a for j, a in enumerate(actions or []) if j not in set(ask_a)]
        declined = [f"{w[0].upper()}{w[1:]}: you said no, so it was not done." for w in words]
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
    return shown, created, list(notes) + failed + declined, deferred
