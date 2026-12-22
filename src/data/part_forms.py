"""The form a part takes (piece Z.1; articles_and_papers.md).

A part has a kind (an article, an episode). Phase Z adds one thing under
the kind: the **form** the part takes. Journalism's parts can be a News
story, a Feature, an Explainer or an Op-ed; an Editorial series' a
Column, an Essay or an Op-ed; Academic writing's (the kind arrives in
Z.11) a paper's sections. A Novel, a Video series and a Podcast have no
forms, and nothing changes for them.

``FORMS`` is the one table. Each form gives its outline (the cards it is
made of, each with one sentence saying what goes in it), its usual
length in words, its line for a model (Z.3), whether it argues and
whether it allows the first person. Every later piece reads them from
here; no screen types a form's words.

**Stored** only when the writer chooses a form or sets a part's own
length, in ``<project>.kind.json`` (``project_kind.kind_path``, the file
``runtime`` keeps), through ``runtime._update`` (a safe write, never over
a newer app's file, never creating the file to store nothing)::

    {"format_version": 1,
     "forms": {"<chapter id>": "op_ed"},
     "part_targets": {"<chapter id>": [650, 800]}}

* Taking the last one away removes the key, so the file is what it was.
* A part deleted keeps its entry (an undone delete loses nothing); an
  entry for a part that is not there is ignored.
* A stored key this version does not know, or a form the part's kind
  does not offer, is kept in the file and read as no form.
* A part is found by its id in any manuscript, so its form follows it
  when it moves to another subproject or the subproject is renamed.

A part with no form is exactly as it was: ``target_for`` then answers
what ``runtime.target`` answers. A Novel reads no file here. No Qt.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

from src.data import runtime
from src.models import project_kind as pk

FORMS_KEY, TARGETS_KEY = "forms", "part_targets"
ACADEMIC = "academic"            # the kind Z.11 adds; named here so its forms are in the table


@dataclass(frozen=True)
class Form:
    key: str
    label: str
    about: str                               # one line
    kinds: Tuple[str, ...]                   # which kinds offer it
    words: Tuple[int, int]                   # usual length (low, high)
    outline: Tuple[Tuple[str, str], ...]     # (card title, what goes here)
    form_line: str                           # for a model, 30 words at most (Z.3)
    argues: bool = False
    first_person: bool = False


def _f(key, label, about, kinds, words, outline, line, argues=False, first=False) -> Form:
    return Form(key, label, about, tuple(kinds), tuple(words), tuple(outline), line,
                argues, first)


_J, _E, _A = "journalism", "editorial_series", ACADEMIC

FORMS: Dict[str, Form] = {f.key: f for f in (
    _f("news", "News story", "a report of what happened, most important first",
       (_J,), (400, 800),
       (("Lede", "What happened, to whom, when and where, in one sentence."),
        ("Nut graf", "Why it matters, and why now."),
        ("The key quote", "The quotation that carries the story, with who said it."),
        ("The details", "The facts in order of importance, each with where it comes from."),
        ("Background", "What a reader needs to know from before."),
        ("Kicker", "A last fact, quote or detail that closes the story.")),
       "Write it as a news story: the most important fact first, short plain paragraphs, "
       "every fact attributed, no opinion and no first person."),
    _f("feature", "Feature", "a longer story told through people and scenes",
       (_J,), (1200, 3000),
       (("Opening scene", "A person, a place or a moment that draws the reader in."),
        ("Nut graf", "What the story is about, and why it matters now."),
        ("First section", "The first part of the story, with its people and facts."),
        ("Second section", "The next part, building on the first."),
        ("Third section", "The last part before the turn."),
        ("The turn", "What changes, or what the reader comes to see."),
        ("Kicker", "An ending that returns to the opening or leaves a picture.")),
       "Write it as a feature: open on a scene or a person, then the story's point; "
       "every fact and quote attributed."),
    _f("explainer", "Explainer", "a plain answer to one question a reader has",
       (_J,), (600, 1200),
       (("The question", "The question the piece answers, as a reader would ask it."),
        ("The short answer", "The answer in two or three sentences."),
        ("What is known", "The facts, each with where it comes from."),
        ("What is not known", "What is still unclear or disputed, and why."),
        ("What happens next", "What to watch for, and when.")),
       "Write it as an explainer: answer the question plainly first, then what is known and "
       "not known, every fact attributed, no first person."),
    _f("op_ed", "Op-ed", "an opinion piece that argues one position in the writer's own voice",
       (_J, _E), (650, 800),
       (("The hook", "A fact, an event or a moment that makes the argument timely."),
        ("The position", "What you argue, in one or two sentences."),
        ("First reason and evidence", "Your strongest reason, with its evidence and source."),
        ("Second reason and evidence", "A second reason, with its evidence and source."),
        ("Third reason and evidence", "A third reason, with its evidence and source."),
        ("The other side, and your answer", "The best case against you, and why it does not hold."),
        ("The close", "What should happen now, or what the reader should take away.")),
       "Write it as an op-ed: argue one position in the first person, each reason backed by "
       "sourced evidence, and answer the strongest objection.",
       argues=True, first=True),
    _f("column", "Column", "a regular piece in the writer's own voice",
       (_E,), (600, 900),
       (("The hook", "What prompted this column: an event, a scene or a question."),
        ("The position", "What you think, in one or two sentences."),
        ("The case", "Why you think it, with what it rests on."),
        ("The other side, and your answer", "The best case against you, and your answer."),
        ("The close", "A last thought, a turn or a call to the reader.")),
       "Write it as a column: the writer's own voice, in the first person, one clear point "
       "made with its reasons; facts sourced.",
       argues=True, first=True),
    _f("essay", "Essay", "an argued piece that works through one question",
       (_E, _A), (1000, 3000),
       (("The question", "The question the essay takes on."),
        ("The claim", "Your answer to it, in one or two sentences."),
        ("First argument", "The first step of the argument, with its evidence."),
        ("Second argument", "The second step, with its evidence."),
        ("Third argument", "The third step, with its evidence."),
        ("The objection, and your answer", "The strongest objection, and your answer to it."),
        ("Conclusion", "What the argument shows, and what follows from it.")),
       "Write it as an essay: state the claim, argue it step by step with evidence, answer the "
       "strongest objection, and conclude.",
       argues=True, first=True),
    _f("introduction", "Introduction", "a paper's opening: the question and what the paper adds",
       (_A,), (500, 1000),
       (("The setting", "The field and the problem, in general terms."),
        ("What is not known", "The gap in what earlier work has found."),
        ("The question", "The question or aim of this paper."),
        ("What this paper adds", "What the paper does that earlier work did not."),
        ("How the paper goes", "The sections that follow, in a sentence or two.")),
       "Write it as a paper's introduction: the problem, what is not yet known, the question, "
       "and what this paper adds; cite only the references given."),
    _f("literature", "Literature review", "what earlier work has found, and where it leaves a gap",
       (_A,), (1000, 3000),
       (("The field", "The body of work this paper stands on."),
        ("What agrees", "Where earlier studies agree, with their references."),
        ("What conflicts", "Where they disagree or fall short, with their references."),
        ("The gap", "What is still not known, which this paper takes up.")),
       "Write it as a literature review: group earlier work by what it found, where it agrees "
       "and conflicts, and the gap; cite only the references given."),
    _f("methods", "Methods", "how the study was done, so it could be repeated",
       (_A,), (500, 1500),
       (("The design", "The kind of study, and why it suits the question."),
        ("Who or what was studied", "The sample, the material or the cases, and how they were chosen."),
        ("What was done", "The steps taken, in order."),
        ("How it was analysed", "How the results were worked out.")),
       "Write it as a methods section: what was done, to what, and how it was analysed, plainly "
       "and in order, in the past tense."),
    _f("results", "Results", "what was found, without interpreting it",
       (_A,), (500, 2000),
       (("First finding", "The finding that answers the first question."),
        ("Further findings", "Each further finding, in the order of the questions."),
        ("What was not found", "What was looked for and not found.")),
       "Write it as a results section: each finding plainly, in the order of the questions, "
       "with its figures; no interpretation."),
    _f("discussion", "Discussion", "what the results mean, and their limits",
       (_A,), (800, 2000),
       (("What the results mean", "The answer the results give to the question."),
        ("Against earlier work", "How they fit with, or differ from, earlier studies."),
        ("Limits", "What the study could not show, and why."),
        ("What follows", "What should be done or studied next.")),
       "Write it as a discussion: what the results mean, how they compare with earlier work, "
       "their limits and what follows; cite only the references given."),
    _f("conclusion", "Conclusion", "the paper's answer, briefly",
       (_A,), (200, 500),
       (("The answer", "The paper's answer to its question."),
        ("Why it matters", "What the answer changes."),
        ("What next", "What remains to be done.")),
       "Write it as a conclusion: the paper's answer, why it matters and what remains, briefly, "
       "with nothing new."),
)}


@dataclass(frozen=True)
class StartingSet:
    key: str
    label: str
    about: str
    forms: Tuple[str, ...]


#: A paper's starting sets (Academic writing). Z.11b draws the chooser.
SETS: Dict[str, StartingSet] = {s.key: s for s in (
    StartingSet("research_paper", "Research paper",
                "A study's sections: introduction, methods, results and discussion.",
                ("introduction", "methods", "results", "discussion")),
    StartingSet("literature_review", "Literature review",
                "A review of earlier work: introduction, the review, discussion and conclusion.",
                ("introduction", "literature", "discussion", "conclusion")),
    StartingSet("essay", "Essay", "One argued essay.", ("essay",)),
)}


# ── Reading ────────────────────────────────────────────────────────────

def forms_for(kind: str) -> Tuple[Form, ...]:
    """The forms ``kind`` offers, in the table's order; none for a kind
    ``project_kind.KINDS`` does not know (so "academic" answers only once
    Z.11 adds it), and none for a Novel, a Video series or a Podcast."""
    if kind not in pk.KINDS:
        return ()
    return tuple(f for f in FORMS.values() if kind in f.kinds)


def offers(project: Any) -> bool:
    """The open manuscript's kind has forms to choose from."""
    return project is not None and bool(forms_for(pk.kind_of(project)))


