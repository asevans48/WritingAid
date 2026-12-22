"""Z.9: an interview brought in (``src/data/interviews.py``,
``src/ui/interview_ui.py``, the Sources screen's, the card menu's and the
quote ledger's call lines; ``sources_store.carry``).

Written first; run in the test round (phase Z: built first, tested after).
Copies of the projects saved before phase Z; invented text; ``tmp_path``;
no model."""

from __future__ import annotations

import json
import os
import re
import shutil
import sys
import zipfile
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parent.parent
BEFORE_Z = ROOT / "tests" / "fixtures" / "before_phase_z"
BEFORE_J = ROOT / "tests" / "fixtures" / "before_phase_j"
sys.path.insert(0, str(ROOT / "scripts"))

from src.data import interviews as iv  # noqa: E402
from src.data import safe_store  # noqa: E402
from src.data import sources_store as store  # noqa: E402
from src.data import transcript_import as ti  # noqa: E402
from src.models import project_kind as pk  # noqa: E402
from src.models.project import WriterProject  # noqa: E402

SHAW = "s1ef0631c2106"          # on the record in the fixture
HIDDEN = "sb7462fb3437e"        # off the record
PLANTED = "The harbourmaster kept a second ledger under the floorboards of the shed."
TEXT = (f"[00:00:03] REPORTER: Thanks for talking to me.\n"
        f"ANA SHAW: We were told it was routine. Nobody read the audit before the vote.\n"
        f"REPORTER [00:02:10]: What happened next?\n"
        f"ANA SHAW [00:42:05]: {PLANTED} I saw it myself on the night of the storm.\n")
SRT = ("1\n00:00:01,000 --> 00:00:04,000\nREPORTER: Thanks for talking to me.\n\n"
       "2\n00:00:04,500 --> 00:00:09,000\nANA SHAW: We were told it was routine.\n\n"
       "3\n00:41:00,000 --> 00:41:05,000\nANA SHAW: Nobody read the audit.\n")
VTT = ("WEBVTT\n\n00:00:01.000 --> 00:00:04.000\n<v Reporter>Thanks for talking to me.\n\n"
       "00:00:04.500 --> 00:00:09.000\n<v Ana Shaw>We were told it was routine.\n")


@pytest.fixture(autouse=True)
def _fresh():
    safe_store._reset_for_tests()
    iv._reset_for_tests()
    pk.forget()
    pk.set_current(None)
    yield
    safe_store._reset_for_tests()
    iv._reset_for_tests()
    pk.forget()
    pk.set_current(None)


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def _copy(tmp_path, root=BEFORE_Z, name="journalism"):
    shutil.copytree(root / name, tmp_path / name)
    return next((tmp_path / name).glob("*.writerproj"))


def _load(path):
    return WriterProject.load_project(str(path))


def _write(tmp_path, name, text):
    p = tmp_path / name
    p.write_text(text, encoding="utf-8")
    return str(p)


def _entry(tmp_path, name="shaw.txt", text=TEXT, project=None):
    return iv.from_transcript(ti.read_file(_write(tmp_path, name, text), project))


def _unstamped(path):
    return re.sub(rb'(?m)^  "updated_at": "[^"]*",?\n', b"", path.read_bytes())


# ── The file ──────────────────────────────────────────────────────────

def test_nothing_is_written_until_an_interview_is_brought_in(tmp_path):
    path = _copy(tmp_path)
    p = _load(path)
    assert iv.state(p) == iv.NONE and not iv.has_any(p) and iv.private_values(p) == []
    p.save_project(str(path))
    settled = _unstamped(path)
    p = _load(path)
    iv.get(p, SHAW)
    p.save_project(str(path))
    assert _unstamped(path) == settled
    assert not list(path.parent.glob("*.interviews.json"))
    assert not iv.path(p).exists()


