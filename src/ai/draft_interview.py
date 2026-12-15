"""The questions before a chapter is drafted (piece A.21, 4 Dec).

**The loop, in code** (:class:`Interview`):

1. take the open gaps (``draft_gaps``), must-haves first;
2. ask a round: up to five questions on a large model, three on a mid, two
   on a small; gaps of one group are asked together;
3. read the writer's reply into answers, each tied to a gap (``given``,
   ``unsure``, ``declined``);
4. close the gaps answered, and go round again;
5. stop when no must-have and no should-have is open, or when the writer
   says to go on and no must-have is open.

There is no cap on rounds. A gap asked twice without an answer is asked a
third time as choices; after that the chat says plainly it cannot go on
without it and offers to help work it out (:attr:`Round.stuck`). A
declined should-have is recorded as assumed; a must-have is never
declined away and never filled by the chat: a choice becomes an answer
only when the writer picks it.

**The model's part** (``draft.interview``, :mod:`draft_prompts`): it words
the questions for this story and may offer choices, each resting on the
brief; it reads the reply into answers. With no model, the fixed
questions are asked as written, the reply is read by plain rules, and the
choices are the project's own lists.

Nothing is saved to the project here: :meth:`Interview.plan_change` gives
what "Save to the project" would write, and :meth:`Interview.save` writes
it (through ``chat_reach``, each change with its Undo) only when called.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

ROUND_SIZE = {"small": 2, "mid": 3, "large": 5, "frontier": 5, "none": 3, "": 3}
_UNSURE = re.compile(r"(?i)\b(?:i\s*don'?t\s*know|not\s+sure|unsure|you\s+(?:choose|decide|pick)|"
                     r"what\s+do\s+you\s+think|no\s+idea|dunno|up\s+to\s+you|any\s+ideas)\b")
_DECLINE = re.compile(r"(?i)^\s*(?:skip|pass|leave\s+it|no\s+need|doesn'?t\s+matter|never\s*mind|"
                      r"n/?a|-+)\s*[.!]?\s*$")
_NONE = re.compile(r"(?i)^\s*(?:none|no|nothing|not\s+really|no\s+lines?)\s*[.!]?\s*$")
# "Go on" as the questions' own message asks; not "go on, he was …".
_GO_ON = re.compile(r"(?i)^\s*(?:ok(?:ay)?[,.]?\s+)?(?:please\s+)?(?:go\s+on|carry\s+on|move\s+on|"
                    r"continue|keep\s+going|that'?s\s+enough|enough\s+questions)"
                    r"(?:\s+(?:please|now))?\s*[.!]?\s*$")
_NUM = re.compile(r"^\s*(?:\(?(\d{1,2})[.):]|q(\d{1,2})[.):]?)\s*", re.I)


@dataclass
class Question:
    key: str
    ask: str
    why: str = ""
    weight: str = "must"
    choices: List[Dict[str, str]] = field(default_factory=list)    # {text, rests_on}
    group: str = ""


@dataclass
class Round:
    questions: List[Question] = field(default_factory=list)
    done: bool = False
    stuck: List[str] = field(default_factory=list)                  # gap keys asked three times

    def words(self) -> str:
        if self.done:
            return "That is everything I need."
        lines = []
        for i, q in enumerate(self.questions, 1):
            lines.append(f"{i}. {q.ask}" + (f" ({q.why})" if q.why else ""))
            for j, c in enumerate(q.choices, 1):
                rest = f" — {c['rests_on']}" if c.get("rests_on") else ""
                lines.append(f"   {chr(96 + j)}) {c['text']}{rest}")
        for key in self.stuck:
            lines.append(f"I cannot go on without {key.replace('_', ' ')}. Shall we work it "
                         "out together?")
        return "\n".join(lines)


def _s(x: Any) -> str:
    return " ".join(str(x or "").split()).strip()


class Interview:
    def __init__(self, brief: Any, session: Any = None, *, tier: str = "mid"):
        self.brief = brief
        self.session = session
        self.tier = tier
        self.answers: Dict[str, Any] = {}        # gap key -> text, or {"status": ...}
        self.asked: Dict[str, int] = {}
        self.last: Optional[Round] = None
        self.assumed: List[str] = []
        if session is not None:
            for a in getattr(session, "answers", []) or []:
                self.answers[a["key"]] = a.get("answer")

    # ── What is open ────────────────────────────────────────────────

    def open(self):
        from src.ai import draft_gaps
        return draft_gaps.gaps(self.brief, self.answers)

    def must_open(self) -> List[str]:
        return [g.key for g in self.open() if g.weight == "must"]

    def done(self) -> bool:
        return not [g for g in self.open() if g.weight in ("must", "should")]

    def may_go_on(self, text: str) -> bool:
        """The writer says to go on: allowed when no must-have is open."""
        from src.ai import go_ahead
        said = go_ahead.is_go_ahead(text) or bool(_GO_ON.match(text or ""))
        return said and not self.must_open()

    # ── A round ─────────────────────────────────────────────────────

    def _choices(self, gap: Any) -> List[Dict[str, str]]:
        out = [{"text": c, "rests_on": "from the project"} for c in gap.choices if _s(c)]
        if out:
            return out[:3]
        project = getattr(self.brief, "project", None)
        key = gap.key
        if key.startswith("payoff_") or key == "payoff":
            from src.ai import draft_payoff
            return [{"text": c.turns, "rests_on": c.rests_on}
                    for c in draft_payoff.candidates(project, self.brief.chapter, self.brief)]
        if key in ("who", "pov"):
            return [{"text": c.name, "rests_on": "a character page"}
                    for c in (getattr(project, "characters", None) or [])][:3]
        if key == "where":
            return [{"text": p.name, "rests_on": "World ▸ Places"} for p in
                    (getattr(getattr(project, "worldbuilding", None), "places", None) or [])][:3]
        return []

    def next_round(self, llm: Any = None) -> Round:
        gaps = [g for g in self.open() if g.weight in ("must", "should")]
        if not gaps:
            self.last = Round(done=True)
            return self.last
        stuck = [g.key for g in gaps if g.weight == "must" and self.asked.get(g.key, 0) >= 3]
        size = ROUND_SIZE.get(self.tier, 3)
        picked, groups = [], []
        for g in gaps:
            if g.key in stuck or (g.weight != "must" and self.asked.get(g.key, 0) >= 3):
                continue
            if len(picked) >= size:
                break
            if picked and g.group and g.group in groups:
                picked.append(g)
                continue
            picked.append(g)
            if g.group:
                groups.append(g.group)
        qs = []
        for g in picked[:max(size, 1) + 1]:
            n = self.asked.get(g.key, 0)
            q = Question(g.key, g.question, weight=g.weight, group=g.group)
            if n >= 2:                                  # the third asking: as choices
                q.choices = self._choices(g)
                q.ask = f"{g.question} (choose one, or write your own)"
            qs.append(q)
        if llm is not None and qs:
            qs = self._worded(llm, qs) or qs
        for q in qs:
            self.asked[q.key] = self.asked.get(q.key, 0) + 1
        self.last = Round(qs, stuck=stuck)
        return self.last

    def _worded(self, llm: Any, qs: List[Question]) -> Optional[List[Question]]:
        """The model words the round's questions; choices must name what they rest on."""
        from src.ai import context_budget as cb, draft_fit, draft_prompts, request_fit
        from src.ai import tool_registry
        asked = ("OPEN QUESTIONS (gap key: the question):\n"
                 + "\n".join(f"{q.key}: {q.ask}" for q in qs)
                 + "\n\nANSWERS SO FAR:\n" + "\n".join(
                     f"{k}: {v}" for k, v in self.answers.items() if v) + "\n")
        # X.9: the brief as parts (each within its share of 6,000 characters,
        # as before), so the story so far and the facts stay when the plan is
        # long; then fitted to the model
        try:
            parts = list(self.brief.as_parts(None, 6000))
        except Exception:
            parts = [cb.Part("brief", self.brief.as_prompt(6000), cb.KNOWN, "the brief",
                             keep="start")]
        parts.append(cb.Part("asked", asked))
        system = draft_prompts.system("draft.interview", self.tier,
                                      getattr(self.brief, "project", None))
        shaped = request_fit.shape(llm, "draft: interview", draft_fit.interview_reply(len(qs)),
                                   parts, system=system, want=900)
        prompt = shaped.prompt
        try:
            raw = llm.generate_text(prompt, system_prompt=system, temperature=0.4,
                                    max_tokens=shaped.max_tokens)
        except Exception as e:                          # noqa: BLE001
            print(f"[draft interview] model: {e}")
            return None
        data = tool_registry.loads(raw or "") or {}
        by_key = {q.key: q for q in qs}
        for item in data.get("questions") or []:
            if not isinstance(item, dict):
                continue
            q = by_key.get(_s(item.get("gap")))
            if q is None:
                continue
            if _s(item.get("ask")):
                q.ask = _s(item["ask"])
            q.why = _s(item.get("why"))[:160]
            chosen = [{"text": _s(c.get("text")), "rests_on": _s(c.get("rests_on"))}
                      for c in (item.get("choices") or []) if isinstance(c, dict)]
            chosen = [c for c in chosen if c["text"] and c["rests_on"]][:3]
            if chosen and not q.choices:
                q.choices = chosen
        return list(by_key.values())

    # ── Reading the reply ───────────────────────────────────────────

    def _segments(self, reply: str, n: int) -> List[str]:
        text = (reply or "").strip()
        if n <= 1:
            return [text]
        lines = [x.strip() for x in text.splitlines() if x.strip()]
        numbered: Dict[int, str] = {}
        for x in lines:
            m = _NUM.match(x)
            if m:
                numbered[int(m.group(1) or m.group(2))] = x[m.end():].strip()
        if numbered:
            return [numbered.get(i + 1, "") for i in range(n)]
        if len(lines) >= n:
            return lines[:n - 1] + [" ".join(lines[n - 1:])]
        parts = [p.strip() for p in re.split(r"(?<=[.!?;])\s+", text) if p.strip()]
        return (parts + [""] * n)[:n] if len(parts) >= n else [text] + [""] * (n - 1)

    def _pick(self, q: Question, seg: str) -> Optional[str]:
        if not q.choices:
            return None
        m = re.match(r"(?i)^\s*(?:\(?([a-c])\)?|([1-3]))\s*[.)]?\s*$", seg)
        if m:
            i = "abc".index(m.group(1).lower()) if m.group(1) else int(m.group(2)) - 1
            return q.choices[i]["text"] if i < len(q.choices) else None
        low = seg.lower()
        for c in q.choices:
            if c["text"].lower() == low or (len(low) > 6 and c["text"].lower().startswith(low)):
                return c["text"]
        return None

    def read(self, reply: str, llm: Any = None) -> Dict[str, Dict[str, Any]]:
        """The reply to the last round, as answers by gap. Closed gaps stay
        closed; an unsure answer brings choices next time."""
        rnd = self.last
        if rnd is None or not rnd.questions:
            return {}
        got: Dict[str, Dict[str, Any]] = {}
        if llm is not None:
            got = self._read_by_model(llm, reply, rnd) or {}
        if not got:
            for q, seg in zip(rnd.questions, self._segments(reply, len(rnd.questions))):
                seg = seg.strip()
                if not seg:
                    continue
                picked = self._pick(q, seg)
                if picked:
                    got[q.key] = {"status": "given", "answer": picked}
                elif q.key == "own_lines" and _NONE.match(seg):
                    got[q.key] = {"status": "given", "answer": "none"}
                elif _UNSURE.search(seg):
                    got[q.key] = {"status": "unsure", "answer": seg}
                elif _DECLINE.match(seg) or (_NONE.match(seg) and q.weight != "must"):
                    got[q.key] = {"status": "declined", "answer": ""}
                else:
                    got[q.key] = {"status": "given", "answer": seg}
        for key, a in got.items():
            q = next((x for x in rnd.questions if x.key == key), None)
            status = a.get("status")
            if status == "given" and _s(a.get("answer")):
                self.answers[key] = _s(a["answer"])
                self.asked.pop(key, None)
            elif status == "declined" and q is not None and q.weight != "must":
                self.answers[key] = {"status": "declined"}
                self.assumed.append(key)
            elif status == "unsure":
                self.asked[key] = max(self.asked.get(key, 0), 2)    # choices next time
            self._keep(key, q)
        return got

    def _read_by_model(self, llm: Any, reply: str, rnd: Round) -> Dict[str, Dict[str, Any]]:
        from src.ai import draft_prompts, tool_registry
        prompt = ("QUESTIONS ASKED (gap key: question):\n"
                  + "\n".join(f"{q.key}: {q.ask}" for q in rnd.questions)
                  + f"\n\nTHE WRITER'S REPLY:\n{reply}\n\nRead the reply into answers.")
        try:
            raw = llm.generate_text(prompt, system_prompt=draft_prompts.system(
                "draft.interview", self.tier, getattr(self.brief, "project", None)),
                temperature=0.1, max_tokens=700)
        except Exception as e:                          # noqa: BLE001
            print(f"[draft interview] model: {e}")
            return {}
        data = tool_registry.loads(raw or "") or {}
        asked = {q.key for q in rnd.questions}
        out = {}
        for k, v in (data.get("answers") or {}).items():
            if k in asked and isinstance(v, dict) and v.get("status") in (
                    "given", "unsure", "declined"):
                out[k] = {"status": v["status"], "answer": _s(v.get("answer"))}
        return out

    def _keep(self, key: str, q: Optional[Question]) -> None:
        """The session keeps each answer with its question and field (not saved yet)."""
        if self.session is None or key not in self.answers:
            return
        from src.ai import draft_gaps
        gap = next((g for g in draft_gaps.gaps(self.brief, {}) if g.key == key), None)
        field_ = ".".join(str(x) for x in (gap.saves_to if gap else ()))
        self.session.answer(key, q.ask if q else key, self.answers[key], field_, saved=False)
        if key == "own_lines":
            keep_lines(self.session, self.answers[key] if isinstance(self.answers[key], str)
                       else "")
        if key.startswith("payoff_"):
            part = key[len("payoff_"):]
            if isinstance(self.answers[key], str):
                self.session.payoff[part] = self.answers[key]

    def pick(self, key: str, choice: str) -> None:
        """The writer picked a choice: only now is it an answer."""
        self.answers[key] = _s(choice)
        self.asked.pop(key, None)
        self._keep(key, None)

    # ── Saving to the project ───────────────────────────────────────

    def plan_change(self) -> Dict[str, Any]:
        """What "Save to the project" would write to the chapter's plan."""
        from src.ai import draft_gaps
        data: Dict[str, Any] = {}
        gaps = {g.key: g for g in draft_gaps.gaps(self.brief, {})}
        for key, value in self.answers.items():
            g = gaps.get(key)
            if g is None or not isinstance(value, str) or not value or not g.saves_to:
                continue
            if g.saves_to[0] != "update_chapter_plan":
                continue
            fld = g.saves_to[1]
            if fld == "description":
                data["append_description"] = value
            elif fld in ("characters_featured", "locations"):
                data.setdefault("add_to", {})[fld] = [x.strip() for x in re.split(r",|\band\b", value)
                                                     if x.strip()]
            elif fld == "subplot_notes":
                data["subplot_notes"] = [{"title": value[:60], "content": value}]
            elif fld == "update_event" and len(g.saves_to) > 2:
                data.setdefault("update_event", []).append({"id": g.saves_to[2],
                                                            "set": {"outcome": value}})
            else:
                data[fld] = value
        return data

    def save(self, apply: Callable[[str, Dict[str, Any]], str]) -> str:
        """Save to the project: ``apply`` is the chat's own change-maker
        (``chat_reach_ui.apply``), so the change is listed and has its Undo."""
        data = self.plan_change()
        if not data:
            return "Nothing to save to the plan."
        words = apply("update_chapter_plan", data)
        if self.session is not None:
            for a in self.session.answers:
                a["saved"] = True
        return words


