"""B.11: the sweep of phase B (subproject_studios.md; the brief 282-B.11).

Copies of the three projects saved by the code from before phase B
(tests/fixtures/before_phase_b) in scratch folders; invented text only; no
model, no ffmpeg and no video backend runs (the fixtures' clips are files a
few bytes long). Each window test puts the app's look back after it."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parent.parent
BEFORE = ROOT / "tests" / "fixtures" / "before_phase_b"
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(ROOT / "scripts"))

import folder_compare as fc  # noqa: E402
from src.data import safe_store, studio_store  # noqa: E402
from src.models import project_kind as pk  # noqa: E402
from src.models import subproject_studios as sps  # noqa: E402
from src.models.project import WriterProject  # noqa: E402

FALL = "c813eea4"          # The Fall, a novella (f1: b2 and a deck; f2: b3)
RETURN = "8f435532"        # The Return, a novella (r1: b4)
TALK = "de8f27d6"          # Harbour Talk, a podcast (e1: b5 and the episode's own video)
B = {n: f"scene_b0000000{n}" for n in range(1, 7)}     # b1 on c1 … b6 tied to no part
STUDIO_FOLDER = "Night Shift_video_studio/"


@pytest.fixture(autouse=True)
def _quiet_store():
    safe_store._reset_for_tests()
    pk.forget()
    pk.set_current(None)
    yield
    safe_store._reset_for_tests()
    pk.forget()
    pk.set_current(None)


def _copy(tmp_path, name="hybrid_studio"):
    shutil.copytree(BEFORE / name, tmp_path / name)
    return next((tmp_path / name).glob("*.writerproj"))


def _load(path):
    return WriterProject.load_project(str(path))


def _unstamped(path):
    data = re.sub(rb',\n  "updated_at": "[^"]*"\n}\s*$', b"\n}", Path(path).read_bytes())
    data = re.sub(rb'\n  "project_path": "[^"]*",', b"", data)
    return re.sub(rb'"last_updated": "[^"]*"', b'"last_updated": ""', data)


def _files_real(p, path):
    """Point every clip at its file in this copy's Studio folder (the
    fixtures' paths name the scratch folder they were made in)."""
    root = Path(path).with_name(Path(path).stem + "_video_studio")
    for card in sps.all_cards(p):
        for clip in card.clips:
            clip.file_path = str(root / "scenes" / card.id / Path(clip.file_path).name)


def _ids_by_studio(p):
    return {c.id: scope for scope, st in sps.every(p) for c in st.scenes}


# ── Step 3: nothing lost, ever ─────────────────────────────────────────

def _nothing_lost(p, path):
    """The saved project file holds as many cards, lines and decks as every
    Studio in memory with the loose lines, and every card once."""
    raw = json.loads(Path(path).read_text())
    stored = raw.get("video_studio") or {}
    held = sps.every(p)
    want = {"scenes": sum(len(st.scenes) for _s, st in held),
            "hops": sum(len(st.hops) for _s, st in held) + len(p._loose_hops),
            "decks": sum(len(st.chapter_decks) + len(st.slide_decks) for _s, st in held)}
    got = {"scenes": len(stored.get("scenes") or []), "hops": len(stored.get("hops") or []),
           "decks": len(stored.get("chapter_decks") or []) + len(stored.get("slide_decks") or [])}
    assert got == want
    ids = [c["id"] for c in stored.get("scenes") or []]
    assert len(ids) == len(set(ids)) and set(ids) == set(_ids_by_studio(p))
    assert not studio_store.problems(p, raw)


# ── Step 6: the safety check ───────────────────────────────────────────

def _safe(path, capsys):
    import check_project_safety as cps
    capsys.readouterr()
    ok = cps.check(Path(path))
    out = capsys.readouterr().out
    assert ok, out
    return out


# ── Step 2: every action, against the folder ───────────────────────────

