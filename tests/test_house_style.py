"""Z.10: house style, AP or Chicago (``src/utils/house_style.py``,
``src/ui/house_style_ui.py``; call lines in ``editor_flags``,
``style_checks``, ``kept_marks``, ``style_checks_menu`` and
``kind_checks_row``).

Written first; run in the test round (phase Z: built first, tested after).
Invented sentences; copies of the projects saved before phases J and Z;
``tmp_path``; no model."""

from __future__ import annotations

import os
import re
import shutil
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from src.data import safe_store  # noqa: E402
from src.models import project_kind as pk  # noqa: E402
from src.models.project import Chapter, Manuscript, WriterProject  # noqa: E402
from src.utils import house_style as hs  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
BEFORE_Z = ROOT / "tests" / "fixtures" / "before_phase_z"
BEFORE_J = ROOT / "tests" / "fixtures" / "before_phase_j"
FROM_BEFORE = [(BEFORE_J, "hybrid"), (BEFORE_J, "novel_novellas"), (BEFORE_J, "novel_plain"),
               (BEFORE_J, "podcast"), (BEFORE_Z, "journalism"), (BEFORE_Z, "editorial_series")]

# rule → three sentences it flags (with the words flagged first) and three it leaves.
FLAGS = {
    "ap_one_to_nine": [
        ("We had 3 trucks on the road.", "3"),
        ("Some 40 firefighters and 9 engines fought it.", "9"),
        ("The board hired 2 lawyers last week.", "2")],
    "ap_ten_and_up": [
        ("The contract runs for forty years.", "forty"),
        ("She has lived here for twelve years.", "twelve"),
        ("The bridge closed fifty-six years after it opened.", "fifty-six")],
    "ap_percent": [
        ("Rates may rise by 6 percent a year.", "6 percent"),
        ("Turnout reached 61 per cent.", "61 per cent"),
        ("Costs rose five percent.", "five percent")],
    "ap_no_serial_comma": [
        ("They bought apples, pears, and plums.", ", and"),
        ("The shop sells bread, cheese, and fresh milk.", ", and"),
        ("We met the mayor, the clerk, and the treasurer.", ", and")],
    "ap_month_with_date": [
        ("The fire started on October 17, 2003.", "October"),
        ("The nurses struck on February 18.", "February"),
        ("The vote was held in Sept. 2020.", "Sept.")],
    "ap_no_ordinal_date": [
        ("The council met on March 5th.", "5th"),
        ("It reopened on Oct. 2nd.", "2nd"),
        ("The vote is on June 21st this year.", "21st")],
    "ap_am_pm": [
        ("The meeting starts at 7 PM sharp.", "PM"),
        ("The shift ends at 6am on Fridays.", "am"),
        ("Doors open at 9:30 AM daily.", "AM")],
    "ap_dollars": [
        ("The city spent 5 million dollars on it.", "5 million dollars"),
        ("A ticket costs 40 dollars now.", "40 dollars"),
        ("The deal is worth 2.5 billion dollars.", "2.5 billion dollars")],
    "ap_title_after_name": [
        ("Ana Ruiz, Mayor of Eastport, spoke first.", "Mayor"),
        ("Owen Price, Director of the clinic, agreed.", "Director"),
        ("Lena Diallo, Chief of the fire service, said no.", "Chief")],
    "ap_title_before_name": [
        ("The vote was called by mayor Ana Ruiz on Tuesday.", "mayor"),
        ("It was said by councillor Peter Abara later.", "councillor"),
        ("Supporters, led by deputy mayor Carl Hendry, said yes.", "deputy mayor")],
    "ap_state_names": [
        ("She moved to Salem, Ore., last year.", "Ore."),
        ("The plant is in Dayton, Tenn., near the river.", "Tenn."),
        ("He grew up in Fresno, Calif., before the war.", "Calif.")],
    "ap_us": [
        ("Trade between the U.S. and Canada grew.", "U.S."),
        ("They drove to the US border at dawn.", "US"),
        ("She left the U.S. in 2019.", "U.S.")],
    "ap_ward": [
        ("She walked towards the gate.", "towards"),
        ("Afterwards the room emptied.", "Afterwards"),
        ("The water flowed backwards into the tank.", "backwards")],
    "ap_ages": [
        ("The boy, aged five, was found safe.", "five"),
        ("Her daughter is seven years old.", "seven"),
        ("A three-year-old was hurt.", "three")],
    "chicago_serial_comma": [
        ("They bought apples, pears and plums.", " and"),
        ("The shop sells bread, cheese and fresh milk.", " and"),
        ("We met the mayor, the clerk and the treasurer.", " and")],
    "chicago_zero_to_hundred": [
        ("Police logged 14 calls in the first hour.", "14"),
        ("Of the 70 teachers, most voted yes.", "70"),
        ("The drive found homes for 35 dogs this week.", "35")],
    "chicago_percent": [
        ("The budget is up 3.1% from this year.", "3.1%"),
        ("Rents rose 12% in a year.", "12%"),
        ("Only 40 % of the seats were filled.", "40 %")],
    "chicago_dash": [
        ("The vote – the third – failed.", " – "),
        ("The vote — the third this year — failed.", " — "),
        ("They left -- fast.", " -- ")],
    "chicago_ellipsis": [
        ("He said nothing... and left.", "..."),
        ("It went on … and on.", "…"),
        ("The list ran to forty pages ... at least.", "...")],
    "chicago_months": [
        ("The mill closed on Sept. 4, 2019.", "Sept."),
        ("It opened on Jan. 12 last year.", "Jan."),
        ("On March 3, 2020 the mill closed.", "2020")],
    "chicago_no_ordinal_date": [
        ("The council met on March 5th.", "5th"),
        ("It reopened on October 2nd.", "2nd"),
        ("The vote is on June 21st this year.", "21st")],
    "chicago_am_pm": [
        ("The meeting starts at 7 PM sharp.", "PM"),
        ("The shift ends at 6am on Fridays.", "am"),
        ("Doors open at 9:30 AM daily.", "AM")],
    "chicago_dollars": [
        ("The city spent 5 million dollars on it.", "5 million dollars"),
        ("A ticket costs 40 dollars now.", "40 dollars"),
        ("The deal is worth 2.5 billion dollars.", "2.5 billion dollars")],
    "chicago_possessive": [
        ("The car was Jones' car.", "Jones'"),
        ("We sat in Harris' office.", "Harris'"),
        ("It was Lewis’ idea at first.", "Lewis’")],
    "chicago_ward": [
        ("She walked towards the gate.", "towards"),
        ("Afterwards the room emptied.", "Afterwards"),
        ("The water flowed upwards into the tank.", "upwards")],
}

