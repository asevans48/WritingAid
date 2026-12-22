"""Z.1: the form a part takes, and how it is held (articles_and_papers.md).

Written first; run in Z.18 (phase Z: built first, tested after). Invented
text only; copies of the projects saved before phase Z
(tests/fixtures/before_phase_z) and before phase J in scratch folders. No
Qt, no model."""

from __future__ import annotations

import json
import os
import re
import shutil
import sys
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parent.parent
BEFORE_Z = ROOT / "tests" / "fixtures" / "before_phase_z"
BEFORE_J = ROOT / "tests" / "fixtures" / "before_phase_j"
FIXTURES = ([(BEFORE_Z, n) for n in ("journalism", "editorial_series")]
            + [(BEFORE_J, n) for n in ("novel_plain", "novel_novellas", "podcast", "hybrid")])

from src.data import part_forms as pf  # noqa: E402
from src.data import runtime  # noqa: E402
from src.data import safe_store  # noqa: E402
from src.models import project_kind as pk  # noqa: E402
from src.models.project import WriterProject  # noqa: E402


@pytest.fixture(autouse=True)
def _quiet_store():
    safe_store._reset_for_tests()
    pk.forget()
    pk.set_current(None)
    yield
    safe_store._reset_for_tests()
    pk.forget()
    pk.set_current(None)


def _copy(tmp_path, root, name):
    shutil.copytree(root / name, tmp_path / name)
    return next((tmp_path / name).glob("*.writerproj"))


def _load(path):
    return WriterProject.load_project(str(path))


def _unstamped(path):
    data = re.sub(rb'(?m)^  "updated_at": "[^"]*",?\n', b"", Path(path).read_bytes())
    return re.sub(rb'"last_updated": "[^"]*"', b'"last_updated": ""', data)


def _files(folder):
    return {str(p.relative_to(folder)): p.read_bytes()
            for p in sorted(Path(folder).rglob("*")) if p.is_file() and p.suffix != ".writerproj"}


def _journalism(tmp_path):
    return _load(_copy(tmp_path, BEFORE_Z, "journalism"))


# ── The table ──────────────────────────────────────────────────────────

@pytest.mark.parametrize("key", sorted(pf.FORMS))
def test_every_form_is_whole(key):
    f = pf.FORMS[key]
    assert f.key == key and f.label and f.about
    assert len(f.outline) >= 3 and all(t and what for t, what in f.outline)
    assert f.words[0] < f.words[1]
    assert len(f.form_line.split()) <= 30
    assert f.kinds and not set(f.kinds) & {"novel", "video_series", "podcast"}


def test_who_argues_and_who_says_i():
    for key in ("op_ed", "column", "essay"):
        assert pf.FORMS[key].argues and pf.FORMS[key].first_person
    for key in ("news", "explainer"):
        assert not pf.FORMS[key].first_person


def test_each_kind_offers_its_forms_and_a_novel_none():
    assert [f.key for f in pf.forms_for("journalism")] == ["news", "feature", "explainer", "op_ed"]
    assert [f.key for f in pf.forms_for("editorial_series")] == ["op_ed", "column", "essay"]
    for kind in ("novel", "video_series", "podcast"):
        assert pf.forms_for(kind) == ()
    # "academic" is in the table; it answers once the kind is known (Z.11).
    assert any(pf.ACADEMIC in f.kinds for f in pf.FORMS.values())
    assert pf.forms_for(pf.ACADEMIC) == (() if pf.ACADEMIC not in pk.KINDS else
                                         tuple(f for f in pf.FORMS.values() if pf.ACADEMIC in f.kinds))


def test_the_starting_sets_name_forms_of_a_paper():
    assert set(pf.SETS) == {"research_paper", "literature_review", "essay"}
    for s in pf.SETS.values():
        assert s.label and s.about and s.forms
        assert all(pf.ACADEMIC in pf.FORMS[k].kinds for k in s.forms)


# ── A project from before: nothing changes ─────────────────────────────

@pytest.mark.parametrize("root,name", FIXTURES, ids=[n for _, n in FIXTURES])
def test_a_project_from_before_reads_no_form_and_the_same_length(tmp_path, root, name):
    p = _load(_copy(tmp_path, root, name))
    for scope, ch in p.all_chapters():
        assert pf.form_of(p, ch) is None
        with pk.as_manuscript(p, scope):
            assert pf.target_for(p, ch) == runtime.target(p, runtime.CHAPTER)
    assert pf.fingerprint(p) == ""


