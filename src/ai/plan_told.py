"""A plan told in the chat becomes the chapter's plan (piece A.37, 4 Dec).

The writer met it: "Lets plan this chapter." followed by some 330 words of
what happens came back as a chapter's JSON in the reply, and nothing
reached the Planner. The message was over ``draft_intent``'s 300
characters and ``chat_actions``' 600, so it went to the general chat,
whose first tag makes a new chapter.

* :func:`detect` — whether a message asks to plan a chapter **and** tells
  the plan (no length cap): ``{"chapter": "this" | "next" | "7" |
  "<title>", "told": the plan's words, "replace": bool}`` or None.
* :func:`read` — one request on the Plot model turns the told words into
  ``{"description", "beats": [...]}`` holding only what the writer said;
  a beat naming someone or something the writer did not is dropped and
  said; a told event no beat holds is said.
* :func:`plain` — with no model: the writer's own sentences, grouped into
  beats by plain rules.
* :func:`data_for` — what ``update_chapter_plan`` is given, to replace the
  beats or to add to them.
* :func:`notes` — at most three plain questions (a name used two ways,
  names the project does not hold); none blocks anything.

No Qt.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence

#: The fewest words after the opening for a message to be a told plan.
MIN_WORDS = 40

_UNIT = r"(?:chapter|part|episode|section)"
_LEAD = (r"(?:(?:ok|okay|so|right|alright|now|then|hi|hey|please|let'?s|lets|let\s+us|"
         r"i\s+want\s+to|i'?d\s+like\s+to|we\s+should|we\s+need\s+to|help\s+me|can\s+you|"
         r"could\s+you|go\s+ahead\s+and)[\s,]+)*")
_TARGET = (r"(?P<target>(?:the\s+)?(?:next|following)\s+" + _UNIT + r"|"
           r"(?:this|the\s+current|the\s+open|my\s+current|the)\s+" + _UNIT + r"|"
           + _UNIT + r"\s+(?P<num>\d{1,3})\b)")
_ACT = r"(?P<act>plan|outline|map\s+out|sketch\s+out|lay\s+out)"
#: "Let's plan this chapter." / "Outline chapter 8:" / "plan out the next chapter"
_OPEN_ACT = re.compile(r"^\s*" + _LEAD + _ACT + r"(?:\s+out)?\s+" + _TARGET, re.I)
#: "Here is the plan for chapter 8:" / "Here's the outline for this chapter."
_OPEN_HERE = re.compile(r"^\s*" + _LEAD + r"(?:here\s+is|here'?s|this\s+is)\s+(?:the|my|a)\s+"
                        r"(?:plan|outline)\s+(?:for|of)\s+" + _TARGET, re.I)
#: "Update the outline and description of chapter 8:"
_OPEN_UPDATE = re.compile(r"^\s*" + _LEAD + r"(?:update|redo|rewrite|replace|change)\s+(?:the\s+)?"
                          r"(?:plan|outline|beats|description)(?:\s+and\s+(?:the\s+)?"
                          r"(?:plan|outline|beats|description))?\s+(?:for|of)\s+" + _TARGET, re.I)
#: "plan Matters of the Occult." — a chapter's title, read against the project.
_OPEN_TITLE = re.compile(r"^\s*" + _LEAD + _ACT + r"\s+(?:the\s+chapter\s+)?[\"“']?(?P<title>.+)$",
                         re.I | re.S)
_WITH_ME = re.compile(r"(?i)\bwith\s+me\b")
_NOT = re.compile(r"(?i)\b(?:don'?t|do\s+not|never|not\s+yet|no\s+need)\b")
_REPLACE = re.compile(r"(?i)\b(?:replace|redo|start\s+over|from\s+scratch|instead\s+of\s+the\s+"
                      r"(?:old|current)|throw\s+out)\b")
_QUESTION_START = re.compile(r"(?i)^\s*(?:how|what|why|when|where|which|who|should|is|are|do|"
                             r"does|did|can\s+i|could\s+i)\b")

_STOP = set("""a an the and or but if then so of to in on at by for from with into onto over
under as is are was were be been being he she it they them his her their its this that
these those there here i we you me my our your not no do does did has have had will would
can could should may might must just very more most some any all each every one two who
whom whose which what when where why how about after before while until up down out off
again also only own same than too into through during him himself herself themselves
itself am being doing""".split())


def _s(x: Any) -> str:
    return " ".join(str(x or "").split()).strip()


def _sentences(text: str) -> List[str]:
    parts = re.split(r"(?:(?<=[.!?…])|(?<=[.!?…][\"”’']))\s+", _s(text))
    return [p.strip() for p in parts if p.strip()]


def _words(text: str) -> List[str]:
    return re.findall(r"[A-Za-z][A-Za-z’']*", text or "")


def _content(text: str) -> set:
    return {w.lower().strip("’'").removesuffix("’s").removesuffix("'s") for w in _words(text)
            if len(w) > 3 and w.lower() not in _STOP}


# ── Seen in code ─────────────────────────────────────────────────────────

def _split_opening(text: str, end: int) -> Optional[tuple]:
    """(the opening sentence, what follows) when the opening ends a
    sentence (".", ":", "!" or a line break) soon after ``end``."""
    m = re.compile(r"[^.:!?\n]{0,60}?(?:[.:!]|\n|\s+-+\s+|\s+—\s+)").match(text, end)
    if not m:
        return None
    return text[:m.end()].strip(), text[m.end():].strip()


def _title_ref(project: Any, rest: str) -> Optional[str]:
    """A chapter's title at the start of ``rest``, longest first."""
    if project is None:
        return None
    from src.ai import plan_changes
    low = rest.lower().lstrip("\"“'")
    titles = sorted((_s(getattr(c, "title", "")) for c in plan_changes._chapters(project)),
                    key=len, reverse=True)
    for t in titles:
        if len(t) >= 3 and low.startswith(t.lower()):
            return t
    return None


