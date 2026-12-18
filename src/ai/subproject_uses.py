"""The other subprojects' block in drafting, the critique and the Plot AI
(piece J.11; subprojects.md, *What a model reads from the other
subprojects*).

J.10 built the block (:func:`subproject_context.block`) and gave it to the
chat. This module gives it to the other uses, each only while its entry in
:data:`subproject_context.ON` is on for the model asked
(:func:`subproject_context.use_on`, which honours an entry by tier):

* ``"beat"``: the talk about a beat (``beat_context.for_talk``), the talk
  about a passage or a note (``for_revision``) and a beat's draft
  (``beat_draft.Run``), through :func:`text_for`;
* ``"critique"``: the Critique's reports, through :func:`for_critique` (the
  block rides in the manuscript context the worker hands on, and
  ``report_fit.context_block`` takes it out again as a part of its own,
  :func:`split_critique`);
* ``"plot_ai"``: the Plot assistant, through :func:`mark_plot_ai` (the
  window's context) and :func:`into_plot_ai` (its request, once its model
  is known).

Each is sized by the model's window (``context_plan.ceiling``: the tier's
amount, never more than a quarter of the room), held back for the part
being worked on (G.12's dates), and private values never in it (J.10).
With nothing read, or the use off, every request is byte for byte what it
was. No Qt; no model is asked here.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Sequence, Tuple

from src.ai import subproject_context as sc

#: Tokens for the block by the model's tier (a ceiling: the window holds it).
AMOUNT = {"small": 600, "mid": 1500, "large": 2500, "frontier": 3500, "none": 600}
#: Never more than this share of the room the model's window leaves.
SHARE = 0.25
#: The line after the block in the Critique's reports: a note that rests on
#: another subproject names it (J.11 brief, step 5).
CRITIQUE_ASK = ("Use the background above for one thing only: a plain contradiction, where the "
                "chapter states as fact something the background says is not so (a person "
                "alive who died, another name for the same place, a thing someone lost still "
                "had). Say it as a continuity note and name the subproject (\"contradicts The "
                "Storm, chapter 4\"). A detail the background does not state, says in other "
                "words or leaves open is not a contradiction: say nothing of it.")
#: The first wording, measured 16 Dec (two false alarms on the box).
CRITIQUE_ASK_FIRST = ("If the chapter contradicts anything above, say so as a continuity note "
                      "and name the subproject it contradicts (\"contradicts The Storm, chapter "
                      "4\"). Do not report anything else from it.")
#: The context key the window leaves for the Plot assistant.
PLOT_KEY = "_subprojects"
_OPEN = object()


def room(llm: Any = None, tier: str = "mid", reply_tokens: int = 700) -> int:
    """Tokens for the block: the tier's amount, never more than a quarter of
    what ``llm``'s window leaves."""
    amount = AMOUNT.get(tier or "mid", AMOUNT["mid"])
    if llm is None:
        return amount
    try:
        from src.ai import context_plan
        return context_plan.ceiling(llm, amount, SHARE, reply_tokens)
    except Exception:
        return amount


def _scope_of(project: Any, chapter: Any) -> Optional[str]:
    if chapter is not None:
        try:
            scope, found = project.find_chapter_with_scope(getattr(chapter, "id", ""))
            if found is not None:
                return scope
        except Exception:
            pass
    return getattr(project, "active_subproject_id", None) or None


def fitted(use: str, project: Any, chapter: Any = None, *, llm: Any = None, tier: str = "mid",
           scope: Any = _OPEN, reply_tokens: int = 700, part_id: Optional[str] = None) -> Any:
    """The block for ``use`` (a ``context_budget.Fitted``), or None when the
    use is off for ``llm``, the project has one subproject or nothing is
    read."""
    try:
        if project is None or not sc.several(project) or not sc.use_on(use, llm):
            return None
        if scope is _OPEN:
            scope = _scope_of(project, chapter)
        reads = sc.reads_from(project, scope)
        if not reads:
            return None
        if part_id is None and chapter is not None:
            part_id = getattr(chapter, "id", None)
        got = sc.block(project, scope, llm=llm, room_tokens=room(llm, tier, reply_tokens),
                       tier=tier or "mid", part_id=part_id, reads=reads)
        return got if got.text else None
    except Exception as e:                               # a request never breaks on it
        print(f"[subproject uses] {use}: {e}")
        return None


#: The line after the block in drafting and the talk about a beat or a
#: passage (the mend of 16 Dec: one draft on the box kept a lost hand's
#: empty sleeve and still put "both hands" in his pockets).
BEAT_ASK = ("Background only: where this touches the work, keep to its facts (who is dead stays "
            "dead, what was lost stays lost, a place keeps its name); bring in nothing else "
            "from it.")


def text_for(use: str, project: Any, chapter: Any = None, *, llm: Any = None,
             tier: str = "mid", scope: Any = _OPEN, reply_tokens: int = 700) -> str:
    """The block's text for ``use`` ("" when it is not given); for drafting
    and the talk, :data:`BEAT_ASK` after it."""
    got = fitted(use, project, chapter, llm=llm, tier=tier, scope=scope,
                 reply_tokens=reply_tokens)
    if got is None:
        return ""
    return got.text + ("\n" + BEAT_ASK if use == "beat" else "")


# ── The Critique ──────────────────────────────────────────────────────

