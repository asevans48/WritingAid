"""A chapter's payoff: its rules and candidates (piece A.21, 4 Dec; no model).

A chapter is drafted toward one thing the reader gets from it. The payoff,
as the session keeps it (``Session.payoff``):

* ``turns`` — what is different at the end from the start (``start`` and
  ``end`` may be given apart); a must-have;
* ``moment`` — the scene or line where the reader gets it; a must-have;
* ``pays`` — what set it up (a promise, a tension, an earlier chapter), or
  "nothing earlier";
* ``opens`` — what the reader is left wanting, or "nothing: it closes";
* ``costs`` — what someone loses or risks for it.

:func:`payoff_rules` checks it, and the outline when there is one, and
returns each failure as a question in the writer's words
(:class:`Finding`), never a silent fix. :func:`candidates` offers up to
three payoffs built from the project, each naming what it rests on.

The outline's beats are dicts: ``id``, ``text``, ``description``,
``words`` (planned), ``marks`` (any of ``setup``, ``complicates``,
``delivers``, ``thread:<name>``), ``payoff`` (true for the payoff's beat),
``summary`` (true for a beat that reports rather than shows).
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Sequence

WORK_MARKS = ("setup", "complicates", "delivers")
_NOTHING = re.compile(r"^\s*(?:nothing|none|n/?a|-)\b", re.I)


@dataclass
class Finding:
    rule: str
    words: str                         # the question for the writer
    beat: str = ""                     # the beat it is about, if one


@dataclass
class Candidate:
    turns: str
    moment: str
    rests_on: str                      # "the promise “…”", "Mara's page: want / need", …
    kind: str                          # promise, tension, arc, plot, setup


def _s(x: Any) -> str:
    return " ".join(str(x or "").split()).strip()


def _sim(a: str, b: str) -> float:
    from src.ai.rewrite_quality import similarity
    return similarity(a, b)


def _overlap(a: str, b: str) -> float:
    """The share of ``a``'s content words that ``b`` holds."""
    from src.ai.rewrite_quality import content_words
    wa, wb = content_words(a), content_words(b)
    return len(wa & wb) / len(wa) if len(wa) >= 2 else 0.0


def _word(brief: Any) -> str:
    try:
        return brief.word()
    except Exception:
        return "chapter"


def _turn_parts(payoff: Dict[str, Any]) -> tuple:
    start, end = _s(payoff.get("start")), _s(payoff.get("end"))
    if start or end:
        return start, end
    m = re.match(r"(?i)^.*?\bfrom\s+(.+?)\s+to\s+(.+)$", _s(payoff.get("turns")))
    return (m.group(1), m.group(2)) if m else ("", "")


def _beats(outline: Any) -> List[Dict[str, Any]]:
    if isinstance(outline, dict):
        outline = outline.get("beats")
    return [b for b in (outline or []) if isinstance(b, dict)]


def _beat_label(b: Dict[str, Any]) -> str:
    return _s(b.get("text") or b.get("title") or b.get("id"))


def _earlier_lines(brief: Any) -> List[tuple]:
    out = []
    for ch in getattr(brief, "earlier", None) or []:
        pl = getattr(ch, "planning", None)
        label = f"{_word(brief)} {getattr(ch, 'number', '?')}"
        if pl is not None and _s(pl.description):
            out.append((label, _s(pl.description)))
        for e in (getattr(pl, "events", None) or []):
            if getattr(e, "completed", False):
                out.append((label, _s(f"{e.text}. {e.description}")))
    return out


def _plot_coverage(brief: Any) -> List[tuple]:
    """Each plot event, in the plot's order, with the label of the earlier
    chapter that covers it ('' when none does yet). An event is covered by
    the first chapter, no earlier than the one covering the event before
    it, whose plan or text holds two thirds of the event's title words
    (words in most chapters left out); so a resolution's words in chapter
    1's title do not count."""
    project = getattr(brief, "project", None)
    fp = getattr(getattr(project, "story_planning", None), "freytag_pyramid", None)
    order = ("exposition", "rising_action", "climax", "falling_action", "resolution")
    events = sorted(getattr(fp, "events", None) or [], key=lambda e: (
        order.index(e.stage) if e.stage in order else 1, e.sort_order))
    if not events:
        return []
    from src.ai.rewrite_quality import content_words
    held = []
    for ch in getattr(brief, "earlier", None) or []:
        pl = getattr(ch, "planning", None)
        bits = [getattr(ch, "title", ""), getattr(ch, "content", "") or ""]
        if pl is not None:
            bits.append(pl.description or "")
            bits += [f"{e.text}. {e.description}" for e in (pl.events or [])]
        held.append((f"{_word(brief)} {getattr(ch, 'number', '?')}",
                     content_words(" ".join(_s(b) for b in bits))))
    # Words in more than half the chapters (the hero's name, the house)
    # say nothing about which event a chapter holds.
    common = {x for x in set().union(*(h for _l, h in held))
              if sum(1 for _l, h in held if x in h) * 2 > len(held)} if len(held) >= 3 else set()
    out, at = [], 0
    for e in events:
        words = content_words(e.title)
        words = (words - common) or words
        found = ""
        if len(words) >= 1:
            for k in range(at, len(held)):
                if len(words & held[k][1]) / len(words) >= 2 / 3 - 1e-9:
                    found, at = held[k][0], k
                    break
        out.append((e, found))
    return out


