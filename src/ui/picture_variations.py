"""Variations on Visuals (piece PC.11; points_of_change.md, *(B) Pictures
that change*, *What the writer sees*).

A picture's right-click on Visuals gains **Variations ▸** (Generate a
variation…, From a file…), **Shows ▸** (the project, each character, World ▸
by section and element, with ticks), **At a point ▸** (The start and every
point of change, in story order) and **Notes…**. The gallery draws each
picture's variations after it, smaller, in story order, each with its
point's name; **Show ▾** at the gallery's head groups the pictures by what
they show. Everything but Generate works with no model on any machine.

What is chosen is kept at once through PC.10 (``picture_changes``). A
generated variation is the original's prompt and the writer's *What
changes*, nothing else of the project's (danger 13), with the project's
private values taken out, sent with the original's seed to the backend the
writer chose in Settings, not enhanced, through today's worker; for a project
kept on the writer's own machines an online backend is never sent to
(``picture_sends.refused``): the box says why and offers From a file….

Every picture here is read at the size it is drawn (``scaled_reader``; the
cards through ``quiet_pictures``), never whole (danger 14).

Call lines in ``image_generator_widget.py`` and ``visuals_gallery.py``.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

from PyQt6 import sip
from PyQt6.QtCore import QRectF, QSize, Qt
from PyQt6.QtGui import QColor, QImageReader, QPixmap
from PyQt6.QtWidgets import (QApplication, QComboBox, QDialog, QDialogButtonBox, QFileDialog,
                             QFormLayout, QHBoxLayout, QInputDialog, QLabel, QLineEdit,
                             QListWidgetItem, QMenu, QMessageBox, QPlainTextEdit, QPushButton,
                             QVBoxLayout)

from src.data import change_points as cp
from src.data import picture_changes as pc
from src.ui import change_words as cw

ID_ROLE = Qt.ItemDataRole.UserRole
KIND_ROLE = Qt.ItemDataRole.UserRole + 1          # PIC, VAR or HEAD
POINT_ROLE = Qt.ItemDataRole.UserRole + 2         # the point's name, under a variation
PIC, VAR, HEAD = "picture", "variation", "heading"
ALL, BY = 0, 1
PICTURE_FILES = "Pictures (*.png *.jpg *.jpeg *.webp *.gif *.bmp);;All files (*)"


def _alive(w: Any) -> bool:
    try:
        return w is not None and not sip.isdeleted(w)
    except Exception:
        return False


def _project(widget: Any) -> Any:
    return getattr(widget, "project", None)


def _image(widget: Any, image_id: Any) -> Any:
    return next((im for im in getattr(widget, "images", None) or []
                 if getattr(im, "id", None) == image_id), None)


def label_of(image: Any) -> str:
    return getattr(image, "display_name", None) or \
        f"{getattr(image, 'image_type', '')}: {str(getattr(image, 'id', ''))[:8]}"


# ── Names ──────────────────────────────────────────────────────────────

def point_names(project: Any) -> Dict[str, str]:
    """Every point given out, by id, as the chooser names it."""
    if project is None:
        return {}
    from src.ui import change_points_ui as cpu
    return {pid: text for kind, text, pid in cpu.entries(project) if kind == cpu.POINT}


def shown_name(project: Any, item: Dict[str, Any]) -> str:
    """"The project", a character's name, "Place · The bridge"; "" for one no
    longer there."""
    kind = item.get("kind")
    if kind == pc.PROJECT:
        return cw.SHOWS_PROJECT
    if kind == pc.CHARACTER:
        who = next((c for c in getattr(project, "characters", None) or []
                    if str(getattr(c, "id", "")) == str(item.get("id"))), None)
        return (getattr(who, "name", "") or "").strip() if who is not None else ""
    if kind == pc.WORLD:
        from src.data import world_changes
        el = world_changes.element(project, str(item.get("section", "")), str(item.get("id", "")))
        if el is None:
            return ""
        word = cw.SECTION_WORDS.get(str(item.get("section")), str(item.get("section")))
        return f"{word} · {getattr(el, 'name', '') or ''}".strip()
    return ""


# ── The gallery's order ────────────────────────────────────────────────

@dataclass
class Row:
    kind: str                 # PIC, VAR or HEAD
    image_id: str = ""
    text: str = ""
    point: str = ""           # the point's name (VAR, and a PIC at a point)


def rows(widget: Any, mode: int = ALL) -> List[Row]:
    """What the gallery lists. All pictures: each picture in the gallery's
    order, its variations after it in story order (theirs after each).
    By what they show: a heading per thing shown, its pictures in story
    order; then Not attached to anything. With no project, the pictures as
    before."""
    images = list(getattr(widget, "images", None) or [])
    project = _project(widget)
    if project is None:
        return [Row(PIC, im.id, label_of(im)) for im in images]
    names = point_names(project)
    ids = {im.id for im in images}

    def pt(iid: str) -> str:
        return names.get(pc.point_of(project, iid), "")

    if mode == BY:
        out: List[Row] = []
        seen: set = set()
        keys: List[Tuple[str, str, str]] = []
        for im in images:
            for s in pc.shows_of(project, im.id):
                k = (s.get("kind", ""), str(s.get("section", "")), str(s.get("id", "")))
                if k not in keys:
                    keys.append(k)
        order = {pc.PROJECT: 0, pc.CHARACTER: 1, pc.WORLD: 2}
        keys.sort(key=lambda k: order.get(k[0], 3))
        for kind, section, eid in keys:
            title = shown_name(project, {"kind": kind, "section": section, "id": eid})
            if not title:
                continue
            got = pc.showing(project, kind, eid or None, section or None, images=images)
            if not got:
                continue
            out.append(Row(HEAD, "", title))
            for iid in got:
                seen.add(iid)
                out.append(Row(VAR if pc.variant_of(project, iid) in ids else PIC, iid,
                               label_of(_image(widget, iid)), pt(iid)))
        rest = [im for im in images if im.id not in seen]
        if rest and out:
            out.append(Row(HEAD, "", cw.NOT_ATTACHED))
        out += [Row(PIC, im.id, label_of(im), pt(im.id)) for im in rest]
        return out

    out = []
    placed: set = set()

    def add(iid: str, depth: int) -> None:
        if iid in placed:
            return
        placed.add(iid)
        out.append(Row(VAR if depth else PIC, iid, label_of(_image(widget, iid)), pt(iid)))
        for v in pc.variations_of(project, iid, images=images):
            add(v, depth + 1)

    for im in images:
        if pc.variant_of(project, im.id) in ids:       # drawn after its original
            continue
        add(im.id, 0)
    for im in images:                                  # a loop of variants: still listed
        add(im.id, 1)
    return out


def fill_list(widget: Any, select: Optional[str] = None) -> None:
    """The gallery's list as ``rows`` gives it (the chosen picture kept)."""
    lst = getattr(widget, "image_list", None)
    if not _alive(lst):
        return
    keep = select
    if keep is None and lst.currentItem() is not None:
        keep = lst.currentItem().data(ID_ROLE)
    combo = getattr(widget, "show_combo", None)
    mode = combo.currentIndex() if _alive(combo) else ALL
    grid = getattr(widget, "gallery_grid", None) is not None
    lst.blockSignals(True)
    lst.clear()
    chosen = None
    for row in rows(widget, mode):
        if row.kind == HEAD:
            item = QListWidgetItem(row.text if grid else row.text.upper())
            item.setFlags(Qt.ItemFlag.NoItemFlags)
        else:
            text = row.text
            if not grid:                               # Light's plain list
                if row.kind == VAR:
                    text = "    ↳ " + text
                if row.point:
                    text += f" · {row.point}"
            item = QListWidgetItem(text)
            item.setData(ID_ROLE, row.image_id)
            if row.point:
                item.setToolTip(cw.AT_POINT.format(point=row.point))
        item.setData(KIND_ROLE, row.kind)
        item.setData(POINT_ROLE, row.point)
        lst.addItem(item)
        if chosen is None and keep and row.image_id == keep:
            chosen = item
    lst.blockSignals(False)
    if chosen is not None:
        lst.setCurrentItem(chosen)


