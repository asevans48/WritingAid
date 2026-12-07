"""What the chat can save into a chapter's plan and the story (piece A.15, 4 Dec).

Before A.15 the chat could set only a chapter's description, to-dos and a
note, and only for the open chapter; it could create a promise, tension
or theme but never change one. Drafting a chapter through the chat
(A.11's design) keeps each answer where it belongs, so:

* :func:`apply_plan` (called by ``chat_reach.update_chapter_plan``) also
  takes ``pov_character``, ``timeline_position``, ``tone``, ``voice``,
  ``style``, ``pacing`` (text); ``characters_featured``, ``locations``,
  ``themes`` (a list sets them; ``add_to`` adds without taking away);
  ``subplot_notes`` (add a note, or change one's words or status); and
  the beats: ``add_events``, ``update_event``, ``order_events``,
  ``complete_events``. A beat's rich detail (who, where, the senses,
  what is left unsaid) is kept in its ``description``.
* :func:`chapter_by_ref` finds the chapter a request names (``"chapter":
  7``, a title or an id), so a chapter other than the open one can be
  changed.
* :func:`update_story_item` changes a promise, tension or theme, found by
  its title.
* :func:`overwrites` counts what a change would write over (a field that
  holds something else today): the reply asks first when it is more than
  one (the writer's rule, A.5 (a)).

Nothing stored changes shape: these write the fields the Planner and the
Plot screens write. Every change is undone in one step by the caller's
``Change.undo``.
"""

from __future__ import annotations

import copy
import re
from typing import Any, Dict, Iterable, List, Optional, Tuple
from uuid import uuid4

TEXT_FIELDS = ("pov_character", "timeline_position", "tone", "voice", "style", "pacing")
LIST_FIELDS = ("characters_featured", "locations", "themes")
FIELD_WORDS = {"pov_character": "point of view", "timeline_position": "time",
               "tone": "tone", "voice": "voice", "style": "style", "pacing": "pacing",
               "characters_featured": "people", "locations": "places", "themes": "themes",
               "description": "description"}
_ALIASES = {"pov": "pov_character", "point_of_view": "pov_character", "when": "timeline_position",
            "time": "timeline_position", "timeline": "timeline_position",
            "characters": "characters_featured", "people": "characters_featured",
            "places": "locations", "where": "locations"}
STAGES = ("exposition", "rising", "climax", "falling", "resolution")
_STAGE_ALIASES = {"rising_action": "rising", "falling_action": "falling", "denouement": "resolution",
                  "setup": "exposition", "inciting_incident": "rising"}
#: A beat's rich detail, kept in its description under these words.
DETAIL_WORDS = (("who", "Who"), ("where", "Where"), ("senses", "Senses"), ("sensory", "Senses"),
                ("unsaid", "Left unsaid"), ("leave_unsaid", "Left unsaid"),
                ("outcome", "Outcome"), ("turn", "Turn"))

#: Story items the chat can change (A.15): where they live, the fields it may set.
STORY_ITEMS = {
    "promise": ("promises", ("title", "description", "promise_type", "related_characters")),
    "tension": ("tensions", ("title", "description", "tension_type", "characters_involved",
                             "stakes", "current_state", "intensity")),
    "theme": ("theme_details", ("title", "description", "statement", "motifs",
                                "related_characters", "related_subplots")),
}


def _s(x: Any) -> str:
    return " ".join(str(x if x is not None else "").split()).strip()


def _key(k: str) -> str:
    k = str(k or "").strip().lower().replace(" ", "_").replace("-", "_")
    return _ALIASES.get(k, k)


def _as_list(v: Any) -> List[str]:
    if v is None:
        return []
    if isinstance(v, str):
        return [p.strip() for p in v.split(",") if p.strip()]
    if isinstance(v, (list, tuple)):
        return [_s(p) for p in v if _s(p)]
    return [_s(v)] if _s(v) else []


# ── Which chapter ───────────────────────────────────────────────────────

