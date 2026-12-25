"""Feedback with every section open and something in each (LF.13).

LF.3 made the side panel fit at 300 px and looked at Feedback with one note in
it. ``fill(ce, put)`` gives an invented chapter's Feedback tab something in
every section, opens them all, and ``steps`` goes through its three views and
the few things that show only once used. Used by ``harness_seen_states`` (both
themes) and ``tests/test_panel_width.py``; not a screen of its own, so nothing
is counted. No model, and nothing is written: ``put`` (``setattr``, or a
test's ``monkeypatch.setattr``) stands in for what is read from files.
"""

from __future__ import annotations

from typing import Any, Callable, Iterator

LONG = ("The lanterns on the harbour wall had burned since before the storm, and she thought them "
        "almost too tired to go on.")
CARDS = [{"id": "a", "title": "A long title about the pier and the letter that nobody opened",
          "source": "Critique partner / swap", "content": LONG},
         {"id": "b", "title": "The pier", "source": "", "content": "Too fast here."}]


def _readers(chapter: Any) -> dict:
    base = {"when": "2026-11-27T10:15:00", "dismissed": False, "state": "", "quote": "", "offset": -1}
    here = [dict(base, id="r1", kind="comment", reader="Ana Ruiz-Montgomery", place="words",
                 text=LONG, quote="Nobody slept."),
            dict(base, id="r2", kind="change", reader="Ben Ode", place="words", text="",
                 before="It was very, very cold.", after="It was bitterly cold."),
            dict(base, id="r3", kind="note", reader="Ben Ode", place="page", page=4, text="This drags.",
                 quote="The lanterns burned on the hill.")]
    whole = [dict(base, id="w1", kind="note", reader="Ben Ode", place="",
                  text="The title could be stronger; something about the sea?")]
    return {"format_version": 1, "imports": [], "manuscripts": {"main": {
        "notes": whole, "chapters": {chapter.id: {"notes": here}}}}}


def fill(ce: Any, put: Callable[[Any, str, Any], None]) -> None:
    """Something in each section of the tab, and every one of them open."""
    from src.ai import companion as c, overdescription as od
    from src.data import reader_notes as rn
    from src.models.project import StoryMemoryEntry, StyleRule
    from src.ui import feedback_sources as fs
    project, chapter, panel = ce.project, ce.chapter, ce.companion.panel
    text = ce.editor.toPlainText()

    kept = _readers(chapter)
    put(rn, "read", lambda p: kept if p is project else {})
    at = text.find("very, very")
    item = {"start": at, "end": at + 10, "text": "very, very", "reason": LONG, "key": "k1"}
    put(fs, "_readiness_data", lambda _p: {"manuscripts": {"main": {"chapters": {chapter.id: {
        "made_at": "2026-11-26T18:20:00", "text_hash": "", "results": {"repetition": {
            "check": "repetition", "stage": "line", "status": "needs_work", "count": 1,
            "items": [item]}}}}}}})
    put(fs, "_history_data", lambda _p: {})
    put(fs, "_SESSION", {fs._key(project, chapter): [{
        "when": "2026-11-27T10:15:00", "passage": text.partition(".")[0], "accepted": "",
        "critique": {"issues": ["“Nobody slept” tells; show one sleepless face."], "dialogue": [],
                     "order": [], "works": ["The lanterns set the scene."]},
        "versions": [{"text": "Not one window on the hill went dark.", "source": "suggestions",
                      "why": "Shows the sleeplessness.", "rating": "good"}]}]})
    project.story_memory = [StoryMemoryEntry(text="Tobin does not know about the schedule", pinned=True),
                            StoryMemoryEntry(text=LONG, status="suggested")]
    project.style_sheet = [StyleRule(text="prefer grey over gray"), StyleRule(text=LONG, status="suggested")]

    panel.set_project(project)
    ce.feedback_widget.set_feedback_data([dict(e) for e in CARDS])
    panel.set_left_off(c.LeftOff("", lines=[LONG, "Next: slip past the patrol boat in the harbour fog"]))
    panel.set_recap(LONG)
    panel.set_notes([c.Note("beat", "This looks like the event “Slip past the patrol boat”.", 0,
                            "He said.", action={"type": "mark_beat", "event_id": "e1"}),
                     c.Note("pov", "The point of view slips to Voss here.", 0, "He said.")])
    panel.notes_list.setCurrentRow(0)                     # its own button too: the fullest row
    panel.set_overdescribed([od.Flag(0, len(LONG), LONG, [od.Cue("almost too tired", "degree", 0, 5)],
                                     reason=LONG, source="both")])
    panel.set_reader_report(c.ReaderReport(
        dips=[("It was very, very cold.", "The weather repeats what we already feel.")],
        questions=["What is in the letter?"], overall="Tense and quick; the ending lands."))
    sentence = "She was almost too tired to think about the letter."
    ce.companion.queue.show_fixes([c.Fix(
        "Overly descriptive — it tells where it could show", why=LONG, excerpt="almost too tired",
        sentence=sentence, kind="style",
        options=[c.FixOption(LONG, notes=["adds a detail that is not in the chapter"], voice_fit=0.82),
                 c.FixOption("The letter lay where it was.")])], "The three that matter most")
    ce.feedback_one_way.readers.said = True               # the answer to "Which of these…"
    ce.feedback_widget.analysis_display.setPlainText(LONG)
    ce.feedback_one_way.readers.look()
    ce._show_right_panel(ce.feedback_widget)
    ce.feedback_one_way.asked.update(panel.sections)
    panel._apply_collapsed()
    panel.set_all_open(True)
    for section in ce.feedback_sources.sections.values():
        section.set_open(True)
    ce.readers_view.section.set_open(True)


def shut(ce: Any) -> list:
    """The sections that are not drawn, not open or hold nothing (none, or
    the state is not the one asked for)."""
    from src.ui import empty_shut
    every = [*ce.companion.panel.sections.values(), ce.readers_view.section,
             *(s for k, s in ce.feedback_sources.sections.items()
               if k not in ce.feedback_sources.left_out)]
    return [s.title for s in every if s.isHidden() or not s.is_open() or empty_shut.is_empty(s)]


def steps(ce: Any) -> Iterator[str]:
    """Each state in turn, drawn when its name is given."""
    from src.ai import character_tests as ct
    from src.ui import review_cards, tests_tab
    panel = ce.companion.panel
    panel.views.show(0, remember=False)
    yield "this chapter"
    ce.companion.queue.card.edit()                        # the suggestion open to change
    yield "this chapter, a fix being changed"
    panel.views.show(1, remember=False)
    yield "whole book"
    choice, ct.choice = ct.choice, lambda *a, **k: None    # scans only
    try:
        for kind in (ct.COLD, ct.HOOK, ct.PACE, ct.SENSES):
            tests_tab.run(ce, kind)
    finally:
        ct.choice = choice
    review_cards.add(panel, review_cards._new(
        review_cards.ANALYZE, ce, key="prose", title="Promises & character consistency", total=2,
        read=f"“{LONG}”", rows=[{"words": LONG, "go": (0, 10)}, {"words": LONG, "change": True}]))
    panel.views.show(2, remember=False)
    yield "reports"
