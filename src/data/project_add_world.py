"""Add a project as a subproject: its people and its world (piece J.13;
subprojects.md, *Add a project as a subproject*).

The writer, 10 Dec: "the main projects worldbuilding, characters, and
encyclopedia are still relevant to each subproject." When another project
is added (J.12, ``project_add``), its characters and world entries are
**offered one by one** in the preview's second step, **People and
world**, and added with the subprojects in the same all-or-nothing step.

* ``offer(source, target)`` → ``WorldPlan``: every character and every
  world entry of the other project (``Entry``), grouped as the Story
  screens group them, each ticked to start, with a line of what it is.
  An entry whose name the project already has (the same kind, the same
  name ignoring case and outer spaces) carries the project's own
  (``mine``) and a choice: **Keep mine** (the default), **Keep both**
  (the other added as "Mara Voss (Harrow Road)") or **Fill in what mine
  lacks** (only fields that are empty in the project's are filled; a
  list gains the items it lacks; nothing holding anything is touched).
  The older text sections of World (``mythology``, ``history`` … with
  their ``*_elements``, and ``custom_sections``) are one entry a
  section: Fill in puts the other's text **after** the project's, under
  "From Harrow Road".
* ``apply(p, added, project_dir, scope_map, plot_maps)`` is called from
  ``project_add._make``: the entries are added with new ids where the
  project's clash, references by id follow (to the added copy, to the
  project's own entry under Keep mine or Fill in, or to the bare name
  when the target was left out), each entry's picture is copied into
  the project's ``images/`` folder under a new name if the name is
  taken (a picture that cannot be found is left out and said), a real
  person's private fields (``kind.json`` ▸ ``"people"``) come with the
  person, and each timeline event added is connected to the new
  subprojects (J.8, ``"timeline"``). ``roll_back`` undoes it in memory
  when the add fails (the files beside the project are put back by
  ``project_add``).
* ``undo_entries`` / ``settle_sides`` / ``undo_done`` / ``undo_failed``
  are called from ``project_add.undo``: an added entry goes only if it
  is as it was added; a filled field is emptied again only if it still
  holds what was filled. What cannot be taken back is listed.

Nothing of the project's own is replaced, and the other project is never
read but from its scratch copy (its pictures are opened only to be
copied). How Characters and World load and save is unchanged. No Qt.
"""

from __future__ import annotations

import copy
import shutil
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

MINE, BOTH, FILL = "mine", "both", "fill"
CHOICES: Tuple[Tuple[str, str], ...] = (
    (MINE, "Keep mine"), (BOTH, "Keep both"), (FILL, "Fill in what mine lacks"))
CHOICE_WORDS = dict(CHOICES)
CHOICE_TIPS = {
    MINE: "Keep mine: nothing is added; its parts simply name this project's own",
    BOTH: "Keep both: the other is added too, with the added project's name after its name",
    FILL: ("Fill in what mine lacks: only fields that are empty in this project's are filled; "
           "nothing that holds anything is changed"),
}

CHARACTERS = "characters"
ENCYCLOPEDIA = "custom_encyclopedia"
LEGACY = "legacy"
CUSTOM = "custom_sections"

# The World screen's sections, in its order (comprehensive_worldbuilding_widget).
WORLD_LISTS: Tuple[Tuple[str, str], ...] = (
    ("factions", "Factions"),
    ("star_systems", "Star Systems"),
    ("stars", "Star Systems"),
    ("historical_events", "History & Timeline"),
    ("armies", "Military"),
    ("economies", "Economy"),
    ("hierarchies", "Power Hierarchies"),
    ("political_systems", "Politics"),
    ("government_systems", "Government"),
    ("justice_systems", "Justice"),
    ("service_systems", "Services"),
    ("myths", "Mythology"),
    ("technologies", "Technology"),
    ("magic_systems", "Magic Systems"),
    ("climate_presets", "Climate Presets"),
    ("flora", "Flora"),
    ("fauna", "Fauna"),
    ("cultures", "Culture"),
    ("places", "Places & Landmarks"),
    ("maps", "Maps"),
)
LEGACY_SECTIONS: Tuple[str, ...] = ("mythology", "planets", "climate", "history", "politics",
                                    "military", "economy", "power_hierarchy")
CHARACTERS_GROUP = "Characters"
ENCYCLOPEDIA_GROUP = "Encyclopedia"
LEGACY_GROUP = "Older world notes"
# Every list of WorldBuilding is offered above; none is left behind. A list
# added to the model later must be named in one or the other (a test walks
# the model).
WORLD_NOT_BROUGHT: Tuple[str, ...] = ()
# Character's lists and mappings, each filled item by item (Fill in).
CHARACTER_LISTS: Tuple[str, ...] = ("social_network", "personality_traits", "love_interests",
                                    "personality_arc")
NEVER_FILLED = ("id", "name", "created_at", "updated_at")
# A systems' entry has no name of its own: it is its faction's.
SYSTEMS = {"political_systems": "Politics", "government_systems": "Government",
           "justice_systems": "Justice", "service_systems": "Services"}