class _Sw:
    """What ``studio_follow.delete_card`` reads of the Studio's screen."""

    def __init__(self, project):
        self._project = project
        self.said = []

    def _update_status(self, text):
        self.said.append(text)


def _delete(p, card_id):
    from src.ui import studio_follow
    scope, card = sps.find_card(p, card_id)
    return studio_follow.delete_card(_Sw(p), sps.of(p, None if scope == "main" else scope), card)


def _allowed(touched, names, prefixes=()):
    return [t for t in touched if t not in names and not t.startswith(tuple(prefixes))]


def test_every_phase_b_action_writes_only_what_it_says(tmp_path, capsys):
    """One action after another on a copy of the hybrid from before, the
    folder compared before and after each: what changed is exactly what the
    action stores, and ``<project>_video_studio`` changes only where a file
    is copied for a changed copy or deleted with its last card. After each:
    nothing lost, and the safety check passes."""
    from src.data import chapter_move as cm
    from src.data import studio_cards as sc
    from src.data import studio_links as sl
    from src.data import studio_series as ss
    from src.data import studio_sources
    from src.services import project_checkpoint as pc
    from src.ui import studio_own_ui as own

    path = _copy(tmp_path)
    proj, side = path.name, "Night Shift."
    p = _load(path)
    _files_real(p, path)
    p.save_project(str(path))
    p = _load(path)
    _safe(path, capsys)
    done = []

    def step(name, fn, names=(), prefixes=(), studio=()):
        """Run one action; the files it touched must be ``names`` (or under
        ``prefixes``); under the Studio folder exactly ``studio``."""
        before = fc.snapshot(path.parent, unstamped=True)
        out = fn()
        d = fc.diff(before, fc.snapshot(path.parent, unstamped=True))
        in_studio = [t for t in d.touched() if t.startswith(STUDIO_FOLDER)]
        assert sorted(in_studio) == sorted(studio), (name, d)
        other = [t for t in d.touched() if not t.startswith(STUDIO_FOLDER)]
        assert not _allowed(other, set(names), prefixes), (name, d)
        _nothing_lost(p, path)
        _safe(path, capsys)
        done.append(name)
        return d, out

    # A new subproject: its own (empty) Studio's entry appears (and J.5's plot).
    made = {}

    def new_subproject():
        made["sp"] = p.create_subproject("Teller Shorts")
        p.save_project(str(path))
    d, _ = step("a new subproject", new_subproject,
                {proj, side + "plots.json", side + "studios.json"}, ("subprojects/",))
    new = made["sp"].id
    assert d.added == sorted([side + "studios.json", f"subprojects/{new}/subproject.json"])
    entry = json.loads(studio_store.path(p).read_text())["studios"][new]
    assert entry["own"] is True and sps.of(p, new).scenes == []

    # Give it a Studio of its own on a novella from before, and its Undo.
    want_file = _unstamped(path)
    snap = own.snapshot(p, FALL)

    def give():
        sps.give_own(p, FALL)
        p.save_project(str(path))
    step("Give it a Studio of its own", give,
         {proj, side + "studios.json", f"subprojects/{FALL}/subproject.json"})
    assert sorted(c.id for c in sps.of(p, FALL).scenes) == [B[2], B[3]]

    def give_undo():
        assert own.put_back(p, FALL, snap)
        p.save_project(str(path))
    step("its Undo", give_undo, {proj, side + "studios.json", f"subprojects/{FALL}/subproject.json"})
    assert _unstamped(path) == want_file                         # the project file as it was
    assert sps.state(p, FALL) == sps.SHARES

    # Pull from chapter from another subproject: only "sources".
    def pull():
        _s, card = sps.find_card(p, B[6])
        assert studio_sources.chosen(p, card, "f1", None)
    step("Pull from chapter from another subproject", pull, {side + "studios.json"})
    assert json.loads(studio_store.path(p).read_text())["sources"][B[6]] == \
        {"scope": FALL, "chapter": "f1"}

    # Make the video series, and its Undo.
    before_make = fc.snapshot(path.parent, unstamped=True)
    undo_want = json.loads(studio_store.path(p).read_text())
    series = {}

    def make():
        series["r"] = ss.make(p, ss.plan(p, None, "Harbour Videos"))
        p.save_project(str(path))
    step("Make the video series", make,
         {proj, side + "kind.json", side + "plots.json", side + "studios.json"}, ("subprojects/",))
    sid = series["r"].sid
    assert pk.kind_of(p, sid) == ss.SERIES_KIND and sps.state(p, sid) == sps.OWN

    def make_undo():
        done_, _said = ss.undo(p, series["r"], project_file=str(path))
        assert done_
    step("its Undo (series)", make_undo,
         {proj, side + "kind.json", side + "plots.json", side + "studios.json"}, ("subprojects/",))
    after_undo = fc.snapshot(path.parent, unstamped=True)
    studios_file = side + "studios.json"
    assert {k: v for k, v in after_undo.items() if k != studios_file} == \
        {k: v for k, v in before_make.items() if k != studios_file}
    # studios.json: what the make put in is taken out; an empty "cards" is
    # left where there was none (a save came between; read as no pins).
    left = json.loads(studio_store.path(p).read_text())
    if left.get("cards") == {}:
        left.pop("cards")
    assert left == undo_want
    assert p.get_subproject(sid) is None

    # Bring in… ▸ Copy, a copy changed, the copy deleted, the original deleted.
    copied = {}

    def copy():
        copied["r"] = sc.copy_in(p, "main", [B[1]], new)
        p.save_project(str(path))
    step("Bring in… ▸ Copy", copy, {proj, side + "studios.json", f"subprojects/{new}/subproject.json"})
    the_copy = copied["r"].cards[0]
    _s, original = sps.find_card(p, B[1])
    shared_clip = Path(original.clips[0].file_path)
    assert the_copy.clips[0].file_path == str(shared_clip)           # shared, never duplicated
    orig_bytes = shared_clip.read_bytes()
    own_clip = f"{STUDIO_FOLDER}scenes/{the_copy.id}/{shared_clip.name}"

    def change_copy():
        out = sc.own_before_change(p, the_copy, shared_clip)
        assert out != shared_clip and out.exists()
        out.write_bytes(b"CHANGED")                                  # the fake editor
        assert sc.own_before_change(p, the_copy, out) == out         # its own now: in place
        p.save_project(str(path))
    step("a copy changed", change_copy, {proj}, studio=[own_clip])
    assert shared_clip.read_bytes() == orig_bytes and original.clips[0].file_path == str(shared_clip)

    step("the copy deleted", lambda: (_delete(p, the_copy.id), p.save_project(str(path))),
         {proj, f"subprojects/{new}/subproject.json"}, studio=[own_clip])
    step("the original deleted", lambda: (_delete(p, B[1]), p.save_project(str(path))),
         {proj}, studio=[f"{STUDIO_FOLDER}scenes/{B[1]}/clip_1.mp4"])

    # Bring in… ▸ Link, the owner's card changed and deleted, the link removed.
    step("Bring in… ▸ Link", lambda: sl.link(p, new, None, [B[4]]), {side + "studios.json"})
    assert [c.id for _o, c in sl.linked(p, new)] == [B[4]]

    def owner_changed():
        _s, card = sps.find_card(p, B[4])
        card.name = "The return, again"
        p.save_project(str(path))
    step("the owner's card changed", owner_changed, {proj})
    assert [c.name for _o, c in sl.linked(p, new)] == ["The return, again"]
    step("the owner's card deleted", lambda: (_delete(p, B[4]), p.save_project(str(path))),
         {proj}, studio=[f"{STUDIO_FOLDER}scenes/{B[4]}/clip_1.mp4"])
    assert sl.linked(p, new) == [] and sl.gone(p, new) == 1
    step("the link removed", lambda: sl.unlink(p, new, "main"), {side + "studios.json"})

    # A part with cards moved to another subproject, and its Undo.
    moved = {}

    def move():
        moved["r"] = cm.move_chapters(p, [(FALL, "f1")], new, project_file=str(path))
        assert moved["r"] is not None
    step("a part with cards moved", move, {proj}, ("subprojects/",))
    assert sps.find_card(p, B[2])[0] == new                         # its card followed (danger 11)

    def move_undo():
        cm.undo(p, moved["r"], project_file=str(path))
    step("its Undo (move)", move_undo, {proj}, ("subprojects/",))
    assert sps.find_card(p, B[2])[0] == "main"

    # A subproject with a Studio of its own dropped.
    step("The Fall given its own again", give,
         {proj, side + "studios.json", f"subprojects/{FALL}/subproject.json"})
    step("a subproject with its own Studio dropped",
         lambda: p.delete_subproject(FALL, project_file=str(path)), {proj}, ("subprojects/",))
    assert sps.find_card(p, B[2])[0] == "main" and sps.find_card(p, B[3])[0] == "main"
    assert FALL in json.loads(studio_store.path(p).read_text())["studios"]   # its entry kept

    # A checkpoint made without the Video Studio, and restored.
    ckpt = {}

    def checkpoint():
        ckpt["k"] = pc.create_checkpoint(path.parent, "sweep", include_video_studio=False)
    step("a checkpoint without the Video Studio", checkpoint, (), ("_checkpoints/",))
    kept = _unstamped(path)

    def restore():
        nonlocal p
        _s, card = sps.find_card(p, B[3])
        card.name = "Changed after the checkpoint"
        p.save_project(str(path))
        pc.restore_checkpoint(path.parent, ckpt["k"], backup_current=False)
        p = _load(path)
    step("its restore", restore, {"_checkpoint_meta.json"}, ("_checkpoints/",))
    assert _unstamped(path) == kept
    assert sps.find_card(p, B[3])[1].name == "The call"
    assert len(done) == 20