LEAVES = {
    "ap_one_to_nine": ["The ward has 4 percent fewer nurses.", "Route 9 was closed.",
                       "She is 7 years old."],
    "ap_ten_and_up": ["Twelve people came.", "She has 12 cats.", "Seven boats sank."],
    "ap_percent": ["Turnout reached 61%.", "The percent sign is small.",
                   "A large percentage voted."],
    "ap_no_serial_comma": ["They bought apples, pears and plums.",
                           "In March, Shaw and Ruiz met.", "Bread, she said, and milk."],
    "ap_month_with_date": ["The fire started on Oct. 17, 2003.", "It happened in October.",
                           "The vote is in March 2021."],
    "ap_no_ordinal_date": ["The council met on March 5.", "She came fifth in the race.",
                           "It was the 5th time."],
    "ap_am_pm": ["The meeting starts at 7 p.m. sharp.", "I am here.",
                 "The PM spoke at noon."],
    "ap_dollars": ["The city spent $5 million on it.", "Dollars are scarce.",
                   "The dollar fell."],
    "ap_title_after_name": ["Ana Ruiz, mayor of Eastport, spoke first.",
                            "The Mayor spoke first.", "Mayor Ana Ruiz spoke first."],
    "ap_title_before_name": ["The vote was called by Mayor Ana Ruiz.",
                             "The mayor, Ana Ruiz, spoke.", "She was a mayor in Eastport."],
    "ap_state_names": ["She moved to Salem, Oregon, last year.",
                       "Miss. Shaw arrived late.", "He lives in Tennessee."],
    "ap_us": ["U.S. troops left at dawn.", "The U.S. government agreed.",
              "Tell us the truth."],
    "ap_ward": ["She walked toward the gate.", "Afterward the room emptied.",
                "The forward moved up."],
    "ap_ages": ["The boy, 5, was found safe.", "She is 7 years old.",
                "It lasted five years."],
    "chicago_serial_comma": ["They bought apples, pears, and plums.",
                             "In March, Shaw and Ruiz met.", "Shaw and Ruiz met."],
    "chicago_zero_to_hundred": ["Nitrate levels were 14 milligrams per litre.",
                                "The shelter holds 140 dogs for 100 kennels.",
                                "The bridge opened in 1932."],
    "chicago_percent": ["The budget is up 3.1 percent.", "A percentage voted.",
                        "Percent is spelled out."],
    "chicago_dash": ["The vote—the third—failed.", "> — Valley Water Board",
                     "A well-known fact."],
    "chicago_ellipsis": ["He said nothing . . . and left.", "It ended.",
                         "The end. And then."],
    "chicago_months": ["The mill closed on September 4, 2019, in the rain.",
                       "Mar. was a typo.", "On March 3, 2020, the mill closed."],
    "chicago_no_ordinal_date": ["The council met on March 5.", "She came fifth.",
                                "It was the 5th time."],
    "chicago_am_pm": ["The meeting starts at 7 p.m. sharp.", "I am here.",
                      "The PM spoke at noon."],
    "chicago_dollars": ["The city spent $5 million on it.", "Dollars are scarce.",
                        "The dollar fell."],
    "chicago_possessive": ["Nurses' union leader Owen Price spoke.",
                           "The Smiths' house burned.", "It was Jones’s car."],
    "chicago_ward": ["She walked toward the gate.", "Afterward the room emptied.",
                     "The forward moved up."],
}


