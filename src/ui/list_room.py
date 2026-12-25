"""Room for the list, a screen and the side panel (piece E.2;
docs/publishing/simple_layout.md, *Room*).

Where the list, a screen other than Write and the side panel would leave the
screen under 420 px (the width each screen was proved to fit, U.3b), or under
the least the screens take where that is more (496 px in Nocturne, with the
lines of tabs over them), opening
the list closes the panel and opening the panel closes the list: the one
opened last wins, and the list when neither was opened (a screen come to with
both open). On Write the page gives way, as it always did. Nothing closed
here opens again by itself, and nothing here is remembered.
"""

from __future__ import annotations

from typing import Any, Optional

LEAST = 420                      # a screen's least width beside the two
LIST, PANEL = "list", "panel"


def _deleted(obj: Any) -> bool:
    try:
        from PyQt6 import sip
        return obj is None or sip.isdeleted(obj)
    except Exception:
        return obj is None


def _same(a: Any, b: Any) -> bool:
    """One Qt object, though handed back as two Python ones."""
    from PyQt6 import sip
    try:
        return sip.unwrapinstance(a) == sip.unwrapinstance(b)
    except (TypeError, RuntimeError):
        return a is b


def on_write(main_window: Any) -> bool:
    from src.ui import chapters_away
    return (_same(chapters_away._current(main_window), main_window.manuscript_editor)
            and not chapters_away._write_out(main_window))


def opening(main_window: Any, what: str) -> None:
    """``what`` is about to be opened by the writer: it is the one to keep."""
    if not _deleted(main_window):
        main_window._opened_last = what


def list_width(main_window: Any) -> int:
    """The width the writer dragged the list to, or its full 250 px."""
    box = main_window.chapters_away
    kept = getattr(main_window, "_list_width", 0) or box.maximumWidth()
    return max(box.minimumWidth(), min(kept, box.maximumWidth()))


def dragged(main_window: Any) -> None:
    """A divider was dragged: the list's width is the writer's."""
    box = getattr(main_window, "chapters_away", None)
    if not _deleted(box) and box.isVisible():
        main_window._list_width = box.width()


def settle(main_window: Any, opened: Optional[str] = None) -> None:
    """Close one of the two if there is no room for both."""
    mw = main_window
    try:
        if opened:
            opening(mw, opened)
        if _deleted(mw) or not mw.isVisible():
            return                               # not its size yet
        me, side = getattr(mw, "manuscript_editor", None), getattr(mw, "chat_side", None)
        left, right = getattr(mw, "chapters_away", None), getattr(side, "box", None)
        if me is None or _deleted(left) or left.isHidden():
            return
        splitter = mw.main_splitter
        if not _deleted(right) and not right.isHidden() and not on_write(mw):
            room = (splitter.width() - list_width(mw) - right.minimumWidth()
                    - 2 * splitter.handleWidth())
            if room < _least(splitter, left):
                if getattr(mw, "_opened_last", LIST) == PANEL:
                    from src.ui import list_strip
                    list_strip.set_open(me, False)
                    return
                side.hide_chat(for_room=True)   # LF.12: not closed by the writer
        from src.ui.soon import soon
        soon(lambda: _share(mw), mw, splitter)   # once the splitter has laid them out
    except Exception as e:                       # both stay: nothing is lost
        print(f"[list room] {e}")


def _least(splitter: Any, left: Any) -> int:
    screen = splitter.widget(splitter.indexOf(left) + 1)
    return max(LEAST, screen.minimumSizeHint().width())


def _share(main_window: Any) -> None:
    """The list has the width the writer gave it and the screen its least;
    the side panel gives."""
    try:
        mw, splitter, left = main_window, main_window.main_splitter, main_window.chapters_away
        if left.isHidden() or not splitter.isVisible():
            return
        sizes, width = splitter.sizes(), list_width(mw)
        a = splitter.indexOf(left)
        b, right = a + 1, splitter.widget(a + 2)
        beside = right is not None and not right.isHidden()
        least = _least(splitter, left)
        if sizes[a] == width and (sizes[b] >= least or not beside):
            return
        both = sizes[a] + sizes[b] + (sizes[a + 2] if beside else 0)
        sizes[a] = width
        if beside:
            sizes[a + 2] = max(right.minimumWidth(), min(sizes[a + 2], both - width - least))
        sizes[b] = both - width - (sizes[a + 2] if beside else 0)
        splitter.setSizes(sizes)
    except Exception as e:
        print(f"[list room] {e}")


def share_split(manuscript_editor: Any, panel: Any) -> None:
    """⇅ Split View: the page 60 and the draft beside it 40, whatever else is
    in Write's splitter (the list, when Write is on its own) as it is."""
    splitter = manuscript_editor._write_splitter
    sizes = splitter.sizes()
    total = sum(sizes) or splitter.width()
    if total <= 0:
        return
    page, beside = splitter.indexOf(manuscript_editor.editor_container), splitter.indexOf(panel)
    kept = sum(n for i, n in enumerate(sizes) if i not in (page, beside))
    remaining = max(total - kept, 400)
    sizes[page], sizes[beside] = int(remaining * 0.6), int(remaining * 0.4)
    splitter.setSizes(sizes)
