"""The project's private values, read here so no model code reads the
private stores (piece A.5, 3 Dec).

``src/ai/privacy.py`` asks :func:`terms` for the list and only ever takes
the values *out* of what is sent; it never reads the sources or the
readers' notes itself (``tests/test_sources_list.py`` and
``tests/test_readers_comments.py`` hold the model code to that).

* In a true story: every value ``guest_sheet.private_values`` names.
* In fiction: each source's how-to-reach and notes, and an off-the-record
  source's name (a character's notes and secret are story material).
* In any project: the readers' names on the readers' notes.
* In any project: the turns of an interview brought in for a source (Z.9),
  of eight words or more, but not the quotes the writer picked from it.
* In any project: a reference's notes and file places brought in from a
  ``.bib`` or ``.ris`` file (Z.12, ``references.private_values``).
"""

from __future__ import annotations

from typing import Any, List


def _readers(project: Any) -> List[str]:
    names: List[str] = []
    try:
        from src.data import reader_notes

        def walk(x: Any) -> None:
            if isinstance(x, dict):
                r = x.get("reader")
                if isinstance(r, str) and r.strip():
                    names.append(r.strip())
                for v in x.values():
                    walk(v)
            elif isinstance(x, list):
                for v in x:
                    walk(v)
        walk(reader_notes.read(project))
    except Exception:
        pass
    return names


def _sources(project: Any) -> List[str]:
    out: List[str] = []
    try:
        from src.data import sources_store
        for s in sources_store.sources(project):
            out += [str(s.get("reach") or ""), str(s.get("notes") or "")]
            if s.get("on_record") is False:
                out.append(str(s.get("name") or ""))
    except Exception:
        pass
    return out


def terms(project: Any) -> List[str]:
    """Every private value of the project, longest first (3 letters or more)."""
    if project is None:
        return []
    out: List[str] = []
    try:
        from src.models import project_kind as pk
        true_story = pk.true_story(project)
    except Exception:
        true_story = False
    if true_story:
        try:
            from src.data import guest_sheet
            out += guest_sheet.private_values(project)
        except Exception:
            out += _sources(project)
    else:
        out += _sources(project)
    out += _readers(project)
    try:                                       # Z.12: a reference's notes and file places from a .bib
        from src.data import references
        out += references.private_values(project)
    except Exception:
        pass
    try:                                       # Z.9: an interview's turns, as a source's notes
        from src.data import interviews
        out += interviews.private_values(project)
    except Exception:
        pass
    clean = {" ".join(v.split()) for v in out if v and len(" ".join(v.split())) >= 3}
    return sorted(clean, key=len, reverse=True)
