"""A.29 (4 Dec): the changes and the session file. On A.27's chapter; no model."""

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import drafting_project as dp  # noqa: E402

from src.ai import revise_changes as rc, revise_notes as rn, revise_session as rs  # noqa: E402


def _key(s):
    return " ".join(s.split())


def _pair():
    """The faulted chapter is the writer's text; the original is what a good
    revision gives back."""
    return dp.faulted_chapter(), dp.chapter_text(5)


def test_changes_only_in_planted_paragraphs_of_whole_sentences():
    before, after = _pair()
    changes = rc.between(before, after)
    paras_after = re.split(r"\n\s*\n", after)
    where = [next(i for i, p in enumerate(paras_after) if _key(c.new) in _key(p))
             for c in changes]
    assert set(where) == {f["paragraph"] for f in dp.PLANTED}
    # "great" six times: two runs of changed sentences with one kept between
    assert len(changes) == 9 and where.count(28) == 2
    for c in changes:
        assert c.kind == "replace" and c.state == "pending"
        # each change sits inside one planted paragraph
        hits = [i for i, p in enumerate(paras_after) if _key(c.new) in _key(p)]
        assert hits and hits[0] in {f["paragraph"] for f in dp.PLANTED}
        # whole sentences: it starts a sentence and ends one
        assert c.new[0].isupper() or c.new[0] in "“\""
        assert c.new.rstrip()[-1] in ".!?”’\""


def test_two_edits_in_one_sentence_are_one_change():
    before = "He came in. The dog barked loudly at the old man by the door. She left."
    after = "He came in. The dog growled softly at the old man by the gate. She left."
    changes = rc.between(before, after)
    assert len(changes) == 1
    assert changes[0].new == "The dog growled softly at the old man by the gate."


def test_a_cut_and_an_insert_are_their_kinds():
    before = "One. Two is here. Three."
    cut = rc.between(before, "One. Three.")
    assert [c.kind for c in cut] == ["cut"] and cut[0].old == " Two is here." and cut[0].new == ""
    ins = rc.between(before, "One. Two is here. A new line. Three.")
    assert [c.kind for c in ins] == ["insert"] and ins[0].new == " A new line."


def test_rewrapping_is_not_a_change():
    assert rc.between("He went\nto the door. She\nwaited.", "He went to the door. She waited.") == []


def test_found_again_after_typing_above_inside_and_another_put_back():
    before, after = _pair()
    changes = rc.between(before, after)
    text = "The writer added this line.\n\n" + after
    for c in changes:
        assert rc.track(c, text), c.new[:40]
        assert text[c.at:c.at + len(c.anchor)] == c.anchor
    # a word typed inside one change
    c0 = changes[3]
    mid = c0.at + len(c0.anchor) // 2
    sp = text.index(" ", mid)
    text = text[:sp] + " indeed" + text[sp:]
    hit = rc.find(c0, text)
    assert hit and "indeed" in text[hit[0]:hit[1]]
    rc.track(c0, text)
    # another change put back
    text = rc.put_back_text(changes[1], text)
    for c in changes:
        if c is not changes[1]:
            assert rc.find(c, text) is not None, c.new[:40]


def test_a_change_whose_words_were_deleted_is_lost():
    before, after = _pair()
    changes = rc.between(before, after)
    c = changes[2]
    para = next(p for p in re.split(r"\n\s*\n", after) if _key(c.new) in _key(p))
    gone = after.replace(para, "")
    assert rc.find(c, gone) is None
    assert c in rc.lost(changes, gone)


def test_put_back_returns_the_span_and_the_old_words():
    before, after = _pair()
    changes = rc.between(before, after)
    c = changes[0]
    s, e, old = rc.put_back(c, after)
    assert after[s:e] == c.new and old == c.old
    text = after[:s] + old + after[e:]
    assert _key(text[s:s + len(old)]) == _key(c.old)


def test_put_all_back_gives_the_writers_text_and_accept_all_keeps_the_revision():
    before, after = _pair()
    changes = rc.between(before, after)
    text, missing = rc.put_all_back(changes, after)
    assert missing == [] and _key(text) == _key(before)
    assert all(c.state == "put_back" for c in changes)
    changes = rc.between(before, after)
    assert rc.accept_all(changes) == 9 and rc.pending(changes) == []
    assert rc.share(changes, after) > 0


