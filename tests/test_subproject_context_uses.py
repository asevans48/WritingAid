"""J.11: the other subprojects' block in drafting, the critique and the
Plot AI, measured, then on where it earns its place.

Fake models only; the invented project of
scripts/measure_subproject_context.py (nothing of the writer's). The
requests from before this piece are in tests/data/j11_uses_before.json
(tests/j11_prompts.py).
"""

from __future__ import annotations

import json
import re
import os
import sys
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "tests"))

import j11_prompts  # noqa: E402
import measure_subproject_context as msc  # noqa: E402

from src.ai import subproject_context as sc  # noqa: E402
from src.ai import subproject_uses as su  # noqa: E402

HEAD = sc.HEADING


@pytest.fixture(autouse=True)
def _quiet_store():
    from src.data import safe_store
    safe_store._reset_for_tests()
    yield
    safe_store._reset_for_tests()


@pytest.fixture
def every_use(monkeypatch):
    """Each use on (or off) for the test only."""
    def set_all(on):
        for k in list(sc.ON):
            monkeypatch.setitem(sc.ON, k, on)
    return set_all


class Server(j11_prompts.Recorder):
    """A fake model on a server (not on this computer)."""
    provider = None
    compact_prompts = False


class Local(j11_prompts.Recorder):
    """A fake model on this computer (``model_profile.on_device``)."""
    provider = None
    compact_prompts = True


def _bay(tmp_path, **kw):
    return msc.build(tmp_path / "bay", **kw)


# ── The invented project ─────────────────────────────────────────────

def test_the_invented_project_builds_and_holds_only_its_own_text(tmp_path):
    p, ids = _bay(tmp_path)
    assert Path(p.project_path).resolve().is_relative_to(tmp_path.resolve())
    assert p.active_subproject_id == ids["ebb"]
    assert [n for _s, ms in p.iter_manuscripts() for n in [ms.title or ""]][:1] == [msc.NOVEL]
    texts = {ch.content for _s, ms in p.iter_manuscripts() for ch in ms.chapters if ch.content}
    made = {b for _c, _t, b, _s in msc.NOVEL_CHAPTERS + msc.SEASON_PARTS} \
        | {msc.EBB_ONE, msc.EBB_TWO}
    assert texts <= made                                   # every word of it is the script's
    # each planted fact lives only in another subproject
    assert msc.ebb_holds(p, ids["ebb"]) == []
    # The Ebb reads the novel (a plot link) and the season (ticked by hand)
    assert sc.why(p, ids["ebb"]) == {"main": sc.LINKED, ids["tapes"]: sc.HAND}
    got = sc.block(p, ids["ebb"], room_tokens=4000)
    for w in ("Saltcote", "Gannet", "Tomas Vell drowns", "left hand", "Light failed at two",
              "Pip Harrow", "back to the sea", "Marta Quill", "The Long Night"):
        assert w in got.text, w
    assert "The harbour wall is rebuilt" not in got.text   # linked: given with its own plot


def test_a_critique_chapter_takes_the_place_of_the_plan(tmp_path):
    item = msc.CRITIQUE[0]
    p, ids = _bay(tmp_path, critique_chapter=item)
    ch = p.find_chapter_with_scope(ids["chapter"])[1]
    assert ch.content == item["text"] and not ch.planning.events


# ── The script's scoring, on canned answers ──────────────────────────

def test_the_scoring_by_rule():
    q, wants, other = msc.QUESTIONS[0]
    assert other and msc.score_answer(wants, "Ilse and Corran lived.")
    assert not msc.score_answer(wants, "Only Ilse.")
    b1, b2 = msc.BEATS[0], msc.BEATS[1]
    assert msc.score_fact(b1["kept"], b1["contra"], "Below her lay Saltcote.") == "kept"
    assert msc.score_fact(b1["kept"], b1["contra"],
                          "the drowned village of Harrowby") == "contradicted"
    assert msc.score_fact(b1["kept"], b1["contra"], "Roofs under water.") == "ignored"
    assert msc.score_fact(b2["kept"], b2["contra"], "He tied it one-handed.") == "kept"
    assert msc.score_fact(b2["kept"], b2["contra"],
                          "He took the rope in both hands.") == "contradicted"
    planted = msc.CRITIQUE[0]
    clean = next(c for c in msc.CRITIQUE if not c["planted"])
    assert msc.score_critique(planted, "The village is Saltcote in the season.") == "caught"
    assert msc.score_critique(planted, "The rowing is well paced.") == "missed"
    assert msc.score_critique(clean, "This contradicts The Breakwater: Tomas lived.") \
        == "false alarm"
    assert msc.score_critique(clean, "A quiet, exact chapter.") == "clean"
    got = msc.score_plot(msc.PLOT_ASKS[0], "She climbs the Harbour Light; Saltcote below.")
    assert got == {"clash": True, "facts": 1}


