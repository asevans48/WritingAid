"""What the chat can change beyond the story and the world (piece A.1 part 2).

The writer, 2 Dec: "ensure the agents can still work with our pieces so we
can manipulate what can be manipulated via chat."

New actions, each from a clear typed request (``detect``) or a tag the model
puts at the end of its reply (``TAGS``, in ``chat_actions.ACTION_TAGS``):

* ``update_prose_profile``: tone, style, voice, genre, notes, point of view,
  comparable authors (set or add to), and the do-not-write list (add or
  take away).
* ``create_scene``, ``update_scene``, ``order_scenes``: a scene in the open
  chapter's video, a scene's words or length, the scenes' order (refused
  where the board branches: the Board and the strip ask first there).
* ``update_chapter_plan``: a chapter's description, to-do items and a note
  in the Planner; since A.15 also its point of view, time, people, places,
  themes, tone, voice, style, pacing, subplot notes and beats, for the
  open chapter or one the request names (``plan_changes.py``).
* ``update_promise``, ``update_tension``, ``update_theme`` (A.15): change
  one that exists (before, they could only be created).
* ``delete_element``: a character or world element, only after the app's
  own question (``src/ui/chat_reach_ui.py`` asks; Cancel is the default).

Every change returns a ``Change`` with the words to say and an ``undo``
that puts back exactly what was there. Nothing here generates a clip or a
still (slow, may cost): the chat says where the buttons are. Nothing stored
changes shape: these write the fields the screens write.

``TABLE`` is the one list of what the chat can change; "what can you
change?" is answered from it and the tests check it against the tags.
"""

from __future__ import annotations

import copy
import re
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional, Tuple

# (tag, what it changes, a request that does it)
TABLE: List[Tuple[str, str, str]] = [
    ("create_*", "add a character, place, faction, culture, myth, technology, flora, fauna, "
                 "historical event, star system, planet, climate preset, plot event, subplot, "
                 "promise, tension, theme or chapter", "create a faction called the Salt Court"),
    ("update_element", "change a character's or world element's details, or rename it",
     "rename the Salt Court to the Brine Court"),
    ("delete_element", "remove a character or world element (I ask first)",
     "delete the faction Salt Court"),
    ("update_story_outline", "the main plot and each stage of the story outline",
     "set the main plot to …"),
    ("update_plot_event", "a plot event's title, description, stage, act or intensity",
     "move the storm to act 2"),
    ("delete_plot_event", "remove a plot event", "remove the plot event The storm"),
    ("update_subplot", "a subplot's description or status", "mark the feud subplot resolved"),
    ("update_prose_profile", "the Prose Profile: tone, style, voice, genre, notes, point of "
                             "view, comparable authors and the do-not-write list",
     "add 'suddenly' to my do-not-write list"),
    ("create_scene", "add a scene to the open chapter's video", "add a scene called The pier"),
    ("update_scene", "a scene's name, description, prompt or length",
     "set the pier scene's prompt to …"),
    ("order_scenes", "the order of the open chapter's scenes",
     "move the pier scene before the fire scene"),
    ("update_chapter_plan", "a chapter's plan in the Planner: its description, to-do items, "
                            "notes, point of view, time, people, places, themes, tone, voice, "
                            "style, pacing, subplot notes and beats (add, change, order, tick)",
     "add a to-do: check the tide times"),
    ("update_promise", "a promise's title, description or kind", "reword the promise The heir"),
    ("update_tension", "a tension's description, stakes, state or intensity",
     "mark the feud tension escalating"),
    ("update_theme", "a theme's statement, description or motifs",
     "add frost to the motifs of the theme Cost of loyalty"),
    ("add_encyclopedia_entry", "a reference entry in World ▸ Encyclopedia (from research, "
                               "with its source)", "add what we found on lighthouses to the "
                                                   "encyclopedia"),
]
TAGS = ("update_prose_profile", "create_scene", "update_scene", "order_scenes",
        "update_chapter_plan", "delete_element", "add_encyclopedia_entry",
        "update_promise", "update_tension", "update_theme")                # A.15
STORY_TAGS = ("update_promise", "update_tension", "update_theme")

