"""Settings ▸ Models, set up as Cline sets up its models (2 Dec).

The writer: "reduce the number of models to those loaded currently along
with gemma 4 variants, cydonia, and skyfall … add and display descriptions
for the models and their uses. Allow users to add new models that are
open ai compatible … or via hugging face with a download … allow users to
set context windows, input tokens, and output tokens. have the tool
respect the limits for each model."

* **The list** (:func:`populate`): the models on this computer, the
  Gemma 4 family, Cydonia, Skyfall, the writer's own (added from Hugging
  Face), any model a setting uses, and the servers' models the writer
  added. Each row says what the model is good for under its name. **Show
  every model** lists the whole catalog as before (nothing is removed).
* **The chosen model** (:func:`selected`): what it is, what it is good
  for, its size and memory, and its limits: Context window, Max input
  tokens, Max output tokens, with Starting figures to put them back.
  Saved with the dialog's Save (:func:`save`), only where changed.
* **Add a model…** (``add_model_dialog``): an OpenAI-compatible server or
  Hugging Face (then downloaded, after the usual question). **Remove**
  takes a model the writer added off the list (asks first; downloaded
  files stay on disk).
* The **Active Local Model** list holds the same short list
  (:func:`trim_combo`); any id can still be typed in it.

The limits are kept to by ``context_budget`` (``model_limits``). Call
lines only in ``settings_dialog`` (rule 14).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Set, Tuple

from PyQt6.QtCore import QSize, Qt
from PyQt6.QtGui import QColor, QFont, QFontMetrics
from PyQt6.QtWidgets import (
    QCheckBox, QDialog, QFormLayout, QHBoxLayout, QLabel, QListWidgetItem, QMessageBox,
    QPushButton, QStyle, QStyledItemDelegate, QWidget,
)

from src.ai import model_limits
from src.ui.add_model_dialog import AddModelDialog, token_box
from src.ui.seen import word_ink

LEGEND = ("Listed: the models on this computer (✓), the Gemma 4 family, Cydonia and "
          "Skyfall, and the models you add. Choose one to see what it is good for and "
          "set its limits.")
NOT_TEXT = ("audio", "tokenizer", "tts", "whisper", "speech", "chatterbox")


@dataclass
class ServerModel:
    """A model on a server the writer added (a row in the list)."""
    model_id: str              # the limits' key: server:<address>|<model>
    display_name: str
    url: str
    model: str
    size_gb: float = 0.0
    requires_trust_remote_code: bool = False
    description: str = ""
    best_for: str = ""
    ram_required: str = "On the server"


# ── What is on this computer and in use ──────────────────────────────

def downloaded_text_models() -> Dict[str, float]:
    """{id: GB on disk} for the text models in the Hugging Face cache (never
    a picture, video or voice model). Read from disk; {} when unreadable."""
    out: Dict[str, float] = {}
    try:
        from huggingface_hub import scan_cache_dir
        repos = scan_cache_dir().repos
    except Exception:
        return out
    from src.ai.mlx_utils import _local_config
    for r in repos:
        if getattr(r, "repo_type", "model") != "model":
            continue
        rid = r.repo_id
        if any(w in rid.lower() for w in NOT_TEXT):
            continue
        arch = (_local_config(rid) or {}).get("architectures") or []
        if any(str(a).endswith(("ForCausalLM", "ForConditionalGeneration")) for a in arch):
            out[rid] = round(r.size_on_disk / 1024 ** 3, 1)
    return out


def in_use(dlg: Any = None) -> Set[str]:
    """Model ids a setting names: the active local model and any task's."""
    ids: Set[str] = set()
    try:
        s = getattr(dlg, "settings", None) or {}
        if s.get("local_model_id"):
            ids.add(s["local_model_id"])
    except Exception:
        pass
    try:
        from src.config.creativeos_config import get_creativeos_config, parse_task_model_spec
        cfg = get_creativeos_config()
        for k, v in dict(cfg.settings).items():
            if k == "model_for_meaning":         # X.7b: an embedding model, never a writing one
                continue
            if k.startswith("model_for_") and isinstance(v, str) and v:
                got = parse_task_model_spec(v)
                if got.get("model_id"):
                    ids.add(got["model_id"])
    except Exception:
        pass
    return ids