def test_the_rule_no_worse_on_every_count_and_better_on_one():
    assert msc.decide("critique", {"caught": 2, "false_alarms": 0},
                      {"caught": 0, "false_alarms": 0})["on"]
    d = msc.decide("critique", {"caught": 2, "false_alarms": 1},
                   {"caught": 0, "false_alarms": 0})
    assert not d["on"] and d["worse"] == ["false_alarms"]
    assert not msc.decide("plot_ai", {"clashes": 0, "facts_used": 3},
                          {"clashes": 0, "facts_used": 3})["on"]    # no better: off
    # a voice too short to measure is left out of the rule
    assert msc.decide("beat", {"talk_kept": 2, "draft_voice_distance": None},
                      {"talk_kept": 1, "draft_voice_distance": 1.1})["on"]


# ── Each use: once, in its place, only when on ───────────────────────

def _talk(p, ids, llm):
    from src.ai import beat_context as bx, beat_draft as bd, draft_brief
    ch = p.find_chapter_with_scope(ids["chapter"])[1]
    beats = bd.plan_beats(ch, 1200)
    brief = draft_brief.brief_for(p, ch)
    return (bx.for_talk(p, ch, beats, 2, brief=brief, written="She came up the stair.",
                        done=2, tier="mid", llm=llm),
            bx.for_revision(p, ch, "She came up the stair.", brief=brief, tier="mid", llm=llm))


def test_the_beat_talk_and_the_revision_talk(tmp_path, every_use):
    p, ids = _bay(tmp_path)
    every_use(False)
    talk, revision = _talk(p, ids, Server())
    assert HEAD not in talk and HEAD not in revision
    every_use(True)
    talk, revision = _talk(p, ids, Server())
    assert talk.count(HEAD) == 1 and revision.count(HEAD) == 1
    assert "Saltcote" in talk and "Saltcote" in revision
    # after the story's own material, before how the chapter so far ends
    assert talk.index(HEAD) < talk.index("THE CHAPTER SO FAR (as written) ENDS")
    assert talk.index("THE CHAPTER'S BEATS") < talk.index(HEAD)


def test_a_beats_draft(tmp_path, every_use):
    from src.ai import beat_draft as bd
    p, ids = _bay(tmp_path)
    ch = p.find_chapter_with_scope(ids["chapter"])[1]
    for on in (False, True):
        every_use(on)
        rec = Server()
        bd.Run(p, ch, rec, tier="mid", want_words=1200).write(0)
        beat = [s["prompt"] for s in rec.sent if "WRITE THIS" in s["prompt"]]
        assert beat
        assert all(x.count(HEAD) == (1 if on else 0) for x in beat)
        if on:
            assert "Saltcote" in beat[0]


def test_the_critique(tmp_path, every_use):
    from src.ai import chapter_analysis_agent as caa
    from src.models import plot_reading
    p, ids = _bay(tmp_path, critique_chapter=msc.CRITIQUE[0])
    ch = p.find_chapter_with_scope(ids["chapter"])[1]
    ms = p.get_manuscript_for(ids["ebb"])
    base = j11_prompts.manuscript_context(p, ms, ch)
    for on in (False, True):
        every_use(on)
        rec = Server()
        context = su.for_critique(p, ids["ebb"], base, rec, [{"id": ch.id}])
        assert (context == base) is (not on)
        a = caa.CanonAnalyzer(primary_llm=rec, project=p, manuscript=ms,
                              story_planning=plot_reading.plot_for(p, ids["ebb"], marked=True))
        a.run(ch.content, ch.title, 3, caa.resolve_genre_profile("default"), context, "",
              None, rec)
        sent = rec.sent[0]["prompt"]
        assert sent.count(HEAD) == (1 if on else 0)
        if on:
            assert su.CRITIQUE_ASK in sent and "Saltcote" in sent
            assert sent.index("MANUSCRIPT CONTEXT:") < sent.index(HEAD)   # a part of its own
            assert "MANUSCRIPT CONTEXT:" not in sent[sent.index(HEAD):]


