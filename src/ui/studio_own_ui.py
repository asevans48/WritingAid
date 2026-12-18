"""A Studio of its own, on screen (piece B.3; subproject_studios.md, *A
Studio of its own for a subproject from before*, *Three states*).

The twin of J.6's line on the Plot screen (``subproject_plot_ui``).

**One quiet line at the top of the Studio,** above both of its views
(Studio and Board), only in a project with more than one subproject:

* a sharing subproject (one from before B.1, or set to share again):
  "The Fall shares The Storm's Studio. **Give it a Studio of its own…**";
* a subproject's own Studio with nothing in it yet: "Night Shift's Studio.
  Its cards are its own." under which the Studio's own empty state shows
  (no new button: the tools that add a card are the ones there);
* otherwise (the first subproject; an own Studio with cards) no line.

**Give it a Studio of its own…** asks first: how many scene cards and
decks tied to its parts go with it, that the rest stay, that no file
moves, and how many lines between cards will no longer be drawn. One
coloured button, **Give it its own**; Cancel changes nothing. Then
``subproject_studios.give_own``, the screen pointed at the new Studio
(``studio_follow.follow``), and **Undo** on the status bar: the Studio is
set to share again and every list is put back in the order it had, so the
project file saved after the Undo is byte for byte what it was.

**Whose Studio** (``whose``): the Studio's status line starts with the
subproject's name for an own Studio, "Shared with The Storm" for a sharing
one (in a project with one subproject nothing is added).

Nothing new is stored: ``give_own`` writes B.1's ``"studios"`` entry at the
next save.
"""

from __future__ import annotations

import copy
import html as _html
from typing import Any, Dict, List, Optional

from src.models import subproject_studios as sps
from src.ui import studio_words as words

LINE_NAME = "studioOwnLine"
_MISSING = object()


def _esc(text: str) -> str:
    return _html.escape(text or "", quote=False)


def _project(mw: Any) -> Any:
    return getattr(mw, "current_project", None)


def _sw(mw: Any) -> Any:
    sw = getattr(mw, "video_studio_widget", None)
    if sw is None:
        return None
    try:
        from PyQt6 import sip
        if sip.isdeleted(sw):
            return None
    except Exception:                            # noqa: BLE001
        pass
    return sw


def _several(project: Any) -> bool:
    return bool(project is not None and getattr(project, "subprojects", None))


def open_scope(project: Any) -> Optional[str]:
    """The open subproject (None: the first, or one no longer there)."""
    sid = getattr(project, "active_subproject_id", None) or None
    if sid is not None and project.get_subproject(sid) is None:
        return None
    return sid


# ── What the screen says ───────────────────────────────────────────────

def line_words(project: Any) -> str:
    """The line's rich text, or "" for no line."""
    if not _several(project):
        return ""
    scope = open_scope(project)
    if scope is None:
        return ""
    state = sps.state(project, scope)
    name = words.name_of(project, scope)
    if state == sps.SHARES:
        text = _esc(words.SHARES.format(name=name, first=words.first_name(project)))
        return f"{text} <a href='give'>{_esc(words.GIVE)}</a>"
    if state == sps.OWN and not sps._content(sps.of(project, scope)):
        return _esc(words.OWN_EMPTY.format(name=name))
    return ""


def whose(project: Any) -> str:
    """The head of the Studio's status line: "The Fall's Studio" (its own),
    "Shared with The Storm" (sharing), the first's name where the project
    has more than one Studio (B.2), "" in a project with one subproject."""
    if not _several(project):
        return ""
    try:
        scope = open_scope(project)
        state = sps.state(project, scope)
        if state == sps.OWN:
            return words.WHOSE_OWN.format(name=words.name_of(project, scope))
        if state == sps.SHARES:
            return words.WHOSE_SHARED.format(first=words.first_name(project))
        if len(sps.every(project)) >= 2:
            return words.WHOSE_OWN.format(name=words.first_name(project))
    except Exception as e:                       # noqa: BLE001 — the status reads as before
        print(f"[studio own] whose: {e}")
    return ""