# ── Step 4: the older code opens the result ────────────────────────────

def _old_code(tmp_path):
    made = json.loads((BEFORE / "made.json").read_text())
    old = tmp_path / "old"
    old.mkdir()
    try:
        archive = subprocess.run(["git", "-C", str(ROOT), "archive", made["commit"], "src"],
                                 capture_output=True, check=True).stdout
    except Exception as e:                      # no git here: nothing to compare with
        pytest.skip(f"git archive not available: {e}")
    subprocess.run(["tar", "-x", "-C", str(old)], input=archive, check=True)
    return old


def _in_old_code(old, tmp_path, code, *args):
    run = subprocess.run([sys.executable, "-c", "import sys, json; sys.path.insert(0, sys.argv[1]);"
                          "from src.models.project import WriterProject;" + code,
                          str(old), *map(str, args)],
                         capture_output=True, text=True, cwd=str(tmp_path),
                         env={**os.environ, "PYTHONPATH": ""})
    assert run.returncode == 0, run.stderr[-2000:]
    return run.stdout


def _every_feature(tmp_path):
    """The hybrid from before with every phase B thing it can hold at once:
    a new subproject (its own Studio), The Fall given its own, a source
    noted, the video series made, a copy, a link and the offer hidden."""
    from src.data import studio_cards as sc
    from src.data import studio_links as sl
    from src.data import studio_series as ss
    from src.data import studio_sources
    path = _copy(tmp_path)
    p = _load(path)
    _files_real(p, path)
    p.save_project(str(path))
    new = p.create_subproject("Teller Shorts").id
    p.save_project(str(path))
    sps.give_own(p, FALL)
    p.save_project(str(path))
    _s, loose = sps.find_card(p, B[6])
    studio_sources.chosen(p, loose, "f1", None)
    r = ss.make(p, ss.plan(p, ["r1"], "Harbour Videos"))
    p.save_project(str(path))
    sc.copy_in(p, FALL, [B[2]], new)
    sl.link(p, new, None, [B[1]])
    studio_store.change(p, lambda d: d.__setitem__("offer", {"hidden": True}))
    p.save_project(str(path))
    return path, _load(path), new, r.sid