PROMPT_BLOCK = """
Prose Profile (the writer's targets):
  <update_prose_profile>{"set": {"tone": "...", "genre": "...", "point_of_view": "..."},
     "append": {"comparable_authors": "..."}, "add_rules": ["suddenly"],
     "remove_rules": ["very"]}</update_prose_profile>
  fields: tone, style, voice, genre, notes, point_of_view, comparable_authors.

Video Studio (the open chapter's scenes; never start generating a clip or a still):
  <create_scene>{"name": "...", "description": "...", "prompt": "...",
     "characters": ["..."], "seconds": 6}</create_scene>
  <update_scene>{"name": "<existing scene>", "set": {"description": "...", "prompt": "...",
     "seconds": 8}, "rename": "<optional new name>"}</update_scene>
  <order_scenes>{"move": "<scene>", "before": "<scene>"}</order_scenes>  ("after" also works;
     or {"order": ["<scene>", "<scene>", ...]})

A chapter's plan (the Planner; the open chapter unless "chapter" names another):
  <update_chapter_plan>{"chapter": 7, "description": "...", "append_description": "...",
     "add_todos": ["..."], "done_todos": ["<existing to-do>"], "note": "...",
     "pov_character": "...", "timeline_position": "...", "tone": "...", "voice": "...",
     "style": "...", "pacing": "...", "characters_featured": ["..."], "locations": ["..."],
     "themes": ["..."], "add_to": {"locations": ["..."]},
     "subplot_notes": [{"title": "...", "content": "...", "status": "active"}],
     "add_events": [{"text": "<beat title>", "description": "...", "who": "...",
        "where": "...", "senses": "...", "unsaid": "...", "after": "<beat>"}],
     "update_event": {"title": "<beat>", "set": {"description": "..."}, "rename": "..."},
     "order_events": ["<beat>", "<beat>"], "complete_events": ["<beat>"]}</update_chapter_plan>
  Only the keys you are changing.

Promises, tensions and themes (found by title; "rename" to retitle):
  <update_promise>{"title": "<existing>", "set": {"description": "..."}}</update_promise>
  <update_tension>{"title": "<existing>", "set": {"current_state": "escalating",
     "intensity": 70, "stakes": "..."}}</update_tension>
  <update_theme>{"title": "<existing>", "set": {"statement": "...", "motifs": ["..."]}}</update_theme>

World ▸ Encyclopedia (a reference entry, e.g. from web research; keep the source):
  <add_encyclopedia_entry>{"title": "...", "category": "History", "summary": "one line",
     "description": "...", "writing_tips": "...", "tags": ["..."],
     "source": "https://…"}</add_encyclopedia_entry>

Removing a character or world element (the app asks the writer first):
  <delete_element>{"element_type": "faction", "name": "<existing name>"}</delete_element>
"""

PROSE_FIELDS = ("tone", "style", "voice", "genre", "notes")
EXTRA_FIELDS = ("point_of_view", "comparable_authors")
FIELD_WORDS = {"tone": "tone", "style": "style", "voice": "voice", "genre": "genre",
               "notes": "notes", "point_of_view": "point of view",
               "comparable_authors": "comparable authors"}


@dataclass
class Change:
    note: str                               # what the chat says
    undo: Optional[Callable[[], str]] = None
    changed: str = ""                       # "prose", "scene", "plan", "world" or ""
    ask: str = ""                           # a question to ask before ``do`` (delete)
    do: Optional[Callable[[], "Change"]] = None
    extra: Dict[str, Any] = field(default_factory=dict)


def _nothing(words: str) -> Change:
    return Change(note=words + " Nothing was changed.")


def _find(items: List[Any], name: str, attr: str = "name") -> Any:
    from src.ai.chat_actions import _find_by_title
    name = (name or "").strip().strip('"“”\'‘’')
    hit = _find_by_title(items, name, attr)
    if hit is not None:
        return hit
    low = name.lower()
    if len(low) >= 3:                       # "the pier" finds "The pier at dawn"
        parts = [i for i in items if low in (getattr(i, attr, "") or "").lower()]
        if len(parts) == 1:
            return parts[0]
    return None


# ── The Prose Profile ────────────────────────────────────────────────────