def _chapters(project: Any) -> List[Any]:
    """The chapters of the manuscript that is open: a subproject's when
    one is active (found 4 Dec: this read the main manuscript only, so in
    a subproject "chapter 8" was never found)."""
    try:
        ms = project.get_manuscript_for(getattr(project, "active_subproject_id", None))
        if ms is not None:
            return list(ms.chapters)
    except Exception:
        pass
    return list(getattr(getattr(project, "manuscript", None), "chapters", None) or [])


def chapter_by_ref(project: Any, ref: Any) -> Any:
    """The chapter ``ref`` names: its number (7, "7", "chapter 7"), its id
    or its title (whole, or a part only one title holds). None if none."""
    if project is None or ref in (None, ""):
        return None
    chapters = _chapters(project)
    text = _s(ref)
    low = text.lower()
    for prefix in ("chapter ", "ch ", "ch. ", "part ", "section "):
        if low.startswith(prefix):
            low = low[len(prefix):].strip()
    if low.isdigit():
        n = int(low)
        hit = next((c for c in chapters if getattr(c, "number", None) == n), None)
        if hit is not None:
            return hit
        return chapters[n - 1] if 0 < n <= len(chapters) else None
    hit = next((c for c in chapters if str(getattr(c, "id", "")) == text), None)
    if hit is not None:
        return hit
    hit = next((c for c in chapters if _s(c.title).lower() == low), None)
    if hit is not None:
        return hit
    parts = [c for c in chapters if low and len(low) >= 3 and low in _s(c.title).lower()]
    return parts[0] if len(parts) == 1 else None


def wants_another(data: Dict[str, Any]) -> bool:
    return bool(data.get("chapter") not in (None, "") or data.get("chapter_id"))


def target(project: Any, open_chapter: Any, data: Dict[str, Any]) -> Tuple[Any, str]:
    """(the chapter the change is for, words when the named one is not
    found). With no reference: the open chapter."""
    if not wants_another(data):
        return open_chapter, ""
    ref = data.get("chapter_id") or data.get("chapter")
    hit = chapter_by_ref(project, ref)
    return (hit, "") if hit is not None else (None, f"I could not find the chapter “{_s(ref)}”.")


# ── The chapter's plan ──────────────────────────────────────────────────

def snapshot(pl: Any) -> Dict[str, Any]:
    keys = ("description", "todos", "notes", "events", "subplot_notes", "outline") + TEXT_FIELDS \
        + LIST_FIELDS
    return {k: copy.deepcopy(getattr(pl, k)) for k in keys if hasattr(pl, k)}


def restore(pl: Any, snap: Dict[str, Any]) -> None:
    for k, v in snap.items():
        setattr(pl, k, copy.deepcopy(v))


def _find_event(events: List[Any], ref: Any) -> Any:
    if isinstance(ref, dict):
        ref = ref.get("id") or ref.get("title") or ref.get("text") or ref.get("beat")
    text = _s(ref)
    if not text:
        return None
    hit = next((e for e in events if e.id == text), None)
    if hit is not None:
        return hit
    low = text.lower()
    if low.isdigit() or (low.startswith("beat ") and low[5:].strip().isdigit()):
        n = int(low.replace("beat", "").strip())
        ordered = sorted(events, key=lambda e: e.order)
        return ordered[n - 1] if 0 < n <= len(ordered) else None
    hit = next((e for e in events if _s(e.text).lower() == low), None)
    if hit is not None:
        return hit
    parts = [e for e in events if len(low) >= 3 and low in _s(e.text).lower()]
    return parts[0] if len(parts) == 1 else None


def _stage(v: Any, default: str = "rising") -> str:
    k = _key(v)
    k = _STAGE_ALIASES.get(k, k)
    return k if k in STAGES else default


def beat_description(item: Dict[str, Any], current: str = "") -> str:
    """The beat's description with its rich detail kept as lines."""
    desc = _s(item.get("description")) if "description" in item else current
    lines = [desc] if desc else []
    seen = set()
    for k, word in DETAIL_WORDS:
        v = item.get(k)
        if isinstance(v, (list, tuple)):
            v = ", ".join(_s(x) for x in v if _s(x))
        v = _s(v)
        if v and word not in seen and f"{word}: {v}" not in desc:
            seen.add(word)
            lines.append(f"{word}: {v}")
    return "\n".join(lines)