def test_a_project_using_every_phase_b_feature_opens_in_the_older_code_and_comes_back(tmp_path,
                                                                                      capsys):
    old = _old_code(tmp_path)
    path, p, new, series = _every_feature(tmp_path)
    where = _ids_by_studio(p)
    assert {where[B[2]], where[B[4]]} == {FALL, series} and new in where.values()
    _safe(path, capsys)
    out = _in_old_code(old, tmp_path, "p = WriterProject.load_project(sys.argv[2]);"
                       "print(json.dumps(sorted(s.id for s in p.video_studio.scenes)));"
                       "p.save_project(sys.argv[2])", path)
    on_its_board = json.loads(out.strip().splitlines()[-1])
    assert on_its_board == sorted(where)                         # every card on the one board
    q = _load(path)
    assert _ids_by_studio(q) == where                            # each in the Studio it was in
    _nothing_lost(q, path)
    _safe(path, capsys)


def test_a_novel_saved_now_is_byte_for_byte_what_the_older_code_saves(tmp_path):
    """The Novels from before, opened and saved once by the code from before
    and once by this code: every file in the folder the same (but the time
    stamp, the folder's name and a chapter backup's second). The hybrid: the
    same but for the subprojects' recovery copies, where phase J's plot copy
    (J.5, older than phase B) is the only difference: no ``"studio"``."""
    old = _old_code(tmp_path)

    def files(folder):
        out = {}
        for q in sorted(folder.rglob("*")):
            if q.is_file():
                key = re.sub(r"backup_\d{8}_\d{6}", "backup_<time>", str(q.relative_to(folder)))
                out.setdefault(key, []).append(
                    _unstamped(q).replace(str(folder).encode(), b"<folder>"))
        return {k: sorted(v) for k, v in out.items()}

    for name in ("novel_studio", "novel_no_studio", "hybrid_studio"):
        then = _copy(tmp_path / "then", name)
        now = _copy(tmp_path / "now", name)
        _in_old_code(old, tmp_path, "p = WriterProject.load_project(sys.argv[2]);"
                     "p.save_project(sys.argv[2])", then)
        _load(now).save_project(str(now))
        a, b = files(then.parent), files(now.parent)
        differ = sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k))
        if name != "hybrid_studio":
            assert differ == [], name
            continue
        assert differ and all(k.startswith("subprojects/") and k.endswith("/subproject.json")
                              for k in differ), differ
        for k in differ:
            mine = json.loads(b[k][0])
            assert "studio" not in mine
            for j5 in ("plot_shared", "plot"):
                mine.pop(j5, None)
            assert mine == json.loads(a[k][0]), k