def install(widget: Any, list_layout: Any) -> None:
    """Show ▾ at the head of the gallery's list."""
    try:
        row = QHBoxLayout()
        row.addWidget(QLabel(cw.SHOW))
        combo = QComboBox()
        combo.setObjectName("galleryShow")
        combo.addItems([cw.SHOW_ALL, cw.SHOW_BY])
        combo.setToolTip(cw.SHOW_TIP)
        combo.currentIndexChanged.connect(lambda _i: fill_list(widget))
        row.addWidget(combo)
        row.addStretch()
        list_layout.insertLayout(0, row)
        widget.show_combo = combo
    except Exception as e:                       # the list stays as it was
        print(f"[picture variations] {e}")


# ── What the app knows about a picture ─────────────────────────────────

def facts_more(widget: Any, image: Any) -> List[str]:
    """For ``visuals_gallery.facts``: what it is made from, its point, what
    it shows."""
    project = _project(widget)
    if project is None or image is None:
        return []
    bits: List[str] = []
    orig = pc.variant_of(project, image.id)
    if orig:
        o = _image(widget, orig)
        bits.append(cw.VARIATION_OF.format(name=label_of(o)) if o is not None else cw.FROM_GONE)
    point = pc.point_of(project, image.id)
    name = point_names(project).get(point, "")
    if name:
        bits.append(cw.AT_POINT.format(point=name))
    who = [n for n in (shown_name(project, s) for s in pc.shows_of(project, image.id)) if n]
    if who:
        bits.append(cw.SHOWS_WHO.format(who=", ".join(who)))
    return bits