def _renumber(pl: Any) -> None:
    for i, e in enumerate(pl.events):
        e.order = i


_BEAT_NO = re.compile(r"^\s*beat\s+\d+\s*[:\-—–.]?\s*", re.IGNORECASE)
_STAGE_END = re.compile(r"^(.*?)\s+[—–\-]\s+([A-Za-z_ ]+?)\s*$")


def bare_beat(text: str) -> Tuple[str, str]:
    """(the beat's title, a stage it named) from a model's beat text: no
    "Beat 4:" before it and no "— climax" after it (5 Dec). Kept in the
    text they made the card's title differ from its event's, and the card
    lost its stage and its slider for the place on the arc."""
    t, stage = _s(text), ""
    while True:
        before = t
        t = _BEAT_NO.sub("", t, count=1).strip()
        m = _STAGE_END.match(t)
        if m and _stage(m.group(2), "") and m.group(1).strip():
            stage = stage or _stage(m.group(2), "")
            t = m.group(1).strip()
        if t == before:
            return t, stage


def _add_events(pl: Any, items: Iterable[Any], done: List[str]) -> None:
    from src.models.project import StoryEvent
    for it in items or []:
        if isinstance(it, str):
            it = {"text": it}
        if not isinstance(it, dict):
            continue
        text, named = bare_beat(it.get("text") or it.get("title") or it.get("beat"))
        if not text:
            continue
        ev = StoryEvent(id=uuid4().hex[:8], text=text, description=beat_description(it),
                        stage=_stage(it.get("stage") or named),
                        arc_position=_clamp(it.get("arc_position"), 50),
                        order=len(pl.events))
        after = it.get("after") or it.get("before")
        anchor = _find_event(pl.events, after) if after else None
        ordered = sorted(pl.events, key=lambda e: e.order)
        if anchor is not None:
            at = ordered.index(anchor) + (1 if it.get("after") else 0)
            ordered.insert(at, ev)
        else:
            ordered.append(ev)
        pl.events = ordered
        _renumber(pl)
        done.append(f"beat “{text}” added")


def _replace_events(pl: Any, items: Iterable[Any], done: List[str]) -> None:
    """The beats become ``items`` (an agreed outline, A.22). A beat whose
    title matches one already there keeps its id and its tick."""
    old = list(pl.events or [])
    pl.events = []
    scratch: List[str] = []
    _add_events(pl, items, scratch)
    for ev in pl.events:
        was = next((e for e in old if _s(e.text).lower() == _s(ev.text).lower()), None)
        if was is not None:
            ev.id, ev.completed = was.id, was.completed
    if not pl.events:
        pl.events = old
        done.append("no beats to put in the plan")
        return
    if hasattr(pl, "outline"):
        # The Planner's cards are the saved outline first (planner_outline.
        # outline_for): left as it was, the old beats came back ahead of the
        # new ones (6 Dec, the writer's report). Replaced as the Planner's
        # own replace does (main_window._handle_chapter_events_replaced).
        pl.outline = outline_markdown(pl.events)
    done.append(f"the beats replaced by the outline ({len(pl.events)} "
                f"{'beat' if len(pl.events) == 1 else 'beats'})" if old else
                f"the outline's {len(pl.events)} beats added")


def outline_markdown(events: List[Any], start: int = 1) -> str:
    """Events as outline markdown, one beat each (``## [ ] Beat 1: title —
    stage`` and its description), as the Planner writes it."""
    lines = []
    for i, ev in enumerate(events, start):
        text = (getattr(ev, 'text', '') or '').strip()
        if not text:
            text = f"Beat {i}"
        stage = (getattr(ev, 'stage', '') or '').strip()
        heading = f"## [{'x' if getattr(ev, 'completed', False) else ' '}] Beat {i}: {text}"
        if stage:
            heading += f" — {stage}"
        lines.append(heading)
        desc = (getattr(ev, 'description', '') or '').strip()
        if desc:
            lines.append("")
            lines.append(desc)
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def _clamp(v: Any, default: int) -> int:
    try:
        return max(0, min(100, int(v)))
    except (TypeError, ValueError):
        return default