def _platform_fits(model_id: str) -> bool:
    from src.ai.mlx_utils import can_use_mlx
    low = model_id.lower()
    mlx = low.startswith("mlx-community/") or "-mlx-" in low or low.endswith("-mlx")
    return mlx == bool(can_use_mlx())


def rows(show_all: bool = False, dlg: Any = None,
         on_disk: Optional[Dict[str, float]] = None) -> List[Tuple[Any, bool]]:
    """(model, on this computer) for each row, those on this computer first,
    then the rest in the catalog's order, then the servers' models."""
    from src.ui.model_picker_widget import LocalModelInfo, get_available_models, \
        load_custom_models
    on_disk = downloaded_text_models() if on_disk is None else on_disk
    base = get_available_models()
    own = {m.model_id for m in load_custom_models()}
    listed = base if show_all else model_limits.shortlist(base, on_disk, in_use(dlg), own)
    known = {m.model_id for m in base}
    extra = [LocalModelInfo(model_id=mid, display_name=mid.split("/")[-1], size_gb=gb,
                            description="", ram_required="Unknown", best_for="")
             for mid, gb in sorted(on_disk.items())
             if mid not in known and _platform_fits(mid)]
    try:                                         # X.7b: its files win, however it was added
        from src.ai.retrieval.embedding_models import not_embedding
        keep = set(not_embedding([m.model_id for m in extra]))
        extra = [m for m in extra if m.model_id in keep]
    except Exception as e:
        print(f"[local models] embedding models not told apart: {e}")
    models = listed + extra
    out = [(m, True) for m in models if m.model_id in on_disk] + \
          [(m, False) for m in models if m.model_id not in on_disk]
    try:
        from src.data import model_sources
        for s in model_sources.list_servers():
            if not s.get("model"):
                continue
            key = model_limits.server_key(s["url"], s["model"])
            out.append((ServerModel(key, s.get("name") or s["model"], s["url"], s["model"]),
                        False))
    except Exception as e:
        print(f"[local models] servers: {e}")
    return out


def row_words(model: Any, here: bool) -> Tuple[str, str]:
    """(the row's text, its tooltip)."""
    info = model_limits.about(model.model_id, model)
    if isinstance(model, ServerModel):
        host = model.url.split("://", 1)[-1].rstrip("/")
        first = f"{model.display_name} · server"
        second = info.uses or info.what or f"{model.model} at {host}"
        return f"{first}\n{second}", f"Server: {model.model} at {host}"
    size = f" · {model.size_gb:g} GB" if model.size_gb else ""
    first = f"{'✓ ' if here else ''}{model.display_name}{size}"
    second = info.uses or info.what or "No description yet: add one with the model's limits."
    tip = ("On this computer: " if here else "Not downloaded: ") + model.model_id
    return f"{first}\n{second}", tip


# ── The page ─────────────────────────────────────────────────────────

