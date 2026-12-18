"""The Local Models Hub's Add, Download and Servers (piece L.8).

* **Add**: the box beside it takes a HuggingFace id or link (pinned, as
  Pin did) or a server's address (the A server… box opens, without its
  Also use for ticks, and the server is saved by name).
* **Download** / **Stop**: the selected built-in or pinned model is
  downloaded in its own process, with a bar of what is on disk out of the
  model's size; Stop ends it (it carries on next time); the disk's room
  is checked first. The **On disk** column says Yes, Part or No.
* **Servers**: the saved servers, with Add a server… and Remove (asks
  first). Write's Settings lists them in every task's list.

``install(hub, left_layout)`` builds it (one call line in
``ModelHubWindow._build_ui``); ``mark_on_disk(hub)`` fills the column (one
call line in ``_refresh_registry``).
"""

from __future__ import annotations

import threading
from typing import Any, Optional, Tuple

from PyQt6.QtCore import QObject, QEvent, QProcess, QTimer
from PyQt6.QtWidgets import (
    QDialog, QGroupBox, QHBoxLayout, QInputDialog, QLabel, QListWidget, QListWidgetItem,
    QMessageBox, QProgressBar, QPushButton, QVBoxLayout,
)

from src.data import model_sources

ON_DISK_WORDS = {"yes": "Yes", "part": "Part", "no": "No"}
PLACEHOLDER = ("HuggingFace id or link (e.g. mistralai/Mistral-7B-Instruct-v0.3), "
               "or a server's address (http://…)")


def install(hub: Any, left_layout: Any) -> None:
    """Add, Download and Servers on the Hub."""
    hub.pin_input.setPlaceholderText(PLACEHOLDER)
    hub.pin_btn.setText("➕ Add")
    hub.pin_btn.setToolTip("Add: a HuggingFace id or link is pinned to the list (what Pin "
                           "did); a server's address opens the server box and saves it.")
    try:
        hub.pin_btn.clicked.disconnect()
    except TypeError:
        pass
    hub.pin_btn.clicked.connect(lambda: add(hub))
    hub.pin_input.returnPressed.connect(lambda: add(hub))

    cols = [hub.registry_tree.headerItem().text(i)
            for i in range(hub.registry_tree.columnCount())]
    hub.COL_ON_DISK = len(cols)
    hub.registry_tree.setHeaderLabels(cols + ["On disk"])

    actions = _row_holding(left_layout, hub.unload_btn)
    hub.download_btn = QPushButton("⬇ Download")
    hub.download_btn.setToolTip("Download: fetch the selected model from HuggingFace now, "
                                "instead of when it is first loaded.")
    hub.download_btn.clicked.connect(lambda: start_download(hub))
    hub.stop_btn = QPushButton("⏹ Stop")
    hub.stop_btn.setToolTip("Stop the download. What has come is kept, and it carries on "
                            "from there next time.")
    hub.stop_btn.clicked.connect(lambda: stop_download(hub))
    hub.stop_btn.setVisible(False)
    if actions is not None:                       # beside Load and Unload
        at = actions.indexOf(hub.unload_btn) + 1
        actions.insertWidget(at, hub.download_btn)
        actions.insertWidget(at + 1, hub.stop_btn)
    else:
        row = QHBoxLayout()
        row.addWidget(hub.download_btn)
        row.addWidget(hub.stop_btn)
        row.addStretch(1)
        left_layout.addLayout(row)
    hub.download_bar = QProgressBar()              # its own line, only while downloading
    hub.download_bar.setRange(0, 1000)
    hub.download_bar.setVisible(False)
    left_layout.addWidget(hub.download_bar)
    hub._download = None                       # the running download, or None

    box = QGroupBox("Servers")
    lay = QVBoxLayout(box)
    hub.server_list = QListWidget()
    hub.server_list.setMaximumHeight(64)            # the models' list keeps the room
    hub.server_list.setToolTip("Servers saved here are in every task's list in Write's "
                               "Settings ▸ Task Routing.")
    lay.addWidget(hub.server_list)
    buttons = QHBoxLayout()
    hub.add_server_btn = QPushButton("Add a server…")
    hub.add_server_btn.clicked.connect(lambda: add_server(hub))
    buttons.addWidget(hub.add_server_btn)
    buttons.addStretch()
    hub.remove_server_btn = QPushButton("Remove")
    hub.remove_server_btn.setToolTip("Remove the selected server from this list (asks first). "
                                     "A task already set to it keeps it.")
    hub.remove_server_btn.clicked.connect(lambda: remove_server(hub))
    buttons.addWidget(hub.remove_server_btn)
    lay.addLayout(buttons)
    from PyQt6.QtWidgets import QSizePolicy
    box.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Maximum)
    left_layout.addWidget(box)
    hub.installEventFilter(_StopOnClose(hub))
    refresh_servers(hub)


# ── Add ──────────────────────────────────────────────────────────────────

