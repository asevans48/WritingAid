"""What must be dealt with before a chapter is drafted (piece A.14, 4 Dec).

:func:`blocks` reads, with no model, what stands in the way of drafting
chapter N, each as a :class:`Block` with its place, a quote where there
is one, the words for the chat and a weight:

**The plan against what is established** (needs no text of chapter N):

* a person the plan uses who died, or was buried, in an earlier chapter;
* a point-of-view person who is not among the chapter's people;
* a place the plan names with no record that no earlier chapter names;
* a time that runs backwards against the chapter before (a year in both);
* a beat that repeats one already ticked in an earlier chapter.

**The earlier chapters themselves**, read from the stored book check,
never run here:

* major findings (``continuity``, ``plot_jumps``,
  ``character_disconnects``) in chapters before N that the writer has not
  dismissed: shown as the model's, with their quote;
* the world check's "dead, then seen again" (no model);
* chapters never checked, or changed since they were: one note, with the
  offer to run the book check first (never forced: on a local model it
  can take a long time).

**What stops the flow** (weight ``stop``): a person in the plan who died
earlier, and an undismissed major finding. The rest are notes (weight
``note``) the writer reads and passes. The chat offers three links for a
stop: Fix it first, Not a problem, Go on anyway (A.24).

No Qt; nothing is written here except by :func:`dismiss`, when asked.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Iterable, List, Optional, Sequence

STOP, NOTE = "stop", "note"
MAJOR_CHECKS = ("continuity", "plot_jumps", "character_disconnects")
_YEAR = re.compile(r"\b(1[0-9]{3}|20[0-9]{2})\b")


@dataclass
class Block:
    key: str
    kind: str
    words: str                        # for the chat, in the writer's words
    weight: str = NOTE
    chapter_id: str = ""
    where: str = ""                   # "chapter 5, “I Go to the Queensferry”"
    quote: str = ""
    source: str = "app"               # "app" (measured) or "model" (the book check's reading)


def _s(x: Any) -> str:
    return " ".join(str(x or "").split()).strip()


def _label(brief: Any, ch: Any) -> str:
    return f"{brief.word()} {ch.number}, “{_s(ch.title)}”"


def _text(project: Any, ch: Any) -> str:
    try:
        from src.ai import adaptation
        return adaptation.text_of(project, ch) or ""
    except Exception:
        return getattr(ch, "content", "") or ""


def _variants(name: str, project: Any) -> List[str]:
    from src.ai.canon_index import character_name_variants
    rec = next((c for c in getattr(project, "characters", []) or []
                if _s(c.name).lower() == _s(name).lower()), None)
    if rec is not None:
        v = character_name_variants([rec]).get(rec.name) or [rec.name]
    else:
        v = [name]
    titles = {"mr", "mr.", "mrs", "mrs.", "miss", "dr", "dr.", "captain", "old", "the"}
    return [x for x in v if x and x.lower().strip(".") not in titles and len(x) > 2]


def _people_in_plan(brief: Any) -> List[str]:
    pl = brief.planning
    names = [_s(n) for n in (getattr(pl, "characters_featured", None) or []) if _s(n)]
    pov = _s(getattr(pl, "pov_character", ""))
    if pov and pov not in names:
        names.insert(0, pov)
    return names


# ── The plan against what is established ───────────────────────────────

def _dead(brief: Any) -> List[Block]:
    from src.ai.world_check import _DEATH
    out: List[Block] = []
    for name in _people_in_plan(brief):
        vars_ = _variants(name, brief.project)
        if not vars_:
            continue
        rx = re.compile(r"\b(?:" + "|".join(re.escape(v) for v in vars_) + r")\b")
        for ch in brief.earlier:
            hit = None
            for s in re.split(r"(?<=[.!?])\s+", _text(brief.project, ch)):
                if rx.search(s) and _DEATH.search(s):
                    hit = s.strip()
                    break
            if hit:
                out.append(Block(
                    key=f"dead:{name.lower()}", kind="dead_in_plan", weight=STOP,
                    chapter_id=ch.id, where=_label(brief, ch), quote=hit[:240],
                    words=(f"{name} is in this {brief.word()}'s plan, but {_label(brief, ch)} "
                           f"says: “{hit[:200]}”")))
                break
    return out


def _pov_absent(brief: Any) -> List[Block]:
    pl = brief.planning
    pov = _s(getattr(pl, "pov_character", ""))
    featured = [_s(n).lower() for n in (getattr(pl, "characters_featured", None) or [])]
    if pov and featured and pov.lower() not in featured:
        return [Block(key=f"pov_absent:{pov.lower()}", kind="pov_absent",
                      words=(f"The {brief.word()} is seen through {pov}'s eyes, but {pov} is "
                             "not among the people in it."))]
    return []


def _unknown_places(brief: Any) -> List[Block]:
    out = []
    for name in brief.named_places:
        rx = re.compile(r"\b" + re.escape(name) + r"\b", re.I)
        if not any(rx.search(_text(brief.project, ch)) for ch in brief.earlier):
            out.append(Block(key=f"place:{name.lower()}", kind="unknown_place",
                             words=(f"“{name}” is in the plan but has no record and no earlier "
                                    f"{brief.word()} names it.")))
    return out


def _time_backwards(brief: Any) -> List[Block]:
    if not brief.earlier:
        return []
    now = _YEAR.findall(_s(getattr(brief.planning, "timeline_position", "")))
    before = _YEAR.findall(_s(getattr(getattr(brief.earlier[-1], "planning", None),
                                      "timeline_position", "")))
    if now and before and int(now[0]) < int(before[-1]):
        return [Block(key="time_backwards", kind="time_backwards",
                      where=_label(brief, brief.earlier[-1]),
                      words=(f"The plan puts this {brief.word()} in {now[0]}, before the "
                             f"{brief.word()} before it ({before[-1]}). If that is a flashback, "
                             "say so; if not, one of them needs changing."))]
    return []


def _norm(t: str) -> str:
    return re.sub(r"[^a-z0-9 ]", "", _s(t).lower())


def _repeated_beats(brief: Any) -> List[Block]:
    from src.ai.rewrite_quality import similarity
    done = [(ch, e) for ch in brief.earlier
            for e in (getattr(getattr(ch, "planning", None), "events", None) or [])
            if getattr(e, "completed", False)]
    out = []
    for e in getattr(brief.planning, "events", None) or []:
        for ch, old in done:
            a = f"{e.text} {e.description}"
            b = f"{old.text} {old.description}"
            if _norm(e.text) == _norm(old.text) or similarity(a, b) >= 0.8:
                out.append(Block(key=f"repeat:{e.id}", kind="repeated_beat",
                                 chapter_id=ch.id, where=_label(brief, ch),
                                 words=(f"The beat “{_s(e.text)}” was already written in "
                                        f"{_label(brief, ch)} (“{_s(old.text)}”).")))
                break
    return out


# ── The earlier chapters ────────────────────────────────────────────────

def _stored(brief: Any) -> List[Block]:
    from src.data import readiness_state as rs
    project = brief.project
    try:
        dismissed = rs.dismissed_keys(project)
    except Exception:
        dismissed = set()
    out: List[Block] = []
    for ch in brief.earlier:
        try:
            stored = rs.stored_chapter(project, brief.scope, ch.id)
        except Exception:
            stored = {}
        results = stored.get("results") or {}
        for name in MAJOR_CHECKS:
            r = results.get(name)
            if not isinstance(r, dict):
                continue
            for it in r.get("items") or []:
                if not isinstance(it, dict) or it.get("verdict") == "cleared":
                    continue
                key = it.get("key") or f"{name}:{ch.id}:{it.get('start', 0)}"
                if key in dismissed:
                    continue
                out.append(Block(
                    key=key, kind=name, weight=STOP, chapter_id=ch.id,
                    where=_label(brief, ch), quote=_s(it.get("text"))[:200], source="model",
                    words=(f"The book check (the model's reading) found in {_label(brief, ch)}: "
                           f"{_s(it.get('reason') or it.get('note'))}")))
    return out


def _world(brief: Any) -> List[Block]:
    if not brief.earlier:
        return []
    try:
        from src.ai import world_check
        found = world_check.scan(brief.project, list(brief.earlier))
    except Exception as e:
        print(f"[draft blocks] world check: {e}")
        return []
    out = []
    for f in found:
        if not f.key.startswith("dead:"):
            continue
        out.append(Block(key=f"world:{f.key}", kind="dead_seen_again", weight=STOP,
                         chapter_id=getattr(f, "chapter_id", ""), quote=_s(f.text)[:200],
                         words=f.what))
    return out


def _unchecked(brief: Any) -> List[Block]:
    from src.ai import readiness as rd
    from src.data import readiness_state as rs
    never, changed = [], []
    for ch in brief.earlier:
        text = _text(brief.project, ch)
        if not text.strip():
            continue
        try:
            stored = rs.stored_chapter(brief.project, brief.scope, ch.id)
        except Exception:
            stored = {}
        if not stored:
            never.append(ch)
        elif stored.get("text_hash") and stored.get("text_hash") != rd.text_hash(text):
            changed.append(ch)
    out = []
    w = brief.word()
    if changed:
        nums = _nums([c.number for c in changed])
        out.append(Block(key="changed_since_check", kind="changed_since_check",
                         words=(f"{w.capitalize()}{'s' if len(changed) > 1 else ''} {nums} "
                                f"{'have' if len(changed) > 1 else 'has'} not been checked since "
                                "you changed them. You can run the book check first.")))
    if never and len(never) == len(brief.earlier):
        out.append(Block(key="never_checked", kind="never_checked",
                         words=(f"No earlier {w} has been through the book check, so I cannot "
                                "say what it would find. You can run it first.")))
    elif never:
        out.append(Block(key="never_checked", kind="never_checked",
                         words=(f"{w.capitalize()}{'s' if len(never) > 1 else ''} "
                                f"{_nums([c.number for c in never])} "
                                f"{'have' if len(never) > 1 else 'has'} never been checked. "
                                "You can run the book check first.")))
    return out


def _nums(ns: Sequence[int]) -> str:
    ns = [str(n) for n in ns]
    return ns[0] if len(ns) == 1 else ", ".join(ns[:-1]) + " and " + ns[-1]


# ── The whole ───────────────────────────────────────────────────────────

def blocks(project: Any, chapter: Any, brief: Optional[Any] = None,
           passed: Iterable[str] = ()) -> List[Block]:
    """Everything to deal with before drafting ``chapter``: stops first.
    ``passed`` are keys the writer already passed in this session."""
    if brief is None:
        from src.ai import draft_brief
        brief = draft_brief.brief_for(project, chapter)
    out: List[Block] = []
    for fn in (_dead, _pov_absent, _unknown_places, _time_backwards, _repeated_beats,
               _stored, _world, _unchecked):
        try:
            out += fn(brief)
        except Exception as e:
            print(f"[draft blocks] {fn.__name__}: {e}")
    skip = set(passed)
    seen, uniq = set(), []
    for b in out:
        if b.key in seen or b.key in skip:
            continue
        seen.add(b.key)
        uniq.append(b)
    from src.ai import privacy
    for b in uniq:
        b.words = privacy.redact(b.words, brief.private)
        b.quote = privacy.redact(b.quote, brief.private)
    return sorted(uniq, key=lambda b: 0 if b.weight == STOP else 1)


def stops(found: Iterable[Block]) -> List[Block]:
    return [b for b in found if b.weight == STOP]


def dismiss(project: Any, block: Block, why: str = "") -> bool:
    """"Not a problem": a book check finding is dismissed as the book
    check dismisses it (so the scorecard agrees); an app finding is only
    passed in the session (the caller keeps its key)."""
    if block.source != "model":
        return False
    from src.data import readiness_state as rs
    return rs.update(project, lambda d: d.setdefault("dismissed", {}).update(
        {block.key: {"why": why or "The writer: not a problem (drafting)."}}))
