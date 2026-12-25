"""Settings ▸ Models: one page, one list of models, in both Settings
windows (piece N.18, 2 Dec), laid out as the mock ``settings_local_model``.

The writer: "condense cloud models and local models into one tab … follow
the … settings_local_models layout but renamed models"; "a list of models
(gemma 4, cydonia, and skyfall that allow downloads by default) that we
can add to or remove from, a huggingface key underneath … add an openAI
compatible model and online model like claude to the mix"; "please create
one list and allow local models to be downloaded."

Top to bottom:

1. **Your models**, with one line.
2. **Your computer's readiness** (``settings_look.readiness_card``).
3. **The list**: one card for every model. The main one first, then those
   on this computer, the OpenAI-compatible servers', the online ones
   (Claude, ChatGPT, Gemini, always offered), then the local ones not yet
   downloaded (the Gemma 4 family, Cydonia, Skyfall, and any added). A
   chip says each one's kind and state; the button at its right is the
   one that applies (**Download**, **Use as main model**, **Add its
   key…**, none on the main one). **Add a model…** above the list
   (Hugging Face, an OpenAI-compatible server, or online). A chosen card
   opens its settings under itself: a local or a server's model its
   description and limits (L.9), an online one its key and model, the
   model server its address, model and key; **Remove** where it applies.
4. **Hugging Face key**, under the list.
5. **More model settings**: the window's older model pages, whole.

The page reads and sets only through ``model_controls`` (one adapter per
window), so each window's Save keeps what it kept before.
"""

from __future__ import annotations

from typing import Any, Callable, Dict, List, Optional

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtWidgets import (
    QCheckBox, QComboBox, QDialog, QFormLayout, QFrame, QGroupBox, QHBoxLayout, QLabel,
    QLineEdit, QPushButton, QScrollArea, QVBoxLayout, QWidget,
)

from src.ui import fonts
from src.ui.model_controls import ONLINE, LauncherControls, WriteControls, _deleted
from src.ui.styles import T
from src.ui.kind_words import kids
from src.ui.seen import word_ink

MAIN = ("Main", "violet_ink")


# ── Small parts ──────────────────────────────────────────────────────────

def _label(text: str, role: str, colour: str, wrap: bool = False) -> QLabel:
    label = QLabel(text)
    label.setWordWrap(wrap)
    fonts.give(label, role, f"color: {word_ink(colour)}; background: transparent;")
    return label


def eyebrow(text: str) -> QLabel:
    label = _label(text, "eyebrow", "primary")
    label.setObjectName("pageEyebrow")
    return label


def panel(name: str) -> QFrame:
    frame = QFrame()
    frame.setObjectName(name)
    frame.setStyleSheet(f"QFrame#{name} {{ background: {T['panel']};"
                        f" border: 1px solid {T['border']}; border-radius: {T['radius-lg']}px; }}")
    return frame


class Fold(QWidget):
    """"▸ More model settings": the older settings, folded until opened."""

    def __init__(self, words: str, content: QWidget, parent=None):
        super().__init__(parent)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 8, 0, 0)
        lay.setSpacing(4)
        self.words = words
        self.button = QPushButton(f"▸ {words}")
        self.button.setCheckable(True)
        self.button.setFlat(True)
        self.button.setToolTip(f"{words}: every setting these pages had before, all kept.")
        self.button.setStyleSheet(f"QPushButton {{ text-align: left; color: {T['ink_soft']};"
                                  " border: none; padding: 4px 0; }")
        self.button.toggled.connect(self.open)
        lay.addWidget(self.button)
        self.content = content
        lay.addWidget(content)
        content.setVisible(False)

    def open(self, on: bool = True) -> None:
        self.button.blockSignals(True)
        self.button.setChecked(on)
        self.button.blockSignals(False)
        self.button.setText(f"{'▾' if on else '▸'} {self.words}")
        self.content.setVisible(on)


