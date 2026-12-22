"""Z.18: the sweep of phase Z (docs/publishing/articles_and_papers.md; the
brief 316-Z.18).

Only what no other test proves. Each danger's own tests are named in
``DANGERS`` and checked to be there; that a Novel's prompts, counts and
files, the size sweep, the search's score and the words on each kind's
screens are as they should be is proved by the files named in ``STEPS``.
What is added here goes across the pieces: a Novel's menus walked, the two
true stories from before the phase with the whole frame used, a sample of
each kind holding everything the phase stores (its pages and exports
searched, the safety check, an older copy of the app), and every list of
kinds that leaves Academic writing out.

Written 21 December 2026, after the full suite; not run yet, due in the next
test round. ``test_an_off_the_record_reference_is_not_named_in_the_bib_file``
is expected to fail until ``bib_files.write_bib`` is mended (brief 316's
Outcome; checklist section 3, Z.18 (e)).

Invented text only (``kind_samples``, the fixtures saved before the phase);
``tmp_path``; no model. The older copy's test runs when
``WRITINGAID_CODE_BEFORE_Z`` names a folder holding the code of 863faac
(``git archive 863faac | tar -x -C <folder>`` reads git and changes
nothing); without it the test is skipped and says why."""

from __future__ import annotations

import ast
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parent.parent
for _folder in (ROOT / "tests", ROOT / "scripts"):
    if str(_folder) not in sys.path:
        sys.path.insert(0, str(_folder))

import kind_samples as ks  # noqa: E402
from test_layout_capabilities import app, lc, main_window  # noqa: E402,F401
from src.data import citations as cit  # noqa: E402
from src.data import interviews as iv  # noqa: E402
from src.data import part_forms as pf  # noqa: E402
from src.data import references as refs  # noqa: E402
from src.data import runtime  # noqa: E402
from src.data import safe_store  # noqa: E402
from src.data import source_links as sl  # noqa: E402
from src.data import sources_store as sources  # noqa: E402
from src.data import submission_store as package  # noqa: E402
from src.models import project_kind as pk  # noqa: E402
from src.models.project import WriterProject  # noqa: E402
from src.utils import house_style  # noqa: E402

BEFORE_Z = ROOT / "tests" / "fixtures" / "before_phase_z"
TRUE_STORIES = ("journalism", "editorial_series", "academic")


@pytest.fixture(autouse=True)
def _fresh():
    def forget():
        safe_store._reset_for_tests()
        iv._reset_for_tests()
        pk.forget()
        pk.set_current(None)
    forget()
    yield
    forget()


# ── 1. Each danger has its test, and each step the brief names ─────────