def for_critique(project: Any, scope: Any, manuscript_context: str, llm: Any,
                 chapters: Sequence[Dict[str, Any]] = ()) -> str:
    """The manuscript context the Critique's reports read, with the block
    and :data:`CRITIQUE_ASK` after it when the use is on; unchanged
    otherwise. ``chapters``: the worker's chapters (the first is the part
    being worked on, for the spoiler guard)."""
    first = chapters[0] if chapters else {}
    part = first.get("id") if isinstance(first, dict) else None
    tier = "mid"
    try:
        from src.ai import model_tier
        tier = model_tier.tier_of(llm) if llm is not None else "mid"
    except Exception:
        pass
    got = fitted("critique", project, None, llm=llm, tier=tier,
                 scope=(scope or None), reply_tokens=900, part_id=part or None)
    if got is None:
        return manuscript_context
    return (manuscript_context.rstrip() + "\n\n" if (manuscript_context or "").strip() else "") \
        + got.text + "\n" + CRITIQUE_ASK


def split_critique(manuscript_context: str) -> Tuple[str, str]:
    """(the manuscript context, the block) for ``report_fit``: the block
    is a part of its own, never cut into the context's lines."""
    text = manuscript_context or ""
    at = text.find(sc.HEADING)
    if at < 0:
        return text, ""
    return text[:at].rstrip(), text[at:].strip()


def names_in(note: str, project: Any, scope: Any = None) -> List[str]:
    """The other subprojects a critique note names (for "contradicts The
    Breakwater"): those it reads, by their names."""
    out: List[str] = []
    try:
        for r in sc.reads_from(project, scope):
            name = sc.name_of(project, r)
            if name and name.lower() in (note or "").lower() and name not in out:
                out.append(name)
    except Exception:
        pass
    return out


#: The chapter the Critique's continuity notes go under (its stored key;
#: shown as "Across subprojects", J.2).
ACROSS = "Across novellas"
_CONTRA = ("contradict", "inconsisten", "conflict")


def route_notes(report: Any, project: Any, scope: Any) -> int:
    """A critique note that rests on another subproject (it names one the
    open subproject reads, and says it contradicts it) is moved from its
    chapter's lists to where the continuity notes go ("Across novellas",
    made when there is none), named by its chapter. It stays the model's
    note (decision 3): a minor issue, never a major one. Returns how many
    moved."""
    try:
        from src.ai.chapter_analysis_agent import ChapterReport, ReportSection, ReportType
        moved: List[str] = []
        for chap in list(getattr(report, "chapters", None) or []):
            if getattr(chap, "chapter_title", "") == ACROSS:
                continue
            for sec in getattr(chap, "sections", None) or []:
                here: List[str] = []
                for kind in ("major_issues", "minor_issues"):
                    keep = []
                    for note in getattr(sec, kind, None) or []:
                        low = str(note).lower()
                        if names_in(str(note), project, scope) and any(w in low for w in _CONTRA):
                            here.append(note)
                        else:
                            keep.append(note)
                    setattr(sec, kind, keep)
                if here and getattr(sec, "findings", None):
                    sec.findings = [f for f in sec.findings if f not in here]
                moved += [f"{chap.chapter_title}: {n}" for n in here]
        if not moved:
            return 0
        across = next((c for c in report.chapters if c.chapter_title == ACROSS), None)
        if across is None:
            across = ChapterReport(chapter_title=ACROSS, chapter_index=-1, word_count=0,
                                   sections=[ReportSection(report_type=ReportType.CONTINUITY,
                                                           chapter_title=ACROSS,
                                                           chapter_index=-1)])
            across.sections[0].summary = "Notes that rest on the other subprojects."
            report.chapters.append(across)
        sec = across.sections[0]
        sec.minor_issues = list(sec.minor_issues or []) + moved
        sec.findings = list(sec.findings or []) + moved
        return len(moved)
    except Exception as e:
        print(f"[subproject uses] critique notes: {e}")
        return 0


# ── The Plot assistant ────────────────────────────────────────────────

def mark_plot_ai(w: Any, ctx: Dict[str, Any]) -> None:
    """The window's call line: what the Plot assistant needs to read the
    block once its model is known (a key the request never prints). Nothing
    when the project has one subproject or the open one reads none."""
    try:
        project = getattr(w, "current_project", None)
        if project is None or not sc.several(project):
            return
        scope = getattr(project, "active_subproject_id", None) or None
        if not sc.reads_from(project, scope):
            return
        part = None
        try:
            part = w.manuscript_editor.current_chapter_editor.chapter.id
        except Exception:
            pass
        ctx[PLOT_KEY] = {"project": project, "scope": scope, "part_id": part}
    except Exception as e:
        print(f"[subproject uses] plot AI: {e}")


#: Where the block goes in the Plot assistant's request: after the
#: project's own material, before the conversation and the question.
_PLOT_BEFORE = ("\nEARLIER IN THIS CONVERSATION", "\n=== AUTHOR'S QUESTION ===")


def into_plot_ai(prompt: str, ctx: Dict[str, Any], llm: Any) -> str:
    """The Plot assistant's request with the block in it when the use is on
    for ``llm``; ``prompt`` itself otherwise."""
    got = (ctx or {}).get(PLOT_KEY)
    if not isinstance(got, dict):
        return prompt
    tier = "mid"
    try:
        from src.ai import model_tier
        tier = model_tier.tier_of(llm)
    except Exception:
        pass
    fit = fitted("plot_ai", got.get("project"), None, llm=llm, tier=tier,
                 scope=got.get("scope"), reply_tokens=1500, part_id=got.get("part_id"))
    if fit is None:
        return prompt
    block = "\n" + fit.text
    for head in _PLOT_BEFORE:
        at = prompt.rfind(head)
        if at >= 0:
            return prompt[:at] + block + prompt[at:]
    return prompt + "\n" + block