def _style(rule):
    return rule.split("_", 1)[0]


def _rule_hits(sentence, rule):
    return [f for f in hs.find(sentence, _style(rule)) if f.rule == rule]


def test_every_rule_has_its_three_and_three():
    names = {r.name for rules in hs.STYLES.values() for r in rules}
    assert names == set(FLAGS) == set(LEAVES)
    assert all(len(FLAGS[n]) == 3 and len(LEAVES[n]) == 3 for n in names)


@pytest.mark.parametrize("rule, sentence, words", [
    (rule, s, w) for rule, cases in FLAGS.items() for s, w in cases])
def test_each_rule_flags_its_three(rule, sentence, words):
    hits = _rule_hits(sentence, rule)
    assert [h.text for h in hits][:1] == [words], (rule, sentence, hits)
    h = hits[0]
    assert sentence[h.start:h.end] == words and h.fix != words
    assert h.message.startswith("AP: " if rule.startswith("ap_") else "Chicago: ")


@pytest.mark.parametrize("rule, sentence", [
    (rule, s) for rule, cases in LEAVES.items() for s in cases])
def test_each_rule_leaves_its_three(rule, sentence):
    assert _rule_hits(sentence, rule) == []


@pytest.mark.parametrize("style", ["ap", "chicago"])
def test_nothing_inside_a_quotation_is_flagged(style):
    said = ("“We had 3 trucks, 12% of the fleet, and towards 7 PM we ran out of "
            "forty dollars... on October 5th,” said Shaw.")
    found = hs.find(said, style)
    quoted = said.index("”")
    assert all(f.start > quoted for f in found), found
    straight = 'Shaw said: "We had 3 trucks and twenty men towards 7 PM."'
    assert hs.find(straight, style) == []