def _id(chapter: Any) -> str:
    if isinstance(chapter, str):
        return chapter
    return str(getattr(chapter, "id", "") or "")


def _find(project: Any, chapter_id: str) -> Tuple[bool, Any]:
    """(whether the part is there, the manuscript holding it: ``None`` for
    the main one). A project that cannot be searched (a stand-in) answers
    "there", in the open manuscript."""
    here = pk.open_manuscript(project)
    find = getattr(project, "find_chapter_with_scope", None)
    if find is None or not chapter_id:
        return True, here
    try:
        scope, ch = find(chapter_id)
    except Exception:
        return True, here
    return (False, here) if ch is None else (True, scope)


def _scope(project: Any, chapter_id: str) -> Any:
    """The manuscript holding the part; the open one when it is not found."""
    return _find(project, chapter_id)[1]


def kind_of_part(project: Any, chapter: Any) -> str:
    """The kind of the manuscript the part is in."""
    return pk.kind_of(project, _scope(project, _id(chapter)))


def _part(project: Any, key: str) -> Dict[str, Any]:
    if project is None:
        return {}
    d = runtime.load(project).get(key)
    return d if isinstance(d, dict) else {}


def stored_forms(project: Any) -> Dict[str, Any]:
    """The ``forms`` entry as stored (keys and values as they are)."""
    return _part(project, FORMS_KEY)