def install(dlg: Any, group: Any) -> None:
    """Short list, Show every model, the limits and Add / Remove on the
    page's model group (one call line after it is built)."""
    try:
        lay = group.layout()
        from src.ui.kind_words import kids
        for label in kids(group, QLabel):
            if label.text().startswith("📝 Storytelling"):
                label.setText(LEGEND)
        group.setTitle("Models")
        dlg.model_list.setWordWrap(True)
        dlg.model_list.setMaximumHeight(280)
        dlg.model_list.setMinimumHeight(180)
        dlg.limit_edits = {}
        dlg.show_all_models = QCheckBox("Show every model in the catalog")
        dlg.show_all_models.setToolTip("Show every model in the catalog: list the models "
                                       "the short list leaves out.")
        dlg.show_all_models.toggled.connect(lambda _on: refresh(dlg))

        box = QWidget()
        box.setObjectName("modelLimits")
        form = QFormLayout(box)
        form.setContentsMargins(0, 4, 0, 4)
        dlg.limit_context = token_box()
        dlg.limit_context.setToolTip("Context window: the most the model reads and writes in "
                                     "one request. Lower it to save memory.")
        dlg.limit_input = token_box(0, "Automatic")
        dlg.limit_input.setToolTip("Max input tokens: the most the app sends the model. "
                                   "Automatic: the context window less the reply.")
        dlg.limit_output = token_box()
        dlg.limit_output.setToolTip("Max output tokens: the longest reply the app asks for.")
        form.addRow("Context window:", dlg.limit_context)
        form.addRow("Max input tokens:", dlg.limit_input)
        form.addRow("Max output tokens:", dlg.limit_output)
        dlg.limit_tier = tier_box()                         # A.4: the writer's tier
        dlg.tier_edits = {}
        dlg.limit_tier.currentIndexChanged.connect(lambda _i: _tier_edited(dlg))
        form.addRow("Tier:", dlg.limit_tier)
        from src.ui import tuned_row                        # T.5: Settings while it writes
        dlg.tuned_row = tuned_row.TunedRow(box)
        form.addRow(tuned_row.LABEL, dlg.tuned_row)
        dlg.limit_note = QLabel("")
        dlg.limit_note.setWordWrap(True)
        form.addRow("", dlg.limit_note)
        dlg.limit_warning = QLabel("")
        dlg.limit_warning.setObjectName("modelLimitsWarning")
        dlg.limit_warning.setWordWrap(True)
        from src.ui.ui_kit import PALETTE
        dlg.limit_warning.setStyleSheet(
            f"color: {word_ink('warning_ink')}; background: {PALETTE['warning_tint']};"
            " border-radius: 4px; padding: 6px;")
        dlg.limit_warning.setVisible(False)
        form.addRow("", dlg.limit_warning)
        dlg.limit_sizes = {}
        reset = QPushButton("Starting figures")
        reset.setToolTip("Starting figures: put this model's limits back to the app's.")
        reset.clicked.connect(lambda: _reset(dlg))
        dlg.limit_reset = reset
        at_width = QHBoxLayout()
        at_width.addWidget(reset)
        at_width.addStretch(1)
        form.addRow("", at_width)
        lay.insertWidget(lay.indexOf(dlg.model_details_label) + 1, box)
        dlg.limits_box = box
        box.setEnabled(False)
        for spin in (dlg.limit_context, dlg.limit_input, dlg.limit_output):
            spin.valueChanged.connect(lambda _v: _edited(dlg))

        dlg.add_model_btn = QPushButton("Add a model…")
        dlg.add_model_btn.setToolTip("Add a model…: from an OpenAI-compatible server, or from "
                                     "Hugging Face (then downloaded).")
        dlg.add_model_btn.clicked.connect(lambda: add(dlg))
        dlg.remove_model_btn = QPushButton("Remove")
        dlg.remove_model_btn.setToolTip("Remove: take a model you added off the list "
                                        "(asks first; downloaded files stay on disk).")
        dlg.remove_model_btn.setEnabled(False)
        dlg.remove_model_btn.clicked.connect(lambda: remove(dlg))
        row = QHBoxLayout()                      # under the list (a row of its own fits 150%)
        row.addWidget(dlg.show_all_models)
        row.addStretch(1)
        row.addWidget(dlg.add_model_btn)
        row.addWidget(dlg.remove_model_btn)
        lay.insertLayout(lay.indexOf(dlg.model_list) + 1, row)
        dlg.model_list.setItemDelegate(ModelRow(dlg.model_list))
        dlg.model_list.setSpacing(1)
        refresh(dlg)
    except Exception as e:                       # the page stays as it was
        print(f"[local models] {e}")


def _row_holding(lay: Any, widget: Any) -> Any:
    for i in range(lay.count()):
        inner = lay.itemAt(i).layout()
        if inner is not None and inner.indexOf(widget) >= 0:
            return inner
    return None


