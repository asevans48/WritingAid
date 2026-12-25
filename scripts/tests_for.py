"""Which tests to run for what a piece changed.

    venv/bin/python scripts/tests_for.py --start          # when a piece starts
    venv/bin/python scripts/tests_for.py                  # what to run, and why
    venv/bin/python scripts/tests_for.py --run            # run it
    venv/bin/python scripts/tests_for.py src/data/x.py …  # for these files only

``--start`` notes every file as it is (in ``.cache/``, which git ignores), so
that a later call knows what *this* piece changed and not what the rounds
before it left uncommitted. Without it, everything uncommitted counts.

Chosen, nearest first:

1. tests changed or added themselves, and tests that import or name a
   changed file;
2. tests one module further away (they import something that imports it);
3. ``ALWAYS``: opening, saving, older projects unchanged, the window.

Nearly every file is reached by the main window, which most screen tests
build, so a way through a module that imports more than ``HUB`` others does
not count: those tests are named as left for the full suite. This is a
choice of tests, not a proof: the full suite still runs when CLAUDE.md says.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import warnings
from pathlib import Path
from typing import Dict, Iterable, List, Set, Tuple

ROOT = Path(__file__).resolve().parent.parent
NOTE = Path(".cache") / "tests_for.json"
HUB = 60                # a module importing more of the app's files than this
FURTHEST = 2            # 1: the test names the file; 2: one module between
MOST = 90               # test files; the nearest are kept
ALWAYS = ("test_project_compat.py", "test_save_guard.py", "test_harden_saving.py",
          "test_project_safety_check.py", "test_window_start.py", "test_state_files.py")
WATCHED = ("src", "tests", "scripts")
_PATH = re.compile(r"^(?:src|scripts|tests)/[\w/.-]+$")
_MODULE = re.compile(r"^(?:src|scripts|tests)(?:\.\w+)+$")


# ── What changed ───────────────────────────────────────────────────────

def files(root: Path) -> List[str]:
    """Every watched file, as ``src/…``; compiled files left out."""
    found = [p for top in WATCHED for p in (root / top).rglob("*")
             if p.is_file() and "__pycache__" not in p.parts and p.name != ".DS_Store"]
    if (root / "main.py").exists():
        found.append(root / "main.py")
    return sorted(p.relative_to(root).as_posix() for p in found)


def note(root: Path) -> Dict[str, str]:
    return {f: hashlib.sha1((root / f).read_bytes()).hexdigest() for f in files(root)}


def since(root: Path, before: Dict[str, str]) -> List[str]:
    now = note(root)
    return sorted(f for f in set(now) | set(before) if now.get(f) != before.get(f))


def uncommitted(root: Path) -> List[str]:
    out = subprocess.run(["git", "status", "--porcelain", "-uall", "-z", "--no-renames"],
                         cwd=root, capture_output=True, text=True, check=True).stdout
    names = [line[3:] for line in out.split("\0") if line]
    return sorted(n for n in names if n.split("/")[0] in WATCHED or n == "main.py")


# ── What needs what ────────────────────────────────────────────────────

class Needs:
    """Which of the app's files each Python file imports or names."""

    def __init__(self, root: Path, gone: Iterable[str] = ()) -> None:
        self.root = root
        self.all = files(root)
        self._known = set(self.all) | set(gone)      # a file taken away still has users
        self._data: Dict[str, Set[str]] = {}
        for f in self.all:
            if not f.endswith(".py"):
                self._data.setdefault(Path(f).name, set()).add(f)
        self.of = {f: self._read(f) for f in self.all if f.endswith(".py")}
        self.users: Dict[str, Set[str]] = {}
        for f, needs in self.of.items():
            for n in needs:
                self.users.setdefault(n, set()).add(f)

    def module(self, dotted: str) -> Set[str]:
        """The file of a dotted name, or of the longest start of it that is
        one (``src.data.x.load`` is a name in ``src/data/x.py``)."""
        parts = dotted.split(".")
        while parts:
            base = "/".join(parts)
            for f in (f"{base}.py", f"{base}/__init__.py"):
                if f in self._known:
                    return {f}
            parts.pop()
        return set()

    def _read(self, f: str) -> Set[str]:
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")      # an old file's stray backslash
                tree = ast.parse((self.root / f).read_text(encoding="utf-8"))
        except (SyntaxError, UnicodeDecodeError):
            return set()
        package = f.split("/")[:-1]
        test = f.startswith("tests/")
        got: Set[str] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for a in node.names:
                    got |= self._name(a.name)
            elif isinstance(node, ast.ImportFrom):
                base = node.module or ""
                if node.level:
                    base = ".".join(package[:len(package) - node.level + 1]
                                    + ([base] if base else []))
                for a in node.names:
                    got |= self._name(f"{base}.{a.name}")
            elif isinstance(node, ast.Constant) and isinstance(node.value, str):
                text = node.value
                if len(text) > 200:
                    continue
                if _PATH.match(text) and text in self._known:
                    got.add(text)
                elif _MODULE.match(text):
                    got |= self.module(text)
                elif test or f.startswith("scripts/"):
                    got |= self._data.get(Path(text).name, set()) if text else set()
                    if text.endswith(".py"):
                        got |= {p for p in (f"scripts/{text}", f"tests/{text}")
                                if p in self._known}
            elif test and isinstance(node, ast.arg) and node.arg == "main_window":
                got |= self.module("src.ui.main_window")      # the shared fixture
        got.discard(f)
        return got

    def _name(self, dotted: str) -> Set[str]:
        if dotted.split(".")[0] in WATCHED:
            return self.module(dotted)
        for top in ("scripts", "tests"):         # a script put on the path by a test
            if f"{top}/{dotted.split('.')[0]}.py" in self._known:
                return {f"{top}/{dotted.split('.')[0]}.py"}
        return set()

    def is_hub(self, f: str) -> bool:
        return len(self.of.get(f, ())) > HUB