def _later_plot(brief: Any) -> List[Any]:
    """Plot events the story keeps for later: those after the last one an
    earlier chapter covers, in the plot's order."""
    cov = _plot_coverage(brief)
    last = max((i for i, (_e, c) in enumerate(cov) if c), default=-1)
    return [e for e, c in cov[last + 1:] if not c]


def payoff_rules(payoff: Dict[str, Any], outline: Any = None, brief: Any = None
                 ) -> List[Finding]:
    """The payoff rules that fail, as questions. With no outline, only the
    rules checked when the payoff is given."""
    payoff = payoff or {}
    w = _word(brief) if brief is not None else "chapter"
    out: List[Finding] = []
    turns, moment = _s(payoff.get("turns")), _s(payoff.get("moment"))

    # 1. Something turns.
    start, end = _turn_parts(payoff)
    if turns or start or end:
        same = (start and end and (start.lower() == end.lower() or _sim(start, end) >= 0.8))
        if same or (moment and turns and turns.lower() == moment.lower()):
            out.append(Finding("turns", f"What is different at the end of the {w} from its "
                                        "start? As written, nothing changes."))
        elif re.search(r"(?i)\b(?:nothing (?:changes|happens)|stays the same|still)\b", turns) \
                and not re.search(r"(?i)\bfrom\b.+\bto\b", turns):
            out.append(Finding("turns", f"What is different at the end of the {w} from its "
                                        "start? As written, nothing changes."))

    beats = _beats(outline)
    if beats:
        # 2. Shown in a scene.
        pay = [b for b in beats if b.get("payoff")]
        if not pay:
            out.append(Finding("shown", "Which beat is the payoff's? Mark the one where the "
                                        "reader gets it."))
        elif pay[0].get("summary") or re.match(
                r"(?i)^(?:later|afterwards|after that|in the end|we learn|he learns later|"
                r"it turns out|in summary)\b", _s(pay[0].get("description"))):
            out.append(Finding("shown", "The payoff is told after the fact. Can it be a scene "
                                        "the reader is in?", _beat_label(pay[0])))
        # 3. It comes late.
        if pay:
            words = [max(int(b.get("words") or 0), 1) for b in beats]
            i = beats.index(pay[0])
            reached = sum(words[:i + 1])          # the payoff's beat reaches the last third
            if reached / sum(words) <= 2 / 3 + 1e-9 and len(beats) >= 3:
                out.append(Finding("late", f"The payoff comes early in the {w} (beat {i + 1} of "
                                           f"{len(beats)}). What holds the reader after it?",
                                   _beat_label(pay[0])))
        # 4. It is earned.
        pays = _s(payoff.get("pays"))
        if pay:
            i = beats.index(pay[0])
            setups = [b for b in beats[:i] if "setup" in (b.get("marks") or [])]
            if not setups and (not pays or _NOTHING.match(pays)):
                out.append(Finding("earned", "What sets the payoff up? Name a beat before it "
                                             f"or an earlier {w}.", _beat_label(pay[0])))
        # 5. Every beat does work.
        for b in beats:
            marks = b.get("marks") or []
            if b.get("payoff") or any(m in WORK_MARKS or str(m).startswith("thread:")
                                      for m in marks):
                continue
            out.append(Finding("work", f"What does “{_beat_label(b)}” do for the {w}: set up, "
                                       "complicate or deliver the payoff, or move a thread?",
                               _beat_label(b)))
        # 8. What it opens is not closed in the same chapter.
        opens = _s(payoff.get("opens"))
        if opens and not _NOTHING.match(opens):
            last = beats[-1]
            if _overlap(opens, f"{last.get('text', '')} {last.get('description', '')}") >= 0.6 \
                    and not re.search(r"(?i)\b(?:is|stays|remains|left|still)\s+(?:open|unanswered|"
                                      r"unresolved|in\s+doubt)\b|\bnot\s+yet\b",
                                      _s(last.get("description"))) \
                    and re.search(r"(?i)\b(?:free|resolved|answered|ends|settled|wins|escapes|"
                                  r"closes|solved)\b", _s(last.get("description"))):
                out.append(Finding("opens", f"The last beat closes what the payoff leaves open "
                                            f"(“{opens}”). Keep it open for the next {w}?",
                                   _beat_label(last)))

    # 6. It does not repeat an earlier chapter.
    if brief is not None and (turns or moment):
        said = f"{turns} {moment}"
        for label, line in _earlier_lines(brief):
            if _overlap(turns or moment, line) >= 0.5 or _sim(said, line) >= 0.55:
                out.append(Finding("repeats", f"{label.capitalize()} already did this (“{line[:90]}”). "
                                              f"What does this {w} add?"))
                break
        else:
            for e, label in _plot_coverage(brief):
                if label and _overlap(e.title, said) >= 0.6:
                    out.append(Finding("repeats", f"{label.capitalize()} already did this "
                                                  f"(“{e.title}”). What does this {w} add?"))
                    break
    # 7. It does not pay now what the plot keeps for later.
    if brief is not None and (turns or moment):
        for e in _later_plot(brief):
            text = _s(f"{e.title}. {e.description} {e.outcome}")
            if _overlap(e.title, f"{turns} {moment}") >= 0.6 or _sim(f"{turns} {moment}", text) >= 0.5:
                out.append(Finding("plot", f"The plot keeps “{e.title}” for later. Paying it "
                                           f"now changes the story: is that meant?"))
                break
    return out


