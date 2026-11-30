"""The guest sheet (piece G.7): who is on a Podcast episode or a Video
series video, and what to ask them.

One more document in the part's package (``media_package``): "Guest sheet",
kept in ``<project>.submission.json`` beside the part's other documents
(``video_guests``, ``podcast_guests``), with earlier versions kept as F.11
keeps them. **The text is the sheet**: a small Markdown layout that the
package's screen shows as a list (``guest_sheet_ui``), that exports as it
is (Word, Markdown) and that Earlier versions puts back whole::

    ## Maria Ortiz
    *Council clerk · say it: mah-REE-ah*

    **Introduction:** My guest today is Maria Ortiz, council clerk. …

    **Questions**
    1. ☐ What did you see that night?
       - How far away were you?
    2. ☑ Why did you stay?

    **Avoid**
    - Her family.

Lines this module does not know are kept where they were (``Guest.extra``,
``Sheet.preamble``), so nothing typed is lost by reading and writing the
sheet again.

* **Without a model** (``template``) each guest is filled in from their
  page (People or Characters, F.9) and the part's plan (its description,
  scenes and events, the script's headings, the opening's hook). What is
  missing is [bracketed].
* **With a model** only ``model_facts`` is sent (``guest_questions``): the
  person's page without its notes or secret, and the plan without its
  notes. A real person's F.9 fields (role, on the record, source, say it
  as), the sources (how to reach them, notes), a guest whose source is off
  the record, the Avoid list and any line not known here never reach it.

No Qt.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence

VIDEO, PODCAST = "video_series", "podcast"
DOCS = {VIDEO: "video_guests", PODCAST: "podcast_guests"}
LABEL = "Guest sheet"
HOST = "HOST"
HOST_LABELS = ("HOST", "CO-HOST", "PRESENTER", "INTERVIEWER", "ANCHOR")
NOT_GUESTS = HOST_LABELS + ("NARRATOR", "VOICEOVER", "VO")

ASKED, NOT_ASKED = "☑", "☐"
INTRO, QUESTIONS, AVOID = "**Introduction:**", "**Questions**", "**Avoid**"

# A person's page as a model may see it (never notes, secret, or anything
# from kind.json or the sources). An invented character's backstory too.
PAGE_FIELDS = (("personality", "Personality"), ("personality_traits", "Traits"),
               ("motivations", "What drives them"), ("worldview", "How they see the world"),
               ("speaking_style", "How they talk"))
FICTION_FIELDS = (("backstory", "Backstory"),)


def is_guest_doc(doc: str) -> bool:
    return doc in DOCS.values()


# ── The sheet ─────────────────────────────────────────────────────────────

@dataclass
class Question:
    text: str
    asked: bool = False
    follow: List[str] = field(default_factory=list)


@dataclass
class Guest:
    name: str
    details: str = ""                     # the line under the name, without its *…*
    intro: str = ""
    questions: List[Question] = field(default_factory=list)
    avoid: List[str] = field(default_factory=list)
    extra: List[str] = field(default_factory=list)      # lines kept as they were


@dataclass
class Sheet:
    guests: List[Guest] = field(default_factory=list)
    preamble: List[str] = field(default_factory=list)   # lines before the first guest

    def names(self) -> List[str]:
        return [g.name for g in self.guests]

    def guest(self, name: str) -> Optional[Guest]:
        key = _key(name)
        return next((g for g in self.guests if _key(g.name) == key), None)


def _key(name: str) -> str:
    return " ".join(str(name or "").split()).lower()


_NUM = re.compile(r"^\s*(?:\d+[.)]|[-*•])\s+")
_BOX = re.compile(r"^(☐|☑|☒|✓|\[\s?\]|\[[xX✓]\])\s*")
_FOLLOW = re.compile(r"^(?:\s{2,}|\t)[-*•]\s+(.*)$")


def _question(line: str) -> Question:
    body = _NUM.sub("", line, count=1).strip()
    asked = False
    m = _BOX.match(body)
    if m:
        asked = m.group(1) not in ("☐", "[]", "[ ]")
        body = body[m.end():].strip()
    return Question(body, asked)


def parse(text: str) -> Sheet:
    """The sheet in ``text``. Never fails: a line it does not know is kept."""
    sheet = Sheet()
    g: Optional[Guest] = None
    part = ""                              # "", "intro", "questions", "avoid"
    for raw in (text or "").replace("\r\n", "\n").split("\n"):
        line = raw.rstrip()
        s = line.strip()
        if s.startswith("## "):
            g = Guest(s[3:].strip())
            sheet.guests.append(g)
            part = ""
            continue
        if g is None:
            sheet.preamble.append(line)
            continue
        if not s:
            if part == "intro":
                part = ""
            continue
        if s.startswith(INTRO):
            g.intro = s[len(INTRO):].strip()
            part = "intro"
            continue
        if s == QUESTIONS:
            part = "questions"
            continue
        if s == AVOID:
            part = "avoid"
            continue
        if part == "intro":
            g.intro = (g.intro + " " + s).strip()
            continue
        if part == "questions":
            f = _FOLLOW.match(line)
            if f and g.questions:
                g.questions[-1].follow.append(f.group(1).strip())
            elif _NUM.match(line) or _BOX.match(s):
                g.questions.append(_question(s))
            else:
                g.extra.append(line)
            continue
        if part == "avoid":
            g.avoid.append(_NUM.sub("", s, count=1).strip() if _NUM.match(s) else s)
            continue
        if not g.details and not g.intro and not g.questions and not g.extra and \
                len(s) > 2 and s.startswith("*") and s.endswith("*") and not s.startswith("**"):
            g.details = s[1:-1].strip()
            continue
        g.extra.append(line)
    while sheet.preamble and not sheet.preamble[-1].strip():
        sheet.preamble.pop()
    return sheet


def format_sheet(sheet: Sheet) -> str:
    """The sheet as text (what is stored, copied and exported)."""
    blocks: List[str] = []
    if sheet.preamble:
        blocks.append("\n".join(sheet.preamble).strip("\n"))
    for g in sheet.guests:
        lines = [f"## {g.name}"]
        if g.details:
            lines.append(f"*{g.details}*")
        out = ["\n".join(lines)]
        if g.intro:
            out.append(f"{INTRO} {g.intro}")
        if g.extra:
            out.append("\n".join(g.extra))
        q = [QUESTIONS]
        for i, x in enumerate(g.questions, 1):
            q.append(f"{i}. {ASKED if x.asked else NOT_ASKED} {x.text}")
            q.extend(f"   - {f}" for f in x.follow)
        out.append("\n".join(q))
        out.append("\n".join([AVOID] + [f"- {a}" for a in g.avoid]))
        blocks.append("\n\n".join(out))
    return "\n\n".join(b for b in blocks if b.strip()) + "\n"


def is_placeholder(text: str) -> bool:
    t = (text or "").strip()
    return t.startswith("[") and t.endswith("]")


# ── The people ────────────────────────────────────────────────────────────

def people(project: Any) -> List[Any]:
    """Everyone on Story ▸ People (or Characters), in the list's order."""
    return [c for c in (getattr(project, "characters", None) or [])
            if " ".join(str(getattr(c, "name", "") or "").split())]


