"""E.8: the preview's looks for the kinds that are not a Novel
(``preview_kinds``): each is its own export's, shows nothing private and
changes nothing. Invented text; no model; no dialog is opened."""

from __future__ import annotations

import copy
import hashlib
import json
import os
import re
import sys
import zipfile
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = Path(__file__).resolve().parent.parent
for folder in ("tests", "scripts"):
    sys.path.insert(0, str(ROOT / folder))

import kind_samples  # noqa: E402
from src.export import script_export as se  # noqa: E402
from src.models import project_kind as pk  # noqa: E402

BEFORE = ROOT / "tests/data/before_e8_exports.json"
MORE = ("\n\n# Title line\n\n***\n\nWALT: *Never* said **so**. [PAUSE 3s] Then\n\n"
        "## The end\n[MUSIC: out]\n")


def _digests(tmp: Path) -> dict:
    """Every file inside each Word export, and the others whole."""
    from src.export.compilation import Compilation, PartPage
    from src.export.manuscript_exporter import ManuscriptExporter
    got = {}
    for kind, what in (("video_series", se.SCRIPT), ("podcast", se.TRANSCRIPT)):
        p = kind_samples.build(kind, tmp / kind)
        pk.set_current(p)
        ms = p.manuscript
        ms.author = "P Real"
        ms.chapters[0].content += MORE
        ms.chapters[1].title = ""
        part = PartPage("Season A", "Season", 10)
        comp = Compilation("All", "P Real", "Collection", [part], [part, *ms.chapters], 20)
        for tag, m in (("ms", ms), ("comp", comp)):
            for fmt in ("docx", "txt", "rtf", "odt"):
                path = tmp / f"{kind}-{tag}.{fmt}"
                assert se.export(p, m, str(path), fmt, what, shots=tag == "ms")
                assert ManuscriptExporter(m).export_document(str(path) + ".c." + fmt, fmt, None, True, True)
                for f in (path, Path(str(path) + ".c." + fmt)):
                    if fmt not in ("docx", "odt"):
                        got[f.name] = hashlib.sha256(f.read_bytes()).hexdigest()
                        continue
                    with zipfile.ZipFile(f) as z:
                        for n in z.namelist():
                            got[f"{f.name}/{n}"] = hashlib.sha256(z.read(n)).hexdigest()
    return got


def test_the_lift_changed_no_export(tmp_path):
    before = json.loads(BEFORE.read_text())["files"]
    try:
        got = _digests(tmp_path)
    finally:
        pk.set_current(None)
    assert len(before) > 20
    assert {k: got.get(k) for k in before} == before


# ── Which looks ────────────────────────────────────────────────────────

from src.export import preview_kinds as kinds, preview_pages as pp  # noqa: E402

NAMES = {"novel": ["Manuscript page", "E-book", "Printed page"],
         "video_series": ["Script", "Two columns", "Teleprompter", "Printed page"],
         "podcast": ["Transcript", "Teleprompter", "Printed page"],
         "editorial_series": ["Article", "Printed page"], "journalism": ["Article", "Printed page"]}
OWN = [(kind, key) for kind, keys in pp.FOR_KIND.items() if kind != "novel" for key in keys if key != "print"]


@pytest.fixture
def sample(tmp_path):
    def build(kind):
        p = kind_samples.build(kind, tmp_path / kind)
        pk.set_current(p)
        return p, p.manuscript.chapters[0]
    yield build
    pk.set_current(None)


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    yield QApplication.instance() or QApplication([])


def _part(text, title="Cold Case", **more):
    from src.models.project import Chapter
    return Chapter(id="c1", number=1, title=title, content=text, **more)


def _body(html: str) -> str:
    return html.split("<body", 1)[1].split(">", 1)[1].rsplit("</body>", 1)[0]


