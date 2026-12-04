"""A.20 (4 Dec): the drafting session kept beside the project. No model."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import drafting_project as dp  # noqa: E402

from src.ai import draft_session as ds  # noqa: E402


def _ch7(p):
    return p.manuscript.chapters[6]


def test_a_project_that_never_drafted_has_no_file(tmp_path):
    p = dp.build(tmp_path)
    s = ds.Sessions(p.project_path)
    assert not s.save() and not ds.path_for(p.project_path).exists()
    assert s.path.name == "Shaws.drafting.json"


def test_saved_and_read_back_at_every_stage(tmp_path):
    p = dp.build(tmp_path)
    store = ds.Sessions(p.project_path)
    s = store.start(p, _ch7(p), chat_id="chat1")
    for stage in ds.STAGES[:6]:
        assert s.go_to(stage)
        s.answer("pov", "Whose eyes?", "David Balfour", "pov_character", saved=True)
        assert store.save()
        back = ds.Sessions(p.project_path)
        got = back.for_chapter("ch7")
        assert got is not None and got.stage == stage and got.chat_id == "chat1"
        assert got.answers_by_key() == {"pov": "David Balfour"}
    s.agree_payoff({"turns": "He learns he was sold.", "moment": "Riach says Carolinas."})
    s.agree_outline([{"id": "b1", "text": "He wakes"}])
    s.approve("Write it")
    s.ideas.append({"text": "the lantern", "scope": "chapter", "taken": True})
    assert s.go_to("drafting") and store.save()
    got = ds.Sessions(p.project_path).for_chapter("ch7")
    assert got.stage == "drafting" and got.ideas[0]["taken"] and got.approval["words"] == "Write it"


def test_no_outline_payoff_or_approval_may_not_draft(tmp_path):
    p = dp.build(tmp_path)
    s = ds.Sessions(p.project_path).start(p, _ch7(p))
    ok, why = s.may_draft()
    assert not ok and why == ("I may not draft yet: I need an agreed outline, the payoff and "
                              "your approval first.")
    assert not s.go_to("drafting") and s.stage == "known"
    s.agree_outline([{"id": "b1"}])
    s.agree_payoff({"turns": "x"})
    ok, why = s.may_draft()
    assert not ok and why == "I may not draft yet: I need your approval first."
    s.approve()
    assert s.may_draft() == (True, "") and s.go_to("drafting")


def test_one_session_per_chapter(tmp_path):
    p = dp.build(tmp_path)
    store = ds.Sessions(p.project_path)
    a = store.start(p, _ch7(p))
    assert store.start(p, _ch7(p)) is a
    store.stop(a)
    assert store.start(p, _ch7(p)) is not a


def test_a_changed_plan_sends_the_session_back(tmp_path):
    p = dp.build(tmp_path)
    store = ds.Sessions(p.project_path)
    s = store.start(p, _ch7(p))
    s.agree_payoff({"turns": "x"})
    s.agree_outline([{"id": "b1"}])
    s.approve()
    s.go_to("drafting")
    assert store.changed(p, _ch7(p), s) == ([], "")
    _ch7(p).planning.pov_character = "Mr. Riach"
    what, back = store.changed(p, _ch7(p), s)
    assert what == ["this chapter's plan was changed"] and back == "outline"
    assert s.stage == "outline" and not s.approval and not s.may_draft()[0]


def test_a_changed_earlier_chapter_goes_back_to_the_blocks(tmp_path):
    p = dp.build(tmp_path)
    store = ds.Sessions(p.project_path)
    s = store.start(p, _ch7(p))
    s.go_to("ideas")
    p.manuscript.chapters[2].content += "\n\nA new line."
    what, back = store.changed(p, _ch7(p), s)
    assert back == "blocks" and "an earlier chapter was changed" in what


def test_an_unreadable_file_is_moved_aside_and_said(tmp_path):
    from src.data import safe_store
    told = []
    safe_store.set_notifier(told.append)
    try:
        p = dp.build(tmp_path)
        path = ds.path_for(p.project_path)
        path.write_text("{broken", encoding="utf-8")
        store = ds.Sessions(p.project_path)
        assert store.unreadable and not store.sessions
        assert list(tmp_path.glob("Shaws.drafting.json.unreadable-*"))
        assert told and "could not be read" in told[0]
    finally:
        safe_store.set_notifier(None)


def test_save_as_takes_the_file_along(tmp_path):
    p = dp.build(tmp_path)
    store = ds.Sessions(p.project_path)
    store.start(p, _ch7(p), chat_id="c9")
    store.save()
    new = tmp_path / "Shaws copy.writerproj"
    store.moved_to(str(new))
    assert store.save()
    data = json.loads((tmp_path / "Shaws copy.drafting.json").read_text())
    assert data["sessions"][0]["chat_id"] == "c9"
    assert (tmp_path / "Shaws.drafting.json").exists()          # the old one is left


def test_save_as_onto_an_existing_file_never_writes_over_it(tmp_path):
    p = dp.build(tmp_path)
    store = ds.Sessions(p.project_path)
    store.start(p, _ch7(p))
    other = tmp_path / "Other.drafting.json"
    other.write_text(json.dumps({"version": 1, "sessions": [{"chapter_id": "x"}]}))
    store.moved_to(str(tmp_path / "Other.writerproj"))
    assert [s.chapter_id for s in store.sessions] == ["x"]


def test_the_project_file_is_not_touched(tmp_path):
    p = dp.build(tmp_path)
    before = Path(p.project_path).read_bytes()
    store = ds.Sessions(p.project_path)
    store.start(p, _ch7(p))
    store.save()
    assert Path(p.project_path).read_bytes() == before
