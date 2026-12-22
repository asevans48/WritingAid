"""Add a project as a subproject: the writing, the plans, the plot (piece
J.12; subprojects.md, *Add a project as a subproject*).

The writer chose "Yes, as a copy": another ``.writerproj`` is copied into
the open project as new subprojects, a preview first, and **the other
project is never changed**.

* ``read(path, target)`` copies the other project's file and its writing
  (the project file, ``chapters/``, ``subprojects/`` but its archive, the
  files its chapters name, and its ``.kind.json``, ``.plots.json`` and
  ``.subprojects.json``; never ``_checkpoints/`` or the Video Studio's
  media) to a scratch folder and loads **that** with ``load_project``,
  which may save while repairing. The original is opened only to be read.
  Refused, in a sentence (``Refused``): the open project itself, a file
  that cannot be read, a project saved by a newer version of the app, and
  an open project not yet saved.
* ``plan(source, target)`` says what would be made, making nothing: one
  ``Part`` for the other project's main manuscript and one for each of its
  novellas, with its kind, its parts (titles, words, plans, saved drafts
  and backups), its plot, and what is not brought (``NOT_BROUGHT``).
* ``apply(plan)`` makes it: each subproject with ``create_subproject``,
  each part's folder copied file by file (never over a file), new ids
  where the open project already uses one (with every reference inside the
  copy corrected), the kinds, the plots, the links, the group, the
  ``"added"`` record, then the project saved the normal way. If any step
  fails everything it made is taken away again (``AddFailed``).
* ``undo(project, added)`` takes it all away again, only while nothing in
  it has changed since (``changed_since``); otherwise it keeps it and says
  why. The caller offers it until the writer's next save.

Nothing of the open project is changed: no subproject, part, plot,
character or world entry it already has. ``load_project`` and
``save_project`` are used as they are. No Qt.
"""

from __future__ import annotations

import copy
import hashlib
import json
import os
import shutil
import tempfile
import uuid
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

SKIP_NAMES = (".DS_Store",)
SIDE_KINDS = ("kind", "plots", "subprojects", "changes")   # the side files read with the project (PC.5: the points of change)
NOT_BROUGHT = (
    "Critique history and readiness results",
    "Ratings",
    "Packages and submissions",
    "Readers' comments",
    "The Video Studio and its clips",
    "Generated pictures that belong to no entry",
    "Chat sessions",
    "Story memory, the style sheet and the dictionary",
    "The Prose Profile",
    "Release dates, series status, pace and length targets",
)
PEOPLE_AND_WORLD = ("Characters and world entries: chosen one by one on the next page, People "
                    "and world")
PEOPLE_AND_WORLD_NONE = "Characters and world entries: it has none"


def people_and_world_line(p: "Plan") -> str:
    """The first page's line about the people and world (J.13)."""
    wp = getattr(p, "world", None)
    return PEOPLE_AND_WORLD if wp is not None and wp.entries else PEOPLE_AND_WORLD_NONE


class Refused(Exception):
    """The other project cannot be added; the message says why, in a sentence."""


class AddFailed(RuntimeError):
    """The add stopped part-way; everything it made was taken away again."""


# ── Reading from a copy ────────────────────────────────────────────────

def _is_meta(p: Path) -> bool:
    return p.name.startswith("._") or p.name in SKIP_NAMES


def _side(path: Path, kind: str) -> Path:
    return path.with_name(f"{path.stem}.{kind}.json")


def _named_files(raw: Dict[str, Any]) -> List[str]:
    """Project-relative paths the file's chapters name (folders and files)."""
    out: List[str] = []
    mss = [raw.get("manuscript") or {}] + [
        (sp or {}).get("manuscript") or {} for sp in raw.get("subprojects") or []
        if isinstance(sp, dict)]
    for ms in mss:
        if not isinstance(ms, dict):
            continue
        for ch in ms.get("chapters") or []:
            if not isinstance(ch, dict):
                continue
            for key in ("folder_path", "file_path", "plan_file_path"):
                if isinstance(ch.get(key), str) and ch[key]:
                    out.append(ch[key])
            for rev in ch.get("revisions") or []:
                if isinstance(rev, dict) and isinstance(rev.get("file_path"), str) \
                        and rev["file_path"]:
                    out.append(rev["file_path"])
    return out


def _inside(root: Path, rel: str) -> Optional[Path]:
    try:
        p = (root / rel).resolve()
        p.relative_to(root.resolve())
        return p
    except (ValueError, OSError):
        return None


def _copy_tree(src: Path, dst: Path, skip_top: Tuple[str, ...] = ()) -> None:
    for p in sorted(src.rglob("*")):
        rel = p.relative_to(src)
        if rel.parts and rel.parts[0] in skip_top:
            continue
        if p.is_symlink() or not p.is_file() or _is_meta(p):
            continue
        target = dst / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, target)