# Fields that hold another entry's id (or its name). Walked in every
# nested part of an entry.
REF_FIELDS = frozenset((
    "allies", "enemies", "faction_id", "faction", "trade_partners", "embargoes", "produced_by",
    "consumed_by", "factions_with_access", "inventor_faction", "prerequisites",
    "controlling_faction", "contested_by", "historical_owners", "connected_places",
    "species_present", "historical_events", "factions_involved", "related_events",
    "associated_factions", "neighboring_cultures", "species_id", "linked_elements",
    "associated_characters", "character_id", "notable_inhabitants", "planet_id",
    "native_planets", "associated_planets", "related_traditions", "related_languages",
    "flora_species", "fauna_species", "factions", "primary_star", "companion_stars",
    "planet_ids"))
CHAPTER_REF_FIELDS = frozenset(("chapter_id", "scenes_set_here"))
LINE_FIELDS = ("description", "significance", "summary", "story", "backstory", "personality",
               "want", "structure", "purpose", "origin", "content", "notes")


# ── The plan ───────────────────────────────────────────────────────────

@dataclass
class Entry:
    """One character, world entry, encyclopedia entry or older section of
    the other project, as offered."""
    kind: str                 # CHARACTERS, a WorldBuilding list, ENCYCLOPEDIA, LEGACY or CUSTOM
    key: str                  # its id; an encyclopedia entry's index; a section's name
    name: str
    line: str
    keep: bool = True
    mine: Optional[str] = None      # the project's own of that name (id, index or section)
    mine_name: str = ""
    mine_line: str = ""
    choice: str = MINE

    @property
    def clash(self) -> bool:
        return self.mine is not None

    def choices(self) -> Tuple[Tuple[str, str], ...]:
        if self.kind in (LEGACY, CUSTOM):          # a section has no second name
            return tuple(c for c in CHOICES if c[0] != BOTH)
        return CHOICES


@dataclass
class WorldPlan:
    source_name: str
    entries: List[Entry] = field(default_factory=list)
    real_source: bool = False       # the other project's people are real
    sources_file: bool = False      # it has a sources list (F.7)
    interviews_file: bool = False   # it has interviews brought in (Z.9): they stay behind too

    def groups(self) -> List[Tuple[str, List[Entry]]]:
        out: Dict[str, List[Entry]] = {}
        for e in self.entries:
            out.setdefault(group_of(e.kind), []).append(e)
        return list(out.items())

    def clashes(self) -> List[Entry]:
        return [e for e in self.entries if e.clash]

    def set_all(self, choice: str) -> None:
        """"For all with the same name": each still changeable one by one."""
        for e in self.clashes():
            if choice in dict(e.choices()):
                e.choice = choice

    def kept(self) -> List[Entry]:
        return [e for e in self.entries if e.keep]


def group_of(kind: str) -> str:
    if kind == CHARACTERS:
        return CHARACTERS_GROUP
    if kind == ENCYCLOPEDIA:
        return ENCYCLOPEDIA_GROUP
    if kind in (LEGACY, CUSTOM):
        return LEGACY_GROUP
    return dict(WORLD_LISTS).get(kind, kind)


def _norm(name: Any) -> str:
    return str(name or "").strip().lower()


def _short(text: Any, n: int = 110) -> str:
    text = " ".join(str(text or "").split())
    return text if len(text) <= n else text[: n - 1].rstrip() + "…"


def _value(v: Any) -> str:
    return str(getattr(v, "value", v) or "")


def _line(obj: Any) -> str:
    """One line of what an entry is: its type and the start of its words."""
    bits: List[str] = []
    for name in type(obj).model_fields:
        if name.endswith("_type") or name == "character_type":
            v = _value(getattr(obj, name, ""))
            if v and v not in bits:
                bits.append(v.replace("_", " "))
            break
    for name in LINE_FIELDS:
        v = getattr(obj, name, None)
        if isinstance(v, str) and v.strip():
            bits.append(_short(v, 90))
            break
    return " · ".join(bits) or "No details yet"


def _faction_names(wb: Any) -> Dict[str, str]:
    return {f.id: f.name for f in wb.factions}


def name_of(kind: str, obj: Any, wb: Any) -> str:
    """An entry's name; a system is named by its faction."""
    if kind in SYSTEMS:
        fid = getattr(obj, "faction_id", "") or ""
        faction = _faction_names(wb).get(fid, fid)
        return f"{SYSTEMS[kind]}: {faction}" if faction else SYSTEMS[kind]
    if kind == ENCYCLOPEDIA:
        return str(obj.get("title") or "").strip() or "Untitled entry"
    return str(getattr(obj, "name", "") or "").strip() or "Unnamed"


def _items(project: Any, kind: str) -> List[Any]:
    if kind == CHARACTERS:
        return list(project.characters)
    return list(getattr(project.worldbuilding, kind))


def _section_empty(wb: Any, section: str) -> bool:
    return not (getattr(wb, section) or "").strip() and not getattr(wb, f"{section}_elements")


def _section_line(wb: Any, section: str) -> str:
    text = (getattr(wb, section) or "").strip()
    n = len(getattr(wb, f"{section}_elements"))
    bits = [_short(text, 90)] if text else []
    if n:
        bits.append(f"{n} item{'s' if n != 1 else ''}")
    return " · ".join(bits)


