"""Start an adaptation, on screen (piece G.14).

The work is in ``src/ai/adaptation.py`` (no Qt). This module puts it where
a part's menu already is, and shows the draft:

* **The tree's chapter right-click ▸ Adapt into ▸**, after Move to ▸ and
  Adapted from ▸: each other manuscript in the project ("📘 The Fall ·
  Podcast"), then **＋ New manuscript…** (a name and a kind). Several
  chosen parts of one manuscript go into one new part. Picking one makes
  a **new** part at the end of that manuscript (never over one), linked
  Adapted from each source (G.2), empty and so planned (F.13), with the
  source's scenes as its outline (the side panel's outline in Write; the
  Critique's Scene outline marks which the draft has told). It opens.
* **The adaptation's window** ("Start an adaptation") shows the outline;
  **Draft it** asks the writer's model (Settings ▸ Task Routing ▸
  Adaptation drafts; (default) the Writing model) for a first draft in the
  new kind's form and that format's voice, one section at a time
  (**Stop** keeps what is done). The draft is shown as the model's:
  **Accept** puts it into the new part through the editor (Ctrl+Z undoes
  it), and carries a true story's source links to the same words;
  **Discard** asks whether to keep the empty planned part or remove it.

The original is never changed. A project from before this piece shows
the one new entry on a part's right-click and nothing else; nothing is
stored until the writer uses it.
"""

from __future__ import annotations

import html
from typing import Any, List, Optional, Sequence, Tuple

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QApplication, QDialog, QHBoxLayout, QLabel, QMenu, QMessageBox, QPushButton, QTextBrowser,
    QVBoxLayout,
)

from src.ai import adaptation as ad
from src.models import project_kind as pk
from src.ui.soon import soon

MENU = "Adapt into"
NEW = "＋ New manuscript…"
TITLE = "Start an adaptation"
MENU_TIP = ("Make a new part from this one in another manuscript: an outline of its scenes "
            "to write from, and a first draft from your model if you ask. This part is never "
            "changed.")
UNSAVED_TIP = "Save the project first: the new part is linked to this one in the file beside it."
_NEW_SCOPE = "\x00new"


# ── Patched in tests ───────────────────────────────────────────────────

def ask_new(parent: Any, project: Any, source_scope: Optional[str]
            ) -> Optional[Tuple[str, str]]:
    """The new manuscript's name and kind (None: cancelled)."""
    from src.ui.manuscript_kind_ui import NameAndKind
    source_kind = pk.kind_of(project, source_scope)
    kind = next((k for k in pk.ORDER if k != source_kind), pk.NOVEL)
    name = f"{project.scope_label(source_scope)}: {pk.label(kind)}"
    box = NameAndKind(parent, "New manuscript", "A name for the new manuscript, and its kind:",
                      name, project)
    box.kind_combo.setCurrentIndex(max(0, box.kind_combo.findData(kind)))
    if box.exec() != QDialog.DialogCode.Accepted:
        return None
    text = " ".join((box.name_edit.text() or "").split())
    return (text, box.kind()) if text else None


def ask_discard(parent: Any, text: str) -> str:
    """"keep", "remove" or "" (cancelled)."""
    box = QMessageBox(parent)
    box.setIcon(QMessageBox.Icon.Question)
    box.setWindowTitle("Discard the draft?")
    box.setText(text)
    keep = box.addButton("Keep it, empty", QMessageBox.ButtonRole.AcceptRole)
    remove = box.addButton("Remove it", QMessageBox.ButtonRole.DestructiveRole)
    box.addButton(QMessageBox.StandardButton.Cancel)
    box.setDefaultButton(keep)
    box.exec()
    clicked = box.clickedButton()
    return "keep" if clicked is keep else "remove" if clicked is remove else ""


def model_ready() -> bool:
    from src.ui.scorecard_model_run import ai_available
    return ai_available()


# ── The menu ───────────────────────────────────────────────────────────

def _mark(action: Any, data: str) -> None:
    action.setData(data)                         # names and their own words: not relabelled