def detect(message: str, project: Any = None) -> Optional[Dict[str, Any]]:
    """The chapter and the told plan, when ``message`` asks to plan a
    chapter and tells the plan; else None."""
    text = (message or "").strip()
    if not text:
        return None
    m = _OPEN_ACT.match(text) or _OPEN_HERE.match(text) or _OPEN_UPDATE.match(text)
    ref = ""
    if m:
        target = m.group("target").lower()
        if m.group("num"):
            ref = m.group("num")
        elif re.search(r"\b(?:next|following)\b", target):
            ref = "next"
        else:
            ref = "this"
        split = _split_opening(text, m.end())
    else:
        mt = _OPEN_TITLE.match(text)
        title = _title_ref(project, mt.group("title")) if mt else None
        if not title:
            return None
        ref = title
        start = mt.start("title") + mt.group("title").lower().find(title.lower()) + len(title)
        split = _split_opening(text, start)
    if split is None:
        return None
    opening, told = split
    if _WITH_ME.search(opening) or _NOT.search(opening) or _QUESTION_START.match(text):
        return None
    if opening.rstrip().endswith("?"):
        return None
    if len(_words(told)) < MIN_WORDS or told.rstrip().endswith("?") and len(_sentences(told)) < 2:
        return None
    return {"chapter": ref, "told": told, "replace": bool(_REPLACE.search(opening)),
            "opening": opening}


def chapter_for(project: Any, ref: str, open_chapter: Any = None) -> Any:
    from src.ai import draft_intent, plan_changes
    if ref in ("this", "next") or ref.isdigit():
        return draft_intent.chapter_for(project, ref, open_chapter)
    return plan_changes.chapter_by_ref(project, ref)


# ── The plan read from the told words ────────────────────────────────────

@dataclass
class Plan:
    description: str = ""
    beats: List[Dict[str, Any]] = field(default_factory=list)
    dropped: List[str] = field(default_factory=list)       # beats left out: not the writer's
    missing: List[str] = field(default_factory=list)       # told events no beat holds
    by: str = "model"                                      # "model" or "rules"
    fitted: str = ""                       # X.9: what was left out to fit the model, said


_OPENERS = re.compile(r"(?i)^(?:the\s+(?:goal|aim|point|purpose)\s+of|this\s+chapter|"
                      r"in\s+this\s+chapter|the\s+chapter)\b")
_CONTINUES = re.compile(r"(?i)^(?:he|she|they|it|his|her|their|its|this|that|these|those|"
                        r"there|then|but|and|so|still|meanwhile|instead|in\s+reality|"
                        r"actually|is|are|does|was|were|unable|knowing)\b")