def people_word(project: Any) -> str:
    """"People" in a true story, else "Characters" (Story's inner tab)."""
    if not _true(project):
        return "Characters"
    try:
        from src.models import project_kind as pk
        return pk.word(project, "characters", capital=True)
    except Exception:
        return "People"


def person_named(project: Any, name: str) -> Any:
    key = _key(name)
    return next((c for c in people(project) if _key(c.name) == key), None)


def _true(project: Any) -> bool:
    try:
        from src.models import project_kind as pk
        return pk.true_story(project)
    except Exception:
        return False


def _real(project: Any, person: Any) -> Dict[str, str]:
    """F.9's fields for a real person (on the writer's sheet only)."""
    if person is None or not _true(project):
        return {"role": "", "say_as": "", "source": ""}
    try:
        from src.data import people_timeline as pt
        return pt.person(project, getattr(person, "id", ""))
    except Exception:
        return {"role": "", "say_as": "", "source": ""}


def off_the_record(project: Any, person: Any) -> bool:
    """The person's source (F.9 ▸ F.7) is off the record: nothing about
    them goes to a model, not even their name."""
    sid = _real(project, person).get("source") or ""
    if not sid:
        return False
    try:
        from src.data import sources_store
        s = sources_store.get(project, sid)
    except Exception:
        return False
    return bool(s) and s.get("on_record") is False


