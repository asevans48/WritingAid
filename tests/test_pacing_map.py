"""G.5: the pacing map in the Hook & Retention report.

One strip per video or episode along its minutes, a mark at each visual
cue (a video) or change of speaker and music or sound cue (a podcast) and
each break, F.6's flat stretches shaded, and a finding for each stretch
longer than the limit with nothing new (``src/data/pacing_map.py``,
``src/ai/pacing_report.py``, ``src/ui/pacing_map_ui.py``). The limit is
the kind's to start and the writer's in Prose Profile ▸ Length. Measures,
not issues, until scored. No model anywhere.
"""

import json
import os
import shutil
import sys
from datetime import datetime
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

from src.ai import hook_report as hrep
from src.ai import hook_retention as hr
from src.ai.analysis_reports import AnalysisKind
from src.data import pacing_map as pm
from src.data import runtime
from src.data import safe_store
from src.data import script_marks as sm
from src.models import project_kind as pk
from src.models.project import Chapter, Character, Manuscript, WriterProject

LONG = ("The rings were set into the stone in 1840, one for each boat that paid the dues. "
        "The first Rennie kept the accounts in a leather book that is now in the county "
        "archive, in a hand so small that the archivist reads it with a glass. The second "
        "Rennie kept the same book in the same way, and so did the third, until the dues "
        "were stopped in 1911. In those seventy years the book records four hundred and "
        "twelve boats, nine wrecks, two strikes and one year when no dues were paid at all "
        "because there were no fish in the bay. The council argued for a decade about "
        "paying the dues back, and in the end nothing was paid and the book was closed.")
VIDEO = ("## Cold open\n"
         "[B-ROLL: the harbour at dawn]\n"
         "NARRATOR: Every town has a place where the old stories collect.\n"
         "[VISUAL: the wall, close]\n"
         f"NARRATOR: {LONG}\n"
         "[AD BREAK 30s]\n"
         "[TEXT: Harbour dues, 1840 to 1911]\n"
         "NARRATOR: The last entry says only: the rings are the town's now.\n"
         "[GFX: map of the old harbour]\n"
         "NARRATOR: Next time we follow one ring to the family that owns it.\n")
NO_CUES = (f"HOST: {LONG}\n[MUSIC: a sting]\n[AD BREAK]\nHOST: {LONG}\n")
PODCAST = ("[MUSIC: theme]\n"
           "HOST: Welcome back. Tonight, the log.\n"
           "Host: It is a ledger with a line for every hour.\n"      # the same voice
           "WALT: I was on the pier from ten.\n"
           "[SOUND: a door]\n"
           "HOST: And then the lights went out.\n")


@pytest.fixture(autouse=True)
def _quiet(monkeypatch):
    from src.ai import readiness as rd
    monkeypatch.setattr(rd.Scanner, "_languagetool_ready", staticmethod(lambda: False))
    from src.utils.proofing import LanguageToolEngine
    monkeypatch.setattr(LanguageToolEngine, "ensure_started", lambda self: False)
    safe_store._reset_for_tests()
    pk.set_current(None)
    yield
    pk.set_current(None)


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def _project(tmp_path, kind="video_series", texts=(VIDEO,)):
    p = WriterProject(name="Kilbride", manuscript=Manuscript(title="Kilbride"))
    p.project_path = str(tmp_path / f"{kind}.writerproj")
    p.characters = [Character(id="w", name="Walt Hensley", character_type="major")]
    for n, text in enumerate(texts, 1):
        ch = Chapter(id=f"c{n}", number=n, title=f"Part {n}",
                     folder_root=p.manuscript.folder_root)
        ch.content = text
        ch.word_count = len(text.split())
        p.manuscript.chapters.append(ch)
    pk.set_kind(p, kind)
    return p


def _section(p, index=0):
    from src.ai.chapter_analysis_agent import CritiqueOrchestrator
    orch = CritiqueOrchestrator(primary_llm=None, project=p)
    ch = p.manuscript.chapters[index]
    analyzer = orch._build_analyzer(AnalysisKind.HOOK, ch.title)
    return analyzer.run(ch.content, ch.title, index, None, "", "", None, None)


# ── The marks and the stretches ────────────────────────────────────────

def test_the_marks_sit_where_the_cue_list_puts_them(tmp_path):
    p = _project(tmp_path)
    m = pm.build(p, VIDEO)
    cues = [c for c in sm.cue_list(p, VIDEO) if c.kind in pm.SHOWN or c.is_break]
    assert [(x.seconds, x.start) for x in m.points] == [(c.seconds, c.start) for c in cues]
    assert [x.what for x in m.points] == ["shot", "shot", "break", "shot", "shot"]
    # The timed break takes its 30 seconds: later marks move on by it, and
    # each time is ``seconds_at``'s.
    for x in m.points:
        assert x.seconds == sm.seconds_at(p, VIDEO, x.start)
    brk = m.points[2]
    assert brk.length == 30 and m.points[3].seconds == brk.seconds + 30
    assert m.seconds == sm.seconds_at(p, VIDEO)