def section_label(section: str) -> str:
    return section.replace("_", " ").capitalize()


def offer(source: Any, target: Any) -> WorldPlan:
    """Everything of the other project's people and world, as the preview
    offers it. Nothing is made."""
    from src.models import project_kind as pk
    name = (source.name or "").strip() or Path(str(source.project_path)).stem
    wp = WorldPlan(source_name=name)
    try:
        wp.real_source = bool(pk.real_people(source))
    except Exception:
        wp.real_source = False
    try:
        from src.data import sources_store
        wp.sources_file = sources_store.has_any(source)
    except Exception:
        wp.sources_file = False
    try:
        from src.data import interviews
        wp.interviews_file = interviews.has_any(source)
    except Exception:
        wp.interviews_file = False
    swb, twb = source.worldbuilding, target.worldbuilding
    for kind in (CHARACTERS,) + tuple(k for k, _g in WORLD_LISTS):
        mine = {}
        for obj in _items(target, kind):
            mine.setdefault(_norm(name_of(kind, obj, twb)), obj)
        for obj in _items(source, kind):
            n = name_of(kind, obj, swb)
            e = Entry(kind=kind, key=str(obj.id), name=n, line=_line(obj))
            same = mine.get(_norm(n))
            if same is not None:
                e.mine, e.mine_name, e.mine_line = str(same.id), name_of(kind, same, twb), \
                    _line(same)
            wp.entries.append(e)
    mine_titles = {}
    for i, d in enumerate(twb.custom_encyclopedia):
        mine_titles.setdefault(_norm(name_of(ENCYCLOPEDIA, d, twb)), (i, d))
    for i, d in enumerate(source.worldbuilding.custom_encyclopedia):
        if not isinstance(d, dict):
            continue
        n = name_of(ENCYCLOPEDIA, d, swb)
        e = Entry(kind=ENCYCLOPEDIA, key=str(i), name=n,
                  line=_short(d.get("category") or d.get("content") or "", 90) or "An entry")
        same = mine_titles.get(_norm(n))
        if same is not None:
            e.mine, e.mine_name = str(same[0]), name_of(ENCYCLOPEDIA, same[1], twb)
            e.mine_line = _short(same[1].get("category") or same[1].get("content") or "", 90)
        wp.entries.append(e)
    for section in LEGACY_SECTIONS:
        if _section_empty(swb, section):
            continue
        e = Entry(kind=LEGACY, key=section, name=section_label(section),
                  line=_section_line(swb, section))
        if not _section_empty(twb, section):
            e.mine, e.mine_name, e.mine_line = section, e.name, _section_line(twb, section)
        wp.entries.append(e)
    for key, text in swb.custom_sections.items():
        if not (text or "").strip():
            continue
        e = Entry(kind=CUSTOM, key=key, name=key, line=_short(text, 90))
        mine_text = twb.custom_sections.get(key)
        if (mine_text or "").strip():
            e.mine, e.mine_name, e.mine_line = key, key, _short(mine_text, 90)
        wp.entries.append(e)
    return wp


# ── Fill in what mine lacks ────────────────────────────────────────────

def is_empty(v: Any) -> bool:
    """None, text of spaces only, an empty list or mapping. A number, a
    yes/no or a chosen type is never empty."""
    if v is None:
        return True
    if isinstance(v, str):
        return not v.strip()
    if isinstance(v, (list, dict, tuple)):
        return not v
    return False


def _dump(v: Any) -> Any:
    from pydantic import BaseModel
    if isinstance(v, BaseModel):
        return v.model_dump(mode="json")
    if isinstance(v, list):
        return [_dump(i) for i in v]
    if isinstance(v, dict):
        return {k: _dump(i) for k, i in v.items()}
    return getattr(v, "value", v)


def _has_item(items: List[Any], item: Any) -> bool:
    d = _dump(item)
    if isinstance(item, str):
        return any(isinstance(i, str) and i.strip() == item.strip() for i in items)
    n = _norm(getattr(item, "name", "") or (item.get("name") if isinstance(item, dict) else ""))
    iid = getattr(item, "id", None)
    for i in items:
        if _dump(i) == d:
            return True
        if iid is not None and getattr(i, "id", None) == iid:
            return True
        if n and _norm(getattr(i, "name", "")) == n:
            return True
    return False


def fill_plan(mine: Any, theirs: Any) -> Dict[str, Any]:
    """{field: the value it would hold} for each field Fill in changes."""
    out: Dict[str, Any] = {}
    for name in type(mine).model_fields:
        if name in NEVER_FILLED:
            continue
        a, b = getattr(mine, name), getattr(theirs, name)
        if is_empty(b):
            continue
        if is_empty(a):
            out[name] = copy.deepcopy(b)
        elif isinstance(a, list) and isinstance(b, list):
            extra = [copy.deepcopy(i) for i in b if not _has_item(a, i)]
            if extra:
                out[name] = copy.deepcopy(a) + extra
        elif isinstance(a, dict) and isinstance(b, dict):
            extra = {k: copy.deepcopy(v) for k, v in b.items()
                     if k not in a or is_empty(a.get(k))}
            if extra:
                out[name] = {**copy.deepcopy(a), **extra}
    return out