DANGERS = {
    "1 a fact never reported": [
        "test_reporting_drafts.py::test_a_draft_that_adds_and_changes_is_listed_each_with_its_kind",
        "test_not_in_reporting.py::test_each_thing_added_is_found_with_its_kind_and_place"],
    "2 a quote changed": [
        "test_not_in_reporting.py::test_a_quotation_word_for_word_and_changed"],
    "3 a reference invented": [
        "test_section_drafts.py::test_a_citation_not_in_the_cards_is_listed",
        "test_section_drafts.py::test_a_taken_draft_links_the_matching_mark_and_adds_no_source"],
    "4 something private": [
        "test_reporting_drafts.py::test_nothing_private_reaches_a_drafting_prompt",
        "test_article_drafts.py::test_nothing_private_is_in_either_request_or_the_pitch",
        "test_paper_package.py::test_private_details_never_reach_the_request",
        "test_phase_x.py::test_nothing_private_in_any_request_or_printed_line",
        "test_interviews.py::test_no_model_or_export_module_reads_the_interviews",
        "test_interviews.py::test_the_interview_is_in_no_prompt_and_no_export",
        "test_references.py::test_no_model_code_reads_the_references_or_a_file_brought_in",
        "test_paper_export.py::test_private_fields_and_an_interview_are_in_no_format",
        "test_preview_paper.py::test_nothing_private_is_drawn",
        "test_bib_files.py::test_written_out_never_holds_reach_or_notes"],
    "5 a Novel changes": [
        "test_form_prompts.py::test_a_novel_is_never_told_a_form",
        "test_part_forms.py::test_a_novel_is_offered_no_form_and_none_is_stored",
        "test_interviews.py::test_a_novel_never_has_the_file"],
    "6 a Journalism project from before changes": [
        "test_part_forms.py::test_a_project_from_before_opens_saves_and_reopens_byte_for_byte",
        "test_reporting_drafts.py::test_a_novel_and_an_article_with_no_form_are_byte_for_byte_as_before"],
    "7 a prompt outgrows a small window": [
        "test_form_prompts.py::test_no_forms_line_is_longer_than_the_line_it_replaces",
        "test_form_prompts.py::test_fits_baseline_is_still_empty",
        "test_every_task_fits.py::test_task_fits",
        "test_paper_package.py::test_the_request_fits_the_smallest_window"],
    "8 an opinion read as a finding": [
        "test_objections.py::test_the_card_is_a_note_and_the_scorecard_is_not_touched"],
    "9 a citation's link lost": [
        "test_citations.py::test_a_locator_typed_into_a_mark_keeps_the_link_through_a_save_and_a_reopen",
        "test_citations.py::test_a_mark_edited_past_reading_is_left_and_listed"],
    "10 the reference list wrong unseen": [
        "test_citation_styles.py::test_apa7_entries", "test_citation_styles.py::test_mla9_entries",
        "test_citation_styles.py::test_chicago_entries", "test_citation_styles.py::test_ieee_entries",
        "test_citation_styles.py::test_what_is_not_covered_is_listed"],
    "11 the interviews left behind": [
        "test_interviews.py::test_save_as_carries_the_interview_and_the_sources_list",
        "test_interviews.py::test_a_checkpoint_holds_the_file",
        "test_interviews.py::"
        "test_adding_a_project_as_a_subproject_leaves_its_interviews_behind_and_says_so"],
    "11b references doubled or lost": [
        "test_bib_files.py::test_brought_in_twice_the_second_adds_nothing",
        "test_bib_files.py::test_read_bib_reads_twenty_and_reports_the_broken_one_with_its_line"],
    "12 an older copy of the app": [
        "test_academic_kind.py::test_an_older_copy_of_the_app_opens_saves_and_loses_nothing",
        "test_references.py::test_an_older_copy_renames_a_reference_and_keeps_every_detail"],
    "13 a list of kinds": ["test_academic_kind.py::test_its_lists_of_kinds"],
    "13b Reference in another kind": [
        "test_source_words.py::test_every_text_comes_back_unchanged_for_the_five_other_kinds"],
    "14 house style flags fiction": [
        "test_house_style.py::test_a_novel_is_not_offered_and_a_stored_choice_does_nothing",
        "test_house_style.py::test_it_is_off_by_default_in_every_kind"],
}
STEPS = {                      # the brief's steps that other files hold whole
    "2 a Novel's counts, and 8 each kind's": [
        "test_kind_sweep.py::"
        "test_each_kinds_counts_stay_at_their_recorded_figures_and_a_novel_is_unchanged"],
    "2 a Novel's prompts": [
        "test_genre_prompt.py::", "test_x12_prompts.py::", "test_x13_prompts.py::"],
    "7 the search's score": ["test_retrieval_score.py::"],
    "9 words": [
        "test_kind_sweep.py::"
        "test_every_main_screen_of_each_kind_fits_1024_by_600_with_no_novel_word_left"],
}


def test_each_dangers_test_is_there():
    known = {}
    for name, tests in {**DANGERS, **STEPS}.items():
        assert tests, name
        for one in tests:
            file, _, function = one.partition("::")
            if file not in known:
                tree = ast.parse((ROOT / "tests" / file).read_text(encoding="utf-8"))
                known[file] = {n.name for n in tree.body if isinstance(n, ast.FunctionDef)}
            assert (function in known[file]) if function else \
                any(n.startswith("test_") for n in known[file]), (name, one)