def test_a_podcast_marks_each_change_of_voice_and_each_sound(tmp_path):
    p = _project(tmp_path, "podcast", (PODCAST,))
    m = pm.build(p, PODCAST)
    assert [(x.what, x.label) for x in m.points] == [
        ("sound", "Music: theme"), ("voice", "HOST speaks"), ("voice", "WALT speaks"),
        ("sound", "Sound: a door"), ("voice", "HOST speaks")]
    walt = PODCAST.index("WALT")
    assert m.points[2].seconds == sm.seconds_at(p, PODCAST, walt)


def test_a_stretch_over_the_limit_is_a_finding_with_its_time(tmp_path):
    p = _project(tmp_path)
    m = pm.build(p, VIDEO)
    assert m.limit == 45
    assert len(m.still) == 1
    st = m.still[0]
    start = VIDEO.index("[VISUAL: the wall, close]") + len("[VISUAL: the wall, close]")
    assert st.offset == start and st.start == sm.seconds_at(p, VIDEO, start)
    assert st.end == m.points[2].seconds                       # ends where the break starts
    line = pm.finding(p, m, st)
    assert line.startswith(f"{sm.fmt_length(st.seconds)} with nothing new on screen, from "
                           f"{sm.fmt_time(st.start)}: “The rings were set")
    assert pm.is_finding(line) and pm.is_finding("Measure: " + line)
    # Under the limit: nothing.
    pm.set_limit(p, 120)
    assert pm.build(p, VIDEO).still == []


def test_a_script_with_no_cues_gets_one_finding_not_one_per_stretch(tmp_path):
    p = _project(tmp_path, texts=(NO_CUES,))
    m = pm.build(p, NO_CUES)
    assert m.no_marks and len(m.still) == 1 and m.still[0].whole
    assert m.still[0].start == 0 and m.still[0].end == m.seconds
    line = pm.finding(p, m, m.still[0])
    assert line.startswith("No visual cues in this video: ") and pm.is_finding(line)
    # A podcast with no labels and no sound: the same, in its own words.
    plain = LONG + "\n" + LONG + "\n" + LONG + "\n" + LONG + "\n"
    q = _project(tmp_path / "q", "podcast", (plain,))
    m = pm.build(q, plain)
    assert len(m.still) == 1 and m.still[0].whole
    assert pm.finding(q, m, m.still[0]).startswith(
        "No change of speaker, music or sound in this episode: ")
    # Short and with no cues: nothing to say.
    short = "HOST: Hello and welcome.\n"
    assert pm.build(p, short).still == []


def test_the_flat_stretches_are_shaded_at_the_scripts_times(tmp_path):
    text = ("HOST: Hello.\n[AD BREAK 30s]\n"
            + "HOST: " + "The boat sails out at six and comes back at nine. " * 20 + "\n")
    p = _project(tmp_path, texts=(text,))
    res = hr.analyze(p, text)
    flat = [s for s in res.flat if not s.tension]
    assert flat                                                 # F.6 finds it, by the words
    m = pm.build(p, text, res.flat)
    # On the strip it ends 30 seconds later, as the cue list's times do: it
    # starts before the break and runs across it.
    assert m.quiet == [(runtime.seconds(p, flat[0].first_word),
                        runtime.seconds(p, flat[0].last_word) + 30)]


# ── The limit ──────────────────────────────────────────────────────────

def test_the_limit_is_the_kinds_and_saves_per_project(tmp_path):
    p = _project(tmp_path)
    p.save_project(p.project_path)
    other = _project(tmp_path / "other")
    other.save_project(other.project_path)
    assert pm.limit(p) == 45 and not pk.kind_path(p).exists()
    assert pm.set_limit(p, 60)
    assert json.loads(pk.kind_path(p).read_text())["pacing_limit"] == {"video_series": 60}
    assert pm.limit(p) == 60 and pm.is_own(p)
    assert pm.limit(other) == 45 and not pk.kind_path(other).exists()
    # Each kind keeps its own (a hybrid project may hold both).
    assert pm.limit(p, pm.PODCAST) == 180
    assert pm.set_limit(p, 240, pm.PODCAST)
    assert json.loads(pk.kind_path(p).read_text())["pacing_limit"] == {
        "video_series": 60, "podcast": 240}
    # Back to the kind's own: the entry goes, and the key with the last one.
    pm.set_limit(p, 45)
    pm.set_limit(p, None, pm.PODCAST)
    assert "pacing_limit" not in json.loads(pk.kind_path(p).read_text())
    assert not pm.set_limit(p, 45)                              # nothing to write