def test_the_file_is_made_at_the_first_bring_in_and_reads_back_the_same(tmp_path):
    p = _load(_copy(tmp_path))
    entry = _entry(tmp_path)
    assert iv.bring_in(p, SHAW, entry)
    assert iv.path(p).name == "Night Shift.interviews.json"
    raw = json.loads(iv.path(p).read_text(encoding="utf-8"))
    assert raw["format_version"] == 1 and list(raw["interviews"]) == [SHAW]
    iv._reset_for_tests()
    got = iv.get(p, SHAW)
    assert got["paras"] == entry["paras"] and got["picked"] == []
    assert [x["who"] for x in got["paras"]] == ["REPORTER", "ANA SHAW", "REPORTER", "ANA SHAW"]
    assert got["paras"][3]["at"] == 42 * 60 + 5
    assert iv.minutes(got) == 42 and "42 minutes" in iv.describe(got)


@pytest.mark.parametrize("name,text", [("a.txt", TEXT), ("a.srt", SRT), ("a.vtt", VTT)])
def test_each_format_the_podcasts_import_reads_is_read_here(tmp_path, name, text):
    entry = _entry(tmp_path, name, text)
    assert any("We were told it was routine" in x["text"] for x in entry["paras"])
    assert entry["format"] in ("txt", "srt", "vtt")


def test_a_word_document_is_read_too(tmp_path):
    docx = pytest.importorskip("docx")
    d = docx.Document()
    for line in TEXT.splitlines():
        d.add_paragraph(line)
    path = tmp_path / "Shaw.docx"
    d.save(str(path))
    entry = iv.from_transcript(ti.read_file(str(path)))
    assert entry["format"] == "docx" and iv.words(entry) > 20


def test_a_transcript_over_the_limit_is_refused_with_a_sentence(tmp_path, monkeypatch):
    monkeypatch.setattr(iv, "MAX_CHARS", 40)
    with pytest.raises(iv.TooLong, match="at most is brought in"):
        _entry(tmp_path)


def test_a_newer_apps_file_is_never_written_and_an_unreadable_one_is_shown(tmp_path):
    p = _load(_copy(tmp_path))
    iv.path(p).write_text('{"format_version": 2, "interviews": {}, "theirs": 1}')
    before = iv.path(p).read_bytes()
    assert iv.state(p) == iv.NEWER
    assert not iv.bring_in(p, SHAW, _entry(tmp_path))
    assert iv.path(p).read_bytes() == before
    iv._reset_for_tests()
    safe_store._reset_for_tests()
    iv.path(p).write_text("{not json")
    assert iv.get(p, SHAW) is None
    assert iv.state(p) == iv.UNREADABLE                    # never "no interview"
    assert not iv.bring_in(p, SHAW, _entry(tmp_path))


def test_keys_this_version_does_not_know_are_kept(tmp_path):
    p = _load(_copy(tmp_path))
    assert iv.bring_in(p, SHAW, _entry(tmp_path))
    data = json.loads(iv.path(p).read_text())
    data["later"] = {"x": 1}
    data["interviews"][SHAW]["mood"] = "calm"
    iv.path(p).write_text(json.dumps(data))
    iv._reset_for_tests()
    assert iv.pick(p, SHAW, "We were told it was routine.", "ANA SHAW")
    data = json.loads(iv.path(p).read_text())
    assert data["later"] == {"x": 1} and data["interviews"][SHAW]["mood"] == "calm"


# ── Picks ─────────────────────────────────────────────────────────────

def test_a_pick_is_kept_with_who_and_when_and_removed_it_is_gone(tmp_path):
    p = _load(_copy(tmp_path))
    assert iv.bring_in(p, SHAW, _entry(tmp_path))
    made = iv.pick(p, SHAW, "We were told it was routine.", "ANA SHAW", 3.0)
    assert made and made["who"] == "ANA SHAW" and made["at"] == 3.0
    assert iv.pick(p, SHAW, "We were told it was routine.") == made        # once
    assert iv.pick(p, SHAW, "Words she never said.") is None
    assert [x["text"] for x in iv.picks(iv.get(p, SHAW))] == ["We were told it was routine."]
    assert iv.unpick(p, SHAW, made["id"])
    assert iv.picks(iv.get(p, SHAW)) == []