def _text(v: Any) -> str:
    if isinstance(v, (list, tuple)):
        return ", ".join(" ".join(str(x).split()) for x in v if str(x).strip())
    return " ".join(str(v or "").split())


def _first_sentence(text: str) -> str:
    t = _text(text)
    m = re.match(r"(.+?[.!?…])(\s|$)", t)
    return (m.group(1) if m else t)[:240]


def about(project: Any, person: Any) -> str:
    """A line about the person from their page (no notes, no secret)."""
    if person is None:
        return ""
    fields = PAGE_FIELDS + (() if _true(project) else FICTION_FIELDS)
    for f, _label in fields:
        line = _first_sentence(getattr(person, f, ""))
        if line:
            return line if line[-1] in ".!?…" else line + "."
    return ""


# ── The part: its script, its plan ────────────────────────────────────────

def _part(project: Any, scope: Optional[str]):
    from src.ai import media_package as mp
    return mp.part(project, scope)


def _labels(project: Any, text: str) -> List[str]:
    from src.data import script_marks as sm
    out: List[str] = []
    for m in sm.marks(project, (text or "").replace("\r\n", "\n")):
        if m.what == sm.SPEAKER and m.name.upper() not in out:
            out.append(m.name.upper())
    return out


def host_label(project: Any, text: str) -> str:
    """The host's label as the script has it ("HOST" when none)."""
    for label in _labels(project, text):
        if label in HOST_LABELS:
            return label
    return HOST


def label_of(project: Any, person: Any, text: str) -> str:
    """The person's speaker label in the script ("" when they don't speak)."""
    if person is None:
        return ""
    full = _text(person.name).upper()
    first = (full.split() or [""])[0]
    labels = _labels(project, text)
    return next((l for l in labels if l == full), "") or \
        next((l for l in labels if l == first), "")


def guests_in(project: Any, scope: Optional[str]) -> List[Any]:
    """The people who speak in the part and are not its host: the guests a
    new sheet starts with."""
    p = _part(project, scope)
    labels = _labels(project, p.text)
    out = []
    for c in people(project):
        label = label_of(project, c, p.text)
        if label and label not in NOT_GUESTS and c not in out:
            out.append(c)
    if not any(l in HOST_LABELS for l in labels) and out and labels:
        first = next((c for c in out if label_of(project, c, p.text) == labels[0]), None)
        if first is not None and len(out) > 1:
            out.remove(first)                 # no host label: the first voice hosts
    return out


def _chapters(p: Any) -> List[Any]:
    return [ch for _n, ch, _t in p.items if ch is not None]


def plan_points(project: Any, scope: Optional[str]) -> List[str]:
    """What the part's plan holds, in order: its scenes and story events,
    else the script's section headings (never its notes or to-dos)."""
    from src.ai import media_package as mp
    p = _part(project, scope)
    out: List[str] = []

    def add(x: Any) -> None:
        t = _text(x).strip(" .")
        if t and t.lower() not in (o.lower() for o in out):
            out.append(t)
    for ch in _chapters(p):
        plan = getattr(ch, "planning", None)
        for s in getattr(plan, "scene_list", None) or []:
            add(s)
        for e in getattr(plan, "events", None) or []:
            add(getattr(e, "title", "") or getattr(e, "description", ""))
    if not out:                           # no scenes or events planned: the sections
        for _n, _ch, text in p.items:
            for _s, head in mp.sections(project, text):
                add(head)
    return out[:8]


def plan_summary(project: Any, scope: Optional[str]) -> str:
    p = _part(project, scope)
    bits = [_text(getattr(getattr(ch, "planning", None), "description", ""))
            for ch in _chapters(p)]
    return " ".join(b if b.endswith((".", "!", "?")) else b + "." for b in bits if b)


def _hook_question(project: Any, scope: Optional[str]) -> str:
    from src.ai import media_package as mp
    try:
        res = mp._hook(_part(project, scope))
    except Exception:
        res = None
    quote = _text(getattr(getattr(res, "hook", None), "quote", "")) if res else ""
    return quote if quote.endswith("?") else ""


# ── Without a model ───────────────────────────────────────────────────────

def _what(project: Any) -> str:
    from src.models import project_kind as pk
    return pk.word(project, "chapter")


