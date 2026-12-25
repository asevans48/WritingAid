"""The revision's tools for the chat's model (A.35, 4 Dec).

Five tags, documented by tier through ``tool_registry``:

* ``revision_notes`` reads only: a chapter's notes from its newest
  critique (and the open revision's answers), run in the lookup round
  like any lookup;
* ``start_revision`` offers **Start · Not now** for a chapter (A.34);
* ``propose_change`` one change to one passage: the words quoted must be
  in the chapter once, and the new words must pass the version checks of
  A.31 (``revise_engine.Engine.check``). Only after the writer's yes is it
  put into the chapter's AI draft as one highlighted change, which
  **Put back** undoes. At most three in a reply;
* ``make_main_draft`` the reviewed AI draft made the chapter's main
  draft; says how many highlights are left;
* ``delete_old_draft`` deletes the draft that was main before; never the
  main one; cannot be taken back, and says so.

The four that change something are asked first, under the reply
(``src/ui/revise_tools_ui.py``). Offered in the general and the chapter
focus chats when the message is about the critique, a revision or a
draft; never in Write mode. No Qt here.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Sequence, Tuple

from src.ai import revise_notes as rn, revise_session as rs, tool_registry
from src.ai.tool_registry import Tool

READS = "revision_notes"
TAGS = ("start_revision", "propose_change", "make_main_draft", "delete_old_draft")
PASSAGE = ("passage_in_hand", "find_passage")          # A.45: reads only (passage_tools)
ALL = (READS,) + PASSAGE + TAGS
MOST_PROPOSED = 3                    # propose_change tags acted on in one reply

_WANTED = re.compile(r"\b(?:critique|revis\w*|main draft|old draft|highlight\w*|the notes?)\b",
                     re.I)


def wanted(message: str, mode: str, context: Optional[Dict[str, Any]] = None) -> bool:
    """Whether this message is offered the revision's tools: it is about
    the critique, a revision or a draft; or (A.45) a passage is in hand, or
    the message is about a piece of the chapter. Never in Write mode."""
    if mode == "writer":
        return False
    if _WANTED.search(message or ""):
        return True
    if (context or {}).get("passage"):
        return True
    from src.ai import passage_ref
    return passage_ref.about_a_piece(message or "")


def _s(x: Any) -> str:
    return "" if x is None else str(x).strip()


def _chapters(project: Any) -> List[Any]:
    try:
        from src.ai import manuscript_tools
        return manuscript_tools._chapters(project)
    except Exception:                                       # noqa: BLE001
        return list(getattr(getattr(project, "manuscript", None), "chapters", None) or [])


def chapter_for(project: Any, ref: Any, open_chapter: Any = None) -> Any:
    """The chapter a tool names; with none named, the open chapter, else
    the one chapter with an open revision or kept notes."""
    ref = _s(ref)
    chapters = _chapters(project)
    if ref and ref.lower() not in ("this", "current", "open"):
        try:
            from src.ai import manuscript_tools
            found = manuscript_tools._find(chapters, ref)
            if found is not None:
                return found
        except Exception:                                   # noqa: BLE001
            pass
        return None
    if open_chapter is not None:
        return open_chapter
    st = rs.store_for(project)
    open_ids = {s.chapter_id for s in (st.sessions if st else []) if s.open}
    kept = set(rn._KEPT.get(rn._key(project), {}))
    ids = open_ids or kept
    if len(ids) == 1:
        return next((c for c in chapters if c.id in ids), None)
    return None


def _label(chapter: Any, word: str = "chapter") -> str:
    return f"{word} {getattr(chapter, 'number', '')}".strip()


def notes_for(project: Any, chapter: Any) -> Tuple[List[rn.Note], Optional[rs.Session]]:
    """The open revision's notes (with the writer's answers), else the
    newest critique's."""
    st = rs.store_for(project)
    s = st.for_chapter(chapter.id) if st is not None else None
    if s is not None and s.notes:
        return s.note_list(), s
    return rn.newest(project, chapter)[0], s


# ── revision_notes ────────────────────────────────────────────────────

