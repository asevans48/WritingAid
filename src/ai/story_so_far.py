"""The story so far, kept and given to the model (piece A.39, 4 Dec).

The writer: "we may need to make a summary of the story available."
Read as: the model that asks the drafting questions, reads a told plan,
revises a chapter or talks a critique over should know what has happened
up to that chapter, in a form small enough to fit, and the writer should
be able to see and correct it (checklist A.39 (a)).

* **Kept** (:class:`Store`): one entry per chapter in
  ``<project>.story.json`` beside the project: the chapter's id, the hash
  of its text and of its plan's description, the summary, where it came
  from (``model``, ``plan``, ``rules``, ``writer``) and when. Written only
  when a summary is made or corrected (rule 11). An unreadable file is
  set aside and said, never taken for empty (rule 15). It follows the
  project on Save As (:meth:`Store.moved_to`).
* **Made** (:func:`summary`): with a model (the Book check model), one
  request per chapter (a long chapter in parts); with none, from the
  chapter's plan or its scenes by plain rules (``series_recap``). A
  chapter's entry is stale when its text changes; a writer's correction
  is never overwritten by a model and is said to be stale instead.
* **Given** (:func:`up_to`, :func:`whole`): the story before a chapter,
  fitted to a room in characters: the nearest two chapters whole, the
  ones before to a sentence each, the oldest folded into one line;
  always in story order, in the manuscript that is open. It never makes
  a request: a chapter with no entry gets the plain summary.

No Qt.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence

SUFFIX = ".story.json"
VERSION = 1
MODEL, PLAN, RULES, WRITER = "model", "plan", "rules", "writer"
#: The nearest chapters given whole in :func:`up_to`.
WHOLE_NEAR = 2
#: A part of a long chapter read at once, in characters.
PART_CHARS = 24_000


def _s(x: Any) -> str:
    return " ".join(str(x or "").split()).strip()


def _hash(text: str) -> str:
    return hashlib.sha1((text or "").encode("utf-8")).hexdigest()[:16]


def _text(chapter: Any) -> str:
    return getattr(chapter, "content", "") or ""


def _plan_desc(chapter: Any) -> str:
    return _s(getattr(getattr(chapter, "planning", None), "description", ""))


def chapters(project: Any) -> List[Any]:
    """The open manuscript's chapters, in story order."""
    from src.ai import plan_changes
    return plan_changes._chapters(project)


# ── Kept ─────────────────────────────────────────────────────────────────

@dataclass
class Entry:
    chapter_id: str
    summary: str
    by: str = RULES
    text_hash: str = ""
    plan_hash: str = ""
    when: str = field(default_factory=lambda: datetime.now().isoformat(timespec="seconds"))

    def stale(self, chapter: Any) -> bool:
        return self.text_hash != _hash(_text(chapter)) or (
            not _s(_text(chapter)) and self.plan_hash != _hash(_plan_desc(chapter)))


def path_for(project_path: str) -> Optional[Path]:
    if not project_path:
        return None
    p = Path(project_path)
    return p.parent / f"{p.name.split('.')[0] or 'project'}{SUFFIX}"


class Store:
    def __init__(self, project_path: str = ""):
        self.path = path_for(project_path)
        self.entries: Dict[str, Entry] = {}
        self.unreadable = ""
        self.load()

    def load(self) -> None:
        from src.data import safe_store
        self.entries, self.unreadable = {}, ""
        if self.path is None or not self.path.exists():
            return
        data = safe_store.load(self.path, None, expect=dict)
        if data is None:
            self.unreadable = (f"“{self.path.name}” could not be read; it was left as it is and "
                               "the summaries are made afresh.")
            self.path = None                      # never written over (rule 15)
            return
        for e in data.get("chapters", []) or []:
            if isinstance(e, dict) and e.get("chapter_id"):
                self.entries[e["chapter_id"]] = Entry(
                    **{k: e.get(k, "") for k in ("chapter_id", "summary", "by", "text_hash",
                                                 "plan_hash", "when")})

    def save(self) -> bool:
        from src.data import safe_store
        if self.path is None or (not self.entries and not self.path.exists()):
            return False
        data = {"version": VERSION, "chapters": [asdict(e) for e in self.entries.values()]}
        return bool(safe_store.save(self.path, data))

    def moved_to(self, project_path: str) -> None:
        new = path_for(project_path)
        if new is None or new == self.path:
            return
        if new.exists():
            self.path = new
            self.load()
            return
        self.path = new

    def get(self, chapter_id: str) -> Optional[Entry]:
        return self.entries.get(chapter_id)

    def put(self, chapter: Any, summary: str, by: str) -> Entry:
        e = Entry(chapter_id=chapter.id, summary=_s(summary), by=by,
                  text_hash=_hash(_text(chapter)), plan_hash=_hash(_plan_desc(chapter)))
        self.entries[chapter.id] = e
        return e