def add(hub: Any) -> None:
    text = hub.pin_input.text()
    try:
        kind, value = model_sources.read_address(text)
    except ValueError as e:
        hub._set_status(str(e))
        return
    if kind == "server":
        if add_server(hub, value):
            hub.pin_input.clear()
        return
    from src.ui import embedding_hub                      # X.7b: an embedding model's own list
    embedding_hub.add(hub, value, lambda: pin(hub, value))


def pin(hub: Any, value: str) -> None:
    """Pin a HuggingFace id to the list (as Pin did)."""
    from src.data.model_registry import register_pretrained_id
    try:
        register_pretrained_id(value)
    except (ValueError, OSError) as e:
        hub._set_status(f"Not added: {e}")
        return
    hub.pin_input.clear()
    hub._refresh_registry()
    hub._populate_family_filter()
    hub._set_status(f"Added {value}. Select it and click Download, or it downloads when "
                    "first loaded.")


def ask_server(hub: Any, url: str = "") -> Optional[Tuple[str, str, str]]:
    """The A server… box (address, model, key, Test), then a name.
    ``(name, url, model)``, or None when cancelled."""
    from src.config.creativeos_config import format_task_model_spec, parse_task_model_spec
    from src.ui.task_server_dialog import TaskServerDialog
    spec = format_task_model_spec("server", url=url, model="") if url else ""
    dlg = TaskServerDialog("", spec, hub)
    dlg.setWindowTitle("Add a server")
    for w in [getattr(dlg, "_also_head", None), getattr(dlg, "every", None)] + \
            list(getattr(dlg, "ticks", {}).values()):
        if w is not None:
            w.hide()                                  # Also use for: that is Settings' job
    if dlg.exec() != QDialog.DialogCode.Accepted:
        return None
    parsed = parse_task_model_spec(dlg.spec())
    if parsed.get("kind") != "server" or not parsed.get("url"):
        return None
    model = parsed.get("model", "")
    from src.ui.task_server_dialog import host_of
    suggested = f"{model} on {host_of(parsed['url'])}" if model else host_of(parsed["url"])
    name, ok = QInputDialog.getText(hub, "Name this server",
                                    "A name for it in the lists:", text=suggested)
    if not ok:
        return None
    return name.strip() or suggested, parsed["url"], model


def add_server(hub: Any, url: str = "") -> bool:
    got = ask_server(hub, url)
    if not got:
        return False
    name, address, model = got
    try:
        model_sources.save_server(name, address, model)
    except (ValueError, OSError) as e:
        hub._set_status(f"Not saved: {e}")
        return False
    refresh_servers(hub)
    hub._set_status(f"Saved {name}. Choose it for any task in Write's Settings ▸ "
                    "Task Routing.")
    return True


def refresh_servers(hub: Any) -> None:
    hub.server_list.clear()
    for server in model_sources.list_servers():
        item = QListWidgetItem(model_sources.server_label(server))
        item.setData(256, server)
        hub.server_list.addItem(item)
    hub.remove_server_btn.setEnabled(hub.server_list.count() > 0)


def confirm_remove(hub: Any, label: str) -> bool:
    from PyQt6.QtWidgets import QApplication
    if QApplication.instance() is None:
        return False
    return QMessageBox.question(
        hub, "Remove the server?",
        f"Remove {label} from this list? A task already set to it keeps it.",
    ) == QMessageBox.StandardButton.Yes


def remove_server(hub: Any) -> None:
    item = hub.server_list.currentItem()
    if item is None:
        hub._set_status("Select a server first.")
        return
    server, label = item.data(256), item.text()      # the item goes when the list is refilled
    if not confirm_remove(hub, label):
        return
    model_sources.remove_server(server["url"], server["model"])
    refresh_servers(hub)
    hub._set_status(f"Removed {label}.")


# ── On disk ──────────────────────────────────────────────────────────────

def _hf_id(entry: Any) -> str:
    if entry is None or getattr(entry, "kind", "") == "trained":
        return ""
    mid = getattr(entry, "base_model", "") or getattr(entry, "id", "")
    return mid if "/" in mid and not mid.startswith(("/", "~", ".")) else ""


def mark_on_disk(hub: Any) -> None:
    col = getattr(hub, "COL_ON_DISK", None)
    if col is None:
        return
    from src.ui import embedding_hub; embedding_hub.add_rows(hub)   # X.7b: Search by meaning's
    from PyQt6.QtCore import Qt
    for i in range(hub.registry_tree.topLevelItemCount()):
        item = hub.registry_tree.topLevelItem(i)
        entry = item.data(0, Qt.ItemDataRole.UserRole)
        mid = _hf_id(entry)
        item.setText(col, ON_DISK_WORDS[model_sources.on_disk(mid)] if mid else
                     ("Yes" if getattr(entry, "kind", "") == "trained" else ""))


# ── Download ─────────────────────────────────────────────────────────────

def _row_holding(layout: Any, widget: Any) -> Any:
    """The row inside ``layout`` that holds ``widget``, or None."""
    for i in range(layout.count()):
        inner = layout.itemAt(i).layout()
        if inner is not None and inner.indexOf(widget) >= 0:
            return inner
    return None


