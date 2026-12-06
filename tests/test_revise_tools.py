"""A.35 (4 Dec): the revision's tools for the chat's model, and the
Critique's **Revise from this critique…** button. Fake models only."""

import copy
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import drafting_project as dp  # noqa: E402
from test_revise_chat import Owner, Stand  # noqa: E402

from src.ai import (model_tier, project_lookup, revise_changes as rc, revise_draft,  # noqa: E402
                    revise_notes as rn, revise_session as rs, revise_tools as rt, tool_registry)
from src.ui import revise_tools_ui as rtu  # noqa: E402

GOOD = {"chapter": "5", "quote": "though I was but a lad of fourteen myself",
        "new": "though I was but a lad myself", "note": "his age agrees with his page"}


@pytest.fixture(autouse=True)
def _fresh():
    rs.forget_stores()
    rn._KEPT.clear()
    yield
    rs.forget_stores()
    rn._KEPT.clear()


def _project(tmp_path, **faults):
    p = dp.build(tmp_path, faulted=True, **faults)
    rn.keep(p, dp.critique_report())
    return p, p.manuscript.chapters[4]


class MW(Owner):
    """The window as ``take`` sees it: the host and the chat are stood in."""

    def __init__(self, project, chapter, monkeypatch):
        self.current_project = project
        self.host = Stand(project, chapter)
        self.asked = []
        monkeypatch.setattr(rtu, "_host", lambda mw: mw.host)
        monkeypatch.setattr(rtu, "_asks", lambda mw: True)
        monkeypatch.setattr(rtu, "_offer", lambda mw, lead, words, yes, label:
                            mw.asked.append((words, yes, label)))


# ── The tags ──────────────────────────────────────────────────────────

def test_every_tag_is_read_in_the_registrys_forgiving_forms():
    forms = [
        '<propose_change>{"quote": "a", "new": "b"}</propose_change>',
        "<propose_change>{'quote': 'a', 'new': 'b',}</propose_change>",
        '<propose_change>```json\n{"quote": "a", "new": "b"}\n```</propose_change>',
        '<propose_change>{“quote”: “a”, “new”: “b”}</propose_change>',
    ]
    for f in forms:
        calls, broken = rt.calls("Here.\n" + f)
        assert calls == [("propose_change", {"quote": "a", "new": "b"})], f
        assert not broken
    calls, _ = rt.calls("<make_main_draft/> <delete_old_draft></delete_old_draft> "
                        '<start_revision>{"chapter": 5}</start_revision>')
    assert [t for t, _d in calls] == ["make_main_draft", "delete_old_draft", "start_revision"]
    assert project_lookup.extract_lookup_calls("<revision_notes>{'chapter': '5',}"
                                               "</revision_notes>")[0]["params"] == {"chapter": "5"}
    assert project_lookup.extract_lookup_calls("<revision_notes/>")[0]["tool"] == "revision_notes"
    assert rt.strip("a <make_main_draft/> b").split() == ["a", "b"]


def test_revision_notes_returns_the_kept_notes_and_changes_nothing(tmp_path):
    p, ch = _project(tmp_path)
    before = ch.content
    out = project_lookup.dispatch_lookups([{"tool": "revision_notes",
                                            "params": {"chapter": "5"}}], p)[0]["result"]
    assert "NOTES FOR CHAPTER 5" in out
    assert "lad of fourteen" in out and "[major]" in out
    assert "no longer in the chapter" in out                 # the pistol note, lost
    assert ch.content == before and not rs.path_for(p.project_path).exists()
    none = rt.handle_revision_notes({"chapter": "2"}, p)
    assert "no critique notes are kept for chapter 2" in none


def test_a_private_term_never_comes_back_from_revision_notes(tmp_path):
    p, ch = _project(tmp_path, private_term=True)              # PRIVATE is a source's reach
    key = rn._key(p)
    entry = rn._KEPT[key][ch.id]
    entry["notes"][0]["problem"] += " " + dp.PRIVATE
    out = project_lookup.dispatch_lookups([{"tool": "revision_notes",
                                            "params": {"chapter": "5"}}], p)[0]["result"]
    assert dp.PRIVATE not in out


def test_start_revision_never_changes_the_chapter_and_offers_start_not_now(tmp_path, monkeypatch):
    p, ch = _project(tmp_path)
    mw = MW(p, ch, monkeypatch)
    shown, words = rtu.take(mw, 'Shall we? <start_revision>{"chapter": "5", "notes": [1]}'
                                '</start_revision>')
    assert "<start_revision" not in shown
    assert "Start · Not now" in words[0]
    assert [o for o, _f in mw.host.offered[-1][1]] == ["Start", "Not now"]
    assert ch.content == dp.faulted_chapter()
    assert not rs.path_for(p.project_path).exists()