def delete_question(widget: Any, image: Any) -> str:
    project = _project(widget)
    if project is None or image is None:
        return cw.DELETE_ASK
    path = pc.resolve(project, image)
    shared = path is not None and not pc.may_delete_file(project, image, widget.images)
    text = cw.DELETE_ASK_SHARED if shared else cw.DELETE_ASK
    n = len(pc.variations_of(project, image.id, images=widget.images))
    return text + (cw.DELETE_VARIATIONS.format(n=n) if n else "")


# ── Reading at the size drawn ──────────────────────────────────────────

def file_of(widget: Any, image: Any) -> str:
    if image is None:
        return ""
    project = _project(widget)
    if project is not None:
        got = pc.resolve(project, image)
        return str(got) if got is not None else (getattr(image, "image_path", "") or "")
    return getattr(image, "image_path", "") or ""


def scaled_reader(path: str, w: int, h: int) -> QImageReader:
    """A reader that reads the picture at no more than ``w`` × ``h`` (its
    shape kept), never the whole picture first."""
    reader = QImageReader(str(path))
    reader.setAutoTransform(True)
    size = reader.size()
    if size.isValid():
        size.scale(w, h, Qt.AspectRatioMode.KeepAspectRatio)
        reader.setScaledSize(size)
    return reader


def preview(widget: Any, image: Any, w: int = 400, h: int = 400) -> QPixmap:
    path = file_of(widget, image)
    if not path or not Path(path).is_file():
        return QPixmap()
    img = scaled_reader(path, w, h).read()
    return QPixmap.fromImage(img) if not img.isNull() else QPixmap()


# ── The cards (Nocturne's grid) ────────────────────────────────────────

def pic_rect(index: Any, r: QRectF, pic_h: int) -> QRectF:
    """A variation's picture is drawn smaller, set in from its card."""
    if index.data(KIND_ROLE) == VAR:
        return QRectF(r.left() + 16, r.top() + 12, r.width() - 32, pic_h - 16)
    return QRectF(r.left() + 6, r.top() + 6, r.width() - 12, pic_h)


def chip_word(index: Any, kind_word: str) -> str:
    """A picture at a point shows the point's name on its chip; else its kind."""
    return index.data(POINT_ROLE) or kind_word


def paint_heading(painter: Any, option: Any, index: Any) -> bool:
    """A heading of By what they show, drawn as words in its cell."""
    if index.data(KIND_ROLE) != HEAD:
        return False
    from PyQt6.QtGui import QFont, QFontMetrics
    from src.ui import theme
    painter.save()
    f = QFont(option.font)
    f.setWeight(QFont.Weight.DemiBold)
    painter.setFont(f)
    painter.setPen(QColor(theme.color("text-soft")))
    r = QRectF(option.rect).adjusted(8, 8, -8, -8)
    text = QFontMetrics(f).elidedText(index.data(Qt.ItemDataRole.DisplayRole) or "",
                                      Qt.TextElideMode.ElideRight, int(r.width()) * 3)
    painter.drawText(r, int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
                            | Qt.TextFlag.TextWordWrap), text)
    painter.restore()
    return True


# ── The right-click ────────────────────────────────────────────────────

def _refresh(widget: Any, image_id: str) -> None:
    fill_list(widget, select=image_id)
    try:
        widget.content_changed.emit()
    except Exception:
        pass
    facts = getattr(widget, "gallery_facts", None)
    if _alive(facts):
        from src.ui import visuals_gallery
        im = _image(widget, image_id)
        facts.setText(visuals_gallery.facts(widget, im) if im is not None else "")


