"""The outline and the approval before a draft (piece A.22, 4 Dec).

**The outline is always first.** No chapter is drafted without an outline
the writer agreed in this session; a chapter whose plan already has beats
is not an exception: :func:`outline` shows them, runs the checks and the
payoff rules on them, proposes what they lack, and asks for agreement.

:func:`outline` (Plot model, ``draft.outline`` per tier) returns beats as
dicts: ``id``, ``text`` (the title), ``description`` (what happens),
``people``, ``place``, ``time``, ``outcome``, ``stage``, ``marks`` (the
beat's work: ``setup``, ``complicates``, ``delivers``, ``thread:<name>``),
``start`` and ``end`` (the state it starts from and the state it leaves),
``leaves``, ``words`` and ``payoff``. With no model it outlines from what
the session holds: the plan's beats, or the payoff and the ending.

:func:`check_outline` checks them before the writer sees them (each
failure a :class:`~src.ai.draft_payoff.Finding`): every must-have answer
and every idea taken is used; the payoff rules; each beat starts from the
state the one before left (a person who left is not back without saying
so; time does not run back unless the beat says so); every person and
place is in the brief or was named by the writer; the last beat reaches
the ending given; no beat repeats a ticked beat of an earlier chapter; the
words add up to the length wanted within a fifth. A failing outline goes
back to the model once with the failures named; what still fails is kept
as a note on its beat (:attr:`Outline.notes`).

:func:`change` takes the writer's words ("swap 2 and 3", "cut the dream")
and proposes again; :func:`plan_data` is what **Use this outline** writes
through ``update_chapter_plan`` (one Undo; asked first when it replaces
beats). :func:`about_to_write` is the one approval message, built by code
from the session.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Tuple

from src.ai.draft_payoff import Finding, _overlap, _s, _sim

LINKS_OUTLINE = ("Use this outline", "Change it", "Stop here")
LINKS_APPROVAL = ("Write it", "Change something", "Not yet")
LINKS_CHOOSING = ("I'll choose each beat", "Choose for me, I'll review after")
WORDS_SLACK = 0.2                  # the beats' words within a fifth of the length wanted
DEFAULT_WORDS = 3000
_WORK = re.compile(r"(?i)^(setup|set up|sets up|complicates?|delivers?|thread:.+)$")
_LEFT = re.compile(r"(?i)\b(\w+(?:\s+\w+)?)\s+(?:leaves|left|goes|went\s+out|is\s+gone|departs|"
                   r"dies|is\s+taken\s+away|walks\s+out)\b")
_RETURN = re.compile(r"(?i)\b(?:returns?|comes?\s+back|back\s+again|reappears?)\b")
_TIME_ORDER = ("dawn", "morning", "noon", "midday", "afternoon", "evening", "dusk", "night",
               "midnight")
_TIME_MOVES = re.compile(r"(?i)\b(?:next|following|later|after|tomorrow|days?|weeks?|months?|"
                         r"years?|flashback|remembers?|earlier\s+that|before\s+that)\b")
_STAGES = ("rising", "climax", "falling", "exposition", "resolution")


@dataclass
class Outline:
    beats: List[Dict[str, Any]]
    findings: List[Finding] = field(default_factory=list)   # what still fails
    from_plan: bool = False            # the plan's own beats, shown for agreement
    proposed: List[str] = field(default_factory=list)       # what the outline adds to the plan
    said: str = ""

    @property
    def notes(self) -> Dict[str, List[str]]:
        """Each beat's failures, by its label; "" for the outline as a whole."""
        out: Dict[str, List[str]] = {}
        for f in self.findings:
            out.setdefault(f.beat, []).append(f.words)
        return out

    def words(self, word: str = "chapter") -> str:
        """The outline as the chat shows it: a beat a line, its work and
        words, a note under any beat that still fails, and the links."""
        head = (f"The plan's beats for this {word}, checked:" if self.from_plan
                else f"An outline for this {word}:")
        lines = [head]
        notes = self.notes
        for i, b in enumerate(self.beats, 1):
            work = ", ".join(m for m in b.get("marks") or [])
            bits = [f"{i}. {b.get('text', '')}"]
            if b.get("description"):
                bits.append(f": {b['description']}")
            tail = []
            if b.get("payoff"):
                tail.append("the payoff")
            if work:
                tail.append(work)
            if b.get("words"):
                tail.append(f"about {int(b['words']):,} words")
            lines.append("".join(bits) + (f" ({'; '.join(tail)})" if tail else ""))
            for n in notes.get(_label(b), []):
                lines.append(f"   Note: {n}")
        for n in notes.get("", []):
            lines.append(f"Note: {n}")
        if self.proposed:
            lines.append("I added: " + "; ".join(self.proposed) + ".")
        return "\n".join(lines + ["", " · ".join(LINKS_OUTLINE)])


def _label(b: Dict[str, Any]) -> str:
    return _s(b.get("text") or b.get("title") or b.get("id"))


def _list(v: Any) -> List[str]:
    if isinstance(v, str):
        return [x.strip() for x in re.split(r"[;,]|\band\b", v) if x.strip()]
    return [_s(x) for x in v or [] if _s(x)]


def _marks(v: Any) -> List[str]:
    out = []
    for m in _list(v) if not isinstance(v, str) else [x.strip() for x in v.split(",")]:
        low = m.lower().strip()
        if low in ("set up", "sets up"):
            low = "setup"
        elif low.startswith("complicate"):
            low = "complicates"
        elif low.startswith("deliver"):
            low = "delivers"
        elif not low.startswith("thread:") and low.startswith("thread"):
            low = "thread:" + low[6:].strip(" :")
        if _WORK.match(low):
            out.append(low if not low.startswith("thread:") else "thread:" + m.split(":", 1)[1].strip())
    return out


def beat_from(item: Dict[str, Any], i: int = 0) -> Dict[str, Any]:
    """One beat from the model's JSON (or a dict the app made), in the app's keys."""
    stage = _s(item.get("stage")).lower()
    words = item.get("words")
    try:
        words = int(str(words).replace(",", "").split()[0]) if words else 0
    except (ValueError, IndexError):
        words = 0
    marks = _marks(item.get("marks") or item.get("work") or [])
    pay = bool(item.get("payoff")) or "delivers" in marks
    if pay and "delivers" not in marks:
        marks.append("delivers")
    return {"id": _s(item.get("id")) or f"o{i + 1}",
            "text": _s(item.get("text") or item.get("title")),
            "description": _s(item.get("description") or item.get("happens")),
            "people": _list(item.get("people") or item.get("who")),
            "place": _s(item.get("place") or item.get("where")),
            "time": _s(item.get("time") or item.get("when")),
            "outcome": _s(item.get("outcome")),
            "stage": stage if stage in _STAGES else "rising",
            "marks": marks, "start": _s(item.get("start")), "end": _s(item.get("end")),
            "leaves": _s(item.get("leaves")), "words": max(0, words), "payoff": pay}


def _plan_beats(chapter: Any) -> List[Dict[str, Any]]:
    pl = getattr(chapter, "planning", None)
    events = sorted(getattr(pl, "events", None) or [], key=lambda e: e.order)
    return [beat_from({"id": e.id, "text": e.text, "description": e.description,
                       "stage": e.stage}, i) for i, e in enumerate(events)]


def _length(session: Any) -> int:
    v = _s((session.answers_by_key() if session is not None else {}).get("length"))
    m = re.search(r"(\d[\d,]*)\s*(k\b|thousand)?", v.lower())
    if not m:
        return 0
    n = int(m.group(1).replace(",", ""))
    return n * 1000 if m.group(2) else n


def _ending(session: Any) -> str:
    """The ending the writer gave: the payoff's end state, or what turns."""
    from src.ai.draft_payoff import _turn_parts
    p = getattr(session, "payoff", None) or {}
    start, end = _turn_parts(p)
    return end or _s((session.answers_by_key() if session is not None else {}).get("ending"))


# ── The checks ─────────────────────────────────────────────────────────

def _must_answers(session: Any) -> List[Tuple[str, str]]:
    """(key, answer) of the must-have answers an outline has to use."""
    from src.ai import draft_gaps
    keys = {"what_happens", "who", "where", "payoff_moment"}
    out = []
    for a in getattr(session, "answers", None) or []:
        if a.get("key") in keys and _s(a.get("answer")):
            out.append((a["key"], _s(a["answer"])))
    del draft_gaps
    return out


def _beats_text(beats: Sequence[Dict[str, Any]]) -> str:
    return " ".join(f"{b.get('text', '')}. {b.get('description', '')} {b.get('outcome', '')} "
                    f"{' '.join(b.get('people') or [])} {b.get('place', '')}" for b in beats)


def _named_by_writer(session: Any) -> str:
    return " ".join(_s(a.get("answer")) for a in getattr(session, "answers", None) or [])


def _known(brief: Any, session: Any) -> Tuple[List[str], List[str]]:
    people = [_s(getattr(c, "name", "")) for c in getattr(getattr(brief, "project", None),
                                                          "characters", None) or []]
    people += list(getattr(brief, "named_people", None) or [])
    places = [_s(getattr(p, "name", "")) for p in getattr(
        getattr(getattr(brief, "project", None), "worldbuilding", None), "places", None) or []]
    places += list(getattr(brief, "named_places", None) or [])
    pl = getattr(brief, "planning", None)
    places += list(getattr(pl, "locations", None) or [])
    return [p for p in people if p], [p for p in places if p]


