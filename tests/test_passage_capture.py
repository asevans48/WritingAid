"""A.46 (5 Dec): work on a passage kept as training data, and the finder
measured on the forty requests. No model is run."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import drafting_project as dp  # noqa: E402

from src.ai import passage_capture as cap, passage_work as pw  # noqa: E402
from src.data.rephrase_database import RephraseDatabase  # noqa: E402

AGE = dp.PLANTED[7]["faulted"]
V = [AGE.replace("I have never felt", "I never felt"),
     AGE.replace(", though I was but a lad of fourteen myself, and", "; I was but a lad myself, "
                 "and"),
     AGE.replace("was little better than a hell upon the seas", "was no better than a hell "
                 "upon the seas")]


def _rows(db):
    with db._conn() as c:
        return [dict(r) for r in c.execute("SELECT * FROM rephrases ORDER BY id").fetchall()]


def _kv(db, row):
    return db._parse_notes_kv(row["notes"])


def _result(kind="rephrase"):
    ref = type("R", (), {"text": AGE, "start": 0, "end": len(AGE)})()
    res = pw.Result(kind=kind, ref=ref, request="REQUEST: rephrase this. Ask Ransome.")
    res.versions = [pw.Version(text=v, request=res.request) for v in V]
    res.dropped = [pw.Version(text=AGE.replace("pity", "Pity Mr Smith"), why="introduces",
                              request=res.request)]
    return res


@pytest.fixture
def made(tmp_path):
    p = dp.build(tmp_path, faulted=True)
    return p, p.manuscript.chapters[4], RephraseDatabase(tmp_path / "ratings.db")


def test_nothing_is_kept_with_collection_off(made):
    p, ch, db = made
    assert not cap.enabled()
    res = _result()
    assert cap.shown(p, ch, res, db=db) == 0 and cap.picked(p, ch, res, 1, db=db) == 0
    assert _rows(db) == []


def test_three_shown_one_used_and_a_dropped_one(made):
    p, ch, db = made
    res = _result()
    assert cap.shown(p, ch, res, label="your selection", model="m", tier="mid", db=db,
                     force=True) == 1
    assert cap.picked(p, ch, res, 1, db=db, force=True) == 3
    rows = _rows(db)
    kinds = [_kv(db, r)["kind"] for r in rows]
    assert kinds == ["failed", "not_used", "used", "not_used"]
    assert len({r["source_text"] for r in rows}) == 1                  # one request
    assert all(r["rating"] == "neutral" and r["source_type"] == "rephrase" for r in rows)
    assert [r["accepted"] for r in rows] == [0, 0, 1, 0]
    assert cap.picked(p, ch, res, 0, db=db, force=True) == 0             # once per result


def test_a_revision_is_long_form(made):
    p, ch, db = made
    res = _result("revise")
    cap.picked(p, ch, res, None, db=db, force=True)
    rows = _rows(db)
    assert {r["source_type"] for r in rows} == {"long_form"}
    assert {_kv(db, r)["kind"] for r in rows} == {"not_used"}


def test_a_private_term_is_redacted(made, monkeypatch):
    from src.ai import privacy
    p, ch, db = made
    monkeypatch.setattr(privacy, "terms", lambda project: ["Ransome", "half-witted"])
    res = _result()
    cap.shown(p, ch, res, db=db, force=True)
    cap.picked(p, ch, res, 0, db=db, force=True)
    for r in _rows(db):
        assert "Ransome" not in r["source_text"] and "half-witted" not in r["output_text"]


def test_a_project_that_keeps_its_ratings_is_not_learned_from_elsewhere(made):
    from src.ai import voice_examples
    from src.data import ratings_privacy
    p, ch, db = made
    res = _result()
    cap.picked(p, ch, res, 0, db=db, force=True)
    row = next(r for r in _rows(db) if _kv(db, r)["kind"] == "used")
    assert voice_examples.lent_filter("/elsewhere/Other.writerproj")(row)
    assert ratings_privacy.set_private(p.project_path, True)
    assert not voice_examples.lent_filter("/elsewhere/Other.writerproj")(row)


# ── In the open draft: accept, put back, rewrite ─────────────────────

@pytest.fixture
def in_place(app_qt, tmp_path, monkeypatch):
    """The A.44 path with collection on and a scratch ratings store."""
    from src.ai import revise_capture, revise_session as rs
    from src.ui import passage_chat
    from src.ui.manuscript_editor import ChapterEditor
    from src.utils.proofing import LanguageToolEngine
    monkeypatch.setattr(LanguageToolEngine, "ensure_started", lambda self: False)
    rs.forget_stores()
    db = RephraseDatabase(tmp_path / "ratings.db")
    for mod in (cap, revise_capture):
        monkeypatch.setattr(mod, "enabled", lambda: True)
        monkeypatch.setattr(mod, "_db", lambda d=None: db)
    p = dp.build(tmp_path, faulted=True)
    ch = p.manuscript.chapters[4]
    ce = ChapterEditor(ch, project=p)

    class Fake:
        model_name = "fake-model"

        def __init__(self):
            self.replies = ["\n\n".join(f"=== VERSION {i + 1} ===\n{t}" for i, t in
                                        enumerate(V))]

        def generate_text(self, prompt, system_prompt="", **k):
            return self.replies.pop(0) if self.replies else ""
    monkeypatch.setattr(passage_chat, "_llm", lambda mw, kind: Fake())
    monkeypatch.setattr(passage_chat, "_tier", lambda llm: "mid")
    monkeypatch.setattr(passage_chat, "_background", lambda mw, fn, done: done(fn()))
    from test_passage_changes import Stand
    mw = Stand(ce, p)
    yield mw, ce, ch, p, db
    from src.ui import passage_hand
    passage_hand.let_go(mw)
    ce.close()
    ce.deleteLater()
    app_qt.processEvents()
    rs.forget_stores()


@pytest.fixture(scope="module")
def app_qt():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def _use(mw, app, ce, label):
    from test_passage_changes import _follow, _select
    _select(ce, "I have never felt such pity for any one")
    mw._handle_chat_message("rephrase this", "chapter_focus")
    app.processEvents()
    return _follow(mw, app, label)


@pytest.mark.parametrize("how,kind", [("Accept", "accepted"), ("Put back", "put_back")])
def test_accept_and_put_back_give_their_rows_none_rated(in_place, app_qt, how, kind):
    from test_passage_changes import _follow
    mw, ce, ch, p, db = in_place
    _use(mw, app_qt, ce, "Use 2")
    _follow(mw, app_qt, how)
    rows = _rows(db)
    shown = [_kv(db, r)["kind"] for r in rows if _kv(db, r).get("passage")]
    assert sorted(shown) == ["not_used", "not_used", "used"]
    decided = [r for r in rows if _kv(db, r).get("kind") == "revision_change"]
    assert len(decided) == 1 and _kv(db, decided[0])["how"] == kind
    assert decided[0]["source_type"] == "rephrase"
    assert "THE PASSAGE (rephrase this)" in decided[0]["source_text"]
    assert all(r["rating"] == "neutral" for r in rows)


def test_a_rewrite_is_one_draft_revision_row_updated_in_place(in_place, app_qt):
    from src.ai import revise_capture
    from src.ui import passage_changes
    from test_passage_changes import Window
    mw, ce, ch, p, db = in_place
    _use(mw, app_qt, ce, "Use 1")
    ids = [c.id for c in ce._revise_marks[0].changes if c.open]
    passage_changes.decide(mw, ce.editor, ids, "rewrite", window_factory=Window)
    rows = _rows(db)
    mine = [r for r in rows if r["source_type"] == "draft_revision"]
    assert len(mine) == 1 and mine[0]["output_text"] == "I pitied him."
    s = ce._revise_marks[1] if ce._revise_marks else None
    from src.ai import revise_session as rs
    s = rs.for_draft(p, ch.id, ch.active_revision_number)
    ch_ = s.change_list()[0]
    ch_.anchor = "I pitied him greatly."
    revise_capture.settle(p, s, ch_, "rewritten")
    again = [r for r in _rows(db) if r["source_type"] == "draft_revision"]
    assert len(again) == 1 and again[0]["output_text"] == "I pitied him greatly."


def test_a_chats_propose_change_now_gives_its_row(in_place, app_qt):
    from src.ui import chat_confirm, revise_tools_ui as rtu
    mw, ce, ch, p, db = in_place
    mw._chat_worker = type("W", (), {"message": "fix his age", "llm": None})()
    good = {"chapter": "5", "quote": "though I was but a lad of fourteen myself",
            "new": "though I was but a lad myself", "note": "his age agrees with his page"}
    rtu.take(mw, f"<propose_change>{json.dumps(good)}</propose_change>")
    app_qt.processEvents()
    pending = chat_confirm._pending(mw.chat_widget)
    chat_confirm.on_link(mw.chat_widget, f"confirm:{len(pending) - 1}:yes")
    app_qt.processEvents()
    pending = chat_confirm._pending(mw.chat_widget)
    chat_confirm.on_link(mw.chat_widget, f"confirm:{len(pending) - 1}:0")        # Accept
    rows = [r for r in _rows(db) if _kv(db, r).get("kind") == "revision_change"]
    assert len(rows) == 1 and _kv(db, rows[0])["how"] == "accepted"
    assert rows[0]["source_text"].startswith("The writer: fix his age")
    assert "THE CHANGE PROPOSED" in rows[0]["source_text"]


def test_with_collection_off_the_session_file_holds_no_request(tmp_path, app_qt, monkeypatch):
    from src.ai import revise_session as rs
    from src.ui import passage_chat
    from src.ui.manuscript_editor import ChapterEditor
    from src.utils.proofing import LanguageToolEngine
    from test_passage_changes import Stand, _follow, _select
    monkeypatch.setattr(LanguageToolEngine, "ensure_started", lambda self: False)
    rs.forget_stores()
    p = dp.build(tmp_path, faulted=True)
    ch = p.manuscript.chapters[4]
    ce = ChapterEditor(ch, project=p)
    reply = "\n\n".join(f"=== VERSION {i + 1} ===\n{t}" for i, t in enumerate(V))
    monkeypatch.setattr(passage_chat, "_llm", lambda mw, kind: type(
        "F", (), {"generate_text": lambda self, *a, **k: reply})())
    monkeypatch.setattr(passage_chat, "_background", lambda mw, fn, done: done(fn()))
    mw = Stand(ce, p)
    try:
        _select(ce, "I have never felt such pity for any one")
        mw._handle_chat_message("rephrase this", "chapter_focus")
        app_qt.processEvents()
        _follow(mw, app_qt, "Use 1")
        data = json.loads((tmp_path / "Shaws.revising.json").read_text())
        assert data["sessions"][-1]["capture"] == {}
    finally:
        from src.ui import passage_hand
        passage_hand.let_go(mw)
        ce.close()
        ce.deleteLater()
        app_qt.processEvents()
        rs.forget_stores()


# ── The finder on the forty requests ─────────────────────────────────

def test_the_forty_requests_none_wrong_while_sure(tmp_path):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
    import measure_passage as mp
    p = dp.build(tmp_path, faulted=True)
    out = mp.finding(p, p.manuscript.chapters[4], dp.FINDING)
    assert len(out["rows"]) == 40 and out["wrong"] == []
    for kind in ("selection", "quote", "place"):
        assert out["by_kind"][kind] == {"right": 10}, kind
    d = out["by_kind"]["description"]
    assert d.get("right", 0) >= 8 and d.get("wrong", 0) == 0
    assert out["constants"] == {"MARGIN": 1.35, "LEAST_SCORE": 3.0, "LEAST_TERMS": 2}


def test_the_scripts_fake_run_writes_its_figures(tmp_path):
    root = Path(__file__).resolve().parents[1]
    out = tmp_path / "fake.json"
    r = subprocess.run([sys.executable, str(root / "scripts" / "measure_passage.py"), "--fake",
                        "--clean", "1", "--out", str(out)], capture_output=True, text=True,
                       timeout=600, env={**__import__("os").environ, "HOME": str(tmp_path)})
    assert r.returncode == 0, r.stderr[-2000:]
    data = json.loads(out.read_text())
    assert set(data) >= {"finding", "model_find", "kinds"}
    assert set(data["kinds"]["table"]) == {"rephrase", "revise", "suggest"}
    for v in data["kinds"]["table"].values():
        assert {"offered", "left_out", "hands_off_broken", "seconds_mean"} <= set(v)
        assert v["hands_off_broken"] == 0


def test_the_model_finding_scorer_takes_words_from_inside_a_paragraph():
    """Gemma quotes from inside the paragraph, or keeps its opening
    quotation mark; both are that paragraph (5 Dec: 6 of 10 were scored
    'none' before)."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
    import measure_passage as mp
    t = "First one here.\n\n“Read that,” said he, and put the letter down.\n\nLast."
    paras = mp._paras(t)
    assert mp._where("“Read that,” said he, and put the", t, paras) == paras[1]
    assert mp._where('"Read that," said he, and put', t, paras) == paras[1]
    assert mp._where("said he, and put the letter down", t, paras) == paras[1]
    assert mp._where("NONE", t, paras) is None
    assert mp._where("Last.", t, paras) is None          # too short to be sure of