class ModelRow(QStyledItemDelegate):
    """A row: the name in bold (✓ and green when on this computer), what it
    is good for under it in the softer colour, wrapped to the row."""
    PAD = 6

    def _fonts(self, option):
        bold = QFont(option.font)
        bold.setWeight(QFont.Weight.DemiBold)
        return bold, QFont(option.font)

    def _lines(self, index):
        text = index.data(Qt.ItemDataRole.DisplayRole) or ""
        first, _sep, second = text.partition("\n")
        return first, second

    def sizeHint(self, option, index):                       # noqa: N802 (Qt)
        bold, plain = self._fonts(option)
        first, second = self._lines(index)
        width = max(120, option.rect.width() or self.parent().viewport().width()) - 2 * self.PAD
        h = QFontMetrics(bold).height()
        if second:
            h += QFontMetrics(plain).boundingRect(
                0, 0, width, 1000, int(Qt.TextFlag.TextWordWrap), second).height() + 2
        return QSize(width, h + 2 * self.PAD)

    def paint(self, painter, option, index):                  # noqa: N802 (Qt)
        from src.ui.ui_kit import PALETTE
        painter.save()
        chosen = bool(option.state & QStyle.StateFlag.State_Selected)
        if chosen:
            painter.fillRect(option.rect, option.palette.highlight())
        bold, plain = self._fonts(option)
        first, second = self._lines(index)
        r = option.rect.adjusted(self.PAD, self.PAD, -self.PAD, -self.PAD)
        here = first.startswith("✓")
        on_pick = option.palette.highlightedText().color()
        painter.setFont(bold)
        painter.setPen(on_pick if chosen else QColor(word_ink("success_ink")) if here
                       else option.palette.text().color())
        fm = QFontMetrics(bold)
        painter.drawText(r.left(), r.top(), r.width(), fm.height(),
                         int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter),
                         fm.elidedText(first, Qt.TextElideMode.ElideRight, r.width()))
        if second:
            painter.setFont(plain)
            painter.setPen(on_pick if chosen else QColor(PALETTE["ink_soft"]))
            painter.drawText(r.adjusted(0, fm.height() + 2, 0, 0),
                             int(Qt.AlignmentFlag.AlignLeft | Qt.TextFlag.TextWordWrap), second)
        painter.restore()


def refresh(dlg: Any) -> None:
    """Fill the list again (the old way, as before, when not installed)."""
    try:
        dlg._populate_model_list()
    except Exception as e:
        print(f"[local models] list: {e}")


def populate(dlg: Any) -> bool:
    """Fill the model list (called first in the dialog's own fill); False
    when the page was not installed, so the old fill runs."""
    if not hasattr(dlg, "show_all_models"):
        return False
    lst = dlg.model_list
    chosen = getattr(lst.currentItem(), "data", lambda _r: None)(Qt.ItemDataRole.UserRole)
    chosen_id = getattr(chosen, "model_id", None)
    dlg.models_on_disk = downloaded_text_models()              # read once for the list and combo
    model_limits._fitted.clear()                         # a download changes what fits
    lst.blockSignals(True)
    lst.clear()
    again = -1
    for i, (model, here) in enumerate(rows(dlg.show_all_models.isChecked(), dlg,
                                           dlg.models_on_disk)):
        text, tip = row_words(model, here)
        item = QListWidgetItem(text)
        item.setData(Qt.ItemDataRole.UserRole, model)
        item.setToolTip(tip)
        if here:
            from src.ui.ui_kit import PALETTE
            item.setForeground(QColor(word_ink("success_ink")))
        lst.addItem(item)
        if model.model_id == chosen_id:
            again = i
    lst.blockSignals(False)
    if again >= 0:
        lst.setCurrentRow(again)
    else:
        selected(dlg, -1)
    trim_combo(dlg)
    return True


def _model_at(dlg: Any, row: int) -> Any:
    item = dlg.model_list.item(row) if row >= 0 else None
    return item.data(Qt.ItemDataRole.UserRole) if item is not None else None


def _set_spins(dlg: Any, lim: Dict[str, Any]) -> None:
    dlg.limits_filling = True
    try:
        dlg.limit_context.setValue(int(lim.get("context") or 0))
        dlg.limit_input.setValue(int(lim.get("input") or 0))
        dlg.limit_output.setValue(int(lim.get("output") or 0))
    finally:
        dlg.limits_filling = False


