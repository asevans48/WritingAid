"""F.5: checks for the ear; on for the spoken kinds only where measured; a
Novel untouched."""

import json
import os
import shutil
import sys
from datetime import datetime
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).parent))

from src.models import project_kind as pk
from src.models.project import Chapter, Character, Manuscript, WriterProject
from src.utils import ear_checks as ec
from src.utils import style_checks as sc

EAR = set(ec.EAR_KINDS)
SCRIPT = ("## Cold open\n"
          "NARRATOR: Nobody saw it except Walt, who had been fishing off the end of the pier "
          "since the cannery closed, and who watched the lights go out one by one before the "
          "truck rolled past him.\n"
          "[B-ROLL: the pier at night, rain on the boards, the bait shop's sign swinging, a "
          "truck passing slowly with its lights off, gulls on the rail, e.g. 50% of the shot]\n"
          "HOST: The contract was worth $40m, up 15% on the year before.\n"
          "WALT: I told them twice. Nobody wrote it down.\n")


@pytest.fixture(autouse=True)
def _quiet(monkeypatch):
    from src.ai import readiness as rd
    monkeypatch.setattr(rd.Scanner, "_languagetool_ready", staticmethod(lambda: False))
    from src.utils.proofing import LanguageToolEngine
    monkeypatch.setattr(LanguageToolEngine, "ensure_started", lambda self: False)


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def _project(tmp_path, kind="novel", text=SCRIPT, new=True):
    p = WriterProject(name="Night Shift", manuscript=Manuscript(title="Night Shift"))
    p.project_path = str(tmp_path / f"{kind}.writerproj")
    if not new:
        p.created_at = datetime(2026, 3, 1)
    p.characters = [Character(id="w", name="Walt Hensley", character_type="major")]
    for n in (1, 2):
        ch = Chapter(id=f"c{n}", number=n, title=f"Cold Case {n}",
                     folder_root=p.manuscript.folder_root)
        ch.content = text
        ch.word_count = len(text.split())
        p.manuscript.chapters.append(ch)
    pk.set_kind(p, kind)
    return p


def _flags(text, kinds=EAR):
    return [i for i in sc.analyze_paragraph(text, kinds)]


def _editor(app, p):
    from src.ui.manuscript_editor import ManuscriptEditor
    me = ManuscriptEditor()
    me.resize(1300, 800)
    me.set_project(p)
    me.load_manuscript(p.manuscript)
    me.open_chapter("c1")
    me.show()
    app.processEvents()
    return me


def _close(app, me):
    from PyQt6.QtCore import QEvent
    from src.ui import background
    me.close()
    me.deleteLater()
    background.wait_all(10000)
    app.processEvents()
    app.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)


# ── Registered, and off until ticked ───────────────────────────────────

def test_the_five_are_style_kinds_off_by_default_with_palette_colours():
    from src.data import check_switches
    from src.ui.styles import COLORS
    assert EAR <= set(sc.KINDS)
    assert not EAR & sc.DEFAULT_KINDS and not EAR & check_switches.MEETS_TARGET
    palette = set(COLORS.values())
    assert all(sc.KINDS[k][1] in palette for k in EAR)
    assert sc.KINDS["breath"][2] is True                  # a sentence tint
    # The old kinds and their defaults are as they were.
    assert sc.DEFAULT_KINDS == {"passive", "adverb", "intensifier", "wordy", "cliche",
                                "repeated_start", "echo", "preference", "long_sentence",
                                "hard_sentence", "sticky_sentence"}


# ── Each check on lines that should and should not flag ────────────────