def test_replaced_picks_still_in_the_new_one_are_kept_and_the_others_listed(tmp_path):
    p = _load(_copy(tmp_path))
    assert iv.bring_in(p, SHAW, _entry(tmp_path))
    keep = iv.pick(p, SHAW, "We were told it was routine.", "ANA SHAW")
    gone = iv.pick(p, SHAW, "Nobody read the audit before the vote.", "ANA SHAW")
    new = _entry(tmp_path, "second.txt", "ANA SHAW: We were told it was routine. That is all.\n")
    kept, dropped = iv.kept_picks(iv.get(p, SHAW), new)
    assert [x["id"] for x in kept] == [keep["id"]] and [x["id"] for x in dropped] == [gone["id"]]
    from src.ui import interview_ui as ui
    assert "Nobody read the audit" in ui.preview_text(new, dropped, True)
    assert iv.bring_in(p, SHAW, new)
    assert [x["id"] for x in iv.picks(iv.get(p, SHAW))] == [keep["id"]]


def test_a_selection_is_kept_inside_its_turn():
    from src.ui import interview_ui as ui
    entry = {"paras": [{"who": "REPORTER", "at": 3.0, "text": "Thanks for talking."},
                       {"who": "ANA SHAW", "at": 9.0, "text": "We were told it was routine."}]}
    text, spans = ui.turns_text(entry)
    s, e, _i = spans[1]
    assert text[s:e] == "We were told it was routine."
    assert ui.selection_pick(entry, spans, s, e) == ("We were told it was routine.",
                                                      "ANA SHAW", 9.0)
    head = text.index("ANA SHAW")                            # the name is never in a quote
    assert ui.selection_pick(entry, spans, head, s + 7)[0] == "We were"
    assert ui.selection_pick(entry, spans, spans[0][0] + 7, e)[0] == "for talking."  # "Thanks " is 7


# ── Carried ───────────────────────────────────────────────────────────

def test_save_as_carries_the_interview_and_the_sources_list(tmp_path):
    path = _copy(tmp_path)
    p = _load(path)
    assert iv.bring_in(p, SHAW, _entry(tmp_path))
    before, sources = iv.path(p).read_bytes(), store.path_for(p).read_bytes()
    new = tmp_path / "elsewhere" / "Copy.writerproj"
    new.parent.mkdir()
    p.save_project(str(new))
    assert new.with_name("Copy.interviews.json").read_bytes() == before
    assert new.with_name("Copy.sources.json").read_bytes() == sources    # left behind before Z.9
    assert path.with_name("Night Shift.interviews.json").read_bytes() == before   # left
    other = tmp_path / "third" / "Third.writerproj"
    other.parent.mkdir()
    other.with_name("Third.interviews.json").write_text('{"format_version": 1, "mine": 1}')
    p.save_project(str(other))
    assert json.loads(other.with_name("Third.interviews.json").read_text()) == {
        "format_version": 1, "mine": 1}                       # never written over