def store_for(project: Any) -> Store:
    return Store(getattr(project, "project_path", "") or "")


# ── Made ─────────────────────────────────────────────────────────────────

def plain(project: Any, chapter: Any) -> tuple:
    """(the summary with no model, where it came from)."""
    text = _text(chapter)
    if not _s(text):
        desc = _plan_desc(chapter)
        return ((f"Planned, not written: {desc}" if desc else "Nothing written or planned yet."),
                PLAN)
    try:
        from src.ai import series_recap
        scope = getattr(project, "active_subproject_id", None)
        s, src = series_recap.summary_of(project, scope, chapter, text)
        return s, (PLAN if src == "plan" else RULES)
    except Exception as e:                                  # noqa: BLE001
        print(f"[story so far] plain: {e}")
        return " ".join(text.split()[:60]) + "…", RULES


PROMPT = ("Summarise this chapter of the writer's story in three to five sentences: what "
          "happens, in order; who is there; what has changed by its end; what is left open. "
          "Use the chapter's own names. Judge nothing, and say nothing the text does not say. "
          "Plain sentences only, no heading.")


#: X.10: a summary's reply, and the most parts one chapter is read in.
REPLY_WANT, MOST_PARTS = 400, 24
from src.ai.prompt_standard import register as _register   # S.17: in the bank, where written

SYSTEM = _register("reading.so_far",
                   "You summarise a writer's chapter for their own notes. You never invent.")


class _Said:
    """S.17: what is said around a part: the system prompt (from the bank,
    the house rules once, ``rules_readings``), the ask, the part's tag and its
    label's word in the kind's words (``kind_readings``). Both off: as before."""

    def __init__(self, project: Any = None, llm: Any = None):
        from src.ai import reading_kind as rk
        self.system = rk.system("reading.so_far", SYSTEM, llm, project, rk.LETTER,
                                lambda t: rk.words(project, t))
        self.sized = rk.measured(SYSTEM, self.system)
        self.ask = rk.words(project, PROMPT)
        self.tag = rk.slots(project, "<chapter>")[1:-1]
        self.word = rk.words(project, "Chapter")