class Card(QFrame):
    """One model, as the mock's engine cards: a mark, the name with its
    chips, a line under it, the one button that applies. A click chooses
    it."""

    MARKS = {"local": "◆", "saved": "⇄", "server": "⇄", "online": "☁", "embedding": "≈"}

    def __init__(self, entry: Dict[str, Any], on_pick: Callable[[Dict[str, Any]], None],
                 button: Optional[QPushButton] = None, parent=None):
        super().__init__(parent)
        self.entry = entry
        self.setObjectName("modelCard")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._on_pick = on_pick
        row = QHBoxLayout(self)
        row.setContentsMargins(12, 10, 12, 10)
        row.setSpacing(12)
        mark = QLabel(self.MARKS.get(entry["kind"], "◆"))
        mark.setObjectName("modelMark")
        mark.setFixedSize(34, 34)
        mark.setAlignment(Qt.AlignmentFlag.AlignCenter)
        mark.setStyleSheet(f"QLabel#modelMark {{ background: {T['card']}; color: {word_ink('primary')};"
                           f" border: 1px solid {T['border']}; border-radius: {T['radius-md']}px; }}")
        row.addWidget(mark, 0, Qt.AlignmentFlag.AlignTop)
        words = QVBoxLayout()
        words.setSpacing(2)
        top = QHBoxLayout()
        top.setSpacing(8)
        from src.ui.ui_kit import ElidedLabel
        self.name = ElidedLabel(entry["name"])
        self.name.setToolTip(entry.get("tip") or entry["name"])
        fonts.give(self.name, "group-title", f"color: {T['text']}; background: transparent;")
        top.addWidget(self.name, 0)               # its chips right after it, as the mock
        self.chips: List[QLabel] = []
        for chip, colour in entry.get("chips", []):
            c = QLabel(chip)
            c.setObjectName("modelChip")
            fonts.give(c, "chip", f"color: {T[colour]}; background: {T['card']};"
                                  f" border: 1px solid {T['border']}; border-radius: 4px;"
                                  " padding: 0 6px;")
            top.addWidget(c)
            self.chips.append(c)
        top.addStretch(1)
        words.addLayout(top)
        self.line = _label(entry.get("line", ""), "hint", "ink_soft", wrap=True)
        words.addWidget(self.line)
        row.addLayout(words, 1)
        self.button = button
        if button is not None:
            row.addWidget(button, 0, Qt.AlignmentFlag.AlignVCenter)
        self.chosen(False)

    def chosen(self, on: bool) -> None:
        """The main model keeps a violet edge (the mock's active engine);
        the chosen one is tinted too."""
        edge = T["primary"] if (on or self.entry.get("main")) else T["border"]
        fill = T["primary-tint"] if on else T["card"]
        self.setStyleSheet(f"QFrame#modelCard {{ background: {fill}; border: 1px solid {edge};"
                           f" border-radius: {T['radius-lg']}px; }}")

    def mousePressEvent(self, event):            # noqa: N802 (Qt)
        if event.button() == Qt.MouseButton.LeftButton:
            self._on_pick(self.entry)
        super().mousePressEvent(event)


# ── The one list ─────────────────────────────────────────────────────────

def _uses(model: Any) -> str:
    from src.ai import model_limits
    info = model_limits.about(model.model_id, model)
    return info.uses or info.what or ""


def _host(url: str) -> str:
    return url.split("://", 1)[-1].rstrip("/")


def _rows(host: Any) -> List[Any]:
    """(model, on this computer) as the window's model list holds them."""
    out = []
    disk = getattr(host, "models_on_disk", None) or {}
    lst = host.model_list
    for r in range(lst.count()):
        m = lst.item(r).data(Qt.ItemDataRole.UserRole)
        if m is not None:
            out.append((m, m.model_id in disk))
    return out