def test_an_unsaved_projects_interview_follows_it_at_the_first_save(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    from src.models.project import Manuscript
    p = WriterProject(name="Loose Ends", manuscript=Manuscript(title="Loose Ends"))
    pk.set_kind(p, "journalism")
    s = store.add(p, "Ana Shaw")
    assert iv.bring_in(p, s["id"], _entry(tmp_path))
    scratch = iv.path(p)
    assert str(scratch).startswith(str(tmp_path / "home"))
    target = tmp_path / "saved" / "Loose Ends.writerproj"
    target.parent.mkdir()
    p.save_project(str(target))
    assert s["id"] in json.loads(target.with_name("Loose Ends.interviews.json").read_text())[
        "interviews"]
    assert target.with_name("Loose Ends.sources.json").exists()
    assert not scratch.exists()


def test_a_checkpoint_holds_the_file(tmp_path):
    from src.services import project_checkpoint as pc
    path = _copy(tmp_path)
    p = _load(path)
    assert iv.bring_in(p, SHAW, _entry(tmp_path))
    for video in (True, False):
        info = pc.create_checkpoint(path.parent, "with an interview", include_video_studio=video)
        with zipfile.ZipFile(info.zip_path) as zf:
            assert "Night Shift.interviews.json" in zf.namelist()


def test_the_safety_check_reads_it_by_counts_and_fails_on_a_broken_one(tmp_path):
    import check_project_safety as cps
    assert "interviews" in dict(cps.SIDE_FILES)
    said = iv.summary({"format_version": 1, "interviews": {
        SHAW: {"paras": [{"who": "A", "text": PLANTED}], "picked": [{"text": "x"}]}}})
    assert said == "1 interview(s), 1 turn(s), 1 quote(s) picked" and PLANTED not in said
    path = _copy(tmp_path)
    p = _load(path)
    iv.path(p).write_text("{broken")
    lines, problems = cps.check_side_files(p, {}, {}, path.parent)
    assert any(x.startswith("interviews.json") for x in problems)


def test_adding_a_project_as_a_subproject_leaves_its_interviews_behind_and_says_so(tmp_path):
    from src.data import project_add_world as paw
    src = _copy(tmp_path)
    source = _load(src)
    assert iv.bring_in(source, SHAW, _entry(tmp_path))
    shutil.copytree(BEFORE_J / "hybrid", tmp_path / "target")
    target = _load(next((tmp_path / "target").glob("*.writerproj")))
    assert paw.offer(source, target).interviews_file          # the box says they stay behind
    assert not iv.has_any(target)


# ── Into a card, and the ledger ───────────────────────────────────────

def test_the_card_menu_offers_picked_quotes_of_on_the_record_sources_only(app, tmp_path):
    from PyQt6.QtWidgets import QPlainTextEdit
    from src.ui import card_sources as cs
    p = _load(_copy(tmp_path))
    pk.set_current(p)
    assert iv.bring_in(p, SHAW, _entry(tmp_path))
    assert iv.bring_in(p, HIDDEN, _entry(tmp_path, "hidden.txt"))
    assert iv.pick(p, SHAW, "We were told it was routine.", "ANA SHAW")
    assert iv.pick(p, HIDDEN, "Nobody read the audit before the vote.", "ANA SHAW")
    body = QPlainTextEdit()
    try:
        menu = cs.build_menu(p, body)
        words = []

        def walk(m):
            for a in m.actions():
                words.append(a.text())
                if a.menu() is not None:
                    walk(a.menu())
        walk(menu)
        assert any("We were told it was routine" in w for w in words)
        assert not any("Nobody read the audit" in w for w in words)
        shaw = store.get(p, SHAW)
        line = cs.insert(body, shaw, "We were told it was routine.")
        assert line.endswith("“We were told it was routine.”")
        assert "555 0134" not in body.toPlainText() and "boathouse" not in body.toPlainText()
    finally:
        body.deleteLater()


def test_a_matching_quotation_is_offered_and_its_state_waits_for_the_click(tmp_path):
    from types import SimpleNamespace
    from src.data import quote_ledger as ql
    from src.ui import quote_ledger_ui as qlu
    p = _load(_copy(tmp_path))
    assert iv.bring_in(p, SHAW, _entry(tmp_path))
    assert iv.pick(p, SHAW, "We were told it was routine.", "ANA SHAW")
    assert iv.matching(p, "we were told it was routine") == [SHAW]
    e = SimpleNamespace(words="We were told it was routine.", state=ql.UNCHECKED,
                        key=ql.key_for("We were told it was routine."))
    note = qlu.interview_note(e, 0, p)
    assert "Matches the interview with Ana Shaw" in note
    assert f"claims-qstate:{ql.CHECKED}:0" in note
    assert ql.state_of(p, e.key) == ql.UNCHECKED                 # nothing set by itself
    e.state = ql.CHECKED
    assert "Set it to Checked" not in qlu.interview_note(e, 0, p)
    assert qlu.interview_note(SimpleNamespace(words="Other words entirely.", state="unchecked",
                                              key="q:x"), 0, p) == ""


# ── Private ───────────────────────────────────────────────────────────

def test_no_model_or_export_module_reads_the_interviews():
    pattern = re.compile(r"(?:from\s+src\.data\s+import\s+[^\n]*\binterviews\b|"
                         r"src\.data\.interviews|interview_ui)")
    for folder in ("src/ai", "src/export"):
        for f in (ROOT / folder).rglob("*.py"):
            assert not pattern.search(f.read_text(encoding="utf-8")), f


def test_the_interview_is_in_no_prompt_and_no_export(tmp_path):
    from src.ai import privacy
    from src.data import article_sources
    from src.export import article_export as ae
    path = _copy(tmp_path)
    p = _load(path)
    pk.set_current(p)
    assert iv.bring_in(p, SHAW, _entry(tmp_path))
    assert iv.pick(p, SHAW, "We were told it was routine.", "ANA SHAW")
    assert any(PLANTED in v for v in iv.private_values(p))
    assert not any("We were told it was routine." == v for v in iv.private_values(p))
    sent = privacy.redact(f"Draft: {PLANTED} I saw it myself on the night of the storm.",
                          privacy.terms(p))
    assert "harbourmaster" not in sent                         # a whole turn pasted: taken out
    from src.ai import objections
    ch = p.manuscript.chapters[0]
    req = objections.request(None, p, ch, ch.content or "Words.")
    assert PLANTED not in req["prompt"]
    out = tmp_path / "article.md"
    assert ae.export(p, p.manuscript, str(out), "md", chapter=ch,
                     sources=article_sources.public_sources(p))
    assert "harbourmaster" not in out.read_text(encoding="utf-8")


# ── On screen ─────────────────────────────────────────────────────────

def test_bring_in_through_the_screen_and_the_page_line(app, tmp_path, monkeypatch):
    from PyQt6.QtWidgets import QMessageBox
    from src.ui import interview_ui as ui
    from src.ui import sources_view
    monkeypatch.setattr(QMessageBox, "warning", lambda *a, **k: pytest.fail("a box was shown"))
    p = _load(_copy(tmp_path))
    pk.set_current(p)
    page = sources_view.SourcePage()
    try:
        page.load(p, SHAW)
        assert not page.interview_line.isVisibleTo(page)
        tab = type("Tab", (), {})()
        tab._project = lambda: p
        tab.selected_source = lambda: SHAW
        tab.sources_part = type("Part", (), {"page": page})()
        asked = []
        assert ui.bring_in(tab, _write(tmp_path, "shaw.txt", TEXT),
                           ask=lambda text, replacing: asked.append((text, replacing)) or True)
        assert asked and asked[0][1] is False and "ANA SHAW" in asked[0][0]
        assert page.interview_line.isVisibleTo(page)
        assert "Interview:" in page.interview_line.text() and ui.READ in page.interview_line.text()
        assert not ui.bring_in(tab, _write(tmp_path, "b.txt", "ANA SHAW: New words here.\n"),
                               ask=lambda text, replacing: replacing and False)   # Cancel
        assert len(iv.paras(iv.get(p, SHAW))) == 4                 # unchanged
        w = ui.ReadWindow(page)
        try:
            s, e, _i = w.spans[1]
            c = w.view.textCursor()
            c.setPosition(s)
            c.setPosition(s + len("We were told it was routine."), c.MoveMode.KeepAnchor)
            w.view.setTextCursor(c)
            assert w.pick_selected()
            assert "We were told it was routine." in page.interview_picks.text()
        finally:
            w.close()
            w.deleteLater()
        assert "It has an interview" in ui.delete_detail(p, SHAW)
    finally:
        page.deleteLater()


def test_the_entry_is_offered_for_a_person_or_a_recording_only(tmp_path):
    from src.ui import interview_ui as ui
    p = _load(_copy(tmp_path))
    doc = next(s for s in store.sources(p) if s.get("type") == "document")
    for sid, shown in ((SHAW, True), (doc["id"], False), ("", False)):
        tab = type("Tab", (), {})()
        tab._project = lambda: p
        tab.selected_source = lambda sid=sid: sid
        assert ui.offered(tab) is shown


def test_a_novel_never_has_the_file(tmp_path):
    path = _copy(tmp_path, BEFORE_J, "novel_plain")
    p = _load(path)
    p.save_project(str(path))
    assert not iv.path(p).exists() and iv.private_values(p) == []