def _copy_writing(path: Path, scratch: Path) -> Path:
    """The other project's writing into ``scratch``; the copy's file."""
    folder = path.parent
    shutil.copy2(path, scratch / path.name)
    for kind in SIDE_KINDS:
        side = _side(path, kind)
        if side.is_file():
            shutil.copy2(side, scratch / side.name)
    from src.models.project import MAIN_CHAPTERS_ROOT, SUBPROJECTS_DIR
    if (folder / MAIN_CHAPTERS_ROOT).is_dir():
        _copy_tree(folder / MAIN_CHAPTERS_ROOT, scratch / MAIN_CHAPTERS_ROOT)
    if (folder / SUBPROJECTS_DIR).is_dir():
        _copy_tree(folder / SUBPROJECTS_DIR, scratch / SUBPROJECTS_DIR, skip_top=("_deleted",))
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        raw = {}
    for rel in _named_files(raw if isinstance(raw, dict) else {}):
        src = _inside(folder, rel)
        if src is None or not src.exists():
            continue
        dst = scratch / src.relative_to(folder.resolve())
        if src.is_dir():
            if not dst.exists():
                _copy_tree(src, dst)
        elif src.is_file() and not dst.exists() and not _is_meta(src):
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
    return scratch / path.name


def _same_file(a: Path, b: Path) -> bool:
    try:
        return os.path.samefile(a, b)
    except OSError:
        return a.resolve() == b.resolve()


def read(path: Any, target: Any) -> Tuple[Any, Path]:
    """(the other project, loaded from a scratch copy; the scratch folder).
    Raises ``Refused`` with the reason in a sentence. Nothing is written
    beside either project."""
    from src.models.project import CURRENT_SCHEMA_VERSION, WriterProject
    path = Path(str(path or ""))
    name = path.stem or "That project"
    if target is None or not (getattr(target, "project_path", "") or ""):
        raise Refused("Save this project first: an added project is copied into its folder, "
                      "so it needs one.")
    if not path.is_file():
        raise Refused(f"“{name}” could not be read, so nothing was added: the file is not "
                      "there.")
    if _same_file(path, Path(target.project_path)):
        raise Refused(f"“{name}” is the project that is open. Choose another project to add.")
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            raise ValueError("it is not a project file")
    except Exception as e:
        raise Refused(f"“{name}” could not be read, so nothing was added ({_short(e)}).")
    version = raw.get("schema_version", 1)
    if isinstance(version, int) and version > CURRENT_SCHEMA_VERSION:
        raise Refused(f"“{name}” was saved by a newer version of the app, so it cannot be "
                      "added here. Update the app, then add it.")
    scratch = Path(tempfile.mkdtemp(prefix="writingaid_add_"))
    try:
        copied = _copy_writing(path, scratch)
        source = WriterProject.load_project(str(copied))
    except Exception as e:
        shutil.rmtree(scratch, ignore_errors=True)
        raise Refused(f"“{name}” could not be read, so nothing was added ({_short(e)}).")
    source._added_from = path                     # noqa: SLF001 — the original's path, for the record
    return source, scratch


def _short(e: Exception) -> str:
    text = str(e).strip().splitlines()[0] if str(e).strip() else type(e).__name__
    return text[:160]


def discard(plan_or_scratch: Any) -> None:
    """Remove the scratch copy (after the add, or on Cancel)."""
    scratch = getattr(plan_or_scratch, "scratch", plan_or_scratch)
    if scratch:
        shutil.rmtree(str(scratch), ignore_errors=True)


# ── The plan ───────────────────────────────────────────────────────────

@dataclass
class PartLine:
    """One part (chapter, episode …) as the preview lists it."""
    title: str
    words: int
    outline: bool
    beats: int
    notes: bool
    revisions: int
    backups: int


@dataclass
class Part:
    """One subproject that would be made."""
    scope: Optional[str]            # in the other project: None for its main manuscript
    name: str                       # the new subproject's name (editable)
    kind: str
    parts: List[PartLine]
    drafts: int                     # its whole drafts (Drafts ▾)
    plot: str                       # "first" (the other's main plot), "shares" or "own"
    keep: bool = True
    plot_counts: Tuple[int, int, int] = (0, 0, 0)    # events, subplots, promises


@dataclass
class Plan:
    source: Any
    target: Any
    scratch: Path
    source_file: Path
    project_name: str
    parts: List[Part] = field(default_factory=list)
    world: Any = None               # J.13: project_add_world.WorldPlan

    def kept(self) -> List[Part]:
        return [p for p in self.parts if p.keep]

    def grouped(self) -> bool:
        return len(self.kept()) > 1

    def plot_holder(self) -> Optional[Part]:
        """The part that gets the other project's main plot as its own: the
        first one kept among those that used it."""
        return next((p for p in self.kept() if p.plot in ("first", "shares")), None)


def _plot_counts(plot: Any) -> Tuple[int, int, int]:
    return (len(plot.freytag_pyramid.events), len(plot.subplots), len(plot.promises))


def _part_lines(source: Any, ms: Any, folder: Path) -> List[PartLine]:
    out = []
    for ch in ms.chapters:
        pl = ch.planning
        try:
            backups = len(ch._list_backups(folder))           # noqa: SLF001
        except Exception:
            backups = 0
        text = ch.content or ""
        out.append(PartLine(
            title=ch.title or f"{ch.number}",
            words=len(text.split()) if text else int(ch.word_count or 0),
            outline=bool((pl.outline or ch.plan or "").strip()),
            beats=len(pl.events),
            notes=bool(pl.notes_as_text.strip() or (ch.notes or "").strip()),
            revisions=len(ch.revisions),
            backups=backups))
    return out