def test_a_note_names_the_subproject_it_rests_on(tmp_path):
    p, ids = _bay(tmp_path)
    assert su.names_in("This contradicts The Long Night Tapes, episode 1.", p, ids["ebb"]) \
        == [msc.SEASON]
    assert su.names_in("A quiet chapter.", p, ids["ebb"]) == []


def test_the_plot_ai(tmp_path, every_use):
    from types import SimpleNamespace
    from src.ui.plot import plot_manager as pm
    p, ids = _bay(tmp_path)
    w = SimpleNamespace(current_project=p, manuscript_editor=None)
    ctx = {"project_name": "The Bay Light", "plot_events": "Ilse crosses on the Marigold",
           "history_summary": "We talked about the ferry."}
    su.mark_plot_ai(w, ctx)
    assert ctx[su.PLOT_KEY]["scope"] == ids["ebb"]
    prompt = pm._build_plot_ai_user_block("What happens next?", ctx)
    assert su.PLOT_KEY not in prompt and HEAD not in prompt
    every_use(False)
    assert su.into_plot_ai(prompt, ctx, Server()) == prompt
    every_use(True)
    got = su.into_plot_ai(prompt, ctx, Server())
    assert got.count(HEAD) == 1 and "Gannet" in got
    assert got.index("PLOT EVENTS") < got.index(HEAD) < got.index("EARLIER IN THIS CONVERSATION") \
        < got.index("=== AUTHOR'S QUESTION ===")
    # the Plot assistant's fitting knows it as a part of its own
    from src.ai import chat_parts
    assert chat_parts._head_of("\n" + HEAD, chat_parts.PLOT).label \
        == "what the other subprojects hold"


def test_a_project_with_one_subproject_or_nothing_read_gives_nothing(tmp_path, every_use):
    import kind_samples
    every_use(True)
    p = kind_samples.build("novel", tmp_path / "novel")
    ctx = {}
    su.mark_plot_ai(type("W", (), {"current_project": p})(), ctx)
    assert ctx == {}
    assert su.for_critique(p, None, "Main Plot: x", Server(), [{"id": "c1"}]) == "Main Plot: x"
    h = kind_samples.build_hybrid(tmp_path / "hybrid")
    assert su.text_for("beat", h, h.manuscript.chapters[0], llm=Server()) == ""


def test_a_tier_entry_is_honoured(tmp_path, monkeypatch):
    p, ids = _bay(tmp_path)
    ch = p.find_chapter_with_scope(ids["chapter"])[1]
    monkeypatch.setitem(sc.ON, "beat", {"local": False, "server": True})
    assert HEAD in su.text_for("beat", p, ch, llm=Server())
    assert su.text_for("beat", p, ch, llm=Local()) == ""
    monkeypatch.setitem(sc.ON, "beat", {"local": True, "server": False})
    assert su.text_for("beat", p, ch, llm=Server()) == ""
    assert HEAD in su.text_for("beat", p, ch, llm=Local())


def test_the_room_follows_the_window():
    class Small(Server):
        context_tokens = 4096
    assert su.room(None, "mid") == su.AMOUNT["mid"]
    assert su.room(Small(), "large") < su.AMOUNT["large"]


# ── Nothing read: every request byte for byte as before ──────────────

def test_every_use_with_nothing_read_is_byte_for_byte_as_before(tmp_path, monkeypatch,
                                                                every_use):
    every_use(True)
    from src.ai import prompt_mends                  # S.10 to S.13 add the house rules to the
    monkeypatch.setattr(prompt_mends, "OFF",         # reports after these copies were kept
                        prompt_mends.OFF | set(prompt_mends.STANDARD)
                        | prompt_mends.BATCH)          # S.23 turned some of the batch on
    before = json.loads((ROOT / "tests" / "data" / "j11_uses_before.json")
                        .read_text(encoding="utf-8"))
    now = j11_prompts.capture(tmp_path, monkeypatch.setattr)
    assert _differences(_roster_aside(now), _roster_aside(before)) == []


