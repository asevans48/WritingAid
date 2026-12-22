"""Pictures read after the screen is there, one at a time (SP.12).

A row of the Characters list and a card of the Studio's strip read their
picture, and made it small, while the screen was being painted: about 10 ms
each, so the Studio of a project with 48 of them took 150 ms longer to come
up, and every picture's whole file was waited for, from a slow drive too.

``get`` gives a painter the picture when it has been read. When it has not, it
answers None, as for a picture that is not there (the painter draws its
initials or its mark), and the picture is read in a quiet turn after, one a
turn, on the window's own thread; then what asked is painted again: the card
itself, or the list a row's delegate belongs to. **A list's viewport is never
kept:** Qt makes it, not PyQt, so ``sip.isdeleted`` goes on saying it is there
after it has gone, and painting it then stops the app.
The last asked is read first: what has been scrolled past can wait. Nothing is
stored, and what reads a picture at once still does (``characters_page.avatar``,
``scene_strip.thumb``: a preview, a picker).
"""

from __future__ import annotations

import os
from typing import Any, Callable, Dict, List, Tuple

from PyQt6 import sip

from src.ui.soon import soon

_waiting: Dict[str, Tuple[Callable[[], Any], List[Any]]] = {}     # key → reading it, who asked
_unread: Dict[str, Tuple[int, int]] = {}     # a file that is no picture, as it was then
_turning = False


def get(cache: Dict[str, Any], key: str, path: str, read: Callable[[], Any], widget: Any) -> Any:
    """``cache[key]``, or None and ``read`` (which puts it there) in a moment.
    ``widget``: the widget, or the row's delegate, as our own code made it."""
    if not path:
        return None
    if key in cache:
        return cache[key]
    stamp = _stamp(path)
    if stamp is None or _unread.get(key) == stamp:            # not there, or no picture: as before
        return None
    if widget is None:                                        # nothing to paint again: at once
        return read()
    asked = [w for w in _waiting.pop(key, (read, []))[1] if not sip.isdeleted(w)]
    if not any(sip.unwrapinstance(w) == sip.unwrapinstance(widget) for w in asked):
        asked.append(widget)
    _waiting[key] = (lambda: _read(key, stamp, read), asked)
    _soon()
    return None


def _paint_again(asker: Any) -> None:
    if not asker.inherits("QAbstractItemDelegate"):
        asker.update()
        return
    view = asker.parent()                                     # it lives as long as the list does
    if view is not None and not sip.isdeleted(view):
        view.viewport().update()


def coming(key: str) -> bool:
    """Whether that picture has been asked for and not read yet."""
    return key in _waiting


def waiting() -> int:
    return len(_waiting)


def finish() -> None:
    """Every picture asked for, read now (the harness's pictures of a screen)."""
    while _waiting:
        _turn(False)


def _stamp(path: str) -> Any:
    try:
        st = os.stat(path)
        return (st.st_mtime_ns, st.st_size)
    except OSError:
        return None


def _read(key: str, stamp: Tuple[int, int], read: Callable[[], Any]) -> None:
    try:
        got = read()
    except Exception as e:                                    # never stops the turns
        print(f"[pictures] {e}")
        got = None
    if got is None:
        _unread[key] = stamp


def _soon() -> None:
    global _turning
    if not _turning:
        _turning = True
        soon(_turn)


def _turn(on: bool = True) -> None:
    global _turning
    _turning = False
    from PyQt6.QtWidgets import QApplication
    if QApplication.instance() is None:                       # closing
        _waiting.clear()
        return
    while _waiting:
        key = next(reversed(_waiting))
        read, asked = _waiting.pop(key)
        asked = [w for w in asked if not sip.isdeleted(w)]
        if not asked:                                         # its screen has gone
            continue
        read()
        for w in asked:
            _paint_again(w)
        break
    if on and _waiting:
        _soon()
