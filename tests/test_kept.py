"""``src/ui/kept.py`` (round 244): a function connected to a part Qt made
itself (a tree's header, an editor's document, a list's model) is not emptied
while Qt still calls it. Found by a full run: the app's process ended as the
project list was built, in ``long_names``. What ends a process is tried in one
of its own."""

from __future__ import annotations

import ast
import os
import subprocess
import sys
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = Path(__file__).resolve().parents[1]

#: What Qt made and Python does not keep (one reference, measured).
BORROWED = {"header", "verticalHeader", "horizontalHeader", "document", "model",
            "selectionModel", "tabBar", "lineEdit"}

TRY = '''
import gc, sys
from PyQt6.QtWidgets import QApplication, QTreeWidget
app = QApplication([])
hits = []
class Tree(QTreeWidget):
    def scheduleDelayedItemsLayout(self):
        hits.append(1)
        super().scheduleDelayedItemsLayout()
class Thrown: pass
tree = Tree()
tree.setColumnCount(2)
{connect}
for k in range(10):
    a, b = Thrown(), Thrown()               # a ring that also holds the header
    if k % 2:
        a.h = tree.header()
    a.b, b.a = b, a
    if not k % 2:
        a.h = tree.header()
    del a, b
    gc.collect()
    was = len(hits)
    tree.header().resizeSection(0, 80 + k)
    assert len(hits) > was
print("still there")
'''


def _run(connect):
    return subprocess.run([sys.executable, "-c", TRY.format(connect=connect)], cwd=ROOT,
                          env=dict(os.environ, QT_QPA_PLATFORM="offscreen"),
                          capture_output=True, text=True, timeout=120)


def test_the_lists_names_are_measured_whatever_python_throws_away():
    done = _run("from src.ui import long_names\nlong_names.follow_width(tree)")
    assert done.returncode == 0 and "still there" in done.stdout, done.stderr[-600:]


@pytest.fixture(scope="module")
def qapp():
    from PyQt6.QtWidgets import QApplication
    yield QApplication.instance() or QApplication([])


def test_it_is_told_what_it_takes_and_goes_with_its_owner(qapp):
    from PyQt6 import sip
    from PyQt6.QtWidgets import QListWidget, QWidget
    from src.ui.kept import kept
    owner, lst, said = QWidget(), QListWidget(), []
    for work in (lambda: said.append(()), lambda a: said.append((a,)),
                 lambda *a: said.append(a)):
        lst.currentRowChanged.connect(kept(owner, work))
    lst.addItems(["one", "two"])
    said.clear()
    lst.setCurrentRow(1)
    assert sorted(said) == [(), (1,), (1,)]
    said.clear()
    sip.delete(owner)
    lst.setCurrentRow(0)
    assert said == []
    sip.delete(lst)


def test_a_part_that_is_going_stays_whole_until_qt_deletes_it(qapp):
    import gc
    from PyQt6 import sip
    from PyQt6.QtCore import QTimer
    from PyQt6.QtWidgets import QWidget
    from src.ui import kept
    home, rang = QWidget(), []

    class Part(QWidget):
        def __init__(self):
            super().__init__(home)
            self.timer = QTimer(self)
            self.timer.timeout.connect(lambda: rang.append(self.objectName()))
    part = Part()
    part.setObjectName("old")
    kept.let_go(part)
    del part
    gc.collect()
    (old,) = [p for p in kept._GOING.values() if p.objectName() == "old"]
    old.timer.timeout.emit()
    assert rang == ["old"]
    sip.delete(old)                                          # as Qt does in its own time
    assert old not in kept._GOING.values()
    sip.delete(home)


def test_a_chapters_text_is_watched_once(qapp):
    """The note that it is watched was on Python's object for the document,
    which does not last: it was watched again each time."""
    import gc
    from PyQt6.QtWidgets import QTextEdit, QWidget
    from src.ui import source_links_ui
    from src.ui.kept import _Kept
    ce = QWidget()
    ce.editor = QTextEdit(ce)
    for _ in range(3):
        source_links_ui._watch(ce)
        gc.collect()
    assert len([c for c in ce.children() if type(c) is _Kept]) == 1