def _style(label: Any) -> None:
    from src.ui import theme
    if theme.is_nocturne():
        from src.ui import fonts
        from src.ui.styles import T
        fonts.give(label, "body", f"color: {T['text-soft']}; padding: 2px 2px 0 2px;")
    else:
        from src.ui.styles import COLORS
        label.setStyleSheet(f"color: {COLORS['ink_faint']}; font-size: 12px;"
                            " padding: 2px 2px 0 2px;")


def attach(sw: Any) -> Any:
    """The line above the Studio's two views (made once, hidden)."""
    line = getattr(sw, "own_line", None)
    if line is not None:
        return line
    from PyQt6.QtCore import Qt
    from PyQt6.QtWidgets import QLabel, QSizePolicy
    from src.ui import subproject_words as sw_words
    line = QLabel()
    line.setObjectName(LINE_NAME)
    line.setWordWrap(True)                       # wraps before it is cut
    line.setTextFormat(Qt.TextFormat.RichText)
    line.setTextInteractionFlags(Qt.TextInteractionFlag.LinksAccessibleByMouse
                                 | Qt.TextInteractionFlag.LinksAccessibleByKeyboard)
    line.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
    line.setMinimumWidth(0)
    sw_words.mark(line)                          # names as given; the kind filter leaves it
    _style(line)
    line.setVisible(False)
    root = sw.layout()
    views = getattr(sw, "views", None)
    at = root.indexOf(views) if views is not None else -1
    root.insertWidget(at if at >= 0 else root.count(), line)
    sw.own_line = line
    return line


def show_on(sw: Any, project: Any) -> None:
    """Fill the line for ``project`` (hidden where it has nothing to say)."""
    line = attach(sw)
    from src.ui.video_studio import bring_in_ui; bring_in_ui.show(sw, project)   # B.7: Bring in…
    from src.ui.video_studio import linked_cards_ui; linked_cards_ui.show_on(sw, project)   # B.8: the side panel
    from src.ui import studio_series_ui
    if studio_series_ui.fill(sw, line, project):   # B.6: the offer first, one line at a time
        return
    if linked_cards_ui.fill_gone(sw, line, project):   # B.8: linked cards gone, then B.3's
        return
    text = line_words(project) if project is not None else ""
    if line.text() != text:
        line.setText(text)
    line.setVisible(bool(text))


def status_line(sw: Any) -> None:
    """Whose Studio, on the Studio's status line (a project with more than
    one subproject; the counts as B.2 gives them)."""
    project = getattr(sw, "_project", None)
    if not _several(project):
        return
    from src.ui import studio_follow
    text = studio_follow.status(sw)
    if text:
        sw._update_status(text)


def refresh(mw: Any) -> None:
    sw = _sw(mw)
    if sw is None:
        return
    try:
        show_on(sw, _project(mw))
    except Exception as e:                       # noqa: BLE001 — a line never breaks the screen
        print(f"[studio own] line: {e}")


def follow(mw: Any) -> None:
    """A follower of a switch (after the Studio's own): the place of the
    tab, the line, and whose Studio on the status line."""
    from src.ui import studio_place
    studio_place.apply(mw)
    refresh(mw)
    sw = _sw(mw)
    if sw is not None:
        try:
            status_line(sw)
        except Exception as e:                   # noqa: BLE001
            print(f"[studio own] status: {e}")


# ── What goes with it ──────────────────────────────────────────────────

def _parts(project: Any, sid: str) -> set:
    sp = project.get_subproject(sid)
    return {ch.id for ch in (sp.manuscript.chapters if sp is not None else [])}


