"""P.5: the worst checks fixed. Spelling reads the book's own spelling
(British and older forms, names after a title); the model's proofreading
no longer adds commas or punctuation already there; the miss measurement
uses LanguageTool when it is installed, as the app does."""

import os
import sys
import types
import uuid
from datetime import datetime, timedelta
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

from src.ai import proofread
from src.ai import readiness as rd
from src.data import readiness_state as rs
from src.models.project import Chapter, Manuscript, WriterProject
from src.utils import proof_store, spelling_auto
from src.utils import spelling_varieties as sv
from src.utils.spell_checker import SpellChecker

ROOT = Path(__file__).resolve().parent.parent

BRITISH_CHAPTER = ("The colour of the harbour was grey. She realised the theatre was empty, "
                   "and the parlourmaid laboured over the splendour of the hall.\n") * 4
AMERICAN_CHAPTER = ("The color of the harbor was gray. She realized the theater was empty, "
                    "and her favorite neighbor traveled home. Only the colour was odd.\n") * 3


@pytest.fixture(autouse=True)
def _no_languagetool(monkeypatch):
    monkeypatch.setattr(rd.Scanner, "_languagetool_ready", staticmethod(lambda: False))


@pytest.fixture(scope="module")
def spell():
    return SpellChecker()


def _project(tmp_path, text, existing=False, name="b"):
    p = WriterProject(name=name, manuscript=Manuscript(title="B"))
    p.project_path = str(tmp_path / f"{name}.writerproj")
    if existing:
        p.created_at = datetime(2026, 1, 1)                 # before P.5
    ch = Chapter(id=str(uuid.uuid4()), number=1, title="One", folder_root=p.manuscript.folder_root)
    ch.content = text
    p.manuscript.chapters.append(ch)
    return p


def _flagged(p):
    r = rd.chapter_report(p, p.manuscript.chapters[0]).results["spelling_grammar"]
    return sorted({i.text.lower() for i in r.items if i.verdict != "cleared"})


# ── The words themselves ──────────────────────────────────────────────

def test_british_and_older_forms_are_recognised_and_typos_are_not(spell):
    known = spell._base_known
    for w in ("marvellous", "splendour", "parlourmaid", "neighbour", "laboured", "grey"):
        assert sv.british_form(w, known), w
    for w in ("bloweth", "listeth", "goeth", "sitteth"):
        assert sv.archaic_form(w, known, spell.near_common_word), w
    sys.path.insert(0, str(ROOT / "scripts"))
    from build_benchmark import MISSPELLINGS
    typos = list(MISSPELLINGS.values()) + "colur raed hoerse thre whre teh beneth".split()
    assert [t for t in typos if sv.british_form(t, known)] == []
    assert [t for t in typos if sv.archaic_form(t, known, spell.near_common_word)] == []


def test_a_chapter_leans_british_only_on_more_british_than_american_forms(spell):
    assert spelling_auto.leans_british(BRITISH_CHAPTER, spell._base_known)
    assert not spelling_auto.leans_british(AMERICAN_CHAPTER, spell._base_known)
    assert not spelling_auto.leans_british("Nothing to see here.", spell._base_known)


# ── Which projects get it ─────────────────────────────────────────────

def test_a_new_project_reads_its_own_spelling_and_an_existing_one_keeps_american(tmp_path):
    new = _project(tmp_path, BRITISH_CHAPTER, name="new")
    old = _project(tmp_path, BRITISH_CHAPTER, existing=True, name="old")
    assert spelling_auto.mode(new) == "auto"
    assert spelling_auto.mode(old) == "american"
    assert spelling_auto.mode(None) == "american"
    assert _flagged(new) == []
    assert {"colour", "splendour", "parlourmaid"} <= set(_flagged(old))   # as before P.5
    sv.set_for_session(True, False)
    assert spelling_auto.mode(old) == "british"                    # the Settings switch still wins


def test_a_stray_british_spelling_in_an_american_chapter_is_still_flagged(tmp_path):
    p = _project(tmp_path, AMERICAN_CHAPTER)
    assert spelling_auto.mode(p) == "auto"
    assert _flagged(p) == ["colour"]


def test_older_verb_forms_pass_in_a_new_project_only(tmp_path):
    text = "He said the wind bloweth where it listeth, and so it goeth.\n" * 2
    assert _flagged(_project(tmp_path, text, name="n")) == []
    assert _flagged(_project(tmp_path, text, existing=True, name="o")) == \
        ["bloweth", "goeth", "listeth"]
    sv.set_for_session(False, True)                                 # "period spellings" covers them
    assert _flagged(_project(tmp_path, text, existing=True, name="o2")) == []


def test_a_name_after_a_title_is_not_a_sentence_start(tmp_path):
    p = _project(tmp_path, "You don't know Dr. Agathon Carver. Mr. Oldring came. Teh end.\n",
                 existing=True)
    assert _flagged(p) == ["teh"]                    # a real typo after a full stop still shows


# ── Told once, and the choice (an existing project) ──────────────────