def toggle_shows(widget: Any, image_id: str, item: Dict[str, Any], on: bool) -> bool:
    project = _project(widget)
    now = pc.shows_of(project, image_id)
    key = (item.get("kind"), str(item.get("section", "")), str(item.get("id", "")))
    now = [s for s in now if (s.get("kind"), str(s.get("section", "")), str(s.get("id", ""))) != key]
    if on:
        now.append(item)
    ok = pc.link(project, image_id, shows=now)
    if ok:
        _refresh(widget, image_id)
    return ok


def set_point(widget: Any, image_id: str, point: str) -> bool:
    ok = pc.link(_project(widget), image_id, point=point)
    if ok:
        _refresh(widget, image_id)
    return ok


def set_notes(widget: Any, image_id: str, notes: str) -> bool:
    ok = pc.link(_project(widget), image_id, notes=notes)
    if ok:
        _refresh(widget, image_id)
    return ok


def add_to_menu(widget: Any, menu: QMenu, image_id: Any) -> None:
    """The four entries of PC.11, after today's. Nothing is kept until one
    is chosen."""
    image = _image(widget, image_id)
    project = _project(widget)
    if image is None or project is None:
        return
    menu.addSeparator()
    var = menu.addMenu(cw.VARIATIONS)
    gen = var.addAction(cw.GENERATE_VARIATION)
    why = backend_problem(project)
    gen.setToolTip(why or cw.GENERATE_VARIATION_TIP)
    gen.triggered.connect(lambda _=False: ask_variation(widget, image.id))
    ff = var.addAction(cw.FROM_FILE)
    ff.setToolTip(cw.FROM_FILE_TIP)
    ff.triggered.connect(lambda _=False: ask_from_file(widget, image.id))
    var.setToolTipsVisible(True)

    shows = menu.addMenu(cw.SHOWS)
    shows.setToolTipsVisible(True)
    have = {(s.get("kind"), str(s.get("section", "")), str(s.get("id", "")))
            for s in pc.shows_of(project, image.id)}

    def tick(m: QMenu, text: str, item: Dict[str, Any]) -> None:
        act = m.addAction(text or "(unnamed)")
        act.setCheckable(True)
        act.setChecked((item["kind"], str(item.get("section", "")), str(item.get("id", ""))) in have)
        act.toggled.connect(lambda on, it=dict(item): toggle_shows(widget, image.id, it, on))

    tick(shows, cw.SHOWS_PROJECT, {"kind": pc.PROJECT})
    people = [c for c in getattr(project, "characters", None) or [] if getattr(c, "id", None)]
    if people:
        shows.addSeparator()
    for c in people:
        tick(shows, (getattr(c, "name", "") or "").strip(), {"kind": pc.CHARACTER, "id": str(c.id)})
    from src.data import world_changes
    world = shows.addMenu(cw.SHOWS_WORLD)
    any_world = False
    for section, word in world_changes.sections():
        items = [e for e in getattr(project.worldbuilding, section, None) or []
                 if getattr(e, "id", None)]
        if not items:
            continue
        any_world = True
        sub = world.addMenu(word)
        for e in items:
            tick(sub, (getattr(e, "name", "") or "").strip(),
                 {"kind": pc.WORLD, "section": section, "id": str(e.id)})
    world.setEnabled(any_world)

    at = menu.addMenu(cw.AT_A_POINT)
    at.setToolTipsVisible(True)
    from src.ui import change_points_ui as cpu
    cpu.fill_menu(at, project, lambda pid: set_point(widget, image.id, pid),
                  pc.point_of(project, image.id) or None)
    notes = menu.addAction(cw.NOTES)
    notes.triggered.connect(lambda _=False: ask_notes(widget, image.id))
    menu.setToolTipsVisible(True)


def ask_notes(widget: Any, image_id: str) -> None:
    if not QApplication.instance() or not _alive(widget):
        return
    text, ok = QInputDialog.getMultiLineText(widget, cw.NOTES_TITLE, cw.NOTES_LABEL,
                                             pc.notes_of(_project(widget), image_id))
    if ok:
        set_notes(widget, image_id, text)


# ── A variation ────────────────────────────────────────────────────────

def backend_problem(project: Any) -> str:
    """Why Generate a variation cannot send here ("" when it can)."""
    from src.ai import picture_sends
    return picture_sends.no_backend() or picture_sends.refused(project)