# ── 2. A Novel's menus hold nothing of the phase ───────────────────────

def _bare(text) -> str:
    return lc._plain(str(text).replace("&", "")).rstrip("…").strip()


def _of_the_phase():
    """The phase's own entries and controls, by the words the app gives them."""
    from src.ai import objections, paper_package
    from src.ui import (card_references, citation_ui, interview_ui, part_form_ui, paper_sets,
                        reference_details)
    from src.utils import overclaim
    return {_bare(t) for t in (
        part_form_ui.FORM_MENU, citation_ui.BUTTON, citation_ui.STYLE_LABEL, "Cite",
        objections.TITLE, objections.REVIEWER_TITLE, interview_ui.ENTRY,
        reference_details.BRING_IN, reference_details.WRITE_OUT, card_references.ENTRY,
        house_style.LABEL, overclaim.LABEL, paper_package.NAME, paper_sets.MENU, "Export Paper")}


def _settle(app, n=4):  # noqa: F811
    from src.ui import background
    for _ in range(n):
        background.wait_all(10000)
        app.processEvents()


def _text_menu(ce):
    """The page's right-click with words chosen, read as it opens."""
    from PyQt6.QtWidgets import QMenu
    seen, real = [], QMenu.exec
    QMenu.exec = lambda self, *a, **k: seen.extend(p for p, _a in lc.entries(self))
    try:
        cur = ce.editor.textCursor()
        cur.setPosition(0)
        cur.setPosition(12, cur.MoveMode.KeepAnchor)
        ce.editor.setTextCursor(cur)
        ce._show_context_menu(ce.editor.cursorRect().center())
    finally:
        QMenu.exec = real
    assert seen                                                # it was read
    return seen


def _everything_offered(app, win):  # noqa: F811
    """The bare words of every entry of every menu within reach (the menu bar,
    a drawn button's, each right-click) and of every button, label and
    chooser drawn, each screen shown once first."""
    from PyQt6.QtWidgets import QAbstractButton, QComboBox, QLabel, QListWidget
    from src.ui import screen_groups
    for unit in list(win.screen_groups.screens.values()):
        screen_groups.show(win, unit.content)
        _settle(app, 2)
    lc.open_part(win, None)
    out, look = set(), lc.Look(win)
    for a in win.menuBar().actions():
        out |= {_bare(w) for path, _a in lc.entries(a.menu()) for w in path}
    for make in lc._right_clicks(win).values():
        made = make()
        out |= {_bare(w) for line in lc._menu_words(made) for w in line.split(" ▸ ")}
        if hasattr(made, "deleteLater"):
            made.deleteLater()
    out |= {_bare(w) for path in _text_menu(win.manuscript_editor.current_chapter_editor)
            for w in path}
    for b in lc.found(win, QAbstractButton):
        if look.drawn(b):
            out.add(_bare(lc._said(b)))
            out |= {_bare(w) for path, _a in lc.entries(lc._menu_of(b)) for w in path}
    for w in lc.found(win, QLabel):
        if look.drawn(w):
            out.add(_bare(w.text()))
    for w in lc.found(win, QComboBox):
        if look.drawn(w):
            out |= {_bare(w.itemText(i)) for i in range(w.count())}
    for w in lc.found(win, QListWidget):
        if look.drawn(w):
            out |= {_bare(w.item(i).text()) for i in range(w.count())}
    return out


@pytest.mark.parametrize("kind", ["novel", "academic"])
def test_a_novels_menus_and_choosers_hold_nothing_of_the_phase(app, main_window, tmp_path,  # noqa: F811
                                                               kind):
    """The paper is walked too, so that finding nothing in a Novel means
    something."""
    win = main_window
    win.current_project = ks.build(kind, tmp_path / kind)
    win._load_project_into_ui()
    _settle(app)
    lc.open_part(win, None)
    here = _everything_offered(app, win) & _of_the_phase()
    if kind == "novel":
        assert here == set()
    else:
        assert {"form", "citation", "export paper", "house style"} <= here


# ── 3. From before, with the whole frame used ──────────────────────────