FLAGS = [
    ("breath", "Nobody saw it except Walt, who had been fishing off the end of the pier since "
               "the cannery closed, and who watched the lights go out one by one before the "
               "truck rolled past him."),
    ("breath", "When the vote came, after midnight, with half the room gone home, the "
               "contract passed."),
    ("hard_to_say", "The six slick ships slipped out at dawn."),
    ("hard_to_say", "Big brown boats bobbed by the breakwater."),
    ("hard_to_say", "She asked strangers whether they had seen him."),
    ("say_aloud", "It was worth $40m."),
    ("say_aloud", "Turnout was 15% lower."),
    ("say_aloud", "It was signed on 11/27/2026."),
    ("say_aloud", "The town had piers, hotels, etc. and more."),
    ("say_aloud", "The storm hit at 90 mph."),
    ("say_aloud", "There were 1,250,000 visitors."),
    ("misheard", "The town can't sell it."),
    ("misheard", "Fifteen percent of the town voted."),
    ("misheard", "The senator's aide said nothing."),
    ("lost_thread", "The report (which nobody on the council had read) was filed."),
    ("lost_thread", "The mayor — and I say this as her friend of twenty years — never opened "
                    "it."),
    ("lost_thread", "Walt Hensley ran the bait shop for years. The pier was rebuilt twice, the "
                    "second time after the storm tore the decking loose and sent the railings "
                    "into the harbor, and the council sold the lease to a developer from out of "
                    "state. He never forgave them."),
]
CLEAN = [
    ("breath", "Welcome back. Last week we left Walt on the pier."),
    ("breath", "When the vote came, the contract passed."),
    ("hard_to_say", "The ferry runs twice a day in summer."),
    ("hard_to_say", "Last week we left Walt on the long way round."),
    ("say_aloud", "It was 1998. Room 214 was on the third floor."),
    ("say_aloud", "Visit coldcase.fm for the notebook."),
    ("misheard", "The school board met on Friday."),
    ("misheard", "I can wait."),
    ("lost_thread", "The vote passed (yes, really) at two in the morning."),
    ("lost_thread", "Mara opened the box. She found the letters first, then the key."),
]


@pytest.mark.parametrize("kind,text", FLAGS)
def test_each_check_flags_what_it_should(kind, text):
    assert any(i.kind == kind for i in _flags(text, {kind})), text


@pytest.mark.parametrize("kind,text", CLEAN)
def test_each_check_leaves_clean_lines_alone(kind, text):
    assert not [i for i in _flags(text, {kind}) if i.kind == kind], text


def test_say_it_this_way_and_the_other_suggestions():
    want = {"$40m": "40 million dollars", "15%": "15 percent", "11/27/2026": "November 27, 2026",
            "e.g.": "for example", "1,250,000": "1.25 million", "90 mph": "90 miles an hour",
            "1990-95": "1990 to 1995", "1/2": "a half", "#3": "number 3", "&": "and"}
    text = ("It was $40m, up 15% on 11/27/2026, e.g. 1,250,000 visitors at 90 mph between "
            "1990-95, down by 1/2 at pier #3 & the harbor.")
    got = {i.text: i.suggestions for i in _flags(text, {"say_aloud"})}
    for snippet, say in want.items():
        assert got.get(snippet) == [say], (snippet, got)
    cant = _flags("The town can't sell it.", {"misheard"})[0]
    assert cant.suggestions == ["cannot"]
    assert _flags("Fifteen percent voted.", {"misheard"})[0].suggestions == []
    # Fix all: offered where the fix is the same everywhere.
    from src.ui import fix_all
    from src.utils.editor_flags import ErrorType, WritingError
    err = WritingError(error_type=ErrorType.STYLE, word="15%", start=0, end=3,
                       reason="", suggestions=["15 percent"])
    err.style_kind = "say_aloud"
    assert fix_all.can_fix_everywhere(err)


# ── None runs in a Novel unless the writer turns it on ─────────────────

def test_which_kinds_start_with_which_ear_checks(tmp_path):
    from src.data import check_switches
    for kind in pk.KINDS:
        for new in (True, False):
            start = check_switches.default_kinds(_project(tmp_path, kind, new=new))
            ear = start & EAR
            if kind in ("video_series", "podcast"):
                assert ear == set(pk.EAR_ON) == {"breath", "say_aloud", "lost_thread"}
            else:
                assert not ear
    # A Novel's starting ticks are exactly what they were (F.2's rule).
    old = _project(tmp_path, new=False)
    assert check_switches.default_kinds(old) == set(sc.DEFAULT_KINDS)
    assert check_switches.default_kinds(_project(tmp_path)) == set(check_switches.MEETS_TARGET)


def test_a_novel_editor_runs_none_of_them_and_keeps_its_cache_key(app, tmp_path):
    from src.utils.editor_flags import CheckMode, ErrorType, FlagState
    from src.utils.overuse import OveruseDetector
    from src.utils.spell_checker import SpellChecker
    from src.data import check_switches
    p = _project(tmp_path)
    st = FlagState(SpellChecker(), overuse_detector=OveruseDetector(), project=p)
    st._style_mode = CheckMode.REALTIME
    st._style_kinds = set(check_switches.default_kinds(p))
    kinds = {getattr(e, "style_kind", "") for _pos, e in st.flags_for_text(SCRIPT)
             if e.error_type == ErrorType.STYLE}
    assert not kinds & EAR
    assert all(len(key) == 3 and key[0] != "ear" for key in st._style_cache)
    assert all(key[1] == frozenset(st._style_kinds) for key in st._style_cache)