def _update_events(pl: Any, items: Any, done: List[str]) -> None:
    if isinstance(items, dict):
        items = [items]
    mends: Dict[str, Tuple[Any, str, Optional[str]]] = {}
    for it in items or []:
        if not isinstance(it, dict):
            continue
        ev = _find_event(pl.events, it.get("id") or it.get("title") or it.get("beat")
                         or it.get("text"))
        if ev is None:
            done.append(f"no beat “{_s(it.get('id') or it.get('title') or it.get('beat'))}” found")
            continue
        sets = dict(it.get("set") or {})
        for k in ("description", "stage", "arc_position", "completed") + tuple(
                k for k, _w in DETAIL_WORDS):
            if k in it and k not in sets:
                sets[k] = it[k]
        new_text = it.get("rename") or sets.pop("text", None) or sets.pop("title", None)
        old_title, old_desc = ev.text, ev.description or ""
        what = []
        if new_text and _s(new_text) != ev.text:
            ev.text = _s(new_text)
            what.append("title")
        if any(k in sets for k, _w in DETAIL_WORDS) or "description" in sets:
            new = beat_description(sets, ev.description)
            if new != ev.description:
                ev.description = new
                what.append("description")
        if "stage" in sets:
            ev.stage = _stage(sets["stage"], ev.stage)
            what.append("stage")
        if "arc_position" in sets:
            ev.arc_position = _clamp(sets["arc_position"], ev.arc_position)
            what.append("place on the arc")
        if "completed" in sets:
            ev.completed = bool(sets["completed"])
            what.append("written" if ev.completed else "not written")
        if what:
            done.append(f"beat “{ev.text}”: " + ", ".join(what))
            if "title" in what or "description" in what or "stage" in what:
                mends[_outline_key(old_title)] = (
                    ev, old_desc, ev.description if "description" in what else None)
    if mends:
        _mend_outline(pl, set(), mends)


def _remove_events(pl: Any, refs: Any, done: List[str]) -> None:
    """A.56 (7 Dec): beats taken out of the plan (the chat asks first), and
    their cards out of the Planner's outline."""
    refs = refs if isinstance(refs, (list, tuple)) else [refs]
    gone = set()
    for r in refs:
        ev = _find_event(pl.events, r)
        if ev is None:
            done.append(f"no beat “{_s(r)}” found")
            continue
        pl.events = [e for e in pl.events if e is not ev]
        gone.add(_outline_key(ev.text))
        done.append(f"beat “{ev.text}” deleted")
    if gone:
        pl.events = sorted(pl.events, key=lambda e: e.order)
        _renumber(pl)
        _mend_outline(pl, gone, {})


_OUTLINE_HEAD = re.compile(r"^##\s+(?:\[(?P<mark>[ xX])\]\s+)?(?P<title>.+?)\s*$")


def _outline_key(title: str) -> str:
    return bare_beat(title)[0].lower()


