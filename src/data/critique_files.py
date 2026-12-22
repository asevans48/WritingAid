"""Whose critiques are in a folder's old shared file (round 242).

``critique_history.json`` and ``critique_resume.json`` were named by folder,
so two projects saved in one folder shared them. Each project now has its
own, R.7's way (``state_files``)::

    Teller County.writerproj  →  Teller County.critique_history.json
                                 Teller County.critique_resume.json

**The old shared file is only ever read,** and only while the project has no
file of its own: never written, moved, renamed or deleted.

Which of the old file's runs are this project's (:func:`mine`):

* **The only project the folder has known:** all of them.
* **Otherwise,** a run is this project's when its place in the file names one
  of this project's subprojects (their ids are never shared), or when a
  chapter in it has a title of this project's own: not a title any project
  may have ("Chapter 1", "Prologue"), and in no other project of the folder.
  Anything else is left out, and stays where it is in the old file.

"Known" counts the project files beside this one and the projects whose other
side files are still there. A drive's ``._`` twins of files are not files of
the writer's. Nothing here writes. No Qt.
"""

from __future__ import annotations

import json
import re
import threading
from pathlib import Path
from typing import Any, Dict, FrozenSet, List, Optional, Tuple

from src.data import state_files

#: Side files every project gets early: they show that a project was here.
_TELLTALES = (".readiness.json", ".companion_state.json", ".critique_history.json",
              ".critique_resume.json")
_PROJECT = re.compile(r"\.writerproj(?:\.json)?$", re.I)
_NUMBER = (r"(?:\d+|[ivxlc]+|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|"
           r"thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty)")
#: Titles any project may have.
_ANY = re.compile(rf"^(?:(?:new |untitled |the )?(?:chapter|part|episode|scene|section|act|book|"
                  rf"article|interlude|prologue|epilogue|introduction|intro|preface|foreword|"
                  rf"afterword|conclusion|ending|end|opening|beginning|start|draft|notes?|"
                  rf"trailer|pilot|untitled)?[\s.:#-]*(?:{_NUMBER})?(?:[\s-]{_NUMBER})?)$", re.I)

_lock = threading.Lock()
_seen: Dict[str, Tuple[Any, FrozenSet[str]]] = {}   # another project's titles, by its file


def telling(title: Any) -> bool:
    """A title that says whose chapter it is."""
    return not _ANY.match(str(title or "").strip())


def _folder(project: Any) -> Optional[Path]:
    pp = getattr(project, "project_path", "") or ""
    return Path(pp).parent if pp else None


def others(project: Any) -> Tuple[List[Path], bool]:
    """The other project files in the folder, and whether a project was here
    whose file has gone. A folder that cannot be read: (none, True)."""
    folder = _folder(project)
    if folder is None:
        return [], False
    me = Path(project.project_path)
    files, stems, side = [], {me.stem.lower()}, set()
    try:
        names = [p for p in folder.iterdir() if not p.name.startswith(".")]
    except OSError:
        return [], True
    for p in names:
        if _PROJECT.search(p.name):
            stems.add(p.stem.lower())
            if p.name.lower() != me.name.lower():
                files.append(p)
        else:
            for tail in _TELLTALES:
                if p.name.lower().endswith(tail):
                    side.add(p.name.lower()[:-len(tail)])
    return files, bool(side - stems)


def _titles_in(data: Any) -> FrozenSet[str]:
    out = set()

    def walk(x: Any) -> None:
        if isinstance(x, dict):
            for k, v in x.items():
                if k == "chapters" and isinstance(v, list):
                    out.update(str(c.get("title") or "") for c in v if isinstance(c, dict))
                if isinstance(v, (dict, list)):
                    walk(v)
        elif isinstance(x, list):
            for v in x:
                if isinstance(v, (dict, list)):
                    walk(v)
    walk(data)
    return frozenset(out - {""})


def titles_of(path: Path) -> Optional[FrozenSet[str]]:
    """Another project's chapter titles, read from its file and kept while
    the file is the same. None when it cannot be read."""
    try:
        st = path.stat()
        stamp = (st.st_mtime_ns, st.st_size)
        with _lock:
            kept = _seen.get(str(path))
        if kept is not None and kept[0] == stamp:
            return kept[1]
        got = _titles_in(json.loads(path.read_text(encoding="utf-8")))
    except Exception:                            # noqa: BLE001 — unreadable: not known
        return None
    with _lock:
        _seen[str(path)] = (stamp, got)
    return got


def _own(project: Any) -> Tuple[FrozenSet[str], FrozenSet[str]]:
    """(this project's subproject ids, its chapters' titles)."""
    ids, titles = set(), set()
    for scope, ms in project.iter_manuscripts():
        if scope:
            ids.add(str(scope))
        titles.update(str(c.title or "") for c in ms.chapters)
    return frozenset(ids), frozenset(titles - {""})


def _scope(key: str) -> str:
    """The subproject a key names: "chapter@<id>:…", "<kind>:<id>" or
    "analysis:<report>:<id>:…"; "" for the main manuscript or none."""
    if key.startswith("chapter@"):
        return key[len("chapter@"):].split(":", 1)[0]
    if key.startswith(("chapter:", "scope:")):
        return ""
    parts = key.split(":")
    if parts[0] == "analysis":
        parts = parts[2:]
        got = parts[0] if parts else ""
    else:
        got = parts[1] if len(parts) == 2 else ""
    return "" if got == "main" else got


def sole(project: Any) -> bool:
    """No other project is, or has been, in this project's folder."""
    files, gone = others(project)
    return not files and not gone


def mine(project: Any, data: Dict[str, Any]) -> Dict[str, Any]:
    """The old shared history's entries that are this project's."""
    if not data:
        return {}
    files, _gone = others(project)
    if not files and not _gone:
        return dict(data)
    try:
        ids, titles = _own(project)
    except Exception:                            # noqa: BLE001 — cannot tell: none claimed
        return {}
    elsewhere: Optional[set] = set()
    for p in files:
        got = titles_of(p)
        if got is None:
            elsewhere = None                     # it may be that one's: titles say nothing
            break
        elsewhere |= got
    out: Dict[str, Any] = {}
    for key, runs in data.items():
        scope = _scope(str(key))
        if scope:
            if scope in ids:
                out[key] = runs
            continue
        if elsewhere is None or not isinstance(runs, list):
            continue
        kept = [r for r in runs if _by_titles(r, titles, elsewhere)]
        if kept:
            out[key] = kept
    return out


def _by_titles(run: Any, titles: FrozenSet[str], elsewhere: set) -> bool:
    chapters = run.get("chapters") if isinstance(run, dict) else None
    names = {t for t in (chapters or {}) if telling(t)}
    return bool(names & titles) and not names & elsewhere


# ── The file to read ───────────────────────────────────────────────────

def old_path(project: Any, name: str) -> Optional[Path]:
    """The folder's old shared file, when there is one."""
    path = state_files.legacy_path(project, name)
    return path if path is not None and path.is_file() else None


__all__ = ["mine", "sole", "others", "telling", "titles_of", "old_path"]