def field_words(name: str) -> str:
    return name.replace("_", " ")


def fills_for(p: Any, e: Entry) -> List[str]:
    """The fields Fill in would fill for one entry (for the preview)."""
    if not e.clash:
        return []
    source, target = p.source, p.target
    if e.kind == LEGACY:
        return [section_label(e.key)]
    if e.kind == CUSTOM:
        return [e.key]
    if e.kind == ENCYCLOPEDIA:
        try:
            a = target.worldbuilding.custom_encyclopedia[int(e.mine)]
            b = source.worldbuilding.custom_encyclopedia[int(e.key)]
        except (ValueError, IndexError):
            return []
        return [k for k, v in b.items() if not is_empty(v) and is_empty(a.get(k))]
    a = _find(_items(target, e.kind), e.mine)
    b = _find(_items(source, e.kind), e.key)
    if a is None or b is None:
        return []
    return [field_words(k) for k in fill_plan(a, b)]


def _find(items: List[Any], iid: Optional[str]) -> Optional[Any]:
    return next((i for i in items if str(getattr(i, "id", "")) == str(iid)), None)


def secret_stays(p: Any) -> bool:
    """A real person's secret is left out: the other project's people are
    real and this one, with what is being added, would not keep a secret
    from a model (G.19)."""
    wp = getattr(p, "world", None)
    if wp is None or not wp.real_source:
        return False
    from src.models import project_kind as pk
    try:
        if pk.real_people(p.target):
            return False
    except Exception:
        return False
    return not any(part.kind in pk.ALWAYS_TRUE for part in p.kept())


# ── The add ────────────────────────────────────────────────────────────

@dataclass
class Fill:
    kind: str
    ident: str                # the entry's id, a section's name, an encyclopedia entry's index
    field: str
    before: Any
    after: Any
    name: str = ""


@dataclass
class WorldAdded:
    """What the people and world step made, for Undo."""
    added: List[Tuple[str, str, Any, str]] = field(default_factory=list)  # kind, id, dump, name
    encyclopedia: List[Dict[str, str]] = field(default_factory=list)
    fills: List[Fill] = field(default_factory=list)
    files: Dict[str, str] = field(default_factory=dict)   # copied picture → the entry's id
    events: List[str] = field(default_factory=list)       # timeline events added
    event_ids: Dict[str, str] = field(default_factory=dict)  # PC.5: the other's event id → the added one's
    element_ids: Dict[str, str] = field(default_factory=dict)  # PC.7: "<kind>:<old id>" → the added one's
    people: Dict[str, Dict[str, Any]] = field(default_factory=dict)        # new id → entry
    people_fills: Dict[str, Dict[str, Any]] = field(default_factory=dict)  # id → {key: value}
    missing_pictures: List[str] = field(default_factory=list)
    secrets_left: List[str] = field(default_factory=list)
    before: Optional[Tuple[Any, Any]] = None              # (worldbuilding, characters) objects
    undo_before: Optional[Tuple[Any, Any]] = None
    kept: List[str] = field(default_factory=list)          # what an Undo could not take back
    removed_ids: List[str] = field(default_factory=list)
    kept_fills: set = field(default_factory=set)          # entries whose filled field was kept

    def counts(self) -> Tuple[int, int, int]:
        chars = sum(1 for k, *_r in self.added if k == CHARACTERS)
        return chars, len(self.added) - chars + len(self.encyclopedia), len(self.fills)


def _taken(project: Any) -> set:
    ids = {str(c.id) for c in project.characters}
    for kind, _g in WORLD_LISTS:
        ids |= {str(getattr(o, "id", "")) for o in getattr(project.worldbuilding, kind)}
    ids.discard("")
    return ids


def _fresh(taken: set) -> str:
    while True:
        new = uuid.uuid4().hex[:8]
        if new not in taken:
            return new


_SAME = object()


def _walk(obj: Any, fn: Callable[[Any, str, Any], Any]) -> None:
    """``fn(owner, field name, value)`` for every field of an entry and of
    each part inside it; a returned value other than ``_SAME`` replaces it."""
    from pydantic import BaseModel
    if not isinstance(obj, BaseModel):
        return
    for name in type(obj).model_fields:
        v = getattr(obj, name)
        new = fn(obj, name, v)
        if new is not _SAME:
            object.__setattr__(obj, name, new)
            v = new
        if isinstance(v, BaseModel):
            _walk(v, fn)
        elif isinstance(v, list):
            for i in v:
                _walk(i, fn)


def _remap(obj: Any, ids: Dict[str, str], chapters: Dict[str, str]) -> None:
    def fn(_owner, name, v):
        table = ids if name in REF_FIELDS else chapters if name in CHAPTER_REF_FIELDS else None
        if table is None:
            return _SAME
        if isinstance(v, str) and v in table:
            return table[v]
        if isinstance(v, list) and any(isinstance(i, str) and i in table for i in v):
            return [table.get(i, i) if isinstance(i, str) else i for i in v]
        return _SAME
    _walk(obj, fn)


def _unique_name(name: str, taken: set, project_name: str) -> str:
    base = f"{name} ({project_name})" if project_name else name
    out, n = base, 2
    while _norm(out) in taken:
        out, n = f"{base} {n}", n + 1
    return out


