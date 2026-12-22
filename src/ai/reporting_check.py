"""A draft checked against the reporting (piece Z.5; articles_and_papers.md,
*Never made up*).

Z.4 built the check (``src/utils/not_in_reporting.py``): every figure,
date, name and quotation in a text that is not in the part's outline cards.
This module puts it on every draft of a part that has a form in a true
story, and holds the one sentence the drafter is told:

* :func:`applies`: a true story's part with a form (Journalism, an
  Editorial series). A Novel, a part with no form, and every other kind:
  False, so nothing they show or send changes.
* :func:`line`: :data:`SENTENCE` when the part applies and the mend
  ``"reporting"`` is on (``prompt_mends``); else "". It follows the form's
  own line in the beat's system prompt (``prompt_mends.beat_system``).
* :func:`source`: the reporting as the draft starts: the cards and the
  part's own text **before** anything is drafted, so a fact a model made up
  in one beat never becomes reporting for the next.
* :func:`found`: what the check lists for a draft; :func:`section`: those
  rows as the chat says them, under :data:`HEADING`, with the line that the
  app does not say whether anything is true.

The check runs for every model, with the mend on or off, and no setting
turns it off. It is not a model's opinion. No Qt, no model; nothing here
reads the sources file.
"""

from __future__ import annotations

from typing import Any, List, Optional, Sequence

from src.utils import not_in_reporting as nir

HEADING = nir.HEADING
NOT_TRUE = nir.NOT_TRUE

#: The one sentence the drafter is told (thirty words at most; Z.5 step 1).
SENTENCE = ("Use only the facts, names, figures and quotations in the material; where one is "
            "missing write TK; copy a quotation word for word.")

#: What each kind of row is called on screen.
WHAT = {nir.FIGURE: "a figure", nir.DATE: "a date", nir.NAME: "a name", nir.QUOTE: "a quotation"}


def applies(project: Any, chapter: Any) -> bool:
    """The part is a true story's and has a form: its drafts are checked."""
    if project is None or chapter is None:
        return False
    try:
        from src.data import part_forms
        from src.models import project_kind as pk
        if part_forms.form_of(project, chapter) is None:
            return False
        return part_forms.kind_of_part(project, chapter) in pk.ALWAYS_TRUE \
            or pk.true_story(project)
    except Exception:                                       # noqa: BLE001
        return False


def line(project: Any, chapter: Any, where: Optional[str] = None) -> str:
    """The sentence for the beat's system prompt ("" when it does not apply,
    or the mend ``reporting`` is off, for a model ``where`` it is drafting:
    ``prompt_mends.beat_on``). The check on every draft runs whatever this
    gives."""
    from src.ai import prompt_mends as pm
    if not pm.beat_on("reporting", where) or not applies(project, chapter):
        return ""
    return SENTENCE


def source(project: Any, chapter: Any, text: Optional[str] = None) -> Optional[str]:
    """The reporting a draft of ``chapter`` is checked against, read now
    (before the draft); None when the part's drafts are not checked."""
    if not applies(project, chapter):
        return None
    try:
        return nir.reporting(project, chapter, text)
    except Exception as e:                                  # noqa: BLE001
        print(f"[reporting check] {e}")
        return None


def found(draft: str, report: Optional[str]) -> List[nir.Missing]:
    """The draft's items that are not in ``report``, each once (by kind and
    words), in the order they come. [] when ``report`` is None."""
    if report is None or not (draft or "").strip():
        return []
    out: List[nir.Missing] = []
    seen = set()
    try:
        rows = nir.missing(draft, report)
    except Exception as e:                                  # noqa: BLE001
        print(f"[reporting check] {e}")
        return []
    for m in rows:
        key = (m.item.kind, " ".join(m.item.words.lower().split()))
        if key in seen:
            continue
        seen.add(key)
        out.append(m)
    return out


def row(m: nir.Missing) -> tuple:
    """(the words, what it is, the card's words for a changed quotation)."""
    if m.item.kind == "citation":                       # Z.15: a paper's citation
        note = getattr(m, "note", "")
        return m.item.words, "a citation" + (f", {note}" if note else ""), ""
    what = WHAT.get(m.item.kind, m.item.kind)
    if m.item.kind == nir.QUOTE and m.how == nir.CHANGED:
        what = "a quotation, changed"
    return m.item.words, what, m.theirs if m.how == nir.CHANGED else ""


def groups(rows: Sequence[nir.Missing]) -> list:
    """Z.15: [(heading, rows, the line under them)]: a paper's citations
    under Not in your references and its other rows under Not in your notes;
    every other kind's rows under Not in your reporting, as before."""
    from src.ai import references_check as rf
    cited = [m for m in rows if isinstance(m, rf.Cited)]
    noted = [m for m in rows if isinstance(m, rf.Noted)]
    rest = [m for m in rows if not isinstance(m, (rf.Cited, rf.Noted))]
    out = []
    if cited:
        out.append((rf.HEADING, cited, rf.NOT_TRUE))
    if noted:
        out.append((rf.NOTES_HEADING, noted, NOT_TRUE))
    if rest:
        out.append((HEADING, rest, NOT_TRUE))
    return out


def section(rows: Sequence[nir.Missing], most: int = 12) -> str:
    """The rows as the chat says them ("" when there are none)."""
    if not rows:
        return ""
    parts = groups(rows)
    if len(parts) != 1 or parts[0][0] != HEADING:       # Z.15: a paper's two sections
        return "\n".join(_section(h, r, under, most) for h, r, under in parts)
    return _section(HEADING, rows, NOT_TRUE, most)


def _section(heading: str, rows: Sequence[nir.Missing], under: str, most: int) -> str:
    lines = [f"{heading}:"]
    for m in list(rows)[:most]:
        words, what, theirs = row(m)
        lines.append(f"- “{words}” ({what})")
        if theirs:
            lines.append(f"  Your cards: “{theirs}”")
    if len(rows) > most:
        lines.append(f"- and {len(rows) - most} more.")
    lines.append(under)
    return "\n".join(lines)