def update_prose_profile(project: Any, data: Dict[str, Any]) -> Change:
    from src.data import prose_extras as px
    pp = getattr(project, "prose_profile", None)
    if pp is None:
        return _nothing("This project has no Prose Profile.")
    before = {k: getattr(pp, k) for k in PROSE_FIELDS}
    before_extra = copy.deepcopy(dict(getattr(pp, "__pydantic_extra__", None) or {}))
    sets = dict(data.get("set") or {})
    for k in PROSE_FIELDS + EXTRA_FIELDS:             # a flat {"tone": "..."} sets too
        if k in data and k not in sets:
            sets[k] = data[k]
    done: List[str] = []
    for k, v in sets.items():
        k = k.strip().lower().replace(" ", "_")
        if k == "pov":
            k = "point_of_view"
        v = str(v or "").strip()
        if k in PROSE_FIELDS:
            setattr(pp, k, v)
        elif k in EXTRA_FIELDS:
            px.set_(pp, k, v)
        else:
            continue
        done.append(f"{FIELD_WORDS[k]} set to “{v}”" if v else f"{FIELD_WORDS[k]} cleared")
    for k, v in (data.get("append") or {}).items():
        k = k.strip().lower().replace(" ", "_")
        v = str(v or "").strip()
        if not v:
            continue
        if k in PROSE_FIELDS:
            cur = getattr(pp, k) or ""
            setattr(pp, k, f"{cur.rstrip(', ')}, {v}" if cur.strip() and k != "notes"
                    else (f"{cur.rstrip()}\n{v}" if cur.strip() else v))
        elif k in EXTRA_FIELDS:
            cur = px.get(pp, k)
            px.set_(pp, k, f"{cur.rstrip(', ')}, {v}" if cur.strip() else v)
        else:
            continue
        done.append(f"“{v}” added to the {FIELD_WORDS[k]}")
    rules = px.rules(pp)
    add = [str(r).strip() for r in (data.get("add_rules") or []) if str(r).strip()]
    take = [str(r).strip().lower() for r in (data.get("remove_rules") or []) if str(r).strip()]
    if add or take:
        new = [r for r in rules if r.lower() not in take] + add
        missing = [r for r in take if r not in {x.lower() for x in rules}]
        px.set_rules(pp, new)
        if add:
            done.append("do-not-write list: added " + ", ".join(f"“{r}”" for r in add))
        if take and len(missing) < len(take):
            done.append("do-not-write list: took away " + ", ".join(
                f"“{r}”" for r in take if r not in missing))
        if missing:
            done.append("not on the do-not-write list: " + ", ".join(f"“{r}”" for r in missing))
    if not done:
        return _nothing("I found nothing to change in the Prose Profile.")

    def undo() -> str:
        for k, v in before.items():
            setattr(pp, k, v)
        extra = getattr(pp, "__pydantic_extra__", None)
        if extra is not None:
            extra.clear()
            extra.update(copy.deepcopy(before_extra))
        return "The Prose Profile is as it was."
    return Change(note="Prose Profile: " + "; ".join(done) + ".", undo=undo, changed="prose")


# ── The Video Studio ─────────────────────────────────────────────────────

def _studio(project: Any, make: bool = False) -> Any:
    st = getattr(project, "video_studio", None)
    if st is None and make:
        from src.video_studio.models import VideoStudio
        st = VideoStudio()
        project.video_studio = st
    return st


def _whose(project: Any) -> str:
    """B.2: the chat's reach works on the open subproject's Studio and,
    where the project has more than one, says which."""
    try:
        from src.models import subproject_studios
        return subproject_studios.whose_note(project)
    except Exception:
        return ""


def _chapter(project: Any, chapter_id: str) -> Any:
    try:                       # any manuscript, the open one first (4 Dec)
        hit = project.find_chapter_with_scope(chapter_id)[1]
        if hit is not None:
            return hit
    except Exception:
        pass
    chapters = getattr(getattr(project, "manuscript", None), "chapters", None) or []
    return next((c for c in chapters if c.id == chapter_id), None)


def _scenes(st: Any, chapter_id: str) -> List[Any]:
    from src.ui.video_studio.scene_strip import ordered
    own = ordered(st, chapter_id) if chapter_id else []
    return own or list(getattr(st, "scenes", None) or [])


def _scene_fields(s: Any) -> Dict[str, Any]:
    return {k: copy.deepcopy(getattr(s, k)) for k in
            ("name", "description", "prompt", "character_refs", "target_duration_seconds",
             "updated_at")}