def entries(controls: Any) -> List[Dict[str, Any]]:
    """Every card, in the list's order."""
    from src.ui.local_models_page import ServerModel, _is_own
    kind, main_id = controls.main()
    here, servers, online, later = [], [], [], []
    url, model = controls.server()
    if url:                                      # named as it is saved (N.18)
        saved_as = next((m.display_name for m, _h in _rows(controls.host)
                         if isinstance(m, ServerModel) and m.model == model
                         and m.url.rstrip("/") == url.rstrip("/")), "")
        servers.append({"kind": "server", "id": f"server:{url}",
                        "name": saved_as or model or "Your model server",
                        "chips": [("Server", "ink_soft")], "tip": url,
                        "line": f"Your model server at {_host(url)} · OpenAI-compatible",
                        "main": kind == "server"})
    for m, on_disk in _rows(controls.host):
        if isinstance(m, ServerModel):
            if url and m.url.rstrip("/") == url.rstrip("/") and m.model == model:
                continue                         # the model server itself: one card
            uses = _uses(m)
            servers.append({"kind": "saved", "id": m.model_id, "model": m, "own": True,
                            "name": m.display_name, "tip": f"{m.model} at {_host(m.url)}",
                            "chips": [("Server", "ink_soft"), ("Added", "ink_soft")],
                            "line": f"{m.model} at {_host(m.url)}" + (f" · {uses}" if uses else ""),
                            "main": False})
            continue
        own = _is_own(m)
        size = f"{m.size_gb:g} GB" if getattr(m, "size_gb", 0) else ""
        uses = _uses(m)
        e = {"kind": "local", "id": m.model_id, "model": m, "here": on_disk, "own": own,
             "name": m.display_name, "tip": m.model_id,
             "chips": [("On this computer", "success-text") if on_disk
                       else ("Not downloaded", "ink_soft")] + ([("Added", "ink_soft")]
                                                                if own else []),
             "line": " · ".join(b for b in (size, uses) if b),
             "main": kind == "local" and m.model_id == main_id}
        (here if on_disk else later).append(e)
    from src.ai import model_limits
    for key, name, maker in ONLINE:
        given = bool(controls.online_key(key))
        model_name = controls.online_model(key)
        words = model_limits.saved(model_limits.online_key(key, model_name))
        called = (words.get("name") or "").strip() or model_name or name
        uses = (words.get("uses") or "").strip()
        online.append({"kind": "online", "id": key, "name": called, "given": given,
                       "tip": f"{model_name or name}: {name} ({maker}), online",
                       "chips": [("Online", "ink_soft")] + ([] if given else
                                                            [("Needs a key", "warning-text")]),
                       "line": f"{name}, from {maker}" + (f" · {uses}" if uses else ""),
                       "main": kind == "online" and main_id == key})
    every = here + servers + online + later
    from src.ui import embedding_cards
    every += embedding_cards.entries(controls)       # X.7b: Search by meaning's models
    for e in every:
        if e["main"]:
            e["chips"] = [MAIN] + e["chips"]
    return [e for e in every if e["main"]] + [e for e in every if not e["main"]]


def button_for(entry: Dict[str, Any]) -> str:
    """The one button a card carries ("" for none)."""
    if entry["main"]:
        return ""
    if entry["kind"] == "embedding":                 # X.7b: never Use as main model
        from src.ui import embedding_cards
        return embedding_cards.button_for(entry)
    if entry["kind"] == "local" and not entry.get("here"):
        return "Download"
    if entry["kind"] == "online" and not entry.get("given"):
        return "Add its key…"
    return "Use as main model"


def can_remove(entry: Dict[str, Any]) -> bool:
    if entry["main"]:
        return False
    if entry["kind"] == "embedding":
        return bool(entry.get("own"))
    if entry["kind"] == "online":
        return bool(entry.get("given"))
    return entry["kind"] == "saved" or bool(entry.get("own"))


# ── The page ─────────────────────────────────────────────────────────────

