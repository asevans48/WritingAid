"""**A reader who disagrees**, on screen (piece Z.7).

* :func:`add_entry`: the entry in Tests ▾ ▸ 👁 Reader ▾ (``tests_tab``'s call
  line), after Setups and payoffs; :func:`sync` shows it only for a part
  whose form argues (Op-ed, Column, Essay), never for a Novel, a News story
  or a part with no form.
* :func:`lines`: the reading's card in the Tests results, where every
  reader's reading is shown, headed with the model's name by the card's own
  heading: each objection, then Answered, Partly answered or Not answered,
  then the piece's sentence with **Go to**, and the writer's Right · Not
  right on each (M.2's links, counted by ``check_outcomes`` under
  ``model:objections|<model>``; a note, never promoted to a flag under
  twenty answers at four in five).

Nothing is underlined and nothing counts in the scorecard. The run, the
model (the Tests tab's), the out-of-date line and the late-reply guard are
the Tests tab's own (``tests_tab._run``, ``_start``).
"""

from __future__ import annotations

from typing import Any, Callable, Dict, List

from src.ai import objections as ob

TIP = ("A reader who disagrees: the model reads the piece as a well-informed reader who does "
       "not agree, and gives the strongest objections, at most three, each with whether the "
       "piece answers it and where. The model's notes, never flags. For an op-ed, a column or "
       "an essay.")


def add_entry(menu: Any, run: Callable[[], Any]) -> Any:
    """The entry in 👁 Reader ▾ (hidden until :func:`sync` shows it)."""
    act = menu.addAction(ob.TITLE)
    act.setToolTip(TIP)
    act.triggered.connect(lambda _=False: run())
    act.setVisible(False)
    return act


REVIEWER_TIP = ("A reviewer's objections: the model reads the section as a reviewer for a "
                "journal in this field, and gives the strongest objections, at most three, each "
                "with whether the section answers it and where. The model's notes, never flags. "
                "For an introduction, a discussion, a conclusion or an essay.")


def sync(action: Any, project: Any, chapter: Any) -> None:
    """Shown only for a part whose form argues; for a paper (Z.16), a
    section whose form is Introduction, Discussion, Conclusion or Essay,
    named "A reviewer's objections"."""
    if action is None:
        return
    try:
        paper = ob.for_paper(project)
        action.setText(ob.title(project))
        action.setToolTip(REVIEWER_TIP if paper else TIP)
        action.setVisible(ob.offered(project, chapter))
    except Exception as e:                                  # noqa: BLE001
        print(f"[objections] {e}")


def lines(panel: Any, res: Dict[str, Any]) -> List[str]:
    """The card's rows (the Tests cards' own helpers: ``_go``, ``_scored``)."""
    from src.ui import tests_cards as tc
    out: List[str] = []
    items = list(res.get("items") or [])
    if not items:
        return out
    out.append(tc._faint(f"The model's notes, one reader's view: never flags. "
                         f"{len(items)} objection{'s' if len(items) != 1 else ''}."))
    for i, it in enumerate(items):
        head = f"<b>{tc._e(it.get('objection', ''))}</b>"
        out.append(head + tc._scored(panel, res, f"o{i}", "Useful", "Not a problem"))
        said = ob.words_for(it)
        if it.get("quote"):
            out.append(f"&nbsp;&nbsp;{tc._e(said)}: " + tc._go(res, f"{i}:q", it["quote"]))
        else:
            out.append(f"&nbsp;&nbsp;{tc._e(said)}")
    return out