def test_a_fix_is_the_rules_suggestion_and_replaces_only_the_flagged_words():
    s = "The council met on January 5th at 7 PM and spent 5 million dollars."
    found = hs.find(s, "ap")
    assert [(f.text, f.fix) for f in found] == [
        ("January", "Jan."), ("5th", "5"), ("PM", "p.m."), ("5 million dollars", "$5 million")]
    out = s
    for f in reversed(found):
        out = hs.apply(out, f)
    assert out == "The council met on Jan. 5 at 7 p.m. and spent $5 million."


def test_an_unknown_or_no_style_finds_nothing():
    assert hs.find("We had 3 trucks.", "") == hs.find("We had 3 trucks.", "mla") == []


# ── Scored on the benchmark's invented articles (step 2) ────────────────

def test_the_scores_from_the_benchmark_text_are_recomputed():
    """The figures in brief 308's Outcome: 3,361 words; 29 flags, every one
    right (read by hand on 21 Dec); no rule dropped."""
    got = hs.score()
    assert got["words"] == 3361
    counts = {k: len(v) for k, v in got["rules"].items() if v}
    assert counts == {"ap_one_to_nine": 1, "ap_ten_and_up": 9, "ap_percent": 10,
                      "ap_month_with_date": 2, "ap_title_before_name": 2,
                      "chicago_zero_to_hundred": 4, "chicago_percent": 1}
    assert hs.DROPPED == set()
    # The four wrong flags found before the mends stay mended.
    every = [x for v in got["rules"].values() for x in v]
    for wrong in ("milligrams", "parts per billion", "Valley Water Board", "Nurses' union"):
        assert not any(wrong in x for x in every), wrong


# ── Stored: one key in the kind file, only when chosen ──────────────────

def _copy(tmp_path, root, name):
    shutil.copytree(root / name, tmp_path / name)
    return next((tmp_path / name).glob("*.writerproj"))


def _load(path):
    return WriterProject.load_project(str(path))


@pytest.fixture(autouse=True)
def _fresh():
    safe_store._reset_for_tests()
    pk.forget()
    pk.set_current(None)
    yield
    safe_store._reset_for_tests()
    pk.forget()
    pk.set_current(None)


def test_with_no_style_chosen_nothing_is_flagged_and_nothing_written(tmp_path):
    path = _copy(tmp_path, BEFORE_Z, "journalism")
    p = _load(path)
    kind_file = pk.kind_path(p)
    before = kind_file.read_bytes()

    class Rules:
        project = p
        _style_cache: dict = {}
    kinds, style = hs.split(Rules, {"house_style", "passive"})
    assert kinds == {"passive"} and style == ""
    assert hs.chosen(p) == "" and hs.offered(p)
    assert hs.choose(p, None)                       # None with none chosen: nothing to do
    assert kind_file.read_bytes() == before


def test_a_style_chosen_then_none_leaves_the_kind_file_as_it_was(tmp_path):
    p = _load(_copy(tmp_path, BEFORE_Z, "journalism"))
    kind_file = pk.kind_path(p)
    before = kind_file.read_bytes()
    assert hs.choose(p, "ap") and hs.chosen(p) == "ap"
    assert b'"house_style": "ap"' in kind_file.read_bytes()
    assert hs.choose(p, "chicago") and hs.chosen(p) == "chicago"
    assert hs.choose(p, None) and hs.chosen(p) == ""
    assert kind_file.read_bytes() == before