def taken_names(target: Any) -> set:
    names = {(target.get_main_manuscript().title or "").strip().lower()}
    names |= {(sp.name or "").strip().lower() for sp in target.subprojects}
    return names


def unique_name(name: str, taken: set, project_name: str) -> str:
    name = (name or "").strip() or project_name or "Added"
    if name.lower() not in taken:
        return name
    base = f"{name} ({project_name})" if project_name and project_name != name else name
    out, n = base, 2
    while out.lower() in taken:
        out, n = f"{base} {n}", n + 1
    return out


def plan(source: Any, target: Any, scratch: Optional[Path] = None) -> Plan:
    """What would be made from ``source`` in ``target``. Nothing is made."""
    from src.models import project_kind as pk
    from src.models import subproject_plots as plots
    folder = Path(source.project_path).parent
    project_name = (source.name or "").strip() or Path(source.project_path).stem
    out = Plan(source=source, target=target, scratch=Path(scratch or folder),
               source_file=Path(getattr(source, "_added_from", None) or source.project_path),
               project_name=project_name)
    taken = taken_names(target)
    main = source.get_main_manuscript()
    title = (main.title or "").strip()
    first_name = title if title and title != "Untitled Manuscript" else project_name
    for scope, ms in source.iter_manuscripts():
        name = first_name if scope is None else source.get_subproject(scope).name
        name = unique_name(name, taken, project_name)
        taken.add(name.lower())
        state = plots.state(source, scope)
        plot = plots.plot_of(source, scope)
        out.parts.append(Part(
            scope=scope, name=name, kind=pk.kind_of(source, scope),
            parts=_part_lines(source, ms, folder),
            drafts=len(source.drafts_for_scope(scope)),
            plot=state, plot_counts=_plot_counts(plot)))
    from src.data import project_add_world
    out.world = project_add_world.offer(source, target)     # J.13: its people and world
    return out


def problem(p: Plan) -> str:
    """Why Add cannot be pressed yet ("" when it can)."""
    kept = p.kept()
    if not kept:
        return "Tick at least one to add."
    taken = taken_names(p.target)
    seen: set = set()
    for part in kept:
        name = (part.name or "").strip()
        if not name:
            return "Each one needs a name."
        if name.lower() in taken or name.lower() in seen:
            return f"“{name}” is already a subproject's name here. Give it another."
        seen.add(name.lower())
    return ""


def added_before(target: Any, source_file: Any) -> List[Dict[str, Any]]:
    """The ``"added"`` records of a project of this file name."""
    from src.data import subproject_store
    name = Path(str(source_file)).name
    raw = subproject_store.load(target).get("added")
    return [e for e in raw if isinstance(e, dict) and e.get("from") == name] \
        if isinstance(raw, list) else []


# ── Ids ────────────────────────────────────────────────────────────────

def _plot_items(plot: Any) -> List[Any]:
    items = list(plot.freytag_pyramid.events) + list(plot.subplots) + list(plot.promises)
    items += list(plot.tensions) + list(plot.theme_details)
    for sp in plot.subplots:
        items += list(sp.events)
    return items


def taken_ids(target: Any) -> set:
    """Every chapter, draft and plot item id the open project uses."""
    from src.models import subproject_plots as plots
    ids: set = set()
    for _s, ms in target.iter_manuscripts():
        ids |= {c.id for c in ms.chapters}
    for d in target.drafts:
        ids.add(d.id)
        ids |= {c.id for c in d.chapters}
    for plot in plots.all_plots(target):
        ids |= {getattr(i, "id", None) for i in _plot_items(plot)}
    ids.discard(None)
    return ids


def _fresh(taken: set) -> str:
    while True:
        new = uuid.uuid4().hex[:8]
        if new not in taken:
            return new


def _renew(obj: Any, taken: set, mapping: Dict[str, str]) -> None:
    old = obj.id
    if old in taken:
        obj.id = _fresh(taken)
        mapping[old] = obj.id
    taken.add(obj.id)


def _renew_plot(plot: Any, taken: set) -> Dict[str, str]:
    """New ids for the plot's items whose ids are taken, and the plot's own
    references (an event's related subplots, a theme's) corrected."""
    mapping: Dict[str, str] = {}
    for item in _plot_items(plot):
        _renew(item, taken, mapping)
    subplot = {k: v for k, v in mapping.items()}
    for ev in list(plot.freytag_pyramid.events) + [e for s in plot.subplots for e in s.events]:
        ev.related_subplots = [subplot.get(i, i) for i in ev.related_subplots]
    for th in plot.theme_details:
        th.related_subplots = [subplot.get(i, i) for i in th.related_subplots]
    return mapping


# ── The add ────────────────────────────────────────────────────────────