def preview(project: Any, sid: str) -> Dict[str, int]:
    """What ``give_own`` would do, counted on the shared Studio as it is:
    ``cards`` and ``decks`` that go (tied to its parts, or named for it in
    ``"cards"``), ``stay`` (the other cards), ``lines`` that will no longer
    be drawn (a line from a card that goes to one that stays)."""
    sps.sync(project)
    shared = sps.of(project, None)
    out = {"cards": 0, "decks": 0, "stay": 0, "lines": 0}
    if shared is None:
        return out
    parts = _parts(project, sid)
    own = set(sps._own_ids(project))
    pins = sps.pins(project)
    going = set()
    for card in shared.scenes:
        pin = pins.get(card.id)
        if pin == sid or (pin not in own and (card.chapter_id or "") in parts):
            going.add(card.id)
    ids = {c.id for c in shared.scenes}
    out["cards"] = len(going)
    out["stay"] = len(ids) - len(going)
    out["decks"] = sum(1 for name in ("chapter_decks", "slide_decks")
                       for d in getattr(shared, name) if (d.chapter_id or "") in parts)
    for hop in shared.hops:
        a, b = hop.from_scene_id, hop.to_scene_id
        if a in ids and b in ids and ((a in going) != (b in going)):
            out["lines"] += 1
    return out


# ── Give it its own · Undo ─────────────────────────────────────────────

def snapshot(project: Any, sid: str) -> Dict[str, Any]:
    """What an Undo of ``give_own`` puts back: the entry and pins as they
    were, whether a Studio was held for it, and the order of every list."""
    sps.sync(project)
    entry = sps.entries(project).get(sid, _MISSING)
    return {
        "entry": copy.deepcopy(entry) if entry is not _MISSING else _MISSING,
        "held": sid in project._studios,
        "pins": dict(sps.pins(project)),
        "order": {name: [id(x) for x in getattr(sps.of(project, None), name)]
                  if sps.of(project, None) is not None else [] for name in sps.LISTS},
        "loose": [id(h) for h in project._loose_hops],
        "shared_none": project._shared_studio is None,
    }


def _in_order(items: List[Any], order: List[int]) -> List[Any]:
    at = {i: n for n, i in enumerate(order)}
    known = sorted((x for x in items if id(x) in at), key=lambda x: at[id(x)])
    return known + [x for x in items if id(x) not in at]


def _stored(project: Any, sid: str) -> bool:
    """Whether the studios file beside the project already names ``sid``
    (a save came between the give and its Undo: the file keeps an entry it
    is not given, so the entry stays, set to share)."""
    try:
        from src.data import studio_store
        p = studio_store.path(project)
        if p is None or not p.exists():
            return False
        import json
        data = json.loads(p.read_text(encoding="utf-8"))      # read only: nothing set aside
        return isinstance(data, dict) and isinstance(data.get("studios"), dict) \
            and sid in data["studios"]
    except Exception:                            # noqa: BLE001 — cannot tell: kept
        return True


def put_back(project: Any, sid: str, snap: Dict[str, Any]) -> bool:
    """Undo ``give_own``: share again, then the entry, the pins and the
    order of every list as they were. Nothing is lost: a card added to the
    own Studio since goes to the shared one, at the end."""
    if sps.state(project, sid) == sps.OWN:
        sps.share_again(project, sid)
    st = project._studios.get(sid)
    if snap["entry"] is _MISSING:
        if _stored(project, sid):
            pass                                 # saved since: kept as share_again left it
        else:                                    # ("own": false), so the file says it shares
            sps.entries(project).pop(sid, None)
    else:
        sps.entries(project)[sid] = copy.deepcopy(snap["entry"])
    if not snap["held"] and st is not None and not sps._content(st):
        project._studios.pop(sid, None)
    pins = sps.pins(project)
    pins.clear()
    pins.update(snap["pins"])
    sps._rebuild(project)
    shared = project._shared_studio
    if shared is not None:
        for name in sps.LISTS:
            now = getattr(shared, name)
            ordered = _in_order(now, snap["order"][name])
            if [id(x) for x in ordered] != [id(x) for x in now]:
                setattr(shared, name, ordered)
        if snap.get("shared_none") and not sps._content(shared):
            project._shared_studio = None
            sps._repoint(project)
    project._loose_hops = _in_order(project._loose_hops, snap["loose"])
    return True