def _first_clause(sentence: str, most: int = 10) -> str:
    clause = re.split(r"[,;:—–]|\s-\s", sentence, maxsplit=1)[0].strip().rstrip(".!?")
    words = clause.split()
    return " ".join(words[:most]) + ("…" if len(words) > most else "")


def plain(told: str) -> Plan:
    """With no model: the writer's own sentences, grouped into beats."""
    sents = _sentences(told)
    description_bits = [s for s in sents[:2]]
    groups: List[List[str]] = []
    from src.ai import beat_arc
    for s in sents:
        if _OPENERS.match(s):
            continue
        # "He wakes up…", "Later…" start a beat of their own (6 Dec): glued
        # to the climax they hid where the chapter falls away
        if groups and _CONTINUES.match(s) and not beat_arc._AFTER.search(s):
            groups[-1].append(s)
        else:
            groups.append([s])
    beats = [{"text": _first_clause(g[0]), "description": " ".join(g), "who": "", "where": "",
              "outcome": ""} for g in groups if g]
    return arranged(Plan(description=" ".join(description_bits), beats=beats, by="rules"))


def arranged(plan: Plan, told: str = "") -> Plan:
    """The plan's beats in the order told (when ``told`` is given) and each
    on its stage and place on the arc (``beat_arc``, 6 Dec)."""
    from src.ai import beat_arc
    beats = beat_arc.in_told_order(plan.beats, told) if told else list(plan.beats)
    plan.beats = beat_arc.shape(beats)
    return plan


def prompt(told: str, chapter_label: str, known: Sequence[str] = (), story: str = "") -> str:
    from src.ai import request_fit
    return request_fit.text_of(prompt_parts(told, chapter_label, known, story))


def prompt_parts(told: str, chapter_label: str, known: Sequence[str] = (),
                 story: str = "") -> List[Any]:
    """X.9: the request as ranked parts: the writer's words are the words
    asked about (never cut while anything else can be); the story before
    is the wider story and keeps its end (the chapters just before)."""
    from src.ai import context_budget as cb
    names = ", ".join(n for n in known if n)[:600]
    parts = [cb.Part("lead", "The writer has told you the plan for " + chapter_label
                     + ". Their words:"),
             cb.Part("told", "<told>\n" + told + "\n</told>", cb.WORDS, "your words")]
    if names:
        parts.append(cb.Part("names", f"Names the project already holds: {names}.", cb.KNOWN,
                             "the names the project holds", keep="start"))
    if story:
        head = _said("The story before this chapter, so you know who and what the writer "
                     "means (never add any of it to the beats):") + "\n"
        parts.append(cb.Part("story", head + story, cb.WIDER, "the story before this chapter",
                             head=head, keep="end"))
    parts.append(cb.Part("format", _said(_FORMAT)))
    return parts


def _said(text: str) -> str:
    """S.15: the app's own ``text`` in the open project's kind's words (a
    Novel's, and any with ``kind_drafting`` off, unchanged)."""
    from src.ai import prompt_standard
    return prompt_standard.words(None, text, switch="kind_drafting")


_FORMAT = ("Return JSON only, in this shape:\n"
            '{"description": "two or three sentences: what this chapter is for and what '
            'happens, in the writer\'s own words where they fit", '
            '"beats": [{"title": "a short title", "happens": "what happens, from the '
            'writer\'s words", "who": ["…"], "where": "…", "outcome": "what has changed by '
            'the end of the beat", "stage": "exposition|rising|climax|falling|resolution"}]}\n\n'
            "Go through the writer's words sentence by sentence, first to last: one beat for "
            "each thing that happens, and the beats in the same order as the sentences they "
            "come from. A sentence that explains rather than happens (what it means, what the "
            "reader does not know yet) goes into the beat it explains, never a beat of its "
            "own and never moved. Use only what the writer said: add no event, person, place "
            "or reason of your own. Names exactly as the writer wrote them. Where the writer "
            "says what the reader does not know yet, keep it out of the beat's title and put "
            "it in \"happens\" as the writer's note.\n\n"
            "Each beat's stage, in this order and never going back: exposition sets the "
            "scene before the chapter's trouble starts (the opening beat at most); rising is "
            "each step that raises the pressure; climax is the one beat where the pressure "
            "peaks and the chapter turns (exactly one); falling is what follows straight from "
            "the climax; resolution is where the chapter lands (its last beat).")