def request(project: Any, original: Any, what: str) -> Tuple[str, Optional[int]]:
    """What a variation sends: the original's prompt and What changes, and
    nothing else (danger 13), the project's private values taken out; and
    the original's seed (None when it has none: the backend chooses)."""
    base = (getattr(original, "prompt", "") or "").strip()
    what = (what or "").strip()
    text = f"{base}, {what}" if base and what else (base or what)
    from src.ai import privacy
    return privacy.redact(text, privacy.terms(project)), pc.seed_of(project, original)


class VariationBox(QDialog):
    """Generate a variation… (``generate=True``): the original's prompt shown,
    What changes, At, Notes; Generate, From a file…, Cancel. From a file…:
    At and Notes, then the file is chosen. ``choice``: "generate" or "file"."""

    def __init__(self, widget: Any, original: Any, generate: bool = True):
        super().__init__(widget)
        self.setWindowTitle(cw.BOX_VARIATION if generate else cw.BOX_FROM_FILE)
        self.setObjectName("variationBox")
        self.choice = ""
        project = _project(widget)
        lay = QVBoxLayout(self)
        form = QFormLayout()
        form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
        self.what = QLineEdit()
        self.what.setPlaceholderText(cw.BOX_WHAT_HINT)
        if generate:
            made = QLabel((getattr(original, "prompt", "") or "").strip() or cw.BOX_NO_PROMPT)
            made.setWordWrap(True)
            made.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            made.setMaximumHeight(90)
            form.addRow(cw.BOX_MADE_FROM, made)
            form.addRow(cw.BOX_WHAT, self.what)
        from src.ui import change_points_ui as cpu
        self.at = cpu.Chooser(project, self)
        self.at.set_point(pc.point_of(project, getattr(original, "id", "")) or cp.START)
        form.addRow(cw.BOX_AT, self.at)
        self.notes = QPlainTextEdit()
        self.notes.setMaximumHeight(70)
        form.addRow(cw.BOX_NOTES, self.notes)
        lay.addLayout(form)
        self.say = QLabel("")
        self.say.setObjectName("variationBoxSays")
        self.say.setWordWrap(True)
        lay.addWidget(self.say)
        buttons = QDialogButtonBox()
        self.file_button = QPushButton(cw.BOX_FILE)
        self.file_button.setToolTip(cw.FROM_FILE_TIP)
        buttons.addButton(self.file_button, QDialogButtonBox.ButtonRole.ActionRole)
        self.file_button.clicked.connect(lambda: self._done("file"))
        self.generate_button = None
        if generate:
            from src.ui.ui_kit import main_button
            self.generate_button = main_button(cw.BOX_GENERATE)
            buttons.addButton(self.generate_button, QDialogButtonBox.ButtonRole.AcceptRole)
            self.generate_button.clicked.connect(lambda: self._done("generate"))
            why = backend_problem(project)
            if why:
                self.generate_button.setEnabled(False)
                self.generate_button.setToolTip(why)
                self.say.setText(why)
        else:
            self.file_button.setText(cw.BOX_CHOOSE_FILE + "…")
        buttons.addButton(QDialogButtonBox.StandardButton.Cancel)
        buttons.rejected.connect(self.reject)
        lay.addWidget(buttons)
        self.setMaximumHeight(600)

    def _done(self, choice: str) -> None:
        if choice == "generate" and not self.what.text().strip():
            self.say.setText(cw.BOX_NEED_WHAT)
            return
        self.choice = choice
        self.accept()

    def point(self) -> str:
        return self.at.point() or cp.START


def ask_variation(widget: Any, image_id: str) -> None:
    original = _image(widget, image_id)
    if original is None or not QApplication.instance():
        return
    box = VariationBox(widget, original, generate=True)
    if box.exec() != QDialog.DialogCode.Accepted or not _alive(widget):
        return
    point, notes = box.point(), box.notes.toPlainText()
    if box.choice == "file":
        _pick_file(widget, image_id, point, notes)
    elif box.choice == "generate":
        start_variation(widget, original, box.what.text(), point, notes)


def ask_from_file(widget: Any, image_id: str) -> None:
    original = _image(widget, image_id)
    if original is None or not QApplication.instance():
        return
    if pc.folder(_project(widget)) is None:
        QMessageBox.information(widget, cw.BOX_FROM_FILE, cw.BOX_SAVE_FIRST)
        return
    box = VariationBox(widget, original, generate=False)
    if box.exec() != QDialog.DialogCode.Accepted or not _alive(widget):
        return
    _pick_file(widget, image_id, box.point(), box.notes.toPlainText())