def selected(dlg: Any, row: int) -> bool:
    """Show the chosen model (called first in the dialog's own handler);
    False when the page was not installed."""
    if not hasattr(dlg, "limits_box"):
        return False
    model = _model_at(dlg, row)
    dlg.limits_for = getattr(model, "model_id", "")
    if model is None:
        dlg.model_details_label.setText("Choose a model to see what it is good for.")
        dlg.download_btn.setEnabled(False)
        dlg.remove_model_btn.setEnabled(False)
        dlg.limits_box.setEnabled(False)
        dlg.limit_note.setText("")
        return True
    info = model_limits.about(model.model_id, model)
    server = isinstance(model, ServerModel)
    lines = [f"<b>{_esc(model.display_name)}</b>"]
    if info.what:
        lines.append(_esc(info.what))
    if info.uses:
        lines.append(f"<b>Good for:</b> {_esc(info.uses)}")
    if server:
        lines.append(f"<b>Server:</b> {_esc(model.model)} at {_esc(model.url)}. Choose it for "
                     "a task in Task Routing.")
    else:
        bits = [f"<b>Id:</b> {_esc(model.model_id)}"]
        if model.size_gb:
            bits.append(f"<b>Size:</b> about {model.size_gb:g} GB")
        if getattr(model, "ram_required", "") and model.ram_required != "Unknown":
            bits.append(f"<b>Memory:</b> {_esc(model.ram_required)}")
        lines.append(" · ".join(bits))
    dlg.model_details_label.setText("<br>".join(lines))
    dlg.download_btn.setEnabled(not server)
    dlg.remove_model_btn.setEnabled(_is_own(model))
    dlg.limits_box.setEnabled(True)
    size = 0.0 if server else float(getattr(model, "size_gb", 0) or 0)
    dlg.limit_sizes[model.model_id] = size
    show_tier(dlg, model.model_id)                          # A.4
    show_tuned(dlg, model)                                  # T.5
    pending = dlg.limit_edits.get(model.model_id)
    _set_spins(dlg, pending or model_limits.limits(model.model_id, size))
    _note(dlg, model.model_id)
    return True


def _esc(text: str) -> str:
    import html
    return html.escape(str(text or ""))


def _size(dlg: Any, key: str) -> float:
    return (getattr(dlg, "limit_sizes", None) or {}).get(key, 0.0)


def _note(dlg: Any, key: str) -> None:
    window = model_limits.window_of(key)
    server = model_limits.is_server_key(key)
    size = _size(dlg, key)
    bits = []
    if window:
        bits.append(f"This model can take up to {model_limits.words(window)} tokens.")
    if server:
        bits.append("A server's model: its memory is the server's, so nothing is fitted "
                    "here; set the figures the server allows.")
        if not dlg.limit_context.value():
            bits.append("Context window 0: the app uses what the server reports.")
    else:
        room = model_limits.fits(key, size)
        ram = model_limits.ram_bytes()
        if room is not None and ram:
            bits.append(f"Fitted to this computer ({ram / model_limits.GB:.0f} GB of memory): "
                        f"about {room:,} tokens fit beside the model.")
    lim = model_limits.limits(key, size)
    if not server and not lim.get("set") and key not in dlg.limit_edits:
        bits.append("These are the app's starting figures.")
    c, i, o = (dlg.limit_context.value(), dlg.limit_input.value(), dlg.limit_output.value())
    if c and o and o >= c:
        bits.append("Max output tokens must be less than the context window: it will not "
                    "be saved.")
    elif c and i and i > c:
        bits.append("Max input tokens is more than the context window: the window wins.")
    if window and c > window:
        bits.append("The context window is more than the model can take.")
    warn = "" if server else model_limits.memory_warning(key, c, size)
    dlg.limit_warning.setText(warn)
    dlg.limit_warning.setVisible(bool(warn))
    dlg.limit_note.setText(" ".join(bits))


