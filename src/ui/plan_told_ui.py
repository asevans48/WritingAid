"""A plan told in the chat, put in the chapter's plan (piece A.37, 4 Dec).

:func:`route` is the call line in ``_handle_chat_message``, before the
drafting chat: a told plan is not a drafting session. It reads the plan
(``plan_told``) on the Plot model in the background, then writes it into
the chapter's plan through ``update_chapter_plan`` (``chat_reach_ui.apply``:
the planner's typing kept first, the screen redrawn, **Undo** under the
reply). When the chapter's plan already holds a description or beats it
asks first, in the chat: **Replace them · Add to them · Leave the plan**.

:func:`hold_chapter_json` is the same fault met from the model's side: a
reply that would make a new chapter for one that exists, or shows a
chapter's plan as bare JSON, asks **Update this chapter's plan · Make a
new chapter · Neither** instead (a call line in ``reply_changes.apply``).

The host is the drafting chat's (``draft_chat.Host``), so the tests run
this on the same stand-in.
"""

from __future__ import annotations

import json
import re
from typing import Any, Dict, List, Optional, Tuple

from src.ai import plan_told as pt


def _label(host: Any, chapter: Any) -> str:
    return f"{host.word()} {getattr(chapter, 'number', '')}".strip()


def _apply(host: Any, chapter: Any, plan: pt.Plan, how: str, told: str) -> str:
    from src.ai import plan_changes
    pl = getattr(chapter, "planning", None)
    before = plan_changes.snapshot(pl) if pl is not None else None
    note = host.apply("update_chapter_plan", pt.data_for(chapter, plan, how))
    after = plan_changes.snapshot(pl) if pl is not None else None
    if before is not None and before == after:
        return note or "Nothing was changed."
    words = pt.reply(_label(host, chapter), plan)
    extra = pt.notes(told, host.project, plan)
    return words + ("\n\n" + "\n".join(extra) if extra else "")


def _offer(host: Any, chapter: Any, plan: pt.Plan, told: str, replace: bool) -> None:
    held = pt.holds(chapter)
    if replace or not (held["description"] or held["beats"]):
        host.say(_apply(host, chapter, plan, "replace", told))
        return
    bits = []
    if held["description"]:
        bits.append("a description")
    if held["beats"]:
        bits.append(f"{held['beats']} {'beat' if held['beats'] == 1 else 'beats'}"
                    + (f" ({held['ticked']} ticked done)" if held["ticked"] else ""))
    lead = (f"{_label(host, chapter).capitalize()} already has " + " and ".join(bits)
            + f". I read {len(plan.beats)} {'beat' if len(plan.beats) == 1 else 'beats'} "
            "from what you told me.")
    host.links(lead, [("Replace them", lambda: _apply(host, chapter, plan, "replace", told)),
                      ("Add to them", lambda: _apply(host, chapter, plan, "add", told)),
                      ("Leave the plan", lambda: "Left the plan as it was.")])


def route_host(host: Any, message: str) -> bool:
    """True when ``message`` was a told plan and was taken here."""
    project = getattr(host, "project", None)
    if project is None:
        return False
    found = pt.detect(message, project)
    if found is None:
        return False
    chapter = pt.chapter_for(project, found["chapter"], getattr(host, "open_chapter", None))
    if chapter is None:
        host.say(f"Which {host.word()} is this plan for? Open it, or say its number "
                 f"(“plan {host.word()} 8. …”).")
        return True
    label = _label(host, chapter)
    llm = host.llm("plot")
    tier = host.tier(llm) if llm is not None else "none"
    from src.ai import privacy
    private = privacy.terms(project)
    known = [getattr(c, "name", "") for c in getattr(project, "characters", None) or []]
    told = found["told"]
    host.progress(f"Reading your plan for {label}…")

    def work() -> pt.Plan:
        story = ""
        if llm is not None:                               # A.39: who and what the plan leans on
            try:
                from src.ai import story_so_far
                story = story_so_far.up_to(project, chapter, 2500 if tier == "small" else 6000)
            except Exception as e:                          # noqa: BLE001
                print(f"[plan told] story so far: {e}")
        return pt.read(llm, told, label, private=private, known=known, tier=tier, story=story)

    def done(plan: Optional[pt.Plan]) -> None:
        if plan is None or not plan.beats:
            host.say(f"I could not read a plan from that, so {label}'s plan is unchanged.")
            return
        _offer(host, chapter, plan, told, found["replace"])
    host.background(work, done)
    return True


def route(mw: Any, message: str, mode: str = "general") -> bool:
    """The call line in ``_handle_chat_message``. Never in Write mode."""
    if mode == "writer":
        return False
    from src.ui import beat_draft_ui                   # 6 Dec: a beat's answer is the beat's
    if beat_draft_ui.holds(mw, message):
        return False
    try:
        from src.ui import draft_chat
        return route_host(draft_chat.WindowHost(mw), message)
    except Exception as e:                                  # noqa: BLE001
        print(f"[plan told] {e}")
        return False