def _getter(node):
    return node.func.attr if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) else ""


def _loose(tree):
    """Lines where a lambda or an inner function is connected straight to a
    borrowed part's signal."""
    found = set()
    for fn in ast.walk(tree):
        if not isinstance(fn, ast.FunctionDef):
            continue
        inner = {n.name for n in ast.walk(fn) if isinstance(n, ast.FunctionDef) and n is not fn}
        held = {ast.unparse(t) for n in ast.walk(fn) if isinstance(n, ast.Assign)
                and _getter(n.value) in BORROWED for t in n.targets if isinstance(t, ast.Name)}
        for n in ast.walk(fn):
            if _getter(n) != "connect" or not n.args or not isinstance(n.func.value, ast.Attribute):
                continue
            part, work = n.func.value.value, n.args[0]
            if (_getter(part) in BORROWED or ast.unparse(part) in held) and (
                    isinstance(work, ast.Lambda)
                    or isinstance(work, ast.Name) and work.id in inner):
                found.add(n.lineno)
    return sorted(found)


def test_the_watch_finds_one():
    assert _loose(ast.parse("def f(t):\n    h = t.header()\n    h.moved.connect(lambda: 1)\n"
                            "    t.model().reset.connect(t.fit)\n")) == [3]


def test_none_is_connected_loose():
    loose = {p.name: _loose(ast.parse(p.read_text(encoding="utf-8")))
             for p in sorted((ROOT / "src").rglob("*.py")) if not p.name.startswith("._")}
    loose = {k: v for k, v in loose.items() if v}
    # after a fix: the document is kept on purpose (``_docs``) until it has gone
    assert set(loose) <= {"answer_scores_ui.py"} and len(loose.get("answer_scores_ui.py", [])) <= 2, loose


#: Where a lambda on ``destroyed`` is safe (round 299): the part that says it
#: is going is held by a list of the module's own until then, so Python never
#: throws it away in a ring and the lambda cannot be emptied first.
HELD_UNTIL_GONE = {"answer_scores_ui.py": 1,   # the document, in ``_docs``
                   "kept.py": 1,               # the part, in ``_GOING``
                   "model_pages.py": 1}        # the page, in ``per_task_model_picker._live``


def _loose_on_going(tree):
    """Lines where a lambda or an inner function is connected straight to a
    ``destroyed`` signal (``kept(...)`` or a method is what it should be)."""
    found = set()
    for fn in ast.walk(tree):
        if not isinstance(fn, ast.FunctionDef):
            continue
        inner = {n.name for n in ast.walk(fn) if isinstance(n, ast.FunctionDef) and n is not fn}
        for n in ast.walk(fn):
            if _getter(n) != "connect" or not n.args or not isinstance(n.func.value, ast.Attribute):
                continue
            work = n.args[0]
            if n.func.value.attr == "destroyed" and (
                    isinstance(work, ast.Lambda)
                    or isinstance(work, ast.Name) and work.id in inner):
                found.add(n.lineno)
    return sorted(found)


def test_the_going_watch_finds_one():
    src = ("def f(w, s):\n    w.destroyed.connect(lambda *_: s.clear())\n"
           "    def gone(*_a):\n        pass\n    w.destroyed.connect(gone)\n"
           "    w.destroyed.connect(kept(w, lambda: 1))\n    w.destroyed.connect(s.clear)\n")
    assert _loose_on_going(ast.parse(src)) == [2, 5]


def test_nothing_is_told_of_its_own_going_through_a_loose_function():
    """Round 294 mended ``background.py``; round 299 the same in
    ``world_as_of``, ``listen_mark``, ``beside_window``, ``main_window``,
    ``relation_page`` and the three notices (which ended the process:
    ``test_store_notice.py``). Failed before round 299 with those eight lines."""
    loose = {p.name: _loose_on_going(ast.parse(p.read_text(encoding="utf-8")))
             for p in sorted((ROOT / "src").rglob("*.py")) if not p.name.startswith("._")}
    loose = {k: len(v) for k, v in loose.items() if v}
    assert loose == HELD_UNTIL_GONE, loose