# ── The writer's own lines ─────────────────────────────────────────────

_QUOTED = re.compile(r"[“\"]([^”\"]{3,300})[”\"]")


def lines_in(text: str) -> List[str]:
    """The lines the writer gave, word for word: each quoted passage, or
    else each line of the reply."""
    text = text or ""
    if _NONE.match(text):
        return []
    quoted = [m.group(1).strip() for m in _QUOTED.finditer(text)]
    if quoted:
        return quoted
    return [x.strip(" -•*\t") for x in text.splitlines() if len(x.strip()) >= 3]


def keep_lines(session: Any, text: str, beat: str = "") -> List[str]:
    """Keep the writer's lines in the session, with their beat once the
    outline gives one ("" until then). "none" is an answer: nothing kept."""
    got = lines_in(text)
    if session is None:
        return got
    key = beat or "unplaced"
    have = session.lines.setdefault(key, [])
    for line in got:
        if line not in have:
            have.append(line)
    if not got:
        session.lines.setdefault(key, [])
    return got


def place_lines(session: Any, beat_of: Callable[[str], str]) -> List[str]:
    """Once the outline exists: each unplaced line goes to the beat
    ``beat_of`` gives ("" when it cannot tell: those are asked about again)."""
    left = []
    for line in list(session.lines.get("unplaced", [])):
        b = beat_of(line)
        if b:
            session.lines.setdefault(b, []).append(line)
        else:
            left.append(line)
    session.lines["unplaced"] = left
    return left
