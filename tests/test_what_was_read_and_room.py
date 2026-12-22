"""Round 243: what was read, in the tension chart's tooltip (X.10 (c)); the
interview fits Write's panel at 1024 × 600 (T (s), mended in phase E)."""

from __future__ import annotations

from types import SimpleNamespace as NS

import pytest

pytest.importorskip("PyQt6")

from src.ai import plan_match, scene_tension as st
from src.models.project import Chapter, Character, Manuscript, WriterProject

ONE = "Rain fell. Mara watched.\n\n***\n\nThe boat burned. She ran."
TWO = "Morning. Ash on the water.\n\n***\n\nJonah said nothing."


@pytest.fixture(scope="module")
def qapp():
    from PyQt6.QtWidgets import QApplication
    yield QApplication.instance() or QApplication([])


@pytest.fixture
def book(tmp_path):
    p = WriterProject(name="Book", manuscript=Manuscript(title="Book"))
    p.manuscript.chapters = [Chapter(id="c1", number=1, title="The <Pier>", content=ONE),
                             Chapter(id="c2", number=2, title="Ash & Water", content=TWO)]
    p.project_path = str(tmp_path / "Book.writerproj")
    st.install(lambda: p)
    yield p
    plan_match.set_tension_source(None)


def _rate(p, cid, text, read=""):
    from src.ai.readiness import text_hash
    entry = {"values": [2, 5], "why": ["", ""], "scenes": 2, "model": "m", "prompt": st.PROMPT,
             "text_hash": text_hash(text), "v": st.VERSION}
    if read:
        entry["read"] = read
    assert st.save(p, None, cid, entry) and st.stored(p, cid, text)


def _browser(p):
    from PyQt6.QtWidgets import QTextBrowser
    b = QTextBrowser()
    b.outline_project = lambda: p
    b.outline_book = lambda scope: [("c1", ONE), ("c2", TWO)]
    return b


def _tip(qapp, p):
    """The words that come up over the chart, as Qt holds them."""
    from PyQt6.QtGui import QTextCursor
    from src.ui import plan_section
    b = _browser(p)
    html = plan_section.chart_html(b, NS(chapter_id="c1", scope=None), ONE)
    assert "<img" in html
    b.setHtml(html)
    tips = set()
    block = b.document().begin()
    while block.isValid():
        it = block.begin()
        while not it.atEnd():
            f = it.fragment().charFormat()
            if f.isImageFormat():
                tips.add(f.toolTip())
            it += 1
        block = block.next()
    (tip,) = tips
    from PyQt6.QtGui import QTextDocument
    drawn = QTextDocument()
    drawn.setHtml(tip)
    assert not tip or tip.startswith("<qt>")                 # a tooltip knows it by its first tag
    return drawn.toPlainText(), b


def test_a_chapter_read_in_part_is_said_in_the_tooltip(qapp, book):
    _rate(book, "c1", ONE, "read the opening of each scene, 1,200 of the text's 5,000 words")
    _rate(book, "c2", TWO)
    tip, b = _tip(qapp, book)
    assert "The <Pier>: To fit the model, it read the opening of each scene, 1,200" in tip
    assert "Ash & Water" not in tip                          # read whole: nothing to say
    assert "1,200" not in b.toPlainText()                    # no text is added to the screen


def test_read_whole_or_not_rated_no_tooltip(qapp, book):
    assert _tip(qapp, book)[0] == ""
    _rate(book, "c1", ONE)
    assert _tip(qapp, book)[0] == ""


def test_the_interview_fits_the_panel_at_1024_by_600(qapp, tmp_path, monkeypatch):
    """T (s): a two-word name; the side panel needed 635 px before phase E."""
    from src.ai import character_tests as ct
    from src.ui import interview_chat
    from src.ui.chat_widget import ChatWidget
    from src.ui.manuscript_editor import ChapterEditor
    p = WriterProject(name="Book", manuscript=Manuscript(title="Book"))
    p.manuscript.chapters = [Chapter(id="c1", number=1, title="One", content=ONE)]
    p.characters = [Character(id="m", name="Mara Venn", character_type="protagonist")]
    p.save_project(str(tmp_path / "Book.writerproj"))
    monkeypatch.setattr(ct, "choice", lambda: ct.Choice("Cydonia-24B", "mlx:Cydonia-24B", "s"))
    ed = ChapterEditor(p.manuscript.chapters[0], project=p)
    ed.current_project = p
    chat = ChatWidget()
    ed.chat_page.take(chat)
    ed._show_right_panel(ed.chat_page)
    interview_chat.start(chat, p, p.characters[0])
    ed.resize(1024, 600)
    ed.show()
    for _ in range(10):
        qapp.processEvents()
    try:
        assert "Mara Venn" in chat._interview_panel.who.text()
        assert ed.minimumSizeHint().height() <= 540 and ed.height() == 600
    finally:
        ed.close()