def test_an_existing_british_book_is_told_once_and_can_choose(tmp_path, monkeypatch):
    p = _project(tmp_path, BRITISH_CHAPTER, existing=True)
    rs.update(p, lambda d: d.setdefault("route", "kept"))           # a key of another piece
    report = rd.book_report(p, None)
    note = report.info.get("spelling_note")
    assert note and note["count"] >= 4 and len(note["words"]) == 3
    assert rs.load(p)["spelling"]["told"] == spelling_auto._today()
    assert rd.book_report(p, None).info.get("spelling_note")  # same day: a refresh keeps it
    monkeypatch.setattr(spelling_auto, "_today", lambda: "2099-01-01")
    assert not rd.book_report(p, None).info.get("spelling_note")   # never again
    # The writer's answer, for this book only.
    assert spelling_auto.choose(p, "british")
    assert spelling_auto.mode(p) == "british"
    assert _flagged(p) == []
    assert rs.load(p)["route"] == "kept"                            # nothing else lost
    other = _project(tmp_path, BRITISH_CHAPTER, existing=True, name="other")
    assert spelling_auto.mode(other) == "american"                  # the other project unchanged


def test_no_note_for_an_american_book_or_a_new_project(tmp_path):
    assert not rd.book_report(_project(tmp_path, AMERICAN_CHAPTER, existing=True),
                                    None).info.get("spelling_note")
    assert not rd.book_report(_project(tmp_path, BRITISH_CHAPTER, name="n"),
                                    None).info.get("spelling_note")


def test_the_critique_line_and_its_links(tmp_path):
    from src.ui import spelling_note
    html = spelling_note.note_html({"words": ["colour", "theatre"], "count": 5})
    assert "spelling:british" in html and "spelling:american" in html and "colour" in html
    assert spelling_note.note_html(None) == ""
    p = _project(tmp_path, BRITISH_CHAPTER, existing=True)
    done = []
    hl = types.SimpleNamespace(rehighlight=lambda: done.append("hl"))
    widget = types.SimpleNamespace(project=p, _live=lambda: ({}, hl),
                                   refresh=lambda force=False: done.append(("refresh", force)))
    assert not spelling_note.on_link(widget, "model")
    assert spelling_note.on_link(widget, "spelling:american")
    assert done == ["hl", ("refresh", True)]
    assert spelling_auto.mode(p) == "american" and rs.load(p)["spelling"]["variety"] == "american"


def test_saving_and_reopening_keeps_which_projects_are_new(tmp_path):
    for existing, expected in ((True, "american"), (False, "auto")):
        p = _project(tmp_path, BRITISH_CHAPTER, existing=existing, name=f"rt{existing}")
        p.save_project(p.project_path)
        again = WriterProject.load_project(p.project_path)
        assert spelling_auto.mode(again) == expected
        assert again.manuscript.chapters[0].content.strip() == BRITISH_CHAPTER.strip()
        assert not Path(rs.readiness_path(again)).exists() or "spelling" not in rs.load(again) \
            or existing                                   # only an existing book is told


# ── SP.20: the setting worked out once for each check, not each word ──

BRITISH_LINE = "The colour of the harbour was grey, and the splendour of the parlour held. Teh end."


def _asked(monkeypatch):
    """Each time the setting is looked up in the project's two files: the
    results file (``_stored``) and the project file's time
    (``is_new_project``)."""
    from src.data import check_switches
    seen = []
    stored, new = spelling_auto._stored, check_switches.is_new_project
    monkeypatch.setattr(spelling_auto, "_stored", lambda p: seen.append("results") or stored(p))
    monkeypatch.setattr(check_switches, "is_new_project",
                        lambda p: seen.append("project") or new(p))
    return seen


def _state(p, spell):
    from src.utils.editor_flags import FlagState
    from src.utils.overuse import OveruseDetector
    st = FlagState(spell, overuse_detector=OveruseDetector(), project=p)
    st.update_full_text("\n".join([BRITISH_LINE] * 3))
    return st


def _marked(st, text=BRITISH_LINE):
    from src.utils.editor_flags import ErrorType
    errors, _keep = st.paragraph_flags(text)
    return sorted(e.word.lower() for e in errors if e.error_type == ErrorType.SPELLING)


def test_the_setting_is_looked_up_once_for_each_check_not_for_each_word(tmp_path, monkeypatch,
                                                                        spell):
    p = _project(tmp_path, BRITISH_LINE, name="once")
    st = _state(p, spell)
    asked = _asked(monkeypatch)
    assert _marked(st) == ["teh"]                    # the British forms stand (a new book)
    assert asked == ["results", "project"]           # once, not once for each of 5 words
    del asked[:]
    with spelling_auto.one_check():                  # three paragraphs in one go
        for _ in range(3):
            assert _marked(st) == ["teh"]
    assert asked == ["results", "project"]
    del asked[:]
    assert _marked(st) == ["teh"]                    # each check looks again
    assert asked == ["results", "project"]


