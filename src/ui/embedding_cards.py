"""Settings ▸ Models: a card for each embedding model (piece X.7b).

An embedding model is what **Search by meaning** uses (``meaning``,
``embedding_models``). It cannot write, so its card never offers **Use as
main model**, and it is never a row of the writing models' list (that list
drives the limits, the Active Local Model and every task's list).

* :func:`entries`: the cards, after the writing models' cards: those on
  this computer (found by their files), then those the writer added, then
  the one chosen if it is neither; when none is on this computer, one card
  offers :data:`embedding_models.FIRST` to download.
* The line under the name starts **Search by meaning**; the chip says the
  state (*In use*, *On this computer*, *Not downloaded*, *Cannot be used
  yet*); the one button
  (:func:`button_for`) is **Download**, **Use for search**, or none.
* **Use for search** and **Stop using it** set the Task Routing row
  (``meaning_row.choose``), saved by the window's Save.
* :func:`download` fetches only the files the app reads, with the page's
  bar; it asks first, as a writing model's download does.

Call lines only in ``model_pages``.
"""

from __future__ import annotations

import html
from typing import Any, Dict, List, Optional

from PyQt6.QtCore import QThread, Qt
from PyQt6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

KIND = "embedding"
USE = "Use for search"
STOP = "Stop using it"
DOWNLOAD = "Download"
MARK = "≈"
KIND_WORDS = "Search by meaning"
STATES = {"in_use": ("In use", "primary"), "here": ("On this computer", "success-text"),
          "later": ("Not downloaded", "text-soft"),
          "cannot": ("Cannot be used yet", "warning-text")}


def _em():
    from src.ai.retrieval import embedding_models
    return embedding_models


def _dlg(controls: Any) -> Any:
    return getattr(controls, "dlg", None)


def chosen(controls: Any) -> str:
    """The model chosen for Search by meaning now (the row's choice, before
    Save), as an id; "" for Off or a server's model."""
    from src.ui import meaning_row
    value = meaning_row.current(_dlg(controls))
    if value is None:
        try:
            from src.ai.retrieval import meaning
            from src.config.creativeos_config import get_creativeos_config
            value = str(get_creativeos_config().get(meaning.SETTING, "") or "")
        except Exception:
            value = ""
    value = (value or "").strip()
    return value[3:] if value.startswith("hf:") else ""


def _state(model_id: str, here: bool, in_use: bool) -> str:
    if in_use and here:
        return "in_use"
    if not here:
        return "later"
    return "here" if _em().can_run(model_id)[0] else "cannot"


def entries(controls: Any) -> List[Dict[str, Any]]:
    """The embedding models' cards."""
    em = _em()
    try:
        here = list(em.on_this_computer())
        mine = em.own_ids()
    except Exception as e:
        print(f"[embedding cards] not listed: {e}")
        return []
    now = chosen(controls)
    ids = here + [m for m in mine if m not in here]
    if now and now not in ids:
        ids.append(now)
    if not here and em.FIRST not in ids:
        ids.append(em.FIRST)                    # offered, as Gemma 4 and Cydonia are
    out = []
    for mid in ids:
        on = mid in here
        state = _state(mid, on, mid == now)
        mb = em.size_mb(mid)
        what = em.what_of(mid)
        size = f"about {mb} MB" if mb else ""
        chips = [STATES[state]]               # the kind leads the line: the card fits at 150%
        own = mid in mine
        if own:
            chips.append(("Added", "text-soft"))
        out.append({"kind": KIND, "id": f"{KIND}:{mid}", "model_id": mid,
                    "name": em.name_of(mid), "tip": mid, "chips": chips,
                    "line": " · ".join(b for b in (KIND_WORDS, what, size) if b),
                    "here": on, "state": state, "own": own, "main": False})
    return out


def button_for(entry: Dict[str, Any]) -> str:
    return {"later": DOWNLOAD, "here": USE}.get(entry.get("state", ""), "")


def tip(words: str, entry: Dict[str, Any]) -> str:
    if words == USE:
        return (f"Use for Search by meaning: {entry['name']} finds what a model is given by "
                "what it means. Saved when you save Settings.")
    if words == DOWNLOAD:
        return (f"Download {entry['name']}: only the files the app reads. Asks first.")
    return f"{words}: {entry['name']}."


def can_remove(entry: Dict[str, Any]) -> bool:
    return bool(entry.get("own"))


# ── The opened card ─────────────────────────────────────────────────────