# ── Step 5: the new file lost ──────────────────────────────────────────

def test_the_studios_file_deleted_then_unreadable_loses_no_card(tmp_path):
    from src.video_studio.models import Scene
    path = _copy(tmp_path)
    p = _load(path)
    sps.give_own(p, FALL)
    sps.of(p, FALL).add_scene(Scene(id="scene_fall_loose", name="Placed by name"))
    p.save_project(str(path))
    where = _ids_by_studio(p)
    f = studio_store.path(p)
    told = []
    safe_store.set_notifier(told.append)

    f.unlink()                                                    # deleted
    q = _load(path)
    assert _ids_by_studio(q) == where                             # every card, in its Studio
    assert len(told) == 1 and "recovery copy: The Fall" in told[0]
    assert _ids_by_studio(_load(path)) == where                   # opened again, still missing:
    assert len(told) == 1                                         # said once (B.11 (a), 17 Dec)
    q.save_project(str(path))
    assert f.exists()

    told.clear()
    f.write_text("{ not json")                                   # unreadable
    q = _load(path)
    assert _ids_by_studio(q) == where
    aside = [x for x in path.parent.iterdir() if x.name.startswith(f.name + ".unreadable")]
    assert len(aside) == 1 and aside[0].read_bytes() == b"{ not json"
    # One box (B.11 (a), mended 17 Dec): the file set aside, and the copies used.
    assert len(told) == 1 and "could not be read" in told[0] and "recovery copy" in told[0]
    told.clear()
    q.save_project(str(path))
    _load(path)
    assert told == []                                             # once: not again after the save
    assert aside[0].read_bytes() == b"{ not json"                 # never saved over
    assert json.loads(f.read_text())["studios"][FALL]["own"] is True
    _nothing_lost(_load(path), path)


