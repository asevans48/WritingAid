"""The submission package in the Publishing tab (piece 9.3).

Opened from the first entry in the tab's list, "📦 Submission package",
and shown where an agent's details are shown. No new tab, screen or
section: one document picker, one editable draft, one button, and one
More ▾ menu for the rest.

* **Draft** fills in the template from the story (no model), or, with a
  model set up, drafts in the writer's voice. Both are in More ▾ too.
* Every edit is kept as it is typed, in the project's own drafts file
  (``submission_store``), never in the manuscript.
* A new draft never replaces the writer's text silently: the text it
  replaces is kept, and More ▾ › Earlier versions puts any of it back
  (keeping the current text the same way).
* Model work runs on a worker thread (``background.run_background``); its
  result is stored for the document it was asked for, even if the writer
  has moved to another one.

**A Video series or a Podcast** (F.11) sees its own package in the same
place, the same view: "Video package" or "Podcast package", its documents
in the picker (``media_package``), and a **For** list in place of the
manuscript list: each whole series or season, then each video or episode.
The timestamps, cue list, speakers and transcript are read from the script
(no model) and kept up to date by themselves until the writer changes
them; the writer's own changes are never refilled without being asked.
A Novel's package is exactly as it was.

**An Editorial series or Journalism** (F.12) sees its "Article package"
the same way: the standfirst, byline, date and pull quotes for each part
and for a whole series (``article_package``); the headline is the part's
title. The byline and date follow the project and the day until the
writer changes them.

**G.11** adds, under the text box of a part's Headline, Standfirst, Title
options, Thumbnail text or Episode title, the variants with ✓ on the one
to use, each one's length and whether the piece delivers it, and, for a
part over its target length, Where to cut (``title_variants_ui``). An
article's Headline is the first document in its list.
"""

from __future__ import annotations

from typing import Any, List, Optional

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtWidgets import (
    QComboBox, QFileDialog, QHBoxLayout, QLabel, QLineEdit, QListWidget, QListWidgetItem,
    QMenu, QPlainTextEdit, QPushButton, QSizePolicy, QToolButton, QVBoxLayout, QWidget,
)

from src.ai import media_package as mp
from src.ai import submission_package as sp
from src.data import submission_store as store
from src.ui import notify, ui_kit
from src.ui.ui_kit import GAP, PALETTE

SOURCES = {"template": "filled in from your plot and story memory",
           "model": "drafted by {model}", "writer": "written by you"}


def ai_available() -> bool:
    from src.ui.scorecard_model_run import ai_available as on
    return on()


def model_draft(kind: str, project: Any, scope: Optional[str], comps: List[str],
                agent: Optional[dict] = None):
    """Worker-thread work: the writing model's draft (never on the GUI thread)."""
    from src.ai import word_suggest
    llm = word_suggest.get_llm()
    if llm is None:
        raise RuntimeError("no model is set up")
    if mp.is_media(kind):                    # F.11: a video's or episode's package
        return mp.draft(llm, kind, project, scope)
    if agent:
        return sp.draft(llm, kind, project, scope, comps, agent=agent)
    return sp.draft(llm, kind, project, scope, comps)