def handle_revision_notes(params: Dict[str, Any], project: Any, rag_search: Any = None,
                          open_chapter: Any = None) -> str:
    if project is None:
        return "(revision_notes: no project is open)"
    ref = params.get("chapter") or params.get("ref") or params.get("number")
    ch = chapter_for(project, ref, open_chapter)
    if ch is None:
        return ("(revision_notes: name the chapter, e.g. {\"chapter\": \"5\"}; "
                f"“{_s(ref)}” was not found)" if ref else
                "(revision_notes: name the chapter, e.g. {\"chapter\": \"5\"})")
    notes, s = notes_for(project, ch)
    label = _label(ch)
    if not notes:
        return (f"(revision_notes: no critique notes are kept for {label}. The writer can run "
                "Revise ▸ Critique on it first.)")
    lines = [f"NOTES FOR {label.upper()} “{getattr(ch, 'title', '')}” "
             f"({len(notes)}; from its newest critique"
             + (", with the writer's answers so far" if s is not None else "") + "):"]
    for i, n in enumerate(rn.order(notes), 1):
        where = (f"at “{n.quote[:140]}”" if n.quote and n.located else
                 "its passage is no longer in the chapter" if n.found == "lost" else
                 "the whole chapter")
        bits = [f"{i}. [{n.weight}] {n.problem}"]
        if n.fix and n.fix != n.problem:
            bits.append(f"fix: {n.fix}")
        bits.append(where)
        if n.state != "open":
            bits.append(f"the writer: {n.state}" + (f" ({n.words})" if n.words else ""))
        if n.by == "model":
            bits.append("a model's reading")
        lines.append(" — ".join(bits))
    if s is not None and s.changes:
        left = sum(1 for c in s.change_list() if c.open)
        lines.append(f"A revised draft is open: {left} of {len(s.changes)} changes still to "
                     "decide.")
    return "\n".join(lines)


# ── propose_change ───────────────────────────────────────────────────

class Proposal:
    def __init__(self, data: Dict[str, Any]):
        self.data = data or {}
        self.quote = _s(self.data.get("quote") or self.data.get("old"))
        self.new = self.data.get("new")
        if self.new is None:
            self.new = self.data.get("text")
        self.new = "" if self.new is None else str(self.new).strip()
        self.note = _s(self.data.get("note") or self.data.get("why"))
        self.ref = self.data.get("chapter") or self.data.get("ref")
        self.start = self.end = -1
        self.ok = False
        self.why = ""
        self.notes: List[str] = []           # what the checks noticed, not blocking

    def words(self) -> str:
        q = self.quote if len(self.quote) <= 90 else self.quote[:87] + "…"
        n = self.new if len(self.new) <= 90 else self.new[:87] + "…"
        lead = f"change “{q}” to “{n}”" if self.new else f"cut “{q}”"
        return lead + (f" ({self.note})" if self.note else "")


def _span(quote: str, text: str) -> Tuple[int, int, int]:
    """(start, end, how many times) of ``quote`` in ``text``; spaces and
    curly quotes forgiven."""
    hits = [m.start() for m in re.finditer(re.escape(quote), text)]
    if hits:
        return hits[0], hits[0] + len(quote), len(hits)
    parts = [re.escape(rn._norm(w)) for w in quote.split()]
    if not parts:
        return -1, -1, 0
    loose = re.compile(r"\s+".join(parts))
    norm = rn._norm(text)
    if len(norm) != len(text):
        return -1, -1, 0
    found = list(loose.finditer(norm))
    if not found:
        return -1, -1, 0
    return found[0].start(), found[0].end(), len(found)


def check(project: Any, chapter: Any, text: str, p: Proposal) -> Proposal:
    """Whether ``p`` may be offered: the words quoted are in ``text`` once,
    and the new words pass A.31's version checks."""
    if not p.quote:
        p.why = "it quoted no words of the chapter"
        return p
    start, end, times = _span(p.quote, text)
    if times == 0:
        p.why = "the words it quotes are not in the chapter"
        return p
    if times > 1:
        p.why = f"the words it quotes appear {times} times; it must quote more of them"
        return p
    p.start, p.end = start, end
    if text[start:end].strip() == p.new.strip():
        p.why = "the new words are the same as the old"
        return p
    from src.ai import revise_engine as re_
    if not p.new:                                   # a cut: how the text reads either side
        bad = [f for f in re_.flow(text[max(0, start - 2000):start], "", text[end:end + 2000],
                                   text[start:end]) if f.weight == "fix"]
        if bad:
            p.why = str(bad[0]).rstrip(".")
            return p
        p.ok = True
        return p
    eng = re_.Engine(project, chapter, None, llm=None, versions=1)
    eng.text = text
    note = rn.Note(problem=p.note or "the change asked for", fix=p.note, quote=text[start:end],
                   start=start, end=end, found="exact", state="taken", by="model")
    v = eng.check(re_.Passage(start, end, [note], text=text[start:end]), p.new)
    serious = [f for f in v.fixes if f.kind not in ("untouched", "note")]
    if serious:
        p.why = str(serious[0]).rstrip(".")
        return p
    p.notes = [str(f) for f in v.findings if f.weight == "note"][:2]
    p.ok = True
    return p