# ── propose_change ────────────────────────────────────────────────────

def test_a_quote_not_in_the_chapter_is_refused_with_the_reason(tmp_path, monkeypatch):
    p, ch = _project(tmp_path)
    mw = MW(p, ch, monkeypatch)
    _shown, words = rtu.take(mw, '<propose_change>{"chapter": "5", "quote": "my uncle drew a '
                                 'pistol", "new": "my uncle sat"}</propose_change>')
    assert words == [w for w in words if w.startswith("Not offered")]
    assert "the words it quotes are not in the chapter" in words[0]
    assert mw.asked == []


def test_one_that_changes_a_name_is_refused(tmp_path, monkeypatch):
    p, ch = _project(tmp_path)
    mw = MW(p, ch, monkeypatch)
    _shown, words = rtu.take(mw, '<propose_change>{"chapter": "5", "quote": "It was a cabin-boy '
                                 'from a ship, Ransome by name", "new": "It was a cabin-boy from '
                                 'a ship, Pickwell by name"}</propose_change>')
    assert words[0].startswith("Not offered") and "Pickwell" in words[0]
    assert mw.asked == []


def test_a_good_one_lands_as_one_pending_change_only_after_yes_and_put_back_undoes_it(
        tmp_path, monkeypatch):
    p, ch = _project(tmp_path)
    mw = MW(p, ch, monkeypatch)
    import json
    _shown, words = rtu.take(mw, f"<propose_change>{json.dumps(GOOD)}</propose_change>")
    assert "waiting for your answer" in words[0]
    assert len(mw.asked) == 1 and mw.asked[0][2] == "Make the change"
    assert ch.revisions == [] or all(r.revision_number == ch.active_revision_number
                                     for r in ch.revisions)         # nothing before yes
    said = mw.asked[0][1]()                                          # the writer: yes
    assert "highlighted" in said
    s, n = rt.ai_draft(p, ch)
    assert n and n != ch.active_revision_number
    assert ch.content == dp.faulted_chapter()                        # the main draft untouched
    text = revise_draft.text_of(ch, n, tmp_path)
    assert "a lad myself" in text and "fourteen" not in text
    changes = s.change_list()
    assert len(changes) == 1 and changes[0].open
    assert rc.put_back_text(changes[0], text) == dp.faulted_chapter()
    # a second change goes into the same AI draft
    second = {"chapter": "5", "quote": "and suddenly a wave of dread washed over me",
              "new": "", "note": "the stock phrase cut"}
    rtu.take(mw, f"<propose_change>{json.dumps(second)}</propose_change>")
    mw.asked[-1][1]()
    s, n2 = rt.ai_draft(p, ch)
    assert n2 == n and len(s.change_list()) == 2


def test_no_more_than_three_in_a_reply(tmp_path, monkeypatch):
    p, ch = _project(tmp_path)
    mw = MW(p, ch, monkeypatch)
    import json
    reply = "".join(f"<propose_change>{json.dumps(GOOD)}</propose_change>" for _ in range(4))
    _shown, words = rtu.take(mw, reply)
    assert len(mw.asked) == 3
    assert "at most 3 changes in a reply" in words[3]


# ── make_main_draft and delete_old_draft ───────────────────────────────

def test_make_main_then_delete_old_both_asked_first(tmp_path, monkeypatch):
    p, ch = _project(tmp_path)
    mw = MW(p, ch, monkeypatch)
    import json
    rtu.take(mw, f"<propose_change>{json.dumps(GOOD)}</propose_change>")
    mw.asked[-1][1]()
    _s, n = rt.ai_draft(p, ch)
    was = ch.active_revision_number
    _shown, words = rtu.take(mw, '<make_main_draft>{"chapter": "5"}</make_main_draft>')
    assert "waiting for your answer" in words[0]
    assert "1 change is still highlighted" in mw.asked[-1][0]
    assert ch.active_revision_number == was                          # not before yes
    said = mw.asked[-1][1]()
    assert ch.active_revision_number == n and "a lad myself" in ch.content
    assert f"draft #{was}" in said
    _shown, words = rtu.take(mw, "<delete_old_draft/>")
    assert "cannot be undone" in mw.asked[-1][0]
    assert any(r.revision_number == was for r in ch.revisions)       # not before yes
    mw.asked[-1][1]()
    assert not any(r.revision_number == was for r in ch.revisions)
    assert ch.active_revision_number == n                            # never the main one
    _shown, words = rtu.take(mw, "<delete_old_draft/>")
    assert "no old draft" in words[0]