class ModelsPage:
    """The one Models page over one window's controls."""

    def __init__(self, controls: Any):
        self.c = controls
        self.host = controls.host
        self.chosen: Optional[Dict[str, Any]] = None
        self.cards: List[Card] = []
        self._again = QTimer()
        self._again.setSingleShot(True)
        self._again.setInterval(0)
        self._again.timeout.connect(self.refresh)
        self._binding = False
        self.widget = self._page()
        self._follow()
        self.refresh()
        from src.ui import per_task_model_picker as ptp     # the task lists follow this list
        ptp.set_live(self, self.available, self.widget)
        self.widget.destroyed.connect(lambda *_: ptp.clear_live(self))

    def available(self) -> Dict[str, Any]:
        """What each task's list offers: the models here, the online ones
        with a key (typed here, saved or not), whether a server is set."""
        return {"here": set(getattr(self.host, "models_on_disk", None) or {}),
                "online": {key for key, _n, _m in ONLINE if self.c.online_key(key)},
                "server": bool(self.c.server()[0]),
                "names": {c.entry["id"]: c.entry["name"] for c in self.cards
                          if c.entry["kind"] == "online"}}

    def _page(self) -> QScrollArea:
        h = self.host
        holder = QWidget()
        lay = QVBoxLayout(holder)
        lay.setContentsMargins(16, 12, 16, 12)
        lay.setSpacing(8)
        lay.addWidget(eyebrow("Models"))
        lay.addWidget(_label("Your models", "subheading", "text"))
        lay.addWidget(_label("Run the writing tools on this computer with no internet "
                             "needed, on a server of yours, or online. The main model is "
                             f"used unless {self.c.routing} gives a task its own.",
                             "body", "ink_soft", wrap=True))
        from src.ui.settings_look import readiness_card
        self.readiness = readiness_card()
        lay.addWidget(self.readiness)

        top = QHBoxLayout()
        heads = QVBoxLayout()
        heads.setSpacing(0)
        heads.addWidget(eyebrow("Writing models"))
        heads.addWidget(_label("Choose, download or add a model", "group-title", "text"))
        top.addLayout(heads, 1)
        self.add_btn = QPushButton("Add a model…")
        self.add_btn.setToolTip("Add a model…: from Hugging Face (then downloaded), an "
                                "OpenAI-compatible server, or online (Claude, ChatGPT, Gemini).")
        self.add_btn.clicked.connect(lambda: self.add())
        top.addWidget(self.add_btn)
        lay.addLayout(top)
        self.list_box = QVBoxLayout()
        self.list_box.setSpacing(6)
        lay.addLayout(self.list_box)
        lay.addWidget(h.download_progress)
        lay.addWidget(h.download_status_label)
        foot = QHBoxLayout()
        foot.addWidget(h.show_all_models)
        foot.addStretch(1)
        self.check_btn = QPushButton("Check again")
        self.check_btn.setToolTip("Check again: look on disk again for the models downloaded.")
        self.check_btn.clicked.connect(self.check_again)
        foot.addWidget(self.check_btn)
        lay.addLayout(foot)

        key = panel("hfKey")                     # the mock's Engine Folder row
        kl = QVBoxLayout(key)
        kl.setContentsMargins(12, 10, 12, 10)
        kl.setSpacing(4)
        kl.addWidget(_label("Hugging Face key", "group-title", "text"))
        kl.addWidget(_label("For gated models (Llama, some Gemma). Get one at "
                            "huggingface.co/settings/tokens.", "hint", "ink_soft", wrap=True))
        for w in self.c.hf_parts():
            kl.addWidget(w)
        lay.addWidget(key)
        self.hf_key_card = key

        more = QWidget()
        self.more = QVBoxLayout(more)
        self.more.setContentsMargins(0, 0, 0, 0)
        self.fold = Fold("More model settings", more)
        lay.addWidget(self.fold)
        lay.addStretch(1)

        self.details = self._details()
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setWidget(holder)
        return scroll

    def _details(self) -> QFrame:
        """A chosen card's settings; moved under that card."""
        h = self.host
        box = panel("modelDetails")
        dl = QVBoxLayout(box)
        dl.setContentsMargins(12, 8, 12, 8)
        dl.setSpacing(6)
        dl.addWidget(h.model_details_label)       # what it is, and its limits (L.9)
        dl.addWidget(h.limits_box)
        from src.ui import embedding_cards               # X.7b: an embedding model's card
        self.embedding_box = embedding_cards.Details(self)
        dl.addWidget(self.embedding_box)
        self.online_box = QWidget()
        form = QFormLayout(self.online_box)
        form.setContentsMargins(0, 0, 0, 0)
        self.key_edit = QLineEdit()
        self.key_edit.setEchoMode(QLineEdit.EchoMode.Password)
        self.key_edit.setPlaceholderText("Its API key")
        self.key_show = QCheckBox("Show key")
        self.key_show.toggled.connect(lambda on: self.key_edit.setEchoMode(
            QLineEdit.EchoMode.Normal if on else QLineEdit.EchoMode.Password))
        keys = QVBoxLayout()
        keys.addWidget(self.key_edit)
        keys.addWidget(self.key_show)
        form.addRow("API key:", keys)
        self.online_model = QComboBox()
        self.online_model.setEditable(True)
        form.addRow("Model:", self.online_model)
        from src.ui.local_models_page import tier_box        # A.4: the writer's tier
        self.online_tier = tier_box()
        self.online_tier.currentIndexChanged.connect(self._tier_chosen)
        form.addRow("Tier:", self.online_tier)
        self.key_edit.textEdited.connect(self._key_typed)
        self.online_model.currentTextChanged.connect(self._model_typed)
        dl.addWidget(self.online_box)
        self.server_box = self.c.server_editor()
        if self.server_box is not None:
            dl.addWidget(self.server_box)
        row = QHBoxLayout()
        row.addStretch(1)
        self.remove_btn = QPushButton("Remove")
        self.remove_btn.setToolTip("Remove: take it off the list, or clear an online model's "
                                   "key (asks first).")
        self.remove_btn.clicked.connect(lambda: self.remove(self.chosen))
        row.addWidget(self.remove_btn)
        dl.addLayout(row)
        box.setVisible(False)
        return box

    # ── Filling ──
    def _follow(self) -> None:
        m = self.host.model_list.model()
        for sig in (m.rowsInserted, m.rowsRemoved, m.modelReset):
            sig.connect(lambda *_: self.soon())
        for sig in self.c.signals():
            sig.connect(lambda *_: self.soon())

    def soon(self) -> None:
        if not _deleted(self._again) and not _deleted(self.widget):
            self._again.start()

    def refresh(self) -> None:
        if _deleted(self.widget):
            return
        self.details.setParent(None)              # kept: only the cards go
        while self.list_box.count():
            item = self.list_box.takeAt(0)
            w = item.widget()
            if w is not None:
                w.setParent(None)
                w.deleteLater()
        self.cards = []
        for e in entries(self.c):
            words = button_for(e)
            b = None
            if words:
                b = QPushButton(words)
                b.setToolTip(f"{words.rstrip('…')}: {e['name']}.")
                if e["kind"] == "embedding":
                    from src.ui import embedding_cards
                    b.setToolTip(embedding_cards.tip(words, e))
                b.clicked.connect(lambda _c=False, ent=e: self.act(ent))
            card = Card(e, self.pick, b)
            self.list_box.addWidget(card)
            self.cards.append(card)
        again = None
        if self.chosen is not None:
            again = next((c.entry for c in self.cards if c.entry["id"] == self.chosen["id"]), None)
        self.pick(again, quiet=True)
        from src.ui import embedding_cards; embedding_cards.follow(self)   # X.7b

    def pick(self, entry: Optional[Dict[str, Any]], quiet: bool = False) -> None:
        """Choose a card: it is lit, and its settings open under it."""
        h = self.host
        self.chosen = entry
        at = -1
        for i, c in enumerate(self.cards):
            on = entry is not None and c.entry["id"] == entry["id"]
            c.chosen(on)
            if on:
                at = i
        if entry is None or at < 0:
            self.details.setParent(None)
            self.details.setVisible(False)
            return
        self.list_box.insertWidget(at + 1, self.details)
        self.details.setVisible(True)
        kind = entry["kind"]
        if kind in ("local", "saved"):
            _select_row(h, entry["id"])              # its description and limits (L.9)
        h.model_details_label.setVisible(kind in ("local", "saved"))
        h.limits_box.setVisible(kind in ("local", "saved"))
        self.embedding_box.show_entry(entry)          # X.7b: no token boxes for it
        self.online_box.setVisible(kind == "online")
        if self.server_box is not None:
            self.server_box.setVisible(kind == "server")
        if kind == "online":
            self._binding = True
            self.key_edit.setText(self.c.online_key(entry["id"]))
            self.online_model.clear()
            self.online_model.addItems(self.c.online_models(entry["id"]))
            self.online_model.setCurrentText(self.c.online_model(entry["id"]))
            from src.ai import model_tier
            key = self._online_key()
            pending = (getattr(self.host, "tier_edits", None) or {}).get(key)
            want = pending if pending is not None else model_tier.chosen(key)
            i = self.online_tier.findData(want)
            self.online_tier.setCurrentIndex(i if i >= 0 else 0)
            self._binding = False
        self.remove_btn.setVisible(can_remove(entry))
        self.remove_btn.setText("Clear its key" if kind == "online" else "Remove")

    def _key_typed(self, text: str) -> None:
        e = self.chosen
        if e and e["kind"] == "online" and not self._binding:
            self.c.set_online_key(e["id"], text)

    def _online_key(self) -> str:
        from src.ai import model_limits
        e = self.chosen
        if not e or e["kind"] != "online":
            return ""
        return model_limits.online_key(e["id"], self.c.online_model(e["id"]))

    def _tier_chosen(self, _i: int) -> None:
        key = self._online_key()
        if key and not self._binding:
            if not isinstance(getattr(self.host, "tier_edits", None), dict):
                self.host.tier_edits = {}
            self.host.tier_edits[key] = self.online_tier.currentData() or ""

    def _model_typed(self, text: str) -> None:
        e = self.chosen
        if e and e["kind"] == "online" and not self._binding and text:
            self.c.set_online_model(e["id"], text)

    # ── Doing ──
    def act(self, entry: Dict[str, Any]) -> None:
        """A card's own button."""
        words = button_for(entry)
        if entry["kind"] == "embedding":                 # X.7b
            from src.ui import embedding_cards
            if words == "Download":
                self.pick(entry)
                embedding_cards.download(self, entry)
            elif words == embedding_cards.USE:
                embedding_cards.use(self, entry)
            return
        if words == "Download":
            self.download(entry)
        elif words == "Add its key…":
            self.pick(entry)
            self.key_edit.setFocus()
        elif words == "Use as main model":
            self.make_main(entry)

    def download(self, entry: Dict[str, Any]) -> None:
        self.pick(entry)
        _select_row(self.host, entry["id"])
        self.host._download_selected_model()

    def check_again(self) -> None:
        self.host._populate_model_list()

    def make_main(self, entry: Optional[Dict[str, Any]]) -> bool:
        c = self.c
        if not entry or entry["main"] or entry["kind"] == "embedding":   # X.7b: it cannot write
            return False
        kind = entry["kind"]
        if kind == "local":
            if not entry.get("here"):
                return False
            c.use_local(entry["id"])
        elif kind == "online":
            if not entry.get("given"):
                return False
            c.use_primary(entry["id"])
        elif kind == "server":
            c.use_primary("server")
        elif kind == "saved":
            m = entry["model"]
            now = c.server()[0]
            if now and now.rstrip("/") != m.url.rstrip("/"):
                from src.ui.local_models_page import ask
                if not ask(_parent(c), f"Your model server is {now}. Use {m.url} ({m.model}) "
                           "in its place? It stays in the list.", "Use as main model"):
                    return False
            c.set_server(m.url, m.model, _server_key(m.url))
            c.use_primary("server")
        self.refresh()
        return True

    def remove(self, entry: Optional[Dict[str, Any]]) -> bool:
        from src.ui import local_models_page as lmp
        if not entry or not can_remove(entry):
            return False
        if entry["kind"] == "embedding":                 # X.7b: its files stay
            from src.ui import embedding_cards
            return embedding_cards.remove(self, entry)
        if entry["kind"] == "online":
            if not lmp.ask(_parent(self.c), f"Clear the key for {entry['name']}? It is gone "
                           "when you save."):
                return False
            self.c.set_online_key(entry["id"], "")
            self.refresh()
            return True
        _select_row(self.host, entry["id"])
        done = lmp.remove(self.host)
        if done:
            self.chosen = None
        return done

    def add(self, box: Any = None) -> Dict[str, Any]:
        """Add a model…: Hugging Face (then downloaded), a server, or online."""
        from src.ui import local_models_page as lmp
        from src.ui.add_model_dialog import AddModelDialog
        box = box or AddModelDialog(_parent(self.c), online_models=self.c.online_models,
                                    first="hf")
        if not getattr(box, "result_entry", None) and box.exec() != QDialog.DialogCode.Accepted:
            return {}
        got = box.result_entry or {}
        if not got:
            return {}
        if got.get("kind") == "online":
            self.c.set_online_key(got["key"], got.get("secret", ""))
            self.c.set_online_model(got["key"], got.get("model", ""))
            self.refresh()
        elif got.get("kind") == "embedding":             # X.7b: its list, then the download
            from src.ui import embedding_cards
            self.refresh()
            card = next((c.entry for c in self.cards
                         if c.entry["id"] == f"embedding:{got['key']}"), None)
            self.pick(card)
            if card is not None and not card.get("here") and \
                    not getattr(self.host, "no_download", False):
                embedding_cards.download(self, card)
            return got
        else:
            lmp.add(self.host, box)              # a Hugging Face model is then downloaded
        self.refresh()
        self.pick(next((c.entry for c in self.cards if c.entry["id"] == got.get("key")), None))
        return got