@pytest.mark.parametrize("name", ["journalism", "editorial_series"])
def test_a_true_story_from_before_is_the_same_after_everything_is_used(app, main_window,  # noqa: F811
                                                                       tmp_path, name):
    """Phase E's sweep does this for the fixtures of phase J; these are the
    two kinds phase Z changed, saved before it. Settled by one opening and
    save, then every row, menu, panel tab and look used, and saved: every
    file as it was, and nothing of the phase written."""
    import folder_compare as fc
    import test_phase_e_sweep as e11
    from src.ui import screen_groups
    win = main_window
    shutil.copytree(BEFORE_Z / name, tmp_path / name)
    path = next((tmp_path / name).glob("*.writerproj"))

    def files():
        return {re.sub(r"backup_\d{8}_\d{6}", "backup_<time>", k): v
                for k, v in fc.snapshot(path.parent, unstamped=True).items()}

    p = e11._open(app, win, path)
    screen_groups.show(win, win.grader_widget)                 # Revise writes what it read
    e11._settle(app)
    screen_groups.show(win, win.manuscript_editor)
    for scope in [*[s.id for s in p.subprojects], None]:
        win.manuscript_editor.switch_subproject(scope)
        e11._settle(app)
    win._save_to_path(str(path))
    e11._settle(app)
    raw, before = e11._unstamped(path), files()

    p = e11._open(app, win, path)
    texts = [(s, c.id, c.content) for s, ms in p.iter_manuscripts() for c in ms.chapters]
    for scope in [*[s.id for s in p.subprojects], None]:
        win.manuscript_editor.switch_subproject(scope)
        e11._settle(app)
        e11._use_the_frame(app, win)
    win._save_to_path(str(path))
    e11._settle(app)
    assert e11._unstamped(path) == raw
    made = fc.diff(before, files())
    assert made.removed == [] and e11._only_readings(made.added + made.changed), made
    stored = runtime.load(p)
    assert not {"forms", "part_targets", house_style.KEY, cit.STYLE_KEY} & set(stored)
    assert not iv.path(p).exists()
    again = WriterProject.load_project(str(path))
    assert [(s, c.id, c.content) for s, ms in again.iter_manuscripts()
            for c in ms.chapters] == texts


# ── A sample holding everything the phase stores ───────────────────────

TURN = "The harbourmaster kept a second ledger under the floorboards of the shed by the quay."
PICKED = "We were told it was routine."
PRIVATE = {
    "how to reach a source": "ring the quayside box 0161 555 0177",
    "a source's notes": "PLANTED-NOTE met behind the ropeworks",
    "an off-the-record name": "Imogen Valecourt",
    "an interview's sentence": TURN,
    "a person's own field": "PLANTED-PERSON owes money to the chandler",
    "a reference's own note": "PLANTED-EXTRA from the reference manager",
}
HELD = "The meeting ended early."


