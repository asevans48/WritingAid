"""Settings ▸ Task Routing: the **Search by meaning** row (pieces X.7, X.7b).

One more row under "Task → model": *Off* (the start), an embedding model
on this computer that the app's loader runs right
(``embedding_models.can_run``), or a model on the writer's own server. No
online provider is offered (the project's text would leave the writer's
machines). Nothing is fetched or loaded until the writer chooses.

Since X.7b (the writer, 15 Dec) the row is **always shown**, last in the
list, and still Off until chosen (rule 2). A quiet line under it says one
thing at a time: where to get a model when none is here, or what the
app's measure found for the one chosen.

The setting (``model_for_meaning``) is written only once the writer has
chosen (an older app ignores it). Leaving a model deletes the vectors
kept for it. Settings ▸ Models' **Use for search** and **Stop using it**
set this row's choice (``choose``), so both save through the window's
Save as before.

Two call lines in each Settings window: ``add`` after the rows are built,
``save`` when Settings saves.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

from src.ui.kind_words import kids

LABEL = "Search by meaning"
OBJECT = "meaningCombo"
LINE_OBJECT = "meaningLine"
OFF_WORDS = "Off"
TIP = ("Search by meaning: what the app finds for a model is also compared by meaning, "
       "with an embedding model on this computer or on your own server, so a question "
       "that shares no word with its answer can still find it. Off until you choose. "
       "Get an embedding model in Models (its card's Download, or Add a model…), or in "
       "the Local Models Hub. Your project's text is never sent online.")
NONE_HERE = "No embedding model is on this computer. <a href='models'>Get one in Models.</a>"


def shown(cfg: Any = None) -> bool:
    """Always (X.7b: the writer asked for the row, 15 Dec)."""
    return True


def _host(url: str) -> str:
    shown_ = url.split("://", 1)[-1].rstrip("/")
    return shown_[:-3] if shown_.endswith("/v1") else shown_


def choices() -> List[Tuple[str, str]]:
    """(words, setting value): Off, then the embedding models on this
    computer the app runs right, then each model listed on the writer's
    saved servers."""
    from src.ai.retrieval import embedding_models
    out: List[Tuple[str, str]] = [(OFF_WORDS, "")]
    try:
        for model_id in embedding_models.runnable_here():
            out.append((f"On this computer: {model_id}", f"hf:{model_id}"))
    except Exception as e:
        print(f"[meaning row] models on this computer not listed: {e}")
    try:
        from src.ai import server_profiles, task_server
        for url, prof in sorted(server_profiles._all().items()):
            if not isinstance(prof, dict) or prof.get("route", "completions") != "completions":
                continue
            for name in server_profiles.models_of(url):
                out.append((f"On your server: {name} on {_host(url)}",
                            task_server.spec_for(url, name)))
    except Exception as e:
        print(f"[meaning row] servers not listed: {e}")
    return out


def line_words(value: str, items: Optional[List[Tuple[str, str]]] = None) -> str:
    """The quiet line under the row for this choice ("" for none)."""
    from src.ai.retrieval import meaning
    value = (value or "").strip()
    if value:
        return meaning.measured_line(value)
    items = choices() if items is None else items
    if not any(v.startswith("hf:") for _w, v in items):
        return NONE_HERE
    return ""


def _fill(combo: Any, current: str) -> None:
    items = choices()
    if current and current not in [v for _w, v in items]:
        items.append((f"Chosen before: {current}", current))     # kept, never dropped
    combo.blockSignals(True)
    combo.clear()
    for words, value in items:
        combo.addItem(words, value)
    combo.setCurrentIndex(max(0, combo.findData(current)))
    combo.blockSignals(False)
    combo._meaning_items = items


def add(dialog: Any, form: Any, cfg: Any) -> Any:
    """The row, last in ``form``: the list and the quiet line under it.
    Returns its combo."""
    from PyQt6.QtWidgets import QComboBox, QLabel, QVBoxLayout, QWidget
    from src.ai.retrieval import meaning
    combo = QComboBox()
    combo.setObjectName(OBJECT)
    try:
        current = str(cfg.get(meaning.SETTING, "") or "").strip()
    except Exception:
        current = ""
    _fill(combo, current)
    combo.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
    combo.setMinimumContentsLength(18)             # a long server name never widens the page
    combo.setToolTip(TIP)
    holder = QWidget()
    lay = QVBoxLayout(holder)
    lay.setContentsMargins(0, 0, 0, 0)
    lay.setSpacing(2)
    lay.addWidget(combo)
    line = QLabel("")
    line.setObjectName(LINE_OBJECT)
    line.setWordWrap(True)
    line.setOpenExternalLinks(False)
    try:
        from src.ui import fonts
        from src.ui.styles import T
        fonts.give(line, "hint", f"color: {T['text-soft']}; background: transparent;")
    except Exception:
        pass
    line.linkActivated.connect(lambda _h: to_models(dialog))
    lay.addWidget(line)
    form.addRow(LABEL + ":", holder)
    dialog._meaning_combo = combo
    dialog._meaning_line = line
    dialog._meaning_was = current
    combo.currentIndexChanged.connect(lambda _i: _say(dialog))
    _say(dialog)
    return combo


def _say(dialog: Any) -> None:
    combo = getattr(dialog, "_meaning_combo", None)
    line = getattr(dialog, "_meaning_line", None)
    if combo is None or line is None or _gone(line):
        return
    words = line_words(str(combo.currentData() or ""), getattr(combo, "_meaning_items", None))
    line.setText(words)
    line.setVisible(bool(words))


def _gone(w: Any) -> bool:
    try:
        from PyQt6 import sip
        return w is None or sip.isdeleted(w)
    except Exception:
        return w is None


def current(dialog: Any) -> Optional[str]:
    """The row's choice now (None when there is no row)."""
    combo = getattr(dialog, "_meaning_combo", None)
    if combo is None or _gone(combo):
        return None
    return str(combo.currentData() or "").strip()