def _pick_file(widget: Any, image_id: str, point: str, notes: str) -> None:
    if pc.folder(_project(widget)) is None:
        QMessageBox.information(widget, cw.BOX_FROM_FILE, cw.BOX_SAVE_FIRST)
        return
    path, _ = QFileDialog.getOpenFileName(widget, cw.BOX_CHOOSE_FILE, "", PICTURE_FILES)
    if path and _alive(widget):
        _image_or_say(widget, from_file(widget, image_id, path, point, notes))


def _image_or_say(widget: Any, got: Tuple[Any, str]) -> None:
    image, why = got
    if image is None and why and QApplication.instance():
        QMessageBox.warning(widget, cw.BOX_FROM_FILE,
                            cw.BOX_SAVE_FIRST if why == pc.SAVE_FIRST else cw.BOX_NOT_COPIED)


def from_file(widget: Any, original_id: Optional[str], path: str, point: str = "",
              notes: str = "") -> Tuple[Any, str]:
    """Bring ``path`` in (copied, PC.10) as a variation of ``original_id``
    (or as a picture of its own when None), at ``point``, with ``notes`` and
    what the original shows. ``(image, "")`` or ``(None, why)``."""
    project = _project(widget)
    image, why = pc.bring_in(project, path, images=widget.images)
    if image is None:
        return None, why
    original = _image(widget, original_id) if original_id else None
    pc.link(project, image.id, variant_of=original_id or None, notes=notes or None,
            shows=pc.shows_of(project, original_id) if original is not None else None,
            point=point or None)
    _refresh(widget, image.id)
    return image, ""


def start_variation(widget: Any, original: Any, what: str, point: str, notes: str,
                    worker_class: Any = None) -> Any:
    """Send a variation through today's worker (the picture is made in the
    background); None, with the reason shown, when it may not be sent."""
    project = _project(widget)
    why = backend_problem(project)
    if why:
        if QApplication.instance():
            QMessageBox.information(widget, cw.BOX_VARIATION, why)
        return None
    prompt, seed = request(project, original, what)
    if worker_class is None:
        from src.ui.image_generator_widget import ImageGenerationWorker as worker_class
    worker = worker_class(image_type="Scene Visualization", prompt=prompt, seed=seed,
                          variation=True, project=project)
    oid = original.id
    worker.finished.connect(
        lambda path: variation_done(widget, oid, prompt, what, point, notes, seed, path))
    worker.error.connect(lambda msg: _alive(widget) and widget._on_generation_error(msg))
    widget.worker = worker
    from PyQt6.QtWidgets import QProgressDialog
    widget.progress = QProgressDialog(cw.BOX_VARIATION + "…", "Cancel", 0, 0, widget)
    widget.progress.setWindowModality(Qt.WindowModality.WindowModal)
    widget.progress.setMinimumDuration(0)
    widget.progress.canceled.connect(widget._cancel_generation)
    worker.start()
    widget.progress.show()
    return worker


def variation_done(widget: Any, original_id: str, prompt: str, what: str, point: str,
                   notes: str, seed: Optional[int], result: Any) -> Any:
    """The backend answered: a new gallery entry, linked to its original
    (PC.10) with the point, the notes, what the original shows and the seed
    used. None (and the writer told) when no picture came back."""
    if not _alive(widget):
        return None
    progress = getattr(widget, "progress", None)
    if progress is not None and _alive(progress):
        progress.close()
    path = Path(result) if result else None
    if path is None or not path.exists():
        if QApplication.instance():
            QMessageBox.critical(widget, "Generation Failed",
                                 "Failed to generate image. Check logs for details.")
        return None
    project = _project(widget)
    original = _image(widget, original_id)
    from src.models.project import GeneratedImage
    import uuid
    base = label_of(original) if original is not None else ""
    short = (what or "").strip()
    name = f"{base} ({short})" if base and short else (base or short or None)
    image = GeneratedImage(
        id=str(uuid.uuid4()), image_path=str(path), prompt=prompt,
        image_type=getattr(original, "image_type", "scene") if original is not None else "scene",
        display_name=(name[:80] if name else None),
        associated_id=getattr(original, "associated_id", None) if original is not None else None)
    widget.images.append(image)
    used = pc.seed_in_name(path)
    pc.link(project, image.id, variant_of=original_id, notes=notes or None,
            shows=pc.shows_of(project, original_id), point=point or None,
            seed=used if used is not None else seed)
    _refresh(widget, image.id)
    return image