def _everything(folder, kind):
    """``kind``'s sample with a form, a length, a house style, a citation
    style, a reference's details, an interview with a picked quote, the
    package's documents, a person's fields, and a link to a source off the
    record; saved."""
    from src.ai import article_drafts, article_package, paper_package
    from src.data import people_timeline
    p = ks.build(kind, folder)                                 # forms, sources, links
    pk.set_current(p)
    assert pf.set_part_target(p, "c1", 300, 700) and house_style.choose(p, "ap")
    if kind == "academic":
        assert cit.choose(p, "ieee")
        documents = [("main", paper_package.TITLE, "Water and Votes"),
                     ("main", paper_package.AUTHORS, "Ann Writer, Ashford University"),
                     ("main", paper_package.ABSTRACT, "We studied levels."),
                     ("main", paper_package.KEYWORDS, "reservoirs, drought")]
    else:
        scope = package.chapter_scope("c1")
        documents = [(scope, article_package.HEADLINE, "Who sold the water"),
                     (scope, article_drafts.PITCH, "Pitch: Who sold the water")]
    for scope, doc, text in documents:
        assert package.set_text(p, scope, doc, text)
    told = sources.add(p, "Rosa Lindqvist", reach=PRIVATE["how to reach a source"],
                       notes=PRIVATE["a source's notes"])
    hidden = sources.add(p, PRIVATE["an off-the-record name"], about="Works at the quay",
                         on_record=False, notes=PRIVATE["a source's notes"])
    study = sources.add(p, "Quay 2025", kind="article")
    assert refs.set_details(p, study["id"], authors=[{"family": "Quay", "given": "A."}],
                            year="2025", title="Quays and councils",
                            extra={"note": PRIVATE["a reference's own note"]})
    assert iv.bring_in(p, told["id"], {"name": "rosa.txt", "format": "txt", "picked": [], "paras": [
        {"who": "ROSA", "at": 1.0, "text": PICKED}, {"who": "ROSA", "at": 9.0, "text": TURN}]})
    assert iv.pick(p, told["id"], PICKED, "ROSA")
    people_timeline.set_person(p, "walt", role=PRIVATE["a person's own field"])
    ch = p.manuscript.chapters[0]
    ch.content = ch.content.rstrip() + f"\n{HELD}\n"
    sl.make(ch, hidden, HELD, sl.line_of(ch.content, ch.content.index(HELD)))
    p.save_project(p.project_path)
    return p


def _side(p):
    """The files beside the project that the phase stores in, as read."""
    folder, stem = Path(p.project_path).parent, Path(p.project_path).stem
    return {name: json.loads((folder / f"{stem}.{name}.json").read_text(encoding="utf-8"))
            for name in ("kind", "sources", "interviews", "submission")}


def _leaks(text):
    return sorted(what for what, value in PRIVATE.items() if value in text)


# ── 5. Nothing private in any page or export of a full sample ──────────

@pytest.mark.parametrize("kind", TRUE_STORIES)
def test_nothing_private_in_any_look_of_the_preview(tmp_path, kind):
    from src.export import preview_pages as pages
    p = _everything(tmp_path / kind, kind)
    for look in pages.looks(p, None):
        for ch in p.manuscript.chapters:
            html = pages.page(p, None, ch, look.key).html
            assert html and _leaks(html) == [], (look.key, ch.id)


@pytest.mark.parametrize("fmt", ["md", "html", "docx"])
@pytest.mark.parametrize("kind", TRUE_STORIES)
def test_nothing_private_in_any_export(tmp_path, kind, fmt):
    from src.data import article_sources
    from src.export import article_export, paper_export
    p = _everything(tmp_path / kind, kind)
    out = tmp_path / f"out.{fmt}"
    code = paper_export if kind == "academic" else article_export
    assert code.export(p, p.manuscript, str(out), fmt, sources=article_sources.public_sources(p))
    if fmt == "docx":
        from docx import Document
        text = "\n".join(par.text for par in Document(str(out)).paragraphs)
    else:
        text = out.read_text(encoding="utf-8")
    assert HELD in text and _leaks(text) == []


def test_an_off_the_record_reference_is_not_named_in_the_bib_file(tmp_path):
    """The brief's step 5 names the ``.bib`` file written out. How to reach a
    source and its notes are left out (``test_bib_files.py``); an
    off-the-record name must be too, with details and without."""
    from src.data import bib_files
    p = ks.build("academic", tmp_path / "paper")
    hidden = PRIVATE["an off-the-record name"]
    sources.add(p, hidden, kind="report", on_record=False)
    memo = sources.add(p, "A memo", kind="report", on_record=False)
    refs.set_details(p, memo["id"], authors=[{"literal": hidden}], year="2025", title="A memo")
    text = bib_files.write_bib(sources.sources(p))
    assert "Reservoir levels in small towns" in text           # the paper's own are there
    assert hidden not in text


# ── 11. The safety check on a full sample ──────────────────────────────