def ask(mw: Any, text: str) -> bool:
    from src.ui import subproject_plot_ui
    return subproject_plot_ui.ask(mw, words.GIVE_TITLE, text, words.GIVE_YES)


def _redraw(mw: Any) -> None:
    sw = _sw(mw)
    if sw is not None:
        from src.ui import studio_follow
        try:
            studio_follow.follow(sw)
        except Exception as e:                   # noqa: BLE001
            print(f"[studio own] redraw: {e}")
        try:
            show_on(sw, _project(mw))
            status_line(sw)
        except Exception as e:                   # noqa: BLE001
            print(f"[studio own] line: {e}")
    try:
        mw._on_content_changed()
    except Exception:                            # noqa: BLE001
        pass


def give_own(mw: Any, scope: Any = None, asking: bool = True) -> bool:
    """Give the open (sharing) subproject a Studio of its own, asked first;
    Undo on the status bar."""
    project = _project(mw)
    if project is None or not _several(project):
        return False
    sid = scope or open_scope(project)
    if sid is None or sps.state(project, sid) != sps.SHARES:
        return False
    name, first = words.name_of(project, sid), words.first_name(project)
    if asking:
        n = preview(project, sid)
        look_back = sid in project._studios
        text = words.give_text(project, name, first, n["cards"], n["decks"], n["stay"],
                               n["lines"], look_back=look_back)
        if not ask(mw, text):
            return False
    flush = getattr(mw, "_flush_video_studio_autosave", None)
    if flush is not None:                        # the Studio's waiting save first
        try:
            flush()
        except Exception as e:                   # noqa: BLE001
            print(f"[studio own] flush: {e}")
    snap = snapshot(project, sid)
    sps.give_own(project, sid)
    _redraw(mw)
    from src.ui import subproject_plot_ui
    subproject_plot_ui._announce(mw, words.GIVEN.format(name=name),
                                 lambda: undo(mw, sid, snap))
    return True


def undo(mw: Any, sid: str, snap: Dict[str, Any]) -> bool:
    project = _project(mw)
    if project is None or project.get_subproject(sid) is None:
        return False
    if sps.state(project, sid) != sps.OWN:
        return False                             # already shared again
    put_back(project, sid, snap)
    _redraw(mw)
    try:
        mw.statusBar().showMessage(words.UNDONE.format(name=words.name_of(project, sid),
                                                       first=words.first_name(project)), 8000)
    except Exception:                            # noqa: BLE001
        pass
    return True


def _on_link(mw: Any, href: str) -> None:
    try:
        if href == "give":
            give_own(mw)
        elif href == "unlink_gone":              # B.8: linked cards no longer there
            from src.ui.video_studio import linked_cards_ui
            linked_cards_ui.remove_gone(mw)
        elif href in ("make", "not_now"):        # B.6: the offer's two links
            from src.ui import studio_series_ui
            studio_series_ui.on_link(mw, href)
    except Exception as e:                       # never escape a slot
        print(f"[studio own] {href}: {e}")


# ── Install (one call line in MainWindow) ──────────────────────────────

def install(mw: Any) -> None:
    sw = _sw(mw)
    if sw is None:
        return
    try:
        line = attach(sw)
        line.linkActivated.connect(lambda href: _on_link(mw, href))
        sw.contentChanged.connect(lambda: refresh(mw))       # a first card: the line goes
        changed = getattr(mw, "project_changed", None)
        if changed is not None:
            changed.connect(lambda: follow(mw))
    except Exception as e:                       # noqa: BLE001
        print(f"[studio own] not installed: {e}")
    from src.ui import studio_place
    studio_place.install(mw)
    from src.ui import studio_series_ui
    studio_series_ui.install(mw)                 # B.6: the entry under More ▾ and +
    from src.ui.video_studio import bring_in_ui
    bring_in_ui.install(mw)                      # B.7: Bring in… (above B.6's entry)
    from src.ui.video_studio import part_choices
    part_choices.install(mw)                     # B.4: Open in The Storm