def _chosen(tree: Any) -> Tuple[Optional[str], List[str]]:
    """The right-clicked part's manuscript and the chosen parts of it."""
    target = getattr(tree, "_menu_target", None)
    if target is None:
        ch = tree.me._get_context_chapter()
        if ch is None:
            return None, []
        target = (tree._active(), ch.id)
    scope, cid = target
    chosen = getattr(tree, "_menu_chapters", None) or [target]
    ids = [c for s, c in chosen if (s or None) == (scope or None)]
    return scope, ids if cid in ids else [cid]


def build_menu(parent_menu: QMenu, project: Any, scope: Optional[str], ids: Sequence[str],
               go) -> QMenu:
    """Adapt into ▸ for parts ``ids`` of manuscript ``scope``; ``go(target)``
    is called with the scope picked (``NEW`` for a new manuscript)."""
    sub = QMenu(MENU, parent_menu)
    _mark(sub.menuAction(), "adapt into")
    sub.setToolTipsVisible(True)
    saved = ad.can_start(project)
    many = len(ids) > 1
    sub.menuAction().setToolTip(
        (f"The {len(ids)} chosen parts become one new part. " if many else "") + MENU_TIP
        if saved else UNSAVED_TIP)
    for s, name in ad.targets(project, scope):
        kind = pk.label(pk.kind_of(project, s))
        act = sub.addAction(f"{'📖' if s is None else '📘'} {name} · {kind}")
        _mark(act, "manuscript")
        act.setToolTip(f"A new {ad.part_word(project, s)} at the end of {name}.")
        act.setEnabled(saved)
        act.triggered.connect(lambda _=False, t=s: go(t))
    if sub.actions():
        sub.addSeparator()
    act = sub.addAction(NEW)
    _mark(act, "new")
    act.setToolTip("A new manuscript of the kind you choose, holding the new part.")
    act.setEnabled(saved)
    act.triggered.connect(lambda _=False: go(_NEW_SCOPE))
    return sub


def add_to_chapter_menu(tree: Any, menu: QMenu) -> Optional[QMenu]:
    """The tree's chapter right-click (the call in ``manuscript_tree.add_move_menu``):
    Adapt into ▸ after Move to ▸ and Adapted from ▸ / Adapted as ▸."""
    project = tree._project()
    if project is None:
        return None
    scope, ids = _chosen(tree)
    if not ids:
        return None
    sub = build_menu(menu, project, scope, ids,
                     lambda t: soon(lambda: _start_later(tree, list(ids), t), tree))
    acts = menu.actions()
    after = [i for i, a in enumerate(acts) if a.menu() is not None
             and a.text() in ("Move to", "Adapted from", "Adapted as")]
    before = acts[after[-1] + 1] if after and after[-1] + 1 < len(acts) else None
    if before is not None:
        menu.insertMenu(before, sub)
    else:
        menu.addMenu(sub)
    return sub


def _start_later(tree: Any, ids: List[str], target: Any) -> None:
    try:
        start(tree, ids, target)
    except Exception as e:                       # never escape a slot
        print(f"[adaptation] not started: {e}")


# ── Making the part ────────────────────────────────────────────────────