def choose(dialog: Any, value: str) -> bool:
    """Set the row's choice (Models' Use for search, Stop using it); saved
    with the window's Save. False when the window has no row."""
    combo = getattr(dialog, "_meaning_combo", None)
    if combo is None or _gone(combo):
        return False
    i = combo.findData(value)
    if i < 0:
        refill(dialog)
        i = combo.findData(value)
    if i < 0:
        combo.addItem(f"On this computer: {value[3:]}" if value.startswith("hf:") else value,
                      value)
        i = combo.count() - 1
    combo.setCurrentIndex(i)
    return True


def refill(dialog: Any) -> None:
    """List again what is on this computer (after a download), keeping the
    choice."""
    combo = getattr(dialog, "_meaning_combo", None)
    if combo is None or _gone(combo):
        return
    _fill(combo, str(combo.currentData() or "").strip())
    _say(dialog)


def to_models(dialog: Any) -> bool:
    """Open Settings ▸ Models (the quiet line's link)."""
    try:
        if hasattr(dialog, "_category_list"):
            from src.ui import settings_look
            row = settings_look.find_row(dialog, "Models")
            if row >= 0:
                dialog._category_list.setCurrentRow(row)
                return True
        from PyQt6.QtWidgets import QTabWidget
        for tabs in kids(dialog, QTabWidget):
            for i in range(tabs.count()):
                if tabs.tabText(i) == "Models":
                    tabs.setCurrentIndex(i)
                    return True
    except Exception as e:
        print(f"[meaning row] Models not opened: {e}")
    return False


def save(dialog: Any, updates: Dict[str, Any], cfg: Any) -> None:
    """The row's choice into ``updates``: written only once chosen; a model
    left has its vectors deleted."""
    combo = getattr(dialog, "_meaning_combo", None)
    if combo is None or _gone(combo):
        return
    from src.ai.retrieval import meaning
    value = str(combo.currentData() or "").strip()
    was = str(getattr(dialog, "_meaning_was", "") or "").strip()
    try:
        present = meaning.SETTING in (getattr(cfg, "settings", None) or cfg or {})
    except Exception:
        present = False
    if value or present:
        updates[meaning.SETTING] = value
    if was and value != was:
        try:
            meaning.forget(model=was)
        except Exception as e:
            print(f"[meaning row] vectors not deleted: {e}")
    dialog._meaning_was = value