def test_a_novel_writer_can_tick_one_and_the_text_is_not_blanked(app, tmp_path):
    from src.utils.editor_flags import CheckMode, ErrorType, FlagState
    from src.utils.overuse import OveruseDetector
    from src.utils.spell_checker import SpellChecker
    p = _project(tmp_path)
    st = FlagState(SpellChecker(), overuse_detector=OveruseDetector(), project=p)
    st._style_mode = CheckMode.REALTIME
    st._style_kinds = {"say_aloud"}
    words = {e.word for _pos, e in st.flags_for_text(SCRIPT) if e.error_type == ErrorType.STYLE}
    assert {"$40m", "15%", "50%", "e.g."} <= words       # the bracket is a bracket


# ── Cues and speaker labels are not flagged ────────────────────────────

def test_cues_labels_and_headings_are_not_flagged_or_counted(app, tmp_path):
    from src.utils.editor_flags import CheckMode, ErrorType, FlagState
    from src.utils.overuse import OveruseDetector
    from src.utils.spell_checker import SpellChecker
    p = _project(tmp_path, "podcast")
    st = FlagState(SpellChecker(), overuse_detector=OveruseDetector(), project=p)
    st._style_mode = CheckMode.REALTIME
    st._style_kinds = set(EAR)
    flags = [(pos, e) for pos, e in st.flags_for_text(SCRIPT) if e.error_type == ErrorType.STYLE]
    cue_at = SCRIPT.index("[B-ROLL")
    cue_end = SCRIPT.index("]", cue_at) + 1
    assert not [e for pos, e in flags if cue_at <= pos < cue_end]       # the cue: nothing
    words = {e.word for _pos, e in flags}
    assert {"$40m", "15%"} <= words and "50%" not in words and "e.g." not in words
    assert not any("NARRATOR" in e.word or "HOST" in e.word for _p, e in flags
                   if getattr(e, "style_kind", "") != "breath")
    # A spoken line of 24 words after a label is one breath: the label is not counted.
    line = ("NARRATOR: " + " ".join(["word"] * 23) + " end.")
    assert not [e for _p, e in st.flags_for_text(line) if getattr(e, "style_kind", "") == "breath"]
    # The flag's words are what is on the page.
    breath = next(e for _p, e in flags if getattr(e, "style_kind", "") == "breath")
    assert breath.word.startswith("Nobody saw it")


# ── The menu, the card, the queue ──────────────────────────────────────

@pytest.mark.parametrize("kind", ["podcast", "novel"])
def test_the_style_checks_menu_lists_them_with_how_they_scored(app, tmp_path, kind):
    me = _editor(app, _project(tmp_path, kind))
    ce = me.current_chapter_editor
    sub = next(a.menu() for a in ce.checks_menu.actions()
               if a.menu() is not None and a.text() == "Style checks")
    sub.aboutToShow.emit()
    texts = [a.text() for a in sub.actions()]
    assert "For the ear (scripts read aloud):" in texts
    acts = ce._style_check_actions
    ticked = {k for k in EAR if acts[k].isChecked()}
    assert ticked == (set(pk.EAR_ON) if kind == "podcast" else set())
    assert "4 of 5" in acts["breath"].toolTip() and "below four in five" in \
        acts["misheard"].toolTip()
    assert ("starts ticked here" in acts["say_aloud"].toolTip()) == (kind == "podcast")
    # Counted while off in a Novel too, where the long cue is a long sentence.
    assert acts["breath"].text().endswith("(1)" if kind == "podcast" else "(2)")
    assert ec.why("passive") == ""                        # the older kinds' tips as before
    _close(app, me)


def test_the_card_offers_listening_first_for_a_script_only(app, tmp_path, monkeypatch):
    from src.ui import listen_mark
    calls = []
    monkeypatch.setattr(listen_mark, "start", lambda owner, speaker=None: calls.append("listen"))
    for kind in ("podcast", "novel"):
        me = _editor(app, _project(tmp_path, kind))
        ce = me.current_chapter_editor
        card = ce.companion.panel.queue
        text = card.status.text()
        if kind == "novel":
            assert "ear-" not in text and "Listen first" not in text
        else:
            assert text.startswith("Listen first:") and "ear-read" in text
            assert card.find_btn.isVisibleTo(ce.companion.panel)       # still offered
            ce._tts_speak_chapter = lambda: calls.append("read")
            card.status.linkActivated.emit("ear-listen")
            card.status.linkActivated.emit("ear-read")
            assert calls == ["listen", "read"]
        _close(app, me)