def _holds(name: str, known: Sequence[str], extra: str) -> bool:
    low = name.lower()
    for k in known:
        kl = k.lower()
        if low == kl or low in kl or kl in low:
            return True
        parts = [w for w in re.findall(r"[a-z]+", low) if len(w) > 2 and w not in ("the", "and")]
        if parts and all(w in kl for w in parts):
            return True
    return low in extra.lower()


def _proper(text: str) -> set:
    return {w.lower() for w in re.findall(r"\b[A-Z][a-z]{3,}\b", text or "")
            if w not in ("The", "This", "That")}


def _within(place: str, known: Sequence[str]) -> bool:
    """A part of a known place: "the hold of the Covenant" is in "The brig
    Covenant" (A.25, Gemma's outline). Places only: a person's name is
    never matched this loosely ("Mrs. Riach" is not "Mr. Riach")."""
    mine = _proper(place)
    return bool(mine) and any(mine & _proper(k) for k in known)


def _time_rank(text: str) -> int:
    low = (text or "").lower()
    for i, w in enumerate(_TIME_ORDER):
        if re.search(rf"\b{w}\b", low):
            return i
    return -1


def check_outline(beats: Sequence[Dict[str, Any]], brief: Any, session: Any) -> List[Finding]:
    """What fails in the outline, each in the writer's words, by beat."""
    from src.ai import draft_ideas, draft_payoff
    beats = list(beats)
    word = brief.word() if hasattr(brief, "word") else "chapter"
    out: List[Finding] = []
    if not beats:
        return [Finding("empty", f"The outline has no beats.")]
    text = _beats_text(beats)
    # Every must-have answer, and every idea the writer took.
    for key, ans in _must_answers(session):
        if key in ("who", "where"):
            names = [n for n in _list(ans) if len(n) > 2]
            missing = [n for n in names if n.lower() not in text.lower()]
            if missing:
                out.append(Finding("answers", f"The outline leaves out what you said for "
                                              f"{'who is in it' if key == 'who' else 'where'}: "
                                              + ", ".join(missing) + "."))
        elif _overlap(ans, text) < 0.34 and _sim(ans, text) < 0.3:
            out.append(Finding("answers", f"The outline does not use your answer “{ans[:90]}”."))
    for idea in draft_ideas.taken(session):
        if _overlap(_s(idea.get("text")), text) < 0.34:
            out.append(Finding("ideas", f"The outline does not use the idea you took: "
                                        f"“{_s(idea.get('text'))[:90]}”."))
    # The payoff rules.
    out += draft_payoff.payoff_rules(getattr(session, "payoff", None) or {}, beats, brief)
    # Each beat starts from the state the one before left.
    for i in range(1, len(beats)):
        prev, b = beats[i - 1], beats[i]
        gone = [m.group(1) for m in _LEFT.finditer(f"{prev.get('end', '')} {prev.get('outcome', '')}")]
        for who in gone:
            back = _RETURN.search(f"{b.get('start', '')} {b.get('description', '')}")
            if not back and any(who.lower() in p.lower() or p.lower() in who.lower()
                                for p in b.get("people") or []):
                out.append(Finding("state", f"{who} left in the beat before; how are they in "
                                            f"“{_label(b)}”?", _label(b)))
        r0, r1 = _time_rank(prev.get("time", "")), _time_rank(b.get("time", ""))
        overnight = r0 >= _TIME_ORDER.index("evening") and r1 <= _TIME_ORDER.index("morning")
        if r0 >= 0 and 0 <= r1 < r0 and not overnight and not _TIME_MOVES.search(
                f"{b.get('time', '')} {b.get('start', '')}"):
            out.append(Finding("time", f"Time runs back in “{_label(b)}” ({b.get('time')} after "
                                       f"{prev.get('time')}). Is it meant?", _label(b)))
    # Every person and place is in the brief or was named by the writer.
    people, places = _known(brief, session)
    said = _named_by_writer(session)
    for b in beats:
        for p in b.get("people") or []:
            if p and not _holds(p, people, said):
                out.append(Finding("names", f"{p} is not in the project. Add them, or name "
                                            "someone who is?", _label(b)))
        if b.get("place") and not _holds(b["place"], places, said) and \
                not _holds(b["place"], people, said) and not _within(b["place"], places):
            out.append(Finding("names", f"“{b['place']}” is not a place the project holds.",
                               _label(b)))
    # The last beat reaches the ending given.
    ending = _ending(session)
    if ending:
        last = beats[-1]
        # Reached at the payoff's beat or after it: a beat may follow the
        # payoff (A.25: both models put the forecastle after it).
        pay = next((k for k, x in enumerate(beats) if x.get("payoff")), len(beats) - 1)
        reached = " ".join(f"{x.get('text', '')} {x.get('description', '')} "
                           f"{x.get('outcome', '')} {x.get('end', '')}" for x in beats[pay:])
        if _overlap(ending, reached) < 0.34 and _sim(ending, reached) < 0.3:
            out.append(Finding("ending", f"The last beat does not reach the ending you gave "
                                         f"(“{ending[:90]}”).", _label(last)))
    # No beat repeats a ticked beat of an earlier chapter.
    for b in beats:
        line = f"{b.get('text', '')}. {b.get('description', '')}"
        for ch in getattr(brief, "earlier", None) or []:
            for e in getattr(getattr(ch, "planning", None), "events", None) or []:
                if not getattr(e, "completed", False):
                    continue
                done = f"{e.text}. {e.description}"
                if _sim(line, done) >= 0.55 or _overlap(_s(b.get("text")), done) >= 0.75:
                    out.append(Finding("repeats", f"“{_label(b)}” repeats {word} "
                                                  f"{getattr(ch, 'number', '?')} (“{e.text}”).",
                                       _label(b)))
                    break
    # The words add up to the length wanted.
    want = _length(session)
    have = sum(int(b.get("words") or 0) for b in beats)
    if want and have and abs(have - want) > WORDS_SLACK * want:
        out.append(Finding("length", f"The beats add up to {have:,} words; you wanted about "
                                     f"{want:,}."))
    return out


def fitted_note(left_out: Sequence[str]) -> str:
    """X.9: the line that says what a beat's request was given less of to
    fit the model."""
    return ("To fit the model, some beats were written with less of the material: "
            + "; ".join(left_out) + ". A model with more room for Writing, in Settings ▸ "
            "Task Routing, is given all of it.")


# ── Making it ──────────────────────────────────────────────────────────

def _prompt(brief: Any, session: Any, plan: List[Dict[str, Any]], failures: Sequence[Finding],
            change: str = "", current: Optional[List[Dict[str, Any]]] = None) -> str:
    from src.ai import request_fit
    return request_fit.text_of(_prompt_parts(brief, session, plan, failures, change, current))


def _prompt_parts(brief: Any, session: Any, plan: List[Dict[str, Any]],
                  failures: Sequence[Finding], change: str = "",
                  current: Optional[List[Dict[str, Any]]] = None) -> List[Any]:
    """X.9: the outline's request as ranked parts: the brief's own parts
    (cut to the 9,000 characters it had, as a ceiling); everything the
    writer said, the plan's beats, the failures and the length never cut."""
    from src.ai import context_budget as cb, draft_ideas
    answers = session.answers_by_key() if session is not None else {}
    payoff = {k: v for k, v in (getattr(session, "payoff", None) or {}).items()
              if v and k != "agreed"}
    want = _length(session) or DEFAULT_WORDS
    shared = brief.as_parts(None, 9000)
    parts: List[Any] = shared if shared else [""]
    parts.append("THE WRITER'S ANSWERS:\n" + "\n".join(f"{k}: {v}" for k, v in answers.items()
                                                      if v and not k.startswith("idea_")))
    if payoff:
        parts.append("THE PAYOFF:\n" + "\n".join(f"{k}: {v}" for k, v in payoff.items()))
    took = draft_ideas.taken(session)
    if took:
        parts.append("IDEAS THE WRITER TOOK (use each):\n" + "\n".join(
            f"- {_s(i.get('text'))}" + (f" ({i['how']})" if i.get("how") else "") for i in took))
    if plan:
        parts.append("THE BEATS THE PLAN HAS (keep each, in order, with its title word for "
                     "word; add beats between them if needed):\n" + "\n".join(
            f"{i}. {b['text']}: {b['description']}" for i, b in enumerate(plan, 1)))
    if current:
        parts.append("THE OUTLINE SO FAR:\n" + "\n".join(
            f"{i}. {b['text']}: {b['description']}" for i, b in enumerate(current, 1)))
    if change:
        parts.append(f"THE WRITER'S CHANGE: {change}")
    if failures:
        parts.append("WHAT FAILED LAST TIME (mend each):\n" + "\n".join(
            f"- {f.words}" for f in failures))
    parts.append(f"LENGTH WANTED: about {want:,} words in all.")
    return [p if isinstance(p, cb.Part) else cb.Part(f"said {i}", p)
            for i, p in enumerate(parts)]