class _Pictures:
    """Each entry's picture copied into the project's ``images`` folder
    under a new name if the name is taken; one that cannot be found is
    left out and said."""

    def __init__(self, original_dir: Path, project_dir: Path, rec: WorldAdded):
        self.original_dir, self.project_dir, self.rec = original_dir, project_dir, rec

    def one(self, value: Any, kind: str, owner_id: str, owner_name: str) -> Optional[str]:
        """The copied picture's path; None when there is none to copy."""
        if not isinstance(value, str) or not value.strip():
            return None
        src = Path(value)
        if not src.is_absolute():
            src = self.original_dir / value
        if not src.is_file():
            if owner_name not in self.rec.missing_pictures:
                self.rec.missing_pictures.append(owner_name)
            return None
        folder = self.project_dir / "images" / ("characters" if kind == CHARACTERS else "world")
        folder.mkdir(parents=True, exist_ok=True)
        dest, n = folder / src.name, 2
        while dest.exists():
            dest, n = folder / f"{src.stem} {n}{src.suffix}", n + 1
        from src.data import project_add as pa
        pa._copy_file(src, dest)                      # noqa: SLF001 — never over a file
        self.rec.files[str(dest)] = owner_id
        return str(dest)

    def copy(self, obj: Any, kind: str, owner_id: str, owner_name: str) -> None:
        def fn(owner, name, v):
            if not name.endswith("image_path") or not isinstance(v, str) or not v.strip():
                return _SAME
            new = self.one(v, kind, owner_id, owner_name)
            if new is not None:
                return new
            return "" if type(owner).model_fields[name].default == "" else None
        _walk(obj, fn)


def apply(p: Any, added: Any, project_dir: Path, scope_map: Dict[str, str],
          plot_maps: Dict[str, Dict[str, str]]) -> None:
    """Add the ticked people and world entries (called inside
    ``project_add._make``; a failure is rolled back there)."""
    wp = getattr(p, "world", None)
    if wp is None:
        return
    target, source = p.target, p.source
    rec = WorldAdded()
    added.world = rec
    rec.before = (target.worldbuilding, target.characters)
    wb = target.worldbuilding.model_copy(deep=True)
    chars = [c.model_copy(deep=True) for c in target.characters]
    swb = source.worldbuilding
    lists: Dict[str, List[Any]] = {CHARACTERS: chars}
    for kind, _g in WORLD_LISTS:
        lists[kind] = getattr(wb, kind)
    withhold = secret_stays(p)
    # ids: the added copy's, the project's own (Keep mine, Fill in), the bare name (left out)
    taken = _taken(target)
    ids: Dict[str, str] = {}
    model_entries = [e for e in wp.entries if e.kind not in (ENCYCLOPEDIA, LEGACY, CUSTOM)]
    for e in model_entries:
        if not e.keep:
            ids[e.key] = e.name
        elif e.clash and e.choice in (MINE, FILL):
            ids[e.key] = e.mine
        else:
            new = e.key if e.key not in taken else _fresh(taken)
            taken.add(new)
            ids[e.key] = new
    chapters = {old: new for (_s, old), new in added.chapter_ids.items()}
    pictures = _Pictures(Path(p.source_file).parent, project_dir, rec)
    names_taken: Dict[str, set] = {k: {_norm(name_of(k, o, wb)) for o in v}
                                   for k, v in lists.items()}
    for e in model_entries:
        if not e.keep or (e.clash and e.choice == MINE):
            continue
        theirs = _find(_items(source, e.kind), e.key)
        if theirs is None:
            continue
        obj = theirs.model_copy(deep=True)
        _remap(obj, ids, chapters)
        if e.clash and e.choice == FILL:
            mine = _find(lists[e.kind], e.mine)
            if mine is None:
                continue
            if e.kind == CHARACTERS and withhold:
                obj.secret = ""
            for name, value in fill_plan(mine, obj).items():
                before = copy.deepcopy(getattr(mine, name))
                if name.endswith("image_path"):
                    value = pictures.one(value, e.kind, str(mine.id), e.mine_name)
                    if value is None:
                        continue
                elif isinstance(value, list):
                    for item in value[len(before or []):]:
                        pictures.copy(item, e.kind, str(mine.id), e.mine_name)
                setattr(mine, name, value)
                rec.fills.append(Fill(e.kind, str(mine.id), name, before,
                                      copy.deepcopy(getattr(mine, name)), e.mine_name))
            continue
        obj.id = ids[e.key]
        if e.clash and e.choice == BOTH and e.kind not in SYSTEMS:
            obj.name = _unique_name(obj.name, names_taken[e.kind], wp.source_name)
        names_taken[e.kind].add(_norm(name_of(e.kind, obj, wb)))
        if e.kind == CHARACTERS and withhold and (obj.secret or "").strip():
            obj.secret = ""
            rec.secrets_left.append(obj.name)
        pictures.copy(obj, e.kind, obj.id, name_of(e.kind, obj, wb))
        lists[e.kind].append(obj)
        rec.added.append((e.kind, str(obj.id), _dump(obj), name_of(e.kind, obj, wb)))
        rec.element_ids[f"{e.kind}:{e.key}"] = str(obj.id)   # PC.7: its changes at points follow
        if e.kind == "historical_events":
            rec.events.append(str(obj.id))
            rec.event_ids[str(e.key)] = str(obj.id)      # PC.5: its point of change follows
    _encyclopedia(wp, swb, wb, rec)
    _sections(wp, swb, wb, rec)
    target.worldbuilding, target.characters = wb, chars
    _people(p, rec, ids, withhold)
    _timeline(p, added, rec, ids, scope_map, plot_maps)


