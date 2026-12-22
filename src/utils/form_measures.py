"""Each form's measures (piece Z.6; articles_and_papers.md, *A form for each
part*, its fourth thing).

A form can be counted with no model: a news story's first paragraph runs 62
words; its first quotation has no name beside it; an op-ed's outline has
nothing under "The other side". :func:`measures` counts those for a part
with a form; :func:`lines` gives them as the lines the Critique's Lede &
Kicker report adds under its two parts (``hook_report.add_form``).

For every form: the length against ``part_forms.target_for`` and the
outline's cards that are empty (or not there), by title. Then, by form:

* News story, Explainer: words in the first paragraph (a note over
  :data:`LEDE_MOST`); paragraphs before the first quotation; whether the
  first quotation says who said it (``quote_finder``); "I", "me", "my",
  "we", "our" outside quotations (a note when there are any);
* Feature: words in the first paragraph; subheads;
* Op-ed, Column, Essay: whether "The position" (or "The claim") card has
  text; whether "The other side, and your answer" (or "The objection…")
  has text; nothing on the first person;
* the paper's sections: the first two only, until Z.16.

A measure is a sentence in a report, never a flag: nothing is underlined
and nothing is added to the scorecard's figures. Words come from the form's
table and the kind's words. No Qt, no model.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

from src.data import part_forms as pf

#: A lede over this many words gets a note (Z.6; a newsroom may set its own:
#: question Z.6 in the checklist).
LEDE_MOST = 40

REPORTED = ("news", "explainer")
ARGUED = ("op_ed", "column", "essay")
FIRST_PERSON = re.compile(r"\b(?:I|me|my|we|our)\b", re.IGNORECASE)
_I_ALONE = re.compile(r"\bI\b")
_SUBHEAD = re.compile(r"^\s{0,3}#{1,6}\s+\S", re.M)
_CARD = re.compile(r"^##\s*\[[ xX]?\]\s*(.+)$", re.M)


@dataclass
class Measure:
    label: str
    value: str
    note: str = ""


# ── Reading the text and the cards ─────────────────────────────────────

def paragraphs(text: str) -> List[str]:
    """The text's paragraphs, headings left out."""
    out = []
    for p in re.split(r"\n\s*\n", text or ""):
        p = p.strip()
        if p and not re.match(r"^#{1,6}\s", p):
            out.append(p)
    return out


def _outside_quotes(text: str) -> str:
    from src.utils import quote_finder as qf
    out = list(text or "")
    try:
        for q in qf.find(text or ""):
            for s, e in (q.pieces or [(q.start, q.end)]):
                for i in range(max(0, s), min(len(out), e)):
                    out[i] = " "
    except Exception:                                       # noqa: BLE001
        pass
    flat = "".join(out)
    return re.sub(r"[“\"][^”\"\n]*[”\"]", " ", flat)        # any marks the finder left


def first_person(text: str) -> int:
    """"I", "me", "my", "we", "our" outside quotations."""
    plain = _outside_quotes(text)
    n = 0
    for m in FIRST_PERSON.finditer(plain):
        w = m.group(0)
        if w.lower() == "i" and w != "I":
            continue                                        # "i" in a lower-case slip is not I
        n += 1
    return n


def cards(chapter: Any) -> Dict[str, str]:
    """The part's outline cards: their bare titles (``part_forms.bare_key``)
    and their text, from the saved outline and the events (a card with no
    text in one and text in the other counts as having text)."""
    out: Dict[str, str] = {}
    planning = getattr(chapter, "planning", None)
    if planning is None:
        return out
    for ev in getattr(planning, "events", None) or []:
        key = pf.bare_key(getattr(ev, "text", "") or "")
        if key:
            body = (getattr(ev, "description", "") or "").strip()
            out[key] = out.get(key) or body
    outline = getattr(planning, "outline", "") or ""
    marks = list(_CARD.finditer(outline))
    for i, m in enumerate(marks):
        end = marks[i + 1].start() if i + 1 < len(marks) else len(outline)
        key = pf.bare_key(m.group(1))
        body = outline[m.end():end].strip()
        if key:
            out[key] = out.get(key) or body
    return out


def _card_has_text(form: Any, have: Dict[str, str], *titles: str) -> Optional[bool]:
    """Whether the first of ``titles`` that the form's outline names has
    text (a card the writer has not made has none); None when the form
    names none of them."""
    named = {pf.bare_key(t) for t, _what in form.outline}
    for t in titles:
        key = pf.bare_key(t)
        if key in named:
            return bool((have.get(key) or "").strip())
    return None