# ── The model's side: a new chapter's JSON for one that exists ──────────

_CREATE = re.compile(r"<create_chapter>\s*(?P<body>.*?)\s*</create_chapter>", re.S | re.I)
_NEW = re.compile(r"(?i)\b(?:new|another|add(?:ing)?\s+an?|create|make)\s+(?:a\s+)?(?:new\s+)?"
                  r"(?:chapter|part|episode|section)\b")
_THIS = re.compile(r"(?i)\b(?:this|the\s+current|the\s+open|my\s+current)\s+"
                   r"(?:chapter|part|episode|section)\b|\b(?:chapter|part|episode|section)\s+\d{1,3}\b")
_FENCE = re.compile(r"```(?:json)?\s*(?P<body>\{.*?\})\s*```", re.S)
_BARE = re.compile(r"(?P<body>\{\s*\"(?:title|description|scene_list|beats|events)\".*\})", re.S)


def _plan_json(data: Any) -> bool:
    return isinstance(data, dict) and bool(_s(data.get("description"))) and any(
        isinstance(data.get(k), list) and data.get(k) for k in ("scene_list", "beats", "events"))


def _s(x: Any) -> str:
    return " ".join(str(x or "").split()).strip()


def _as_plan(data: Dict[str, Any]) -> pt.Plan:
    from src.ai import draft_engine
    beats = []
    for i, it in enumerate(data.get("beats") or data.get("events") or data.get("scene_list") or []):
        if isinstance(it, str):
            text = re.sub(r"^\s*(?:opening|middle|close|beginning|end)\s*:\s*", "", it, flags=re.I)
            beats.append({"text": pt._first_clause(text), "description": _s(text), "who": "",
                          "where": "", "outcome": ""})
        elif isinstance(it, dict):
            b = draft_engine.beat_from(it, i)
            if b["text"]:
                from src.ai import beat_arc
                beats.append({"text": b["text"], "description": b["description"],
                              "who": ", ".join(b.get("people") or []),
                              "where": b.get("place", ""), "outcome": b.get("outcome", ""),
                              "stage": beat_arc.stage_of(it.get("stage"))})
    return pt.arranged(pt.Plan(description=_s(data.get("description")), beats=beats, by="model"))


def _which(project: Any, message: str, open_chapter: Any) -> Any:
    from src.ai import draft_intent
    m = re.search(r"(?i)\b(?:chapter|part|episode|section)\s+(\d{1,3})\b", message or "")
    if m:
        return draft_intent.chapter_for(project, m.group(1), open_chapter)
    return open_chapter


def found_in_reply(text: str, message: str) -> Tuple[str, List[Dict[str, Any]]]:
    """(the reply without chapter-plan JSON that belongs to an existing
    chapter, the JSON objects taken out). Nothing is taken when the
    message asked for a new chapter or did not name an existing one."""
    if not text or not _THIS.search(message or "") or _NEW.search(message or ""):
        return text, []
    from src.ai.tool_registry import loads
    taken: List[Dict[str, Any]] = []
    out = text
    for m in list(_CREATE.finditer(text)):
        data = loads(m.group("body"))
        if isinstance(data, dict):
            taken.append(data)
            out = out.replace(m.group(0), "", 1)
    for rx in (_FENCE, _BARE):
        for m in list(rx.finditer(out)):
            data = loads(m.group("body"))
            if _plan_json(data):
                taken.append(data)
                out = out.replace(m.group(0), "", 1)
    out = re.sub(r"\n{3,}", "\n\n", out).strip()
    return out, taken


def hold_chapter_json(mw: Any, text: str) -> str:
    """The call line in ``reply_changes.apply``: such JSON is taken out of
    the reply and asked about under it."""
    try:
        message = getattr(mw, "_pending_chat_message", "") or ""
        out, taken = found_in_reply(text, message)
        if not taken:
            return text
        from src.ui import draft_chat
        host = draft_chat.WindowHost(mw)
        chapter = _which(host.project, message, host.open_chapter)
        if chapter is None:
            return text
        data = taken[0]
        plan = _as_plan(data)
        label = _label(host, chapter)

        def update() -> str:
            if not plan.beats and not plan.description:
                return "There was no plan in it to use."
            _offer(host, chapter, plan, message, replace=False)
            return ""

        def make() -> str:
            block = f"<create_chapter>{json.dumps(data, ensure_ascii=False)}</create_chapter>"
            _shown, created = mw._parse_and_create_elements(block)
            return "Made a new chapter." if created else "No chapter was made."
        host.links(f"The reply held a plan for a chapter. Is it {label}'s?",
                   [(f"Update {label}'s plan", update), ("Make a new chapter", make),
                    ("Neither", lambda: "Left as it was.")])
        return out or f"Here is a plan for {label}: choose below what to do with it."
    except Exception as e:                                  # noqa: BLE001
        print(f"[plan told] reply: {e}")
        return text