def start(tree: Any, ids: Sequence[str], target: Any) -> Optional["AdaptationDialog"]:
    """Make the new part in manuscript ``target`` (``NEW``/the new-manuscript
    marker: ask for one), link it, open it, and show the adaptation's
    window."""
    me, project = tree.me, tree._project()
    if not ad.can_start(project):
        return None
    ids = ad.in_order(project, ids)
    if not ids:
        return None
    source_scope = project.find_chapter_with_scope(ids[0])[0]
    try:
        me._flush_current_chapter()             # the open part's latest text is the source
    except Exception:
        pass
    made_ms = None
    if target in (_NEW_SCOPE, NEW):
        named = ask_new(me, project, source_scope)
        if named is None:
            return None
        name, kind = named
        sp = project.create_subproject(name)
        if kind and kind != pk.kind_of(project, pk.PROJECT):
            pk.set_manuscript_kind(project, sp.id, kind)
        target = made_ms = sp.id
        try:
            me.subprojects_changed.emit()
            me._refresh_subproject_tabs()
        except Exception:
            pass
    elif project.get_manuscript_for(target) is None or (target or None) == (source_scope or None):
        tree.announce("That manuscript is no longer in the project. Nothing was made.",
                      undo=False)
        return None
    ch = ad.make_part(project, target, ids)
    try:
        project.save_project(project.project_path)
    except Exception as e:                       # nothing half-made: the part goes again
        ms = project.get_manuscript_for(target)
        ms.chapters = [c for c in ms.chapters if c.id != ch.id]
        QMessageBox.warning(me, TITLE, f"The new part could not be saved, so it was not made."
                                       f"\n\n{e}")
        return None
    linked = ad.link_part(project, ch.id, ids)
    if (target or None) == tree._active():
        try:
            me._rebuild_chapter_list()
        except Exception:
            pass
    tree.rebuild()
    tree.open_chapter(target, ch.id)
    word = ad.part_word(project, target)
    where = project.scope_label(target)
    tree.announce(f"Made {word} {ch.number} “{ch.title}” in {where}, adapted from "
                  + ", ".join(ad.source_label(project, c) for c in ids)
                  + ". Its outline is in the side panel; the original is unchanged."
                  + ("" if linked else " (The Adapted from link could not be saved.)"),
                  undo=False)
    old = getattr(me, "_adaptation_dialog", None)
    if old is not None and _alive(old):
        old.close()
    dlg = AdaptationDialog(me, tree, project, target, ch.id, ids, made_manuscript=made_ms)
    me._adaptation_dialog = dlg
    dlg.show()
    return dlg


def _alive(obj: Any) -> bool:
    try:
        from PyQt6 import sip
        return obj is not None and not sip.isdeleted(obj)
    except Exception:
        return obj is not None


# ── The adaptation's window ────────────────────────────────────────────

def outline_html(text: str) -> str:
    """The outline as the window shows it: the beats as headings."""
    out = []
    for block in (text or "").split("\n\n"):
        block = block.strip()
        if not block:
            continue
        if block.startswith("## "):
            head = block[3:].lstrip()
            if head.startswith("[ ]") or head.lower().startswith("[x]"):
                head = head[3:].lstrip()
            out.append(f"<h4 style='margin:10px 0 2px 0'>{html.escape(head)}</h4>")
            continue
        lines = []
        for line in block.split("\n"):
            if line.startswith("> "):
                lines.append(f"<i>{html.escape(line[2:])}</i>")
            else:
                lines.append(html.escape(line))
        out.append("<p style='margin:2px 0'>" + "<br>".join(lines) + "</p>")
    return "".join(out)