# ── The measures ───────────────────────────────────────────────────────

def _first_quote(text: str):
    from src.utils import quote_finder as qf
    try:
        found = qf.find(text or "")
    except Exception:                                       # noqa: BLE001
        return None
    return found[0] if found else None


def measures(project: Any, chapter: Any, text: str) -> List[Measure]:
    """The part's form's measures ([] for a part with no form, so a Novel,
    a Video series and a Podcast never have any)."""
    form = pf.form_of(project, chapter) if project is not None and chapter is not None \
        else None
    if form is None:
        return []
    out: List[Measure] = []
    words = len((text or "").split())
    target = pf.target_for(project, chapter)
    if target:
        low, high = target
        from src.data import runtime
        where = runtime.beside(project, words, target)
        out.append(Measure("Length", f"{words:,} words, against {low:,} to {high:,} for "
                           f"{_whose(project, chapter, form)}", where if where and
                           "within" not in where else ""))
    else:
        out.append(Measure("Length", f"{words:,} words"))
    have = cards(chapter)
    empty = [t for t, _what in form.outline
             if not (have.get(pf.bare_key(t)) or "").strip()]
    out.append(Measure("Outline cards left empty",
                       ", ".join(empty) if empty else "none",
                       "" if not empty else
                       f"{len(empty)} of the {form.label}'s {len(form.outline)} cards "
                       "have nothing in them yet."))
    paras = paragraphs(text)
    if form.key in REPORTED or form.key == "feature":
        n = len(paras[0].split()) if paras else 0
        out.append(Measure("Words in the first paragraph", str(n),
                           f"Over {LEDE_MOST}: a {form.label.lower()}'s first paragraph is "
                           "usually one short sentence or two."
                           if form.key in REPORTED and n > LEDE_MOST else ""))
    if form.key in REPORTED:
        q = _first_quote(text)
        if q is None:
            out.append(Measure("The first quotation", "none yet"))
        else:
            before = sum(1 for p in paras if text.find(p) >= 0 and
                         text.find(p) + len(p) <= q.start)
            out.append(Measure("Paragraphs before the first quotation", str(before)))
            out.append(Measure("The first quotation says who said it",
                               f"yes ({q.speaker})" if q.speaker else "no",
                               "" if q.speaker else
                               f"“{q.words[:60]}” has no name beside it."))
        n = first_person(text)
        out.append(Measure("“I”, “me”, “my”, “we”, “our” outside quotations", str(n),
                           f"A {form.label.lower()} is not told in the first person."
                           if n else ""))
    if form.key == "feature":
        out.append(Measure("Subheads", str(len(_SUBHEAD.findall(text or "")))))
    if form.key in ARGUED:
        pos = _card_has_text(form, have, "The position", "The claim")
        other = _card_has_text(form, have, "The other side, and your answer",
                               "The objection, and your answer")
        if pos is not None:
            out.append(Measure("The position card has text", "yes" if pos else "no",
                               "" if pos else "Say what you argue in one or two sentences."))
        if other is not None:
            out.append(Measure("The other side card has text", "yes" if other else "no",
                               "" if other else
                               "An argued piece answers the strongest case against it."))
    return out


def _whose(project: Any, chapter: Any, form: Any) -> str:
    """"a News story" or "this article's own length"."""
    try:
        if pf.own_target(project, chapter):
            from src.models import project_kind as pk
            return f"this {pk.word(project, 'chapter')}'s own length"
    except Exception:                                       # noqa: BLE001
        pass
    return f"{'an' if form.label[:1].lower() in 'aeiou' else 'a'} {form.label}"   # Z.16: an Introduction


def heading(project: Any, chapter: Any) -> str:
    """"The form: News story" ("" with no form)."""
    form = pf.form_of(project, chapter) if chapter is not None else None
    return f"The form: {form.label}" if form is not None else ""


def lines(project: Any, chapter: Any, text: str) -> List[str]:
    """The report's lines: a heading and one line a measure, its note after
    it ([] with no form)."""
    found = measures(project, chapter, text)
    if not found:
        return []
    out = [f"### {heading(project, chapter)}"]
    for m in found:
        out.append(f"- {m.label}: {m.value}." + (f" {m.note}" if m.note else ""))
    return out