def test_make_main_with_no_ai_draft_says_so(tmp_path, monkeypatch):
    p, ch = _project(tmp_path)
    mw = MW(p, ch, monkeypatch)
    _shown, words = rtu.take(mw, "<make_main_draft/>")
    assert "no AI draft" in words[0] and mw.asked == []


# ── Documentation and where the tools are offered ─────────────────────

def test_a_small_models_documentation_is_the_one_line_form():
    small = rt.doc(model_tier.SMALL)
    lines = small.splitlines()[2:]
    assert len(lines) == len(rt.ALL) == 7 and all(line.startswith("<") for line in lines)
    assert "→" not in small                    # A.45 added passage_in_hand and find_passage
    large = rt.doc(model_tier.LARGE)
    assert "into the AI draft when one is under review" in large      # A.45: else the open draft
    assert all(tool_registry.REGISTRY[n].group == "revision" for n in rt.ALL)
    assert not tool_registry.REGISTRY["propose_change"].reads_only
    assert tool_registry.REGISTRY["revision_notes"].reads_only


def test_the_tools_are_absent_in_write_mode(tmp_path, monkeypatch):
    assert rt.wanted("go over the critique with me", "general")
    assert rt.wanted("revise this chapter", "chapter_focus")
    assert not rt.wanted("go over the critique with me", "writer")
    assert not rt.wanted("what colour is her coat?", "general")
    p, ch = _project(tmp_path)
    mw = MW(p, ch, monkeypatch)
    mw._pending_mode = "writer"
    import json
    shown, words = rtu.take(mw, f"ok <propose_change>{json.dumps(GOOD)}</propose_change>")
    assert "<propose_change" not in shown and mw.asked == []
    assert "not used in Write mode" in words[-1]


def test_the_critique_digest_gains_its_one_line():
    from src.ai.chat_actions import critique_digest
    one = critique_digest(dp.critique_report())
    assert one.count("<start_revision>") == 1 and "<revision_notes>" in one
    two = copy.deepcopy(dp.critique_report())
    two.chapters = two.chapters + copy.deepcopy(two.chapters)
    assert "<start_revision>" not in critique_digest(two)


# ── The Critique's button ─────────────────────────────────────────────

@pytest.fixture
def qapp():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def _grader(project):
    from src.ui.grader_widget import GraderWidget
    g = GraderWidget()
    g.set_project(project)
    return g


def test_the_button_is_disabled_with_no_report_or_a_many_chapter_report(qapp, tmp_path):
    p, ch = _project(tmp_path)
    g = _grader(p)
    try:
        assert g.revise_btn.text() == "Revise from this critique…"
        assert not g.revise_btn.isEnabled()
        two = copy.deepcopy(dp.critique_report())
        two.chapters = two.chapters + copy.deepcopy(two.chapters)
        g._last_report = two
        g._render_critique_report(two)
        assert not g.revise_btn.isEnabled()
        one = dp.critique_report()
        g._last_report = one
        g._render_critique_report(one)
        assert g.revise_btn.isEnabled()
    finally:
        g.deleteLater()


def test_the_button_opens_the_session_for_the_chapter_shown(qapp, tmp_path, monkeypatch):
    from src.ui import revise_chat, revise_entry
    p, ch = _project(tmp_path)
    g = _grader(p)
    try:
        report = dp.critique_report()
        g._last_report = report
        g._render_critique_report(report)
        offered = []

        class Win:
            chat_widget = None
            current_project = p

        monkeypatch.setattr(revise_entry, "main_window_of", lambda grader: Win())
        monkeypatch.setattr(revise_chat, "WindowHost", lambda mw: Stand(p, None))
        monkeypatch.setattr(revise_chat, "offer",
                            lambda owner, host, chapter, ids=None: offered.append(chapter) or True)
        g.revise_btn.click()
        assert offered == [ch]
        assert ch.content == dp.faulted_chapter()
    finally:
        g.deleteLater()


def test_the_buttons_words_shorten_before_they_are_cut(qapp):
    from src.ui import revise_entry
    b = revise_entry.ReviseButton()
    b.ensurePolished()
    b.fit(600)
    assert b.text() == revise_entry.WORDS[0]
    b.fit(b.fontMetrics().horizontalAdvance(revise_entry.WORDS[1]) + 30)
    assert b.text() == revise_entry.WORDS[1]
    b.fit(60)
    assert b.text() == revise_entry.WORDS[2]
    assert b.toolTip().startswith("Revise from this critique")
    b.deleteLater()