def _mend_outline(pl: Any, gone: set, changed: Dict[str, Tuple[Any, str, Optional[str]]]) -> None:
    """The Planner's saved outline kept in step with the events (A.56): a
    deleted beat's section goes and the beats after it are numbered again;
    a changed beat gets its new heading, and its new description where the
    old one stood. Everything else the writer typed there is kept. (Left
    as it was, a renamed beat showed twice and a deleted one stayed:
    ``planner_outline.outline_for`` draws the outline first.)"""
    text = getattr(pl, "outline", "") or ""
    if not text.strip():
        return
    pre: List[str] = []
    secs: List[List[Any]] = []
    for ln in text.split("\n"):
        if _OUTLINE_HEAD.match(ln):
            secs.append([ln, []])
        elif secs:
            secs[-1][1].append(ln)
        else:
            pre.append(ln)
    out, n = list(pre), 0
    for head, body in secs:
        m = _OUTLINE_HEAD.match(head)
        key = _outline_key(m.group("title"))
        if key in gone:
            continue
        n += 1
        numbered = re.match(r"(?i)^beat\s+\d+\s*:", m.group("title"))
        if key in changed:
            ev, old_desc, new_desc = changed[key]
            mark = (m.group("mark") or " ")
            stage = _s(getattr(ev, "stage", ""))
            head = (f"## [{mark}] " + (f"Beat {n}: " if numbered else "") + _s(ev.text)
                    + (f" — {stage}" if stage else ""))
            if new_desc is not None:
                joined = "\n".join(body)
                if old_desc.strip() and old_desc.strip() in joined:
                    body = joined.replace(old_desc.strip(), new_desc.strip(), 1).split("\n")
                else:
                    lead = 0
                    while lead < len(body) and not body[lead].strip():
                        lead += 1
                    body = [""] + new_desc.strip().split("\n") + [""] + body[lead:]
        elif gone and numbered:
            head = re.sub(r"(?i)(Beat\s+)\d+", lambda mm: f"{mm.group(1)}{n}", head, count=1)
        out.append(head)
        out.extend(body)
    pl.outline = "\n".join(out)


def _order_events(pl: Any, refs: Any, done: List[str]) -> None:
    refs = refs if isinstance(refs, (list, tuple)) else [refs]
    ordered = sorted(pl.events, key=lambda e: e.order)
    picked: List[Any] = []
    for r in refs:
        ev = _find_event(ordered, r)
        if ev is not None and ev not in picked:
            picked.append(ev)
    if not picked:
        done.append("no beat named in the new order was found")
        return
    rest = [e for e in ordered if e not in picked]
    new = picked + rest
    if [e.id for e in new] == [e.id for e in ordered]:
        return
    pl.events = new
    _renumber(pl)
    done.append("beats now in this order: " + " → ".join(f"“{e.text}”" for e in new))


def _complete_events(pl: Any, refs: Any, done: List[str]) -> None:
    refs = refs if isinstance(refs, (list, tuple)) else [refs]
    for r in refs:
        ev = _find_event(pl.events, r)
        if ev is None:
            done.append(f"no beat “{_s(r)}” found")
        elif not ev.completed:
            ev.completed = True
            done.append(f"beat “{ev.text}” ticked as written")


_STATUS = ("active", "resolved", "dormant")


def _subplot_notes(pl: Any, items: Any, done: List[str]) -> None:
    from src.models.project import SubplotNote
    if isinstance(items, (dict, str)):
        items = [items]
    if not isinstance(getattr(pl, "subplot_notes", None), list):
        pl.subplot_notes = []
    for it in items or []:
        if isinstance(it, str):
            it = {"content": it}
        if not isinstance(it, dict):
            continue
        title = _s(it.get("title") or it.get("subplot"))
        content = str(it.get("content") or it.get("note") or "").strip()
        status = _key(it.get("status") or "")
        status = status if status in _STATUS else ""
        same = next((n for n in pl.subplot_notes if title and _s(n.title).lower() == title.lower()),
                    None)
        if same is not None:
            what = []
            if content and content not in same.content:
                same.content = f"{same.content.rstrip()}\n{content}" if same.content.strip() \
                    else content
                what.append("added to")
            if status and status != same.status:
                same.status = status
                what.append(f"marked {status}")
            if what:
                done.append(f"subplot note “{same.title}” " + " and ".join(what))
            continue
        if not (title or content):
            continue
        pl.subplot_notes.append(SubplotNote(title=title or "From the chat", content=content,
                                            subplot_id=_s(it.get("subplot_id")),
                                            status=status or "active"))
        done.append(f"subplot note “{title or 'From the chat'}” added")


