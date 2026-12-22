"""The "Style checks" submenu of the editor's ✓ Checks ▾ menu (piece D.3).

One switch per style check, each with how many it finds in the chapter
now, and at the top the chapter's summary (issues, per 1,000 words, and the
share of sentences with a transition while Few transitions is on, and the
mix of senses while Sensory detail is on). A
switch turns that check's highlighting (and listing) on or off. Since D.6
retired the side panel's Style tab, this is where its switches, counts and
summary live; its list is the Companion's next-fix card.
No new toolbar control: the menu was already there (agreed in 0.2).
The ticks, and the Spelling / Grammar / Overused words / Style switches,
are remembered per project (``src/data/check_switches.py``, 24 Nov 2026).
"""

from __future__ import annotations

from typing import Any, Dict

from PyQt6.QtGui import QAction
from PyQt6.QtWidgets import QMenu

from src.utils.style_checks import KINDS


def counts(editor: Any) -> Dict[str, int]:
    """How many of each style kind the editor finds in its text now."""
    hl = editor.writing_highlighter
    out: Dict[str, int] = {}
    saved = set(hl._style_kinds)
    hl._style_kinds = set(KINDS)              # count every kind, even those switched off
    try:
        block = editor.document().begin()
        while block.isValid():
            if block.text().strip():
                for issue in hl.style_issues_for(block.text()):
                    out[issue.kind] = out.get(issue.kind, 0) + 1
            block = block.next()
    finally:
        hl._style_kinds = saved
    return out


def summary(editor: Any, found: Dict[str, int]) -> str:
    """The retired Style tab's summary line: issues of the checks that are
    on, per 1,000 words, the transitions share (P.2a) and the mix of
    senses (P.2b)."""
    on = editor.writing_highlighter._style_kinds
    total = sum(n for kind, n in found.items() if kind in on)
    text = editor.toPlainText()
    words = len(text.split())
    line = f"{total} issue{'s' if total != 1 else ''}"
    if words:
        line += f" · {round(1000 * total / words, 1)}/1,000 words"
    if "transition" in on:
        from src.utils.style_reports import transition_share
        used, sentences = transition_share(text)
        if sentences:
            line += f" · transitions in {round(100 * used / sentences)}% of sentences"
    if "sensory" in on:                       # P.2b: the mix of senses
        from src.utils.style_reports_more import sense_balance
        mix = sense_balance(text)
        line += f" · senses: {mix}" if mix else " · no sensory words"
    return line