def stored_targets(project: Any) -> Dict[str, Any]:
    return _part(project, TARGETS_KEY)


def form_of(project: Any, chapter: Any) -> Optional[Form]:
    """The part's form; None when none is stored, when the stored key is
    not in the table, or when the part's kind does not offer it (the
    stored key is kept in the file all the same)."""
    cid = _id(chapter)
    if project is None or not cid:
        return None
    there, scope = _find(project, cid)
    if not there:
        return None                     # an entry for a part that is gone is ignored
    kind = pk.kind_of(project, scope)
    if not forms_for(kind):
        return None                     # a Novel, a Video series, a Podcast: no file read
    key = stored_forms(project).get(cid)
    form = FORMS.get(key) if isinstance(key, str) else None
    if form is None or kind not in form.kinds:
        return None
    return form


def form_in(project: Any, scope: Optional[str], chapter_id: str) -> Optional[Form]:
    """``form_of`` for a part whose manuscript is known (a row of the list):
    no search for the part, and no file read for a kind with no forms."""
    if project is None or not chapter_id:
        return None
    kind = pk.kind_of(project, scope or None)
    if not forms_for(kind):
        return None
    key = stored_forms(project).get(str(chapter_id))
    form = FORMS.get(key) if isinstance(key, str) else None
    return form if form is not None and kind in form.kinds else None