def test_the_queue_takes_them_and_not_a_problem_hides_one(app, tmp_path):
    from src.ai import fix_queue
    assert EAR <= set(fix_queue.STYLE_ONLY_KINDS)
    issues = [(0, i) for i in _flags("It was worth $40m. The town can't sell it.", EAR)]
    entries = {e.item.kind: e for e in fix_queue.style_entries(issues)}
    assert entries["say_aloud"].label == "Reads badly aloud"
    assert entries["say_aloud"].item.suggestions == ["40 million dollars"]
    assert entries["misheard"].stage == "line"
    # "Not a problem" (the editor's ignore) hides it, by kind and words.
    from src.utils.editor_flags import FlagState
    from src.utils.overuse import OveruseDetector
    from src.utils.spell_checker import SpellChecker
    p = _project(tmp_path, "podcast")
    st = FlagState(SpellChecker(), overuse_detector=OveruseDetector(), project=p)
    st._style_kinds = {"say_aloud"}
    assert [i.text for i in st.style_issues_for("It was worth $40m.")] == ["$40m"]
    st._style_ignored.add(("say_aloud", "$40m"))
    assert st.style_issues_for("It was worth $40m.") == []


# ── Changing kind ──────────────────────────────────────────────────────

def test_the_ear_ticks_follow_the_kind_unless_set_by_hand(tmp_path):
    from src.data import check_switches, kind_checks
    p = _project(tmp_path, "podcast")
    start = check_switches.default_kinds(p)
    # Stored as a Podcast starts, with Hard to say ticked by hand.
    check_switches.remember(p, start | {"hard_to_say"}, dict(check_switches.DEFAULT_ON))
    kind_checks.kind_moved(p, "podcast", "novel")
    pk.set_kind(p, "novel")
    kinds, _on = check_switches.resolve(p)
    assert kinds & EAR == {"hard_to_say"}                 # the hand-set one stays
    kind_checks.kind_moved(p, "novel", "podcast")
    pk.set_kind(p, "podcast")
    kinds, _on = check_switches.resolve(p)
    assert kinds & EAR == set(pk.EAR_ON) | {"hard_to_say"}


# ── The measurement ────────────────────────────────────────────────────

def test_the_benchmark_scores_them_and_the_table_follows_it():
    sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))
    import score_ear_checks
    res = score_ear_checks.score()
    meets = {k for k, r in res["checks"].items() if r["meets"]}
    assert meets == set(pk.EAR_ON)
    for k, r in res["checks"].items():
        assert ec.SCORES[k] == (r["right"], r["right"] + r["wrong"])
    data = json.loads((Path(__file__).parent.parent / "benchmark" / "spoken" / "marked.json")
                      .read_text(encoding="utf-8"))
    assert {m["kind"] for p in data["passages"] for m in p["marks"]} <= EAR
    assert any(not p["marks"] for p in data["passages"])          # clean scripts too


# ── Rule 11 ────────────────────────────────────────────────────────────

def test_a_novel_from_before_opens_shows_and_saves_unchanged(app, monkeypatch):
    """The format-1 project, opened on Write with the Style checks menu and
    the Companion's card shown, saves byte for byte; no switch stored."""
    from test_project_compat import _v1_project_dir
    import src.models.project as model
    from src.data import companion_state

    class Frozen(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime(2026, 11, 27, 9, 0, 0)
    monkeypatch.setattr(model, "datetime", Frozen)
    d, path = _v1_project_dir()

    def open_on_write(p, f5: bool):
        from src.ui.manuscript_editor import ManuscriptEditor
        me = ManuscriptEditor()
        me.set_project(p)
        me.load_manuscript(p.manuscript)
        me.open_chapter(p.manuscript.chapters[0].id)
        me.show()
        app.processEvents()
        if f5:
            ce = me.current_chapter_editor
            sub = next(a.menu() for a in ce.checks_menu.actions()
                       if a.menu() is not None and a.text() == "Style checks")
            sub.aboutToShow.emit()
            assert not EAR & ce.editor.writing_highlighter._style_kinds
            assert "ear-" not in ce.companion.panel.queue.status.text()
        _close(app, me)
    try:
        p = WriterProject.load_project(str(path))
        open_on_write(p, False)
        p.save_project(str(path))
        first = path.read_bytes()
        chapters = {f: f.read_bytes() for f in d.rglob("*.md")}
        p = WriterProject.load_project(str(path))
        open_on_write(p, True)
        p.save_project(str(path))
        assert path.read_bytes() == first
        assert {f: f.read_bytes() for f in d.rglob("*.md")} == chapters
        assert "checks" not in companion_state.load(p)        # no switch was stored
    finally:
        shutil.rmtree(d, ignore_errors=True)