def test_the_length_row_sets_and_resets_the_limit(app, tmp_path):
    from src.ui.length_row import LengthRow
    p = _project(tmp_path, "podcast", (PODCAST,))
    p.save_project(p.project_path)
    row = LengthRow()
    row.set_project(p)
    lim = row.limit_row
    assert not lim.box.isHidden() and lim.box.value() == 180
    assert "the same voice and no music or sound" in lim.what.text()
    assert not pk.kind_path(p).exists()                         # filling stores nothing
    lim.box.setValue(120)
    assert pm.limit(p) == 120
    row.reset()
    assert pm.limit(p) == 180 and lim.box.value() == 180
    # An article: no pacing map, so no limit.
    q = _project(tmp_path / "a", "journalism", ("Some words.",))
    row.set_project(q)
    assert lim.box.isHidden()
    row.deleteLater()


def test_a_novel_has_no_strip_and_nothing_stored(app, tmp_path):
    from src.ui.length_row import LengthRow
    p = _project(tmp_path, "novel")
    p.save_project(p.project_path)
    assert not pm.applies(p) and pm.limit(p) == 0
    assert pm.build(p, VIDEO).points == [] and pm.build(p, VIDEO).still == []
    assert not pm.set_limit(p, 60)
    row = LengthRow()
    row.set_project(p)
    assert row.isHidden()
    row.deleteLater()
    assert not hrep.applies(p)
    assert not pk.kind_path(p).exists()
    # An article's Lede & Kicker has no map either.
    q = _project(tmp_path / "a", "editorial_series", (VIDEO,))
    s = _section(q)
    assert "pacing-map" not in s.narrative and "The pacing map" not in s.narrative


# ── In the report ──────────────────────────────────────────────────────

def test_the_report_has_the_map_in_its_pacing_part(tmp_path):
    p = _project(tmp_path)
    s = _section(p)
    pacing = s.narrative.index("### Pacing, in minutes")
    at = s.narrative.index("#### The pacing map")
    assert pacing < at < s.narrative.index("### Between videos")
    assert "<!-- pacing-map total=" in s.narrative
    # The marks as a plain list (what a screen reader reads, what an export keeps).
    assert "- 0:00 B-roll: the harbour at dawn" in s.narrative
    assert "Ad break (30 s)" in s.narrative
    # The finding is a measure (6 of 8 on the marked scripts), with its link.
    found = [f for f in s.findings if pm.is_finding(f)]
    assert len(found) == 1 and found[0].startswith("Measure: ")
    assert not any(pm.is_finding(i) for i in s.minor_issues + s.major_issues)
    assert "6 of 8 right on the marked scripts: below four in five" in s.narrative
    line = next(ln for ln in s.narrative.splitlines() if ln.startswith("- ") and "with nothing new on screen" in ln)
    assert "(wa-goto:c1?" in line                                 # click to go there
    assert s.metrics["still stretches"] == 1
    assert hrep.flag_of(found[0]) == "still"


def test_the_findings_are_issues_only_once_scored_at_four_in_five(tmp_path):
    from src.data import check_outcomes as co
    from src.ui import answer_scores_ui
    p = _project(tmp_path)
    p.save_project(p.project_path)
    s = _section(p)
    found = next(f for f in s.findings if pm.is_finding(f))
    assert answer_scores_ui.scored_check(s, found) == "hook:still"
    for n in range(20):
        co.record(p, "hook:still", "accepted" if n < 17 else "not_a_problem")
    s = _section(p)
    assert any(pm.is_finding(i) for i in s.minor_issues)
    assert not any(pm.is_finding(f) for f in s.findings)
    assert s.summary.startswith(f"{len(s.major_issues) + len(s.minor_issues)} thing")