class PackageView(QWidget):
    """The package for one project: pick a document, edit it, draft, export."""

    SAVE_AFTER_MS = 700

    def __init__(self, parent=None):
        super().__init__(parent)
        self.project: Any = None
        self.scope: Optional[str] = None
        self.kind = sp.DOCS[0]
        self._loading = True                 # until built: no signal reaches the store
        self._busy = False
        self._task = None
        self.agents_source = lambda: []      # the agent list's agents (set by show_in)
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(self.SAVE_AFTER_MS)
        self._timer.timeout.connect(self.flush)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(ui_kit.PANEL_MARGIN, ui_kit.PANEL_MARGIN,
                                 ui_kit.PANEL_MARGIN, ui_kit.PANEL_MARGIN)
        outer.setSpacing(GAP)

        top = QHBoxLayout()
        title = QLabel("Submission package")
        title.setStyleSheet(ui_kit.text_style("ink", 14, bold=True))
        self.title_label = title             # "Video package" for a Video series (F.11)
        top.addWidget(title)
        self.doc_pick = QComboBox()
        for k in sp.DOCS:
            self.doc_pick.addItem(sp.LABELS[k], k)
        self.doc_pick.setToolTip("Which document to show")
        self.doc_pick.currentIndexChanged.connect(self._doc_changed)
        top.addWidget(self.doc_pick)
        self.scope_pick = QComboBox()
        # G.19: a long novella name elides, as the part picker's titles do,
        # so the page never scrolls sideways at 1024 × 600 (rule 12).
        self.scope_pick.setSizeAdjustPolicy(
            QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.scope_pick.setMinimumContentsLength(16)
        self.scope_pick.setToolTip("Which manuscript: each has its own package")
        self.scope_pick.currentIndexChanged.connect(self._scope_changed)
        top.addWidget(self.scope_pick)
        # F.11: for a Video series or Podcast, which part the package is for:
        # a whole series or season, or one video or episode. Long titles elide.
        self.part_pick = QComboBox()
        self.part_pick.setSizeAdjustPolicy(
            QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.part_pick.setMinimumContentsLength(18)
        self.part_pick.setToolTip("Which part the package is for: one video or episode, or a "
                                  "whole series or season. Each has its own.")
        self.part_pick.currentIndexChanged.connect(self._part_changed)
        self.part_pick.setVisible(False)
        top.addWidget(self.part_pick)
        # The query letter's agent, from the agent list (9.3 addendum).
        # Long names elide; shown only for the query letter.
        self.to_pick = QComboBox()
        self.to_pick.setSizeAdjustPolicy(
            QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.to_pick.setMinimumContentsLength(10)
        self.to_pick.setToolTip("Who the query letter is addressed to, from your agent list. "
                                "Compose Email on an agent's page does the same.")
        self.to_pick.currentIndexChanged.connect(self._to_changed)
        self.to_pick.setVisible(False)
        top.addWidget(self.to_pick)
        top.addStretch(1)
        outer.addLayout(top)

        self.status = QLabel()
        self.status.setWordWrap(True)
        self.status.setStyleSheet(ui_kit.text_style("ink_faint"))
        outer.addWidget(self.status)

        # Readers and comps: candidates from the genre list, ticked by the writer.
        self.comps_box = QWidget()
        cb = QVBoxLayout(self.comps_box)
        cb.setContentsMargins(0, 0, 0, 0)
        cb.setSpacing(GAP)
        honest = QLabel(sp.COMPS_HONESTY)
        honest.setWordWrap(True)
        honest.setStyleSheet(ui_kit.text_style("ink_soft"))
        cb.addWidget(honest)
        self.comp_list = QListWidget()
        rows = self.comp_list.fontMetrics().lineSpacing() + 6
        self.comp_list.setMaximumHeight(rows * 5 + 8)       # five rows, scales with the text
        self.comp_list.itemChanged.connect(lambda *_: self._save_comps())
        cb.addWidget(self.comp_list)
        self.no_genre = QLabel("Set the book's genre in Prose Profile to see candidates "
                               "from the genre list.")
        self.no_genre.setWordWrap(True)
        self.no_genre.setStyleSheet(ui_kit.text_style("ink_faint", italic=True))
        cb.addWidget(self.no_genre)
        self.own_comps = QLineEdit()
        self.own_comps.setPlaceholderText("Your own comparable titles: Title — Author; Title — Author")
        self.own_comps.textChanged.connect(lambda *_: self._save_comps())
        cb.addWidget(self.own_comps)
        outer.addWidget(self.comps_box)

        self.editor = QPlainTextEdit()
        self.editor.setTabChangesFocus(True)
        lines = self.editor.fontMetrics().lineSpacing()
        self.editor.setMinimumHeight(lines * 8)
        # A comfortable line length on a wide screen (rule 12), scaled with the text.
        self.editor.setMaximumWidth(self.editor.fontMetrics().horizontalAdvance("x") * 110)
        self.editor.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.editor.textChanged.connect(self._edited)
        outer.addWidget(self.editor, 1)

        row = QHBoxLayout()
        self.draft_btn = QPushButton("✍ Draft")
        self.draft_btn.clicked.connect(self.draft)
        row.addWidget(self.draft_btn)
        self.more_btn = QToolButton()
        self.more_btn.setText("More ▾")
        self.more_btn.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        ui_kit.plain(self.more_btn, size=12, pad="6px 12px")
        self.menu = QMenu(self.more_btn)
        self.act_template = self.menu.addAction("Fill in from the story (no model)",
                                                lambda: self.draft(use_model=False))
        self.act_model = self.menu.addAction("Draft in my voice with the model",
                                             lambda: self.draft(use_model=True))
        self.menu.addSeparator()
        self.menu.addAction("Export this document…", lambda: self.export(everything=False))
        self.menu.addAction("Export the whole package…", lambda: self.export(everything=True))
        self.menu.addSeparator()
        self.versions_menu = self.menu.addMenu("Earlier versions")
        self.versions_menu.aboutToShow.connect(self._fill_versions)
        self.menu.aboutToShow.connect(self._menu_state)
        self.more_btn.setMenu(self.menu)
        from src.ui import guest_sheet_ui      # G.7: the guest sheet in the box's place
        self.guest_part = guest_sheet_ui.attach(self, outer)
        outer.removeWidget(self.guest_part)
        outer.insertWidget(outer.indexOf(self.editor) + 1, self.guest_part, 1)
        row.addWidget(self.more_btn)
        row.addStretch(1)
        outer.addLayout(row)
        from src.ui import title_variants_ui   # G.11: variants, lengths, where to cut
        self.variants_part = title_variants_ui.attach(self, outer)
        self.comps_box.setVisible(False)
        self._loading = False

    # ── Project and choices ──────────────────────────────────────────

    def set_project(self, project: Any) -> None:
        self.flush()
        same = project is self.project
        self.project = project
        self._loading = True
        self.scope_pick.clear()
        if project is not None:
            from src.data import publishing_goal as pg
            for scope, name, _ms in pg.manuscripts(project):
                self.scope_pick.addItem(name, scope)
                self.scope_pick.setItemData(self.scope_pick.count() - 1, name,
                                            Qt.ItemDataRole.ToolTipRole)
        self.scope_pick.setVisible(self.scope_pick.count() > 1)
        self.scope = self.scope_pick.currentData() if self.scope_pick.count() else None
        self._sync_kind(keep_part=same)      # which documents: the kind's (F.11)
        self._loading = False
        self.show_document(self.kind)

    # ── The kind's package (F.11) ────────────────────────────────────

    _media: Optional[str] = None

    def docs(self) -> tuple:
        """The documents in the picker: the kind's package, or 9.3's."""
        from src.ui import corrections_ui      # G.10: a published article's Corrections
        from src.ui import title_variants_ui   # G.11: an article's Headline first
        from src.ui import series_recap_ui     # G.16: Previously, for a later book
        from src.ui import article_drafts_ui   # Z.8: a part's Pitch
        return series_recap_ui.docs(self, title_variants_ui.docs(self, article_drafts_ui.docs(
            self, corrections_ui.docs(self, mp.docs(self.project) or sp.DOCS))))

    def _sync_kind(self, keep_part: bool = True) -> bool:
        """Show the package of the project's kind: a Video series' or a
        Podcast's, or the submission package (a Novel, as before). Returns
        whether anything changed."""
        media = mp.package_kind(self.project)
        changed = media != self._media
        was = self._loading
        self._loading = True
        if changed:
            self._media = media
            self.doc_pick.clear()
            for k in self.docs():
                self.doc_pick.addItem(mp.label(k), k)
            if self.kind not in self.docs():
                self.kind = self.docs()[0]
            self.title_label.setText(mp.name(self.project))
        if media:
            wanted = self.scope if keep_part and not changed else None
            self.part_pick.clear()
            for scope, text in mp.parts(self.project):
                self.part_pick.addItem(text, scope)
                self.part_pick.setItemData(self.part_pick.count() - 1, text,
                                           Qt.ItemDataRole.ToolTipRole)
            i = self.part_pick.findData(wanted) if wanted else -1
            if i < 0:                         # the open manuscript's first video or episode
                active = store.scope_key(getattr(self.project, "active_subproject_id", None))
                i = self.part_pick.findData(active)
                i = i + 1 if 0 <= i < self.part_pick.count() - 1 and \
                    store.chapter_of(self.part_pick.itemData(i + 1)) else max(i, 0)
            if self.part_pick.count():
                self.part_pick.setCurrentIndex(i)
                self.scope = self.part_pick.currentData()
        elif changed:
            self.scope = self.scope_pick.currentData() if self.scope_pick.count() else None
        self.part_pick.setVisible(bool(media) and self.part_pick.count() > 0)
        if media:
            self.scope_pick.setVisible(False)
        else:
            self.scope_pick.setVisible(self.scope_pick.count() > 1)
        self._loading = was
        return changed

    def _part_changed(self, _i: int) -> None:
        if self._loading:
            return
        self.flush()
        self.scope = self.part_pick.currentData()
        self.show_document(self.kind)

    def _refresh_facts(self) -> None:
        """A timestamps, cue list, speakers or transcript document the app
        filled in and the writer hasn't changed follows the script: it is
        brought up to date when shown. One the writer changed is never
        refilled; the status says when the script has moved on."""
        if not mp.is_media(self.kind) or not mp.follows(self.kind):
            return
        entry = store.document(self.project, self.scope, self.kind)
        if not (entry.get("text") or "").strip() or entry.get("source") != "template":
            return
        fresh = mp.template(self.kind, self.project, self.scope)
        if fresh.strip() == (entry.get("generated") or "").strip():
            return
        if store.is_edited(entry):
            self._stale = self.kind in mp.FACTS  # an article's byline or date: no warning (F.12)
            return
        if self._busy:                       # a draft is on its way: next time
            return
        store.put_draft(self.project, self.scope, self.kind, fresh, "template", keep=False)
        self._load_text()

    _stale = False

    def show_document(self, kind: str) -> None:
        """Show one document; an empty one is filled in from the story."""
        self.flush()
        from src.ui import corrections_ui, series_recap_ui
        corrections_ui.sync_picker(self)        # G.10
        series_recap_ui.sync_picker(self)       # G.16
        from src.ui import article_drafts_ui
        article_drafts_ui.sync_picker(self)     # Z.8
        if kind not in self.docs():
            kind = self.docs()[0]
        self.kind = kind
        i = self.doc_pick.findData(kind)
        if i >= 0 and self.doc_pick.currentIndex() != i:
            self._loading = True
            self.doc_pick.setCurrentIndex(i)
            self._loading = False
        self.comps_box.setVisible(kind == "audience")
        if kind == "audience":
            self._load_comps()
        from src.ui import guest_sheet_ui
        guest_sheet_ui.show_for(self)           # G.7
        self.refresh_agents()
        self._stale = False
        self._load_text()
        if self.project is not None:
            self._refresh_facts()
            if self._stale:
                self._show_status(store.document(self.project, self.scope, self.kind))
        self._label_buttons()
        self._fill_if_empty()

    def _fill_if_empty(self) -> None:
        """An empty document is filled in from the story (no model)."""
        if self.project is not None and not self.editor.toPlainText().strip() and not self._busy:
            self.draft(use_model=False)

    def _doc_changed(self, _i: int) -> None:
        if not self._loading:
            self.show_document(self.doc_pick.currentData())

    def _scope_changed(self, _i: int) -> None:
        if self._loading:
            return
        self.flush()
        self.scope = self.scope_pick.currentData()
        self.show_document(self.kind)

    def _load_text(self) -> None:
        entry = store.document(self.project, self.scope, self.kind) if self.project else {}
        self._loading = True
        self.editor.setPlainText(entry.get("text") or "")
        self._shown = (self.project, self.scope, self.kind)
        from src.ui import guest_sheet_ui
        guest_sheet_ui.loaded(self)             # G.7
        self._loading = False
        self._show_status(entry)
        from src.ui import title_variants_ui
        title_variants_ui.refresh(self)         # G.11

    def _show_status(self, entry: dict, extra: str = "") -> None:
        if self.project is None:
            self.status.setText("Open a project to prepare its submission package.")
            return
        src = entry.get("source") or ""
        made = SOURCES.get(src, "").format(model=entry.get("model") or "the model")
        if mp.is_media(self.kind) and src == "template":
            made = f"filled in from your {mp.made_from(self.project)} and plan"
        elif self.kind == "previously" and src == "template":     # G.16
            from src.ui import series_recap_ui
            made = series_recap_ui.made_from(self)
        bits = []
        if made:
            bits.append(f"{mp.label(self.kind)} {made}" + (f", {entry['made_at']}"
                                                           if entry.get("made_at") else ""))
        if store.is_edited(entry) and src != "writer":
            bits.append("edited by you")
        if isinstance(entry.get("fit"), (int, float)):
            bits.append(f"voice fit {round(entry['fit'] * 100)}% (rough)")
        n = len(entry.get("versions") or [])
        if n:
            bits.append(f"{n} earlier version{'s' if n != 1 else ''} kept")
        text = " · ".join(bits) or mp.label(self.kind)
        text += f". Kept in {store.where(self.project)}."
        if mp.is_media(self.kind):            # F.11: the runtime, how times are worked out
            try:
                note = mp.notes(self.kind, self.project, self.scope)
            except Exception as e:
                print(f"[package] notes: {e}")
                note = ""
            if self._stale:
                note = ("The script has changed since this was filled in: ✍ Fill in from the "
                        "script brings it up to date (your text is kept in Earlier versions). "
                        + note).strip()
            if note:
                text = f"{note} {text}"
        if extra:
            text = f"{extra} {text}"
        self.status.setText(text)

    def _label_buttons(self) -> None:
        with_model = ai_available()
        from src.ui import guest_sheet_ui
        if not guest_sheet_ui.is_shown(self):
            guest_sheet_ui.unlabel(self)       # G.7's words back on the model's entry
        if mp.is_media(self.kind):            # F.11
            self._label_media(with_model)
            return
        self.act_template.setText("Fill in from the story (no model)")
        self.draft_btn.setText("✍ Draft in my voice" if with_model else "✍ Fill in from the story")
        self.draft_btn.setToolTip(
            "Ask the model for a draft in your voice, from your plot, characters and story "
            "memory. Your current text is kept as an earlier version." if with_model else
            "Fill in the template from your plot, characters and story memory. Your current "
            "text is kept as an earlier version.")

    def _label_media(self, with_model: bool) -> None:
        """The button for a video's or episode's document (F.11)."""
        from src.ui import corrections_ui, guest_sheet_ui
        if guest_sheet_ui.is_shown(self):     # G.7
            guest_sheet_ui.label_buttons(self, with_model)
            return
        if corrections_ui.label_buttons(self):    # G.10
            return
        model = with_model and mp.drafts_with_model(self.kind)
        src = mp.made_from(self.project)      # "script", or "text" for an article (F.12)
        self.act_template.setText(f"Fill in from the {src} (no model)")
        self.draft_btn.setText("✍ Draft in my voice" if model else f"✍ Fill in from the {src}")
        if model:
            tip = (f"Ask the model for a draft in your voice, from your {src} and plan. Your "
                   "current text is kept as an earlier version.")
        elif mp.drafts_with_model(self.kind) or src == "text":
            tip = (f"Fill this in from your {src} and plan (no model). Your current text is "
                   "kept as an earlier version.")
        else:
            tip = ("Read this from the script again (no model: it is a fact of the script). "
                   "Your current text is kept as an earlier version.")
        self.draft_btn.setToolTip(tip)

    def showEvent(self, event):
        try:
            if self.project is not None:     # the kind or the chapters changed since (F.11)
                was = self.scope
                if self._sync_kind() or self.scope != was:
                    self.show_document(self.kind)
            self._label_buttons()            # a model set up in Settings since
        except Exception as e:               # an exception escaping a Qt event aborts the app
            print(f"[submission] {e}")
        super().showEvent(event)

    def hideEvent(self, event):
        try:
            self.flush()
        except Exception as e:               # also called while the widget is torn down
            print(f"[submission] {e}")
        super().hideEvent(event)

    # ── The query's agent (9.3 addendum) ─────────────────────────────

    NO_AGENT = "To: no agent chosen"

    def addressee(self) -> dict:
        """The agent the query letter is addressed to ({} for none)."""
        if self.project is None:
            return {}
        to = store.document(self.project, self.scope, "query").get("to")
        return dict(to) if isinstance(to, dict) else {}

    def refresh_agents(self) -> None:
        """The To list: no agent, then the agent list's agents."""
        from src.ai import query_address as qa
        shown = self.kind == "query" and self.project is not None
        self.to_pick.setVisible(shown)
        if not shown:
            return
        was = self._loading
        self._loading = True
        self.to_pick.clear()
        self.to_pick.addItem(self.NO_AGENT, None)
        to = self.addressee()
        pick = 0
        for agent in self.agents_source() or []:
            info = qa.agent_info(agent)
            if not info.get("name"):
                continue
            label = info["name"] + (f" · {info['agency']}" if info.get("agency") else "")
            self.to_pick.addItem(f"To: {label}", info)
            self.to_pick.setItemData(self.to_pick.count() - 1, label,
                                     Qt.ItemDataRole.ToolTipRole)   # the full name when elided
            if to and (info.get("id") == to.get("id") or
                       (not to.get("id") and info["name"] == to.get("name"))):
                pick = self.to_pick.count() - 1
        if to.get("name") and not pick:                 # no longer in the list: still shown
            self.to_pick.addItem(f"To: {to['name']}", to)
            pick = self.to_pick.count() - 1
        self.to_pick.setCurrentIndex(pick)
        self._loading = was

    def _to_changed(self, _i: int) -> None:
        if not self._loading:
            self.address_to(self.to_pick.currentData())

    def address_to(self, info: Optional[dict], ask=None) -> dict:
        """Address the query letter to ``info`` (None: no agent). An edited
        letter has only its greeting changed, after the writer says yes."""
        from src.ai import query_address as qa
        if self.project is None:
            return {}
        self.flush()
        res = qa.address(self.project, self.scope, qa.agent_info(info), ask or self._ask,
                         chosen_comps=self.comps())
        self.refresh_query()
        if res.get("note") or res.get("kept"):
            extra = res.get("note") or ""
            if res.get("kept"):
                extra = (extra + " Your earlier text is kept: More ▾ › Earlier versions.").strip()
            self._show_status(store.document(self.project, self.scope, self.kind), extra)
        return res

    def _ask(self, question: str) -> bool:
        from PyQt6.QtWidgets import QMessageBox
        return QMessageBox.question(
            self, "Query letter", question,
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        ) == QMessageBox.StandardButton.Yes

    def refresh_query(self) -> None:
        """The stored letter changed elsewhere (Compose Email): show it."""
        if self.kind == "query" and self.project is not None:
            self._timer.stop()
            self._load_text()
            self.refresh_agents()

    # ── Comparable titles ────────────────────────────────────────────

    def _load_comps(self) -> None:
        self._loading = True
        self.comp_list.clear()
        saved = store.comps(self.project, self.scope) if self.project else {"chosen": [], "own": ""}
        candidates = sp.comp_candidates(self.project) if self.project else []
        for c in candidates + [c for c in saved["chosen"] if c not in candidates]:
            item = QListWidgetItem(c)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Checked if c in saved["chosen"]
                               else Qt.CheckState.Unchecked)
            self.comp_list.addItem(item)
        self.comp_list.setVisible(self.comp_list.count() > 0)
        self.no_genre.setVisible(self.comp_list.count() == 0)
        self.own_comps.setText(saved["own"])
        self._loading = False

    def ticked(self) -> List[str]:
        return [self.comp_list.item(i).text() for i in range(self.comp_list.count())
                if self.comp_list.item(i).checkState() == Qt.CheckState.Checked]

    def _save_comps(self) -> None:
        if self._loading or self.project is None:
            return
        store.set_comps(self.project, self.scope, self.ticked(), self.own_comps.text())

    def comps(self) -> List[str]:
        saved = store.comps(self.project, self.scope) if self.project else {"chosen": [], "own": ""}
        return sp.chosen_comps(saved["chosen"], saved["own"])

    # ── Editing ──────────────────────────────────────────────────────

    def _edited(self) -> None:
        if not self._loading:
            self._timer.start()

    def flush(self) -> None:
        """Store the writer's text now, if it changed."""
        from src.ui import guest_sheet_ui
        guest_sheet_ui.before_flush(self)       # G.7: the sheet's last change first
        self._timer.stop()
        if self.project is None or self._loading:
            return
        # Only into the document the editor holds: after a change of
        # project, part or document the editor still shows the old one
        # until it is loaded, and that text must never be stored as the
        # new one's (it would empty a stored draft; found in F.11).
        shown = getattr(self, "_shown", None)
        if shown is None or shown[0] is not self.project or shown[1:] != (self.scope, self.kind):
            return
        typed = self.editor.toPlainText()
        if typed != store.text(self.project, self.scope, self.kind):
            store.set_text(self.project, self.scope, self.kind, typed)

    # ── Drafting ─────────────────────────────────────────────────────

    def _menu_state(self) -> None:
        self.act_model.setEnabled(ai_available() and not self._busy and
                                  (not mp.is_media(self.kind) or mp.drafts_with_model(self.kind)))
        self.act_template.setEnabled(not self._busy)

    def draft(self, use_model: Optional[bool] = None) -> None:
        """A new draft of the document shown: the template, or the model's."""
        if self.project is None or self._busy:
            return
        self.flush()
        from src.ui import corrections_ui
        if corrections_ui.add(self):            # G.10: one more correction at the end
            return
        from src.ui import paper_package_ui
        if not paper_package_ui.may_replace(self):  # Z.14: a typed abstract, asked first
            return
        if use_model is None:
            use_model = ai_available()
        if mp.is_media(self.kind) and not mp.drafts_with_model(self.kind):
            use_model = False                # F.11: read from the script, never drafted
        project, scope, kind, comps = self.project, self.scope, self.kind, self.comps()
        agent = self.addressee() if kind == "query" else {}
        self._set_busy(True, "Drafting with the model…" if use_model else "Filling in…")

        def work():
            if use_model:
                return model_draft(kind, project, scope, comps, agent)
            if mp.is_media(kind):            # F.11
                return {"text": mp.template(kind, project, scope), "model": "", "fit": None}
            return {"text": sp.template(kind, project, scope, chosen_comps=comps, agent=agent),
                    "model": "", "fit": None}

        def done(result, error):
            self._set_busy(False)
            if error or not result:
                same = self.project is project and self.scope == scope and self.kind == kind
                if self.project is not None:
                    self._show_status(
                        store.document(self.project, self.scope, self.kind),
                        f"Couldn't make the draft ({error or 'no reply'}); your text is "
                        "unchanged." if same else "")
            else:
                self.land(project, scope, kind, result, "model" if use_model else "template")
            if use_model or (result and not error):
                self._fill_if_empty()      # a document opened while this one was drafting

        from src.ui.background import run_background
        self._task = run_background(work, done, owner=self, label="submission")

    def land(self, project: Any, scope: Optional[str], kind: str, result: dict,
             source: str) -> None:
        """Store a finished draft for the document it was asked for; show
        it only if that document is still on screen."""
        if self.project is project and self.scope == scope and self.kind == kind:
            self.flush()                     # the writer's latest typing is kept first
        got = store.put_draft(project, scope, kind, result["text"], source,
                              model=result.get("model", ""), fit=result.get("fit"))
        if not (self.project is project and self.scope == scope and self.kind == kind):
            if self.project is not None:      # the busy message gives way to the shown document's
                self._show_status(store.document(self.project, self.scope, self.kind))
            return
        self._load_text()
        voice = result.get("voice") or ""             # G.13: which voice drafted it
        if result.get("room"):                        # X.10: the model's reply was short
            voice = " ".join(x for x in (voice, result["room"]) if x)
        if got["kept"]:
            self._show_status(store.document(project, scope, kind),
                              "New draft. Your earlier text is kept: More ▾ › Earlier versions."
                              + (f" {voice}" if voice else ""))
        elif voice:
            self._show_status(store.document(project, scope, kind), voice)

    def _set_busy(self, busy: bool, message: str = "") -> None:
        self._busy = busy
        self.draft_btn.setEnabled(not busy)
        if busy:
            self.status.setText(message)

    # ── Earlier versions ─────────────────────────────────────────────

    def _fill_versions(self) -> None:
        self.versions_menu.clear()
        versions = store.document(self.project, self.scope, self.kind).get("versions") \
            if self.project else []
        if not versions:
            a = self.versions_menu.addAction("None yet")
            a.setEnabled(False)
            return
        for i in reversed(range(len(versions))):
            v = versions[i]
            words = " ".join((v.get("text") or "").split()[:8])
            who = {"writer": "yours", "model": "model", "template": "template"}.get(
                v.get("source", ""), v.get("source", ""))
            self.versions_menu.addAction(f"{v.get('saved_at', '')} · {who} · {words}…",
                                         lambda i=i: self.restore(i))

    def restore(self, index: int) -> None:
        self.flush()
        if store.restore(self.project, self.scope, self.kind, index) is not None:
            self._load_text()
            self._show_status(store.document(self.project, self.scope, self.kind),
                              "Earlier version back; the text it replaced is kept too.")

    # ── Export ───────────────────────────────────────────────────────

    def export(self, everything: bool = False, path: str = "", fmt: str = "") -> bool:
        if self.project is None:
            return False
        self.flush()
        kinds = tuple(k for k in self.docs() if k not in mp.NOT_PUBLISHED) if everything \
            else (self.kind,)                 # G.7: the guest sheet is for the recording
        texts = {k: store.text(self.project, self.scope, k) for k in kinds}
        if not any(t.strip() for t in texts.values()):
            notify.empty(self, "Export", "Nothing to export yet: fill in a document first.")
            return False
        if not path:
            name = mp.name(self.project) if everything else mp.label(self.kind)
            formats = dict(sp.EXPORT_FORMATS, **({"md": "Markdown (*.md)"}
                                                 if self.kind in mp.NOT_PUBLISHED else {}))
            filters = ";;".join(formats.values())
            path, chosen = QFileDialog.getSaveFileName(self, f"Export {name.lower()}",
                                                       f"{name}.docx", filters)
            if not path:
                return False
            fmt = next((k for k, v in formats.items() if v == chosen), "")
        fmt = fmt or (path.rsplit(".", 1)[-1].lower() if "." in path else "docx")
        markdown = fmt == "md" and self.kind in mp.NOT_PUBLISHED and not everything   # G.7
        if fmt not in sp.EXPORT_FORMATS and not markdown:
            fmt = "docx"
        if not path.lower().endswith("." + fmt):
            path += "." + fmt
        if markdown:
            from src.export import guest_sheet_export
            ok = guest_sheet_export.markdown(self.project, self.scope, texts[self.kind], path)
        else:
            media = mp.is_media(self.kind) or (self.kind == "previously" and self._media)
            ok = (mp.export if media else sp.export)(           # G.16: Previously in either
                self.project, self.scope, texts, path, fmt)
        if ok:
            notify.done(self, "Exported", f"Saved to {path}", path=path)
        else:
            notify.notice(self, "Export", "The export failed; nothing was changed.")
        return ok


def show_in(manager: Any, wanted: bool) -> bool:
    """Show the package in the Publishing tab's details area (``wanted``),
    or put it away, kept for next time, when an agent is chosen instead.
    Returns ``wanted``. The caller has already saved the agent shown."""
    area = manager.details_scroll
    view = manager.package_view
    if wanted:
        if view is None:
            view = manager.package_view = PackageView()
            view.set_project(manager.project)
        view.agents_source = lambda: manager.agents     # the query's To list (9.3 addendum)
        manager.current_agent_widget = None     # replaced (and deleted) below
        if area.widget() is not view:
            area.setWidget(view)
        view.show()
        view.refresh_agents()                   # names may have changed on an agent's page
        # Room for the drafts: the page scrolls on a small screen instead.
        area.setMinimumHeight(view.fontMetrics().lineSpacing() * 24)
        return True
    if view is not None and area.widget() is view:
        view.flush()
        area.takeWidget()
        view.hide()
        view.setParent(manager)                 # kept, hidden, for next time
        area.setMinimumHeight(0)
    return False