def test_notes_follow_their_changes():
    before, after = _pair()
    notes = rn.from_report(dp.critique_report(), dp.TITLES[4], before)
    spans = [(n.start, n.end, n.id) for n in notes if n.located]
    changes = rc.between(before, after, spans)
    assert sum(1 for c in changes if c.notes) >= 8


# ── The session file ───────────────────────────────────────────────────

def _project(tmp_path):
    return dp.build(tmp_path, faulted=True)


def test_a_project_that_never_revised_has_no_file(tmp_path):
    p = _project(tmp_path)
    st = rs.Sessions(p.project_path)
    assert st.save() is False
    assert not rs.path_for(p.project_path).exists()


def test_the_session_reads_back_at_every_stage(tmp_path):
    p = _project(tmp_path)
    ch = p.manuscript.chapters[4]
    notes = rn.from_report(dp.critique_report(), dp.TITLES[4], ch.content)
    for stage in rs.STAGES[:3] + ("stopped",):
        st = rs.Sessions(p.project_path)
        s = st.start(ch)
        s.set_notes(notes, rn.text_hash(ch.content))
        s.set_changes(rc.between(ch.content, dp.chapter_text(5)))
        s.stage = stage
        assert st.save()
        again = rs.Sessions(p.project_path)
        got = again.get(s.id)
        assert got is not None and got.stage == stage
        assert [n.id for n in got.note_list()] == [n.id for n in notes]
        assert [c.new for c in got.change_list()] == [c.new for c in s.change_list()]
        if stage == "stopped":
            break
        rs.path_for(p.project_path).unlink()


def test_an_unreadable_file_is_set_aside_and_never_written_over(tmp_path):
    p = _project(tmp_path)
    path = rs.path_for(p.project_path)
    path.write_text("{not json", encoding="utf-8")
    st = rs.Sessions(p.project_path)
    assert st.unreadable and st.sessions == []
    st.start(p.manuscript.chapters[4])
    assert st.save() is False
    kept = [f for f in tmp_path.iterdir() if f.name.startswith("Shaws.revising")]
    assert any("{not json" in f.read_text(encoding="utf-8") for f in kept)


def test_the_gate(tmp_path):
    p = _project(tmp_path)
    ch = p.manuscript.chapters[4]
    st = rs.Sessions(p.project_path)
    s = st.start(ch)
    notes = rn.from_report(dp.critique_report(), dp.TITLES[4], ch.content)
    s.set_notes(notes)
    assert not s.may_revise()[0] and not s.go_to("revising")
    lost = next(n for n in notes if n.found == "lost")
    s.set_plan([lost.id])
    s.approve("yes")
    assert not s.may_revise()[0]                       # only a lost note
    found = next(n for n in notes if n.found == "exact")
    s.set_plan([found.id])
    assert not s.may_revise()[0]                       # approval older than the plan
    s.approve("Revise it")
    assert s.may_revise() == (True, "") and s.go_to("revising")
    s.set_plan([found.id, lost.id])
    assert not s.may_revise()[0]


def test_kept_notes_move_into_the_session(tmp_path):
    p = _project(tmp_path)
    rep = dp.critique_report()
    rep.scope_id = None
    try:
        rn.keep(p, rep)
        st = rs.Sessions(p.project_path)
        s = st.start(p.manuscript.chapters[4], project=p)
        assert len(s.note_list()) == 11 and s.notes_hash
        assert s.changed(p.manuscript.chapters[4].content) == {"since_notes": False,
                                                               "since_landed": False}
        assert s.changed("other text")["since_notes"]
    finally:
        rn.forget(p)


def test_save_as_takes_the_file_along(tmp_path):
    p = _project(tmp_path)
    st = rs.Sessions(p.project_path)
    st.start(p.manuscript.chapters[4])
    assert st.save()
    new = tmp_path / "copy" / "Other.writerproj"
    new.parent.mkdir()
    assert rs.moved(p.project_path, str(new))
    assert json.loads(rs.path_for(str(new)).read_text())["sessions"]
    rs.path_for(str(new)).write_text('{"version": 1, "sessions": []}')
    assert not rs.moved(p.project_path, str(new))            # never written over
    st.moved_to(str(new))
    assert st.sessions == [] and st.path == rs.path_for(str(new))


def test_the_project_file_is_unchanged_by_a_session(tmp_path):
    p = _project(tmp_path)
    raw = Path(p.project_path).read_bytes()
    st = rs.Sessions(p.project_path)
    st.start(p.manuscript.chapters[4])
    st.save()
    assert Path(p.project_path).read_bytes() == raw
