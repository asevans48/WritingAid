"""A chapter's revision from its critique, kept beside the project (A.29, 4 Dec).

``<project>.revising.json``, written through ``safe_store`` as the drafting
sessions are: made only when a session is saved (rule 11), never taken
for empty when unreadable (rule 15: an unreadable file is set aside by
``safe_store`` and this file is then never written, so nothing is lost
twice), and following a project saved under a new name.

One session per chapter at a time. Stages: ``notes`` → ``talk`` →
``plan`` → ``approval`` → ``revising`` → ``review`` → ``done``, or
``stopped``.

**The gate** (as A.20's): :meth:`Session.may_revise` says no unless the
plan holds at least one taken note that is found, and the approval is
given for the plan as it stands (the plan's revision number, so
two changes in one moment cannot pass for one). The engine (A.31) asks it before
every passage.

A.28's kept notes (``revise_notes.keep``) are written here once a
session is saved; :func:`Sessions.keep_notes` takes them in.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from src.ai import revise_changes as rc, revise_notes as rn

VERSION = 1
SUFFIX = ".revising.json"
STAGES = ("notes", "talk", "plan", "approval", "revising", "review", "done")
STOPPED = "stopped"
OPEN = set(STAGES[:-1])


def _now() -> str:
    return datetime.now().isoformat(timespec="microseconds")


@dataclass
class Session:
    chapter_id: str = ""
    chat_id: str = ""
    stage: str = "notes"
    id: str = field(default_factory=lambda: __import__("uuid").uuid4().hex[:10])
    created: str = field(default_factory=_now)
    updated: str = field(default_factory=_now)
    notes: List[Dict[str, Any]] = field(default_factory=list)
    plan: Dict[str, Any] = field(default_factory=dict)       # {notes: [ids], changed: date}
    approval: Dict[str, Any] = field(default_factory=dict)   # {date, words}
    changes: List[Dict[str, Any]] = field(default_factory=list)
    notes_hash: str = ""        # the chapter's text when the notes were made
    landed_hash: str = ""       # the text when the revision landed
    drafts: Dict[str, Any] = field(default_factory=dict)     # {revised: n, was_main: n}
    capture: Dict[str, Any] = field(default_factory=dict)    # A.36: each change's request, its rows
    in_place: bool = False      # A.44: changes made in the open draft from the chat (written only when true)

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "Session":
        return cls(**{k: v for k, v in (d or {}).items() if k in cls.__dataclass_fields__})

    @property
    def open(self) -> bool:
        """A revision from the critique still under way. A.44's in-place
        changes are never one: no critique revision takes them over."""
        return self.stage in OPEN and not self.in_place

    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        if not d.get("in_place"):
            d.pop("in_place", None)             # an older file saves as it was
        return d

    # ── Notes and changes as objects ───────────────────────────────────

    def note_list(self) -> List[rn.Note]:
        return [rn.Note.from_dict(d) for d in self.notes]

    def set_notes(self, notes: List[rn.Note], text_hash: str = "") -> None:
        self.notes = [n.to_dict() for n in notes]
        if text_hash:
            self.notes_hash = text_hash
        self.updated = _now()

    def change_list(self) -> List[rc.Change]:
        return [rc.Change.from_dict(d) for d in self.changes]

    def set_changes(self, changes: List[rc.Change]) -> None:
        self.changes = [c.to_dict() for c in changes]
        self.updated = _now()

    # ── The plan and the gate ──────────────────────────────────────────

    def set_plan(self, note_ids: List[str]) -> None:
        """The notes to act on. Changing the plan voids the approval's
        standing: the gate wants an approval newer than this."""
        self.plan = {"notes": list(note_ids), "changed": _now(),
                     "rev": int(self.plan.get("rev", 0) or 0) + 1}
        self.updated = self.plan["changed"]

    def approve(self, words: str = "") -> None:
        self.approval = {"date": _now(), "words": words, "plan_rev": self.plan.get("rev", 0)}

    def may_revise(self) -> Tuple[bool, str]:
        taken = set(self.plan.get("notes") or [])
        found = [n for n in self.note_list() if n.id in taken and n.located
                 and n.state in ("taken", "open")]
        missing = []
        if not found:
            missing.append("a note to act on whose passage is found")
        if not self.approval.get("date") or \
                self.approval.get("plan_rev") != self.plan.get("rev", 0):
            missing.append("your approval of the plan as it stands")
        if missing:
            return False, "I may not revise yet: I need " + " and ".join(missing) + " first."
        return True, ""

    def go_to(self, stage: str) -> bool:
        if stage != STOPPED and stage not in STAGES:
            return False
        if stage == "revising" and not self.may_revise()[0]:
            return False
        self.stage = stage
        self.updated = _now()
        return True

    # ── Has the chapter changed underneath? ───────────────────────────

    def changed(self, text: str) -> Dict[str, bool]:
        """Whether the chapter's text differs from when the notes were made
        and from when the revision landed."""
        h = rn.text_hash(text)
        return {"since_notes": bool(self.notes_hash) and h != self.notes_hash,
                "since_landed": bool(self.landed_hash) and h != self.landed_hash}


def path_for(project_path: str) -> Optional[Path]:
    """``<project>.revising.json`` beside the project file (None with no file yet)."""
    if not project_path:
        return None
    p = Path(project_path)
    stem = p.name.split(".")[0] or "project"
    return p.parent / f"{stem}{SUFFIX}"


class Sessions:
    """The open project's revision sessions."""

    def __init__(self, project_path: str = ""):
        self.path = path_for(project_path)
        self.sessions: List[Session] = []
        self.unreadable = ""
        self.load()

    def load(self) -> None:
        from src.data import safe_store
        self.sessions, self.unreadable = [], ""
        if self.path is None or not self.path.exists():
            return
        data = safe_store.load(self.path, None, expect=dict)
        if data is None:
            self.unreadable = (f"“{self.path.name}” could not be read; it was kept aside. "
                               "Revisions are not saved until the app opens again.")
            self.path = None                      # never written over, never taken for empty
            return
        self.sessions = [Session.from_dict(s) for s in data.get("sessions", [])
                         if isinstance(s, dict)]

    def save(self) -> bool:
        """Atomic. No file until there is a session to keep."""
        from src.data import safe_store
        if self.path is None:
            return False
        if not self.sessions and not self.path.exists():
            return False
        data = {"version": VERSION, "sessions": [s.to_dict() for s in self.sessions]}
        return bool(safe_store.save(self.path, data))

    def moved_to(self, project_path: str) -> None:
        """The project was saved under a new name: the sessions go with it
        (written at the next save); a file already there is never written over."""
        new = path_for(project_path)
        if new == self.path:
            return
        self.path = new
        if new is not None and new.exists():
            self.unreadable = "a revising file is already there"
            self.sessions = []
            self.load()

    def for_chapter(self, chapter_id: str) -> Optional[Session]:
        return next((s for s in self.sessions if s.chapter_id == chapter_id and s.open), None)

    def get(self, sid: str) -> Optional[Session]:
        return next((s for s in self.sessions if s.id == sid), None)

    def start(self, chapter: Any, *, chat_id: str = "", project: Any = None) -> Session:
        """The chapter's open session, or a new one with A.28's kept notes."""
        cid = getattr(chapter, "id", "") if chapter is not None else ""
        cur = self.for_chapter(cid) if cid else None
        if cur is not None:
            return cur
        s = Session(chapter_id=cid, chat_id=chat_id)
        if project is not None and chapter is not None:
            self.keep_notes(s, project, chapter)
        self.sessions.append(s)
        return s

    def keep_notes(self, s: Session, project: Any, chapter: Any) -> int:
        notes, _moved = rn.newest(project, chapter)
        if notes:
            s.set_notes(notes, rn.text_hash(getattr(chapter, "content", "") or ""))
        return len(notes)

    def stop(self, s: Session) -> None:
        s.stage = STOPPED
        s.updated = _now()


def moved(old_project_path: str, new_project_path: str) -> bool:
    """``<project>.revising.json`` copied beside a project saved under a new
    name; one already there is never written over."""
    a, b = path_for(old_project_path), path_for(new_project_path)
    if not a or not b or a == b or not a.exists() or b.exists():
        return False
    import shutil
    shutil.copy2(a, b)
    return True


_STORES: Dict[str, "Sessions"] = {}


def store_for(project: Any) -> Optional[Sessions]:
    """The open project's sessions, one object per project file."""
    path = str(getattr(project, "project_path", "") or "")
    if not path:
        return None
    st = _STORES.get(path)
    if st is None:
        st = _STORES[path] = Sessions(path)
    return st


def for_draft(project: Any, chapter_id: str, number: int) -> Optional[Session]:
    """The session whose AI draft is ``number`` of the chapter."""
    st = store_for(project)
    if st is None:
        return None
    return next((s for s in reversed(st.sessions) if s.chapter_id == chapter_id
                 and int((s.drafts or {}).get("revised") or 0) == number), None)


def forget_stores() -> None:
    _STORES.clear()