def _edited(dlg: Any) -> None:
    if getattr(dlg, "limits_filling", False):
        return
    key = getattr(dlg, "limits_for", "")
    if not key:
        return
    dlg.limit_edits[key] = {"context": dlg.limit_context.value(),
                             "input": dlg.limit_input.value(),
                             "output": dlg.limit_output.value()}
    _note(dlg, key)


def _reset(dlg: Any) -> None:
    key = getattr(dlg, "limits_for", "")
    if not key:
        return
    start = model_limits.starting(key, _size(dlg, key))
    _set_spins(dlg, start)
    dlg.limit_edits[key] = dict(start, reset=True)
    _note(dlg, key)


def _same(a: Any, b: Any) -> bool:
    return int(a or 0) == int(b or 0)


def save(dlg: Any) -> List[str]:
    """Keep the limits changed on the page (the dialog's Save). Returns the
    models whose figures were written."""
    written: List[str] = []
    for key, tier in (getattr(dlg, "tier_edits", None) or {}).items():   # A.4
        if model_limits.set_tier(key, tier):
            written.append(key)
    dlg.tier_edits = {}
    row = getattr(dlg, "tuned_row", None)                    # T.5: only when changed
    if row is not None:
        written += [k for k in row.save() if k not in written]
    for key, lim in (getattr(dlg, "limit_edits", None) or {}).items():
        c, i, o = lim.get("context", 0), lim.get("input", 0), lim.get("output", 0)
        if c and o and o >= c:
            continue                                      # said on the page; not kept
        mine = model_limits.saved(key)
        start = model_limits.starting(key, _size(dlg, key))
        if lim.get("reset") or model_limits.same_as_starting(key, c, i, o, _size(dlg, key)):
            if any(mine.get(f) for f in model_limits.FIELDS):
                model_limits.save(key, 0, 0, 0)            # back to the starting figures
                written.append(key)
            continue
        # Only what differs from the starting figures is kept, so a figure
        # left alone keeps following this computer (a model on it).
        keep = {f: (0 if (v == start[f] and not model_limits.is_server_key(key)) else v)
                for f, v in (("context", c), ("input", i), ("output", o))}
        if all(_same(mine.get(f, 0), keep[f]) for f in keep):
            continue
        model_limits.save(key, keep["context"], keep["input"], keep["output"])
        written.append(key)
    dlg.limit_edits = {}
    return written


def room_to_download(dlg: Any) -> bool:
    """Before Download: when the disk may be too full, or the model may not
    fit in this computer's memory, say so and ask; True to carry on."""
    model = _model_at(dlg, dlg.model_list.currentRow()) if hasattr(dlg, "model_list") else None
    if model is None or isinstance(model, ServerModel):
        return True
    size = float(getattr(model, "size_gb", 0) or 0)
    words = [w for w in (model_limits.disk_warning(model.model_id, size),
                         model_limits.memory_warning(model.model_id, model_limits.LEAST_CONTEXT,
                                                     size)) if w]
    if not words:
        return True
    return ask(dlg, " ".join(words) + "\n\nDownload it anyway?", "Download the model")


# ── Add and Remove ───────────────────────────────────────────────────

def _is_own(model: Any) -> bool:
    if isinstance(model, ServerModel):
        return True
    try:
        from src.ui.model_picker_widget import load_custom_models
        return model.model_id in {m.model_id for m in load_custom_models()}
    except Exception:
        return False


def add(dlg: Any, box: Optional[AddModelDialog] = None) -> Dict[str, Any]:
    """Add a model…; a Hugging Face model is then downloaded (asks first)."""
    box = box or AddModelDialog(dlg)
    if not box.result_entry and box.exec() != QDialog.DialogCode.Accepted:
        return {}
    got = box.result_entry
    if not got:
        return {}
    refresh(dlg)
    for r in range(dlg.model_list.count()):
        if getattr(_model_at(dlg, r), "model_id", None) == got.get("key"):
            dlg.model_list.setCurrentRow(r)
            break
    if got.get("kind") == "hf" and not getattr(dlg, "no_download", False):
        dlg._download_selected_model()
    return got