def test_the_critique_draws_the_strip_in_place(app, tmp_path):
    from src.ui import pacing_map_ui as ui
    from src.ui.grader_widget import GraderWidget
    p = _project(tmp_path)
    s = _section(p)
    g = GraderWidget()
    g.set_project(p)
    html = g._format_section_html(s)
    assert "<!-- pacing-map" not in html and "<a name='pacing-map'>" in html
    assert html.count("<td width=") >= 10
    # The cells hold no words; the key and the times do.
    fig = ui.parse(ui._TOKEN.search(s.narrative).group(1))
    strip = ui.strip_html(fig)
    import re
    cells = re.findall(r"<td width='[^']*' bgcolor='([^']*)'[^>]*>(.*?)</td>", strip)
    assert cells and all(body == "&nbsp;" for _c, body in cells)
    from src.ui.ui_kit import PALETTE
    colours = {c for c, _b in cells}
    assert {PALETTE["primary"], PALETTE["warning"], PALETTE["ink_faint"]} <= colours
    assert "a visual cue" in strip and sm.fmt_time(fig["total"]) in strip
    # Every other report's HTML is unchanged.
    assert ui.draw("<p>No map here</p>") == "<p>No map here</p>"
    g.deleteLater()


def test_a_saved_report_keeps_the_map(tmp_path):
    from src.ai import critique_parts
    p = _project(tmp_path)
    s = _section(p)
    back = critique_parts.section_from_dict(critique_parts.section_to_dict(s), s.chapter_title)
    assert back.narrative == s.narrative and "<!-- pacing-map" in back.narrative


# ── Scored on marked scripts ───────────────────────────────────────────

def test_the_figure_is_the_scorers():
    import score_hook_checks
    r = score_hook_checks.score_pacing()
    assert hr.SCORES["still"] == (r["right"], r["right"] + r["wrong"], r["found"], r["marked"])
    assert hr.meets("still") == r["meets"] is False
    data = json.loads(score_hook_checks.PACING.read_text(encoding="utf-8"))
    assert data["status"].startswith("draft") and len(data["scripts"]) >= 10
    assert {sc["kind"] for sc in data["scripts"]} == {"video_series", "podcast"}
    assert "(the pacing map)" in score_hook_checks.pacing_line(r)


def test_the_safety_check_names_the_limit(tmp_path):
    import check_project_safety as cps
    p = _project(tmp_path)
    p.save_project(p.project_path)
    pm.set_limit(p, 60)
    lines, _problems = cps.check_side_files(p, {}, {}, Path(p.project_path).parent)
    assert "pacing map: a finding after 60 s with nothing new (Video series)" in lines


# ── Rule 11: nothing changes until it is used ──────────────────────────

def _files(folder):
    return {str(f.relative_to(folder)): f.read_bytes()
            for f in sorted(Path(folder).rglob("*")) if f.is_file()}


def _frozen(monkeypatch):
    import src.models.project as model

    class Frozen(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime(2026, 11, 28, 9, 0, 0)
    monkeypatch.setattr(model, "datetime", Frozen)


@pytest.mark.parametrize("kind", list(pk.ORDER))
def test_a_project_of_each_kind_is_unchanged_byte_for_byte(app, tmp_path, kind, monkeypatch):
    from src.ui.grader_widget import GraderWidget
    from src.ui.length_row import LengthRow
    _frozen(monkeypatch)
    p = _project(tmp_path, kind)
    p._normalize_manuscript_roots()
    p.save_project(p.project_path)
    path = p.project_path

    def round_trip():
        q = WriterProject.load_project(path)
        pk.set_current(q)
        row = LengthRow()
        row.set_project(q)
        row.toggle()
        g = GraderWidget()
        g.set_project(q)
        if hrep.applies(q):
            g._format_section_html(_section(q))
        row.deleteLater()
        g.deleteLater()
        q.save_project(path)
        pk.set_current(None)

    def files():
        return {k: v for k, v in _files(tmp_path).items()
                if "backup_" not in k and "companion_state" not in k}
    round_trip()
    before = files()
    round_trip()
    assert files() == before
    kind_file = next((v for k, v in before.items() if k.endswith(".kind.json")), b"{}")
    assert b"pacing_limit" not in kind_file


def test_a_novel_from_before_opens_and_saves_byte_for_byte(app, monkeypatch):
    from test_project_compat import _v1_project_dir
    from src.ui.length_row import LengthRow
    _frozen(monkeypatch)
    d, path = _v1_project_dir()
    try:
        def round_trip():
            q = WriterProject.load_project(str(path))
            pk.set_current(q)
            row = LengthRow()
            row.set_project(q)
            assert row.isHidden()
            text = q.manuscript.chapters[0].content or ""
            assert pm.build(q, text).points == []
            row.deleteLater()
            q.save_project(str(path))
            return q
        round_trip()
        first = path.read_bytes()
        chapters = {f: f.read_bytes() for f in d.rglob("*.md")}
        q = round_trip()
        assert path.read_bytes() == first
        assert {f: f.read_bytes() for f in d.rglob("*.md")} == chapters
        assert not pk.kind_path(q).exists()
    finally:
        shutil.rmtree(d, ignore_errors=True)
