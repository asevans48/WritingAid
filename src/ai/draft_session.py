"""A drafting session, kept beside the project (piece A.20, 4 Dec; no model).

One session is one target and its progress:

* **target**: ``chapter_outline``, ``chapter_draft`` (which includes the
  outline when the chapter has no agreed beats) or ``story_outline``;
* **stage**: ``known`` → ``blocks`` → ``questions`` → ``ideas`` →
  ``outline`` → ``approval`` → ``drafting`` → ``review`` → ``done``; also
  ``stopped``. No stage is skipped on the way to ``drafting``:
  :meth:`Session.may_draft` says no unless the session holds an agreed
  outline, a payoff and the writer's approval, each with its date, and
  :meth:`Session.go_to` refuses ``drafting`` without them;
* **kept**: the chapter's and the chat's ids, the payoff, the ideas offered
  and which were taken, the approval, the chapter's running record, the
  answers (each with its question, the field it belongs to and whether it
  was saved to the project), the issues passed or set aside, the agreed
  beats, each beat's draft with its checks, the writer's own lines, the
  assumptions, and hashes of the chapter's plan and the earlier chapters'
  text so a resumed session can tell what changed underneath it
  (:meth:`Sessions.changed`).

**Where**: ``<project>.drafting.json`` beside the project file (named as
``chat_sessions`` names the chats file), written atomically through
``safe_store``. Made only when a session is saved (rule 11). An unreadable
file is set aside and the writer told, and never written over (rule 15).
It follows a project saved under a new name (:meth:`Sessions.moved_to`).
One session per chapter at a time.
"""

from __future__ import annotations

import hashlib
import json
import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

VERSION = 1
SUFFIX = ".drafting.json"
TARGETS = ("chapter_outline", "chapter_draft", "story_outline")
STAGES = ("known", "blocks", "questions", "ideas", "outline", "approval", "drafting", "review",
          "done")
STOPPED = "stopped"
OPEN = set(STAGES[:-1])                     # not done, not stopped


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _hash(text: str) -> str:
    return hashlib.sha256((text or "").encode("utf-8")).hexdigest()[:16]


@dataclass
class Session:
    target: str = "chapter_draft"
    chapter_id: str = ""
    chat_id: str = ""
    stage: str = "known"
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:10])
    created: str = field(default_factory=_now)
    updated: str = field(default_factory=_now)
    payoff: Dict[str, Any] = field(default_factory=dict)        # turns, moment, pays, opens, costs; agreed
    ideas: List[Dict[str, Any]] = field(default_factory=list)   # {text, scope, taken}
    ideas_declined: bool = False                                 # "no" to ideas: not asked again
    outline: Dict[str, Any] = field(default_factory=dict)       # {beats: [...], agreed: date}
    approval: Dict[str, Any] = field(default_factory=dict)      # {date, words, choose_each}
    running: Dict[str, Any] = field(default_factory=dict)       # the chapter so far
    answers: List[Dict[str, Any]] = field(default_factory=list)  # {key, question, answer, field, saved}
    issues: List[Dict[str, Any]] = field(default_factory=list)   # {key, what, how}
    drafts: List[Dict[str, Any]] = field(default_factory=list)   # {beat, text, checks, accepted}
    lines: Dict[str, List[str]] = field(default_factory=dict)    # beat -> the writer's own lines
    assumptions: List[str] = field(default_factory=list)
    plan_hash: str = ""
    earlier_hash: str = ""

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "Session":
        known = {k: v for k, v in (d or {}).items() if k in cls.__dataclass_fields__}
        return cls(**known)

    @property
    def open(self) -> bool:
        return self.stage in OPEN

    # ── The gate ────────────────────────────────────────────────────

    def may_draft(self) -> Tuple[bool, str]:
        """Whether a beat may be written, and why not."""
        missing = []
        if not (self.outline.get("beats") and self.outline.get("agreed")):
            missing.append("an agreed outline")
        if not (self.payoff.get("agreed") and (self.payoff.get("turns")
                                              or self.payoff.get("moment"))):
            missing.append("the payoff")
        if not self.approval.get("date"):
            missing.append("your approval")
        if missing:
            return False, ("I may not draft yet: I need " + _and(missing) + " first.")
        return True, ""

    def go_to(self, stage: str) -> bool:
        """Move to ``stage``. Returns False (and stays) when ``stage`` is
        ``drafting`` and the gate is shut, or the stage is unknown."""
        if stage != STOPPED and stage not in STAGES:
            return False
        if stage in ("drafting", "review", "done") and not self.may_draft()[0]:
            return False
        self.stage = stage
        self.updated = _now()
        return True

    def agree_outline(self, beats: List[Dict[str, Any]]) -> None:
        self.outline = {"beats": list(beats), "agreed": _now()}

    def agree_payoff(self, payoff: Dict[str, Any]) -> None:
        self.payoff = dict(payoff, agreed=_now())

    def approve(self, words: str = "", choose_each: bool = False) -> None:
        self.approval = {"date": _now(), "words": words, "choose_each": bool(choose_each)}

    def answer(self, key: str, question: str, answer: Any, field_: str = "",
               saved: bool = False) -> None:
        self.answers = [a for a in self.answers if a.get("key") != key]
        self.answers.append({"key": key, "question": question, "answer": answer,
                             "field": field_, "saved": bool(saved)})

    def answers_by_key(self) -> Dict[str, Any]:
        return {a["key"]: a.get("answer") for a in self.answers}