def _encyclopedia(wp: WorldPlan, swb: Any, wb: Any, rec: WorldAdded) -> None:
    taken = {_norm(name_of(ENCYCLOPEDIA, d, wb)) for d in wb.custom_encyclopedia}
    for e in wp.entries:
        if e.kind != ENCYCLOPEDIA or not e.keep or (e.clash and e.choice == MINE):
            continue
        try:
            theirs = dict(swb.custom_encyclopedia[int(e.key)])
        except (ValueError, IndexError):
            continue
        if e.clash and e.choice == FILL:
            try:
                i = int(e.mine)
                mine = wb.custom_encyclopedia[i]
            except (ValueError, IndexError):
                continue
            extra = {k: v for k, v in theirs.items() if not is_empty(v) and is_empty(mine.get(k))}
            if extra:
                after = {**mine, **extra}
                rec.fills.append(Fill(ENCYCLOPEDIA, str(i), "", dict(mine), dict(after),
                                      e.mine_name))
                wb.custom_encyclopedia[i] = after
            continue
        if e.clash and e.choice == BOTH:
            theirs["title"] = _unique_name(e.name, taken, wp.source_name)
        taken.add(_norm(theirs.get("title")))
        wb.custom_encyclopedia.append(theirs)
        rec.encyclopedia.append(dict(theirs))


def _sections(wp: WorldPlan, swb: Any, wb: Any, rec: WorldAdded) -> None:
    heading = f"From {wp.source_name}"
    for e in wp.entries:
        if e.kind not in (LEGACY, CUSTOM) or not e.keep or (e.clash and e.choice == MINE):
            continue
        if e.kind == CUSTOM:
            mine = wb.custom_sections.get(e.key)
            theirs = swb.custom_sections.get(e.key) or ""
            after = theirs if is_empty(mine) else f"{mine.rstrip()}\n\n{heading}\n{theirs}"
            sections = dict(wb.custom_sections)
            sections[e.key] = after
            rec.fills.append(Fill(CUSTOM, e.key, e.key, mine, after, e.key))
            wb.custom_sections = sections
            continue
        section = e.key
        mine, theirs = getattr(wb, section) or "", getattr(swb, section) or ""
        if theirs.strip():
            after = theirs if not mine.strip() else f"{mine.rstrip()}\n\n{heading}\n{theirs}"
            rec.fills.append(Fill(LEGACY, section, section, mine, after, e.name))
            setattr(wb, section, after)
        el = f"{section}_elements"
        a, b = getattr(wb, el), getattr(swb, el)
        extra = {k: v for k, v in b.items() if k not in a or is_empty(a.get(k))}
        if extra:
            after = {**a, **extra}
            rec.fills.append(Fill(LEGACY, section, el, dict(a), dict(after), e.name))
            setattr(wb, el, after)


def _people(p: Any, rec: WorldAdded, ids: Dict[str, str], withhold: bool) -> None:
    """A person's private fields (``kind.json`` ▸ ``"people"``: role, on the
    record, how to say the name, asked for comment) come with the person.
    A linked source stays behind with the sources list."""
    from src.data import project_add as pa, runtime
    people = pa._source_side(p.source, "kind").get("people")          # noqa: SLF001
    if not isinstance(people, dict):
        return
    target = p.target
    current = runtime.load(target).get("people")
    current = current if isinstance(current, dict) else {}
    adds: Dict[str, Dict[str, Any]] = {}
    fills: Dict[str, Dict[str, Any]] = {}
    added_chars = {cid for kind, cid, *_r in rec.added if kind == CHARACTERS}
    filled_chars = {f.ident for f in rec.fills if f.kind == CHARACTERS}
    for e in p.world.entries:
        if e.kind != CHARACTERS or not e.keep:
            continue
        entry = people.get(e.key)
        if not isinstance(entry, dict):
            continue
        entry = {k: copy.deepcopy(v) for k, v in entry.items() if k != "source"}
        if not entry:
            continue
        new = ids.get(e.key)
        if new in added_chars:
            adds[new] = entry
        elif e.clash and e.choice == FILL:
            mine = current.get(e.mine) if isinstance(current.get(e.mine), dict) else {}
            extra = {k: v for k, v in entry.items() if is_empty(mine.get(k))}
            if extra:
                fills[e.mine] = extra
                filled_chars.add(e.mine)
    if not adds and not fills:
        return
    failed: List[str] = []

    def change(data):
        part = data.get("people", {})
        if not isinstance(part, dict):
            failed.append("people")
            return
        part = dict(part)
        for cid, entry in adds.items():
            part[cid] = entry
        for cid, extra in fills.items():
            part[cid] = {**(part.get(cid) if isinstance(part.get(cid), dict) else {}), **extra}
        data["people"] = part
    runtime._update(target, change)                     # noqa: SLF001
    if failed:
        from src.data.project_add import AddFailed
        raise AddFailed("the people's details could not be saved beside the project")
    rec.people, rec.people_fills = adds, fills