def ask(dlg: Any, words: str, title: str = "Remove the model") -> bool:
    from PyQt6.QtWidgets import QApplication
    if QApplication.instance() is None:
        return False
    box = QMessageBox(QMessageBox.Icon.Question, title, words,
                      QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel, dlg)
    box.setDefaultButton(QMessageBox.StandardButton.Cancel)
    return box.exec() == QMessageBox.StandardButton.Yes


def remove(dlg: Any) -> bool:
    """Take a model the writer added off the list, after asking. Its files
    on disk and its limits stay (adding it again finds them)."""
    model = _model_at(dlg, dlg.model_list.currentRow())
    if model is None or not _is_own(model):
        return False
    where = "This takes it off the lists; nothing is deleted from disk." \
        if not isinstance(model, ServerModel) else \
        "This takes it off the lists; the server is not changed."
    if not ask(dlg, f"Remove “{model.display_name}”? {where}"):
        return False
    if isinstance(model, ServerModel):
        from src.data import model_sources
        model_sources.remove_server(model.url, model.model)
    else:
        from src.ui.model_picker_widget import delete_custom_model
        delete_custom_model(model.model_id)
    refresh(dlg)
    return True


# ── The writer's tier for a model (A.4) ──────────────────────────────

def tier_box() -> Any:
    """Automatic, then the four tiers a writer may set."""
    from PyQt6.QtWidgets import QComboBox
    from src.ai import model_tier
    box = QComboBox()
    box.addItem("Automatic", model_tier.AUTOMATIC)
    for t in model_tier.CHOOSABLE:
        box.addItem(model_tier.WORDS[t], t)
    box.setToolTip("Tier: how much the app asks of this model (Small, Mid, Large, Frontier). "
                   "Automatic works it out from where the model runs and its size.")
    return box


def show_tier(dlg: Any, key: str) -> None:
    """The tier list shows the choice kept (or pending) for ``key``."""
    box = getattr(dlg, "limit_tier", None)
    if box is None:
        return
    from src.ai import model_tier
    pending = (getattr(dlg, "tier_edits", None) or {}).get(key)
    want = pending if pending is not None else model_tier.chosen(key)
    box.blockSignals(True)
    i = box.findData(want)
    box.setCurrentIndex(i if i >= 0 else 0)
    box.blockSignals(False)


def show_tuned(dlg: Any, model: Any) -> None:
    """T.5: the chosen model's "Settings while it writes" row (a server's
    model by its name on the box, one on this computer by its id)."""
    row = getattr(dlg, "tuned_row", None)
    if row is None:
        return
    if isinstance(model, ServerModel):
        row.show_model("box", model.model, model.model_id)
    else:
        row.show_model("mlx", model.model_id, model.model_id)


def _tier_edited(dlg: Any) -> None:
    key = getattr(dlg, "limits_for", "")
    if key:
        dlg.tier_edits[key] = dlg.limit_tier.currentData() or ""


# ── The Active Local Model list ──────────────────────────────────────

def trim_combo(dlg: Any) -> None:
    """The active model's list holds the page's short list (or every model
    when Show every model is ticked) and always the model chosen now."""
    combo = getattr(dlg, "local_model_combo", None)
    if combo is None or not hasattr(dlg, "show_all_models"):
        return
    from PyQt6.QtWidgets import QComboBox
    combo.setSizeAdjustPolicy(              # long names no longer widen the page (150%)
        QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
    combo.setMinimumContentsLength(18)
    current = combo.currentData() or combo.currentText()
    models = [m for m, _here in rows(dlg.show_all_models.isChecked(), dlg,
                                     getattr(dlg, "models_on_disk", None))
              if not isinstance(m, ServerModel)]
    combo.blockSignals(True)
    combo.clear()
    for m in models:
        combo.addItem(f"{m.display_name} ({m.model_id})", m.model_id)
    i = combo.findData(current)
    if i >= 0:
        combo.setCurrentIndex(i)
    elif current:
        combo.setEditText(current)
    combo.blockSignals(False)