def is_test(f: str) -> bool:
    return f.startswith("tests/") and Path(f).name.startswith("test_") and f.endswith(".py")


def choose(needs: Needs, changed: Iterable[str]) -> Tuple[Dict[str, Tuple[int, str]], Set[str]]:
    """({test: (how far, through what)}, tests reached only from further off
    or through a hub)."""
    changed = list(changed)
    here = {f for f in changed if f in set(needs.all)}
    chosen: Dict[str, Tuple[int, str]] = {f: (0, "changed") for f in here if is_test(f)}
    edge = {f: f for f in changed}
    if any(f.endswith("conftest.py") for f in changed):
        return {f: (1, "conftest.py") for f in needs.all if is_test(f)}, set()
    seen = set(edge)
    for far in range(1, FURTHEST + 1):
        further: Dict[str, str] = {}
        for f in sorted(edge):
            if far > 1 and needs.is_hub(f):
                continue
            for user in sorted(needs.users.get(f, ())):
                if is_test(user):
                    chosen.setdefault(user, (far, f))
                elif user not in seen:
                    further[user] = f
        seen |= set(further)
        edge = further
    reached, todo = set(changed), list(changed)
    while todo:
        for user in needs.users.get(todo.pop(), ()):
            if user not in reached:
                reached.add(user)
                todo.append(user)
    for name in ALWAYS:
        if f"tests/{name}" in set(needs.all):
            chosen.setdefault(f"tests/{name}", (FURTHEST + 1, "always"))
    return chosen, {f for f in reached if is_test(f)} - set(chosen)


def nearest(chosen: Dict[str, Tuple[int, str]], most: int = MOST) -> List[str]:
    """At most ``most`` files, the nearest first; ``ALWAYS`` is never cut,
    whatever reason it was first chosen for."""
    always = {f"tests/{name}" for name in ALWAYS} & set(chosen)
    order = sorted(chosen, key=lambda f: (chosen[f][0], f))
    rest = [f for f in order if f not in always][:max(0, most - len(always))]
    keep = always | set(rest)
    return [f for f in order if f in keep]


# ── The command ────────────────────────────────────────────────────────

def command(tests: List[str]) -> List[str]:
    return [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-n", "4", *tests]


def main(argv: List[str] | None = None, root: Path = ROOT) -> int:
    ask = argparse.ArgumentParser(description="Which tests to run for what a piece changed.")
    ask.add_argument("files", nargs="*", help="only these files")
    ask.add_argument("--start", action="store_true", help="note every file as it is now")
    ask.add_argument("--uncommitted", action="store_true", help="everything git has not got")
    ask.add_argument("--run", action="store_true")
    ask.add_argument("--most", type=int, default=MOST, help=f"test files at most ({MOST})")
    a = ask.parse_args(argv)
    kept = root / NOTE
    if a.start:
        kept.parent.mkdir(exist_ok=True)
        kept.write_text(json.dumps(note(root)), encoding="utf-8")
        print(f"Noted {len(files(root))} files. Run this again when the piece is built.")
        return 0
    if a.files:
        changed, said = [Path(f).as_posix() for f in a.files], "the files named"
        missing = [f for f in changed if not (root / f).exists()]
        if missing:
            print("No such file: " + ", ".join(missing))
            return 2
    elif kept.exists() and not a.uncommitted:
        changed, said = since(root, json.loads(kept.read_text(encoding="utf-8"))), "since --start"
    else:
        changed, said = uncommitted(root), "not committed"
    if not changed:
        print(f"Nothing changed ({said}).")
        return 0
    needs = Needs(root, gone=changed)
    chosen, left = choose(needs, changed)
    tests = nearest(chosen, a.most)
    cut = len(chosen) - len(tests)
    print(f"Changed ({said}): {len(changed)}")
    for f in changed:
        print(f"  {f}")
    print(f"\nTests to run: {len(tests)} of {sum(map(is_test, needs.all))} files")
    for f in tests:
        far, why = chosen[f]
        print(f"  {f}" + ("" if far == 0 else f"   ({why})"))
    if cut:
        print(f"\n{cut} more are as near but over --most {a.most}: left for the full suite.")
    if left:
        print(f"\nLeft for the full suite: {len(left)} reached only from further off"
              " or through the main window.")
    if not a.run:
        print("\nAdd --run to run them.")
        return 0
    sys.stdout.flush()
    with tempfile.TemporaryDirectory(prefix="writingaid-tests-home-",
                                     ignore_cleanup_errors=True) as home:
        env = dict(os.environ, HOME=home, QT_QPA_PLATFORM="offscreen")
        return subprocess.run(command(tests), cwd=root, env=env).returncode


if __name__ == "__main__":
    raise SystemExit(main())
