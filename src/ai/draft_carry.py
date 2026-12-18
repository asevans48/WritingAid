"""Carrying a drafted chapter back into the project (piece A.23, 4 Dec).

After the draft is in the chapter, one message offers, each line its own
tick, and nothing is made until **Make the changes** (one Undo):

* tick the beats the checks found written (``StoryEvent.completed``);
* fill the chapter's description, if it is empty, from the outline;
* give a page to each new name the writer agreed in the talk (a short
  record the writer fills in; no model);
* keep the continuity read's facts in the fact sheet (``Ledger.record``),
  so the next chapter's check has them;
* note the threads the chapter moved (a subplot note on the chapter);
* keep the writer's lasting decisions from the talk in story memory, as
  "suggested" until accepted.

The habits noticed in the writer's changes are said under it with their
own links (``draft_habits``; **Keep as rules · Show me · Not rules**):
they are never made by **Make the changes**.
"""

from __future__ import annotations

import copy
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Sequence

LINKS = ("Make the changes", "Not now")


@dataclass
class Line:
    key: str
    words: str
    ticked: bool = True
    data: Any = None


def _s(x: Any) -> str:
    return " ".join(str(x or "").split()).strip()


def _word(project: Any) -> str:
    try:
        from src.models import project_kind as pk
        return pk.word(project, "chapter")
    except Exception:
        return "chapter"


def offer(project: Any, chapter: Any, session: Any, report: Any, *, brief: Any = None
          ) -> List[Line]:
    """The lines to offer, from the session and the report. Nothing is changed."""
    from src.ai import draft_ideas
    w = _word(project)
    out: List[Line] = []
    beats = (session.outline or {}).get("beats") or []
    written = []
    for d in getattr(report, "done", None) or []:
        if not [f for f in d.notes if getattr(f, "kind", "") in ("beat_outcome", "beat_people")
                and getattr(f, "weight", "") == "fix"]:
            written.append(_s(beats[d.index].get("text")) if d.index < len(beats) else d.title)
    events = {_s(e.text).lower(): e for e in chapter.planning.events or []}
    tick = [t for t in written if t.lower() in events and not events[t.lower()].completed]
    if tick:
        out.append(Line("tick_beats", f"Tick {len(tick)} {'beat' if len(tick) == 1 else 'beats'} "
                                      f"written in the Planner", data=tick))
    if not _s(chapter.planning.description) and beats:
        desc = " ".join(_s(b.get("text")) + "." for b in beats)[:600]
        out.append(Line("description", f"Fill the {w}'s description from the outline", data=desc))
    if brief is not None:
        said = [_s(a.get("answer")) for a in session.answers]
        new: List[str] = []
        for text in said:
            for n in draft_ideas._new_names(text, brief):
                if n not in new and n in (report.text if report is not None else ""):
                    new.append(n)
        for i in draft_ideas.taken(session):
            for n in i.get("adds") or []:
                if n not in new and n in (report.text if report is not None else ""):
                    new.append(n)
        for n in new:
            out.append(Line(f"page:{n}", f"Give {n} a page", data=n))
    facts = list(getattr(report, "facts", None) or [])
    if facts:
        out.append(Line("facts", f"Keep {len(facts)} facts from the read in the fact sheet",
                        data=facts))
    threads = []
    for b in beats:
        for m in b.get("marks") or []:
            if str(m).startswith("thread:"):
                name = m.split(":", 1)[1].strip()
                if name and name not in threads:
                    threads.append(name)
    if threads:
        out.append(Line("threads", "Note the threads it moved: " + ", ".join(threads),
                        data=threads))
    try:
        from src.ai import story_memory
        decisions = [a for a in session.answers if _s(a.get("answer"))
                     and not a.get("saved") and story_memory.has_decision(_s(a.get("answer")))]
    except Exception:
        decisions = []
    for k, a in enumerate(decisions[:4]):
        out.append(Line(f"memory:{k}", f"Keep in story memory: “{_s(a['answer'])[:90]}”",
                        data=_s(a["answer"])))
    return out