def create_scene(project: Any, chapter_id: str, data: Dict[str, Any]) -> Change:
    from src.video_studio.models import Scene
    name = str(data.get("name") or "").strip()
    if not name:
        return _nothing("A new scene needs a name.")
    st = _studio(project, make=True)
    ch = _chapter(project, chapter_id) if chapter_id else None
    s = Scene(name=name, description=str(data.get("description") or "").strip(),
              prompt=str(data.get("prompt") or "").strip(),
              character_refs=[str(c).strip() for c in (data.get("characters") or [])
                              if str(c).strip()],
              chapter_id=ch.id if ch is not None else None,
              chapter_number=getattr(ch, "number", None) if ch is not None else None)
    secs = data.get("seconds")
    try:
        if secs:
            s.target_duration_seconds = float(secs)
    except (TypeError, ValueError):
        pass
    taken = {(x.grid_col, x.grid_row) for x in st.scenes}
    cols = max(1, getattr(st, "grid_cols", 1))
    i = 0
    while (i % cols, i // cols) in taken:
        i += 1
    s.grid_col, s.grid_row = i % cols, i // cols
    last = _scenes(st, ch.id)[-1] if ch is not None and _scenes(st, ch.id) else None
    st.add_scene(s)
    if last is not None and last.id != s.id and not st.hops_out_of(last.id):
        st.add_hop(last.id, s.id)            # the strip reads it last, as it was asked

    def undo() -> str:
        st.delete_scene(s.id)
        return f"The scene “{name}” is taken away again."
    where = f" in {ch.title}" if ch is not None and getattr(ch, "title", "") else ""
    return Change(note=f"Scene added{where}: “{name}”. Generate its clip or still in the Video "
                       "Studio when you are ready." + _whose(project), undo=undo, changed="scene",
                  extra={"scene_id": s.id})


def update_scene(project: Any, chapter_id: str, data: Dict[str, Any]) -> Change:
    st = _studio(project)
    name = str(data.get("name") or "").strip()
    s = _find(_scenes(st, chapter_id), name) if st is not None else None
    if s is None and st is not None:
        s = _find(list(st.scenes), name)
    if s is None:
        return _nothing(f"I could not find the scene “{name}”.")
    before = _scene_fields(s)
    sets = dict(data.get("set") or {})
    done = []
    for k in ("description", "prompt"):
        if k in sets:
            setattr(s, k, str(sets[k] or "").strip())
            done.append(k)
    if "seconds" in sets or "target_duration_seconds" in sets:
        v = sets.get("seconds", sets.get("target_duration_seconds"))
        try:
            s.target_duration_seconds = float(v) if v not in (None, "") else None
            done.append("length")
        except (TypeError, ValueError):
            pass
    if "characters" in sets:
        v = sets["characters"]
        s.character_refs = [c.strip() for c in (v if isinstance(v, list) else str(v).split(","))
                            if str(c).strip()]
        done.append("characters")
    new = str(data.get("rename") or "").strip()
    old = s.name
    if new and new != s.name:
        s.name = new
        done.append(f"renamed from “{old}”")
    if not done:
        return _nothing(f"I found nothing to change in the scene “{s.name}”.")
    s.updated_at = datetime.now()

    def undo() -> str:
        for k, v in before.items():
            setattr(s, k, v)
        return f"The scene “{s.name}” is as it was."
    return Change(note=f"Scene “{s.name}”: " + ", ".join(done) + "." + _whose(project), undo=undo,
                  changed="scene", extra={"scene_id": s.id})


def order_scenes(project: Any, chapter_id: str, data: Dict[str, Any]) -> Change:
    from src.ui.video_studio.scene_strip import branches, put_in_order
    st = _studio(project)
    scenes = _scenes(st, chapter_id) if st is not None else []
    if len(scenes) < 2:
        return _nothing("There are not two scenes to put in order.")
    ids = [s.id for s in scenes]
    if data.get("order"):
        chosen = []
        for n in data["order"]:
            s = _find(scenes, str(n))
            if s is None:
                return _nothing(f"I could not find the scene “{n}”.")
            if s.id not in chosen:
                chosen.append(s.id)
        new = chosen + [i for i in ids if i not in chosen]
    else:
        a = _find(scenes, str(data.get("move") or ""))
        where = "before" if data.get("before") else "after"
        b = _find(scenes, str(data.get(where) or ""))
        if a is None or b is None or a is b:
            missing = data.get("move") if a is None else data.get(where)
            return _nothing(f"I could not find the scene “{missing}”." if missing
                            else "Say which scene goes before or after which.")
        new = [i for i in ids if i != a.id]
        at = new.index(b.id) + (1 if where == "after" else 0)
        new.insert(at, a.id)
    if new == ids:
        return Change(note="The scenes are in that order already.")
    if branches(st, ids):
        return _nothing("The board has more than one way through these scenes. Put them in "
                        "order in the Video Studio (the strip or the Board), which asks first.")
    hops = copy.deepcopy(st.hops)
    cells = {s.id: (s.grid_col, s.grid_row) for s in st.scenes}
    put_in_order(st, new)

    def undo() -> str:
        st.hops = hops
        for s in st.scenes:
            if s.id in cells:
                s.grid_col, s.grid_row = cells[s.id]
        return "The scenes are back in their old order."
    names = [st.get_scene(i).name for i in new]
    return Change(note="Scenes now in this order: " + " → ".join(names) + "." + _whose(project),
                  undo=undo,
                  changed="scene")


# ── The open chapter's plan ──────────────────────────────────────────────

def update_chapter_plan(chapter: Any, data: Dict[str, Any]) -> Change:
    """A chapter's plan in the Planner. Since A.15 (4 Dec) also its point
    of view, time, people, places, themes, tone, voice, style, pacing,
    subplot notes and beats (``plan_changes``); the caller picks the
    chapter (``"chapter"`` in ``data`` names another than the open one)."""
    if chapter is None:
        return _nothing("No chapter is open.")
    from src.ai import plan_changes
    from src.models.project import NoteEntry, NoteSubject
    from src.models.project import ChapterTodo
    pl = chapter.planning
    before = plan_changes.snapshot(pl)
    done = []
    if "description" in data:
        new_desc = str(data.get("description") or "").strip()
        if new_desc != (pl.description or "").strip():
            pl.description = new_desc
            done.append("description set")
    if str(data.get("append_description") or "").strip():
        extra = str(data["append_description"]).strip()
        pl.description = f"{pl.description.rstrip()}\n{extra}" if pl.description.strip() else extra
        done.append("added to the description")
    from uuid import uuid4
    for t in data.get("add_todos") or []:
        t = str(t).strip()
        if t:
            pl.todos.append(ChapterTodo(id=uuid4().hex[:8], text=t))
            done.append(f"to-do “{t}” added")
    for t in data.get("done_todos") or []:
        hit = _find(pl.todos, str(t), "text")
        if hit is not None and not hit.completed:
            hit.completed = True
            done.append(f"to-do “{hit.text}” ticked")
        elif hit is None:
            done.append(f"no to-do “{t}” found")
    note = str(data.get("note") or "").strip()
    if note:
        if not isinstance(pl.notes, list):
            pl.notes = []
        subject = next((s for s in pl.notes if s.name == "General"), None)
        if subject is None:
            subject = NoteSubject(name="General")
            pl.notes.append(subject)
        subject.entries.append(NoteEntry(title="From the chat", content=note))
        done.append("a note added under General")
    plan_changes.apply_plan(pl, data, done)               # A.15
    if not done or all(d.startswith("no ") for d in done):
        return _nothing("I found nothing to change in the plan. " + "; ".join(done))

    def undo() -> str:
        plan_changes.restore(pl, before)
        return "The plan is as it was."
    title = chapter.title or "the open chapter"
    return Change(note=f"Planner for {title}: " + "; ".join(done) + ".", undo=undo,
                  changed="plan", extra={"chapter_id": getattr(chapter, "id", "")})


def update_story_item(project: Any, tag: str, data: Dict[str, Any]) -> Change:
    """``update_promise``, ``update_tension``, ``update_theme`` (A.15)."""
    from src.ai import plan_changes
    return plan_changes.update_story_item(project, tag, data)


# ── World ▸ Encyclopedia (A.3) ───────────────────────────────────────────

def add_encyclopedia_entry(project: Any, data: Dict[str, Any]) -> Change:
    """A reference entry in World ▸ Encyclopedia, stored as the
    Encyclopedia stores one (every value text, tags joined); its source
    page kept under ``source``. An entry of the same title is updated."""
    wb = getattr(project, "worldbuilding", None)
    title = str(data.get("title") or "").strip()
    if wb is None or not title:
        return _nothing("An encyclopedia entry needs a title.")
    if not isinstance(getattr(wb, "custom_encyclopedia", None), list):
        wb.custom_encyclopedia = []
    tags = data.get("tags") or []
    tags = tags if isinstance(tags, (list, tuple)) else [str(tags)]
    entry = {"title": title,
             "category": str(data.get("category") or "Research").strip(),
             "summary": str(data.get("summary") or "").strip(),
             "description": str(data.get("description") or "").strip(),
             "writing_tips": str(data.get("writing_tips") or "").strip(),
             "tags": ", ".join(str(t).strip() for t in tags if str(t).strip()),
             "is_custom": "true"}
    source = str(data.get("source") or data.get("url") or "").strip()
    if source:
        entry["source"] = source
        if source not in entry["description"]:
            entry["description"] = (entry["description"] + f"\n\nSource: {source}").strip()
    entry = {k: v for k, v in entry.items() if v != "" or k in ("title", "category")}
    before = copy.deepcopy(wb.custom_encyclopedia)
    same = next((e for e in wb.custom_encyclopedia
                 if str(e.get("title", "")).strip().lower() == title.lower()), None)
    if same is not None:
        same.update(entry)
        words = f"Encyclopedia: “{title}” updated"
    else:
        wb.custom_encyclopedia.append(entry)
        words = f"Encyclopedia: “{title}” added under {entry['category']}"

    def undo() -> str:
        wb.custom_encyclopedia = before
        return "The Encyclopedia is as it was."
    return Change(note=words + (f" (source: {source})." if source else "."), undo=undo,
                  changed="world")


# ── Removing ─────────────────────────────────────────────────────────────

def delete_element(project: Any, data: Dict[str, Any]) -> Change:
    from src.ai.chat_actions import element_lists
    etype = (data.get("element_type") or "").strip().lower().replace(" ", "_")
    lists = element_lists(project)
    pools = [(etype, lists[etype])] if etype in lists else list(lists.items())
    name = str(data.get("name") or "").strip()
    for kind, items in pools:
        el = _find(items, name)
        if el is None:
            continue
        word = kind.replace("_", " ")

        def do(items=items, el=el, word=word) -> Change:
            if el not in items:
                return _nothing(f"The {word} “{el.name}” is gone already.")
            at = items.index(el)
            items.remove(el)

            def undo() -> str:
                if el not in items:
                    items.insert(min(at, len(items)), el)
                return f"The {word} “{el.name}” is back."
            return Change(note=f"Removed the {word} “{el.name}”.", undo=undo, changed="world")
        return Change(note="", ask=f"Delete the {word} “{el.name}”?", do=do)
    return _nothing(f"I could not find {('the ' + etype.replace('_', ' ')) if etype else ''} "
                    f"“{name}”.".replace("  ", " "))


# ── Typed requests ───────────────────────────────────────────────────────

_Q = r"[\"'“‘]"
_QE = r"[\"'”’]"
_LIST_RX = re.compile(r"^\s*what\s+(?:else\s+)?(?:can|could)\s+you\s+(?:change|edit|update)\b", re.I)
_RULE_ADD_RX = re.compile(rf"^\s*(?:please\s+)?(?:add|put)\s+{_Q}(?P<w>[^\"'”’]+){_QE}\s+(?:to|on)\s+"
                          r"(?:my|the)\s+(?:do[- ]not[- ]write|don'?t[- ]write|avoid)\s+list\b", re.I)
_RULE_TAKE_RX = re.compile(rf"^\s*(?:please\s+)?(?:remove|take|drop)\s+{_Q}(?P<w>[^\"'”’]+){_QE}\s+"
                           r"(?:from|off)\s+(?:my|the)\s+(?:do[- ]not[- ]write|don'?t[- ]write|avoid)"
                           r"\s+list\b", re.I)
_PROSE_SET_RX = re.compile(r"^\s*(?:please\s+)?set\s+(?:the|my)\s+(?:prose\s+profile'?s?\s+)?"
                           r"(?P<f>tone|style|voice|genre|point\s+of\s+view|pov|comparable\s+authors)"
                           r"\s+to\s+(?P<v>.+?)\s*\.?\s*$", re.I)
_SCENE_ADD_RX = re.compile(rf"^\s*(?:please\s+)?add\s+a\s+(?:new\s+)?scene\s+(?:called|named)\s+{_Q}?"
                           rf"(?P<n>.+?){_QE}?(?:\s+to\s+the\s+video(?:\s+studio)?)?\s*[.!]?\s*$", re.I)
_SCENE_MOVE_RX = re.compile(r"^\s*(?:please\s+)?move\s+the\s+(?P<a>.+?)\s+scene\s+(?P<w>before|after)"
                            r"\s+the\s+(?P<b>.+?)(?:\s+scene)?\s*[.!]?\s*$", re.I)
_TODO_RX = re.compile(r"^\s*(?:please\s+)?add\s+a\s+to-?\s?do(?:\s+item)?(?:\s+to\s+the\s+"
                      r"(?:chapter|plan|planner))?\s*:\s*(?P<t>.+?)\s*$", re.I)
_DESC_RX = re.compile(r"^\s*(?:please\s+)?set\s+(?:the|this)\s+chapter'?s?\s+description\s+to\s*:?"
                      r"\s*(?P<v>.{4,}?)\s*$", re.I)
_TYPES = ("character|faction|place|culture|technology|myth|flora|fauna|historical event|"
          "star system|economy|army|political system|magic system|climate preset")
_DELETE_RX = re.compile(rf"^\s*(?:please\s+)?(?:delete|remove)\s+the\s+(?P<t>{_TYPES})\s+{_Q}?"
                        rf"(?P<n>.+?){_QE}?\s*[.!]?\s*$", re.I)
_GENERATE_RX = re.compile(r"\b(?:generate|make|render)\b.*\b(?:clip|still|video)\b.*\bscene\b|"
                          r"\b(?:generate|make|render)\b.*\bscene'?s?\b.*\b(?:clip|still|video)\b",
                          re.I)


def detect(text: str) -> Optional[Dict[str, Any]]:
    """A clear typed request for one of these changes, or None."""
    t = (text or "").strip()
    if not t or len(t) > 600:
        return None
    if _LIST_RX.search(t):
        return {"kind": "reach_list"}
    if _GENERATE_RX.search(t):
        return {"kind": "reach_generate"}
    m = _RULE_ADD_RX.search(t)
    if m:
        return _one("update_prose_profile", {"add_rules": [m.group("w").strip()]})
    m = _RULE_TAKE_RX.search(t)
    if m:
        return _one("update_prose_profile", {"remove_rules": [m.group("w").strip()]})
    m = _PROSE_SET_RX.match(t)
    if m:
        f = re.sub(r"\s+", "_", m.group("f").lower())
        f = "point_of_view" if f == "pov" else f
        return _one("update_prose_profile", {"set": {f: m.group("v").strip().strip('"“”')}})
    m = _SCENE_ADD_RX.match(t)
    if m:
        return _one("create_scene", {"name": m.group("n").strip()})
    m = _SCENE_MOVE_RX.match(t)
    if m:
        return _one("order_scenes", {"move": m.group("a"), m.group("w").lower(): m.group("b")})
    m = _TODO_RX.match(t)
    if m:
        return _one("update_chapter_plan", {"add_todos": [m.group("t")]})
    m = _DESC_RX.match(t)
    if m:
        return _one("update_chapter_plan", {"description": m.group("v").strip().strip('"“”')})
    m = _DELETE_RX.match(t)
    if m:
        return _one("delete_element", {"element_type": m.group("t").lower(),
                                       "name": m.group("n").strip()})
    return None


def _one(tag: str, data: Dict[str, Any]) -> Dict[str, Any]:
    return {"kind": "reach", "actions": [(tag, data)]}


def what_i_can_change() -> str:
    lines = ["Here is what I can change for you from the chat (ask in your own words, or "
             "agree to a change I propose):", ""]
    for _tag, what, example in TABLE:
        lines.append(f"- {what[0].upper() + what[1:]} (for example: “{example}”)")
    lines += ["", "I also run checks: a critique, the continuity check, the chapter's prose "
              "profile, its outline again, and the world check.",
              "I don't change Settings, models, keys, exports or publishing, delete chapters or "
              "their text, or start generating clips and stills (they are slow and may cost)."]
    return "\n".join(lines)


GENERATE_WORDS = ("I don't start clips or stills from the chat: they are slow and may cost. "
                  "In the Video Studio, choose the scene and press Generate video clip (or "
                  "Generate image still beside it).")