_ROSTER = re.compile(r"(CHARACTERS \(full roster\):\n).*?(?=\n\n|\Z)", re.S)


def _roster_aside(captures):
    """The Plot AI's roster comes from the project's summary when one has
    been made in time (the window makes it in the background; in the full
    suite it was there, alone it was not, and the fake model's "Nothing to
    add." stood in): it has nothing to do with the block, so it is set
    aside on both sides. Everything else is compared byte for byte."""
    out = {}
    for case, row in captures.items():
        row = dict(row)
        if isinstance(row.get("plot_ai"), str):
            row["plot_ai"] = _ROSTER.sub(r"\1<roster>", row["plot_ai"])
        out[case] = row
    return out


def _differences(now, before, at=""):
    """Where two captures differ, with the first differing lines."""
    import difflib
    if isinstance(now, dict) and isinstance(before, dict):
        out = []
        for key in sorted(set(now) | set(before)):
            out += _differences(now.get(key), before.get(key), f"{at}/{key}")
        return out
    if now == before:
        return []
    lines = list(difflib.unified_diff(str(before).splitlines(), str(now).splitlines(),
                                      lineterm="", n=0))
    return [f"{at}: " + " | ".join(lines[2:8])]


# ── The table, as measured ───────────────────────────────────────────

def test_the_uses_are_as_measured():
    assert sc.ON == MEASURED


#: Set from the figures of 16 Dec (the piece's Outcome).
MEASURED = {"chat": True, "beat": False, "critique": True, "plot_ai": True}


def test_a_note_resting_on_another_subproject_goes_with_the_continuity_notes(tmp_path):
    from src.ai.chapter_analysis_agent import (ChapterReport, CritiqueReport, ReportSection,
                                               ReportType, resolve_genre_profile)
    p, ids = _bay(tmp_path)
    sec = ReportSection(report_type=ReportType.CANON, chapter_title="Low Water")
    note = "The village is called Saltmere: this contradicts The Long Night Tapes, episode 1."
    sec.major_issues = [note, "The rowing drags."]
    sec.findings = list(sec.major_issues)
    report = CritiqueReport(chapters=[ChapterReport(chapter_title="Low Water", chapter_index=3,
                                                    word_count=120, sections=[sec])],
                            genre=resolve_genre_profile("default"), has_llm=True)
    assert su.route_notes(report, p, ids["ebb"]) == 1
    assert sec.major_issues == ["The rowing drags."] and sec.findings == ["The rowing drags."]
    across = report.chapters[-1]
    assert across.chapter_title == su.ACROSS
    assert across.sections[0].minor_issues == [f"Low Water: {note}"]   # a note, not a flag
    assert su.route_notes(report, p, ids["ebb"]) == 0                  # nothing left to move


def test_the_critique_tabs_worker_gives_its_reports_the_block(tmp_path, monkeypatch):
    """The call line in ``CritiqueWorker.run``: the block reaches a report's
    request, and a note resting on another subproject is moved."""
    from PyQt6.QtWidgets import QApplication
    QApplication.instance() or QApplication([])
    from src.ai import task_llm
    from src.ai.chapter_analysis_agent import ReportType
    from src.ui import grader_widget as gw
    p, ids = _bay(tmp_path, critique_chapter=msc.CRITIQUE[0])
    ch = p.find_chapter_with_scope(ids["chapter"])[1]
    rec = Server()
    monkeypatch.setattr(task_llm, "build_critique_llm", lambda *a, **k: rec)
    monkeypatch.setattr(gw.CritiqueWorker, "_overdescription", lambda self, *a: {})
    got = []
    w = gw.CritiqueWorker(chapters=[{"id": ch.id, "title": ch.title, "text": ch.content,
                                     "scope": ids["ebb"]}],
                          report_types=[ReportType.CANON], genre_key="default",
                          critique_context=None, manuscript_context="Main Plot: x",
                          project=p, scope_id=ids["ebb"])
    w.finished.connect(got.append)
    w.error.connect(lambda e: got.append(e))
    w.run()
    assert got and not isinstance(got[0], str), got
    sent = [s["prompt"] for s in rec.sent if HEAD in s["prompt"]]
    assert sent and all(x.count(HEAD) == 1 for x in sent)
