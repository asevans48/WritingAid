"""Who knows what from a character's page (piece C.9): Story ▸ Characters,
**🔎 Who knows what ▸** at the foot of the page, after 🎤 Interview….

The menu: *In the open chapter* (the chapter in Write, as the Tests tab's
🎬 Scene ▾ ▸ Who knows what reads it), then, below a line, the chapters of
the open manuscript that name this character, each opened in Write and read
there. The card opens in Write ▸ Details, as from the Tests tab. Hidden in a
true story (nothing here reads a real person). Nothing is stored or changed
by choosing it.
"""

from __future__ import annotations

import re
import weakref
from typing import Any, List, Optional, Tuple

from src.ai import character_tests as ct

BUTTON = "🔎 Who knows what ▸"
TIP = ("Who knows what: what this character and the others in a chapter know, don't know "
       "and assume, from the facts up to that chapter and who was in each scene. The result "
       "opens on Write, in Feedback under Reports.")
SHOWN = 20                                         # chapters listed; the open one first


def _window(page: Any) -> Any:
    try:
        return page.window()
    except Exception:
        return None


def _open_editor(page: Any) -> Any:
    win = _window(page)
    me = getattr(win, "manuscript_editor", None)
    return getattr(me, "current_chapter_editor", None) if me is not None else None


def _word(project: Any) -> str:
    from src.ai import who_knows
    return who_knows.chapter_word(project)


def chapters_naming(project: Any, character: Any) -> List[Tuple[str, str]]:
    """[(chapter id, "2. Low Tide")] of the open manuscript's chapters that
    name the character (the names only), in order."""
    from src.ai import character_prompts as cp
    index = cp.name_index([getattr(character, "name", "")])
    if not index or project is None:
        return []
    alts = "|".join(sorted((re.escape(v) for v in index), key=len, reverse=True))
    rx = re.compile(rf"\b({alts})\b")
    out = []
    try:
        chapters = list(project.manuscript.chapters)
    except Exception:
        return []
    for n, ch in enumerate(chapters, 1):
        if rx.search(ch.content or ""):
            title = (ch.title or "").strip() or f"{_word(project)} {n}"
            out.append((ch.id, f"{n}. {title}"))
    return out[:SHOWN]


def attach_page(page: Any, layout: Any) -> Any:
    """The call line on a character's page, after 🎤 Interview…."""
    try:
        from PyQt6.QtWidgets import QMenu, QPushButton
        project = getattr(page, "_project", None)
        btn = QPushButton(BUTTON)
        btn.setToolTip(TIP)
        btn.setAccessibleName("Who knows what")
        menu = QMenu(btn)
        ref = weakref.ref(page)
        menu.aboutToShow.connect(lambda: fill(ref(), menu))
        btn.setMenu(menu)
        layout.addWidget(btn)
        btn.setVisible(ct.offered(project))
        page.knows_btn = btn
        page.knows_menu = menu
        return btn
    except Exception as e:
        print(f"[knows] {e}")
        return None


def fill(page: Any, menu: Any) -> None:
    """The menu, made when it opens."""
    try:
        menu.clear()
        if page is None:
            return
        project = getattr(page, "_project", None)
        word = _word(project)
        ce = _open_editor(page)
        open_id = getattr(getattr(ce, "chapter", None), "id", "") if ce is not None else ""
        if ce is not None:
            title = getattr(ce.chapter, "title", "") or ""
            act = menu.addAction(f"In the open {word}" + (f": “{title}”" if title else ""))
            act.triggered.connect(lambda _=False: run_from_page(page, None))
        else:
            act = menu.addAction(f"Open a {word} in Write first")
            act.setEnabled(False)
        others = [(cid, label) for cid, label in chapters_naming(project, page.character)
                  if cid != open_id]
        if others:
            menu.addSection(f"Another {word} that names them")
            for cid, label in others:
                act = menu.addAction(label)
                act.triggered.connect(lambda _=False, c=cid: run_from_page(page, c))
    except Exception as e:
        print(f"[knows] {e}")


def run_from_page(page: Any, chapter_id: Optional[str] = None) -> bool:
    """Show Write on the chapter (the open one, or ``chapter_id``) and run
    Who knows what there. False when no chapter could be shown."""
    try:
        try:
            page.save_to_model()                     # the page as typed, into the character
        except Exception:
            pass
        win = _window(page)
        me = getattr(win, "manuscript_editor", None)
        if me is None:
            return False
        ce = getattr(me, "current_chapter_editor", None)
        if chapter_id and getattr(getattr(ce, "chapter", None), "id", "") != chapter_id:
            jump = getattr(win, "_jump_to_writer_for_chapter", None)
            if jump is not None:
                jump(chapter_id)
            ce = getattr(me, "current_chapter_editor", None)
        else:
            try:
                from src.ui import screen_groups
                screen_groups.show(win, me)            # Write, wherever it is
            except Exception as e:
                print(f"[knows] {e}")
        if ce is None or (chapter_id and getattr(ce.chapter, "id", "") != chapter_id):
            try:
                word = _word(getattr(page, "_project", None))
                win.statusBar().showMessage(f"Open the {word} in Write, then try again.", 6000)
            except Exception:
                pass
            return False
        from src.ui import tests_tab
        # E.3: the test's card comes up in the side panel by itself; the Tests
        # menu is not opened over it.
        tests_tab.run(ce, ct.KNOWS)
        return True
    except Exception as e:                           # never escape a slot
        print(f"[knows] {e}")
        return False