def _timeline(p: Any, added: Any, rec: WorldAdded, ids: Dict[str, str],
              scope_map: Dict[str, str], plot_maps: Dict[str, Dict[str, str]]) -> None:
    """Each timeline event added is connected to the new subprojects: the
    other project's own connections where it had them (to the subprojects
    and plot items brought), else to every new subproject (J.8)."""
    if not rec.events or not added.scopes:
        return
    from src.data import project_add as pa, subproject_store, timeline_links
    raw = pa._source_side(p.source, "subprojects").get("timeline")    # noqa: SLF001
    raw = raw if isinstance(raw, dict) else {}
    back = {new: old for old, new in ids.items()}
    conns: Dict[str, List[Dict[str, str]]] = {}
    for eid in rec.events:
        out: List[Dict[str, str]] = []
        for c in raw.get(back.get(eid, eid)) or []:
            if not isinstance(c, dict) or c.get("scope") not in scope_map:
                continue
            new = {"scope": scope_map[c["scope"]]}
            m = plot_maps.get(c["scope"], plot_maps.get("main", {}))
            for k in ("event", "subplot"):
                if isinstance(c.get(k), str) and c[k]:
                    new[k] = m.get(c[k], c[k])
            if new not in out:
                out.append(new)
        if not out:
            out = [{"scope": sid} for sid in added.scopes]
        conns[eid] = out

    def fn(data):
        tl = data.get(timeline_links.KEY, {})
        if not isinstance(tl, dict):
            return False
        tl = dict(tl)
        for eid, entries in conns.items():
            tl[eid] = list(tl.get(eid) or []) + entries
        data[timeline_links.KEY] = tl
    if not subproject_store.change(p.target, fn):
        from src.data.project_add import AddFailed
        raise AddFailed("the timeline's connections could not be saved beside the project")
    timeline_links._forget(p.target)                    # noqa: SLF001


def roll_back(target: Any, added: Any) -> None:
    """The add failed: the project's own people and world back as they were
    (the files beside it are put back by ``project_add``), and the pictures
    copied removed."""
    rec = getattr(added, "world", None)
    if rec is None:
        return
    if rec.before is not None:
        target.worldbuilding, target.characters = rec.before
    _remove_files(list(rec.files))
    try:
        from src.data import timeline_links
        timeline_links._forget(target)                  # noqa: SLF001
    except Exception:
        pass


def _remove_files(paths: List[str]) -> None:
    for f in paths:
        try:
            Path(f).unlink()
        except FileNotFoundError:
            pass
        except OSError as e:
            print(f"[project add] could not remove {Path(f).name}: {e}")


# ── Undo ───────────────────────────────────────────────────────────────

def undo_entries(project: Any, added: Any) -> List[str]:
    """Take out what was added and empty what was filled, only where it is
    as the add left it. Returns what was kept, a line each. In memory; the
    caller saves (and calls ``undo_failed`` if the save fails)."""
    rec = getattr(added, "world", None)
    if rec is None:
        return []
    rec.undo_before = (project.worldbuilding, project.characters)
    wb = project.worldbuilding.model_copy(deep=True)
    chars = [c.model_copy(deep=True) for c in project.characters]
    lists: Dict[str, List[Any]] = {CHARACTERS: chars}
    for kind, _g in WORLD_LISTS:
        lists[kind] = getattr(wb, kind)
    kept: List[str] = []
    rec.removed_ids, rec.kept_fills = [], set()
    for f in reversed(rec.fills):
        if f.kind == ENCYCLOPEDIA:
            i = next((n for n, d in enumerate(wb.custom_encyclopedia) if d == f.after), None)
            if i is None:
                kept.append(f"{f.name}: what was filled in")
            else:
                wb.custom_encyclopedia[i] = dict(f.before)
            continue
        if f.kind == CUSTOM:
            if wb.custom_sections.get(f.ident) == f.after:
                sections = dict(wb.custom_sections)
                if f.before is None:
                    sections.pop(f.ident, None)
                else:
                    sections[f.ident] = f.before
                wb.custom_sections = sections
            else:
                kept.append(f"{f.name}: the text added after it")
            continue
        if f.kind == LEGACY:
            if _dump(getattr(wb, f.field)) == _dump(f.after):
                setattr(wb, f.field, copy.deepcopy(f.before))
            else:
                kept.append(f"{f.name}: the text added after it")
            continue
        obj = _find(lists[f.kind], f.ident)
        if obj is None:
            continue
        if _dump(getattr(obj, f.field)) == _dump(f.after):
            setattr(obj, f.field, copy.deepcopy(f.before))
        else:
            kept.append(f"{f.name}: {field_words(f.field)}")
            rec.kept_fills.add(f.ident)
    for kind, iid, dump, name in rec.added:
        items = lists[kind]
        obj = _find(items, iid)
        if obj is None:
            continue
        if _dump(obj) == dump:
            items.remove(obj)
            rec.removed_ids.append(iid)
        else:
            kept.append(name)
    for d in rec.encyclopedia:
        if d in wb.custom_encyclopedia:
            wb.custom_encyclopedia.remove(d)
        elif not any(_norm(x.get("title")) == _norm(d.get("title"))
                     for x in wb.custom_encyclopedia):
            continue
        else:
            kept.append(str(d.get("title") or "An entry"))
    project.worldbuilding, project.characters = wb, chars
    rec.kept = kept
    return kept