class AdaptationDialog(QDialog):
    """The new part's outline, and its draft from the model."""

    def __init__(self, me: Any, tree: Any, project: Any, scope: Optional[str],
                 chapter_id: str, source_ids: Sequence[str],
                 made_manuscript: Optional[str] = None):
        super().__init__(me)
        self.me, self.tree, self.project = me, tree, project
        self.scope, self.chapter_id = scope, chapter_id
        self.source_ids = list(source_ids)
        self.made_manuscript = made_manuscript
        self.sections: List[ad.Section] = []
        self.voice: Any = None
        self.model_name = ""
        self._task = None
        self._done = False
        self.setWindowTitle(TITLE)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)
        from src.ui import ui_kit
        lay = QVBoxLayout(self)
        lay.setContentsMargins(*(ui_kit.DIALOG_MARGIN,) * 4)
        lay.setSpacing(ui_kit.GAP)
        self.word = ad.part_word(project, scope)
        ch = self._chapter()
        self.what = self._label(
            f"{self.word.capitalize()} {getattr(ch, 'number', '')} “{getattr(ch, 'title', '')}” "
            f"in {project.scope_label(scope)} ({pk.label(pk.kind_of(project, scope))}), adapted "
            "from " + ", ".join(ad.source_label(project, c) for c in self.source_ids)
            + ". The original is never changed.")
        lay.addWidget(self.what)
        self.status = self._label(
            f"The outline below is the {self.word}'s plan (the side panel's outline in Write). "
            "Draft it asks your model for a first draft, one section at a time.")
        lay.addWidget(self.status)
        self.view = QTextBrowser()
        self.view.setOpenLinks(False)
        self.view.setMinimumHeight(120)
        self.view.setHtml(outline_html(getattr(getattr(ch, "planning", None), "outline", "")))
        lay.addWidget(self.view, 1)
        self.missing = self._label("")
        self.missing.setVisible(False)
        lay.addWidget(self.missing)
        row = QHBoxLayout()
        row.setSpacing(ui_kit.GAP)
        self.draft_btn = ui_kit.main_button("Draft it")
        self.draft_btn.setToolTip(
            f"Draft it: a first draft of the {self.word} from your model, in its form and "
            "your voice for it, keeping every fact of the source. You accept it or discard it.")
        self.draft_btn.clicked.connect(self.draft)
        self.stop_btn = ui_kit.plain(QPushButton("Stop"))
        self.stop_btn.setToolTip("Stop after this section; what is drafted is kept here.")
        self.stop_btn.clicked.connect(self.stop)
        self.accept_btn = ui_kit.main_button("Accept")
        self.accept_btn.setToolTip(f"Accept into the {self.word}: the draft goes into it "
                                   "(Ctrl+Z in Write undoes it).")
        self.accept_btn.clicked.connect(self.accept_draft)
        self.discard_btn = ui_kit.plain(QPushButton("Discard"))
        self.discard_btn.setToolTip(f"Discard the draft. You choose whether the empty "
                                    f"{self.word} stays.")
        self.discard_btn.clicked.connect(self.discard)
        self.close_btn = ui_kit.plain(QPushButton("Close"))
        self.close_btn.clicked.connect(self.close)
        for b in (self.draft_btn, self.stop_btn, self.accept_btn, self.discard_btn):
            row.addWidget(b)
        row.addStretch(1)
        row.addWidget(self.close_btn)
        lay.addLayout(row)
        self.stop_btn.setVisible(False)
        self.accept_btn.setVisible(False)
        self.discard_btn.setVisible(False)
        if not model_ready():
            self.draft_btn.setEnabled(False)
            self.draft_btn.setToolTip("No model is set up (Settings ▸ AI Configuration, or "
                                      "Local Models). The outline is yours to write from.")
        ui_kit.fit_to_screen(self, 720, 560)

    def _label(self, text: str) -> QLabel:
        lab = QLabel(text)
        lab.setWordWrap(True)
        lab.setTextFormat(Qt.TextFormat.PlainText)
        lab.setProperty("kind_words_skip", True)     # each part named in its own words
        return lab

    def _chapter(self) -> Any:
        try:
            return self.project.find_chapter_with_scope(self.chapter_id)[1]
        except Exception:
            return None

    # ── drafting ──

    def draft(self) -> None:
        if self._task is not None:
            return
        project, scope, ids = self.project, self.scope, list(self.source_ids)
        self.sections = []
        self._done = False
        self.draft_btn.setEnabled(False)
        self.stop_btn.setVisible(True)
        self.view.setPlainText("")
        self.status.setText("Asking your model…")

        def work(task):
            llm = ad.get_llm()
            if llm is None:
                raise RuntimeError("no model is set up")
            voice = None
            try:
                voice = ad.voice_for(project, scope)
            except Exception as e:
                print(f"[adaptation] voice: {e}")
            task.send(("voice", voice, str(getattr(llm, "model", "") or "your model")))
            return ad.draft(llm, project, scope, ids, task=task, send=task.send, voice=voice)

        from src.ui.background import run_background
        self._task = run_background(work, self._finished, on_data=self._got,
                                    on_progress=self._progress, owner=self, label="adaptation")

    def _progress(self, message: str) -> None:
        if not self._done:
            from src.ai.format_voice import note
            v = note(self.voice)
            self.status.setText(message + (f" {v}" if v else ""))

    def _got(self, value: Any) -> None:
        if isinstance(value, tuple) and value and value[0] == "voice":
            self.voice, self.model_name = value[1], value[2]
            return
        if isinstance(value, ad.Section):
            self.sections.append(value)
            self.view.setPlainText(ad.joined(self.project, self.scope, self.sections))

    def stop(self) -> None:
        task = self._task
        if task is not None:
            task.stop()
        self._finished(None, "", stopped=True)

    def _finished(self, result: Any, error: str, stopped: bool = False) -> None:
        if self._done:
            return
        self._done = True
        self._task = None
        self.stop_btn.setVisible(False)
        if isinstance(result, list) and result:
            self.sections = list(result)
        if not self.sections:
            self.draft_btn.setEnabled(model_ready())
            self.view.setHtml(outline_html(getattr(getattr(self._chapter(), "planning", None),
                                                   "outline", "")))
            self.status.setText("Stopped before any section was drafted. The outline is "
                                "unchanged." if stopped or not error else
                                f"Couldn't make the draft ({error}). The outline is unchanged.")
            return
        text = ad.joined(self.project, self.scope, self.sections)
        self.view.setPlainText(text)
        from src.ai.format_voice import note
        bits = [f"Drafted by {self.model_name or 'your model'}: {len(self.sections)} "
                f"section(s)" + (" (stopped)" if stopped else "") + ". A draft, not yet in the "
                f"{self.word}: Accept puts it in, Discard leaves the {self.word} as it is."]
        v = note(self.voice)
        if v:
            bits.append(v)
        try:
            fit = self.voice.fit_score(text) if self.voice is not None else None
        except Exception:
            fit = None
        if isinstance(fit, (int, float)):
            bits.append(f"Voice fit {round(fit * 100)}% (rough).")
        self.status.setText(" ".join(bits))
        missing = ad.not_placed(self.sections)
        self.missing.setText(("What the model could not place: " + "; ".join(missing) + ".")
                             if missing else "The model placed everything from the source.")
        self.missing.setVisible(True)
        self.draft_btn.setVisible(False)
        self.accept_btn.setVisible(True)
        self.discard_btn.setVisible(True)

    # ── accept or discard ──

    def _open_part(self) -> Any:
        """The new part open in Write; its ChapterEditor, or None."""
        me = self.me
        if getattr(me, "_current_chapter_id", None) != self.chapter_id:
            self.tree.open_chapter(self.scope, self.chapter_id)
            QApplication.processEvents()
        ce = getattr(me, "current_chapter_editor", None)
        if ce is None or getattr(getattr(ce, "chapter", None), "id", None) != self.chapter_id:
            return None
        return ce

    def accept_draft(self) -> bool:
        if not self.sections:
            return False
        text = ad.joined(self.project, self.scope, self.sections)
        if self._chapter() is None:
            self.status.setText(f"The {self.word} is no longer in the project, so the draft "
                                "was not put anywhere. It is still here to copy.")
            return False
        ce = self._open_part()
        if ce is None:
            self.status.setText(f"The {self.word} could not be opened, so the draft was not "
                                "put in. It is still here.")
            return False
        doc = ce.editor.toPlainText()
        if doc.strip():                          # written in since: never over the writer's text
            QApplication.clipboard().setText(text)
            self.status.setText(f"The {self.word} has text now, so the draft was not put in: "
                                "it is on the clipboard instead, to paste where you want it.")
            return False
        if not put_in(ce, doc, text):
            return False
        carried, lost = carry_sources(self.project, self.source_ids, ce.chapter,
                                         ce.editor.toPlainText())
        if carried:
            try:
                from src.ui import source_links_ui
                source_links_ui.attach(ce)
                hl = getattr(ce.editor, "writing_highlighter", None)
                if hl is not None:
                    hl.rehighlight()
            except Exception as e:
                print(f"[adaptation] links not drawn: {e}")
        try:
            ce.content_changed.emit()
        except Exception:
            pass
        said = [f"The draft is in the {self.word} (Ctrl+Z in Write undoes it)."]
        if carried:
            said.append(f"{len(carried)} source link(s) carried to the same words.")
        if lost:
            said.append("Not in the draft, so not linked: " + "; ".join(
                f"{n} (“{' '.join(w.split()[:10])}…”)" for n, w in lost) + ".")
        self.status.setText(" ".join(said))
        self.sections = []
        self.accept_btn.setVisible(False)
        self.discard_btn.setVisible(False)
        self.missing.setVisible(bool(self.missing.text()))
        return True

    def discard(self) -> str:
        ch = self._chapter()
        if ch is None:
            self.close()
            return "gone"
        name = f"{self.word} {ch.number} “{ch.title}”"
        answer = ask_discard(self, f"Discard the draft? The {name} is empty: keep it, planned, "
                                   "with its outline, or remove it?")
        if not answer:
            return ""
        self.sections = []
        if answer == "keep":
            self.status.setText(f"Draft discarded. The {name} is kept, planned, with its "
                                "outline.")
            self.view.setHtml(outline_html(getattr(ch.planning, "outline", "")))
            self.accept_btn.setVisible(False)
            self.discard_btn.setVisible(False)
            self.missing.setVisible(False)
            self.draft_btn.setVisible(True)
            self.draft_btn.setEnabled(model_ready())
            return "keep"
        removed = remove_part(self.me, self.tree, self.project, self.scope, self.chapter_id)
        self.status.setText(f"The {name} is removed." if removed else
                            f"The {name} has text now, so it was kept.")
        if removed:
            self.close()
        return "remove" if removed else "kept"

    def closeEvent(self, event) -> None:          # noqa: N802 (Qt's name)
        task = self._task
        if task is not None:
            task.stop()
            self._task = None
        super().closeEvent(event)


