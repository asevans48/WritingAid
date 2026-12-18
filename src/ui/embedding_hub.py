"""The Local Models Hub: embedding models (piece X.7b).

An embedding model (what **Search by meaning** uses) is listed with the
others, its kind reading **Search by meaning**, with On disk, ⬇ Download
and ⏹ Stop as any model (``model_hub_sources``: the downloader fetches
only the files the app reads). It cannot write, so:

* **Load** and **Unload** are off for it ("An embedding model is loaded
  only while it is searching.");
* **Test** (the Run button) embeds three invented sentences off the
  screen's thread, the model waiting for the on-device lock, and says in
  words what came back (``embedding_models.try_model``). Never a chat test.
* **Delete** removes its files from this computer after asking; when it is
  the one chosen in Settings the question says so.
* **➕ Add** puts an id known as an embedding model in the writer's
  embedding list (:func:`add`); one that cannot be told is pinned as
  before, and is listed here once its files say what it is.

Call lines only in ``model_hub_window`` and ``model_hub_sources``.
"""

from __future__ import annotations

import shutil
import threading
from typing import Any, Callable, Dict, List, Optional

from PyQt6.QtCore import QTimer

KIND = "embedding"
KIND_WORDS = "🔎 Search by meaning"
NO_LOAD = "An embedding model is loaded only while it is searching."
TEST_TIP = ("Test: embed three invented sentences and say whether the two that mean the same "
            "came out nearer each other than the third.")


def _em():
    from src.ai.retrieval import embedding_models
    return embedding_models


def is_one(entry: Any) -> bool:
    return getattr(entry, "kind", "") == KIND


def _entry(model_id: str) -> Any:
    from src.data.model_registry import ModelEntry
    em = _em()
    return ModelEntry(id=model_id, kind=KIND, display_name=em.name_of(model_id),
                      base_model=model_id, tags=[KIND],
                      metadata={"description": em.what_of(model_id) or em.WHAT})


def _alive(w: Any) -> bool:
    try:
        from PyQt6 import sip
        return w is not None and not sip.isdeleted(w)
    except Exception:
        return w is not None


# ── The rows ─────────────────────────────────────────────────────────────

def add_rows(hub: Any) -> int:
    """The embedding models as rows of the Hub's list (after its own
    rows), when the filter shows every kind. Returns how many."""
    from PyQt6.QtCore import Qt
    from PyQt6.QtWidgets import QTreeWidgetItem
    tree = hub.registry_tree
    for i in reversed(range(tree.topLevelItemCount())):         # never twice
        if is_one(tree.topLevelItem(i).data(0, Qt.ItemDataRole.UserRole)):
            tree.takeTopLevelItem(i)
    kind_filter = getattr(hub, "kind_filter", None)
    family_filter = getattr(hub, "family_filter", None)
    if (kind_filter is not None and (kind_filter.currentData() or "")) or \
            (family_filter is not None and (family_filter.currentData() or "")):
        return 0
    try:
        ids = _em().listed()
    except Exception as e:
        print(f"[embedding hub] not listed: {e}")
        return 0
    want = getattr(hub, "_emb_last", "")
    cols = tree.columnCount()
    for mid in ids:
        e = _entry(mid)
        mb = _em().size_mb(mid)
        texts = [""] * cols
        texts[hub.COL_NAME] = e.display_name
        texts[hub.COL_KIND] = KIND_WORDS
        texts[hub.COL_SIZE] = f"{mb} MB" if mb else "—"
        item = QTreeWidgetItem(texts)
        item.setData(0, Qt.ItemDataRole.UserRole, e)
        item.setToolTip(hub.COL_NAME, mid)
        ok, why = _em().can_run(mid)
        item.setToolTip(hub.COL_KIND, "Search by meaning: it finds your notes and passages by "
                        "what they mean. It cannot write." + ("" if ok else f" {why}"))
        tree.addTopLevelItem(item)
        if want and want == mid:
            item.setSelected(True)
    return len(ids)