def ai_draft(project: Any, chapter: Any) -> Tuple[Optional[rs.Session], int]:
    """The chapter's revision session with an AI draft under review, and
    that draft's number (0 when there is none)."""
    st = rs.store_for(project)
    s = st.for_chapter(chapter.id) if st is not None else None
    n = int((s.drafts or {}).get("revised") or 0) if s is not None else 0
    return s, n


def land(project: Any, chapter: Any, p: Proposal, project_dir: Any = None) -> str:
    """The proposal put into the chapter's AI draft as one pending change
    (a new AI draft when there is none); the main draft untouched."""
    from src.ai import revise_changes as rc, revise_draft
    st = rs.store_for(project)
    if st is None:
        return "Save the project first: a revision is kept beside the project file."
    s, n = ai_draft(project, chapter)
    text = revise_draft.text_of(chapter, n, project_dir) if n else None
    if text is None:
        text = getattr(chapter, "content", "") or ""
        n = 0
    p = check(project, chapter, text, Proposal(p.data))   # against the text it goes into
    if not p.ok:
        return f"Not changed: {p.why}."
    old = text[p.start:p.end]
    new_text = text[:p.start] + p.new + text[p.end:]
    if n:
        if not revise_draft.save(chapter, n, new_text, project_dir):
            return "Not changed: the AI draft could not be written."
    else:
        rev = revise_draft.add(chapter, new_text, project_dir)
        n = rev.revision_number
        if s is None:
            s = st.start(chapter, project=project)
        s.drafts = dict(s.drafts or {}, revised=n)
        s.landed_hash = rn.text_hash(text)
        s.stage = "review"
    change = rc.Change(old=old, new=p.new, notes=[p.note] if p.note else [],
                       before=text[max(0, p.start - 80):p.start],
                       after=new_text[p.start + len(p.new):p.start + len(p.new) + 80],
                       at=p.start)
    s.set_changes(s.change_list() + [change])
    st.save()
    return (f"Changed in the AI draft (#{n}), highlighted: {p.words()}. Your main draft is "
            "as it was; Put back undoes it.")


# ── make_main_draft and delete_old_draft ───────────────────────────────

def main_words(project: Any, chapter: Any) -> Tuple[str, int]:
    """(the question, the AI draft's number) for make_main_draft."""
    s, n = ai_draft(project, chapter)
    if not n:
        return f"{_label(chapter).capitalize()} has no AI draft to make main.", 0
    left = sum(1 for c in s.change_list() if c.open)
    tail = (f"; {left} change{'s are' if left != 1 else ' is'} still highlighted and stay so "
            "until you decide them" if left else "; every change is decided")
    return (f"make the AI draft (#{n}) the main draft of {_label(chapter)}; your present main "
            f"draft is kept as a draft{tail}"), n


def make_main(project: Any, chapter: Any, project_dir: Any = None) -> str:
    from src.ai import revise_draft
    s, n = ai_draft(project, chapter)
    if not n:
        return f"{_label(chapter).capitalize()} has no AI draft to make main."
    ai_text = revise_draft.text_of(chapter, n, project_dir)
    old = revise_draft.make_main(chapter, n, getattr(chapter, "content", "") or "", project_dir)
    if not old:
        return "The AI draft could not be made main; nothing was changed."
    if ai_text is not None:
        chapter.content = ai_text
    s.drafts = dict(s.drafts or {}, was_main=old)
    st = rs.store_for(project)
    if st is not None:
        st.save()
    left = sum(1 for c in s.change_list() if c.open)
    return (f"The AI draft is now the main draft of {_label(chapter)}; the old one is kept as "
            f"version #{old}." + (f" {left} change{'s are' if left != 1 else ' is'} still "
                                 "highlighted." if left else ""))


