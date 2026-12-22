"""Attributions tab - view all annotations and attributions across all chapters.

For a true story (Journalism, Editorial series, or a project ticked "A true
story") it also holds the **sources list** (piece F.7, ``sources_view``):
"Sources" in its Filter by list. Any other project sees the screen exactly
as before; none of the sources part is built for it.
"""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTreeWidget, QTreeWidgetItem,
    QPushButton, QLabel, QComboBox, QTextEdit, QSplitter, QGroupBox
)
from PyQt6.QtCore import Qt, pyqtSignal

from src.models.project import Manuscript
from src.ui.styles import COLORS  # the theme's tokens (N.4)


class AttributionsTab(QWidget):
    """Tab for viewing all annotations and attributions across chapters."""

    jump_to_annotation = pyqtSignal(str, str)  # chapter_id, annotation_id
    sources_changed = pyqtSignal()             # F.7: links changed outside the editor

    def __init__(self, parent=None):
        """Initialize attributions tab."""
        super().__init__(parent)
        self.manuscript = None
        self.sources_part = None          # F.7: built the first time a true story needs it
        self._sources_for = None          # the project "Sources" was first chosen for
        self._selected_use = None
        self._init_ui()

    def _init_ui(self):
        """Initialize UI."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)

        # Header
        header = QLabel("📚 Annotations & Attributions")
        header.setStyleSheet("font-size: 18px; font-weight: bold; padding: 10px;")
        layout.addWidget(header)

        # Filter controls
        filter_layout = QHBoxLayout()

        filter_label = QLabel("Filter by:")
        filter_layout.addWidget(filter_label)

        self.filter_combo = QComboBox()
        self.filter_combo.addItems(["All", "Notes", "Attributions", "Recommendations"])
        self.filter_combo.currentTextChanged.connect(self._update_display)
        filter_layout.addWidget(self.filter_combo)

        filter_layout.addStretch()

        stats_label = QLabel()
        self.stats_label = QLabel("0 annotations")
        self.stats_label.setStyleSheet(f"color: {COLORS['ink_faint']}; font-size: 12px;")
        filter_layout.addWidget(self.stats_label)

        layout.addLayout(filter_layout)

        # Splitter for tree and preview
        splitter = QSplitter(Qt.Orientation.Horizontal)

        # Left: Tree view of annotations
        tree_widget = QWidget()
        tree_layout = QVBoxLayout(tree_widget)
        tree_layout.setContentsMargins(0, 0, 0, 0)

        tree_label = QLabel("Annotations by Chapter")
        tree_label.setStyleSheet("font-weight: bold; margin: 8px 0;")
        tree_layout.addWidget(tree_label)

        self.tree = QTreeWidget()
        self.tree.setHeaderLabels([_kind_say("Chapter / Line"), "Type", "Preview"])
        self.tree.setColumnWidth(0, 200)
        self.tree.setColumnWidth(1, 100)
        self.tree.itemClicked.connect(self._on_item_clicked)
        self.tree.itemDoubleClicked.connect(self._on_item_double_clicked)
        tree_layout.addWidget(self.tree)
        self._tree_layout = tree_layout
        self._tree_label = tree_label

        splitter.addWidget(tree_widget)

        # Right: Preview panel
        preview_widget = QWidget()
        preview_layout = QVBoxLayout(preview_widget)
        preview_layout.setContentsMargins(8, 0, 0, 0)

        preview_label = QLabel("Annotation Preview")
        preview_label.setStyleSheet("font-weight: bold; margin: 8px 0;")
        preview_layout.addWidget(preview_label)

        self.preview_group = QGroupBox("No annotation selected")
        preview_group_layout = QVBoxLayout()

        self.preview_content = QTextEdit()
        self.preview_content.setReadOnly(True)
        self.preview_content.setPlaceholderText("Select an annotation to view details...")
        preview_group_layout.addWidget(self.preview_content)

        self.jump_button = QPushButton("Jump to Chapter")
        self.jump_button.clicked.connect(self._jump_to_selected)
        self.jump_button.setEnabled(False)
        preview_group_layout.addWidget(self.jump_button)

        self.preview_group.setLayout(preview_group_layout)
        preview_layout.addWidget(self.preview_group)
        self._preview_layout = preview_layout
        self._preview_label = preview_label

        splitter.addWidget(preview_widget)

        # Set splitter sizes
        splitter.setStretchFactor(0, 2)
        splitter.setStretchFactor(1, 1)

        layout.addWidget(splitter)
        from src.ui import revise_look; revise_look.attributions(self, header, splitter)   # N.8

    def set_manuscript(self, manuscript: Manuscript):
        """Set manuscript and update display."""
        self.manuscript = manuscript
        self._update_display()

    def _update_display(self):
        """Update tree view with annotations."""
        if self._sync_sources_filter():                       # F.7: the sources list
            return
        self.tree.headerItem().setText(0, _kind_say("Chapter / Line"))   # F.15: the kind's word
        self.tree.clear()
        self.selected_chapter_id = None
        self.selected_annotation_id = None

        if not self.manuscript:
            self.stats_label.setText("No manuscript loaded")
            return

        # Get filter
        filter_type = self.filter_combo.currentText().lower()

        # Collect all annotations
        total_annotations = 0
        type_counts = {"notes": 0, "attributions": 0, "recommendations": 0}

        for chapter in self.manuscript.chapters:
            if not chapter.annotations:
                continue

            # Filter annotations
            filtered_annotations = chapter.annotations
            if filter_type != "all":
                filtered_annotations = [
                    a for a in chapter.annotations
                    if (filter_type == "notes" and a.annotation_type == "note") or
                       (filter_type == "attributions" and a.annotation_type == "attribution") or
                       (filter_type == "recommendations" and a.annotation_type == "recommendation")
                ]

            if not filtered_annotations:
                continue

            # Create chapter item
            chapter_item = QTreeWidgetItem(self.tree)
            chapter_item.setText(0, f"Chapter {chapter.number}: {chapter.title}")
            chapter_item.setText(1, f"{len(filtered_annotations)} items")
            chapter_item.setExpanded(True)

            # Sort annotations by line number
            sorted_annotations = sorted(filtered_annotations, key=lambda a: a.line_number)

            # Add annotation items
            for annotation in sorted_annotations:
                ann_item = QTreeWidgetItem(chapter_item)

                # Type icon
                type_icon = {"note": "📝", "attribution": "🔗", "recommendation": "💡"}
                icon = type_icon.get(annotation.annotation_type, "📝")

                ann_item.setText(0, f"{icon} Line {annotation.line_number}")
                ann_item.setText(1, annotation.annotation_type.capitalize())

                # Preview (first 50 chars)
                preview = annotation.content[:50] + "..." if len(annotation.content) > 50 else annotation.content
                ann_item.setText(2, preview)

                # Store IDs
                ann_item.setData(0, Qt.ItemDataRole.UserRole, (chapter.id, annotation.id))

                total_annotations += 1
                type_counts[annotation.annotation_type + "s"] = type_counts.get(annotation.annotation_type + "s", 0) + 1

        # Update stats
        stats_parts = [f"{total_annotations} total"]
        if filter_type == "all":
            if type_counts["notes"] > 0:
                stats_parts.append(f"{type_counts['notes']} notes")
            if type_counts["attributions"] > 0:
                stats_parts.append(f"{type_counts['attributions']} attributions")
            if type_counts["recommendations"] > 0:
                stats_parts.append(f"{type_counts['recommendations']} recommendations")

        self.stats_label.setText(", ".join(stats_parts))

    def _on_item_clicked(self, item, column):
        """Handle tree item click."""
        data = item.data(0, Qt.ItemDataRole.UserRole)
        if self._sources_clicked(data):                      # F.7
            return
        if not data:
            self.preview_content.clear()
            self.preview_group.setTitle("No annotation selected")
            self.jump_button.setEnabled(False)
            return

        chapter_id, annotation_id = data
        self.selected_chapter_id = chapter_id
        self.selected_annotation_id = annotation_id

        # Find annotation
        chapter = next((c for c in self.manuscript.chapters if c.id == chapter_id), None)
        if not chapter:
            return

        annotation = next((a for a in chapter.annotations if a.id == annotation_id), None)
        if not annotation:
            return

        # Update preview
        type_icon = {"note": "📝", "attribution": "🔗", "recommendation": "💡"}
        icon = type_icon.get(annotation.annotation_type, "📝")

        self.preview_group.setTitle(f"{icon} {annotation.annotation_type.capitalize()} - Line {annotation.line_number}")

        # Build preview text
        preview_text = f"**Content:**\n{annotation.content}\n\n"

        if annotation.annotation_type == "attribution" and annotation.referenced_name:
            preview_text += f"**References:**\n"
            preview_text += f"Type: {annotation.referenced_type or 'Unknown'}\n"
            preview_text += f"Name: {annotation.referenced_name}\n"

        preview_text += f"\n**Location:**\n"
        preview_text += f"Chapter {chapter.number}: {chapter.title}, Line {annotation.line_number}"

        self.preview_content.setMarkdown(preview_text)
        self.jump_button.setEnabled(True)

    def _on_item_double_clicked(self, item, column):
        """Handle double-click - jump to annotation."""
        self._jump_to_selected()

    def _jump_to_selected(self):
        """Jump to selected annotation in chapter."""
        if self._selected_use and self._filter_is_sources():   # F.7: a source's link
            self.go_to_use(*self._selected_use)
            return
        if self.selected_chapter_id and self.selected_annotation_id:
            self.jump_to_annotation.emit(self.selected_chapter_id, self.selected_annotation_id)

    # ── The sources list (F.7; only for a true story) ─────────────────

    def _project(self):
        from src.models import project_kind as pk
        return pk.current()

    def _filter_is_sources(self) -> bool:
        from src.ui import sources_view
        at = sources_view.filter_at(self.filter_combo)
        return at >= 0 and self.filter_combo.currentIndex() == at

    def _sync_sources_filter(self) -> bool:
        """"Sources" in the Filter by list for a true story (chosen the first
        time for each project), gone for any other. True when the sources
        list was drawn instead of the annotations."""
        from src.data import source_links as sl
        from src.ui import sources_view
        project = self._project()
        on = sl.applies(project)
        at = sources_view.filter_at(self.filter_combo)
        if on and at < 0:
            self.filter_combo.blockSignals(True)
            self.filter_combo.insertItem(0, sources_view.FILTER, sources_view.FILTER_KEY)
            self.filter_combo.blockSignals(False)
            at = 0
        shown = _cite(project, sources_view.FILTER)        # Z.11b: "References" for a paper
        if on and self.filter_combo.itemText(at) != shown:
            self.filter_combo.blockSignals(True)
            self.filter_combo.setItemText(at, shown)
            self.filter_combo.blockSignals(False)
        elif not on and at >= 0:
            self.filter_combo.blockSignals(True)
            was = self.filter_combo.currentIndex() == at
            self.filter_combo.removeItem(at)
            if was:
                self.filter_combo.setCurrentIndex(0)
            self.filter_combo.blockSignals(False)
        if on and self._sources_for is not project:
            self._sources_for = project
            self.filter_combo.blockSignals(True)
            self.filter_combo.setCurrentIndex(at)
            self.filter_combo.blockSignals(False)
        sources = on and self._filter_is_sources()
        self._sources_mode(sources)
        if sources:
            self._show_sources(project)
        return sources

    def _sources_mode(self, on: bool) -> None:
        part = self.sources_part
        if on and part is None:
            from src.ui import sources_view
            part = self.sources_part = sources_view.SourcesPart(
                self, self._tree_layout, self._preview_layout)
        if part is None:
            return
        part.row_host.setVisible(on)
        if not on:
            part.scroll.setVisible(False)
            self.preview_group.setVisible(True)
            self._selected_use = None
            self.tree.setHeaderLabels([_kind_say("Chapter / Line"), "Type", "Preview"])
            self._tree_label.setText(_kind_say("Annotations by Chapter"))
            self._preview_label.setText("Annotation Preview")

    def _show_sources(self, project, keep: str = "") -> None:
        from src.data import source_links as sl
        from src.data import sources_store as store
        from src.ui import sources_view
        keep = keep or self.selected_source()
        self.tree.clear()
        self.tree.setHeaderLabels([_cite(project, "Source / where used"), "Kind", "Details"])
        self._tree_label.setText(_cite(project, "Sources"))
        self._preview_label.setText(_cite(project, "Source"))
        self.sources_part.words(project)         # Z.11b
        rows = store.sources(project)
        counts = sl.use_counts(project)
        from src.utils import paper_checks; uncited = paper_checks.not_cited(project)  # Z.16
        found = None
        for s in rows:
            item = QTreeWidgetItem(self.tree)
            item.setText(0, store.shown_name(s))
            item.setToolTip(0, " · ".join(x for x in (store.shown_name(s), s.get("about", "")) if x))
            item.setText(1, store.type_word(s))
            n = counts.get(s["id"], 0)
            details = (f"{n} place" + ("" if n == 1 else "s")) if n else "not used yet"
            if s.get("on_record") is False:
                details += " · off the record"
            details = paper_checks.list_details(details, s["id"], uncited)   # Z.16: "Not cited"
            item.setText(2, details)
            item.setData(0, Qt.ItemDataRole.UserRole, ("source", s["id"]))
            for scope, ch, link in sl.uses(project, s["id"]):
                use = QTreeWidgetItem(item)
                use.setText(0, sources_view._where(project, scope, ch))
                use.setText(1, f"Line {link.line_number}")
                use.setText(2, sources_view._short(link.content, 50))
                use.setToolTip(2, link.content)
                use.setData(0, Qt.ItemDataRole.UserRole, ("use", ch.id, link.id))
            item.setExpanded(True)
            if s["id"] == keep:
                found = item
        n_links = sum(counts.values())
        self.stats_label.setText(_cite(project, f"{len(rows)} source" + ("" if len(rows) == 1 else "s"))
                                 + f", {n_links} link" + ("" if n_links == 1 else "s"))
        part = self.sources_part
        if found is not None:
            self.tree.setCurrentItem(found)
            self._show_source_page(project, keep)
        else:
            part.page.sid = ""
            self._show_preview_empty(bool(rows))

    def _show_preview_empty(self, any_sources: bool) -> None:
        part = self.sources_part
        part.scroll.setVisible(False)
        self.preview_group.setVisible(True)
        project = self._project()
        self.preview_group.setTitle(_cite(project, "No source selected"))
        self.preview_content.clear()
        self.preview_content.setPlaceholderText(_cite(project,
            "Choose a source to see its details and every place it is used."
            if any_sources else
            "No sources yet. ＋ New source adds one. Or on Write, highlight a quote or a "
            "claim, right-click ▸ 🔗 Source ▸ ＋ New source…."))
        self.jump_button.setEnabled(False)

    def _show_source_page(self, project, sid: str) -> None:
        part = self.sources_part
        self._selected_use = None
        self.preview_group.setVisible(False)
        part.scroll.setVisible(True)
        if part.page.sid == sid and part.page.project is project:
            part.page.refresh_uses()
        else:
            part.page.load(project, sid)

    def _sources_clicked(self, data) -> bool:
        if not (isinstance(data, tuple) and data and data[0] in ("source", "use")):
            return False
        project = self._project()
        if data[0] == "source":
            self._show_source_page(project, data[1])
            return True
        from src.data import source_links as sl
        from src.data import sources_store as store
        _tag, cid, lid = data
        self._selected_use = (cid, lid)
        part = self.sources_part
        if part is not None:
            part.page.flush()
            part.scroll.setVisible(False)
        self.preview_group.setVisible(True)
        ch = project.find_chapter(cid) if hasattr(project, "find_chapter") else None
        link = next((l for l in sl.links_in(ch) if l.id == lid), None) if ch else None
        if link is None:
            return True
        s = store.get(project, link.referenced_id) or {}
        self.preview_group.setTitle(f"🔗 {store.shown_name(s) if s else _cite(project, 'Source')}")
        self.preview_content.setMarkdown(
            f"**Linked words:**\n{link.content}\n\n**{_cite(project, 'Source')}:**\n"
            f"{store.shown_name(s) if s else link.referenced_name or ''}"
            f"{' (' + store.type_word(s).lower() + ')' if s else ''}\n\n**Location:**\n"
            f"{getattr(ch, 'title', '')}, Line {link.line_number}")
        self.jump_button.setEnabled(True)
        return True

    def selected_source(self) -> str:
        item = self.tree.currentItem()
        data = item.data(0, Qt.ItemDataRole.UserRole) if item is not None else None
        if isinstance(data, tuple) and data and data[0] == "source":
            return data[1]
        if isinstance(data, tuple) and data and data[0] == "use" and item.parent() is not None:
            parent = item.parent().data(0, Qt.ItemDataRole.UserRole)
            return parent[1] if isinstance(parent, tuple) else ""
        return ""

    def refresh_sources(self, keep: str = "") -> None:
        if self._filter_is_sources():
            self._show_sources(self._project(), keep)

    def show_source(self, sid: str) -> bool:
        """Open the source's page (from the editor's right-click or margin)."""
        from src.ui import sources_view
        at = sources_view.filter_at(self.filter_combo)
        if at < 0:
            self._update_display()
            at = sources_view.filter_at(self.filter_combo)
        if at < 0:
            return False
        if self.filter_combo.currentIndex() != at:
            self.filter_combo.blockSignals(True)
            self.filter_combo.setCurrentIndex(at)
            self.filter_combo.blockSignals(False)
            self._update_display()
        self.refresh_sources(keep=sid)
        return self.selected_source() == sid

    def new_source(self) -> None:
        from src.data import sources_store as store
        try:
            s = store.add(self._project(), "", "person")
            if s is None:
                self.stats_label.setText("The sources list could not be saved.")
                return
            self.refresh_sources(keep=s["id"])
            if self.sources_part is not None:
                self.sources_part.page.name_edit.setFocus()
        except Exception as e:                   # never escape a slot (rule 7)
            print(f"[sources] {e}")

    def delete_source(self) -> bool:
        """Delete the chosen source, after asking (D.14). Its links go; the
        text stays as it is."""
        from src.data import source_links as sl
        from src.data import sources_store as store
        from src.ui import source_links_ui
        from src.ui.ui_kit import confirm_delete
        project, sid = self._project(), self.selected_source()
        s = store.get(project, sid) if sid else None
        if s is None:
            return False
        n = len(sl.links_to(project, sid))
        detail = (f"It is linked in {n} place" + ("" if n == 1 else "s")
                  + ": the links go, and your text stays as it is."
                  if n else "It is not linked anywhere in the text.")
        from src.ui import interview_ui                       # Z.9: says it has an interview
        detail += interview_ui.delete_detail(project, sid)
        if not confirm_delete(self, "source", store.shown_name(s), detail=detail):
            return False
        gone = sl.unlink_all(project, sid)
        store.remove(project, sid)
        from src.data import interviews; interviews.forget_source(project, sid)   # Z.9
        if self.sources_part is not None:
            self.sources_part.page.sid = ""
        source_links_ui.forget(self.window(), gone)
        self.refresh_sources()
        if gone:
            self.sources_changed.emit()
        return True

    def copy_sources(self) -> None:
        from src.data import sources_store as store
        from src.ui import sources_view
        project = self._project()
        sources_view.copy_text(store.public_list(project, getattr(project, "name", "")))
        self.stats_label.setText("Copied the list, without private details.")

    def export_sources(self, path: str = "") -> bool:
        from src.ui import sources_view
        project = self._project()
        path = path or sources_view.ask_export_path(self, project)
        if not path:
            return False
        ok = sources_view.export_to(project, path, getattr(project, "name", ""))
        self.stats_label.setText("Exported the list, without private details." if ok
                                 else "The list could not be exported.")
        return ok

    def go_to_use(self, chapter_id: str, link_id: str) -> None:
        from src.ui import source_links_ui
        try:
            if not source_links_ui.go_to_use(self.window(), chapter_id, link_id):
                self.jump_to_annotation.emit(chapter_id, link_id)
        except Exception as e:                   # never escape a slot (rule 7)
            print(f"[sources] {e}")

    def source_edited(self, sid: str) -> None:
        self.sources_changed.emit()
        self.refresh_sources(keep=sid)

    def showEvent(self, event) -> None:
        super().showEvent(event)
        try:                                     # F.7: the kind or the tick changed meanwhile
            from src.data import source_links as sl
            from src.ui import sources_view
            if sl.applies(self._project()) != (sources_view.filter_at(self.filter_combo) >= 0):
                self._update_display()
            elif self._filter_is_sources():      # F.9: a source added from People meanwhile
                self.refresh_sources(keep=self.selected_source())
        except Exception as e:
            print(f"[sources] {e}")


def _cite(project, text: str) -> str:
    """Z.11b: "source" in the kind's word (a paper's "reference")."""
    try:
        from src.ui import source_words
        return source_words.say(project, text)
    except Exception:
        return text


def _kind_say(text: str) -> str:
    """The open project's words (F.15); a Novel's text is unchanged."""
    from src.models.project_kind import say
    return say(None, text)