@pytest.mark.parametrize("kind", list(NAMES))
def test_each_kind_has_its_own_exports_looks(sample, kind):
    p, _ch = sample(kind)
    looks = pp.looks(p, None)
    assert [x.name for x in looks] == NAMES[kind]
    assert all(x.tip.startswith(x.name + ":") for x in looks)
    assert pp.first_look(p, None) == ("manuscript" if kind == "novel" else looks[0].key)
    if kind != "novel":                                   # named as the export is, and none a Novel's word
        assert looks[0].name == se.LABELS[se.entry(p)]
        assert not re.search(r"(?i)chapter|novel|manuscript|book", " ".join(x.name + x.tip for x in looks[:-1]))


# ── Each is its export ─────────────────────────────────────────────────

@pytest.mark.parametrize("kind", ["video_series", "podcast"])
def test_the_script_is_the_word_file(sample, tmp_path, kind):
    from docx import Document
    p, ch = sample(kind)
    ch.content = ch.content.replace("\n", "\n\n") + MORE
    path = tmp_path / "s.docx"
    assert se.export(p, p.manuscript, str(path), "docx", se.entry(p))
    doc = Document(str(path))
    said = [x.text for x in doc.paragraphs]
    start = said.index("Cold Case")
    page = pp.page(p, None, ch, se.entry(p))
    mine = [re.sub(r"<[^>]+>", "", x.replace("<br>", "\n")).replace("&lt;", "<").replace("&amp;", "&")
            for x in re.findall(r"<(?:h1|p)[^>]*>(.*?)</(?:h1|p)>", _body(page.html))][1:]
    assert len(mine) > 8 and mine == said[start:start + len(mine)]
    assert ("[MUSIC" in page.html) == (kind == "video_series")       # a transcript leaves the cues out
    centred = [x.text for x in doc.paragraphs[start + 1:start + len(mine)] if x.alignment is not None]
    assert centred == [x.replace("<br>", "\n") for x in re.findall(r'<p class="centred">(.*?)</p>', page.html)]


def test_the_word_figures_are_the_files(sample, tmp_path):
    from docx import Document
    doc, w = Document(), kinds.WORD
    side = doc.sections[0]
    spacing = doc.styles.element.find(".//{*}pPrDefault//{*}spacing")
    ns = spacing.tag[:spacing.tag.index("}") + 1]
    h1 = doc.styles["Heading 1"]
    assert side.top_margin.pt == 72 and side.left_margin.pt == side.right_margin.pt == 72 + w["side"]
    assert int(spacing.get(ns + "after")) / 20 == w["after"] and int(spacing.get(ns + "line")) / 240 == w["line"]
    assert h1.font.size.pt == w["head"] and f"#{h1.font.color.rgb}" == w["head_ink"]
    assert h1.paragraph_format.space_before.pt == w["head_before"]


def test_two_columns_is_the_table(sample):
    from src.data import script_columns as sc
    from src.export import two_column_export as tce
    p, ch = sample("video_series")
    made = tce.to_html(p, ch.title, sc.rows(p, ch.content))
    assert _body(pp.page(p, None, ch, "columns").html) == _body(made)


def test_a_long_table_is_made_once_the_writer_has_stopped(sample, monkeypatch):
    """E.11: Qt lays a table out in one go, over 50 ms for a long script, so
    it waits longer than the others; and the pace is read from its file once
    or twice, not for each of its rows."""
    from src.data import runtime
    p, ch = sample("video_series")
    short = pp.page(p, None, ch, "columns")
    assert not short.slow
    ch.content = "\n\n".join([ch.content] * 40)
    read = []
    real = runtime.load
    monkeypatch.setattr(runtime, "load", lambda project: read.append(1) or real(project))
    page = pp.page(p, None, ch, "columns")
    assert page.slow and page.html.count("<tr>") > 200 and len(read) < 10
    assert not pp.page(p, None, ch, "script").slow and not pp.page(p, None, ch, "prompter").slow