OUTLINE_REPLY = 2400          #: the outline's reply before X.9 (B14), kept as a ceiling below


def _ask(llm: Any, prompt: str, tier: str, project: Any,
         max_tokens: int = OUTLINE_REPLY) -> List[Dict[str, Any]]:
    return _ask_raw(llm, prompt, tier, project, max_tokens)[0]


def _ask_raw(llm: Any, prompt: str, tier: str, project: Any,
             max_tokens: int = OUTLINE_REPLY) -> Tuple[List[Dict[str, Any]], bool]:
    """(the beats, whether the reply was cut). A cut reply is never parsed
    as whole (X.9): it gives no beats."""
    from src.ai import draft_fit, draft_prompts, model_room, tool_registry
    try:
        raw = llm.generate_text(prompt, system_prompt=draft_prompts.system(
            "draft.outline", tier, project, task="outline"), temperature=0.5,
            max_tokens=max_tokens)
    except Exception as e:                                  # noqa: BLE001
        print(f"[draft outline] model: {e}")
        return [], False
    if draft_fit.json_cut(raw or "", model_room.finish_of(llm), max_tokens):
        return [], True
    data = tool_registry.loads(raw or "") or {}
    items = data.get("beats") if isinstance(data, dict) else data
    return [beat_from(it, i) for i, it in enumerate(items or []) if isinstance(it, dict)
            and _s(it.get("title") or it.get("text"))], False


def _ask_fitted(llm: Any, brief: Any, session: Any, plan: List[Dict[str, Any]],
                failures: Sequence[Finding], change: str, current: Optional[List[Dict[str, Any]]],
                tier: str, project: Any) -> Tuple[List[Dict[str, Any]], str]:
    """X.9: the outline asked with the reply its beats need (B14), its
    request fitted to the model; in rounds of beats, joined, when one reply
    cannot hold them; a cut reply asked once more, then said. Returns
    (the beats, a sentence for the writer or "")."""
    from src.ai import draft_fit, draft_prompts, request_fit
    parts = _prompt_parts(brief, session, plan, failures, change, current)
    n = draft_fit.beats_wanted(current or plan, _length(session) or DEFAULT_WORDS)
    system = draft_prompts.system("draft.outline", tier, project, task="outline")
    rounds = draft_fit.rounds_of(llm, n)
    if len(rounds) == 1:
        shaped = request_fit.shape(llm, "draft: outline", draft_fit.outline_reply(n), parts,
                                   system=system, want=OUTLINE_REPLY)
        give = shaped.max_tokens
        beats, cut = _ask_raw(llm, shaped.prompt, tier, project, give)
        if cut:
            beats, cut = _ask_raw(llm, shaped.prompt, tier, project, give)
        said = shaped.line()
        if cut:
            said = (said + " " if said else "") + draft_fit.CUT_OUTLINE
        return beats, said.strip()
    joined: List[Dict[str, Any]] = []
    said = ""
    for r in rounds:
        extra = draft_fit.round_part(r, n, joined)
        shaped = request_fit.shape(llm, "draft: outline", draft_fit.outline_reply(len(r)),
                                   parts + [extra], system=system)
        beats, cut = _ask_raw(llm, shaped.prompt, tier, project, shaped.max_tokens)
        if cut:
            beats, cut = _ask_raw(llm, shaped.prompt, tier, project, shaped.max_tokens)
        said = said or shaped.line()
        if cut or not beats:
            said = (said + " " if said else "") + (draft_fit.CUT_OUTLINE if cut else
                                                   draft_fit.SHORT_OUTLINE)
            break
        joined += beats[:len(r)]
    for i, b in enumerate(joined):                   # each round numbers its own from 1
        if re.fullmatch(r"o\d+", b.get("id") or ""):
            b["id"] = f"o{i + 1}"
    return joined, said.strip()


def _plain(brief: Any, session: Any, plan: List[Dict[str, Any]]) -> Tuple[List[Dict[str, Any]], List[str]]:
    """With no model: the plan's beats, with the payoff's beat and the
    ending added when they are missing; or a skeleton from the session."""
    beats = [dict(b) for b in plan]
    added: List[str] = []
    payoff = getattr(session, "payoff", None) or {}
    moment = _s(payoff.get("moment"))
    if beats:
        if not any(b.get("payoff") for b in beats):
            hit = max(beats, key=lambda b: _overlap(moment, f"{b['text']} {b['description']}")) \
                if moment else None
            if hit is not None and _overlap(moment, f"{hit['text']} {hit['description']}") >= 0.34:
                hit["payoff"] = True
                hit["marks"] = list(hit.get("marks") or []) + ["delivers"]
            elif moment:
                beats.append(beat_from({"title": "The payoff", "happens": moment,
                                        "work": "delivers", "payoff": True}, len(beats)))
                added.append("a beat for the payoff moment")
        return beats, added
    what = _s((session.answers_by_key() if session is not None else {}).get("what_happens")) or \
        _s(getattr(getattr(brief, "planning", None), "description", ""))
    if what:
        beats.append(beat_from({"title": "The start", "happens": what, "work": "setup"}, 0))
    if moment:
        beats.append(beat_from({"title": "The payoff", "happens": moment, "work": "delivers",
                                "payoff": True}, len(beats)))
    ending = _ending(session)
    if ending and _overlap(ending, moment) < 0.6:
        beats.append(beat_from({"title": "Where it ends", "happens": ending,
                                "work": "thread:the ending"}, len(beats)))
    added = ["beats from your answers"] if beats else []
    return beats, added