def guest_from_page(project: Any, scope: Optional[str], person: Any,
                    name: str = "") -> Guest:
    """One guest filled in from their page and the plan, [bracketed] where
    something is missing."""
    name = _text(getattr(person, "name", "") or name) or "[Guest]"
    real = _real(project, person)
    role = _text(real.get("role"))
    details = " · ".join(x for x in (role, f"say it: {_text(real['say_as'])}"
                                     if _text(real.get("say_as")) else "") if x)
    line = about(project, person)
    intro = f"My guest today is {name}" + (f", {role[0].lower() + role[1:]}" if role else "") \
        + "." + (f" {line}" if line else " [A line about who they are and why they are here.]")
    what = _what(project)
    qs: List[Question] = []
    if role:
        qs.append(Question(f"How did you come to be {role[0].lower() + role[1:]}?"))
    else:
        qs.append(Question(f"[How {name.split()[0]} came to this story.]"))
    hook = _hook_question(project, scope)
    if hook:
        qs.append(Question(hook))
    for point in plan_points(project, scope):
        qs.append(Question(f"Tell us about “{point}”."))
        if len(qs) >= 6:
            break
    if len(qs) < 3:
        qs.append(Question(f"[A question about what this {what} is about.]"))
    qs.append(Question(f"[Your closing question: what should people take from this {what}?]"))
    qs.append(Question("Where can people find you?"))
    qs[0].follow.append("[A follow-up, if the answer is short.]")
    return Guest(name, details, intro, qs,
                 ["[Anything not to ask or mention: topics they asked to leave out, legal "
                  "points.]"])


def template(project: Any, scope: Optional[str], names: Optional[Sequence[str]] = None) -> str:
    """A new sheet for the part: the given guests (or the people who speak
    in it and are not the host), each from their page and the plan."""
    if names is None:
        chosen = [(c, c.name) for c in guests_in(project, scope)]
    else:
        chosen = [(person_named(project, n), n) for n in names]
    sheet = Sheet()
    if not chosen:
        sheet.preamble = [f"[No guest chosen yet: choose them with Guests ▾ above, from "
                          f"Story ▸ {people_word(project)}.]"]
    for person, name in chosen:
        sheet.guests.append(guest_from_page(project, scope, person, name))
    return format_sheet(sheet)


def add_guest(text: str, project: Any, scope: Optional[str], person: Any) -> str:
    """The sheet with ``person`` added (filled in from their page)."""
    sheet = parse(text)
    if sheet.guest(person.name) is None:
        sheet.guests.append(guest_from_page(project, scope, person))
        sheet.preamble = [l for l in sheet.preamble if not is_placeholder(l)]
    return format_sheet(sheet)


def remove_guest(text: str, name: str) -> str:
    sheet = parse(text)
    sheet.guests = [g for g in sheet.guests if _key(g.name) != _key(name)]
    return format_sheet(sheet)


def notes(project: Any, scope: Optional[str]) -> str:
    """The status line's words for the sheet."""
    from src.ai import media_package as mp
    p = _part(project, scope)
    bits = []
    if p.whole:
        bits.append(f"For the whole {mp._w(project, 'manuscript')}: choose one "
                    f"{_what(project)} in the list for its own sheet")
    bits.append("only the guest's page and the plan go to a model; the Avoid list, their "
                "notes and sources stay on this computer")
    return "; ".join(bits)


# ── For the model: only what may be sent ──────────────────────────────────

def private_values(project: Any) -> List[str]:
    """Every private value the project holds that a sent line could carry:
    each person's notes and secret, a real person's F.9 fields (role, on
    the record, say it as), and every source's how to reach it and notes
    (and its name when off the record)."""
    out: List[str] = []
    for c in people(project):
        out += [_text(getattr(c, "notes", "")), _text(getattr(c, "secret", ""))]
        real = _real(project, c)
        out += [_text(real.get(k)) for k in ("role", "on_record", "say_as")]
    try:
        from src.data import sources_store
        for s in sources_store.sources(project):
            out += [_text(s.get("reach")), _text(s.get("notes"))]
            if s.get("on_record") is False:
                out.append(_text(s.get("name")))
    except Exception:
        pass
    return sorted({v for v in out if len(v) >= 3}, key=len, reverse=True)