def test_the_teleprompter_is_its_page_without_the_pauses(sample):
    from src.export import prompter_export as pe
    p, ch = sample("video_series")
    ch.content += MORE
    made = pe.to_html(p, [ch])
    page = pp.page(p, None, ch, "prompter")
    lines = re.findall(r'<p class="(?:who|l)">.*?</p>', made)
    assert lines and re.findall(r'<p class="(?:who|l)">.*?</p>', page.html) == lines
    assert "[pause]" in made and "[pause]" not in page.html and "<input" not in page.html
    assert f"background:{page.ground};color:{page.ink}" in made and (page.ground, page.ink) == ("#000", "#f4f4f4")


@pytest.mark.parametrize("kind", ["editorial_series", "journalism"])
def test_the_article_is_the_web_page(sample, kind):
    from src.data import article_sources
    from src.export import article_export as ae
    p, ch = sample(kind)
    made = ae.to_html(ae.build(p, p.manuscript, None, ch, article_sources.public_sources(p)))
    page = pp.page(p, None, ch, "article")
    assert _body(page.html) == re.sub(r' href="[^"]*"', "", _body(made))
    assert "standfirst" in page.html and "Sources" in page.html


# ── Private, from outside, and nothing written ─────────────────────────

@pytest.mark.parametrize("kind,look", OWN)
def test_nothing_private_is_on_a_page(sample, kind, look):
    """The samples' sources hold a number, a place and a name off the record;
    the rest is planted as E.6's test plants it."""
    from test_preview_pages import PLANTED
    from src.data import reader_notes, sources_store
    from src.models.project import Annotation
    p, ch = sample(kind)
    ch.annotations.append(Annotation(id="a1", line_number=1, content="PLANTED annotation"))
    ch.planning.outline, ch.notes, ch.plan = "PLANTED outline", "PLANTED notes", "PLANTED plan"
    sources_store.add(p, "Harbour clerk", "person", reach="PLANTED reach", on_record=False)
    reader_notes.save(p, {"format_version": 1, "imports": [], "manuscripts": {"main": {
        "notes": [{"id": "r1", "fp": "x", "import": "", "reader": "Thaddeus Wrenfold",
                   "kind": "comment", "text": "PLANTED comment", "quote": "", "offset": 0,
                   "place": "", "page": "", "when": "", "dismissed": False}]}}})
    page = pp.page(p, None, ch, look)
    assert "council voted" in page.html
    assert [x for x in (*PLANTED, *kind_samples.PRIVATE, "Harbour clerk") if x in page.html] == []


@pytest.mark.parametrize("kind,look", OWN)
def test_nothing_is_fetched_and_nothing_changes(sample, tmp_path, kind, look):
    p, ch = sample(kind)

    def files():
        return {f: f.read_bytes() for f in tmp_path.rglob("*") if f.is_file()}
    before, model = files(), p.model_dump_json()
    for scope, ms in p.iter_manuscripts():
        for c in ms.chapters:
            assert pp.page(p, scope, c, look).html
    assert files() == before and p.model_dump_json() == model
    page = pp.page(p, None, _part("See [the boats](http://x/page) and <img src='http://x/i.png'> there."), look)
    assert not re.search(r"<[^>]*(?:src|href|http|url\()", page.html) and "the boats" in page.html


def test_a_part_emptied_is_not_read_from_its_file_again(sample):
    p, ch = sample("podcast")
    assert ch.file_path or ch.folder_path
    now = copy.copy(ch)
    now.content = ""
    for look in pp.looks(p, None):
        assert "truck" not in pp.page(p, None, now, look.key).html
    assert ch.file_path or ch.folder_path


# ── Any part, and where its lines are ──────────────────────────────────

ODD = {"empty": "", "blank": "\n \n\n", "only its heading": "# Cold Case", "a cue only": "[MUSIC: low]",
       "a break first": "***\n\nThen.", "cues about": "[SFX: a]\n\nHOST: One. [PAUSE 3s] Two.\n\n[MUSIC: b]\n## Ends\n[VO]",
       "single lines": "One.\nTwo.\n\n", "a list": "- one\n- two\n\n> said\n\n1) three",
       "its title again": "# Cold Case\n\nOne.\n\nTwo."}