# ── Candidates ─────────────────────────────────────────────────────────

def candidates(project: Any, chapter: Any = None, brief: Any = None, n: int = 3
               ) -> List[Candidate]:
    """Up to ``n`` payoffs built from the project, each naming what it rests on."""
    sp = getattr(project, "story_planning", None)
    out: List[Candidate] = []
    w = _word(brief) if brief is not None else "chapter"
    if sp is not None:
        for pr in getattr(sp, "promises", None) or []:
            out.append(Candidate(
                turns=f"the promise “{pr.title}” is paid, or taken a step nearer",
                moment=f"the scene where {_s(pr.description) or pr.title} is shown, not told",
                rests_on=f"the promise “{pr.title}”", kind="promise"))
            break
        for t in getattr(sp, "tensions", None) or []:
            if getattr(t, "current_state", "") in ("resolved",):
                continue
            who = " and ".join(t.characters_involved[:2]) or "them"
            out.append(Candidate(
                turns=f"the tension “{t.title}” comes to a head: what {who} have at stake "
                      f"({_s(t.stakes) or 'their stakes'}) is in the open",
                moment=f"the moment {who} face it",
                rests_on=f"the tension “{t.title}” ({t.current_state})", kind="tension"))
            break
    lead = _lead(project, chapter)
    if lead is not None and _s(lead.want) and _s(lead.need):
        out.append(Candidate(
            turns=f"{lead.name} goes after what they want ({_s(lead.want)}) and is pushed "
                  f"toward what they need ({_s(lead.need)})",
            moment=f"the choice where {lead.name} sees the gap between the two",
            rests_on=f"{lead.name}'s page: want and need", kind="arc"))
    later = _later_plot(brief) if brief is not None else []
    nxt = later[0] if later else None
    if nxt is None and sp is not None:
        evs = getattr(getattr(sp, "freytag_pyramid", None), "events", None) or []
        nxt = evs[0] if evs else None
    if nxt is not None and len(out) < n + 1:
        out.append(Candidate(
            turns=f"the story takes its next step toward “{nxt.title}”",
            moment=f"the beat that makes “{nxt.title}” possible or necessary",
            rests_on=f"the plot event “{nxt.title}” ({nxt.stage.replace('_', ' ')})",
            kind="plot"))
    for label, setup in _setups(project, chapter)[:1]:
        out.append(Candidate(turns=f"what {label} set up is paid: {setup}",
                             moment=f"the scene in this {w} where it comes due",
                             rests_on=f"{label}: {setup}", kind="setup"))
    seen, uniq = set(), []
    for c in out:
        if c.kind not in seen:
            seen.add(c.kind)
            uniq.append(c)
    return uniq[:n]


def _lead(project: Any, chapter: Any) -> Any:
    chars = list(getattr(project, "characters", None) or [])
    pov = _s(getattr(getattr(chapter, "planning", None), "pov_character", "")).lower()
    hit = next((c for c in chars if _s(c.name).lower() == pov), None) if pov else None
    return hit or next((c for c in chars if c.character_type == "protagonist"), None)


def _setups(project: Any, chapter: Any) -> List[tuple]:
    """Setups an earlier chapter planted (the stored digests' SETUP lines)
    that no stored PAYOFF line answers. Read only: nothing is run."""
    out = []
    try:
        from src.ai import chapter_digest
        digests = chapter_digest.for_project(project).current()
    except Exception:
        return out
    ids = [getattr(c, "id", "") for c in getattr(project.manuscript, "chapters", [])]
    upto = ids.index(chapter.id) if chapter is not None and chapter.id in ids else len(ids)
    paid = [_s(p.get("what")) for _ch, d in digests for p in d.get("payoffs", [])]
    for ch, d in digests:
        if ch.id not in ids[:upto]:
            continue
        for st in d.get("setups", []):
            what = _s(st.get("what"))
            if what and not any(_sim(what, x) >= 0.5 for x in paid):
                out.append((f"chapter {ch.number}", what))
    return out


def must_have(payoff: Dict[str, Any]) -> List[str]:
    """The must-have parts still missing: ``turns``, ``moment``."""
    return [k for k in ("turns", "moment") if not _s((payoff or {}).get(k))]
