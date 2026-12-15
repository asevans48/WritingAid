"""Settings ▸ Task Routing: the **Search by meaning** row (piece X.7).

One more row under "Task → model": *Off* (the start), an embedding model
already on this computer, or a model on the writer's own server. No
online provider is offered (the project's text would leave the writer's
machines). Nothing is fetched or loaded until the writer chooses.

The row is shown only when finding by meaning has passed its gate on the
test set (``meaning.GATE_PASSED``), when the writer has asked for it
(``meaning.SHOW_ROW``), or when a model is already chosen; otherwise
Settings is exactly as before. The setting (``model_for_meaning``) is
written only once the writer has chosen (an older app ignores it).
Leaving a model deletes the vectors kept for it.

Two call lines in ``settings_dialog``: ``add`` after the rows are built,
``save`` when Settings saves.
"""

from __future__ import annotations

from typing import Any, Dict, List, Tuple

LABEL = "Search by meaning"
OBJECT = "meaningCombo"
OFF_WORDS = "Off"
TIP = ("Search by meaning: what the app finds for a model is also compared by meaning, "
       "with an embedding model on this computer or on your own server, so a question "
       "that shares no word with its answer can still find it. Off until you choose. "
       "Nothing is fetched: a model must already be on this computer or your server. "
       "Your project's text is never sent online.")


def shown(cfg: Any) -> bool:
    from src.ai.retrieval import meaning
    try:
        chosen = str(cfg.get(meaning.SETTING, "") or "").strip()
    except Exception:
        chosen = ""
    return bool(meaning.GATE_PASSED or meaning.SHOW_ROW or chosen)


def _host(url: str) -> str:
    shown_ = url.split("://", 1)[-1].rstrip("/")
    return shown_[:-3] if shown_.endswith("/v1") else shown_


def choices() -> List[Tuple[str, str]]:
    """(words, setting value): Off, then the embedding models on this
    computer, then each model listed on the writer's saved servers."""
    from src.ai.retrieval import meaning
    out: List[Tuple[str, str]] = [(OFF_WORDS, "")]
    for model_id in meaning.local_models():
        out.append((f"On this computer: {model_id}", f"hf:{model_id}"))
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


def add(dialog: Any, form: Any, cfg: Any) -> Any:
    """The row, last in ``form``, when it is to be shown; else nothing.
    Returns its combo or None."""
    if not shown(cfg):
        dialog._meaning_combo = None
        return None
    from PyQt6.QtWidgets import QComboBox
    from src.ai.retrieval import meaning
    combo = QComboBox()
    combo.setObjectName(OBJECT)
    current = str(cfg.get(meaning.SETTING, "") or "").strip()
    items = choices()
    if current and current not in [v for _w, v in items]:
        items.append((f"Chosen before: {current}", current))     # kept, never dropped
    for words, value in items:
        combo.addItem(words, value)
    combo.setCurrentIndex(max(0, combo.findData(current)))
    combo.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
    combo.setMinimumContentsLength(18)             # a long server name never widens the page
    combo.setToolTip(TIP)
    form.addRow(LABEL + ":", combo)
    dialog._meaning_combo = combo
    dialog._meaning_was = current
    return combo


def save(dialog: Any, updates: Dict[str, Any], cfg: Any) -> None:
    """The row's choice into ``updates``: written only once chosen; a model
    left has its vectors deleted."""
    combo = getattr(dialog, "_meaning_combo", None)
    if combo is None:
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