# ── Step 6: the safety check counts what phase B stores ────────────────

def test_the_safety_check_counts_links_copies_sources_and_the_offer(tmp_path, capsys):
    path, _p, _new, _series = _every_feature(tmp_path)
    out = _safe(path, capsys)
    line = next(l for l in out.splitlines() if "studios.json: " in l)
    for want in ("Studio(s) of their own", "1 card link(s) in 1 Studio(s)", "1 copied card(s)",
                 "card(s) reading another part", "the video series offer hidden"):
        assert want in line, line
    assert "Teller" not in line and "scene_" not in line          # counts only, no names
    assert "every card in one Studio" in out


# ── Step 1: from before, unchanged, in a real window ───────────────────

@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


@pytest.fixture
def main_window(app, monkeypatch):
    import pwd
    if Path.home() == Path(pwd.getpwuid(os.getuid()).pw_dir):
        pytest.skip("needs HOME set to a scratch folder (the main window reads settings)")
    from PyQt6.QtWidgets import QMessageBox, QToolTip
    for name in ("information", "warning", "critical", "question"):
        monkeypatch.setattr(QMessageBox, name, staticmethod(
            lambda *a, **k: QMessageBox.StandardButton.No))
    from src.ui import screen_groups as sg
    from src.ui.main_window import MainWindow
    look = (app.styleSheet(), app.font(), app.palette(), QToolTip.palette())
    monkeypatch.setattr(MainWindow, "_startup_load_project", lambda self: None)
    monkeypatch.setattr(MainWindow, "_confirm_unsaved_changes", lambda self: True)
    win = MainWindow()
    win.resize(1440, 900)
    win.show()
    app.processEvents()
    yield win
    sg.bring_all_back(win)
    for timer in ("_autosave_timer", "_video_studio_autosave_timer"):
        try:
            getattr(win, timer).stop()
        except Exception:
            pass
    from src.ui import background
    background.wait_all(10000)
    win.hide()
    win.deleteLater()
    app.processEvents()
    app.setStyleSheet(look[0])                   # the app's look put back
    app.setFont(look[1])
    app.setPalette(look[2])
    QToolTip.setPalette(look[3])


def _names(app, folder):
    """The files under a project's folder once background work is done; a
    safe write's temporary file (``.<name>.<random>.tmp``) is not one."""
    from src.ui import background
    background.wait_all(10000)
    app.processEvents()
    return {k: v for k, v in fc.snapshot(folder, unstamped=True).items()
            if not (Path(k).name.startswith(".") and k.endswith(".tmp"))}


def _tour(app, win, p):
    """Visit the Studio in both views, in every subproject and back."""
    from src.ui import screen_groups as sg
    from src.ui.video_studio import studio_view
    sw = win.video_studio_widget
    sg.show(win, sw)
    for scope in [sp.id for sp in p.subprojects] + [None]:
        win.manuscript_editor.switch_subproject(scope)
        app.processEvents()
        for view in (studio_view.BOARD, studio_view.STUDIO):
            sw.view_switch.setCurrentIndex(view)
            app.processEvents()
    win._flush_video_studio_autosave()