def selected(hub: Any) -> None:
    """Load, Unload and Run follow the row chosen."""
    entry = hub._selected_entry()
    emb = is_one(entry)
    if emb:
        hub._emb_last = entry.id
    for btn in (getattr(hub, "load_btn", None), getattr(hub, "unload_btn", None)):
        if btn is None:
            continue
        if not hasattr(btn, "_emb_tip"):
            btn._emb_tip = btn.toolTip()
        btn.setEnabled(not emb)
        btn.setToolTip(NO_LOAD if emb else btn._emb_tip)
    run = getattr(hub, "run_btn", None)
    if run is not None:
        if not hasattr(run, "_emb_tip"):
            run._emb_tip = run.toolTip()
        run.setToolTip(TEST_TIP if emb else run._emb_tip)
    if emb:
        hub.delete_btn.setToolTip("Delete its files from this computer (asks first).")


def refuse_load(hub: Any) -> bool:
    """True (and said) when the chosen row is an embedding model."""
    if is_one(hub._selected_entry()):
        hub._set_status(NO_LOAD)
        return True
    return False


# ── Add ──────────────────────────────────────────────────────────────────

def add(hub: Any, hf_id: str, otherwise: Callable[[], None]) -> bool:
    """➕ Add for a Hugging Face id. One known here as an embedding model
    (its files, KNOWN, the writer's list) goes in the embedding list at
    once; any other is pinned as before (``otherwise``), and Hugging Face is
    asked off the screen's thread: if it says embedding model, the pin
    becomes an entry in the embedding list. Returns True when it was taken
    as an embedding model at once."""
    em = _em()
    if em.known_kind(hf_id) == "embedding":
        _put(hub, hf_id)
        return True
    otherwise()
    box: Dict[str, str] = {}
    job = threading.Thread(target=lambda: box.setdefault("kind", em.about_kind(hf_id)),
                           daemon=True)
    hub._emb_lookup = job
    job.start()

    def landed() -> None:
        if job.is_alive():
            QTimer.singleShot(150, landed)
            return
        if not _alive(hub) or box.get("kind") != "embedding":
            return
        try:
            from src.data.model_registry import KIND_PRETRAINED_PINNED, delete_model
            delete_model(hf_id, kind=KIND_PRETRAINED_PINNED)
        except Exception as e:
            print(f"[embedding hub] {hf_id} left pinned: {e}")
        _put(hub, hf_id)
    QTimer.singleShot(150, landed)
    return False


def _put(hub: Any, hf_id: str) -> None:
    try:
        _em().add_own(hf_id)
    except (ValueError, OSError) as e:
        hub._set_status(f"Not added: {e}")
        return
    hub.pin_input.clear()
    hub._emb_last = hf_id
    hub._refresh_registry()
    hub._set_status(f"Added {hf_id} for Search by meaning. Select it and click Download; "
                    "then choose it in Settings ▸ Models (Use for search).")


# ── Test ─────────────────────────────────────────────────────────────────

#: What a Test embeds with (the tests give a stand-in).
EMBEDDER: Optional[Callable[[str], Any]] = None


def test(hub: Any) -> bool:
    """Run's Test for an embedding model; False when the row is not one."""
    entry = hub._selected_entry()
    if not is_one(entry):
        return False
    mid = entry.id
    from src.data import model_sources
    if EMBEDDER is None and model_sources.on_disk(mid) != "yes":
        hub._set_status(f"{mid} is not on this computer: Download it first.")
        return True
    ok, why = _em().can_run(mid)
    if not ok:
        hub._set_status(f"{entry.display_name} cannot be used yet. {why}")
        return True
    if getattr(hub, "_emb_test", None) is not None:
        hub._set_status("(test already running…)")
        return True
    hub.run_btn.setEnabled(False)
    hub.test_output.setPlainText("…")
    hub._set_status(f"Testing {entry.display_name}: embedding three invented sentences "
                    "(it waits for the on-device model if another is busy)…")
    box: Dict[str, Any] = {}

    def work() -> None:
        try:
            e = EMBEDDER(mid) if EMBEDDER is not None else None
            box["got"] = _em().try_model(mid, e)
        except Exception as err:                       # words for the writer
            box["error"] = str(err) or type(err).__name__
    job = hub._emb_test = threading.Thread(target=work, daemon=True)
    job.start()

    def landed() -> None:
        if job.is_alive():
            QTimer.singleShot(150, landed)
            return
        if not _alive(hub):
            return
        hub._emb_test = None
        hub.run_btn.setEnabled(True)
        if "error" in box:
            hub.test_output.setPlainText(f"Test failed: {box['error']}")
            hub._set_status(f"⚠ {box['error']}"[:300])
            return
        hub.test_output.setPlainText(report(box["got"]))
        hub._set_status("✓ Test complete.")
    QTimer.singleShot(150, landed)
    return True