def test_a_style_this_version_does_not_know_is_kept_and_not_run(tmp_path):
    p = _load(_copy(tmp_path, BEFORE_Z, "journalism"))
    from src.data import runtime
    runtime._update(p, lambda d: d.__setitem__("house_style", "guardian"))
    assert hs.chosen(p) == ""
    assert runtime.load(p)["house_style"] == "guardian"
    assert not hs.choose(p, "guardian")             # never written by this version


def test_a_novel_is_not_offered_and_a_stored_choice_does_nothing(tmp_path):
    p = _load(_copy(tmp_path, BEFORE_J, "novel_plain"))
    assert not hs.offered(p) and hs.chosen(p) == ""

    class Rules:
        project = p
    assert hs.split(Rules, {"house_style"}) == (set(), "")


def test_it_is_off_by_default_in_every_kind():
    from src.utils.style_checks import DEFAULT_KINDS, KINDS
    assert "house_style" in KINDS and KINDS["house_style"][0] == "House style"
    assert "house_style" not in DEFAULT_KINDS
    for kind in pk.CHECKS:
        assert "house_style" not in pk.CHECKS[kind].get("style_on", frozenset())


def test_both_themes_have_its_colour():
    from src.ui import theme
    for tokens in (theme.LIGHT, theme.NOCTURNE):
        assert re.fullmatch(r"#[0-9a-f]{6}", tokens["kind-house-style"])
    assert theme.LIGHT["kind-house-style"] != theme.NOCTURNE["kind-house-style"]


@pytest.mark.parametrize("root, name", FROM_BEFORE)
def test_the_six_from_before_open_save_and_reopen_byte_for_byte(tmp_path, root, name):
    path = _copy(tmp_path, root, name)
    folder = path.parent

    def files():
        return {f.relative_to(folder): f.read_bytes() for f in folder.rglob("*")
                if f.is_file() and not f.name.endswith(".writerproj")}

    def project_file():
        return re.sub(rb'(?m)^  "updated_at": "[^"]*",?\n', b"", path.read_bytes())

    p = _load(path)
    p.save_project(str(path))
    settled, side = project_file(), files()
    p = _load(path)
    assert hs.chosen(p) == ""
    p.save_project(str(path))
    assert project_file() == settled and files() == side
    assert not any(b"house_style" in v for v in files().values())


def test_the_kept_marks_key_changes_only_once_a_style_is_chosen(tmp_path):
    from src.utils import kept_marks
    p = _load(_copy(tmp_path, BEFORE_Z, "journalism"))

    class HL:
        project = p
    parts = kept_marks.stamp_parts(HL)
    assert "house_style" not in parts
    hs.choose(p, "ap")
    assert kept_marks.stamp_parts(HL)["house_style"] == "ap"
    assert "utils/house_style.py" in kept_marks.SOURCES


# ── On screen ──────────────────────────────────────────────────────────

@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def _bare(tmp_path, kind):
    p = WriterProject(name="Water Rights", manuscript=Manuscript(title="Water Rights"))
    p.project_path = str(tmp_path / f"{kind}.writerproj")
    ch = Chapter(id="c1", number=1, title="Reservoir", folder_root=p.manuscript.folder_root)
    ch.content = "The council met on January 5th and hired 3 lawyers.\n"
    p.manuscript.chapters.append(ch)
    pk.set_kind(p, kind)
    return p


@pytest.mark.parametrize("kind, shown", [("novel", False), ("journalism", True),
                                         ("editorial_series", True), ("podcast", True)])
def test_the_chooser_is_on_every_profile_but_a_novels(app, tmp_path, kind, shown):
    from src.ui.prose_profile_widget import ProseProfileWidget
    w = ProseProfileWidget()
    try:
        w.set_project(_bare(tmp_path, kind))
        row = w.checks_row
        assert row.house_box.isVisibleTo(w) is shown
        assert [row.house_box.itemText(i) for i in range(row.house_box.count())] == \
            ["None", "AP", "Chicago"]
        assert row.house_box.currentText() == "None"
        assert "Not the whole stylebook." in row.house_box.toolTip()
    finally:
        w.close()
        w.deleteLater()