@pytest.mark.parametrize("change", ["settings", "chosen", "on_disk", "another_project",
                                    "its_date"])
def test_a_change_of_setting_or_project_is_marked_at_once(tmp_path, monkeypatch, spell, change):
    """Whatever changes the setting shows in the next word checked, as before
    SP.20 (on disk, by another program: in the next check)."""
    old = _project(tmp_path, BRITISH_LINE, existing=True, name="old")
    st = _state(old, spell)
    american = ["colour", "harbour", "parlour", "splendour", "teh"]
    with spelling_auto.one_check():
        assert _marked(st) == american               # a book from before P.5
        if change == "settings":
            sv.set_for_session(True, False)          # Settings ▸ Accept British spellings
        elif change == "chosen":
            assert spelling_auto.choose(old, "british")      # the Critique's link
        elif change == "another_project":
            st.project = _project(tmp_path, BRITISH_LINE, name="new")
        elif change == "its_date":
            old.created_at = datetime.now()          # the same object, now a new book
        if change != "on_disk":
            assert _marked(st) == ["teh"]            # within the same check, at once
    if change == "on_disk":                          # another program writes the file
        path = Path(rs.readiness_path(old))
        path.write_text('{"spelling": {"variety": "british"}}', encoding="utf-8")
        os.utime(path, ns=(path.stat().st_atime_ns, path.stat().st_mtime_ns + 5_000_000_000))
    assert _marked(st) == ["teh"]                    # and in the next check


# ── The model's proofreading ──────────────────────────────────────────

PARA = ("Daisy had her little girl, and they went to France. I saw them in Cannes, and "
        "later in Deauville. It must be the man she used to know. It was driving in a victoria.")


def test_corrections_that_add_punctuation_already_there_are_dropped():
    reply = ('"her little girl" -> "her little girl," | missing comma after introductory phrase\n'
             '"she used to know" -> "she used to know." | missing period at end of sentence\n'
             '"was driving in" -> "was driving, in" | missing comma after introductory phrase\n'
             '"went to France" -> "went to Frances" | misspelling\n')
    found = proofread.parse(reply, [PARA], lambda w: True, set())
    assert [(c["t"], c["r"]) for c in found.get(0, [])] == [("France", "Frances")]


def test_a_missing_full_stop_that_is_really_missing_is_kept():
    para = "She used to know They came back later."
    found = proofread.parse('"used to know They" -> "used to know. They" | missing period',
                            [para], lambda w: True, set())
    assert found and found[0][0]["r"].startswith("know.")


def test_commas_only_are_dropped_but_a_space_before_a_comma_is_kept():
    para = "At last he said , quietly, that it was over."
    assert proofread.commas_only(para, 0, 7, "At last,")
    assert not proofread.commas_only(para, 11, 17, "said,")          # "said ," → "said,"
    found = proofread.parse('"he said , quietly" -> "he said, quietly" | space before comma',
                            [para], lambda w: True, set())
    assert found and found[0][0]["r"] == "said,"


def test_stored_corrections_from_before_are_kept_but_no_longer_shown():
    proof_store.clear()
    para = "It must be the man she used to know. Their coats were wet."
    s = para.index("know")
    t = para.index("Their")
    proof_store.put(para, [{"s": s, "e": s + 4, "t": "know", "r": "know.", "w": "missing period"},
                           {"s": t, "e": t + 5, "t": "Their", "r": "There", "w": "wrong word"}],
                    "m")
    assert len(proof_store.corrections(para)) == 2                  # still stored
    assert [i.as_tuple()[2] for i in proof_store.issues_for(para)] == ["Their"]
    proof_store.clear()


# ── The measurement ────────────────────────────────────────────────────

def test_measurement_uses_languagetool_only_when_installed(tmp_path):
    sys.path.insert(0, str(ROOT / "scripts"))
    import measure_misses as mm
    assert not mm._languagetool_installed(tmp_path)                 # nothing downloaded here
    assert not mm._languagetool_installed(tmp_path / "missing")


# ── P.5's model rerun (27 Nov): LanguageTool's sure flags are never cleared ──

def test_languagetool_sure_rules_are_not_left_to_the_model():
    from types import SimpleNamespace as NS
    from src.ai import readiness_judge as rj
    text = 'She sat , then left. I is tired, he thought. "You was late," Mara said.'
    sure = NS(key="grammar:COMMA_PARENTHESIS_WHITESPACE:,", start=text.index(" ,"))
    assert rj.is_sure(sure, text)
    narration = NS(key="grammar:PERS_PRONOUN_AGREEMENT:is", start=text.index("I is"))
    assert rj.is_sure(narration, text)                 # in narration: always right
    speech = NS(key="grammar:PERS_PRONOUN_AGREEMENT:was", start=text.index("You was"))
    assert not rj.is_sure(speech, text)                # in speech: may be dialect
    other = NS(key="grammar:EN_COMPOUNDS:evil-doer", start=0)
    assert not rj.is_sure(other, text)                 # the rest the model still judges