def report(got: Dict[str, Any]) -> str:
    em = _em()
    lines = [got["words"], "", "The sentences (invented):"]
    lines += [f"  {i + 1}. {s}" for i, s in enumerate(em.SAMPLES)]
    lines += ["", f"Loading and the first text: {got['load_s']:.1f} s; "
                  f"each text after: {got['query_s'] * 1000:.0f} ms."]
    return "\n".join(lines)


def wait(hub: Any, timeout: float = 30) -> None:
    """For tests and closing: let a running Test end."""
    job = getattr(hub, "_emb_test", None)
    if job is not None:
        job.join(timeout)


# ── Delete ───────────────────────────────────────────────────────────────

def chosen_in_settings(model_id: str) -> bool:
    try:
        from src.ai.retrieval import meaning
        from src.config.creativeos_config import get_creativeos_config
        return str(get_creativeos_config().get(meaning.SETTING, "") or "") == f"hf:{model_id}"
    except Exception:
        return False


def question(entry: Any) -> str:
    from src.data import model_sources
    mid = entry.id
    have = model_sources.bytes_on_disk(mid)
    words = (f"Delete {entry.display_name}'s files from this computer"
             + (f" ({model_sources.size_words(have)})" if have else "") + "? It is also taken "
             "off this list. Download brings it back.")
    if chosen_in_settings(mid):
        words += ("\n\nIt is chosen for Search by meaning in Settings: until you choose "
                  "another, the search is by words alone.")
    return words


def ask(hub: Any, words: str) -> bool:
    from PyQt6.QtWidgets import QApplication, QMessageBox
    if QApplication.instance() is None:
        return False
    mb = QMessageBox(QMessageBox.Icon.Warning, "Delete the model", words,
                     QMessageBox.StandardButton.Cancel | QMessageBox.StandardButton.Yes, hub)
    mb.setDefaultButton(QMessageBox.StandardButton.Cancel)
    return mb.exec() == QMessageBox.StandardButton.Yes


def delete(hub: Any) -> bool:
    """Delete… for an embedding model; False when the row is not one."""
    entry = hub._selected_entry()
    if not is_one(entry):
        return False
    if not ask(hub, question(entry)):
        return True
    from src.data import model_sources
    mid = entry.id
    gone: List[str] = []
    folder = model_sources.cache_dir(mid)
    if folder.exists():
        try:
            shutil.rmtree(folder)
            gone.append("its files")
        except OSError as e:
            hub._set_status(f"⚠ Its files were not deleted: {e}")
            return True
    try:
        if _em().remove_own(mid):
            gone.append("the list")
        from src.data.model_registry import KIND_PRETRAINED_PINNED, delete_model
        delete_model(mid, kind=KIND_PRETRAINED_PINNED)     # pinned before X.7b, if it was
    except Exception as e:
        print(f"[embedding hub] {mid}: {e}")
    hub._emb_last = ""
    hub.registry_tree.clearSelection()
    hub.test_output.clear()
    hub._set_status(f"✓ Deleted {entry.display_name}" + (" from this computer." if gone else "."))
    hub._refresh_registry()
    return True