# ── Helpers ──────────────────────────────────────────────────────────────

def _parent(controls: Any) -> Optional[QWidget]:
    d = getattr(controls, "dlg", None)
    return d if isinstance(d, QWidget) else None


def _server_key(url: str) -> str:
    try:
        from src.ai import task_server
        return task_server.key_for(url) or ""
    except Exception:
        return ""


def _select_row(host: Any, model_id: str) -> None:
    lst = host.model_list
    for r in range(lst.count()):
        m = lst.item(r).data(Qt.ItemDataRole.UserRole)
        if getattr(m, "model_id", None) == model_id:
            if lst.currentRow() != r:
                lst.setCurrentRow(r)
            else:
                try:
                    host._on_model_selected(r)
                except Exception:
                    pass
            return


def _inner(page: QWidget) -> QWidget:
    if isinstance(page, QScrollArea) and page.widget() is not None:
        return page.takeWidget()
    return page


def _fold_in(page: "ModelsPage", parts: List[Any]) -> None:
    for words, w in parts:
        page.more.addWidget(_label(words, "eyebrow", "ink_soft"))
        page.more.addWidget(w)


def build_write(dlg: Any, model_settings: QWidget, api_keys: QWidget,
                local_models: QWidget) -> Optional[ModelsPage]:
    """Write's Settings: the page, with Model Settings, API Keys and Local
    Models whole in its fold. None (and nothing changed) when a part is
    missing, said on one line."""
    missing = WriteControls.missing(dlg)
    if missing:
        print(f"[model pages] Settings keeps its old pages: missing {', '.join(missing)}")
        return None
    try:
        page = ModelsPage(WriteControls(dlg))
    except Exception as e:
        print(f"[model pages] Settings keeps its old pages: {e}")
        return None
    old = _inner(local_models)
    for group in kids(old, QGroupBox):    # now on the page above: hidden here
        if group.title() in ("Models", "Download Models") or \
                group.title().startswith("Hugging Face Inference API"):
            group.setVisible(False)
    _fold_in(page, [("Model Settings", _inner(model_settings)), ("API Keys", _inner(api_keys)),
                    ("Local Models", old)])
    try:                                         # X.7b: no download left running
        from src.ui import embedding_cards
        dlg.finished.connect(lambda *_: embedding_cards.stop_download(page))
    except Exception:
        pass
    return page