def words(lines: Sequence[Line], habits_text: str = "") -> str:
    if not lines and not habits_text:
        return ""
    out = []
    if lines:
        out.append("Carry it back into the project? Untick what you do not want:")
        out += [f"[{'x' if l.ticked else ' '}] {l.words}" for l in lines]
        out += ["", " · ".join(LINKS)]
    if habits_text:
        out += ["", habits_text]
    return "\n".join(out)


@dataclass
class Made:
    note: str
    undo: Callable[[], str]
    done: List[str] = field(default_factory=list)


def make(project: Any, chapter: Any, lines: Sequence[Line], *, text: str = "",
         scope: Optional[str] = None) -> Made:
    """Make the ticked lines, all with one undo."""
    from src.ai import plan_changes
    plan_before = plan_changes.snapshot(chapter.planning)
    chars_before = list(getattr(project, "characters", None) or [])
    memory_before = list(getattr(project, "story_memory", None) or [])
    ledger_undo: List[Callable[[], None]] = []
    done: List[str] = []
    for line in lines:
        if not line.ticked:
            continue
        if line.key == "tick_beats":
            d: List[str] = []
            plan_changes.apply_plan(chapter.planning, {"complete_events": list(line.data)}, d)
            done.append(f"{len(line.data)} beats ticked")
        elif line.key == "description":
            chapter.planning.description = line.data
            done.append("the description filled")
        elif line.key.startswith("page:"):
            from src.models.project import Character
            import uuid
            project.characters.append(Character(
                id=uuid.uuid4().hex[:8], name=line.data, character_type="minor",
                notes="Named while drafting in the chat; fill in the page."))
            done.append(f"a page for {line.data}")
        elif line.key == "facts":
            und = _keep_facts(project, chapter, text, line.data, scope)
            if und is not None:
                ledger_undo.append(und)
                done.append(f"{len(line.data)} facts kept")
        elif line.key == "threads":
            from src.models.project import SubplotNote
            from src.models import plot_reading       # J.7: a linked subplot can be named
            subs = {(_s(s.title)).lower(): s for s in
                    getattr(plot_reading.plot_here(project), "subplots", None) or []}
            for name in line.data:
                sp = subs.get(name.lower())
                chapter.planning.subplot_notes.append(SubplotNote(
                    title=name, content="Moved in the drafted chapter.",
                    subplot_id=getattr(sp, "id", "") if sp else ""))
            done.append("the threads noted")
        elif line.key.startswith("memory:"):
            from src.ai import story_memory
            if story_memory.add(project, line.data, source="drafting", suggested=True):
                done.append("a decision kept in story memory")

    def undo() -> str:
        plan_changes.restore(chapter.planning, plan_before)
        project.characters = chars_before
        project.story_memory = memory_before
        for u in ledger_undo:
            u()
        return "The project is as it was before the draft was carried back."
    return Made("Carried back: " + "; ".join(done) + "." if done else "Nothing was changed.",
                undo, done)


def _keep_facts(project: Any, chapter: Any, text: str, facts: List[Dict[str, Any]],
                scope: Optional[str]) -> Optional[Callable[[], None]]:
    try:
        from src.ai import story_ledger
        ledger = story_ledger.for_project(project, scope, {chapter.id: text})
        old = copy.deepcopy(ledger.entries.get(chapter.id))
        if not ledger.record(chapter, text, story_ledger._hash(text), facts):
            return None
    except Exception as e:                                  # noqa: BLE001
        print(f"[draft carry] facts: {e}")
        return None

    def undo() -> None:
        from src.data import readiness_state as rs

        def change(data):
            per = (data.get(story_ledger.KEY) or {}).get(rs.scope_key(scope), {})
            if old is None:
                per.pop(chapter.id, None)
            else:
                per[chapter.id] = old
        rs.update(project, change)
    return undo