@pytest.mark.parametrize("root,name", FIXTURES, ids=[n for _, n in FIXTURES])
def test_a_project_from_before_opens_saves_and_reopens_byte_for_byte(tmp_path, root, name):
    path = _copy(tmp_path, root, name)
    p = _load(path)
    p.save_project(str(path))      # settled: any app's first save fills word counts and the path
    raw, side = _unstamped(path), _files(path.parent)
    p = _load(path)
    for _scope, ch in p.all_chapters():                # looked at, not chosen
        pf.form_of(p, ch)
        pf.target_for(p, ch)
    p.save_project(str(path))
    p = _load(path)
    p.save_project(str(path))
    assert _unstamped(path) == raw
    assert _files(path.parent) == side


def test_a_novel_is_offered_no_form_and_none_is_stored(tmp_path):
    p = _load(_copy(tmp_path, BEFORE_J, "novel_plain"))
    kind_file = pk.kind_path(p)
    assert not pf.offers(p)
    assert not pf.set_form(p, "c1", "news")
    assert not pf.set_part_target(p, "c1", 400, 800)
    assert not kind_file.exists()


# ── Nothing written until the writer chooses ───────────────────────────

def test_nothing_is_written_until_a_form_or_a_length_is_set(tmp_path):
    p = _journalism(tmp_path)
    kind_file = pk.kind_path(p)
    before, stamp = kind_file.read_bytes(), kind_file.stat().st_mtime_ns
    for _scope, ch in p.all_chapters():
        pf.form_of(p, ch)
        pf.target_for(p, ch)
    pf.fingerprint(p)
    p.save_project(p.project_path)
    assert kind_file.read_bytes() == before and kind_file.stat().st_mtime_ns == stamp


def test_no_kind_file_is_made_to_store_nothing(tmp_path):
    p = _journalism(tmp_path)
    kind_file = pk.kind_path(p)
    kind_file.unlink()
    runtime._cache.clear()
    assert not pf.set_form(p, "c1", None)
    assert not pf.set_part_target(p, "c1", None, None)
    assert not kind_file.exists()


def test_a_form_set_read_and_taken_away_leaves_the_file_as_it_was(tmp_path):
    p = _journalism(tmp_path)
    kind_file = pk.kind_path(p)
    before = kind_file.read_bytes()
    assert pf.set_form(p, "c1", "op_ed")
    assert pf.form_of(p, "c1") is pf.FORMS["op_ed"]
    assert json.loads(kind_file.read_text())["forms"] == {"c1": "op_ed"}
    assert pf.target_for(p, "c1") == (650, 800)
    assert pf.fingerprint(p).startswith("|forms=")
    assert pf.form_of(p, "c2") is None
    assert pf.set_form(p, "c1", None)
    assert kind_file.read_bytes() == before
    assert pf.fingerprint(p) == ""


def test_a_parts_own_length_set_read_and_taken_away(tmp_path):
    p = _journalism(tmp_path)
    kind_file = pk.kind_path(p)
    before = kind_file.read_bytes()
    assert pf.set_form(p, "c1", "news")
    assert pf.set_part_target(p, "c1", 900, 500)       # ends either way round
    assert pf.target_for(p, "c1") == (500, 900)
    assert json.loads(kind_file.read_text())["part_targets"] == {"c1": [500, 900]}
    assert pf.set_part_target(p, "c1", None, None)
    assert pf.target_for(p, "c1") == (400, 800)        # back to the form's
    assert pf.set_form(p, "c1", None)
    assert pf.target_for(p, "c1") == runtime.target(p, runtime.CHAPTER)
    assert kind_file.read_bytes() == before


def test_unknown_and_other_kinds_forms_are_kept_and_read_as_none(tmp_path):
    p = _journalism(tmp_path)
    assert not pf.set_form(p, "c1", "column")          # an Editorial series' form
    assert not pf.set_form(p, "c1", "sonnet")          # not in the table
    kind_file = pk.kind_path(p)
    data = json.loads(kind_file.read_text())
    data["forms"] = {"c1": "sonnet", "c2": "column", "c3": "news"}
    kind_file.write_text(json.dumps(data, indent=1))
    runtime._cache.clear()
    assert pf.form_of(p, "c1") is None and pf.form_of(p, "c2") is None
    assert pf.form_of(p, "c3") is pf.FORMS["news"]
    assert pf.set_form(p, "c3", "feature")
    kept = json.loads(kind_file.read_text())["forms"]
    assert kept == {"c1": "sonnet", "c2": "column", "c3": "feature"}