@dataclass
class Added:
    """What one add made, for Undo."""
    name: str
    source_name: str
    scopes: List[str] = field(default_factory=list)
    names: List[str] = field(default_factory=list)
    group_id: Optional[str] = None
    folders: List[str] = field(default_factory=list)      # project-relative, made by the add
    side: Dict[str, Tuple[Optional[bytes], Optional[bytes]]] = field(default_factory=dict)
    entry: Dict[str, Any] = field(default_factory=dict)
    chapter_ids: Dict[Tuple[Optional[str], str], str] = field(default_factory=dict)
    renamed: Dict[str, str] = field(default_factory=dict)  # every id given anew: old → new
    prints: Dict[str, str] = field(default_factory=dict)   # scope → fingerprint
    world: Any = None          # J.13: project_add_world.WorldAdded
    points: List[str] = field(default_factory=list)       # PC.5: the points of change brought
    world_changes: List[Tuple[str, str, str]] = field(default_factory=list)   # PC.7: (point, section, id)


# Every file copy goes through here, so a test can make one fail part-way.
def _copy_file(src: Path, dst: Path) -> None:
    """Copy one file, never over an existing one (``"xb"`` refuses)."""
    with open(src, "rb") as f, open(dst, "xb") as g:
        shutil.copyfileobj(f, g)
    shutil.copystat(src, dst)


def _copy_folder(src: Path, dst: Path) -> None:
    if dst.exists():
        raise AddFailed(f"a folder was already at {dst.name}, so nothing was copied over it")
    dst.mkdir(parents=True)
    for p in sorted(src.rglob("*")):
        if p.is_symlink() or _is_meta(p):
            continue
        target = dst / p.relative_to(src)
        if p.is_dir():
            target.mkdir(parents=True, exist_ok=True)
        elif p.is_file():
            target.parent.mkdir(parents=True, exist_ok=True)
            try:
                _copy_file(p, target)
            except FileExistsError:
                raise AddFailed(f"a file was already at {target.name}, so nothing was "
                                "copied over it")


def _repoint(ch: Any, old: str, new: str) -> None:
    ch.folder_path = new
    for r in ch.revisions:
        if r.file_path and r.file_path.startswith(old + "/"):
            r.file_path = new + r.file_path[len(old):]
        elif r.file_path:
            r.file_path = f"{new}/revision_{r.revision_number:03d}.md"
    for key in ("file_path", "plan_file_path"):
        v = getattr(ch, key)
        if v and v.startswith(old + "/"):
            setattr(ch, key, new + v[len(old):])


def _read_bytes(p: Path) -> Optional[bytes]:
    try:
        return p.read_bytes() if p.is_file() else None
    except OSError:
        return None


