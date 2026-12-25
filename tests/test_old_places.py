"""LF.8: no words on screen send a writer to a place, or a name, that the pass
"Write made plain" took away (docs/publishing/write_made_plain.md, *Chat's
head*, last lines). Read from the source: the words in ``src/ui`` and in the
parts of ``src/ai`` that make words for the screen, less the docstrings."""

from __future__ import annotations

import ast
import re
import warnings
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

#: What the old places were called.
OLD = re.compile(
    r"Tests tab|Review ▾|Analyze ▾|Tests ▾|✓ Checks ▾|Companion"
    r"|Reader tab|Whole book tab|Mode:|General Assistant|Writer Mode|Discuss Plot"
    r"|Mark beat done|Delete beat\?|draft #"
    r"|Export audio file|(?i:generate a? ?TTS doc|TTS document)|Generate TTS\*\*|Generate TTS button")   # LF.8c

#: Where one of them is right, by file: (words, why).
ALLOWED = {
    "src/ui/chat_widget.py": ("General Assistant", "Writer Mode", "Discuss Plot"),   # "Was “…”", in the tooltips
    "src/ui/chapter_parts.py": ("🔍 Analyze ▾",),     # the older button, never drawn; its menu is More reports ▾'s
    # The names the parts are known by in the code, where the panel gives its own (never drawn).
    "src/ui/companion_panel.py": ("CompanionBanner {…", "Companion"),
    "src/ui/feedback_whole.py": ("Companion",),
    "src/ui/panel_tabs.py": ("Companion",),
    "src/ui/panel_away.py": ("bookCompanion",),
    # Another "Mode": how a rewrite was made, or a clip is played.
    "src/ui/ai_debug_panel.py": ("Mode:",), "src/ui/llm_package_dialog.py": ("Mode:",),
    "src/ui/grader_widget.py": ("Mode:",),
    "src/ui/video_studio/slide_editor_dialog.py": ("Mode:",),
}


def _strings(path):
    """(line, words) of each string that is not a docstring or a printed note."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        tree = ast.parse(path.read_text(encoding="utf-8"))
    quiet = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Expr):
            inner = node.value
            printed = isinstance(inner, ast.Call) and getattr(inner.func, "id", "") == "print"
            if isinstance(inner, ast.Constant) or printed:
                quiet |= {id(x) for x in ast.walk(node)}
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in quiet:
            yield node.lineno, node.value


def _files():
    yield from sorted((ROOT / "src" / "ui").rglob("*.py"))
    yield from (f for f in sorted((ROOT / "src" / "ai").rglob("*.py"))
                if f.name != "chat_prompts.py")       # what a model is told, not what is shown


def _allowed(name, text, found):
    for ok in ALLOWED.get(name, ()):
        if ok in ("Companion", "🔍 Analyze ▾", "bookCompanion"):
            if text == ok:
                return True
        elif ok.startswith("CompanionBanner"):
            if text.lstrip().startswith("CompanionBanner {"):
                return True
        elif found in ok or ok in text:
            return True
    return False


def test_no_words_name_a_place_that_is_gone():
    left = []
    for path in _files():
        name = path.relative_to(ROOT).as_posix()
        for line, text in _strings(path):
            m = OLD.search(text)
            if m is not None and not _allowed(name, text, m.group(0)):
                left.append(f"{name}:{line}: {text[:100]!r}")
    assert not left, "\n".join(left)


def test_the_scan_sees_an_old_name(tmp_path):
    f = tmp_path / "x.py"
    f.write_text('"""Tests tab"""\nprint("[x] in the Companion")\nTIP = "Open the Tests tab"\n',
                 encoding="utf-8")
    assert [t for _n, t in _strings(f) if OLD.search(t)] == ["Open the Tests tab"]


def test_every_exception_is_still_needed():
    for name, words in ALLOWED.items():
        texts = [t for _n, t in _strings(ROOT / name)]
        for ok in words:
            assert any(ok.rstrip("…") in t for t in texts), f"{name}: {ok}"