def settle_sides(project: Any, added: Any) -> None:
    """After the files beside the project were put back (or what the add put
    in them taken out): the people and timeline connections of what was
    kept are there, those of what went are not."""
    rec = getattr(added, "world", None)
    if rec is None:
        return
    gone = set(rec.removed_ids)
    if rec.people or rec.people_fills:
        from src.data import runtime

        def change(data):
            part = data.get("people")
            part = dict(part) if isinstance(part, dict) else {}
            for cid, entry in rec.people.items():
                if cid in gone:
                    if part.get(cid) == entry:
                        part.pop(cid, None)
                elif cid not in part:
                    part[cid] = copy.deepcopy(entry)
            for cid, extra in rec.people_fills.items():
                entry = part.get(cid)
                if isinstance(entry, dict) and cid not in rec.kept_fills:
                    entry = dict(entry)
                    for k, v in extra.items():
                        if entry.get(k) == v:
                            entry.pop(k, None)
                    if entry:
                        part[cid] = entry
                    else:
                        part.pop(cid, None)
            if part:
                data["people"] = part
            else:
                data.pop("people", None)
        runtime._update(project, change)                # noqa: SLF001
    if rec.events:
        from src.data import subproject_store, timeline_links
        scopes = set(getattr(added, "scopes", []) or [])

        def fn(data):
            tl = data.get(timeline_links.KEY)
            tl = dict(tl) if isinstance(tl, dict) else {}
            for eid in rec.events:
                if eid in gone:
                    tl.pop(eid, None)
                elif eid in tl:
                    left = [c for c in tl[eid]
                            if not (isinstance(c, dict) and c.get("scope") in scopes)]
                    if left:
                        tl[eid] = left
                    else:
                        tl.pop(eid)
            if tl:
                data[timeline_links.KEY] = tl
            else:
                data.pop(timeline_links.KEY, None)
        subproject_store.change(project, fn)
        timeline_links._forget(project)                 # noqa: SLF001


def undo_failed(project: Any, added: Any) -> None:
    rec = getattr(added, "world", None)
    if rec is not None and rec.undo_before is not None:
        project.worldbuilding, project.characters = rec.undo_before


def undo_done(project: Any, added: Any) -> None:
    """The Undo was saved: the pictures copied for what went, and for a
    filled picture taken back, are removed."""
    rec = getattr(added, "world", None)
    if rec is None:
        return
    gone = set(rec.removed_ids)
    still = set()
    for c in project.characters:
        still |= _pictures_of(c)
    for kind, _g in WORLD_LISTS:
        for o in getattr(project.worldbuilding, kind):
            still |= _pictures_of(o)
    _remove_files([f for f, owner in rec.files.items() if owner in gone or f not in still])


def _pictures_of(obj: Any) -> set:
    out: set = set()

    def fn(_o, name, v):
        if name.endswith("image_path") and isinstance(v, str) and v:
            out.add(v)
        return _SAME
    _walk(obj, fn)
    return out


def kept_sentence(added: Any) -> str:
    rec = getattr(added, "world", None)
    if rec is None or not rec.kept:
        return ""
    return (" Kept, as they changed since they were added: " + "; ".join(rec.kept) + ".")


def summary(added: Any) -> str:
    """", with 4 characters and 12 world entries; 2 filled in" for the status bar."""
    rec = getattr(added, "world", None)
    if rec is None:
        return ""
    chars, world, filled = rec.counts()
    bits = []
    if chars:
        bits.append(f"{chars} character{'s' if chars != 1 else ''}")
    if world:
        bits.append(f"{world} world entr{'ies' if world != 1 else 'y'}")
    out = f", with {' and '.join(bits)}" if bits else ""
    if filled:
        out += f" ({filled} field{'s' if filled != 1 else ''} filled in)"
    if rec.missing_pictures:
        out += f". Pictures not found, left out: {', '.join(rec.missing_pictures)}"
    return out


# ── The World screen's own fields ──────────────────────────────────────

# What the World screen does not show, and so does not give back
# (``ComprehensiveWorldBuildingWidget.get_data``): the older text sections,
# their items, the custom sections and the stars outside a star system.
UNSHOWN: Tuple[str, ...] = LEGACY_SECTIONS + tuple(f"{s}_elements" for s in LEGACY_SECTIONS) \
    + (CUSTOM, "stars")


def keep_unshown(gathered: Any, current: Any) -> Any:
    """``gathered`` (the World screen's) with what the screen does not show
    taken from ``current`` (the project's), so gathering loses nothing."""
    if current is None:
        return gathered
    for name in UNSHOWN:
        if is_empty(getattr(gathered, name)) and not is_empty(getattr(current, name)):
            setattr(gathered, name, copy.deepcopy(getattr(current, name)))
    return gathered