@pytest.mark.parametrize("name", ["novel_studio", "hybrid_studio", "novel_no_studio"])
def test_a_project_from_before_opens_looks_and_saves_unchanged(app, main_window, tmp_path, name):
    win = main_window
    path = _copy(tmp_path, name)
    stored = json.loads(path.read_text())["video_studio"]
    texts = {(s, c.id): c.content for s, ms in _load(path).iter_manuscripts() for c in ms.chapters}
    win.current_project = p = _load(path)
    win._load_project_into_ui()
    from src.ui import background as _bg; _bg.wait_all(10000)   # its summary is made (E.11)
    app.processEvents()
    _tour(app, win, p)
    win._save_to_path(str(path))
    if stored is not None:                       # the Studio as it was, its part last worked on too
        assert json.loads(path.read_text())["video_studio"] == stored
    assert {(s, c.id): c.content for s, ms in _load(path).iter_manuscripts()
            for c in ms.chapters} == texts
    settled, folder = _unstamped(path), _names(app, path.parent)
    win.current_project = p = _load(path)        # reopen, look, save
    win._load_project_into_ui()
    from src.ui import background as _bg; _bg.wait_all(10000)   # its summary is made (E.11)
    app.processEvents()
    _tour(app, win, p)
    win._save_to_path(str(path))
    assert _unstamped(path) == settled
    d = fc.diff(folder, _names(app, path.parent))
    assert not d.removed and not d.changed
    assert all(a.endswith(".readiness.json") for a in d.added), d   # Revise's results (8.1b) only
    assert not list(path.parent.glob("*.studios.json"))
    for sp in p.subprojects:
        assert "studio" not in json.loads(
            (path.parent / "subprojects" / sp.id / "subproject.json").read_text())


# ── Step 9 and the style: no large file grew beyond call lines ─────────

B_UI = ("studio_follow", "studio_place", "studio_own_ui", "studio_words", "studio_series_ui",
        "video_studio/part_choices", "video_studio/bring_in_ui", "video_studio/linked_cards_ui")


def test_every_phase_b_screen_module_is_under_the_colour_guard():
    hexes = re.compile(r"#[0-9a-fA-F]{6}\b|['\":\s]#[0-9a-fA-F]{3}\b")
    for name in B_UI:
        f = ROOT / "src" / "ui" / f"{name}.py"
        assert f.exists(), name
        assert not [l for l in f.read_text().splitlines()
                    if hexes.search(l) and not l.lstrip().startswith("#")], name


def test_no_phase_b_module_is_a_large_file():
    for name in B_UI + ("../models/subproject_studios", "../data/studio_store",
                        "../data/studio_sources", "../data/studio_series", "../data/studio_cards",
                        "../data/studio_links", "../ai/studio_context"):
        f = (ROOT / "src" / "ui" / f"{name}.py").resolve()
        assert len(f.read_text().splitlines()) < 3000, name


# ── Step 8: B.2's capability line no piece tried on screen ─────────────