def _parts(llm: Any, text: str, label: str, said: Optional[_Said] = None) -> List[str]:
    """The chapter in parts of :data:`PART_CHARS` as before, or smaller ones
    when that does not fit the model (X.10: sized to the room, each ending
    at a paragraph where it can), so every part is read whole."""
    size = PART_CHARS
    said = said or _Said()
    tag, ask, system = said.tag, said.ask, said.sized
    try:
        from src.ai import context_budget as cb
        limit = cb.room(llm, REPLY_WANT)
        probe = text[:size]
        used = cb.count_messages(llm, f"{label} (part 99 of 99):\n\n<{tag}>\n{probe}\n"
                                 f"</{tag}>\n\n{ask}", system, None)
        if limit and used > limit and len(probe) > 0:
            fixed = cb.count_messages(llm, f"{label} (part 99 of 99):\n\n<{tag}>\n\n"
                                      f"</{tag}>\n\n{ask}", system, None)
            per_char = max(1e-6, (used - fixed) / len(probe))
            size = max(1000, int((limit - fixed) / per_char * 0.9))
            size = max(size, -(-len(text) // MOST_PARTS))
    except Exception as e:                                  # noqa: BLE001
        print(f"[story so far] sizing: {e}")
    if size >= PART_CHARS:
        return [text[i:i + PART_CHARS] for i in range(0, len(text), PART_CHARS)] or [text]
    parts, at = [], 0
    while at < len(text):
        end = min(len(text), at + size)
        if end < len(text):
            nl = text.rfind("\n", at + size // 2, end)
            end = nl + 1 if nl > 0 else end
        parts.append(text[at:end])
        at = end
    return parts or [text]


def _ask(llm: Any, text: str, label: str, private: Sequence[str],
         said: Optional[_Said] = None) -> str:
    from src.ai import model_room, privacy
    said = said or _Said()
    body = privacy.redact(text, private) if private else text
    prompt = f"{label}:\n\n<{said.tag}>\n{body}\n</{said.tag}>\n\n{said.ask}"
    system = said.system
    try:
        out = llm.generate_text(prompt, system_prompt=system, temperature=0.2,
                                max_tokens=model_room.fit(llm, prompt, system, REPLY_WANT)) or ""
    except Exception as e:                                  # noqa: BLE001
        print(f"[story so far] {e}")
        return ""
    if out.startswith("Error generating text:"):
        return ""
    return _s(re.sub(r"(?is)<think>.*?</think>", "", out))


def _strange_names(summary: str, text: str, label: str = "") -> List[str]:
    known = {w.lower() for w in re.findall(r"[A-Za-z’']+", text + " " + label)}
    known |= {"chapter", "part", "episode", "section"}
    out = []
    for sent in re.split(r"(?<=[.!?])\s+", summary):
        for w in re.findall(r"[A-Za-z’']+", sent)[1:]:
            base = w.removesuffix("’s").removesuffix("'s")
            if base[:1].isupper() and base.lower() not in known and base not in out:
                out.append(base)
    return out


def summary(project: Any, chapter: Any, llm: Any = None, store: Optional[Store] = None,
            *, again: bool = False) -> Entry:
    """The chapter's entry: kept when fresh; else made (and kept). A
    writer's correction is returned as it is, even when stale."""
    store = store if store is not None else store_for(project)
    have = store.get(chapter.id)
    if have is not None and (have.by == WRITER or (not again and not have.stale(chapter))):
        return have
    text = _text(chapter)
    said = _Said(project, llm)                              # S.17: as before with its switches off
    label = f"{said.word} {getattr(chapter, 'number', '')}: {_s(getattr(chapter, 'title', ''))}"
    if llm is not None and _s(text):
        from src.ai import privacy
        private = privacy.terms(project)
        parts = _parts(llm, text, label, said)
        got = [_ask(llm, p, label + (f" (part {k} of {len(parts)})" if len(parts) > 1 else ""),
                    private, said) for k, p in enumerate(parts, 1)]
        made = " ".join(g for g in got if g)
        if made:
            strange = _strange_names(made, text, label)
            if strange:                                     # a name not in the chapter: not kept
                made = " ".join(s for s in re.split(r"(?<=[.!?])\s+", made)
                                if not any(n in s for n in strange))
            if made:
                e = store.put(chapter, made, MODEL)
                store.save()
                return e
    s, by = plain(project, chapter)
    e = store.put(chapter, s, by)
    store.save()
    return e


def correct(project: Any, chapter: Any, words: str, store: Optional[Store] = None) -> Entry:
    store = store if store is not None else store_for(project)
    e = store.put(chapter, words, WRITER)
    store.save()
    return e


def missing(project: Any, before: Any = None, store: Optional[Store] = None) -> List[Any]:
    """Chapters (before ``before``, or all) with text and no fresh entry."""
    store = store if store is not None else store_for(project)
    out = []
    for c in chapters(project):
        if before is not None and c.id == getattr(before, "id", None):
            break
        e = store.get(c.id)
        if _s(_text(c)) and (e is None or (e.stale(c) and e.by != WRITER)):
            out.append(c)
    return out


def read_all(project: Any, todo: Sequence[Any], llm: Any, store: Optional[Store] = None,
             should_stop: Callable[[], bool] = lambda: False,
             progress: Callable[[str], None] = lambda s: None) -> int:
    """Each chapter in ``todo`` summarised, one request at a time."""
    store = store if store is not None else store_for(project)
    n = 0
    for i, c in enumerate(todo, 1):
        if should_stop():
            break
        progress(f"Reading chapter {getattr(c, 'number', i)} ({i} of {len(todo)})")
        summary(project, c, llm, store, again=True)
        n += 1
    return n


# ── Given ────────────────────────────────────────────────────────────────

def _line(project: Any, chapter: Any, store: Store) -> str:
    e = store.get(chapter.id)
    text = e.summary if e is not None and (e.by == WRITER or not e.stale(chapter)) else \
        plain(project, chapter)[0]
    return text


def _first(sentence_text: str) -> str:
    m = re.match(r"(.+?[.!?])(?:\s|$)", sentence_text)
    return m.group(1) if m else sentence_text


def _word(project: Any) -> str:
    try:
        from src.models import project_kind as pk
        return pk.word(project, "chapter")
    except Exception:
        return "chapter"


def up_to(project: Any, chapter: Any, room: int = 6000, store: Optional[Store] = None) -> str:
    """The story before ``chapter``, in story order, within ``room``
    characters. Private terms taken out."""
    store = store if store is not None else store_for(project)
    before = []
    for c in chapters(project):
        if chapter is not None and c.id == getattr(chapter, "id", None):
            break
        before.append(c)
    return _fit(project, before, room, store)


def whole(project: Any, room: int = 12000, store: Optional[Store] = None) -> str:
    store = store if store is not None else store_for(project)
    return _fit(project, chapters(project), room, store)


def _fit(project: Any, chs: List[Any], room: int, store: Store) -> str:
    if not chs:
        return ""
    w = _word(project).capitalize()
    heads = [f"{w} {getattr(c, 'number', '')}, {_s(getattr(c, 'title', ''))}" for c in chs]
    full = [_line(project, c, store) for c in chs]
    lines = [f"{h}: {s}" for h, s in zip(heads, full)]
    n = len(chs)
    # Older than the nearest two: a sentence each, the oldest first.
    for i in range(0, max(0, n - WHOLE_NEAR)):
        if len("\n".join(lines)) <= room:
            break
        lines[i] = f"{heads[i]}: {_first(full[i])}"
    # Still too long: the oldest folded into one line, more of them each time.
    shortened = list(lines)
    k = 0
    while len("\n".join(lines)) > room and k < n - 1:
        k += 1
        rest = shortened[k + 1:]
        fold = f"{w}s {getattr(chs[0], 'number', 1)} to {getattr(chs[k], 'number', k + 1)}: " + \
            " ".join(_first(full[j]) for j in range(k + 1))
        room_left = max(80, room - len("\n".join(rest)) - 1)
        lines = [fold[:room_left].rstrip() + ("…" if len(fold) > room_left else "")] + rest
    out = "\n".join(lines)[:room]
    from src.ai import privacy
    private = privacy.terms(project)
    return privacy.redact(out, private) if private else out


def shown(project: Any, store: Optional[Store] = None) -> str:
    """The summaries as the chat shows them, each marked."""
    store = store if store is not None else store_for(project)
    w = _word(project).capitalize()
    out = []
    for c in chapters(project):
        e = store.get(c.id)
        if e is None:
            s, by = plain(project, c)
            mark = "no summary kept yet; from " + ("its plan" if by == PLAN else "its scenes")
        else:
            s = e.summary
            mark = {MODEL: "the model's", PLAN: "from its plan", RULES: "from its scenes",
                    WRITER: "yours"}.get(e.by, e.by)
            if e.stale(c):
                mark += "; the chapter has changed since" + (
                    ", so it may be out of date" if e.by == WRITER else ": say “read chapter "
                    f"{getattr(c, 'number', '')} again”")
        out.append(f"**{w} {getattr(c, 'number', '')}, {_s(c.title)}** ({mark}): {s}")
    return "\n\n".join(out) or f"There are no {_word(project)}s yet."
