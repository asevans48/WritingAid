"""The prompts of the uses J.11 wires, for its byte-for-byte test (not a
test file).

``capture(folder)`` opens copies of three projects saved before phase J
(tests/fixtures/before_phase_j) and builds, with a fake model that records
what it is sent, each request J.11 may add the other subprojects' block to:

* ``talk``: the beat talk's story context (``beat_context.for_talk``);
* ``revision``: the talk about a passage or a note (``for_revision``);
* ``draft``: a beat's draft request (``beat_draft.Run.write``);
* ``critique``: the Canon and Plot reports' requests (the analyzer's
  ``run``, with the manuscript context the Critique tab builds);
* ``plot_ai``: the Plot assistant's request (``plot_manager._ask_plot_ai``
  with the window's ``_build_plot_ai_context``).

The copies saved before J.11 are in ``tests/data/j11_uses_before.json``.
The cases are J.10's (``j10_prompts.CASES``): a Novel with one subproject,
the hybrid with nothing read, a novel with a novella open and no links.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import Any, Dict, List

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import j10_prompts as j10  # noqa: E402

QUESTION = "What should happen next at the harbour?"
PASSAGE = "The keeper climbed the stair and trimmed the wick."
#: Dates and times a request may carry, put to one form before comparing.
_STAMP = re.compile(r"\b\d{4}-\d{2}-\d{2}(?:[T ]\d{2}:\d{2}(?::\d{2})?(?:\.\d+)?)?\b")


class Recorder:
    """A fake model: records each request; prose for a beat, a short
    report otherwise. Not on this computer."""
    model = "fake-recorder"
    provider = "fake"
    context_tokens = 32768
    compact_prompts = False

    def __init__(self) -> None:
        self.sent: List[Dict[str, str]] = []

    def generate_text(self, prompt: str = "", system_prompt: str = "", *a: Any, **k: Any) -> str:
        self.sent.append({"system": system_prompt or "", "prompt": prompt or ""})
        if "Write beat" in prompt or "WRITE THIS" in prompt:
            return ("The light came on at dusk. She stood at the rail and counted the boats "
                    "coming in, one, two, three, and the fourth did not come. " * 6).strip()
        return "Nothing to add."

    generate = generate_text


def _beats(ch: Any) -> None:
    from src.models.project import StoryEvent
    ch.planning.events = [
        StoryEvent(id="j11b1", text="The keeper climbs the stair",
                   description="Who: the keeper\nWhere: the lamp room", order=0),
        StoryEvent(id="j11b2", text="A boat fails to come in",
                   description="The fourth boat does not return.", order=1)]


def _open_chapter(p: Any) -> Any:
    return p.manuscript.chapters[0]


def talk_and_revision(p: Any) -> Dict[str, str]:
    from src.ai import beat_context as bx, beat_draft as bd, draft_brief
    ch = _open_chapter(p)
    _beats(ch)
    beats = bd.plan_beats(ch, 600)
    brief = draft_brief.brief_for(p, ch)
    return {"talk": bx.for_talk(p, ch, beats, 1, brief=brief, written="", done=1, tier="mid",
                                llm=Recorder()),
            "revision": bx.for_revision(p, ch, PASSAGE, brief=brief, tier="mid")}


def draft(p: Any) -> str:
    from src.ai import beat_draft as bd
    ch = _open_chapter(p)
    _beats(ch)
    rec = Recorder()
    run = bd.Run(p, ch, rec, tier="mid", want_words=600)
    run.write(0)
    first = rec.sent[0] if rec.sent else {"system": "", "prompt": ""}
    return f"{first['system']}\n\n=== PROMPT ===\n{first['prompt']}"


def critique(p: Any, scope: Any = None) -> Dict[str, str]:
    from src.ai import chapter_analysis_agent as caa
    from src.models import plot_reading
    ch = _open_chapter(p)
    ms = p.manuscript
    sp = plot_reading.plot_for(p, scope, marked=True)
    context = manuscript_context(p, ms, ch)
    out: Dict[str, str] = {}
    for cls in (caa.CanonAnalyzer, caa.PlotAnalyzer):
        rec = Recorder()
        a = (cls(primary_llm=rec, story_planning=sp, manuscript=ms) if cls is caa.PlotAnalyzer
             else cls(primary_llm=rec, story_planning=sp, manuscript=ms, project=p))
        a.run(ch.content or "", ch.title, 1, caa.resolve_genre_profile("default"),
              context_for_critique(p, scope, context, rec, ch), "", None, rec)
        first = rec.sent[0] if rec.sent else {"system": "", "prompt": ""}
        out[cls.__name__] = f"{first['system']}\n\n=== PROMPT ===\n{first['prompt']}"
    return out


def context_for_critique(p: Any, scope: Any, context: str, llm: Any, ch: Any) -> str:
    """The manuscript context as the Critique's worker hands it on (J.11's
    call line when it is there; the context itself before)."""
    try:
        from src.ai import subproject_uses
    except ImportError:
        return context
    return subproject_uses.for_critique(p, scope, context, llm, [{"id": ch.id}])


def manuscript_context(p: Any, ms: Any, ch: Any) -> str:
    """The Critique tab's manuscript context (``_build_manuscript_context``)
    for ``ch``, built without the tab."""
    from types import SimpleNamespace
    from src.ui.grader_widget import GraderWidget
    me = SimpleNamespace(project=p, _current_chapter_title=ch.title,
                         _current_chapter_text=ch.content or "")
    got = GraderWidget._build_manuscript_context(me, ms)
    return got[0] if isinstance(got, tuple) else str(got or "")


def plot_ai(win: Any, patch: Any) -> str:
    from src.ai import task_llm
    from src.ui.plot import plot_manager as pm
    rec = Recorder()
    patch(task_llm, "build_task_llm_override", lambda *a, **k: rec)
    ctx = win._build_plot_ai_context(QUESTION)
    pm._ask_plot_ai(QUESTION, [], ctx)
    first = rec.sent[0] if rec.sent else {"system": "", "prompt": ""}
    return f"{first['system']}\n\n=== PROMPT ===\n{first['prompt']}"


def same(text: str) -> str:
    return _STAMP.sub("<date>", text)


def capture(folder: Path, patch: Any = None) -> Dict[str, Dict[str, Any]]:
    from PyQt6.QtWidgets import QApplication, QToolTip
    app = QApplication.instance() or QApplication([])
    undo: List[Any] = []
    # A main window sets the app's look (sheet, font, palette): put it back,
    # or a later test on this worker measures with it (test_tests_tab.py did).
    look = (app.styleSheet(), app.font(), app.palette(), QToolTip.palette())

    def keep(obj: Any, name: str, value: Any) -> None:
        undo.append((obj, name, obj.__dict__.get(name, _NONE)))
        setattr(obj, name, value)
    patch = patch or keep
    win = j10.window(app, patch)
    out: Dict[str, Dict[str, Any]] = {}
    try:
        for key, name, novella in j10.CASES:
            p = j10.open_copy(app, win, folder, name)
            scope = None
            if novella:
                win.manuscript_editor.switch_subproject(p.subprojects[0].id)
                app.processEvents()
                scope = p.subprojects[0].id
            row: Dict[str, Any] = {"plot_ai": same(plot_ai(win, patch))}
            row.update({k: same(v) for k, v in talk_and_revision(p).items()})
            row["draft"] = same(draft(p))
            row["critique"] = {k: same(v) for k, v in critique(p, scope).items()}
            out[key] = row
    finally:
        j10.close(app, win)
        win.deleteLater()
        app.processEvents()
        app.setStyleSheet(look[0])
        app.setFont(look[1])
        app.setPalette(look[2])
        QToolTip.setPalette(look[3])
        for obj, name, was in reversed(undo):
            if was is _NONE:
                try:
                    delattr(obj, name)
                except AttributeError:
                    pass
            else:
                setattr(obj, name, was)
    return out


_NONE = object()