def apply_plan(pl: Any, data: Dict[str, Any], done: List[str]) -> None:
    """The fields A.15 added, written into ``pl`` (a ChapterPlanning)."""
    flat = {_key(k): v for k, v in (data or {}).items()}
    for k in TEXT_FIELDS:
        if k in flat and not isinstance(flat[k], (list, dict)):
            v = _s(flat[k])
            if v != _s(getattr(pl, k, "")):
                setattr(pl, k, v)
                done.append(f"{FIELD_WORDS[k]} set to “{v}”" if v else f"{FIELD_WORDS[k]} cleared")
    for k in LIST_FIELDS:
        if k in flat:
            new = _as_list(flat[k])
            if new != list(getattr(pl, k) or []):
                setattr(pl, k, new)
                done.append(f"{FIELD_WORDS[k]}: " + (", ".join(new) if new else "none"))
    for k, v in ((_key(k), v) for k, v in (data.get("add_to") or {}).items()):
        if k not in LIST_FIELDS:
            continue
        cur = list(getattr(pl, k) or [])
        low = {c.lower() for c in cur}
        extra = [x for x in _as_list(v) if x.lower() not in low]
        if extra:
            setattr(pl, k, cur + extra)
            done.append(f"{FIELD_WORDS[k]}: added " + ", ".join(extra))
    if "subplot_notes" in data:
        _subplot_notes(pl, data["subplot_notes"], done)
    if data.get("replace_events"):                    # A.22: an agreed outline
        _replace_events(pl, data["replace_events"], done)
    if data.get("add_events"):
        _add_events(pl, data["add_events"], done)
    if data.get("update_event"):
        _update_events(pl, data["update_event"], done)
    if data.get("remove_events"):                     # A.56: asked first, in the chat
        _remove_events(pl, data["remove_events"], done)
    if data.get("order_events"):
        _order_events(pl, data["order_events"], done)
    if data.get("complete_events"):
        _complete_events(pl, data["complete_events"], done)


def overwrites(pl: Any, data: Dict[str, Any]) -> int:
    """How many fields the change would write over (each holds something
    else today). Adding is not overwriting."""
    if pl is None:
        return 0
    n = 0
    flat = {_key(k): v for k, v in (data or {}).items()}
    if "description" in flat and _s(pl.description) and _s(flat["description"]) != _s(pl.description):
        n += 1
    for k in TEXT_FIELDS:
        if k in flat and _s(getattr(pl, k, "")) and _s(flat[k]) != _s(getattr(pl, k, "")):
            n += 1
    for k in LIST_FIELDS:
        cur = list(getattr(pl, k) or [])
        if k in flat and cur and set(_as_list(flat[k])) != set(cur):
            n += 1
    items = data.get("update_event")
    for it in ([items] if isinstance(items, dict) else items or []):
        if isinstance(it, dict):
            ev = _find_event(pl.events, it.get("id") or it.get("title") or it.get("beat"))
            if ev is not None and (it.get("rename") or it.get("description")
                                   or (it.get("set") or {}).get("description")):
                n += 1
    if data.get("order_events"):
        n += 1
    if data.get("replace_events"):                    # each beat there today is written over
        new = {_s(it.get("text") if isinstance(it, dict) else it).lower()
               for it in data["replace_events"]}
        n += sum(1 for e in pl.events or [] if _s(e.text).lower() not in new)
    return n


# ── Promises, tensions, themes ──────────────────────────────────────────

def kind_of(tag: str) -> str:
    return tag.replace("update_", "") if tag.startswith("update_") else tag


def _story_item(project: Any, kind: str, title: Any) -> Tuple[Optional[list], Any]:
    sp = getattr(project, "story_planning", None)
    attr = STORY_ITEMS[kind][0]
    items = getattr(sp, attr, None) if sp is not None else None
    if items is None:
        return None, None
    from src.ai.chat_reach import _find
    return items, _find(items, _s(title), "title")


def _story_sets(kind: str, data: Dict[str, Any]) -> Dict[str, Any]:
    allowed = STORY_ITEMS[kind][1]
    sets = dict(data.get("set") or data.get("updates") or {})
    for k in allowed:
        if k in data and k != "title" and k not in sets:
            sets[k] = data[k]
    if data.get("rename"):
        sets["title"] = data["rename"]
    return {k: v for k, v in sets.items() if k in allowed}