def build_launcher(dlg: Any, tabs: Any, cloud_tab: QWidget,
                   local_tab: QWidget) -> Optional[ModelsPage]:
    """The launcher's Settings: Cloud Models and Local Models become one
    Models tab, both whole in its fold. None (tabs as they were) when a
    part is missing, said on one line."""
    missing = LauncherControls.missing(dlg)
    if missing:
        print(f"[model pages] CreativeOS Settings keeps its tabs: missing {', '.join(missing)}")
        return None
    try:
        controls = LauncherControls(dlg)
        page = ModelsPage(controls)
    except Exception as e:
        print(f"[model pages] CreativeOS Settings keeps its tabs: {e}")
        return None
    for tab in (cloud_tab, local_tab):
        i = tabs.indexOf(tab)
        if i >= 0:
            tabs.removeTab(i)
    _fold_in(page, [("Cloud models", cloud_tab), ("Local models", local_tab)])
    tabs.insertTab(0, page.widget, "Models")
    tabs.setCurrentIndex(0)
    from src.ui.per_task_model_picker import refresh_rows

    def to_tab(i: int) -> None:                  # Per-Task Models follows the list
        if tabs.tabText(i) == "Per-Task Models":
            refresh_rows(getattr(dlg, "task_rows", None))
    tabs.currentChanged.connect(to_tab)
    try:
        dlg.finished.connect(lambda *_: controls.host.stop())    # no download left running
        from src.ui import embedding_cards
        dlg.finished.connect(lambda *_: embedding_cards.stop_download(page))   # X.7b
        from src.ui import local_models_page                     # A.4: its limits and tiers kept on Save
        dlg.accepted.connect(lambda: local_models_page.save(controls.host))
    except Exception:
        pass
    return page