def _names_in(text: str) -> List[str]:
    """Capitalised words that are not the first word of a sentence."""
    out: List[str] = []
    for sent in _sentences(text):
        ws = _words(sent)
        for w in ws[1:]:
            if w[0].isupper() and w.lower() not in _STOP and w not in out:
                out.append(w.rstrip("’'s") if w.endswith(("’s", "'s")) else w)
    return out


def _check(raw: Dict[str, Any], told: str) -> Plan:
    from src.ai import beat_arc, draft_engine
    told_low = {w.lower().removesuffix("’s").removesuffix("'s") for w in _words(told)}
    plan = Plan(description=_s(raw.get("description")))
    for i, item in enumerate(raw.get("beats") or raw.get("events") or []):
        if not isinstance(item, dict):
            continue
        b = draft_engine.beat_from(item, i)
        if not b["text"]:
            continue
        names = list(b.get("people") or []) + ([b["place"]] if b.get("place") else [])
        names += _names_in(f"{b['text']}. {b['description']}")
        strange = [n for n in names
                   if any(w.lower().removesuffix("’s").removesuffix("'s") not in told_low
                          for w in _words(n) if w[0].isupper() and w.lower() not in _STOP)]
        if strange:
            plan.dropped.append(f"“{b['text']}” (it names {', '.join(strange[:2])}, "
                                "which you did not write)")
            continue
        plan.beats.append({"text": b["text"], "description": b["description"],
                           "who": ", ".join(b.get("people") or []), "where": b.get("place", ""),
                           "outcome": b.get("outcome", ""),
                           "stage": beat_arc.stage_of(item.get("stage"))})
    held = set()
    for b in plan.beats:
        held |= _content(" ".join(_s(v) for v in b.values()))
    held |= _content(plan.description)
    for s in _sentences(told):
        words = _content(s)
        if len(words) >= 4 and len(words & held) / len(words) < 0.34:
            plan.missing.append(s)
    return plan


