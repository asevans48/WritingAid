"""Print prints the words the chapter has now (found in E.6, mended 19 Dec)."""
from types import SimpleNamespace

import pytest


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def _body(content, html):
    from src.ui.print_manuscript import _chapter_body_html
    return _chapter_body_html(SimpleNamespace(content=content, html_content=html))


RICH = "<p>Mara <i>ran</i> &amp; hid.</p><p>The door shut.</p>"


def test_words_typed_after_going_back_to_a_draft_are_printed(app):
    body = _body("Mara *ran* & hid.\n\nThe door shut.\n\nShe waited.", RICH)
    assert "She waited." in body


def test_words_taken_out_are_not_printed(app):
    assert "door" not in _body("Mara *ran* & hid.", RICH)


def test_punctuation_changed_is_a_change(app):
    assert "shut!" in _body("Mara *ran* & hid.\n\nThe door shut!", RICH)


def test_the_kept_formatting_is_printed_while_it_says_the_same(app):
    assert _body("Mara *ran* & hid.\n\nThe door shut.", RICH) == RICH
    assert _body("Mara ran & hid.\nThe door shut.", RICH) == RICH


def test_html_alone_and_nothing_at_all(app):
    assert _body("", RICH) == RICH
    assert "no content" in _body("", "")


def test_a_real_chapter_gone_back_to_a_draft(app):
    from src.models.project import Chapter
    from src.ui.print_manuscript import single_chapter_html
    ch = Chapter(id="c", number=1, title="One", content="Old words.")
    ch.html_content = "<p>Old words.</p>"
    ch.content = "Old words. New words."
    assert "New words." in single_chapter_html(ch)