def test_choosing_ap_stores_it_and_ticks_the_check_none_takes_both_away(app, tmp_path):
    from src.data import check_switches
    from src.ui.prose_profile_widget import ProseProfileWidget
    p = _bare(tmp_path, "journalism")
    w = ProseProfileWidget()
    try:
        w.set_project(p)
        box = w.checks_row.house_box
        box.setCurrentIndex(box.findText("AP"))
        assert hs.chosen(p) == "ap" and "house_style" in check_switches.resolve(p)[0]
        box.setCurrentIndex(box.findText("None"))
        assert hs.chosen(p) == "" and "house_style" not in check_switches.resolve(p)[0]
    finally:
        w.close()
        w.deleteLater()


def test_the_editor_draws_the_flag_with_its_fix_and_the_fix_is_one_undo(app, tmp_path,
                                                                        monkeypatch):
    from PyQt6.QtCore import QEvent
    from PyQt6.QtGui import QTextCursor
    from src.ui import background
    from src.ui.manuscript_editor import ManuscriptEditor
    from src.utils.proofing import LanguageToolEngine
    monkeypatch.setattr(LanguageToolEngine, "ensure_started", lambda self: False)
    p = _bare(tmp_path, "journalism")
    hs.choose(p, "ap")
    pk.set_current(p)
    me = ManuscriptEditor()
    try:
        me.resize(1300, 800)
        me.set_project(p)
        me.load_manuscript(p.manuscript)
        me.open_chapter("c1")
        ce = me.current_chapter_editor
        hl = ce.editor.writing_highlighter
        hl.set_style_kinds(set(hl._style_kinds) | {"house_style"})
        issues = hl.style_issues_for(ce.editor.toPlainText().split("\n")[0])
        mine = [i for i in issues if i.kind == "house_style"]
        assert [(i.text, i.suggestions) for i in mine] == [
            ("January", ["Jan."]), ("5th", ["5"]), ("3", ["three"])]
        assert "the basics, not the stylebook" in mine[0].message
        before = ce.editor.toPlainText()
        i = before.index("5th")
        cur = QTextCursor(ce.editor.document())
        cur.setPosition(i)
        cur.setPosition(i + 3, QTextCursor.MoveMode.KeepAnchor)
        ce.editor._apply_fix(cur, "5", None)
        assert ce.editor.toPlainText() == before.replace("5th", "5", 1)
        ce.editor.undo()
        assert ce.editor.toPlainText() == before
    finally:
        me.close()
        me.deleteLater()
        background.wait_all(10000)
        app.processEvents()
        app.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)


@pytest.mark.parametrize("kind, shown", [("novel", False), ("journalism", True)])
def test_the_menu_lists_it_for_every_kind_but_a_novel(app, tmp_path, kind, shown,
                                                      monkeypatch):
    from PyQt6.QtCore import QEvent
    from src.ui import background
    from src.ui.manuscript_editor import ManuscriptEditor
    from src.utils.proofing import LanguageToolEngine
    monkeypatch.setattr(LanguageToolEngine, "ensure_started", lambda self: False)
    p = _bare(tmp_path, kind)
    pk.set_current(p)
    me = ManuscriptEditor()
    try:
        me.set_project(p)
        me.load_manuscript(p.manuscript)
        me.open_chapter("c1")
        ce = me.current_chapter_editor
        sub = next(a.menu() for a in ce.checks_menu.actions()
                   if a.menu() is not None and a.text() == "Style checks")
        sub.aboutToShow.emit()
        act = ce._style_check_actions["house_style"]
        assert act.isVisible() is shown and not act.isChecked()
        if shown:
            assert "Prose Profile ▸ Checks" in act.toolTip()
    finally:
        me.close()
        me.deleteLater()
        background.wait_all(10000)
        app.processEvents()
        app.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)