def read(llm: Any, told: str, chapter_label: str, *, private: Sequence[str] = (),
         known: Sequence[str] = (), tier: str = "mid", story: str = "") -> Plan:
    """The plan from the told words: the model's, checked; the plain one
    when there is no model or its reply cannot be read twice."""
    if llm is None:
        return plain(told)
    from src.ai import draft_prompts, privacy
    from src.ai.tool_registry import loads
    asked = privacy.redact(told, private) if private else told
    system = draft_prompts.system("plan.told", tier, None, task="outline")
    from src.ai import request_budget as rb, request_fit
    again = "\n\nYour last reply could not be read. JSON only."
    shaped = request_fit.shape(llm, "plan from what was told",
                               rb.Reply(per_item=PER_BEAT, items=beats_in(asked), format=80),
                               prompt_parts(asked, chapter_label, known, story), system=system,
                               want=2400, extra_tokens=len(again) // 3)
    p = shaped.prompt
    data = None
    for attempt in range(2):
        try:
            reply = llm.generate_text(p if attempt == 0 else p + again,
                                      system_prompt=system, temperature=0.2,
                                      max_tokens=shaped.max_tokens) or ""
        except Exception as e:                              # noqa: BLE001
            print(f"[plan told] {e}")
            reply = ""
        m = re.search(r"\{.*\}", reply, re.S)
        data = loads(m.group(0)) if m else None
        if isinstance(data, dict) and (data.get("beats") or data.get("events")):
            break
        data = None
    if data is None:
        out = plain(told)
        out.by = "rules"
        out.fitted = shaped.line()
        return out
    plan = _check(data, told)
    plan.fitted = shaped.line()
    if not plan.beats:
        out = plain(told)
        out.dropped = plan.dropped
        out.fitted = plan.fitted
        return out
    if not plan.description:
        plan.description = plain(told).description
    return arranged(plan, told)


PER_BEAT = 70              #: tokens: one beat's JSON (title, happens, who, where, outcome, stage)


def beats_in(told: str) -> int:
    """About how many beats the told words make: a sentence each, at most
    thirty (X.9: the reply by the beats asked for)."""
    return max(1, min(30, len(_sentences(told))))


# ── Applied ──────────────────────────────────────────────────────────────

def data_for(chapter: Any, plan: Plan, how: str) -> Dict[str, Any]:
    """What ``update_chapter_plan`` is given: ``how`` is "replace" or "add"."""
    pl = getattr(chapter, "planning", None)
    out: Dict[str, Any] = {"chapter_id": getattr(chapter, "id", "")}
    current = _s(getattr(pl, "description", ""))
    if how == "add":
        # beats with no description were replaced, not added to (found 6 Dec)
        if plan.description and current and plan.description not in current:
            out["append_description"] = plan.description
        elif plan.description and not current:
            out["description"] = plan.description
        out["add_events"] = list(plan.beats)
    else:
        if plan.description:
            out["description"] = plan.description
        out["replace_events"] = list(plan.beats)
    return out


def holds(chapter: Any) -> Dict[str, int]:
    """What the chapter's plan already holds: description, beats, ticked."""
    pl = getattr(chapter, "planning", None)
    events = list(getattr(pl, "events", None) or [])
    return {"description": 1 if _s(getattr(pl, "description", "")) else 0,
            "beats": len(events), "ticked": sum(1 for e in events if getattr(e, "completed", False))}


def reply(label: str, plan: Plan, done_words: str = "") -> str:
    lines = [f"Updated {label}'s plan: " + ("the description and " if plan.description else "")
             + f"{len(plan.beats)} {'beat' if len(plan.beats) == 1 else 'beats'}."]
    if plan.by == "rules":
        lines.append("No model made this: I split your own words into beats.")
    if plan.fitted:
        lines.append(plan.fitted)
    lines += [f"{i}. {b['text']}" for i, b in enumerate(plan.beats, 1)]
    from src.ai import beat_arc
    arc = beat_arc.stages_line(plan.beats) if all(b.get("stage") for b in plan.beats) else None
    if arc:
        lines.append(f"On the arc: {arc}. Change any beat's stage in the Planner.")
    return "\n".join(lines)


# ── Notes, never blocking ────────────────────────────────────────────────

def _leading_names(told: str) -> Dict[str, int]:
    out: Dict[str, int] = {}
    for s in _sentences(told):
        ws = _words(s)
        if len(ws) >= 2 and ws[0][0].isupper() and ws[0].lower() not in _STOP \
                and not ws[0].lower().endswith("ing"):
            out[ws[0]] = out.get(ws[0], 0) + 1
    return out


def _known(project: Any) -> set:
    names = set()
    for c in getattr(project, "characters", None) or []:
        for w in _words(_s(getattr(c, "name", ""))):
            names.add(w.lower())
    wb = getattr(project, "worldbuilding", None)
    for attr in ("places", "locations", "factions", "cultures"):
        for it in getattr(wb, attr, None) or []:
            for w in _words(_s(getattr(it, "name", ""))):
                names.add(w.lower())
    return names


def notes(told: str, project: Any = None, plan: Optional[Plan] = None) -> List[str]:
    """At most three plain questions; none blocks anything."""
    out: List[str] = []
    lead = {n: k for n, k in _leading_names(told).items() if k >= 2}
    sents = _sentences(told)
    pairs = [(a, b) for a in lead for b in lead if a < b
             and not any(a in s and b in s for s in sents)]
    if pairs:
        a, b = pairs[0]
        first = min((a, b), key=lambda n: told.find(n))
        second = b if first == a else a
        out.append(f"You wrote both {first} and {second} for what reads as one person. "
                   "The same person?")
    if project is not None:
        known = _known(project)
        if known:
            strange = [n for n in _names_in(told) if n.lower() not in known
                       and n.lower() not in _STOP][:3]
            if strange:
                out.append(("These names are not in the project yet: " if len(strange) > 1 else
                            "This name is not in the project yet: ") + ", ".join(strange)
                           + ". Add them as characters or places?" if len(strange) > 1 else
                           f"{strange[0]} is not in the project yet. A new character or place?")
    if plan is not None:
        for d in plan.dropped[:1]:
            out.append(f"I left out a beat the model added: {d}.")
        if plan.missing:
            out.append("No beat holds this, from what you told me: “"
                       + plan.missing[0][:140] + "”. Add it?")
    return out[:3]