def _pair(v: Any) -> Optional[runtime.Target]:
    if not isinstance(v, (list, tuple)) or len(v) != 2:
        return None
    low, high = runtime._clean(v[0]), runtime._clean(v[1])
    if low is None and high is None:
        return None
    if low is not None and high is not None and low > high:
        low, high = high, low
    return low, high


def own_target(project: Any, chapter: Any) -> Optional[runtime.Target]:
    """The writer's own length for the part, or None."""
    cid = _id(chapter)
    if project is None or not cid:
        return None
    with pk.as_manuscript(project, _scope(project, cid)):
        if not runtime.applies(project):
            return None
    return _pair(stored_targets(project).get(cid))


def target_for(project: Any, chapter: Any) -> Optional[runtime.Target]:
    """The part's length: the writer's own for it, else its form's usual
    length, else the one target for every part (``runtime.target``), as
    before. None for a Novel, as ``runtime.target`` answers."""
    if project is None:
        return None
    cid = _id(chapter)
    with pk.as_manuscript(project, _scope(project, cid)):
        if not runtime.applies(project):
            return None
        own = own_target(project, cid) if cid else None
        if own is not None:
            return own
        form = form_of(project, cid) if cid else None
        if form is not None and runtime.unit(project) == runtime.WORDS:
            return form.words
        return runtime.target(project, runtime.CHAPTER)


def fingerprint(project: Any) -> str:
    """What results that depend on a part's form or length add to their
    keys: "" when nothing is stored (and always for a Novel), so cached
    results keep their keys until the writer uses a form."""
    if project is None or not runtime.applies(project):
        return ""
    forms, targets = stored_forms(project), stored_targets(project)
    if not forms and not targets:
        return ""
    raw = json.dumps({"f": forms, "t": targets}, sort_keys=True, default=str)
    return "|forms=" + hashlib.sha1(raw.encode("utf-8")).hexdigest()[:12]


def says(project: Any, chapter: Any) -> str:
    """Z.3: the one sentence every reader of the part is told after the
    kind's line: "This article is an op-ed: an opinion piece that argues
    one position in the writer's own voice." In the part's kind's words
    (and the writer's renamed ones); "" for a part with no form."""
    form = form_of(project, chapter)
    if form is None:
        return ""
    name = form.label[:1].lower() + form.label[1:]
    a = "an" if name[:1] in "aeiou" else "a"
    with pk.as_manuscript(project, _scope(project, _id(chapter))):
        word = pk.word(project, "chapter")
    return f"This {word} is {a} {name}: {form.about}."


def open_part(window: Any) -> Any:
    """The part open in Write (the chat's call line), or None."""
    me = getattr(window, "manuscript_editor", None)
    ce = getattr(me, "current_chapter_editor", None) if me is not None else None
    return getattr(ce, "chapter", None) if ce is not None else None


# ── Writing ────────────────────────────────────────────────────────────

def _set_entry(project: Any, key: str, cid: str, value: Any) -> bool:
    """Store ``value`` for ``cid`` under ``key`` (None removes it, and the
    key goes with its last entry), under the kind file's own lock and its
    newer-version rule."""

    def change(data):
        part = data.get(key)
        part = dict(part) if isinstance(part, dict) else {}
        if value is None:
            part.pop(cid, None)
        else:
            part[cid] = value
        if part:
            data[key] = part
        else:
            data.pop(key, None)
    with runtime._lock:
        return runtime._update(project, change)


def set_form(project: Any, chapter_id: Any, key: Optional[str]) -> bool:
    """Store the part's form (``None`` takes it away). Refused for a key
    not in the table, or one the part's kind does not offer. True when the
    file was written."""
    cid = _id(chapter_id)
    if project is None or not cid:
        return False
    there, scope = _find(project, cid)
    if not there:
        return False
    if key is not None:
        form = FORMS.get(key)
        if form is None or pk.kind_of(project, scope) not in form.kinds:
            return False
    return _set_entry(project, FORMS_KEY, cid, key)