def test_save_and_load_a_storyboard_in_a_studio_of_its_own(app, main_window, tmp_path,
                                                           monkeypatch):
    """Save storyboard from The Fall's own Studio, change a card, Load it
    back: The Fall's Studio is the file's, every other Studio as it was,
    nothing lost, the Studio's folder untouched. (A board saved from
    another Studio: the next test.)"""
    from PyQt6.QtWidgets import QFileDialog, QMessageBox
    win = main_window
    path = _copy(tmp_path)
    p = _load(path)
    sps.give_own(p, FALL)
    p.save_project(str(path))
    win.current_project = p = _load(path)
    win._load_project_into_ui()
    from src.ui import background as _bg; _bg.wait_all(10000)   # its summary is made (E.11)
    app.processEvents()
    win.manuscript_editor.switch_subproject(FALL)
    app.processEvents()
    sw = win.video_studio_widget
    board = tmp_path / "fall_storyboard.json"
    monkeypatch.setattr(QFileDialog, "getSaveFileName", staticmethod(lambda *a, **k: (str(board), "")))
    monkeypatch.setattr(QFileDialog, "getOpenFileName", staticmethod(lambda *a, **k: (str(board), "")))
    monkeypatch.setattr(QMessageBox, "question", staticmethod(
        lambda *a, **k: QMessageBox.StandardButton.Yes))
    sw._save_storyboard()
    assert sorted(c["id"] for c in json.loads(board.read_text())["scenes"]) == [B[2], B[3]]
    others = {s: [c.id for c in st.scenes] for s, st in sps.every(p) if s != FALL}
    sps.of(p, FALL).scenes[0].name = "Renamed before the load"
    studio_folder = fc.snapshot(path.with_name(path.stem + "_video_studio"))
    sw._load_storyboard()
    app.processEvents()
    assert p.video_studio is sps.of(p, FALL) and sw._canvas._studio is p.video_studio
    assert [c.name for c in sps.of(p, FALL).scenes] == ["The tide comes in", "The call"]
    assert {s: [c.id for c in st.scenes] for s, st in sps.every(p) if s != FALL} == others
    win._flush_video_studio_autosave()
    win._save_to_path(str(path))
    _nothing_lost(p, path)
    assert _ids_by_studio(_load(path)) == _ids_by_studio(p)
    assert fc.snapshot(path.with_name(path.stem + "_video_studio")) == studio_folder


def test_a_board_from_another_studio_loads_as_copies(app, main_window, tmp_path, monkeypatch,
                                                     capsys):
    """B.11 (b), fixed 17 Dec: Save storyboard from The Fall's own Studio,
    Load it into The Return's: the cards come in as copies with new ids,
    the status line says so, no card is in two Studios after the save and
    at the next open, the safety check says safe and the Studio's folder
    is untouched."""
    from PyQt6.QtWidgets import QFileDialog, QMessageBox
    win = main_window
    path = _copy(tmp_path)
    p = _load(path)
    sps.give_own(p, FALL)
    sps.give_own(p, RETURN)
    p.save_project(str(path))
    win.current_project = p = _load(path)
    win._load_project_into_ui()
    from src.ui import background as _bg; _bg.wait_all(10000)   # its summary is made (E.11)
    app.processEvents()
    win.manuscript_editor.switch_subproject(FALL)
    app.processEvents()
    sw = win.video_studio_widget
    board = tmp_path / "fall_storyboard.json"
    monkeypatch.setattr(QFileDialog, "getSaveFileName", staticmethod(lambda *a, **k: (str(board), "")))
    monkeypatch.setattr(QFileDialog, "getOpenFileName", staticmethod(lambda *a, **k: (str(board), "")))
    monkeypatch.setattr(QMessageBox, "question", staticmethod(
        lambda *a, **k: QMessageBox.StandardButton.Yes))
    said = []
    monkeypatch.setattr(sw, "_update_status", lambda text: said.append(text))
    sw._save_storyboard()
    win.manuscript_editor.switch_subproject(RETURN)
    app.processEvents()
    studio_folder = fc.snapshot(path.with_name(path.stem + "_video_studio"))
    sw._load_storyboard()
    app.processEvents()
    ret = sps.of(p, RETURN)
    assert p.video_studio is ret and sw._canvas._studio is ret
    assert len(ret.scenes) == 2 and not {c.id for c in ret.scenes} & {B[2], B[3]}
    assert sorted(c.id for c in sps.of(p, FALL).scenes) == [B[2], B[3]]
    assert "copies with new ids" in said[-1]
    win._flush_video_studio_autosave()
    win._save_to_path(str(path))
    _nothing_lost(p, path)
    assert _ids_by_studio(_load(path)) == _ids_by_studio(p)
    assert "two Studios" not in _safe(path, capsys)
    assert fc.snapshot(path.with_name(path.stem + "_video_studio")) == studio_folder