def install(chapter_editor: Any) -> QMenu:
    """Add the submenu above "Style issues panel…"."""
    menu = chapter_editor.checks_menu
    sub = QMenu("Style checks", menu)
    sub.setToolTipsVisible(True)
    head = QAction("", sub)
    head.setEnabled(False)                    # information, not an action
    sub.addAction(head)
    sub.addSeparator()
    chapter_editor._style_summary_action = head
    actions: Dict[str, QAction] = {}
    from src.utils.ear_checks import EAR_KINDS
    from src.ui import claims_ui
    claims_head = None
    for kind, (label, _colour, _sentence) in KINDS.items():
        if kind == EAR_KINDS[0]:                  # F.5: the checks for the ear, together
            sub.addSeparator()
            ear_head = QAction("For the ear (scripts read aloud):", sub)
            ear_head.setEnabled(False)
            sub.addAction(ear_head)
        if kind == "claim":                       # F.8: a true story only
            sep = sub.addSeparator()
            claims_head = QAction(claims_ui.HEADING, sub)
            claims_head.setEnabled(False)
            claims_head._claims_separator = sep
            sub.addAction(claims_head)
        act = QAction(label, sub)
        act.setCheckable(True)
        act.setToolTip("Untick to stop highlighting (and listing) this check.")
        act.toggled.connect(lambda on, k=kind: _set(chapter_editor, k, on))
        sub.addAction(act)
        actions[kind] = act
    chapter_editor._style_check_actions = actions
    chapter_editor._claims_heading = claims_head
    from src.ui import transcript_ui; transcript_ui.add_to_style_menu(chapter_editor, sub, actions)  # G.8

    def refresh() -> None:
        from src.ui import check_outcomes_ui                    # 4.3: how often it's taken
        from src.utils import ear_checks
        from src.ui import claims_ui, source_words
        found = counts(chapter_editor.editor)
        on = chapter_editor.editor.writing_highlighter._style_kinds
        project = getattr(chapter_editor, "project", None)
        head.setText(summary(chapter_editor.editor, found))
        for kind, act in actions.items():
            n = found.get(kind, 0)
            act.blockSignals(True)
            act.setChecked(kind in on)
            label = KINDS[kind][0]
            if kind == "claim":                                 # Z.11b: "Uncited claims"
                label = source_words.say(project, label)
            act.setText(f"{label}  ({n})"
                        + (check_outcomes_ui.TONED_MARK
                        if check_outcomes_ui.menu_toned(project, kind) else ""))
            act.setToolTip("Untick to stop highlighting (and listing) this check.\n"
                           + check_outcomes_ui.menu_tip(project, kind)
                           + ear_checks.why(kind, project)             # F.5
                           + claims_ui.menu_tip(kind))                 # F.8
            act.blockSignals(False)
        claims_ui.show_in_menu(chapter_editor, actions, claims_head)   # F.8: true story only
        from src.ui import house_style_ui; house_style_ui.show_in_menu(chapter_editor, actions)  # Z.10
        from src.utils import overclaim; overclaim.show_in_menu(chapter_editor, actions)  # Z.16
    sub.aboutToShow.connect(refresh)
    before = next((a for a in menu.actions() if a.text() == "Style issues panel…"), None)
    if before is not None:
        menu.insertMenu(before, sub)
    else:
        menu.addMenu(sub)
    _restore(chapter_editor)
    refresh()
    return sub


def _set(chapter_editor: Any, kind: str, on: bool) -> None:
    hl = chapter_editor.editor.writing_highlighter
    kinds = set(hl._style_kinds)
    (kinds.add if on else kinds.discard)(kind)
    hl.set_style_kinds(kinds)
    from src.ui import claims_ui
    claims_ui.switched(chapter_editor, kind)          # F.8: drawn with Style off too
    _remember(chapter_editor)


def _restore(chapter_editor: Any) -> None:
    """Apply the project's remembered switches (without opening the style
    list, as ticking Style by hand does) and save every later change."""
    project = getattr(chapter_editor, "project", None)
    switches = getattr(chapter_editor, "_check_actions", None)
    if project is None or not switches:
        return
    from src.data import check_switches
    kinds, on = check_switches.resolve(project)
    chapter_editor.editor.writing_highlighter.set_style_kinds(kinds)
    for key, act in switches.items():
        if key in on:
            act.blockSignals(True)
            act.setChecked(on[key])
            act.blockSignals(False)
    chapter_editor._apply_check_modes()
    for act in switches.values():
        act.toggled.connect(lambda _on: _remember(chapter_editor))


def _remember(chapter_editor: Any) -> None:
    project = getattr(chapter_editor, "project", None)
    switches = getattr(chapter_editor, "_check_actions", None) or {}
    if project is None:
        return
    from src.data import check_switches
    check_switches.remember(project,
                            set(chapter_editor.editor.writing_highlighter._style_kinds),
                            {k: a.isChecked() for k, a in switches.items()})


def reapply(chapter_editor: Any) -> None:
    """The project's style kinds again, after its kind changed (F.2): the
    starting ticks follow the kind, and moved stored ticks are shown."""
    project = getattr(chapter_editor, "project", None)
    if project is None:
        return
    from src.data import check_switches
    kinds, _on = check_switches.resolve(project)
    hl = chapter_editor.editor.writing_highlighter
    if set(hl._style_kinds) != kinds:
        claims = ("claim" in kinds) != ("claim" in hl._style_kinds)
        hl.set_style_kinds(kinds)
        if claims:
            from src.ui import claims_ui
            claims_ui.switched(chapter_editor, "claim")   # F.8: drawn with Style off too
