"""A chapter's video in the Studio: the ways in (piece F.10).

* **The manuscript tree's chapter right-click** has one new entry, after
  Move to ▸: **▶ Add a video…** while the chapter has none; once it has
  one, **▶ Video ▸** (Open “…” in the Studio for each, Add another video…,
  🎞 Arrange, transitions and voice-over…). Off while a manuscript draft
  is open (as Move to ▸ is).
* **The Studio's empty canvas right-click** (with a saved project) has
  **▶ Add a video…** after "Add scene here": a card for the chapter the
  Studio is on, or of its own on "All chapters" (the project's video).
* **A card's right-click** (a card with a chapter) has **🎞 Arrange,
  transitions and voice-over…**, which opens the chapter-deck editor
  (``ChapterDeckEditorDialog``, kept for this piece by D.12 and D.14):
  the chapter's cards in order, a transition into each, a length for each,
  voice-over over the whole, and Export MP4 or PowerPoint.
* **A manuscript's row** (S.1) has the same entry after Kind ▸: **▶ Add a
  video…**, or **▶ Video ▸** (Open “…” in the Studio, Add another video…)
  once it has one: a series' or season's trailer, a card with no chapter,
  kept in ``kind.json`` under ``"manuscript_videos"``.
* **A chapter with a video** shows ▶ beside it in the tree (only cards
  added this way count: ``chapter_video.marks``).

Adding a video copies it into the project (``chapter_video.add_video``;
the Studio's rule), switches to the Studio and selects the new card. A
file over 1 GB asks first, with its size and the free space. Nothing is
written for a project that has not been saved; it says so.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, List, Optional, Tuple

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QAction
from PyQt6.QtWidgets import QApplication, QFileDialog, QMenu, QMessageBox

from src.video_studio import chapter_video as cv

ADD = "▶ Add a video…"
VIDEO_MENU = "▶ Video"
ADD_ANOTHER = "Add another video…"
ARRANGE = "🎞 Arrange, transitions and voice-over…"
FILTER = ("Video (" + " ".join(f"*{e}" for e in cv.VIDEO_EXTS) + ");;All files (*)")
OPEN_LEN = 40


def _say(text: str, project: Any) -> str:
    from src.models.project_kind import say
    return say(project, text)


def _short(text: str, n: int = OPEN_LEN) -> str:
    text = " ".join((text or "").split())
    return text if len(text) <= n else text[: n - 1].rstrip() + "…"


def windows_for(widget: Any, project: Any = None) -> Tuple[Any, Any]:
    """(the main window, its Studio) for ``project``; (None, None) when
    there is none (a Write screen on its own, in a test)."""
    seen: List[Any] = []
    try:
        if widget is not None:
            seen.append(widget.window())
    except Exception:
        pass
    app = QApplication.instance()
    if app is not None:
        seen.extend(app.topLevelWidgets())
    for w in seen:
        sw = getattr(w, "video_studio_widget", None)
        if sw is not None and (project is None or getattr(sw, "_project", None) is project):
            return w, sw
    return None, None


def _tree_of(mw: Any, me: Any = None) -> Any:
    me = me or getattr(mw, "manuscript_editor", None)
    return getattr(me, "manuscript_tree", None)


# ── The chapter's right-click ──────────────────────────────────────────

def add_to_chapter_menu(me: Any, menu: QMenu) -> None:
    """The call line in ``ManuscriptEditor._show_chapter_context_menu``."""
    try:
        chapter = me._get_context_chapter()
        project = getattr(me, "project", None)
        if chapter is None or project is None or not hasattr(project, "iter_manuscripts"):
            return
        tree = getattr(me, "manuscript_tree", None)
        target = getattr(tree, "_menu_target", None) if tree is not None else None
        scope = target[0] if target and target[1] == chapter.id else \
            (getattr(project, "active_subproject_id", None) or None)
        entry = chapter_entry(me, menu, project, chapter, scope)
        _place(menu, entry, project)
    except Exception as e:                       # the menu still opens
        print(f"[chapter video] no entry: {e}")


def chapter_entry(me: Any, menu: QMenu, project: Any, chapter: Any, scope: Optional[str]) -> QAction:
    """▶ Add a video… (none yet) or ▶ Video ▸ (one or more)."""
    have = cv.cards(project, chapter.id)
    draft = getattr(me, "_active_draft", None) is not None

    def add():
        pick_and_add(me, project, chapter, scope, me=me)
    if not have:
        act = QAction(ADD, menu)
        act.setToolTip(_say("Choose a video file: it is copied into the project and becomes "
                            "a card for this chapter in the Studio, where you refine it.",
                            project))
        act.triggered.connect(lambda _=False: add())
        if draft:
            act.setEnabled(False)
        return act
    sub = QMenu(VIDEO_MENU, menu)
    sub.setToolTipsVisible(True)
    for scene in have:
        a = sub.addAction(f"Open “{_short(scene.name or 'video')}” in the Studio")
        a.setToolTip(scene.name or "")
        a.triggered.connect(lambda _=False, i=scene.id: open_from_write(me, project, i))
    sub.addSeparator()
    a = sub.addAction(ADD_ANOTHER)
    a.triggered.connect(lambda _=False: add())
    a.setEnabled(not draft)
    a = sub.addAction(ARRANGE)
    a.setToolTip(_say("The chapter's cards in order, a transition into each, voice-over "
                      "over the whole; export as MP4 or PowerPoint.", project))
    a.triggered.connect(lambda _=False: open_deck_editor(
        me, project, chapter.id, chapter_label(project, chapter)))
    return sub.menuAction()


# ── A manuscript's right-click (S.1) ───────────────────────────────────

def add_to_manuscript_menu(tree: Any, menu: QMenu, scope: Optional[str]) -> Optional[QAction]:
    """The call line in ``ManuscriptTree._manuscript_menu``: ▶ Add a video…
    (none yet) or ▶ Video ▸ for the manuscript ``scope`` (None: the main
    one). Its entries run when chosen (not through the menu's own table)."""
    try:
        me = tree.me
        project = getattr(me, "project", None)
        if project is None or not hasattr(project, "scope_label"):
            return None
        label = project.scope_label(scope)
        word = "main manuscript" if scope is None else "novella"
        have = cv.manuscript_cards(project, scope)

        def add():
            pick_and_add(me, project, None, scope, me=me, manuscript=True,
                         title=label)
        if not have:
            act = menu.addAction(ADD)
            act.setToolTip(_say(f"Choose a video file (a trailer for this {word}, say): it is "
                                f"copied into the project and becomes a card of this {word}'s "
                                "own in the Studio, where you refine it.", project))
            act.triggered.connect(lambda _=False: add())
            return act
        sub = menu.addMenu(VIDEO_MENU)
        sub.setToolTipsVisible(True)
        for scene in have:
            a = sub.addAction(f"Open “{_short(scene.name or 'video')}” in the Studio")
            a.setToolTip(scene.name or "")
            a.triggered.connect(lambda _=False, i=scene.id: open_from_write(me, project, i))
        sub.addSeparator()
        a = sub.addAction(ADD_ANOTHER)
        a.triggered.connect(lambda _=False: add())
        return sub.menuAction()
    except Exception as e:                       # the menu still opens
        print(f"[chapter video] no manuscript entry: {e}")
        return None


def _place(menu: QMenu, entry: QAction, project: Any) -> None:
    """After Move to ▸ (and its Undo), before the separator above Delete
    Chapter; at the end when that is not there."""
    acts = menu.actions()
    delete = next((a for a in acts if a.text() in ("Delete Chapter",
                                                   _say("Delete Chapter", project))), None)
    before = None
    if delete is not None:
        i = acts.index(delete)
        before = acts[i - 1] if i > 0 and acts[i - 1].isSeparator() else delete
    if before is not None:
        menu.insertAction(before, entry)
    else:
        menu.addAction(entry)


def chapter_label(project: Any, chapter: Any) -> str:
    num = getattr(chapter, "number", None)
    title = getattr(chapter, "title", "") or ""
    word = _say("Chapter", project)
    return f"{word} {num} — {title}" if num is not None and title else (title or f"{word} {num}")


# ── Adding ─────────────────────────────────────────────────────────────

def pick_and_add(parent: Any, project: Any, chapter: Any = None, scope: Optional[str] = None, *,
                 me: Any = None, sw: Any = None, mw: Any = None,
                 path: Optional[str] = None, manuscript: bool = False,
                 title: str = "") -> Optional[Any]:
    """Choose a video and make its card; then show it in the Studio.
    With ``manuscript`` (S.1) the card is the manuscript ``scope``'s own
    (``title`` its name). Returns the card, or None when nothing was added."""
    from src.ui import notify
    if project is None or cv.studio_root(project) is None:
        notify.empty(parent, "Save the project first",
                     "Save the project first, so the video can be kept beside it.")
        return None
    title = getattr(chapter, "title", "") if chapter is not None else (title or "")
    if path is None:
        path, _ = QFileDialog.getOpenFileName(
            parent, f"Add a video to “{_short(title)}”" if title else "Add a video",
            "", FILTER)
    if not path:
        return None
    src = Path(path)
    try:
        cv.check_file(src)
    except cv.VideoError as e:
        QMessageBox.warning(parent, "Not added", str(e))
        return None
    if mw is None or sw is None:
        mw2, sw2 = windows_for(parent, project)
        mw, sw = mw or mw2, sw or sw2
    root = cv.studio_root(project)
    size, free = cv.size_and_space(src, root)
    if free is not None and size > free:
        QMessageBox.warning(parent, "Not enough space",
                            f"{src.name} is {cv.nice_size(size)}, and only "
                            f"{cv.nice_size(free)} is free where the project is. "
                            "Nothing was copied.")
        return None
    if size > cv.BIG:
        where = f" ({cv.nice_size(free)} free)" if free is not None else ""
        reply = QMessageBox.question(
            parent, "Copy a large video?",
            f"{src.name} is {cv.nice_size(size)}. It will be copied into the project's "
            f"Studio folder{where}; your file stays where it is.\n\nCopy it?")
        if reply != QMessageBox.StandardButton.Yes:
            return None
    description = (f"The video for “{title}”." if title else "The project's video.")
    try:
        from src.data import script_marks
        if chapter is not None and script_marks.cue_list(project, chapter.content or ""):
            description += "\n\n" + script_marks.cue_list_text(project, chapter.content, title)
    except Exception as e:
        print(f"[chapter video] no cue list: {e}")
    QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
    try:
        scene, recorded = cv.add_video(project, src, chapter, root=root,
                                       description=description, in_main=scope is None,
                                       manuscript=manuscript, scope=scope)
    except cv.VideoError as e:
        QApplication.restoreOverrideCursor()
        QMessageBox.warning(parent, "Not added", str(e))
        return None
    QApplication.restoreOverrideCursor()
    tree = _tree_of(mw, me)
    if tree is not None:
        tree.schedule()
    if sw is not None:
        sw._canvas.refresh_all()
        sw.contentChanged.emit()                 # the project's autosave keeps the card
        open_card(mw, sw, scene.id, added=True)
    if not recorded:
        notify.notice(parent, "Video added",
                      "The card is in the Studio, but this project's kind file is from a newer "
                      "version of the app, so the chapter shows no ▶ here.")
    return scene


def add_from_studio(sw: Any) -> Optional[Any]:
    """The Studio's empty-canvas ▶ Add a video…: for the chapter the Studio
    is on, or of the project's own on All chapters."""
    project = getattr(sw, "_project", None)
    cid = sw._active_chapter_id() if project is not None else ""
    chapter, scope = None, None
    if cid and hasattr(project, "find_chapter_with_scope"):
        scope, chapter = project.find_chapter_with_scope(cid)
    mw, _ = windows_for(sw, project)
    return pick_and_add(sw, project, chapter, scope, sw=sw, mw=mw)


# ── Opening ────────────────────────────────────────────────────────────

def open_from_write(me: Any, project: Any, card_id: str) -> bool:
    mw, sw = windows_for(me, project)
    if sw is None:
        return False
    return open_card(mw, sw, card_id)


def open_card(mw: Any, sw: Any, card_id: str, added: bool = False) -> bool:
    """Show the Studio on the card: its chapter chosen, the card selected
    and in view, the status line saying what to do (or what is missing)."""
    studio = sw._studio()
    scene = studio.get_scene(card_id) if studio is not None else None
    if scene is None:
        return _elsewhere(mw, sw, card_id)
    if mw is not None:
        try:
            from src.ui import screen_groups
            screen_groups.show(mw, sw)
        except Exception as e:
            print(f"[chapter video] could not show the Studio: {e}")
    root = cv.studio_root(sw._project)
    before = [c.file_path for c in scene.clips]
    gone = cv.relink(scene, root)
    if [c.file_path for c in scene.clips] != before:
        sw.contentChanged.emit()                 # found in the project's own folder
    combo = sw._chapter_combo
    idx = combo.findData(scene.chapter_id or "")
    if idx < 0:
        idx = 0
    if combo.currentIndex() != idx:
        combo.setCurrentIndex(idx)
    else:
        sw._canvas.refresh_all()
    canvas = sw._canvas
    card = canvas._cards.get(card_id)
    if card is not None:
        canvas.scene().clearSelection()
        card.setSelected(True)
        canvas.centerOn(card)
    name = scene.name or "the video"
    if gone:
        sw._update_status(f"{cv.MISSING_NOTE}: “{name}” ({', '.join(gone)}). The card is kept; "
                          "right-click it ▸ 📤 Upload image / video… to add the file again.")
    else:
        sw._update_status(("Added " if added else "") + f"“{name}”. Double-click the card to "
                          "refine it; right-click it for transitions and voice-over.")
    return True


def _part_studio(project: Any, chapter_id: str) -> Any:
    if project is None:
        return None
    try:
        from src.models import subproject_studios
        return subproject_studios.studio_for_part(project, chapter_id)
    except Exception:
        return getattr(project, "video_studio", None)


def _elsewhere(mw: Any, sw: Any, card_id: str) -> bool:
    """B.2: the card is in another subproject's Studio. The Studio is shown
    with a line saying where; nothing is switched under the writer."""
    project = getattr(sw, "_project", None)
    try:
        from src.models import subproject_studios as sps
        scope, card = sps.find_card(project, card_id) if project is not None else (None, None)
    except Exception:
        scope, card = None, None
    if card is None:
        return False
    sp = project.get_subproject(scope) if scope not in (None, "main") else None
    name = sp.name if sp is not None else (project.get_main_manuscript().title or "")
    if mw is not None:
        try:
            from src.ui import screen_groups
            screen_groups.show(mw, sw)
        except Exception as e:
            print(f"[chapter video] could not show the Studio: {e}")
    sw._update_status(f"“{card.name or 'The video'}” is in {name}'s Studio: open {name} "
                      "to see it there.")
    return True


def open_deck_editor(parent: Any, project: Any, chapter_id: str, label: str,
                     sw: Any = None) -> Optional[Any]:
    """The chapter-deck editor on the chapter's cards. Returns the dialog
    after it closes (None when there was nothing to open)."""
    from src.ui import notify
    studio = _part_studio(project, chapter_id)     # B.2: the part's own Studio
    root = cv.studio_root(project)
    if root is None:
        notify.empty(parent, "Save the project first",
                     "Save the project first, so the deck can be kept beside it.")
        return None
    scenes = cv.chapter_scenes(project, chapter_id) if studio is not None else []
    if not scenes:
        notify.empty(parent, "Nothing to arrange",
                     _say("This chapter has no cards in the Studio yet.", project))
        return None
    changed = False
    for s in scenes:
        before = [c.file_path for c in s.clips]
        cv.relink(s, root)
        changed |= [c.file_path for c in s.clips] != before
    deck = next((d for d in studio.chapter_decks if d.chapter_id == chapter_id), None)
    if deck is not None:
        changed |= cv.add_missing_segments(deck, scenes) > 0
    from src.ui.video_studio import linked_cards_ui
    scenes = scenes + linked_cards_ui.deck_cards(project, studio, deck, scenes)   # B.8: linked segments
    from src.ui.video_studio.chapter_deck_editor import ChapterDeckEditorDialog
    holder: dict = {}

    def on_export(deck, chapter_scenes, output_path):
        box = getattr(holder.get("dlg"), "keep_sound_box", None)
        keep = bool(box is not None and box.isChecked())        # S.1: the tick, on to start
        ok, msg, skipped = cv.render_deck(deck, chapter_scenes, Path(output_path), root,
                                          **({"keep_sound": True} if keep else {}))
        dlg = holder.get("dlg")
        if dlg is None or not dlg.isVisible():   # never a box after its window closed
            return ok
        if skipped:
            msg += "\n\nLeft out (no file): " + ", ".join(skipped[:8]) + \
                ("…" if len(skipped) > 8 else "")
        if ok:
            QMessageBox.information(dlg, "Exported", msg)
        else:
            QMessageBox.warning(dlg, "Export failed", msg)
        return ok
    dlg = ChapterDeckEditorDialog(studio, chapter_id, label, scenes,
                                  root / "chapter_decks" / chapter_id, on_export,
                                  parent=parent)
    holder["dlg"] = dlg
    linked_cards_ui.deck_tools(dlg, project, studio)   # B.8: "＋ Card…" where this Studio links cards
    dlg.exec()
    holder.pop("dlg", None)
    if sw is None:
        _mw, sw = windows_for(parent, project)
    if sw is not None:
        sw._canvas.refresh_all()
        sw.contentChanged.emit()
        try:
            sw.flushSaveRequested.emit()
        except Exception:
            pass
    return dlg


# ── In the Studio (the call line in ``VideoStudioWidget._build_ui``) ───

def install(sw: Any) -> None:
    """The card note, a card's 🎞 entry and the empty canvas's ▶ Add a
    video…; and the tree's ▶ kept in step when a card changes."""
    try:
        canvas = sw._canvas
        canvas.card_note = lambda scene: cv.card_note(
            sw._project, scene, cv.studio_root(sw._project))
        canvas.extra_card_actions = lambda scene_id: _card_actions(sw, scene_id)
        canvas.extra_project_actions = lambda: _project_actions(sw)
        sw.contentChanged.connect(lambda: _tree_follows(sw))
    except Exception as e:
        print(f"[chapter video] not installed: {e}")


def _card_actions(sw: Any, scene_id: str):
    studio = sw._studio()
    scene = studio.get_scene(scene_id) if studio is not None else None
    project = sw._project
    if scene is None or not scene.chapter_id or project is None:
        return []
    chapter = None
    if hasattr(project, "find_chapter_with_scope"):
        _scope, chapter = project.find_chapter_with_scope(scene.chapter_id)
    label = chapter_label(project, chapter) if chapter is not None else (scene.name or "")
    cid = scene.chapter_id
    return [(ARRANGE, lambda: open_deck_editor(sw, project, cid, label, sw))]


def _project_actions(sw: Any):
    project = getattr(sw, "_project", None)
    if project is None or cv.studio_root(project) is None:
        return []
    return [(ADD, lambda: add_from_studio(sw))]


def _tree_follows(sw: Any) -> None:
    try:
        project = sw._project
        if project is None or not cv.listed(project):
            return
        mw, _ = windows_for(sw, project)
        tree = _tree_of(mw)
        if tree is not None:
            tree.schedule()
    except Exception:
        pass