def put_in(ce: Any, doc_text: str, text: str) -> bool:
    """The draft into the open, empty part as one edit in its editor (as
    ``_replace_span`` puts a rewrite in, so Ctrl+Z undoes it and the
    normal save keeps it), as written: a rewrite's re-paragraphing would
    join a script's lines."""
    from PyQt6.QtGui import QTextCursor
    if ce.editor.toPlainText() != doc_text:
        return False
    cur = QTextCursor(ce.editor.document())
    cur.select(QTextCursor.SelectionType.Document)
    cur.insertText(text)
    ce.editor.setTextCursor(cur)
    return True


def carry_sources(project: Any, chapter_ids: Sequence[str], chapter: Any, text: str
                  ) -> Tuple[List[Any], List[Tuple[str, str]]]:
    """Each source link of the source parts whose words are in ``text`` is
    made again on ``chapter`` over the same words; the others are listed
    ((outside name, words)). Nothing for a project that is not a true
    story."""
    from src.data import source_links as sl
    if chapter is None or not ad.true_story(project, ad._scopes(project, chapter_ids)):
        return [], []
    from src.data import sources_store
    made, missing = [], []
    for cid in ad.in_order(project, chapter_ids):
        _scope, ch = ad._chapter(project, cid)
        for a in sl.links_in(ch):
            source = sources_store.get(project, a.referenced_id) if a.referenced_id else None
            where = sl.find(text, a.content, 1) if a.content else None
            if source is None or where is None:
                missing.append((a.referenced_name or "a source", a.content or ""))
                continue
            if any(l.referenced_id == a.referenced_id and l.content == a.content
                   for l in sl.links_in(chapter)):
                continue
            made.append(sl.make(chapter, source, text[where[0]:where[1]],
                                sl.line_of(text, where[0])))
    return made, missing


def remove_part(me: Any, tree: Any, project: Any, scope: Optional[str], chapter_id: str) -> bool:
    """Remove the new part while it is still empty (asked first by the
    caller); its Adapted from links go. The sources are untouched."""
    from src.data import adapted_from as af
    _s, ch = project.find_chapter_with_scope(chapter_id)
    if ch is None:
        return True
    if (getattr(ch, "content", "") or "").strip():
        return False
    if (scope or None) != tree._active():
        tree.open_chapter(scope, chapter_id)
    ce = getattr(me, "current_chapter_editor", None)
    if ce is not None and getattr(getattr(ce, "chapter", None), "id", None) == chapter_id \
            and ce.editor.toPlainText().strip():
        return False
    if me._delete_chapters_by_ids([chapter_id]) != 1:
        return False
    af.forget_chapter(project, chapter_id)
    try:
        project.save_project(project.project_path)
    except Exception as e:
        print(f"[adaptation] not saved after removing: {e}")
    tree.rebuild()
    return True