class _Download:
    def __init__(self, hf_id: str):
        self.hf_id = hf_id
        self.size = 0
        self.process: Optional[QProcess] = None
        self.timer: Optional[QTimer] = None
        self.stopped = False
        self.output = ""


def _busy(hub: Any, on: bool) -> None:
    hub.download_btn.setEnabled(not on)
    hub.stop_btn.setVisible(on)
    hub.download_bar.setVisible(on)


def start_download(hub: Any) -> None:
    if hub._download is not None:
        hub._set_status("A download is already running.")
        return
    entry = hub._selected_entry()
    mid = _hf_id(entry)
    if not mid:
        hub._set_status("Select a built-in or added HuggingFace model to download "
                        "(a trained model is already on this computer).")
        return
    if model_sources.on_disk(mid) == "yes":
        hub._set_status(f"{mid} is already downloaded.")
        return
    job = hub._download = _Download(mid)
    _busy(hub, True)
    hub.download_bar.setRange(0, 0)                 # busy until the size is known
    hub._set_status(f"Finding the size of {mid}…")
    box = {}
    threading.Thread(target=lambda: box.setdefault("size", model_sources.size_of(mid)),
                     daemon=True).start()
    wait = QTimer(hub)

    def check():
        if "size" not in box:
            return
        wait.stop()
        if hub._download is not job:                # stopped while the size was asked
            return
        job.size = int(box["size"] or 0)
        _sized(hub, job)
    wait.timeout.connect(check)
    wait.start(150)


def room_ok(hub: Any, need: int, free: int) -> bool:
    """True when there is room, or the writer says to go on anyway."""
    if need <= 0 or free <= 0 or need <= free:
        return True
    from PyQt6.QtWidgets import QApplication
    if QApplication.instance() is None:
        return False
    return QMessageBox.question(
        hub, "Not enough room?",
        f"The model needs {model_sources.size_words(need)}; the disk has "
        f"{model_sources.size_words(free)} free. Download anyway?",
    ) == QMessageBox.StandardButton.Yes


def _sized(hub: Any, job: _Download) -> None:
    have = model_sources.bytes_on_disk(job.hf_id)
    if not room_ok(hub, max(0, job.size - have), model_sources.free_bytes()):
        _finish(hub, job, "Not downloaded: not enough room on the disk.")
        return
    proc = job.process = QProcess(hub)
    proc.setWorkingDirectory(model_sources.project_root())
    proc.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
    proc.readyReadStandardOutput.connect(
        lambda: setattr(job, "output", job.output + bytes(proc.readAllStandardOutput())
                        .decode("utf-8", "replace")))
    proc.finished.connect(lambda code, _status: _ended(hub, job, code))
    cmd = model_sources.download_command(job.hf_id)
    hub.download_bar.setRange(0, 1000 if job.size else 0)
    hub._set_status(f"Downloading {job.hf_id} ({model_sources.size_words(job.size)})…")
    job.timer = QTimer(hub)
    job.timer.timeout.connect(lambda: _tick(hub, job))
    job.timer.start(500)
    proc.start(cmd[0], cmd[1:])


def _tick(hub: Any, job: _Download) -> None:
    if not job.size:
        return
    have = model_sources.bytes_on_disk(job.hf_id)
    hub.download_bar.setValue(min(1000, int(have * 1000 / job.size)))
    hub.download_bar.setFormat(f"{model_sources.size_words(have)} of "
                               f"{model_sources.size_words(job.size)}")


def _ended(hub: Any, job: _Download, code: int) -> None:
    if job.stopped:
        _finish(hub, job, f"Stopped {job.hf_id}. What came is kept; Download carries on "
                          "from there.")
    elif code == 0 and "done" in job.output:
        _finish(hub, job, f"Downloaded {job.hf_id}. Choose it for any task in Write's "
                          "Settings ▸ Task Routing.")
    else:
        why = next((ln[len("error:"):].strip() for ln in job.output.splitlines()
                    if ln.startswith("error:")), "") or f"it stopped (code {code})"
        _finish(hub, job, f"Not downloaded: {why}")


def _finish(hub: Any, job: _Download, words: str) -> None:
    if job.timer is not None:
        job.timer.stop()
    if hub._download is job:
        hub._download = None
    try:
        _busy(hub, False)
        hub.download_bar.setRange(0, 1000)
        hub._set_status(words)
        hub._refresh_registry()
    except RuntimeError:                         # the window has gone
        pass


def stop_download(hub: Any) -> None:
    job = hub._download
    if job is None:
        return
    job.stopped = True
    if job.process is not None and job.process.state() != QProcess.ProcessState.NotRunning:
        job.process.kill()                       # _ended follows
        job.process.waitForFinished(3000)
    else:
        _finish(hub, job, f"Stopped {job.hf_id}.")


class _StopOnClose(QObject):
    """Closing the Hub stops its download (what came is kept)."""

    def eventFilter(self, obj, event) -> bool:                # noqa: N802 (Qt)
        if event.type() == QEvent.Type.Close and getattr(obj, "_download", None) is not None:
            stop_download(obj)
        return False