def _spread_words(beats: List[Dict[str, Any]], want: int) -> None:
    """Beats with no words share what is left of the length wanted."""
    if not beats:
        return
    have = sum(int(b.get("words") or 0) for b in beats)
    empty = [b for b in beats if not b.get("words")]
    if empty:
        each = max(100, (max(want - have, 0) or want) // max(1, len(empty)))
        for b in empty:
            b["words"] = each - each % 50 if each >= 100 else each


def outline(llm: Any, brief: Any, session: Any, *, tier: str = "mid", change: str = "",
            current: Optional[List[Dict[str, Any]]] = None) -> Outline:
    """An outline for the brief's chapter, checked, and sent back once
    when it fails."""
    plan = _plan_beats(brief.chapter)
    project = getattr(brief, "project", None)
    want = _length(session) or DEFAULT_WORDS
    proposed: List[str] = []
    said = ""
    if llm is None:
        beats, proposed = _plain(brief, session, current or plan)
        if change:
            beats = apply_change(beats, change) or beats
    else:
        beats, said = _ask_fitted(llm, brief, session, plan, (), change, current, tier, project)
        if not beats:
            beats, proposed = _plain(brief, session, current or plan)
    _spread_words(beats, want)
    found = check_outline(beats, brief, session)
    if found and llm is not None:
        again, said2 = _ask_fitted(llm, brief, session, plan, found, change, beats, tier,
                                   project)
        said = said or said2
        if again:
            _spread_words(again, want)
            found2 = check_outline(again, brief, session)
            if len(found2) <= len(found):
                beats, found = again, found2
    from_plan = bool(plan) and llm is None and [b["text"] for b in beats[:len(plan)]] == \
        [b["text"] for b in plan]
    if plan and llm is not None:
        # Kept: the same title, or a beat that holds most of the plan beat's
        # words under a new title (A.25: the server's model renamed them).
        kept = [p["text"] for p in plan if any(
            _sim(p["text"], b["text"]) >= 0.6
            or _overlap(f"{p['text']} {p.get('description', '')}",
                        f"{b['text']} {b.get('description', '')}") >= 0.5 for b in beats)]
        if len(kept) < len(plan) and not change:
            gone = [p["text"] for p in plan if p["text"] not in kept]
            found.append(Finding("kept", "The outline drops beats your plan has: "
                                         + "; ".join(f"“{g}”" for g in gone) + ". Keep them?"))
    return Outline(beats, found, from_plan=from_plan, proposed=proposed, said=said)


# ── The writer's changes, in code where they are plain ─────────────────

_SWAP = re.compile(r"(?i)\bswap\s+(?:beats?\s+)?(\d+)\s+(?:and|with)\s+(\d+)")
_CUT = re.compile(r"(?i)\b(?:cut|drop|remove|lose)\s+(?:beat\s+)?(?:the\s+)?(.+?)\s*[.!]?$")
_MOVE = re.compile(r"(?i)\bmove\s+(?:beat\s+)?(\d+)\s+(?:to|before|after)\s+(?:beat\s+)?(\d+)")


def apply_change(beats: List[Dict[str, Any]], words: str) -> Optional[List[Dict[str, Any]]]:
    """A plain change the code can make ("swap 2 and 3", "cut 4", "cut the
    dream", "move 4 to 2"); None when the words need the model."""
    beats = [dict(b) for b in beats]
    m = _SWAP.search(words or "")
    if m:
        a, b = int(m.group(1)) - 1, int(m.group(2)) - 1
        if 0 <= a < len(beats) and 0 <= b < len(beats):
            beats[a], beats[b] = beats[b], beats[a]
            return beats
        return None
    m = _MOVE.search(words or "")
    if m:
        a, b = int(m.group(1)) - 1, int(m.group(2)) - 1
        if 0 <= a < len(beats) and 0 <= b < len(beats):
            beat = beats.pop(a)
            beats.insert(b, beat)
            return beats
        return None
    m = _CUT.search(words or "")
    if m:
        what = m.group(1).strip()
        if what.isdigit():
            i = int(what) - 1
            return beats[:i] + beats[i + 1:] if 0 <= i < len(beats) else None
        best = max(beats, key=lambda b: _overlap(what, f"{b['text']} {b['description']}")
                   or (1.0 if what.lower() in f"{b['text']} {b['description']}".lower() else 0.0),
                   default=None)
        if best is not None and (what.lower() in f"{best['text']} {best['description']}".lower()
                                 or _overlap(what, f"{best['text']} {best['description']}") >= 0.5):
            return [b for b in beats if b is not best]
    return None


def change(llm: Any, brief: Any, session: Any, current: Outline, words: str, *,
           tier: str = "mid") -> Outline:
    """The writer's change in words, made, and the outline proposed again."""
    plain = apply_change(current.beats, words)
    if plain is not None:
        return Outline(plain, check_outline(plain, brief, session))
    if llm is None:
        return Outline(current.beats, current.findings, said="I can make that change with a "
                       "model; without one I can swap, move or cut beats (“swap 2 and 3”).")
    return outline(llm, brief, session, tier=tier, change=words, current=current.beats)


# ── Use this outline ──────────────────────────────────────────────────

def plan_data(beats: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    """What **Use this outline** writes through ``update_chapter_plan``."""
    out = []
    for b in beats:
        out.append({"text": b.get("text"), "description": b.get("description"),
                    "stage": b.get("stage"), "who": ", ".join(b.get("people") or []),
                    "where": b.get("place") or "", "outcome": b.get("outcome") or ""})
    from src.ai import beat_arc                    # one climax, places in order (6 Dec)
    return {"replace_events": beat_arc.shape(out)}


def agree(session: Any, beats: Sequence[Dict[str, Any]]) -> None:
    """The writer agreed this outline: kept in the session; any approval
    given for another outline is cleared."""
    old = (getattr(session, "outline", None) or {}).get("beats")
    session.agree_outline([dict(b) for b in beats])
    if old != list(beats):
        session.approval = {}


# ── Approval ──────────────────────────────────────────────────────────

def _rough_time(beats: Sequence[Dict[str, Any]], local: bool, tier: str) -> str:
    if not local:
        return ""
    words = sum(int(b.get("words") or 0) for b in beats) or DEFAULT_WORDS
    per_min = {"small": 900, "mid": 500, "large": 250}.get(tier, 400)
    mins = max(1, round(words * 2 / per_min))              # a draft and a check round
    return f"about {mins} minute{'s' if mins != 1 else ''} on this computer"


def about_to_write(brief: Any, session: Any, *, models: Sequence[Tuple[str, str]] = (),
                   local: bool = False, tier: str = "mid", own: Any = None) -> str:
    """"What I am about to write": built by code from the session.
    ``models``: (task, model name) pairs; ``own``: ``drafted_text.voice_ready``'s result."""
    word = brief.word() if hasattr(brief, "word") else "chapter"
    pl = getattr(brief, "planning", None)
    beats = (getattr(session, "outline", None) or {}).get("beats") or []
    answers = session.answers_by_key()
    lines = ["What I am about to write:"]
    pov = _s(answers.get("pov") or getattr(pl, "pov_character", ""))
    person = getattr(brief, "person", "") or ""
    tense = getattr(brief, "tense", "") or ""
    want = sum(int(b.get("words") or 0) for b in beats) or _length(session) or DEFAULT_WORDS
    title = _s(getattr(brief.chapter, "title", ""))
    bits = [f"{word.capitalize()} {brief.number}" + (f", “{title}”" if title else "")]
    if pov:
        bits.append(f"through {pov}'s eyes")
    if person or tense:
        bits.append(" ".join(x for x in (f"{person} person" if person else "",
                                         f"{tense} tense" if tense else "") if x))
    bits.append(f"about {want:,} words")
    lines.append("- " + "; ".join(bits) + ".")
    payoff = getattr(session, "payoff", None) or {}
    pay_beat = next((i for i, b in enumerate(beats, 1) if b.get("payoff")), None)
    if payoff.get("turns") or payoff.get("moment"):
        lines.append(f"- The payoff: {_s(payoff.get('turns') or payoff.get('moment'))}"
                     + (f" (beat {pay_beat})." if pay_beat else "."))
    if beats:
        lines.append("- The beats:")
        for i, b in enumerate(beats, 1):
            lines.append(f"  {i}. {b.get('text', '')}")
    from src.ai import draft_ideas
    took = draft_ideas.taken(session)
    if took:
        lines.append("- Your choice of my ideas: " + "; ".join(_s(i.get("text"))[:90] for i in took)
                     + ".")
    if own is not None:
        n = getattr(getattr(own, "own", None), "words", None) or getattr(own, "words", 0) or 0
        state = getattr(own, "state", "")
        if state == "enough":
            lines.append(f"- The voice: measured from {n:,} of your own words.")
        else:
            lines.append(f"- The voice: measured from only {n:,} of your own words, so it may "
                         "not sound like you yet.")
    if session.assumptions:
        lines.append("- What I am assuming: " + "; ".join(session.assumptions) + ".")
    passed = [i for i in session.issues if i.get("how") == "go on anyway"]
    if passed:
        lines.append("- Issues you passed: " + "; ".join(_s(i.get("what")) for i in passed) + ".")
    if models:
        lines.append("- Models: " + "; ".join(f"{task}: {name}" for task, name in models)
                     + ("." if not local else f" ({_rough_time(beats, local, tier)})."))
    lines.append(f"- Where it lands: a new revision of the {word}; what is there now is kept.")
    choose = (getattr(session, "approval", None) or {}).get("choose_each", True)
    lines.append("- Beats: " + ("you choose each beat before the next is written."
                                if choose is not False else "I choose, you review after."))
    lines.append("")
    lines.append(" · ".join(LINKS_CHOOSING))
    lines.append(" · ".join(LINKS_APPROVAL))
    return "\n".join(lines)


def approval_wanted(session: Any) -> bool:
    """Whether the approval must be asked (again): no approval, or one older
    than the agreed outline or payoff."""
    ap = (getattr(session, "approval", None) or {}).get("date", "")
    if not ap:
        return True
    out = (getattr(session, "outline", None) or {}).get("agreed", "")
    pay = (getattr(session, "payoff", None) or {}).get("agreed", "")
    return out > ap or pay > ap


def is_go_ahead(text: str, session: Any) -> bool:
    """A typed "go ahead" counts only as an answer to the approval message:
    only while the session waits at the approval stage, and never when the
    words say no (``go_ahead``, A.11)."""
    if getattr(session, "stage", "") != "approval":
        return False
    from src.ai import go_ahead
    return go_ahead.is_go_ahead(text) or go_ahead.is_approval(text)


# ══ The draft (piece A.23, 4 Dec) ══════════════════════════════════════
#
# The engine writes in pieces (a beat, a scene, the chapter: :data:`PIECE`
# per tier) with each beat marked ``[[beat N]]`` so every check still runs
# beat by beat. Each piece is written as several versions (differing by
# the writer's passages shown and by temperature, never by what happens);
# each beat of each version is checked (``draft_checks.check``) and,
# where it has a ``fix``, revised at most twice, keeping the try with the
# fewest fixes (ties: the closest voice). Then ``choose`` (the beat
# window, A.23b) or the app takes one, and the next beat is written from
# the accepted text only. The running record (``draft_running.Running``)
# is kept in the session after every beat, with the beat, so a failure or
# a stop loses at most the beat in hand. Then one pass over the whole
# chapter, and the report. Nothing lands in the page while it runs:
# :func:`land` puts the finished draft in a new revision.

# A.19 (4 Dec, the server's model, 3 runs of 8 beats): a beat at a time kept
# every beat (about 450 words, voice distance 3.14); two beats at once left the
# second thin (107 to 280 words); the whole chapter stopped after two beats
# every time. So a beat at a time on every tier; ``piece="scene"`` still works.
PIECE = {"small": "beat", "mid": "beat", "large": "beat", "frontier": "beat", "none": "beat",
         "": "beat"}
# A.19: rewriting with the voice's named differences moved a beat further
# from the writer more often than nearer (instructions alone 3.75 -> 5.56;
# instructions and passages 3.50 -> 3.87; no beat crossed the line). So the
# voice ranks the versions and is reported, but never by itself asks for a
# revision, and is not in a revision's list.
REVISE_FOR_VOICE = False
# A.19 (4 Dec): the fixes still needed in the best of 1, 2 and 3 versions:
# the server's model 1.63, 0.95, 0.63 (19 beats); Gemma 4 26B on this computer
# 2.2, 1.4, 1.0 (10 beats), at 13 seconds an extra version. Three on both.
VERSIONS = {"server": 3, "local": 3}
MAX_REVISIONS = 2
LAST_WORDS = {"small": 300, "mid": 600, "large": 2000, "frontier": 4000}
TEMPERATURES = (0.75, 0.9, 0.6)
SHORT_SHARE = 0.4                  # a beat back under this share of its words is finished alone
SCENE_MOST = 4
_MARK = re.compile(r"^\s*\[\[\s*beat\s+(\d+)\s*\]\]\s*$", re.M | re.I)


def split_marked(text: str, numbers: Sequence[int]) -> Dict[int, str]:
    """The prose of each marked beat (1-based numbers); text before the
    first marker goes to the first beat when only one is asked."""
    parts = _MARK.split(text or "")
    got: Dict[int, str] = {}
    if len(numbers) == 1 and len(parts) == 1:
        return {numbers[0]: (text or "").strip()}
    lead = parts[0].strip()
    for k in range(1, len(parts) - 1, 2):
        got[int(parts[k])] = parts[k + 1].strip()
    if lead and numbers and numbers[0] not in got:
        got[numbers[0]] = lead
    return {n: got.get(n, "") for n in numbers}


def scene_of(beats: Sequence[Dict[str, Any]], start: int) -> List[int]:
    """The beats from ``start`` that share its place and time (two to
    :data:`SCENE_MOST`; one when the next beat moves)."""
    out = [start]
    place, time_ = _s(beats[start].get("place")).lower(), _s(beats[start].get("time")).lower()
    for k in range(start + 1, min(len(beats), start + SCENE_MOST)):
        b = beats[k]
        if _s(b.get("place")).lower() != place:
            break
        if _s(b.get("time")) and time_ and _s(b.get("time")).lower() != time_:
            break
        out.append(k)
    return out


@dataclass
class Version:
    text: str
    findings: List[Any] = field(default_factory=list)
    distance: float = float("nan")
    temperature: float = 0.75
    skip: int = 0
    revisions: int = 0
    failed: List[str] = field(default_factory=list)       # tries the checks rejected
    request: str = ""

    @property
    def fixes(self) -> int:
        return sum(1 for f in self.findings if getattr(f, "weight", "") == "fix")

    def rank(self) -> Tuple[int, float]:
        d = self.distance
        return (self.fixes, d if d == d else 99.0)


@dataclass
class Done:
    index: int
    title: str
    text: str
    how: str                            # "app", "chosen", "assembled", "edited", "written"
    versions: List[Version] = field(default_factory=list)
    notes: List[Any] = field(default_factory=list)          # what still fails
    sharpened: int = 0


@dataclass
class Report:
    refused: str = ""
    done: List[Done] = field(default_factory=list)
    beats: int = 0
    stopped: bool = False
    voice: Any = None                   # draft_voice.Match of the whole
    voice_ready: Any = None
    chapter_notes: List[str] = field(default_factory=list)  # the app's, on the whole
    read_notes: List[Dict[str, Any]] = field(default_factory=list)   # the model's
    read_skipped: str = ""
    facts: List[Dict[str, Any]] = field(default_factory=list)
    assumed: List[str] = field(default_factory=list)
    passed: List[str] = field(default_factory=list)
    flat_left: List[Tuple[int, str]] = field(default_factory=list)
    requests: int = 0
    continued: int = 0                  # A.38: continuations of cut beats
    cut_back: int = 0
    not_in_reporting: List[Any] = field(default_factory=list)   # Z.5: not_in_reporting.Missing

    @property
    def text(self) -> str:
        return "\n\n".join(d.text.strip() for d in self.done if d.text.strip())

    def words(self, word: str = "chapter") -> str:
        """The report under the draft, in plain words."""
        if self.refused:
            return self.refused
        n = len(self.text.split())
        lines = [f"Written: {n:,} words, {len(self.done)} of {self.beats} beats."
                 + (" Stopped before the end, as you asked." if self.stopped else "")]
        if not self.stopped and len(self.done) < self.beats:      # A.38: never called done
            have = {d.index for d in self.done}
            missing = [str(k + 1) for k in range(self.beats) if k not in have]
            lines.append(f"Not finished: beat{'s' if len(missing) > 1 else ''} "
                         + ", ".join(missing) + " not written yet. Go on writing to finish it.")
        if self.continued:
            lines.append(f"The model stopped at its limit {self.continued} "
                         f"time{'s' if self.continued != 1 else ''}; each beat was carried on "
                         "from where it stopped.")
        if self.cut_back:
            lines.append(f"{self.cut_back} beat{'s' if self.cut_back != 1 else ''} still ran "
                         "past the model's limit and end at the last whole sentence.")
        r = self.voice_ready
        if self.voice is not None:
            from src.ai import draft_voice as dv
            own = getattr(getattr(r, "own", None), "words", 0) if r is not None else 0
            if self.voice.verdict == dv.TOO_SHORT:
                lines.append("The voice: not measured. " + self.voice.words)
            else:
                lines.append(f"The voice, measured from {own:,} of your own words: "
                             f"{self.voice.distance:.2f}, {self.voice.words}")
            if r is not None and getattr(r, "state", "") != "enough":
                lines.append("That is little of your own writing, so the figure may not "
                             "mean much yet.")
        revised = [d for d in self.done if any(v.revisions for v in d.versions)]
        if revised:
            lines.append("Revised after the checks: beats " + ", ".join(
                str(d.index + 1) for d in revised) + ".")
        # The voice has its own line above and is never revised for (A.19).
        still = [(d, f) for d in self.done for f in d.notes if getattr(f, "weight", "") == "fix"
                 and getattr(f, "kind", "") != "voice"]
        if still:
            lines.append("Still failing:")
            for d, f in still[:12]:
                lines.append(f"- beat {d.index + 1}: {f.words}")
        else:
            lines.append("Every beat passed the checks.")
        for note in self.chapter_notes:
            lines.append(f"- {note}")
        if self.read_skipped:
            lines.append(self.read_skipped)
        if self.read_notes:
            lines.append("The continuity read (the model's notes):")
            for f in self.read_notes[:10]:
                lines.append(f"- “{_s(f.get('quote'))[:100]}”: {_s(f.get('why'))}")
        if self.assumed:
            lines.append("Assumed: " + "; ".join(self.assumed) + ".")
        if self.passed:
            lines.append("Gone on anyway: " + "; ".join(self.passed) + ".")
        hows: Dict[str, List[int]] = {}
        for d in self.done:
            hows.setdefault(d.how, []).append(d.index + 1)
        said = {"app": "the app chose", "chosen": "you chose", "assembled": "you assembled",
                "edited": "you edited", "written": "you wrote"}
        lines.append("Beats: " + "; ".join(f"{said.get(k, k)} {', '.join(map(str, v))}"
                                           for k, v in hows.items()) + ".")
        if self.flat_left:
            lines.append("Still flat: " + "; ".join(f"beat {i + 1}: “{s[:70]}”"
                                                     for i, s in self.flat_left[:6]) + ".")
        if self.not_in_reporting:                     # Z.5: always, above the links that take it
            from src.ai import reporting_check
            lines.append(reporting_check.section(self.not_in_reporting))
        lines.append(f"This is a draft for you to revise.")
        return "\n".join(lines)


def _first_choice(index: int, versions: Sequence[Version]) -> Tuple[str, str]:
    """When the app chooses: ``beat_choice.rank``'s best."""
    from src.ai import beat_choice
    return beat_choice.rank(versions)[0].text, "app"


class Engine:
    """Writes the agreed outline into a draft. Qt-free; the chat runs it on
    a worker (A.24) and gives ``progress``, ``should_stop``, ``choose`` and
    ``keep`` (saves the session)."""

    def __init__(self, project: Any, chapter: Any, session: Any, *, llm: Any,
                 book: Any = None, tier: str = "mid", local: bool = False,
                 piece: Optional[str] = None, versions: Optional[int] = None,
                 choose: Any = None, progress: Any = None, should_stop: Any = None,
                 keep: Any = None, brief: Any = None, own: Any = None, lex: Any = None,
                 way: Any = None, barred: Sequence[str] = (),
                 brief_parts: Sequence[str] = ("people", "places", "facts", "before"),
                 extra: Any = None):
        from src.ai import draft_voice as dv, draft_way
        from src.ai.draft_brief import brief_for
        self.project, self.chapter, self.session = project, chapter, session
        self.llm, self.book, self.tier, self.local = llm, book, tier or "mid", local
        self.choose = choose
        self.app_chooses = choose is None
        self.piece = piece or ("beat" if not self.app_chooses else PIECE.get(self.tier, "beat"))
        self.way = way or draft_way.for_tier(tier or "mid")          # A.40: how this tier writes
        self.n_versions = self.way.versions or versions or VERSIONS["local" if local else "server"]
        self.barred: List[str] = list(barred)
        # 6 Dec: a chapter written beat by beat (beat_draft) also asks for the
        # story so far and the plot, and ``extra(group)`` adds parts (the world)
        self.brief_parts = tuple(brief_parts)
        self.extra = extra
        self.progress = progress or (lambda _m: None)
        self.should_stop = should_stop or (lambda: False)
        self.keep = keep or (lambda: None)
        self.brief = brief or brief_for(project, chapter, large=self.tier in ("large", "frontier"))
        self.own = own if own is not None else dv.own_before(project, chapter)
        self.lex = lex if lex is not None else dv.lexicon(self.own, project)
        self.beats: List[Dict[str, Any]] = list((session.outline or {}).get("beats") or [])
        self.requests = 0
        self.continued = 0                  # A.38: continuations of cut beats
        self.cut_back = 0                   # beats still cut, kept to their last whole sentence
        self.prompts: List[str] = []
        self.fitted: List[str] = []         # X.9: what was left out to fit the model
        from src.ai.draft_running import Running
        self.running = (Running.from_dict(session.running) if (session.running or {}).get("done")
                        else Running.start(self.beats))
        self.names = self._names()
        from src.ai import reporting_check          # Z.5: the cards as they stand before the draft
        self.reporting = reporting_check.source(project, chapter)
        from src.ai import references_check         # Z.15: what a paper's cards cite
        self.cited = references_check.source(project, chapter)

    def not_in_reporting(self, text: str) -> List[Any]:
        """Z.5: what ``text`` states that is not in the part's cards ([] for a
        part whose drafts are not checked: a Novel, a part with no form).
        Z.15: for a paper's section, the citations that match no reference
        in the cards first, then the rest as Not in your notes."""
        from src.ai import reporting_check
        if getattr(self, "cited", None) is None:
            return reporting_check.found(text, self.reporting)
        from src.ai import references_check as rf
        rows = reporting_check.found(rf.blank(text), self.reporting)
        return rf.found(text, self.cited) + rf.as_notes(rows)

    # ── Small helpers ───────────────────────────────────────────────

    def _names(self) -> List[str]:
        out = [_s(getattr(c, "name", "")) for c in getattr(self.project, "characters", None) or []]
        out += list(getattr(self.brief, "named_people", None) or [])
        return [n for n in out if n]

    def _redact(self, text: str) -> str:
        from src.ai import privacy
        private = getattr(self.brief, "private", None) or []
        return privacy.redact(text, private) if private else text

    def where(self) -> str:
        """Z.5: "local" for a model on this computer, else "server"."""
        return "local" if self.local else "server"

    def _ask(self, prompt: str, job: str, temperature: float, max_tokens: int) -> str:
        from src.ai import draft_prompts
        from src.ai.output_sanitizer import strip_meta_tokens
        prompt = self._redact(prompt)
        from src.ai import prompt_mends as pm
        system = draft_prompts.system(job, self.tier, self.project, task=pm.draft_task(job),
                                      chapter=self.chapter,   # Z.5: the form reaches the beat
                                      where=self.where())
        self.prompts.append(prompt)
        self.requests += 1
        from src.ai import model_room                       # A.38: sized to the model, never cut
        max_tokens = model_room.fit(self.llm, prompt, system, max_tokens)
        prose = model_room.writing_prose(self.llm) if job == "draft.beat" else None
        if prose is not None:
            prose.__enter__()
        try:
            from src.ai.sampling import controller as _tuned   # T.1 (c), T.5: a beat's numbers, only while the log is allowed; today's settings unless it has a gate entry
            from src.ai.sampling import voice_goal as _vg   # T.6: a beat in the writer's voice is the voiced family
            _task, _voice = _vg.voiced("beat", self.own) if job == "draft.beat" else (job, {})
            with _tuned.writing(_task, self.llm,
                                project=self.project, temperature=temperature, prompt=prompt,
                                max_tokens=max_tokens, names=self.names, **_voice) as _w:
                if job == "draft.beat" and self.way.name != "today":     # A.40
                    from src.ai import draft_ask
                    if self.way.barred and self.barred:
                        prompt = prompt + draft_ask.barred_note(self.barred)
                    prior = self._redact(draft_ask.prior_pages(self.own.text, self.running.text)) \
                        if self.way.frame == "continue" else ""
                    raw, _sent = draft_ask.ask(self.llm, prompt, system, self.way, prior=prior,
                                               temperature=_w.temperature, max_tokens=max_tokens)
                    raw = raw or ""
                else:
                    raw = self.llm.generate_text(prompt, system_prompt=system,
                                                 temperature=_w.temperature,
                                                 max_tokens=max_tokens) or ""
                _w.done(raw)
        except Exception as e:                              # noqa: BLE001
            print(f"[draft engine] {job}: {e}")
            return ""
        finally:
            if prose is not None:
                prose.__exit__(None, None, None)
        if raw.startswith("Error generating text:"):
            return ""
        if job == "draft.beat" and model_room.cut(raw, model_room.finish_of(self.llm), max_tokens):
            with model_room.writing_prose(self.llm):
                raw, rounds, still = model_room.carry_on(
                    self.llm, prompt, system, raw, temperature=temperature,
                    max_tokens=max_tokens, finish=model_room.finish_of(self.llm))
            self.requests += rounds
            self.continued += rounds
            if still:
                self.cut_back += 1
        return strip_meta_tokens(raw).strip()

    def _judge_copy(self, v: "Version") -> None:
        """A.40: a version that copies eight words or more of the writer's
        text is quoting, not closer: ranked after every one that does not.
        One holding barred words is ranked a little lower."""
        from src.ai import draft_ask
        runs = draft_ask.copied(v.text, self.own.text)
        if runs:
            v.failed.append("copied: " + runs[0][:80])
            v.distance = (v.distance if v.distance == v.distance else 2.0) + 10.0
        if self.way.barred and self.barred:
            hits = draft_ask.barred_hits(v.text, self.barred)
            if hits and v.distance == v.distance:
                v.distance += 0.05 * hits

    def _beat(self, i: int) -> Any:
        from src.ai.draft_checks import Beat
        b = self.beats[i]
        lines = list((self.session.lines or {}).get(b.get("id", ""), []))
        return Beat(title=_s(b.get("text")), description=_s(b.get("description")),
                    words=int(b.get("words") or 0), people=list(b.get("people") or []),
                    place=_s(b.get("place")), outcome=_s(b.get("outcome") or b.get("end")),
                    lines=lines, is_payoff=bool(b.get("payoff")))

    def _distance(self, text: str) -> float:
        from src.ai import draft_voice as dv
        m = dv.measure((self.running.text + "\n\n" + text).strip()[-12000:], self.own.text)
        return m.distance

    # ── The request ─────────────────────────────────────────────────

    def want(self, group: Sequence[int]) -> int:
        """The reply the beats in ``group`` need (before X.9 the literal
        ``max(900, words × 3)``; kept, as the need, through the budget)."""
        words = sum(int(self.beats[k].get("words") or 400) for k in group)
        return max(900, int(words * 3))

    def request(self, group: Sequence[int], skip: int = 0) -> str:
        """The request for the beats in ``group``: the voice brief, the whole
        outline with these beats marked, the payoff, the chapter so far, the
        part of the brief they need, the answers and ideas taken, the
        writer's own lines word for word, the last words, the state to leave.

        X.9: fitted to the model with the reply it needs first
        (``request_fit``); a request that fits is the same text as before."""
        from src.ai import draft_fit, request_fit
        parts = self.request_parts(group, skip)
        extra = 0
        if self.way.name != "today" and self.llm is not None:     # A.40's frames
            from src.ai import context_budget as cb, draft_ask
            if self.way.barred and self.barred:
                extra += cb.count(self.llm, draft_ask.barred_note(self.barred))
            if self.way.frame == "continue":
                extra += cb.count(self.llm, draft_ask.prior_pages(self.own.text,
                                                                  self.running.text))
        from src.ai import draft_prompts
        shaped = request_fit.shape(self.llm, "draft: beat", draft_fit.beat_reply(self.want(group)),
                                   parts, want=self.want(group), extra_tokens=extra,
                                   system=draft_prompts.system("draft.beat", self.tier,
                                                               self.project, task="long_form",
                                                               chapter=self.chapter,   # Z.3
                                                               where=self.where())
                                   if self.llm is not None else "")
        if shaped.changed:
            for words in shaped.left_out:
                if words not in self.fitted:
                    self.fitted.append(words)
        return shaped.prompt

    def request_parts(self, group: Sequence[int], skip: int = 0) -> List[Any]:
        """The request's parts, ranked (X.9): the instructions, the payoff,
        the writer's answers, ideas and own lines and the beat line never
        cut; the text so far keeps its end and is cut last; the outline may
        fall to the beats around this one; the voice, the record and the
        brief are what the app knows; the genre and the chapter before the
        wider story."""
        from src.ai import context_budget as cb, draft_fit
        from src.ai import draft_ideas, draft_voice as dv
        first = self.beats[group[0]]
        people = sorted({p for k in group for p in self.beats[k].get("people") or []})
        room = {"small": 3000, "mid": 6000}.get(self.tier, 10000) * max(1, self.way.examples)
        parts = [cb.Part("voice", dv.voice_brief(
            self.project, self.chapter, self.tier, room,
            pov=_s((self.session.answers_by_key() or {}).get("pov"))
            or _s(getattr(self.brief.planning, "pov_character", "")),
            people=people, beat_text=_s(first.get("description")), own=self.own, lex=self.lex,
            skip=skip), cb.KNOWN, "the writer's voice and passages", keep="start")]
        from src.ai import draft_brief                  # A.52: after the voice, ≤ 60 words
        genre = draft_brief.genre_part(self.project, self.tier,
                                       " ".join(_s(self.beats[k].get("text")) + " "
                                                + _s(self.beats[k].get("description"))
                                                for k in group))
        if genre:
            from src.ai import privacy
            parts.append(cb.Part("genre", f"=== {draft_brief.TITLES['genre']} ===\n"
                                 + privacy.redact(genre, self.brief.private), cb.WIDER,
                                 "what a reader of the genre expects", keep="start"))
        from src.ai import prompt_mends as pm
        once = pm.on("said_once")              # X.12 (P4): the beat's description once
        marked = []
        for k, b in enumerate(self.beats):
            if once and k in group:
                marked.append(f"{k + 1}. {b.get('text', '')}  <- WRITE THIS (BEAT {k + 1} "
                              "below)")
                continue
            tag = "  <- WRITE THIS" if k in group else ""
            marked.append(f"{k + 1}. {b.get('text', '')}: {b.get('description', '')}{tag}")
        parts.append(cb.Part("outline", "THE OUTLINE:\n" + "\n".join(marked), cb.WIDER,
                             "the whole outline", outline=draft_fit.outline_around(
                                 marked, group)))
        pay = {k: v for k, v in (self.session.payoff or {}).items() if v and k != "agreed"}
        if pay:
            parts.append(cb.Part("payoff", "THE PAYOFF:\n" + "\n".join(
                f"{k}: {v}" for k, v in pay.items())))
        record = self.running.as_prompt()
        if record:
            head = pm.say(self.project, "THE CHAPTER SO FAR:\n")
            parts.append(cb.Part("record", head + record, cb.KNOWN, "the record of the "
                                 "chapter so far", head=head, keep="end"))
        for p in self.brief.as_parts(self.brief_parts,
                                     4000 if self.tier == "small" else 8000):
            if p.rank == cb.WORDS:                 # the plan is known here, not asked about
                p.rank, p.keep = cb.KNOWN, p.keep or "start"
            if once and p.name == "plan":          # X.12: the outline holds the beats
                p.text = pm.plan_without_beats(p.text)
            parts.append(p)
        if self.extra is not None:
            parts += draft_fit.extra_parts([p for p in self.extra(list(group)) if p])
        answers = {k: v for k, v in (self.session.answers_by_key() or {}).items()
                   if v and k not in ("own_lines",) and not k.startswith("idea_")}
        if answers:
            parts.append(cb.Part("answers", "THE WRITER'S ANSWERS:\n" + "\n".join(
                f"{k}: {v}" for k, v in answers.items())))
        took = draft_ideas.taken(self.session)
        if took:
            parts.append(cb.Part("ideas", "IDEAS THE WRITER TOOK:\n" + "\n".join(
                f"- {_s(i.get('text'))}" for i in took)))
        own_lines = []
        for k in group:
            for line in (self.session.lines or {}).get(self.beats[k].get("id", ""), []):
                own_lines.append(f"(beat {k + 1}) {line}")
        if own_lines:
            parts.append(cb.Part("own lines", "THE WRITER'S OWN LINES (put each in word for "
                                 "word):\n" + "\n".join(own_lines)))
        if self.running.text:
            n = LAST_WORDS.get(self.tier, 600)
            words = self.running.text.split()
            last = " ".join(words[-n:])
            head = pm.say(self.project, "THE CHAPTER SO FAR, AS WRITTEN:\n") \
                if len(words) <= n else "THE LAST WORDS WRITTEN:\n…"
            parts.append(cb.Part("so far", head + last, cb.WORDS, "the text so far",
                                 head=head, keep="end"))
        for k in group:
            b = self.beats[k]
            leave = _s(b.get("end") or b.get("outcome"))
            words = int(b.get("words") or 0)
            line = f"BEAT {k + 1}: {b.get('text', '')}. {b.get('description', '')}"
            if b.get("people"):
                line += f" Who: {', '.join(b['people'])}."
            if b.get("place"):
                line += f" Where: {b['place']}."
            if words:
                line += f" About {words} words."
            if leave:
                line += f" It leaves: {leave}"
            parts.append(cb.Part(f"beat {k + 1}", line))
        what = pm.what_is_written(self.project)
        only = (f", as {what} only (no title, heading, notes or summary before or after)"
                if pm.on("format_last") else "")       # X.12: the format once, last
        if len(group) > 1:
            parts.append(cb.Part("format", f"Write these beats in order{only}. Begin each with "
                                 "its marker on a line of its own (" + ", ".join(
                                     f"[[beat {k + 1}]]" for k in group) + "), then its "
                                 + ("prose." if what == "prose" else "text.")))
        else:
            parts.append(cb.Part("format", f"Write beat {group[0] + 1} now{only}, and stop "
                                 "where it ends."))
        return [p for p in parts if p.text]

    # ── Checking and revising one beat ──────────────────────────────

    def check(self, i: int, text: str) -> List[Any]:
        from src.ai import draft_checks
        before = self.running.text[-3000:]
        return draft_checks.check(text, brief=self.brief, beat=self._beat(i),
                                  so_far=self.running.so_far(i, self.beats), own=self.own,
                                  lex=self.lex, before=before, known_names=self.names,
                                  talk=" ".join(_s(a.get("answer")) for a in self.session.answers))

    def revise(self, i: int, v: Version) -> Version:
        """At most :data:`MAX_REVISIONS` revisions; the try with the fewest
        fixes is kept, so a revision never makes the beat worse."""
        from src.ai import draft_checks
        best = v
        cur = v
        for _ in range(MAX_REVISIONS):
            fx = [f for f in draft_checks.fixes(cur.findings)
                  if REVISE_FOR_VOICE or f.kind != "voice"]
            if not fx:
                break
            listed = "\n".join(f"- {f.words}" for f in fx)
            from src.ai import prompt_mends as pm
            last = pm.format_line("\n\nWrite the whole passage again, "
                                  f"{pm.what_is_written(self.project)} only.")
            prompt = (f"THE BEAT: {self.beats[i].get('text', '')}. "
                      f"{self.beats[i].get('description', '')}\n\nWHAT TO MEND:\n{listed}\n\n"
                      f"THE PASSAGE:\n{cur.text}{last}")
            # Room for the whole passage again: A.25's server run cut one off.
            text = self._ask(prompt, "draft.revise", 0.5,
                             max(1600, int(len(cur.text.split()) * 3)))
            if not text:
                break
            nxt = Version(text, self.check(i, text), self._distance(text), cur.temperature,
                          cur.skip, cur.revisions + 1, cur.failed + [cur.text], cur.request)
            if nxt.rank() < best.rank():
                best = nxt
            else:
                best.failed.append(text)
                best.revisions = nxt.revisions
            cur = nxt
        return best

    def sharpen(self, i: int, text: str) -> Tuple[str, int]:
        """When the app chooses: the flattest sentences get one rewrite each,
        and the less flat is kept."""
        from src.ai import draft_checks
        done = 0
        for f in draft_checks.flat(text, self.brief, own_text=self.own.text):
            b = self.beats[i]
            prompt = ("Rewrite this one sentence so it belongs to this story: use a concrete "
                      f"detail of {', '.join(b.get('people') or []) or 'the people'} or "
                      f"{b.get('place') or 'the place'}. Keep what it says.\n\n"
                      f"THE SENTENCE: {f.sentence}\n\nWrite the sentence only.")
            from src.ai import prompt_mends as pm
            new = self._ask(prompt, pm.sharpen_job(), 0.6, 160).strip().strip('"“”')
            if not new or "\n" in new.strip():
                continue
            terms = draft_checks._story_terms(self.brief)
            if draft_checks._flatness(new, terms)[0] < f.score and f.sentence in text:
                text = text.replace(f.sentence, new, 1)
                done += 1
        return text, done

    # ── A piece ─────────────────────────────────────────────────────

    def _group(self, i: int) -> List[int]:
        if self.piece == "chapter" and self.app_chooses:
            return list(range(i, len(self.beats)))
        if self.piece == "scene" and self.app_chooses:
            return scene_of(self.beats, i)
        return [i]

    def write_piece(self, group: Sequence[int]) -> Dict[int, List[Version]]:
        """Every version of every beat in ``group``, each checked and revised."""
        out: Dict[int, List[Version]] = {k: [] for k in group}
        for n in range(self.n_versions):
            if self.should_stop():
                break
            temps = self.way.temps or TEMPERATURES
            temp = temps[n % len(temps)]
            prompt = self.request(group, skip=n)
            words = sum(int(self.beats[k].get("words") or 400) for k in group)
            raw = self._ask(prompt, "draft.beat", temp, max(900, int(words * 3)))
            parts = split_marked(raw, [k + 1 for k in group])
            for k in group:
                text = parts.get(k + 1, "")
                want = int(self.beats[k].get("words") or 0)
                if len(group) > 1 and (not text or (want and len(text.split()) < want * SHORT_SHARE)):
                    # Missing or short in the piece: finished beat by beat.
                    alone = self.request([k], skip=n)
                    text = self._ask(alone, "draft.beat", temp, max(900, int((want or 400) * 3)))
                    prompt_k = alone
                else:
                    prompt_k = prompt
                if not text:
                    continue
                v = Version(text, self.check(k, text), self._distance(text), temp, n,
                            request=prompt_k)
                self._judge_copy(v)                                         # A.40
                out[k].append(self.revise(k, v))
        return out

    # ── The whole run ───────────────────────────────────────────────

    def run(self) -> Report:
        from src.ai import draft_habits
        rep = Report(beats=len(self.beats))
        ok, why = self.session.may_draft()
        if not ok:
            rep.refused = why
            return rep
        if self.llm is None:
            rep.refused = "Drafting needs a model: choose one for Writing in Settings."
            return rep
        self.session.go_to("drafting")
        from src.data import drafted_text
        rep.voice_ready = drafted_text.voice_ready(self.project, self.own)
        rep.assumed = list(self.session.assumptions)
        rep.passed = [_s(x.get("what")) for x in self.session.issues if x.get("how") == "go on anyway"]
        for d in self.session.drafts or []:          # beats kept from before a stop or failure
            if d.get("accepted") and int(d.get("beat", -1)) < self.running.done:
                rep.done.append(Done(int(d["beat"]), _s(d.get("title")), d["accepted"],
                                     d.get("how", "app")))
        i = self.running.done
        while i < len(self.beats):
            if self.should_stop():
                rep.stopped = True
                break
            group = self._group(i)
            self.progress(f"Beat {i + 1} of {len(self.beats)}: writing")
            versions = self.write_piece(group)
            for k in group:
                vs = versions.get(k) or []
                if not vs:
                    rep.stopped = rep.stopped or self.should_stop()
                    if not rep.stopped:
                        rep.chapter_notes.append(f"The model gave nothing for beat {k + 1}; "
                                                 "the beats before it are kept.")
                    break
                self.progress(f"Beat {k + 1} of {len(self.beats)}: checking")
                if self.app_chooses:
                    text, how = _first_choice(k, vs)
                else:
                    text, how = self.choose(k, vs)
                if not _s(text):
                    rep.stopped = True
                    break
                sharpened = 0
                if self.app_chooses:
                    text, sharpened = self.sharpen(k, text)
                if self.app_chooses and self.way.again:                    # A.40
                    from src.ai import draft_ask, draft_prompts
                    system = draft_prompts.system("draft.beat", self.tier, self.project,
                                                  task="long_form", chapter=self.chapter,
                                                  where=self.where())                      # Z.3
                    text, asked = draft_ask.write_again(self.llm, text, self.own.text, system,
                                                        barred=self.barred)
                    self.requests += asked
                start = min(vs, key=lambda v: v.rank())
                if how != "app":
                    draft_habits.record(self.project, self.chapter.id, self.beats[k].get("text", ""),
                                        start.text, text)
                left = self.check(k, text)
                self.running.after(k, self.beats, text, self.names)
                if self.way.barred:                                        # A.40
                    from src.ai import draft_ask
                    found = draft_ask.overused(self.running.text, self.own.text, self.names)
                    self.barred = list(dict.fromkeys(list(self.barred) + found))[:30]
                self.session.running = self.running.as_dict()
                old = next((d for d in self.session.drafts if d.get("beat") == k), {})
                rec = {x: y for x, y in old.items() if x != "editing"}   # the window's provenance
                rec.update({"beat": k, "title": self.beats[k].get("text", ""), "accepted": text,
                            "how": how, "versions": [v.text for v in vs],
                            "requests": [v.request for v in vs],
                            "started_from": rec.get("started_from") or start.text,
                            "checks": [f.words for f in left if f.weight == "fix"]})
                self.session.drafts = [d for d in self.session.drafts if d.get("beat") != k]
                self.session.drafts.append(rec)
                self.keep()
                rep.done.append(Done(k, _s(self.beats[k].get("text")), text, how, vs,
                                     [f for f in left], sharpened))
                for f in left:
                    if f.kind == "flat":
                        rep.flat_left.append((k, f.quote))
            else:
                i = group[-1] + 1
                continue
            break
        rep.requests = self.requests
        rep.continued, rep.cut_back = self.continued, self.cut_back
        if self.fitted:                                             # X.9: said, never silent
            rep.chapter_notes.append(fitted_note(self.fitted))
        rep.not_in_reporting = self.not_in_reporting(rep.text)     # Z.5: every draft, no setting
        if not rep.stopped and len(rep.done) == len(self.beats):
            self.chapter_pass(rep)
            self.session.go_to("review")
            self.keep()
        rep.requests = self.requests
        return rep

    # ── Once, for the whole chapter ─────────────────────────────────

    def chapter_pass(self, rep: Report) -> None:
        from src.ai import draft_voice as dv
        from src.ai.draft_checks import _covered
        from src.ai.rewrite_quality import restated_sentences
        by = {d.index: d for d in rep.done}
        pay = next((k for k, b in enumerate(self.beats) if b.get("payoff")), None)
        moment = _s((self.session.payoff or {}).get("moment"))
        if pay is not None and moment and pay in by and not _covered(by[pay].text, moment, 0.34):
            rep.chapter_notes.append(f"The payoff's moment (“{moment[:80]}”) is not clear in "
                                     f"beat {pay + 1}.")
        opens = _s((self.session.payoff or {}).get("opens"))
        for s in self.running.setups:
            if not s.get("paid") and not (opens and _overlap(s["what"], opens) >= 0.5):
                rep.chapter_notes.append(f"Set up in beat {s['beat'] + 1} and not paid: "
                                         f"{s['what']}.")
        rep.voice = dv.measure(rep.text, self.own.text)
        order = sorted(by)
        for a, b in zip(order, order[1:]):
            for sent, _old in restated_sentences(by[b].text, by[a].text)[:1]:
                rep.chapter_notes.append(f"Beat {b + 1} repeats beat {a + 1}: “{sent[:80]}”.")
        if self.book is None:
            rep.read_skipped = ("The continuity read was skipped: no model is set for Book "
                                "check & long reads.")
            return
        self.progress("Reading the whole chapter against the book")
        try:
            from src.ai import story_read
            found = story_read.read_chapter(self.book, self.project, self.chapter, rep.text)
        except Exception as e:                              # noqa: BLE001
            rep.read_skipped = f"The continuity read could not be done ({e})."
            return
        rep.facts = list(found.get("facts") or [])
        for kind in story_read.KINDS:
            for f in found.get(kind) or []:
                rep.read_notes.append(dict(f, kind=kind, source="model"))
        for f in rep.read_notes[:3]:
            self._mend(rep, f)

    def _mend(self, rep: Report, f: Dict[str, Any]) -> None:
        """One targeted revision of the passage a read finding names."""
        quote = _s(f.get("quote"))
        hit = next((d for d in rep.done if quote and quote[:40] in d.text), None)
        if hit is None:
            return
        paras = [p for p in re.split(r"\n\s*\n", hit.text) if p.strip()]
        para = next((p for p in paras if quote[:40] in " ".join(p.split())), None)
        if para is None:
            return
        from src.ai import prompt_mends as pm
        last = pm.format_line("\n\nWrite the passage again, "
                              f"{pm.what_is_written(self.project)} only.")
        prompt = (f"THE NOTE: {_s(f.get('why'))}\nTHE LINE: “{quote}”\n\nTHE PASSAGE:\n{para}"
                  f"{last}")
        new = self._ask(prompt, "draft.join", 0.4, 900)
        if not new:
            return
        trial = hit.text.replace(para, new, 1)
        if len(self.check(hit.index, trial)) <= len(self.check(hit.index, hit.text)):
            hit.text = trial
            f["mended"] = True


# ── Where it lands ──────────────────────────────────────────────────────

def land(project: Any, chapter: Any, text: str, *, project_dir: Any = None, model: str = "",
         append: bool = False) -> Any:
    """The draft into the chapter, never over the writer's text: an empty
    chapter takes it; a chapter with text keeps its text as a revision and
    the draft becomes a new revision ("go on" appends the same way).
    Recorded as the chat's writing (``drafted_text``). Returns an undo."""
    from datetime import datetime
    from src.data import drafted_text
    before = (chapter.content, getattr(chapter, "html_content", ""),
              len(chapter.revisions), chapter.active_revision_number)
    stamp = datetime.now().strftime("%Y-%m-%d %H:%M")
    new = (chapter.content.rstrip() + "\n\n" + text.strip()) if append and chapter.content.strip() \
        else text.strip()
    if chapter.content.strip():
        chapter.add_revision(notes=f"Your text before the draft ({stamp})",
                             project_dir=project_dir)
        if hasattr(chapter, "html_content"):
            chapter.html_content = ""
        chapter.add_revision(notes=f"Drafted in the chat ({stamp})", content=new,
                             project_dir=project_dir)
    chapter.content = new
    if hasattr(chapter, "html_content"):
        chapter.html_content = ""
    drafted_text.record(project, chapter.id, text, model=model, how="draft")
    from src.ai import references_check                     # Z.15: a paper's marks linked
    references_check.link_taken(project, chapter, text)

    def undo() -> str:
        chapter.content, html, n, active = before
        if hasattr(chapter, "html_content"):
            chapter.html_content = html
        del chapter.revisions[n:]
        chapter.active_revision_number = active
        return f"The {getattr(chapter, 'title', '') or 'chapter'} is as it was."
    return undo