def set_forms(project: Any, chapter_ids: Any, key: Optional[str]) -> bool:
    """``set_form`` for several parts, with one write. Parts not in the
    project, or whose kind does not offer ``key``, are left as they are.
    True when the file was written."""
    if project is None:
        return False
    form = FORMS.get(key) if key is not None else None
    if key is not None and form is None:
        return False
    ids = []
    for c in chapter_ids or ():
        cid = _id(c)
        there, scope = _find(project, cid) if cid else (False, None)
        if not there:
            continue
        if form is not None and pk.kind_of(project, scope) not in form.kinds:
            continue
        ids.append(cid)
    if not ids:
        return False

    def change(data):
        part = data.get(FORMS_KEY)
        part = dict(part) if isinstance(part, dict) else {}
        for cid in ids:
            if key is None:
                part.pop(cid, None)
            else:
                part[cid] = key
        if part:
            data[FORMS_KEY] = part
        else:
            data.pop(FORMS_KEY, None)
    with runtime._lock:
        return runtime._update(project, change)


_BEAT = re.compile(r"^\s*beat\s+\d+\s*[:\-—]?\s*", re.IGNORECASE)


def bare_key(title: str) -> str:
    """A card's title as the Planner matches it: no "Beat N:", any case
    (``planner_outline.norm_title`` without the arc stage, which an
    outline's title never has)."""
    return _BEAT.sub("", (title or "").strip(), count=1).strip().lower()


def missing_cards(form: Form, titles: Any) -> List[Tuple[str, str]]:
    """The form's outline cards whose titles are not among ``titles``
    (compared as the Planner compares a beat with an event: no "Beat N:",
    any case), in the outline's order."""
    have = {bare_key(t) for t in titles or ()}
    return [(t, what) for t, what in form.outline if bare_key(t) not in have]


def hint_for(form: Form, title: str) -> str:
    """"What goes here" for a card whose title is one of the form's ("")."""
    key = bare_key(title)
    return next((what for t, what in form.outline if bare_key(t) == key), "")


def set_part_target(project: Any, chapter_id: Any, low: Optional[int],
                    high: Optional[int]) -> bool:
    """Store the part's own length in the unit of its kind (both ends
    empty takes it away). True when the file was written."""
    cid = _id(chapter_id)
    if project is None or not cid:
        return False
    low, high = runtime._clean(low), runtime._clean(high)
    if low is not None and high is not None and low > high:
        low, high = high, low
    there, scope = _find(project, cid)
    if not there:
        return False
    with pk.as_manuscript(project, scope):
        if not runtime.applies(project):
            return False
    value = None if low is None and high is None else [low, high]
    return _set_entry(project, TARGETS_KEY, cid, value)


# ── The safety check ───────────────────────────────────────────────────

def check(data: Dict[str, Any]) -> Tuple[str, List[str]]:
    """(a line of counts, problems) for the two keys of a kind file as
    stored: each id a string, each form a string, each length two whole
    numbers (or empty ends). Only counts are said, never a part's id."""
    problems: List[str] = []
    forms = data.get(FORMS_KEY)
    targets = data.get(TARGETS_KEY)
    if forms is None and targets is None:
        return "", problems
    nf = nt = 0
    if forms is not None:
        if not isinstance(forms, dict):
            problems.append("kind.json: forms is not a table of parts")
        else:
            nf = len(forms)
            bad = [v for v in forms.values() if not isinstance(v, str)]
            if bad:
                problems.append(f"kind.json: {len(bad)} part form(s) not a word")
    if targets is not None:
        if not isinstance(targets, dict):
            problems.append("kind.json: part_targets is not a table of parts")
        else:
            nt = len(targets)
            bad = 0
            for v in targets.values():
                ok = isinstance(v, list) and len(v) == 2 and all(
                    x is None or (isinstance(x, int) and not isinstance(x, bool)) for x in v)
                bad += 0 if ok else 1
            if bad:
                problems.append(f"kind.json: {bad} part length(s) not two whole numbers")
    unknown = sum(1 for v in forms.values() if isinstance(v, str) and v not in FORMS) \
        if isinstance(forms, dict) else 0
    line = f"part forms: {nf} set, {nt} own length(s)"
    if unknown:
        line += f"; {unknown} kept unread (a form from a newer app)"
    return line, problems