@pytest.mark.parametrize("kind,look", OWN)
@pytest.mark.parametrize("name", list(ODD))
def test_any_part_gives_a_page_and_each_line_its_place(app, sample, kind, look, name):
    from PyQt6.QtGui import QTextDocument
    p, _ch = sample(kind)
    text = ODD[name]
    part = _part(text)
    p.manuscript.chapters[0] = part
    page = pp.page(p, None, part, look)
    doc = QTextDocument()
    doc.setHtml(page.html)
    assert len(page.anchors) == len(text.split("\n")) and page.anchors == sorted(page.anchors)
    for line, block in zip(text.split("\n"), page.anchors):
        assert doc.findBlockByNumber(block).isValid()
        word = re.search(r"\b(One|Two|Then|one|two|said|three)\b", line)
        if word:
            assert word.group(0) in doc.findBlockByNumber(block).text(), (line, block)


# ── The tab ────────────────────────────────────────────────────────────

from test_panel_every_screen import _ce, _close_chapter, _gone, _no_boxes, _settle, _window, window  # noqa: E402,F401


def test_the_chooser_follows_the_subproject_and_keeps_each_kinds_look(app, window, tmp_path, monkeypatch):  # noqa: F811
    import layout_capabilities as lc
    from src.ui import preview_tab as pt, script_columns_ui, ui_kit
    before = window.current_project
    sent = []
    monkeypatch.setattr(window, "_export_manuscript", sent.append)
    keys = [pt.LOOK_KEY + k for k in NAMES]
    try:
        p = lc.open_sample(window, tmp_path / "hybrid")
        scopes = {pk.kind_of(p, s): s for s, _ms in p.iter_manuscripts()}

        def show(kind):
            lc.open_part(window, scopes[kind])
            ce = _ce(window)
            ce._show_right_panel(ce.preview_tab)
            _settle(app)
            tab = ce.preview_tab
            assert [tab.chooser.itemText(i) for i in range(tab.chooser.count())] == NAMES[kind]
            return tab
        tab = show("video_series")
        assert tab.look().name == "Script"
        for i, name in ((1, "Two columns"), (2, "Teleprompter")):
            tab.chooser.setCurrentIndex(i)
            tab.chooser.activated.emit(i)
            _settle(app)
            words = tab.chooser.fontMetrics().horizontalAdvance(name)
            assert tab.chooser.width() >= words + 20             # wide enough though it was filled late
            assert tab.look().name == name and tab.sheet.isVisible() and tab.sheet.doc.blockCount() > 5
            if name == "Two columns":
                assert "Two columns" in tab.export.toolTip()
                assert pt.open_export(tab, tab.look()) and not sent
                tab.ce._two_columns.close()
        assert show("podcast").look().name == "Transcript"
        assert pt.open_export(_ce(window).preview_tab, _ce(window).preview_tab.look())
        assert sent == ["publisher"]                       # the menu's own entry: Export Transcript
        assert show("video_series").look().name == "Teleprompter"           # as it was left
    finally:
        for key in keys:
            ui_kit._settings().remove(key)
        window.current_project = before
        window._load_project_into_ui()
        _settle(app)


def test_the_teleprompter_is_dark_in_both_themes_and_its_selection_is_read(app, sample):
    from PyQt6.QtGui import QColor
    from src.ui.preview_sheet import Sheet
    p, ch = sample("podcast")
    sheet = Sheet()
    sheet.resize(420, 500)
    sheet.show()
    sheet.show_page(pp.page(p, None, ch, "prompter"))
    app.processEvents()
    image = sheet.viewport().grab().toImage()
    ratio = image.devicePixelRatio()
    assert image.pixelColor(int(14 * ratio), int(200 * ratio)) == QColor("#000")
    sheet.close()