def _and(items: List[str]) -> str:
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


# ── What a resumed session checks ───────────────────────────────────────

def plan_hash(chapter: Any) -> str:
    pl = getattr(chapter, "planning", None)
    try:
        data = pl.model_dump(mode="json", exclude={"feedback", "notes", "todos"}) if pl else {}
    except Exception:
        data = {}
    return _hash(json.dumps(data, sort_keys=True, default=str))


def earlier_hash(project: Any, chapter: Any) -> str:
    from src.data import drafted_text as dt
    from src.ai import adaptation
    out = []
    for ch in dt._chapters(project):
        if ch is chapter or getattr(ch, "id", None) == getattr(chapter, "id", ""):
            break
        out.append(adaptation.text_of(project, ch) or "")
    return _hash("\n\u0000\n".join(out))


def path_for(project_path: str) -> Optional[Path]:
    """``<project>.drafting.json`` beside the project file (None with no file yet)."""
    if not project_path:
        return None
    p = Path(project_path)
    stem = p.name.split(".")[0] or "project"
    return p.parent / f"{stem}{SUFFIX}"


class Sessions:
    """The open project's drafting sessions."""

    def __init__(self, project_path: str = ""):
        self.path = path_for(project_path)
        self.sessions: List[Session] = []
        self.genre_asked: List[str] = []          # A.51: "card.convention" asked once
        self.unreadable = ""
        self.load()

    def load(self) -> None:
        from src.data import safe_store
        self.sessions, self.unreadable, self.genre_asked = [], "", []
        if self.path is None or not self.path.exists():
            return
        data = safe_store.load(self.path, None, expect=dict)
        if data is None:
            self.unreadable = (f"“{self.path.name}” could not be read; it was kept aside and a "
                               "fresh one started.")
            return
        self.sessions = [Session.from_dict(s) for s in data.get("sessions", [])
                         if isinstance(s, dict)]
        asked = data.get("genre_asked", [])
        self.genre_asked = [str(x) for x in asked] if isinstance(asked, list) else []

    def save(self) -> bool:
        """Atomic. No file until there is a session to keep."""
        from src.data import safe_store
        if self.path is None:
            return False
        if not self.sessions and not self.genre_asked and not self.path.exists():
            return False
        data = {"version": VERSION, "sessions": [asdict(s) for s in self.sessions]}
        if self.genre_asked:                     # A.51: only once something was asked
            data["genre_asked"] = list(self.genre_asked)
        return bool(safe_store.save(self.path, data))

    def moved_to(self, project_path: str) -> None:
        """The project was saved under a new name: its sessions go with it
        (written at the next save); a file already there is never written over."""
        new = path_for(project_path)
        if new == self.path:
            return
        self.path = new
        if new is not None and new.exists():
            self.unreadable = "a drafting file is already there"
            self.sessions = []
            self.load()

    # ── The list ────────────────────────────────────────────────────

    def for_chapter(self, chapter_id: str) -> Optional[Session]:
        """The chapter's open session (one at a time)."""
        return next((s for s in self.sessions if s.chapter_id == chapter_id and s.open), None)

    def get(self, sid: str) -> Optional[Session]:
        return next((s for s in self.sessions if s.id == sid), None)

    def start(self, project: Any, chapter: Any, *, target: str = "chapter_draft",
              chat_id: str = "") -> Session:
        """The chapter's open session, or a new one (with the hashes taken now)."""
        cid = getattr(chapter, "id", "") if chapter is not None else ""
        cur = self.for_chapter(cid) if cid else None
        if cur is not None:
            return cur
        s = Session(target=target if target in TARGETS else "chapter_draft", chapter_id=cid,
                    chat_id=chat_id)
        if chapter is not None:
            s.plan_hash = plan_hash(chapter)
            s.earlier_hash = earlier_hash(project, chapter)
        self.sessions.append(s)
        return s

    def stop(self, s: Session) -> None:
        s.stage = STOPPED
        s.updated = _now()

    def changed(self, project: Any, chapter: Any, s: Session) -> Tuple[List[str], str]:
        """(what changed since the session last looked, the stage to go
        back to: '' when nothing did). The hashes are taken again."""
        what, back = [], ""
        now_plan, now_earlier = plan_hash(chapter), earlier_hash(project, chapter)
        try:
            from src.models import project_kind as pk
            w = pk.word(project, "chapter")
        except Exception:
            w = "chapter"
        if s.earlier_hash and now_earlier != s.earlier_hash:
            what.append(f"an earlier {w} was changed")
            back = "blocks"
        if s.plan_hash and now_plan != s.plan_hash:
            what.append(f"this {w}'s plan was changed")
            if not back:
                back = "outline" if s.outline.get("agreed") else "questions"
        if back and STAGES.index(back) < STAGES.index(s.stage if s.stage in STAGES else "known"):
            s.stage = back
            if back in ("blocks", "questions", "outline"):
                s.approval = {}
            if back in ("blocks", "questions"):
                s.outline = dict(s.outline, agreed="") if s.outline else {}
        else:
            back = ""
        s.plan_hash, s.earlier_hash = now_plan, now_earlier
        return what, back