@pytest.mark.parametrize("kind", TRUE_STORIES)
def test_the_safety_check_passes_with_everything_stored_and_prints_nothing_private(tmp_path, kind,
                                                                                   capsys):
    import check_project_safety as cps
    p = _everything(tmp_path / kind, kind)
    before = _side(p)
    capsys.readouterr()
    ok = cps.check(Path(p.project_path))
    out = capsys.readouterr().out
    assert ok, out
    assert "interviews.json: 1 interview(s)" in out and _leaks(out) == []
    assert _side(p) == before


# ── 4. An older copy of the app, with everything stored ────────────────

OLD = os.environ.get("WRITINGAID_CODE_BEFORE_Z", "")
OPEN_AND_SAVE = r'''
import sys
sys.path.insert(0, sys.argv[1])
from src.models.project import WriterProject
p = WriterProject.load_project(sys.argv[2])
p.save_project(sys.argv[2])
'''


@pytest.mark.skipif(not (OLD and (Path(OLD) / "src" / "models" / "project_kind.py").exists()),
                    reason="the code from before phase Z is not unpacked "
                           "(set WRITINGAID_CODE_BEFORE_Z to the folder git archive made)")
@pytest.mark.parametrize("kind", TRUE_STORIES)
def test_an_older_copy_loses_nothing_of_everything_the_phase_stores(tmp_path, kind):
    p = _everything(tmp_path / kind, kind)
    before = _side(p)
    texts = [(c.id, c.content, [(a.id, a.content) for a in c.annotations if sl.is_link(a)])
             for c in p.manuscript.chapters]
    (tmp_path / "home").mkdir()
    env = dict(os.environ, HOME=str(tmp_path / "home"), QT_QPA_PLATFORM="offscreen")
    got = subprocess.run([sys.executable, "-c", OPEN_AND_SAVE, OLD, p.project_path], cwd=OLD,
                         env=env, capture_output=True, text=True, timeout=300)
    assert got.returncode == 0, got.stderr
    assert _side(p) == before                                  # the interviews file among them
    safe_store._reset_for_tests()
    iv._reset_for_tests()
    pk.forget()
    again = WriterProject.load_project(p.project_path)
    assert pk.kind_of(again) == kind
    assert [(c.id, c.content, [(a.id, a.content) for a in c.annotations if sl.is_link(a)])
            for c in again.manuscript.chapters] == texts


# ── 10. Every list of kinds that leaves Academic writing out ───────────

# file → why a paper is not in its list (Z.11's table; read again on 21 Dec).
WITHOUT_A_PAPER = {
    "src/ai/article_package.py": "a paper has a package of its own (paper_package)",
    "src/ai/companion_kind.py": "the kinds whose own name says the work; a paper is called a paper by its manuscript word (S.19)",
    "src/ai/hook_report.py": "a paper's report is Form, not Lede & Kicker (Z.16)",
    "src/ai/media_package.py": "the names of the two spoken kinds; its KINDS has the paper's",
    "src/ai/prose_snapshot.py": "the article's rows",
    "src/data/guest_sheet.py": "spoken kinds have guests",
    "src/data/pacing_map.py": "spoken kinds have a pacing map",
    "src/data/part_forms.py": "the op-ed's kinds",
    "src/data/script_columns.py": "spoken kinds have a script",
    "src/data/series_status.py": "a paper reads Recorded, not Filed",
}


def test_each_list_of_kinds_without_academic_writing_is_explained():
    """A list, set, tuple or dictionary in ``src/`` that writes out two or
    more of the other kinds and not the sixth. (A list made of names, such as
    ``(VIDEO, PODCAST)``, is found where the names are given their values.)"""
    others = set(pk.ORDER) - {"novel", "academic"}
    found = set()
    for f in sorted((ROOT / "src").rglob("*.py")):
        for node in ast.walk(ast.parse(f.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Dict):
                parts = node.keys
            elif isinstance(node, (ast.List, ast.Set, ast.Tuple)):
                parts = node.elts
            else:
                continue
            said = {x.value for x in parts if isinstance(x, ast.Constant)
                    and isinstance(x.value, str)}
            if len(said & others) > 1 and "academic" not in said:
                found.add(f.relative_to(ROOT).as_posix())
    assert found == set(WITHOUT_A_PAPER)