def _carries(text: str, private: Sequence[str]) -> bool:
    low = (text or "").lower()
    return any(v.lower() in low for v in private)


def _without_names(text: str, names: Sequence[str]) -> str:
    for n in sorted(names, key=len, reverse=True):
        text = re.sub(rf"\b{re.escape(n)}\b", "the guest", text, flags=re.IGNORECASE)
    return text


def model_facts(project: Any, scope: Optional[str], text: str,
                generated: str = "") -> Dict[str, Any]:
    """What ``guest_questions`` may send: per guest the name and their page
    (whitelisted fields; never notes, secret, F.9's fields or a source) and
    the questions already written; the part's title, plan and headings.
    A line that carries a private value is left out; a guest whose source
    is off the record is "the guest", their name taken out of every line."""
    from src.ai import media_package as mp
    p = _part(project, scope)
    sheet = parse(text)
    private = private_values(project)
    hidden: List[str] = []
    guests = []
    made = made_questions(generated)
    for i, g in enumerate(sheet.guests):
        person = person_named(project, g.name)
        asked = [q.text for q in kept_questions(g, made[i] if i < len(made) else None)
                 if not _carries(q.text, private)]
        if person is not None and off_the_record(project, person):
            full = _text(person.name)
            hidden += [full] + [w for w in full.split() if len(w) > 2]
            guests.append({"name": "the guest", "page": [], "asked": asked})
            continue
        page = []
        if person is not None:
            fields = PAGE_FIELDS + (() if _true(project) else FICTION_FIELDS)
            for f, label in fields:
                v = _text(getattr(person, f, ""))
                if v and not _carries(v, private):
                    page.append((label, v[:600]))
        guests.append({"name": g.name, "page": page, "asked": asked})

    def clean(line: str) -> str:
        return "" if _carries(line, private) else _without_names(line, hidden)
    for g in guests:
        g["asked"] = [clean(q) for q in g["asked"] if clean(q)]
        g["page"] = [(k, clean(v)) for k, v in g["page"] if clean(v)]
    return {"title": clean(p.title), "show": clean(p.show), "number": p.number,
            "kind": p.kind, "what": mp._what(p),
            "summary": clean(plan_summary(project, scope)),
            "points": [clean(x) for x in plan_points(project, scope) if clean(x)],
            "guests": guests}


def made_questions(generated: str) -> List[set]:
    """Per guest, the questions the app or the model made (the stored
    entry's ``generated`` text): those not ticked give way to a new draft."""
    return [{_key(q.text) for q in g.questions} for g in parse(generated or "").guests]


def kept_questions(g: Guest, made: Optional[set] = None) -> List[Question]:
    """The guest's questions a new draft keeps: the writer's own (typed or
    changed) and every one ticked as asked; never a [bracketed] one."""
    made = made or set()
    return [q for q in g.questions if not is_placeholder(q.text)
            and (q.asked or _key(q.text) not in made)]


def with_questions(text: str, index: int, questions: Sequence[Question],
                   made: Optional[set] = None) -> str:
    """The sheet with the model's questions for guest ``index``: the
    questions kept (``kept_questions``) first, as they were; the app's or
    an earlier draft's give way (the package keeps them in Earlier
    versions). The introduction, the Avoid list and every other line are
    kept."""
    sheet = parse(text)
    if not 0 <= index < len(sheet.guests):
        return format_sheet(sheet)
    g = sheet.guests[index]
    mine = kept_questions(g, made)
    have = {_key(q.text) for q in mine}
    g.questions = mine + [q for q in questions if _key(q.text) not in have]
    return format_sheet(sheet)


# ── Into the script ───────────────────────────────────────────────────────

def script_lines(project: Any, text: str, script: str) -> str:
    """Every guest's questions in order as the host's lines (``HOST: …``),
    each follow-up as a note to the host; [bracketed] ones left out."""
    host = host_label(project, script)
    out: List[str] = []
    for g in parse(text).guests:
        for q in g.questions:
            if is_placeholder(q.text) or not q.text.strip():
                continue
            out.append(f"{host}: {q.text}")
            for f in q.follow:
                if f.strip() and not is_placeholder(f):
                    out.append(f"[NOTE: Follow-up: {f}]")
    return "\n\n".join(out)