def test_an_entry_for_a_part_that_is_gone_is_kept_and_ignored(tmp_path):
    p = _journalism(tmp_path)
    assert pf.set_form(p, "c3", "news")
    ch = p.manuscript.chapters.pop(2)
    assert pf.form_of(p, "c3") is None                 # no part: ignored
    assert not pf.set_form(p, "c3", "feature")         # nor written for
    assert pf.stored_forms(p) == {"c3": "news"}        # an undone delete loses nothing
    p.manuscript.chapters.append(ch)
    assert pf.form_of(p, "c3") is pf.FORMS["news"]


def test_a_newer_apps_kind_file_is_read_and_never_written(tmp_path):
    p = _journalism(tmp_path)
    kind_file = pk.kind_path(p)
    raw = json.dumps({"format_version": 2, "forms": {"c1": "news"}})
    kind_file.write_text(raw)
    runtime._cache.clear()
    assert pf.form_of(p, "c1") is pf.FORMS["news"]
    assert not pf.set_form(p, "c2", "feature")
    assert not pf.set_part_target(p, "c2", 100, 200)
    assert kind_file.read_text() == raw


def test_an_unreadable_kind_file_is_set_aside_not_taken_for_empty(tmp_path):
    p = _journalism(tmp_path)
    kind_file = pk.kind_path(p)
    kind_file.write_text("{ not json")
    runtime._cache.clear()
    assert pf.form_of(p, "c1") is None
    aside = [f for f in kind_file.parent.iterdir() if ".unreadable-" in f.name]
    assert len(aside) == 1 and aside[0].read_text() == "{ not json"


# ── A form follows its part ────────────────────────────────────────────

def test_a_form_follows_its_part_to_another_subproject_and_a_rename(tmp_path):
    p = _journalism(tmp_path)
    assert pf.set_form(p, "c2", "explainer")
    ch = p.manuscript.chapters.pop(1)
    sp = p.subprojects[0]
    sp.manuscript.chapters.append(ch)
    assert pf.form_of(p, ch) is pf.FORMS["explainer"]
    sp.name = "The Long Fall"
    assert pf.form_of(p, "c2") is pf.FORMS["explainer"]


def test_a_part_in_a_subproject_of_another_kind_reads_no_form(tmp_path):
    """A novella given a kind with no forms: its part's stored form is kept
    and read as none."""
    p = _journalism(tmp_path)
    sp = p.subprojects[0]
    assert pf.set_form(p, "f1", "news")
    assert pk.set_manuscript_kind(p, sp.id, "podcast")
    assert pf.form_of(p, "f1") is None
    assert pf.stored_forms(p) == {"f1": "news"}


# ── The safety check ───────────────────────────────────────────────────

def test_the_safety_check_reads_the_forms_and_refuses_a_number(tmp_path, capsys):
    sys.path.insert(0, str(ROOT / "scripts"))
    import check_project_safety as safety
    path = _copy(tmp_path, BEFORE_Z, "journalism")
    p = _load(path)
    assert pf.set_form(p, "c1", "op_ed") and pf.set_part_target(p, "c1", 650, 800)
    assert safety.check(path) is True
    out = capsys.readouterr().out
    assert "part forms: 1 set, 1 own length(s)" in out
    kind_file = pk.kind_path(p)
    data = json.loads(kind_file.read_text())
    data["forms"] = {"c1": 7}
    kind_file.write_text(json.dumps(data, indent=1))
    assert safety.check(path) is False
    assert "part form(s) not a word" in capsys.readouterr().out


@pytest.mark.parametrize("data,bad", [
    ({}, False),
    ({"forms": {"c1": "news"}, "part_targets": {"c1": [400, None]}}, False),
    ({"forms": {"c1": 3}}, True),
    ({"forms": ["news"]}, True),
    ({"part_targets": {"c1": [400.5, 800]}}, True),
    ({"part_targets": {"c1": [400]}}, True),
    ({"part_targets": {"c1": [True, 800]}}, True),
])
def test_the_check_of_the_two_keys(data, bad):
    _line, problems = pf.check(data)
    assert bool(problems) is bad