def _coerce(item: Any, k: str, v: Any) -> Any:
    cur = getattr(item, k)
    if isinstance(cur, list):
        return _as_list(v)
    if isinstance(cur, int) and not isinstance(cur, bool):
        return _clamp(v, cur)
    v = _s(v)
    if k == "promise_type" and v.lower() not in ("tone", "plot", "genre", "character"):
        return cur
    if k == "tension_type" and v.lower() not in ("internal", "interpersonal", "societal", "cosmic"):
        return cur
    if k == "current_state" and v.lower() not in ("rising", "stable", "escalating", "resolving",
                                                  "unresolved", "resolved"):
        return cur
    return v.lower() if k in ("promise_type", "tension_type", "current_state") else v


def story_overwrites(project: Any, tag: str, data: Dict[str, Any]) -> int:
    kind = kind_of(tag)
    if kind not in STORY_ITEMS:
        return 0
    _items, item = _story_item(project, kind, data.get("title") or data.get("name"))
    if item is None:
        return 0
    n = 0
    for k, v in _story_sets(kind, data).items():
        cur = getattr(item, k)
        if (cur not in ("", [], None)) and _coerce(item, k, v) != cur:
            n += 1
    return n


def update_story_item(project: Any, tag: str, data: Dict[str, Any]):
    """A promise, tension or theme changed, found by its title."""
    from src.ai.chat_reach import Change, _nothing
    kind = kind_of(tag)
    if kind not in STORY_ITEMS:
        return _nothing(f"I can't change a {kind}.")
    title = _s(data.get("title") or data.get("name"))
    items, item = _story_item(project, kind, title)
    if items is None:
        return _nothing("This project has no story plan.")
    if item is None:
        return _nothing(f"I could not find the {kind} “{title}”.")
    sets = _story_sets(kind, data)
    before = {k: copy.deepcopy(getattr(item, k)) for k in STORY_ITEMS[kind][1]}
    done = []
    for k, v in sets.items():
        new = _coerce(item, k, v)
        if new == getattr(item, k):
            continue
        setattr(item, k, new)
        word = k.replace("_", " ")
        if k == "title":
            done.append(f"renamed to “{new}”")
        else:
            shown = ", ".join(new) if isinstance(new, list) else str(new)
            done.append(f"{word} set to “{shown[:80]}”" if shown else f"{word} cleared")
    if not done:
        return _nothing(f"I found nothing to change in the {kind} “{item.title}”.")

    def undo() -> str:
        for k, v in before.items():
            setattr(item, k, v)
        return f"The {kind} “{item.title}” is as it was."
    return Change(note=f"The {kind} “{before['title']}”: " + "; ".join(done) + ".", undo=undo,
                  changed="story")


# ── A new character's story fields ──────────────────────────────────────

#: Fields ``create_character`` keeps since A.15 (before, they were dropped).
CHARACTER_STORY_FIELDS = {
    "want": "want", "need": "need", "lie": "lie_they_believe",
    "lie_they_believe": "lie_they_believe", "ghost": "ghost", "wound": "ghost",
    "arc": "character_arc", "character_arc": "character_arc",
    "speaking_style": "speaking_style", "speech": "speaking_style", "voice": "speaking_style",
    "motivations": "motivations", "fears": "fears", "secret": "secret",
    "moral_code": "moral_code", "worldview": "worldview", "contradictions": "contradictions",
    "emotional_baseline": "emotional_baseline",
}


def character_story_fields(data: Dict[str, Any]) -> Dict[str, str]:
    """The story fields a ``create_character`` block carries, under the
    Character's own names (text only; the first of two aliases wins)."""
    out: Dict[str, str] = {}
    for k, attr in CHARACTER_STORY_FIELDS.items():
        v = data.get(k)
        if isinstance(v, (list, tuple)):
            v = ", ".join(_s(x) for x in v if _s(x))
        v = str(v or "").strip()
        if v and attr not in out:
            out[attr] = v
    traits = data.get("personality_traits")
    if traits:
        out["personality_traits"] = _as_list(traits)       # type: ignore[assignment]
    return out