class Details(QWidget):
    """What an embedding model is, under its card; Stop using it."""

    def __init__(self, page: Any, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setObjectName("embeddingDetails")
        self.page = page
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(6)
        self.words = QLabel("")
        self.words.setWordWrap(True)
        self.words.setTextFormat(Qt.TextFormat.RichText)
        try:
            from src.ui import fonts
            from src.ui.styles import T
            fonts.give(self.words, "body", f"color: {T['text']}; background: transparent;")
        except Exception:
            pass
        lay.addWidget(self.words)
        row = QHBoxLayout()
        self.stop_btn = QPushButton(STOP)
        self.stop_btn.setToolTip("Stop using it: Search by meaning goes back to Off, and the "
                                 "numbers kept for this model are deleted when you save.")
        self.stop_btn.clicked.connect(lambda: stop(page))
        row.addWidget(self.stop_btn)
        row.addStretch(1)
        lay.addLayout(row)
        self.setVisible(False)

    def show_entry(self, entry: Optional[Dict[str, Any]]) -> None:
        if entry is None or entry.get("kind") != KIND:
            self.setVisible(False)
            return
        self.words.setText(describe(entry))
        self.stop_btn.setVisible(entry.get("state") == "in_use")
        self.setVisible(True)


def describe(entry: Dict[str, Any]) -> str:
    em = _em()
    from src.ai.retrieval import meaning
    mid = entry["model_id"]
    esc = html.escape
    lines = [f"<b>{esc(entry['name'])}</b>", esc(em.WHAT)]
    bits = [f"<b>Id:</b> {esc(mid)}"]
    mb = em.size_mb(mid)
    if mb:
        bits.append(f"<b>Size:</b> about {mb} MB")
    lines.append(" · ".join(bits))
    lines.append(esc(em.READS))
    lines.append(esc(meaning.measured_line(f"hf:{mid}")))
    if entry.get("state") == "cannot":
        lines.append(f"<b>Cannot be used yet:</b> {esc(em.can_run(mid)[1])}")
    elif entry.get("state") == "later":
        lines.append("Not on this computer yet: Download fetches only the files the app reads.")
    return "<br>".join(lines)


# ── Doing ───────────────────────────────────────────────────────────────

def use(page: Any, entry: Dict[str, Any]) -> bool:
    """Use for search: the Task Routing row shows it; kept on Save."""
    from src.ui import meaning_row
    if entry.get("state") != "here":
        return False
    done = meaning_row.choose(_dlg(page.c), f"hf:{entry['model_id']}")
    if not done:
        print("[embedding cards] this window has no Search by meaning row")
    page.refresh()
    return done


def stop(page: Any) -> bool:
    """Stop using it: the row back to Off; on Save its vectors go."""
    from src.ui import meaning_row
    done = meaning_row.choose(_dlg(page.c), "")
    page.refresh()
    return done


def remove(page: Any, entry: Dict[str, Any]) -> bool:
    """Take one the writer added off the list, after asking; its files stay."""
    from src.ui import local_models_page as lmp
    from src.ui.model_pages import _parent
    if not can_remove(entry):
        return False
    if not lmp.ask(_parent(page.c), f"Remove “{entry['name']}”? This takes it off the "
                   "list; nothing is deleted from disk."):
        return False
    try:
        _em().remove_own(entry["model_id"])
    except OSError as e:
        print(f"[embedding cards] not removed: {e}")
        return False
    page.chosen = None
    page.refresh()
    return True


class Fetch(QThread):
    """A download of an embedding model's files only (the patterns are
    asked of Hugging Face here, off the screen's thread)."""

    def __init__(self, model_id: str, token: Optional[str] = None):
        super().__init__()
        from src.ui.model_picker_widget import ModelDownloadWorker
        self.model_id = model_id
        self.worker = ModelDownloadWorker(model_id, False, token)
        self.progress = self.worker.progress
        self.finished_ok = self.worker.finished

    def run(self):                                   # noqa: D401 (Qt)
        em = _em()
        self.worker.patterns = em.patterns_for(self.model_id) or em.files_for(self.model_id)
        self.worker.run()

    def cancel(self) -> None:
        self.worker.cancel()


#: What runs a download (the tests give a stand-in).
WORKER = Fetch


def _token(page: Any) -> Optional[str]:
    try:
        edit = page.c.hf_parts()[0]
        return (edit.text() or "").strip() or None
    except Exception:
        return None


def download(page: Any, entry: Dict[str, Any], ask: bool = True) -> bool:
    """Download (asks first): only the files the app reads, with the
    page's bar. Nothing is chosen for you afterwards."""
    from src.data import model_sources
    from src.ui import local_models_page as lmp
    from src.ui.model_pages import _deleted, _parent
    if entry.get("here") or getattr(page, "_emb_fetch", None) is not None:
        return False
    mid = entry["model_id"]
    mb = _em().size_mb(mid)
    size = f"about {mb} MB" if mb else "a size not known until it starts"
    words = (f"Download {entry['name']}? It is {size}: only the files the app reads. It is "
             "kept in your Hugging Face cache. Search by meaning stays as it is until you "
             "choose it.")
    free = model_sources.free_bytes()
    if mb and free and mb * 1024 ** 2 > free:
        words = (f"The disk has {model_sources.size_words(free)} free. " + words)
    if ask and not lmp.ask(_parent(page.c), words, "Download the model"):
        return False
    h = page.host
    job = WORKER(mid, _token(page))
    page._emb_fetch = job
    h.download_progress.setVisible(True)
    h.download_progress.setRange(0, 0)
    h.download_status_label.setVisible(True)
    h.download_status_label.setText(f"Downloading {entry['name']}…")

    def progress(status: str, pct: int) -> None:
        if _deleted(h.download_status_label):
            return
        h.download_status_label.setText(status)
        if pct >= 0:
            h.download_progress.setRange(0, 100)
            h.download_progress.setValue(pct)

    def done(ok: bool, message: str) -> None:
        page._emb_fetch = None
        if _deleted(page.widget) or _deleted(h.download_progress):    # closed meanwhile
            return
        h.download_progress.setVisible(False)
        h.download_status_label.setVisible(bool(not ok))
        h.download_status_label.setText("" if ok else f"Not downloaded: {message}"[:300])
        from src.ui import meaning_row
        meaning_row.refill(_dlg(page.c))
        page.refresh()

    job.progress.connect(progress)
    job.finished_ok.connect(done)
    job.start()
    return True


def stop_download(page: Any) -> None:
    """No download left running when the window goes."""
    job = getattr(page, "_emb_fetch", None)
    if job is not None and job.isRunning():
        job.cancel()
        job.wait(2000)


def follow(page: Any) -> None:
    """The cards follow the Task Routing row (connected once, when the row
    is there)."""
    combo = getattr(_dlg(page.c), "_meaning_combo", None)
    if combo is None or getattr(page, "_emb_following", None) is combo:
        return
    from src.ui.model_pages import _deleted
    if _deleted(combo):
        return
    combo.currentIndexChanged.connect(lambda *_: page.soon())
    page._emb_following = combo