def old_draft(project: Any, chapter: Any) -> int:
    st = rs.store_for(project)
    for s in reversed(st.sessions if st else []):
        if s.chapter_id == chapter.id and int((s.drafts or {}).get("was_main") or 0):
            n = int(s.drafts["was_main"])
            if n != chapter.active_revision_number and any(
                    r.revision_number == n for r in chapter.revisions):
                return n
    return 0


def delete_words(project: Any, chapter: Any) -> Tuple[str, int]:
    n = old_draft(project, chapter)
    if not n:
        return (f"{_label(chapter).capitalize()} has no old draft from a revision to delete "
                "(the main draft is never deleted)."), 0
    return (f"delete version #{n} of {_label(chapter)}, the main draft before the revision. This "
            "cannot be undone"), n


def delete_old(project: Any, chapter: Any, project_dir: Any = None) -> str:
    from src.ai import revise_draft
    n = old_draft(project, chapter)
    if not n:
        return "There is no old draft to delete."
    if not revise_draft.delete(chapter, n, project_dir):
        return "The old draft could not be deleted."
    st = rs.store_for(project)
    for s in (st.sessions if st else []):
        if s.chapter_id == chapter.id and int((s.drafts or {}).get("was_main") or 0) == n:
            s.drafts = dict(s.drafts, was_main=0, deleted=n)
    if st is not None:
        st.save()
    return f"Version #{n} of {_label(chapter)} is deleted."


# ── Reading the tags in a reply ───────────────────────────────────────

def calls(text: str) -> Tuple[List[Tuple[str, Dict[str, Any]]], List[Any]]:
    """The four asking tags in a reply, in order, read forgivingly."""
    found, broken = tool_registry.find_calls(text or "", TAGS)
    return [(c["tool"], c["params"]) for c in found], broken


def strip(text: str) -> str:
    return tool_registry.strip_calls(text or "", TAGS)


# ── Registered, with their documentation by tier ───────────────────────

_FULL = {
    "revision_notes": "a chapter's notes from its newest critique, numbered, with where each "
                      "is and what the writer has said of it. Reads only; use it before "
                      "talking about a revision.",
    "start_revision": "offers the writer Start · Not now for revising the chapter from its "
                      "critique; nothing changes unless they start. \"notes\" may list note "
                      "numbers to begin with.",
    "propose_change": "one change to one passage: \"quote\" the chapter's words exactly (once "
                      "in the chapter), \"new\" the words to put in their place, \"note\" why. "
                      "Checked first; the writer is asked; it goes into the AI draft when one "
                      "is under review, else into the open draft, highlighted until the writer "
                      "accepts it. At most three in a reply.",
    "make_main_draft": "makes the reviewed AI draft the main draft (asked first; says how many "
                       "highlights are left; the old main draft is kept).",
    "delete_old_draft": "deletes the draft that was main before the revision (asked first; "
                        "never the main draft; cannot be undone).",
}


def _register() -> None:
    rows = [
        (READS, {"chapter": "5"}, "a chapter's critique notes", True),
        ("start_revision", {"chapter": "5"}, "offer to revise it from its critique (asked)",
         False),
        ("propose_change", {"chapter": "5", "quote": "exact words", "new": "new words",
                            "note": "why"}, "one change, highlighted (asked)", False),
        ("make_main_draft", {"chapter": "5"}, "the AI draft made main (asked)", False),
        ("delete_old_draft", {"chapter": "5"}, "delete the old main draft (asked)", False),
    ]
    for name, example, short, reads in rows:
        tool_registry.register(Tool(name=name, example=example, short=short,
                                    handler=handle_revision_notes if reads else None,
                                    reads_only=reads, group="revision", full=_FULL[name]))


_register()


def doc(tier: str) -> str:
    """The tools' documentation at the model's tier: one line each for a
    small model."""
    from src.ai import model_tier
    text = tool_registry.doc(ALL, tier, "REVISION TOOLS")
    if tier != model_tier.SMALL:
        text += ("\nThe four that change something are asked of the writer first. Use them only "
                 "when the writer asks to revise, to change a passage or to settle a draft.")
    return text


HANDLERS = {READS: handle_revision_notes}
from src.ai import passage_tools as _passage_tools   # noqa: E402  (A.45)
HANDLERS.update(_passage_tools.HANDLERS)