def _put_bytes(p: Path, data: Optional[bytes]) -> None:
    if data is None:
        try:
            p.unlink()
        except FileNotFoundError:
            pass
        return
    fd, tmp = tempfile.mkstemp(dir=str(p.parent), suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        os.replace(tmp, p)
    except Exception:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def _side_paths(project: Any) -> List[Path]:
    from src.data import change_store, plot_store, studio_store, subproject_store
    from src.models import project_kind as pk
    return [Path(project.project_path), pk.kind_path(project), subproject_store.path(project),
            plot_store.path(project), studio_store.path(project),   # B.1: the Studios too
            change_store.path(project)]                              # PC.5: the points of change


def _source_side(source: Any, kind: str) -> Dict[str, Any]:
    p = _side(Path(source.project_path), kind)
    try:
        data = json.loads(p.read_text(encoding="utf-8")) if p.is_file() else {}
    except Exception:
        data = {}
    return data if isinstance(data, dict) else {}


def apply(p: Plan) -> Added:
    """Make what the plan says. Everything or nothing: on a failure what was
    made is taken away and ``AddFailed`` says what failed."""
    why = problem(p)
    if why:
        raise AddFailed(why)
    target, source = p.target, p.source
    project_dir = Path(target.project_path).parent
    added = Added(name=p.project_name, source_name=p.source_file.name)
    for path in _side_paths(target):
        added.side[str(path)] = (_read_bytes(path), None)
    before_subprojects = list(target.subprojects)
    before_drafts = list(target.drafts)
    before_active = target.active_subproject_id
    try:
        _make(p, added, project_dir)
        target.save_project(target.project_path)
        for path in _side_paths(target):
            added.side[str(path)] = (added.side[str(path)][0], _read_bytes(path))
        for sid in added.scopes:
            added.prints[sid] = fingerprint(target, sid)
        return added
    except Exception as e:
        _roll_back(target, added, project_dir, before_subprojects, before_drafts, before_active)
        if isinstance(e, AddFailed):
            raise
        raise AddFailed(_short(e)) from e


def _make(p: Plan, added: Added, project_dir: Path) -> None:
    from src.models import subproject_plots as plots
    from src.models.project import SUBPROJECTS_DIR
    target, source = p.target, p.source
    scratch_dir = Path(source.project_path).parent
    taken = taken_ids(target)
    holder = p.plot_holder()
    scope_map: Dict[str, str] = {}                 # the other's scope key → the new id
    plot_maps: Dict[str, Dict[str, str]] = {}      # the other's plot owner key → id map
    for part in p.kept():
        folder = project_dir / SUBPROJECTS_DIR
        sp = target.create_subproject(part.name.strip(), _description(source, part.scope))
        added.scopes.append(sp.id)
        added.names.append(sp.name)
        rel = f"{SUBPROJECTS_DIR}/{sp.id}"
        if (folder / sp.id).exists():
            raise AddFailed(f"a folder was already at {rel}, so nothing was copied over it")
        added.folders.append(rel)
        key = part.scope or "main"
        scope_map[key] = sp.id
        ms = source.get_manuscript_for(part.scope)
        if (ms.author or "").strip():
            sp.manuscript.author = ms.author
        # its plot
        if part is holder:
            plot = plots.plot_of(source, None).model_copy(deep=True)
            plot_maps["main"] = _renew_plot(plot, taken)
            plots.adopt(target, sp.id, plot, False)
        elif part.plot == "own":
            plot = plots.plot_of(source, part.scope).model_copy(deep=True)
            plot_maps[key] = _renew_plot(plot, taken)
            plots.adopt(target, sp.id, plot, False)
        # its parts
        for ch in ms.chapters:
            new = ch.model_copy(deep=True)
            _renew(new, taken, added.renamed)
            added.chapter_ids[(part.scope, ch.id)] = new.id
            new.folder_root = sp.chapters_root
            if ch.folder_path:
                src = scratch_dir / ch.folder_path
                dest_rel = f"{sp.chapters_root}/{Path(ch.folder_path).name}"
                if src.is_dir():
                    _copy_folder(src, project_dir / dest_rel)
                _repoint(new, ch.folder_path, dest_rel)
            sp.manuscript.chapters.append(new)
        # its whole drafts (Drafts ▾)
        for d in source.drafts_for_scope(part.scope):
            nd = d.model_copy(deep=True)
            _renew(nd, taken, added.renamed)
            for c in nd.chapters:
                _renew(c, taken, added.renamed)
            nd.subproject_id = sp.id
            target.drafts.append(nd)
    for rel in added.folders:                      # a subproject with no folder yet
        (project_dir / rel).mkdir(parents=True, exist_ok=True)
    target._normalize_manuscript_roots()           # noqa: SLF001
    plots.settle(target)
    if holder is not None:                         # the other's main plot is the holder's now
        scope_map.setdefault("main", scope_map[holder.scope or "main"])
    _fix_references(p, added, plot_maps, scope_map)
    _store_kinds_and_adaptations(p, added, scope_map)
    _store_links_group_and_record(p, added, scope_map, plot_maps)
    from src.data import project_add_world                 # J.13: its people and world
    project_add_world.apply(p, added, project_dir, scope_map, plot_maps)
    _store_points(p, added, scope_map, plot_maps)          # PC.5: its points of change


def _store_points(p: Plan, added: Added, scope_map: Dict[str, str],
                  plot_maps: Dict[str, Dict[str, str]]) -> None:
    """The other project's points of change, renamed into the open project's
    subprojects, events and parts (``change_points.carry_added``)."""
    from src.data import change_points
    world = getattr(getattr(added, "world", None), "event_ids", None) or {}
    chapters = {old: new for (_s, old), new in added.chapter_ids.items()}
    got = change_points.carry_added(p.target, _source_side(p.source, "changes"), scope_map,
                                    plot_maps, chapters, world)
    if got is None:
        raise AddFailed("the file beside the project that keeps its points of change could "
                        "not be written")
    added.points = list(got)
    from src.data import world_changes                     # PC.7: the world's changes at them
    elements = getattr(getattr(added, "world", None), "element_ids", None) or {}
    made = world_changes.carry_added(
        p.target, _source_side(p.source, "changes"),
        change_points.renamer(scope_map, plot_maps, world), elements)
    if made is None:
        raise AddFailed("the file beside the project that keeps the world's changes could "
                        "not be written")
    added.world_changes = list(made)


def _description(source: Any, scope: Optional[str]) -> str:
    if scope is None:
        return (source.description or "").strip()
    sp = source.get_subproject(scope)
    return (sp.description or "") if sp is not None else ""


def _fix_references(p: Plan, added: Added, plot_maps: Dict[str, Dict[str, str]],
                    scope_map: Dict[str, str]) -> None:
    """Inside the copy: a part's subplot notes, its annotations naming a
    part, a whole draft's parent."""
    target = p.target
    chapters = {old: new for (_s, old), new in added.chapter_ids.items()}
    for part in p.kept():
        key = part.scope or "main"
        own = plot_maps[key] if key in plot_maps else plot_maps.get("main", {})
        order = [own] + [m for m in plot_maps.values() if m is not own]
        sid = scope_map[key]
        sp = target.get_subproject(sid)
        for ch in sp.manuscript.chapters:
            for note in ch.planning.subplot_notes:
                note.subplot_id = _first(order, note.subplot_id)
            for a in ch.annotations:
                if (a.referenced_type or "") == "chapter" and a.referenced_id in chapters:
                    a.referenced_id = chapters[a.referenced_id]
    new_scopes = set(added.scopes)
    for d in target.drafts:
        if d.subproject_id in new_scopes and d.parent_draft_id in added.renamed:
            d.parent_draft_id = added.renamed[d.parent_draft_id]


def _first(maps: List[Dict[str, str]], old: str) -> str:
    if not old:
        return old
    for m in maps:
        if old in m:
            return m[old]
    return old


def _store_kinds_and_adaptations(p: Plan, added: Added, scope_map: Dict[str, str]) -> None:
    """Each new subproject's kind (when it is not the project's) and the
    Adapted from links between the copied parts, in ``kind.json``."""
    from src.data import runtime
    from src.models import project_kind as pk
    target = p.target
    base = pk.kind_of(target, pk.PROJECT)
    kinds = {scope_map[part.scope or "main"]: part.kind for part in p.kept()
             if part.kind != base and part.kind in pk.KINDS}
    chapters = {old: new for (_s, old), new in added.chapter_ids.items()}
    links: Dict[str, Dict[str, Any]] = {}
    raw = _source_side(p.source, "kind").get("adapted_from")
    if isinstance(raw, dict):
        for aid, sources in raw.items():
            if aid not in chapters or not isinstance(sources, dict):
                continue
            kept = {chapters[s]: copy.deepcopy(e) for s, e in sources.items()
                    if s in chapters and isinstance(e, dict)}
            if kept:
                links[chapters[aid]] = kept
    for sid, k in kinds.items():                   # through project_kind, the key's one reader
        if not pk.set_manuscript_kind(target, sid, k):
            raise AddFailed("the kinds could not be saved beside the project")
    if not links:
        return
    failed: List[str] = []

    def change(data):
        part = data.get("adapted_from", {})
        if not isinstance(part, dict):
            failed.append("adapted")
            return
        part = dict(part)
        for aid, sources in links.items():
            entry = dict(part.get(aid) or {}) if isinstance(part.get(aid), dict) else {}
            for src_id, e in sources.items():
                entry.setdefault(src_id, e)
            part[aid] = entry
        data["adapted_from"] = part
    runtime._update(target, change)                # noqa: SLF001
    if failed:
        raise AddFailed("the Adapted from links could not be saved beside the project")


def _store_links_group_and_record(p: Plan, added: Added, scope_map: Dict[str, str],
                                  plot_maps: Dict[str, Dict[str, str]]) -> None:
    """In ``subprojects.json``: the plot links (a novella that shared the
    other's plot links the whole of it; the other's own links, renumbered),
    the group, and the ``"added"`` record."""
    from src.data import subproject_store
    target = p.target
    holder = p.plot_holder()
    links: Dict[str, List[Dict[str, Any]]] = {}
    for part in p.kept():
        if part.plot == "shares" and part is not holder and holder is not None:
            links.setdefault(scope_map[part.scope or "main"], []).append(
                {"from": scope_map[holder.scope or "main"], "all": True})
    raw = _source_side(p.source, "subprojects").get("plot_links")
    owners_with_plots = {"main"} | {part.scope for part in p.kept() if part.plot == "own"}
    if isinstance(raw, dict):
        for borrower, entries in raw.items():
            if borrower not in scope_map or borrower not in owners_with_plots \
                    or not isinstance(entries, list):
                continue
            for e in entries:
                if not isinstance(e, dict) or e.get("from") not in scope_map:
                    continue
                owner = e["from"]
                new = copy.deepcopy(e)
                new["from"] = scope_map[owner]
                if new["from"] == scope_map[borrower]:
                    continue
                m = plot_maps.get(owner, {})
                for kind in ("events", "subplots", "promises"):
                    if isinstance(new.get(kind), list):
                        new[kind] = [m.get(i, i) for i in new[kind]]
                links.setdefault(scope_map[borrower], []).append(new)
    group_name = p.project_name
    made: List[str] = []
    entry = {"scope": added.scopes[0], "scopes": list(added.scopes),
             "from": p.source_file.name, "when": date.today().isoformat()}

    def fn(data):
        if links:
            pl = data.get("plot_links", {})
            if not isinstance(pl, dict):
                return False
            pl = dict(pl)
            for k, v in links.items():
                pl[k] = list(pl.get(k) or []) + v
            data["plot_links"] = pl
        if p.grouped():
            groups = data.get("groups", [])
            if not isinstance(groups, list):
                return False
            taken = {g.get("id") for g in groups if isinstance(g, dict)}
            gid = "g" + uuid.uuid4().hex[:6]
            while gid in taken:
                gid = "g" + uuid.uuid4().hex[:6]
            for g in groups:                       # one group at most each
                if isinstance(g, dict) and isinstance(g.get("members"), list):
                    g["members"] = [m for m in g["members"] if m not in added.scopes]
            groups = list(groups) + [{"id": gid, "name": group_name,
                                      "members": list(added.scopes)}]
            data["groups"] = groups
            made.append(gid)
            entry["group"] = gid
        record = data.get("added", [])
        if not isinstance(record, list):
            return False
        data["added"] = list(record) + [entry]
    if not subproject_store.change(target, fn):
        raise AddFailed("the file beside the project that keeps its subprojects' groups and "
                        "links could not be written")
    added.group_id = made[0] if made else None
    added.entry = entry
    try:
        from src.data import plot_links
        plot_links._forget(target)                 # noqa: SLF001 — read again
    except Exception:
        pass


def _roll_back(target: Any, added: Added, project_dir: Path, subprojects: List[Any],
               drafts: List[Any], active: Optional[str]) -> None:
    """Put the open project back as it was before the add."""
    from src.models import project_kind as pk
    from src.models import subproject_plots as plots
    if target.active_subproject_id in added.scopes:
        target.activate_subproject(active if target.get_subproject(active) else None)
    target.subprojects = subprojects
    target.drafts = drafts
    for sid in added.scopes:
        target._own_plots.pop(sid, None)           # noqa: SLF001
        target._plot_shared.pop(sid, None)         # noqa: SLF001
    plots.settle(target)
    from src.models import subproject_studios; subproject_studios.forget(target, list(added.scopes))   # B.1
    from src.data import project_add_world
    project_add_world.roll_back(target, added)             # J.13
    for rel in added.folders:
        _remove(project_dir / rel)
    for path, (before, _after) in added.side.items():
        try:
            if _read_bytes(Path(path)) != before:
                _put_bytes(Path(path), before)
        except Exception as e:                     # noqa: BLE001
            print(f"[project add] could not put {Path(path).name} back: {e}")
    pk.forget(target)
    try:
        from src.data import plot_links
        plot_links._forget(target)                 # noqa: SLF001
    except Exception:
        pass


def _remove(folder: Path) -> None:
    from src.models.project import _remove_tree
    if folder.exists():
        _remove_tree(folder)


# ── Undo ───────────────────────────────────────────────────────────────

def fingerprint(project: Any, sid: str) -> str:
    """What the writer could change in an added subproject: its name and
    description, its parts' text, titles, plans and annotations, its saved
    drafts, its whole drafts, its plot, its kind and the files in its
    folder but backups (a save may add one) and ``subproject.json``."""
    from src.models import project_kind as pk
    from src.models import subproject_plots as plots
    sp = project.get_subproject(sid)
    if sp is None:
        return ""
    parts: List[Any] = [sp.name, sp.description, sp.manuscript.title, sp.manuscript.author]
    for ch in sp.manuscript.chapters:
        parts.append([ch.id, ch.number, ch.title, ch.content or "",
                      ch.planning.model_dump(mode="json"),
                      [a.model_dump(mode="json") for a in ch.annotations],
                      ch.active_revision_number, len(ch.revisions)])
    parts.append([d.model_dump(mode="json", exclude={"updated_at"})
                  for d in project.drafts_for_scope(sid)])
    parts.append(plots.plot_of(project, sid).model_dump(mode="json"))
    parts.append(pk.own_kind(project, sid))
    folder = Path(project.project_path).parent / "subprojects" / sid
    files = []
    if folder.is_dir():
        for f in sorted(folder.rglob("*")):
            if f.is_file() and not f.name.startswith("backup_") and f.name != "subproject.json" \
                    and not _is_meta(f):
                try:
                    files.append([str(f.relative_to(folder)),
                                  hashlib.sha1(f.read_bytes()).hexdigest()])
                except OSError:
                    files.append([str(f.relative_to(folder)), "unreadable"])
    parts.append(files)
    return hashlib.sha1(json.dumps(parts, sort_keys=True, default=str).encode()).hexdigest()


def changed_since(project: Any, added: Added) -> List[str]:
    """The names of the added subprojects changed since the add, each with
    what it now holds of its own ("The Fall: its writing, plans or plot")."""
    from src.data import novella_content
    out: List[str] = []
    for sid, name in zip(added.scopes, added.names):
        sp = project.get_subproject(sid)
        if sp is None:
            continue
        what = []
        if fingerprint(project, sid) != added.prints.get(sid):
            what.append("its writing, plans or plot")
        try:
            what += novella_content._in_state_files(project, sid)   # noqa: SLF001
        except Exception:
            what.append("something that could not be checked")
        if what:
            out.append(f"{sp.name}: " + ", ".join(what))
    return out


def undo(project: Any, added: Added) -> Tuple[bool, str]:
    """Take the add away while nothing in it has changed. (done, a sentence).
    The open subproject must not be one of the added ones (the caller
    switches away first)."""
    if project is None or not added.scopes:
        return False, ""
    changed = changed_since(project, added)
    if changed:
        return False, (f"“{added.name}” was kept: it has changed since it was added "
                       f"({'; '.join(changed)}).")
    if project.active_subproject_id in added.scopes:
        return False, f"“{added.name}” was kept: one of its subprojects is open."
    from src.models import project_kind as pk
    from src.models import subproject_plots as plots
    project_dir = Path(project.project_path).parent
    scopes = set(added.scopes)
    subs_before, drafts_before = list(project.subprojects), list(project.drafts)
    side_now = {path: _read_bytes(Path(path)) for path in added.side}
    held = {sid: (project._own_plots.get(sid), project._plot_shared.get(sid))   # noqa: SLF001
            for sid in added.scopes}
    project.subprojects = [sp for sp in subs_before if sp.id not in scopes]
    project.drafts = [d for d in drafts_before if d.subproject_id not in scopes]
    for sid in added.scopes:
        project._own_plots.pop(sid, None)          # noqa: SLF001
        project._plot_shared.pop(sid, None)        # noqa: SLF001
    plots.settle(project)
    from src.models import subproject_studios      # B.1: the added ones' Studios
    held_studios = subproject_studios.forget(project, list(added.scopes))
    from src.data import project_add_world as paw
    paw.undo_entries(project, added)               # J.13: its people and world, where unchanged
    try:
        for path, (before, after) in added.side.items():
            if Path(path) == Path(project.project_path):
                continue
            if side_now[path] == after:
                _put_bytes(Path(path), before)
            else:
                _take_out(project, Path(path), added)
        pk.forget(project)
        paw.settle_sides(project, added)
        project.save_project(project.project_path)
    except Exception as e:                          # put it all back as it was
        paw.undo_failed(project, added)
        project.subprojects, project.drafts = subs_before, drafts_before
        for sid, (plot, shared) in held.items():
            if plot is not None:
                project._own_plots[sid] = plot     # noqa: SLF001
            if shared is not None:
                project._plot_shared[sid] = shared   # noqa: SLF001
        plots.settle(project)
        subproject_studios.restore(project, held_studios)   # B.1
        for path, data in side_now.items():
            try:
                if _read_bytes(Path(path)) != data:
                    _put_bytes(Path(path), data)
            except Exception:                       # noqa: BLE001
                pass
        pk.forget(project)
        return False, f"“{added.name}” could not be taken away, so it was kept ({_short(e)})."
    for rel in added.folders:
        _remove(project_dir / rel)
    paw.undo_done(project, added)
    try:
        from src.data import plot_links
        plot_links._forget(project)                # noqa: SLF001
    except Exception:
        pass
    return True, f"“{added.name}” was taken away again.{paw.kept_sentence(added)}"


def _changes_path(project: Any) -> Path:
    from src.data import change_store
    return change_store.path(project)


def _take_out(project: Any, path: Path, added: Added) -> None:
    """A side file changed since the add by something else: take out only
    what the add put in it."""
    from src.data import plot_store, runtime, studio_store, subproject_store
    from src.models import project_kind as pk
    scopes = set(added.scopes)
    if path == subproject_store.path(project):
        def fn(data):
            pl = data.get("plot_links")
            if isinstance(pl, dict):
                for k in list(pl):
                    if k in scopes:
                        pl.pop(k)
                if not pl:
                    data.pop("plot_links", None)
            groups = data.get("groups")
            if isinstance(groups, list) and added.group_id:
                data["groups"] = [g for g in groups
                                  if not (isinstance(g, dict) and g.get("id") == added.group_id)]
                if not data["groups"]:
                    data.pop("groups", None)
            rec = data.get("added")
            if isinstance(rec, list):
                data["added"] = [e for e in rec if e != added.entry]
                if not data["added"]:
                    data.pop("added", None)
        subproject_store.change(project, fn)
    elif path == pk.kind_path(project):
        new_ids = set(added.chapter_ids.values())

        for sid in scopes:                         # through project_kind, the key's one reader
            if pk.own_kind(project, sid) is not None:
                pk.set_manuscript_kind(project, sid, None)

        def change(data):
            part = data.get("adapted_from")
            if isinstance(part, dict):
                part = {k: v for k, v in part.items() if k not in new_ids}
                if part:
                    data["adapted_from"] = part
                else:
                    data.pop("adapted_from", None)
        runtime._update(project, change)            # noqa: SLF001
    elif path == _changes_path(project):              # PC.5: the points of change brought
        from src.data import change_points, world_changes
        change_points.take_out_added(project, list(getattr(added, "points", None) or []))
        world_changes.take_out_added(project, list(getattr(added, "world_changes", None) or []))
    elif plot_store.path(project) is not None and path == plot_store.path(project):
        from src.data import safe_store
        data = safe_store.load(path, None, expect=dict)
        if isinstance(data, dict) and isinstance(data.get("plots"), dict):
            for sid in scopes:
                data["plots"].pop(sid, None)
            safe_store.save(path, data)
    elif path == studio_store.path(project):           # B.1: the added ones' Studios
        from src.data import safe_store
        data = safe_store.load(path, None, expect=dict)
        if isinstance(data, dict) and isinstance(data.get("studios"), dict):
            for sid in scopes:
                data["studios"].pop(sid, None)
            if isinstance(data.get("cards"), dict):
                data["cards"] = {k: v for k, v in data["cards"].items() if v not in scopes}
            safe_store.save(path, data)


def record_line(entry: Dict[str, Any]) -> str:
    """"20 December" from an ``"added"`` record's date."""
    try:
        d = date.fromisoformat(str(entry.get("when") or ""))
        return f"{d.day} {d.strftime('%B')}"
    except ValueError:
        return "an earlier day"
