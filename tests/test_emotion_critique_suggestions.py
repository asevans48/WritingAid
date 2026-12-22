"""C.3: emotional state in the Critique (the Emotion report, unticked to
start) and in Suggestions (prompt 7, Show the feeling, the rewrite check's
note). Fake models only: no model is loaded."""

import hashlib
import os
import shutil
import sys
from datetime import datetime
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from src.ai import character_prompts as cp
from src.ai import character_tests as ct
from src.ai import emotion_report as er
from src.ai.analysis_reports import AnalysisKind
from src.ai.chapter_analysis_agent import ReportType
from src.data import answer_scores as sc
from src.data import check_outcomes as co
from src.data import readiness_state as rs
from src.models import chapter_backups as cbk
from src.models import project_kind as pk
from src.models.project import Chapter, Character, Manuscript, WriterProject

SCENE_1 = ("Mara's hands would not stop shaking. She pressed them flat against the rail and "
           "watched the black water.\n"
           "\"Don't,\" Mara said when Jonah touched her shoulder. \"Not now.\"\n"
           "Jonah stepped back. \"I only meant to help,\" he said quietly.\n")
SCENE_2 = ("Later, Mara laughed at the harbour lights. She felt happy for the first time in "
           "weeks.\n"
           "\"Look,\" Jonah said. \"The boats are home.\"\n")
CHAPTER = SCENE_1 + "\n***\n\n" + SCENE_2
EARLIER = ("\"I'll take the tide at six,\" Mara said. \"Don't wait up.\"\n"
           "\"You always say that,\" Jonah said. \"And I always wait.\"\n")

ARC_REPLY = ("<think>two scenes</think>\n"
             "BEAT: 1 | Mara | fear | 4 | \"hands would not stop shaking\"\n"
             "BEAT: 1 | Jonah | tenderness | 2 | \"I only meant to help\"\n"
             "BEAT: 2 | Mara | joy | 3 | \"Mara laughed at the harbour lights\"\n"
             "BEAT: 2 | Jonah | calm | 1 | \"words that are not there at all\"\n"
             "BEAT: 9 | Mara | anger | 5 | \"Not now\"\n"
             "ISSUE: JUMP | Mara | 2 | \"Mara laughed at the harbour lights\" | from fear to "
             "joy with nothing between\n"
             "ISSUE: TOLD | Mara | 2 | \"She felt happy for the first time\" | the feeling is "
             "named\n"
             "ISSUE: NO REACTION | Jonah | 1 | \"a line that is not in the chapter\" | nothing\n"
             "ISSUE: FLAT | Jonah | - | NONE | calm all chapter\n")
MODEL = "mlx-community/Cydonia-24B-v3.1-4bit"


@pytest.fixture(autouse=True)
def _quiet(monkeypatch):
    from src.ai import readiness as rd
    monkeypatch.setattr(rd.Scanner, "_languagetool_ready", staticmethod(lambda: False))
    from src.utils.proofing import LanguageToolEngine
    monkeypatch.setattr(LanguageToolEngine, "ensure_started", lambda self: False)
    from src.ui import companion_panel
    monkeypatch.setattr(companion_panel, "_companion_ai_enabled", lambda: False)
    monkeypatch.setattr(ct, "choice", lambda: None)
    ct.set_session(None)
    pk.set_current(None)
    er._SCANS.clear()
    yield
    ct.set_session(None)
    pk.set_current(None)
    pk.forget()
    cbk.unpin_all()


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


class FakeLLM:
    model = MODEL
    compact_prompts = False

    def __init__(self, reply="", raises=None):
        self.reply, self.raises = reply, raises
        self.calls = []

    def generate_text(self, prompt, system_prompt="", **kw):
        self.calls.append({"prompt": prompt, "system": system_prompt, **kw})
        if self.raises:
            raise self.raises
        return self.reply(prompt) if callable(self.reply) else self.reply


def _project(tmp_path, kind="novel", true_story=False, text=CHAPTER):
    p = WriterProject(name="The Pier", manuscript=Manuscript(title="The Pier"))
    p.project_path = str(tmp_path / f"{kind}.writerproj")
    if kind != "novel":
        pk.set_kind(p, kind)
    if true_story:
        pk.set_true_story(p, True)
    p.manuscript.chapters = [Chapter(id="c1", number=1, title="Low Tide", content=EARLIER),
                             Chapter(id="c2", number=2, title="The Pier", content=text)]
    p.manuscript.chapters[1].planning.pov_character = "Mara"
    p.characters = [Character(id="m", name="Mara", character_type="protagonist",
                              personality="guarded, quick to anger", notes="lost her brother",
                              secret="she sank the boat herself"),
                    Character(id="j", name="Jonah", character_type="major",
                              notes="gentle, talks too much when nervous")]
    p._normalize_manuscript_roots()
    p.save_project(p.project_path)
    return p


def _dir(tmp_path, name):
    (tmp_path / name).mkdir(exist_ok=True)
    return tmp_path / name


def _run(p, llm=None, index=1):
    from src.ai.chapter_analysis_agent import CritiqueOrchestrator
    from src.ai.critique_parts import run_in_parts
    ch = p.manuscript.chapters[index]
    orch = CritiqueOrchestrator(project=p)
    if llm is not None:
        orch.primary_llm = llm
    report = run_in_parts(orch, [{"title": ch.title, "text": ch.content, "index": index,
                                  "id": ch.id}], [AnalysisKind.EMOTION], "default", "")
    return report, next(s for c in report.chapters for s in c.sections
                        if s.report_type is AnalysisKind.EMOTION)


def _arc_calls(llm):
    return [c for c in llm.calls if c["system"].startswith(cp.ARC_SYSTEM)]


def _scenes(text=CHAPTER):
    return er.scenes_of(None, None, text)


# ── Prompts 6 and 7 in the one registry ────────────────────────────────

def test_prompts_6_and_7_are_in_the_registry_full_and_compact():
    assert cp.PROMPTS["arc"].number == 6 and cp.PROMPTS["arc"].reading
    assert cp.PROMPTS["arc"].temperature == 0.2 and cp.PROMPTS["arc"].max_tokens == 700
    assert cp.PROMPTS["keep"].number == 7 and not cp.PROMPTS["keep"].reading
    scenes = [CHAPTER[a:b] for a, b in _scenes()]
    system, full = cp.arc_prompt("- Mara (protagonist): guarded", "Mara: lost her brother",
                                 scenes)
    assert system.startswith(cp.ARC_SYSTEM)
    assert "WHAT HAPPENED BEFORE THIS CHAPTER:\nMara: lost her brother" in full
    assert "[scene 1] Mara's hands" in full and "[scene 2] Later, Mara laughed" in full
    assert "<strength 0-5>" in full and "ISSUE: AGAINST THE NOTES" in full
    assert "ISSUES: NONE" in full and "The list: joy, anger" in full
    _s, compact = cp.arc_prompt("- Mara", "x", ["word " * 700], compact=True)
    assert "WHAT HAPPENED BEFORE" not in compact and "<strength 0-3>" in compact
    scene = next(l for l in compact.splitlines() if l.startswith("[scene 1]"))
    assert scene.count("word") == 600 and "At most 6 BEAT lines and 3 ISSUE" in compact
    chars = [Character(id=str(i), name=n, character_type="minor") for i, n in enumerate(
        ["Jonah", "Ewan", "Mara", "Tom", "Ann", "Bea", "Cal", "Dee"])]
    assert [c.name for c in cp.arc_characters(chars, "Mara")][:2] == ["Mara", "Jonah"]
    assert len(cp.arc_characters(chars, "Mara")) == 6
    assert len(cp.arc_characters(chars, "Mara", compact=True)) == 3


def test_the_arc_parser_drops_quotes_not_in_the_chapter():
    scenes = _scenes()
    got = cp.parse_arc(ARC_REPLY, CHAPTER, scenes, ["Mara", "Jonah"])
    beats = {(b["scene"], b["name"]): b for b in got["beats"]}
    assert set(beats) == {(1, "Mara"), (1, "Jonah"), (2, "Mara"), (2, "Jonah")}   # scene 9 out
    fear = beats[(1, "Mara")]
    assert fear["emotion"] == "fear" and fear["strength"] == 4
    assert CHAPTER[fear["start"]:fear["end"]] == "hands would not stop shaking"
    assert beats[(2, "Jonah")]["quote"] == "" and beats[(2, "Jonah")]["emotion"] == "calm"
    kinds = [(i["kind"], i["name"]) for i in got["issues"]]
    assert kinds == [(cp.JUMP, "Mara"), (cp.TOLD, "Mara"), (cp.FLAT, "Jonah")]
    assert got["dropped"] == 2                         # a beat's quote and an issue's
    told = got["issues"][1]
    assert CHAPTER[told["start"]:told["end"]].startswith("She felt happy")
    compact = cp.parse_arc(ARC_REPLY.replace("| 4 |", "| 3 |"), CHAPTER, scenes,
                           ["Mara", "Jonah"], compact=True)
    assert compact["beats"][0]["strength"] == 5 and len(compact["issues"]) <= 3
    with pytest.raises(cp.Unreadable):
        cp.parse_arc("I think Mara is sad.", CHAPTER, scenes, ["Mara"])
    none = cp.parse_arc("BEAT: 1 | Mara | fear | 2 | \"Not now\"\nISSUES: NONE", CHAPTER, scenes,
                        ["Mara"])
    assert none["none"] and none["issues"] == []


# ── The report, with a fake model ──────────────────────────────────────

def test_the_report_with_a_model_shows_the_arc_and_the_models_notes(tmp_path, monkeypatch):
    p = _project(tmp_path)
    llm = FakeLLM(ARC_REPLY)
    _report, s = _run(p, llm)
    calls = _arc_calls(llm)
    assert len(calls) == 1
    call = calls[0]
    assert call["system"].startswith(cp.ARC_SYSTEM) and call["temperature"] == 0.2
    assert "she sank the boat" not in call["prompt"]                # never the secret
    assert call["prompt"].index("- Mara") < call["prompt"].index("- Jonah")   # POV first
    assert "### The arc" in s.narrative and "<!-- emotion-arc n=2 cells=1:fear:4,2:joy:3 -->" \
        in s.narrative
    assert "**Mara** (the point of view)" in s.narrative
    assert "- Scene 1: fear, 4 of 5: “hands would not stop shaking”" in s.narrative
    assert "↗" in s.narrative                                         # Go to
    assert "Cydonia 24B" in s.narrative and "one reader's view" in s.narrative
    notes = [f for f in s.findings if f.startswith(er.MODEL_PREFIX)]
    assert len(notes) == 3 and not s.major_issues and not s.minor_issues   # below the bar
    assert s.metrics["model"] == MODEL and s.metrics["scenes"] == 2
    kept = ct.stored(p, "c2")
    assert kept and kept[0]["kind"] == ct.ARC and kept[0]["by"] == ct.MODEL
    assert ct.is_current(kept[0], CHAPTER)


def test_a_models_notes_become_issues_only_at_twenty_answers_four_in_five(tmp_path):
    p = _project(tmp_path)
    check = sc.model_check(er.NOTE, MODEL)
    for i in range(19):
        co.record(p, check, co.ACCEPTED)
    _r, s = _run(p, FakeLLM(ARC_REPLY))
    assert not s.major_issues and len(s.findings) >= 3              # 19 answers: notes
    co.record(p, check, co.ACCEPTED)
    _r, s = _run(p, FakeLLM(ARC_REPLY))
    assert any("(jump)" in m for m in s.major_issues)
    assert any("(told)" in m for m in s.minor_issues) and any("(flat)" in m
                                                             for m in s.minor_issues)

    class Other(FakeLLM):
        model = "darthcrawl/skyfall-31b-v4.2-mlx-4bit"
    _r, s = _run(p, Other(ARC_REPLY))
    assert not s.major_issues and not s.minor_issues                 # another model: notes
    for i in range(10):
        co.record(p, check, co.NOT_A_PROBLEM)                        # 20 of 30: below again
    _r, s = _run(p, FakeLLM(ARC_REPLY))
    assert not s.major_issues


def test_right_and_not_right_on_the_report_count_per_model_and_the_scan_apart(app, tmp_path):
    from src.ui import answer_scores_ui
    from src.ui.grader_widget import GraderWidget
    p = _project(tmp_path)
    report, s = _run(p, FakeLLM(ARC_REPLY))
    note = next(f for f in s.findings if f.startswith(er.MODEL_PREFIX))
    assert answer_scores_ui.scored_check(s, note) == f"model:arc|{MODEL}"
    _r2, scan = _run(p, None)
    told = next(f for f in scan.findings if f.startswith(er.SCAN_PREFIX))
    assert answer_scores_ui.scored_check(scan, told) == "model:arc|scan"
    g = GraderWidget()
    try:
        g.set_project(p)
        g._on_critique_finished(report)
        assert "Emotion" in [g.results_tabs.tabText(i) for i in range(g.results_tabs.count())]
        html = g._report_tabs[AnalysisKind.EMOTION][0].toHtml()
        assert "score:" in html and "The arc" in html
        assert "<!-- emotion-arc" not in html and "fear 4" in html      # the strip, drawn
        answer_scores_ui.on_critique_link(g, "score:0:right")
        assert co.outcome(p, f"model:arc|{MODEL}").answers == 1
        assert co.outcome(p, "model:arc|scan").answers == 0
    finally:
        g.close()


def test_without_a_model_the_scan_by_scene_and_its_told_notes(tmp_path):
    p = _project(tmp_path)
    _r, s = _run(p, None)
    assert "A scan: a model reads this better" in s.narrative
    assert "Strength, what changes and what goes unanswered: a model reads this" in s.narrative
    assert "### The arc" in s.narrative and "- Scene 1: fear (the words:" in s.narrative
    told = [f for f in s.findings if f.startswith(er.SCAN_PREFIX)]
    assert told and "Mara's joy is named in scene 2" in told[0]
    assert not s.major_issues and not s.minor_issues                  # never issues
    assert "model" not in s.metrics
    assert ct.stored(p, "c2") == []                                    # a scan is never kept (T9)


@pytest.mark.parametrize("failure", ["raises", "nonsense", "error"])
def test_a_failed_model_gives_the_scan_with_one_sentence_why(tmp_path, failure):
    p = _project(tmp_path)
    llm = {"raises": FakeLLM(raises=RuntimeError("server down")),
           "nonsense": FakeLLM("I cannot help with that."),
           "error": FakeLLM("Error generating text: out of memory")}[failure]
    _r, s = _run(p, llm)
    assert "Cydonia 24B" in s.narrative.split("\n")[0]
    assert "here is what the app can show without it" in s.narrative
    assert "A scan: a model reads this better" in s.narrative
    assert ct.stored(p, "c2") == []


def test_the_character_model_is_used_when_the_writer_chose_one(tmp_path, monkeypatch):
    p = _project(tmp_path)
    mine = FakeLLM(ARC_REPLY)
    critique = FakeLLM("not used")
    monkeypatch.setattr(ct, "choice", lambda: ct.Choice(MODEL, "mlx:" + MODEL, "Character"))
    monkeypatch.setattr(ct, "build_llm", lambda chosen: mine)
    _r, s = _run(p, critique)
    assert len(_arc_calls(mine)) == 1 and not _arc_calls(critique)
    monkeypatch.setattr(ct, "choice", lambda: ct.Choice("claude", "", "default"))
    _r, s = _run(p, critique)
    assert len(_arc_calls(critique)) == 1                              # the fallback


def test_a_true_story_reads_no_one(tmp_path):
    p = _project(tmp_path, "novel", true_story=True)
    llm = FakeLLM(ARC_REPLY)
    _r, s = _run(p, llm)
    assert not _arc_calls(llm) and s.summary == ct.TRUE_STORY
    assert not er.offered(p)


def test_the_strip_is_drawn_and_a_saved_report_reads_back(tmp_path):
    from src.ai import critique_parts
    from src.ui import emotion_report_ui as ui
    p = _project(tmp_path)
    _r, s = _run(p, FakeLLM(ARC_REPLY))
    html = ui.draw("<p>x</p>" + er.token([{"scene": 2, "emotion": "other: wry", "strength": 4}],
                                         3))
    assert "<table" in html and "other: wry 4" in html and "<!--" not in html
    assert ui.draw("<p>plain</p>") == "<p>plain</p>"
    stored = critique_parts.stored_sections([s])
    assert stored["sections"] == []
    assert stored["analysis_sections"][0]["report_type"] == "emotion_arc"
    back = critique_parts.section_from_dict(stored["analysis_sections"][0])
    assert back.report_type is AnalysisKind.EMOTION and back.narrative == s.narrative


def test_the_whole_manuscript_row_joins_each_characters_arcs(tmp_path):
    from src.ui import emotion_report_ui as ui
    p = _project(tmp_path)
    _run(p, FakeLLM(ARC_REPLY))

    class Issues:
        sweep_where = (p, None)
        links = []

        def _link(self, kind, item):
            self.links.append((kind, item))
            return f"issue:{len(self.links) - 1}"
    assert ui.book_row_html(Issues()) == ""                             # unticked: as before
    er.remember_tick(p, True)
    arcs = er.book_arcs(p)
    assert [r["chapter_id"] for r in arcs["Mara"]] == ["c2"] or \
        [r["chapter_id"] for r in arcs["Mara"]][-1] == "c2"
    assert arcs["Mara"][-1]["by"] == "Cydonia 24B"
    html = ui.book_row_html(Issues())
    assert "Emotion across the book" in html and "fear 4 → joy 3" in html
    assert ("chapter", "c2") in Issues.links
    p.manuscript.chapters[1].content = CHAPTER + "\nMara was furious."
    assert er.book_arcs(p)["Mara"][-1]["by"] == "scan"                  # changed: the scan


# ── Unticked to start: nothing changes ─────────────────────────────────

@pytest.mark.parametrize("kind", list(pk.ORDER))
def test_unticked_to_start_for_every_kind_and_the_critique_readiness_and_keys_unchanged(
        app, tmp_path, kind):
    from src.ai import readiness as rd
    from src.ui import kind_checks_ui
    from src.ui.grader_widget import GraderWidget
    p = _project(tmp_path, kind)
    ch = p.manuscript.chapters[1]
    first = rd.chapter_report(p, ch, text=CHAPTER)
    g = GraderWidget()
    try:
        g.set_project(p)
        boxes = dict(g.report_checkboxes)
        assert AnalysisKind.EMOTION not in boxes
        assert not g.emotion_box.isChecked()
        assert g.emotion_box.isHidden() == pk.true_story(p)
        assert er.TICK_KEY not in rs.load(p)
        g._select_all_reports()
        assert not g.emotion_box.isChecked() and AnalysisKind.EMOTION not in g.report_checkboxes
        assert AnalysisKind.EMOTION not in kind_checks_ui.chat_reports(g)
        again = rd.chapter_report(p, ch, text=CHAPTER)
        assert again.from_cache == len(again.results) and again.results.keys() == \
            first.results.keys()
        assert er.TICK_KEY not in rs.load(p)
    finally:
        g.close()


def test_the_tick_is_remembered_per_project_and_none_unticks_it(app, tmp_path):
    from src.ui.grader_widget import GraderWidget
    a = _project(_dir(tmp_path, "a"))
    b = _project(_dir(tmp_path, "b"))
    g = GraderWidget()
    try:
        g.set_project(a)
        g.emotion_box.setChecked(True)
        assert g.report_checkboxes.get(AnalysisKind.EMOTION) is g.emotion_box
        assert rs.load(a).get(er.TICK_KEY) is True
        g.set_project(b)
        assert not g.emotion_box.isChecked() and er.TICK_KEY not in rs.load(b)
        assert AnalysisKind.EMOTION not in g.report_checkboxes
        g.set_project(a)
        assert g.emotion_box.isChecked() and AnalysisKind.EMOTION in g.report_checkboxes
        g._select_no_reports()
        app.processEvents()
        assert not g.emotion_box.isChecked() and AnalysisKind.EMOTION not in g.report_checkboxes
        assert er.TICK_KEY not in rs.load(a)
        # the box never sits on another: a podcast's Hook & Retention comes first
        g.set_project(_project(_dir(tmp_path, "c"), "podcast"))
        grid = g._emotion_grid
        at = grid.getItemPosition(grid.indexOf(g.emotion_box))[:2]
        hook = grid.getItemPosition(grid.indexOf(g.hook_box))[:2]
        assert at != hook and at == (3, 2)
    finally:
        g.close()


class Frozen(datetime):
    @classmethod
    def now(cls, tz=None):
        return datetime(2026, 11, 28, 9, 0, 0)


def test_a_novel_from_before_opens_in_the_critique_and_saves_byte_for_byte(app, monkeypatch):
    from test_project_compat import _v1_project_dir
    import src.models.project as model
    from src.ui.grader_widget import GraderWidget
    monkeypatch.setattr(model, "datetime", Frozen)
    d, path = _v1_project_dir()
    try:
        p = WriterProject.load_project(str(path))
        p.save_project(str(path))
        first = path.read_bytes()
        before = sorted(f.name for f in d.iterdir())
        p = WriterProject.load_project(str(path))
        g = GraderWidget()
        g.set_project(p)
        assert list(g.report_checkboxes) == [
            ReportType.PACING, ReportType.VOICE, ReportType.TENSION, ReportType.PLOT,
            ReportType.DIALOG, ReportType.STYLE, ReportType.CANON, ReportType.GRAMMAR,
            ReportType.CHARACTER, ReportType.WORLDBUILDING]
        assert not g.emotion_box.isHidden() and not g.emotion_box.isChecked()
        g.close()
        p.save_project(str(path))
        assert path.read_bytes() == first
        assert sorted(f.name for f in d.iterdir()) == before
    finally:
        shutil.rmtree(d, ignore_errors=True)


@pytest.mark.parametrize("kind", list(pk.ORDER))
def test_a_project_of_each_kind_opens_in_the_critique_and_saves_unchanged(app, tmp_path, kind,
                                                                         monkeypatch):
    import src.models.project as model
    from kind_samples import build
    from src.ui.grader_widget import GraderWidget
    monkeypatch.setattr(model, "datetime", Frozen)
    folder = tmp_path / kind
    path = build(kind, folder).project_path

    def round_trip():
        q = WriterProject.load_project(path)
        g = GraderWidget()
        g.set_project(q)
        assert AnalysisKind.EMOTION not in g.report_checkboxes
        g.close()
        q.save_project(path)

    def files():
        return {str(f.relative_to(folder)): f.read_bytes()
                for f in sorted(Path(folder).rglob("*")) if f.is_file()
                and "backup_" not in f.name and "companion_state" not in f.name}
    round_trip()
    before = files()
    round_trip()
    assert files() == before


# ── Suggestions ────────────────────────────────────────────────────────

def _ctx():
    from src.ai import passage_critique as pc
    return pc.PassageContext(passage='She felt afraid. Mara gripped the rail. "Go back," Tom '
                                     'said.', before="The pier was long.",
                             after="The boat came in.", chapter="Chapter 2: The Pier",
                             characters="Mara: a pilot", voice="",
                             speakers='- "Go back," — Tom (tag)')


# Recorded before C.3 changed the prompt builder (round 63), with the avoided
# phrases fixed: the Suggestions prompts with no reading, byte for byte.
BEFORE = {"prompt": "996b9d97b1b08406c751b6043a6d5be4f6c23569",
          "focus": "f71fe8ef3725bdc541e4466cd0fbc20fe8d0a1e6",
          "more": "a2638896321cac4a04f6fa6d77ec183434e1cfc0",
          "fix": "ef9cf51248caaf73b184e8018530f29aa35afc57"}
READING = [{"name": "Mara", "emotion": "fear", "strength": 4, "also": "", "told": True,
            "quote": "She felt afraid"},
           {"name": "Tom", "emotion": "anger", "strength": 2, "also": "", "told": False,
            "quote": "Go back"}]


def _sha(text):
    return hashlib.sha1(text.encode()).hexdigest()


def _prompts(ctx, monkeypatch):
    from src.ai import passage_critique as pc
    from src.ai import rewrite_quality as rq
    monkeypatch.setattr(rq, "avoid_phrases", lambda: ["a chill ran down"])
    return {"prompt": pc.build_prompt(ctx, ""), "focus": pc.build_prompt(ctx, "more tension"),
            "more": pc.build_more_prompt(ctx, [pc.Suggestion("x")], 2),
            "fix": pc.build_fix_prompt(ctx, [(pc.Suggestion("x"), ["is empty"])], [], [0])}


def test_the_suggestions_prompt_is_unchanged_without_a_reading(monkeypatch):
    got = _prompts(_ctx(), monkeypatch)
    assert {k: _sha(v) for k, v in got.items()} == BEFORE


def test_with_a_reading_the_prompt_holds_it_and_the_rule_and_the_rest_is_unchanged(monkeypatch):
    from src.ai import emotion_suggestions as es
    plain = _prompts(_ctx(), monkeypatch)
    ctx = _ctx()
    es.apply(ctx, READING)
    got = _prompts(ctx, monkeypatch)
    block = cp.keep_block(READING)
    rule = cp.keep_rule(READING)
    assert block.startswith("WHAT THE CHARACTERS FEEL HERE (the app's reading; keep it unless")
    assert '- Mara: fear 4/5, shown by "She felt afraid"; told, not shown' in block
    assert '- Tom: anger 2/5, shown by "Go back"' in block and "told" not in block.split("\n")[-1]
    assert "changes Mara's fear" in rule
    p = got["prompt"]
    assert p.index(block) < p.index("Critique ONLY the passage") < p.index(rule)
    show = (f"SUGGESTION 4 (show the feeling):\n<a complete rewrite — "
            f"{cp.show_feeling(READING)['how']}>\nWHY: <one sentence>\n\n")
    assert show in p
    rest = p.replace(block + "\n\n", "", 1).replace(rule + "\n\n", "", 1).replace(show, "", 1)
    assert rest == plain["prompt"]
    for key in ("more", "fix"):
        assert rule in got[key]
        assert got[key].replace(rule + "\n\n", "", 1) == plain[key]


def test_show_the_feeling_only_where_a_character_is_told(monkeypatch):
    from src.ai import emotion_suggestions as es
    ctx = _ctx()
    es.apply(ctx, [dict(READING[0], told=False), READING[1]])
    assert ctx.show_feeling is None
    assert "show the feeling" not in _prompts(ctx, monkeypatch)["prompt"]
    ctx = _ctx()
    es.apply(ctx, READING)
    assert ctx.show_feeling["name"] == "Mara"


def test_suggestions_with_a_reading_offer_show_the_feeling_through_the_checks(monkeypatch):
    from src.ai import emotion_suggestions as es
    from src.ai import passage_critique as pc
    ctx = _ctx()
    es.apply(ctx, READING)
    rewrites = ["Fear sat in her chest. Mara gripped the rail. \"Go back,\" Tom said.",
                "Mara gripped the rail, afraid. \"Go back,\" Tom said.",
                "Afraid, Mara gripped the rail. \"Go back,\" Tom said.",
                "Mara's knuckles whitened on the rail. \"Go back,\" Tom said."]
    reply = ("WHAT WORKS:\n- clear\n\nWHAT DOESN'T WORK:\n- told\n\nORDER AND FLOW:\n- In order.\n\n"
             + "".join(f"SUGGESTION {i} ({a}):\n{t}\nWHY: better.\n\n" for i, (a, t) in enumerate(
                 zip(["tightened", "restructured", "new focus", "show the feeling"], rewrites), 1)))
    llm = FakeLLM(reply)
    result = pc.critique_passage(llm, ctx)
    angles = [s.angle for s in result.suggestions]
    assert "show the feeling" in angles and len(result.suggestions) == 4
    show = next(s for s in result.suggestions if s.angle == "show the feeling")
    assert show.why.startswith("Mara's fear is named, not shown.")
    from src.ui.improve_window import Version
    from src.ui import improve_window
    v = Version(show.text, "suggestions", kind="show", angle=show.angle)

    class W:
        versions = [v]
    assert improve_window.ImproveWindow.label(W(), v).startswith("Suggestion 1 · show the "
                                                                   "feeling")


def test_the_reading_is_reused_from_the_tests_tab_when_current_else_read_first(tmp_path,
                                                                             monkeypatch):
    from src.ai import emotion_suggestions as es
    monkeypatch.setattr(ct, "choice", lambda: ct.Choice("claude", "", "default"))
    p = _project(tmp_path)
    ch = p.manuscript.chapters[1]
    start, end = 0, CHAPTER.index("\n", CHAPTER.index("Jonah stepped back"))
    llm = FakeLLM("CHARACTER: Mara\nFELT: fear | 4\nSHOWN BY: \"hands would not stop "
                  "shaking\" [1]\nTOLD OR SHOWN: SHOWN\nEND\n")
    said = []
    items, source = es.reading(p, ch, CHAPTER, start, end, llm, said.append)
    assert source == "read" and len(llm.calls) == 1 and said == [es.READING]
    assert items[0]["name"] == "Mara" and items[0]["emotion"] == "fear"
    assert ct.stored(p, "c2") == []                                     # nothing new stored
    kept = ct.result(ct.EMOTION, ct.MODEL, cp.Passage(CHAPTER[:len(SCENE_1)], 0), ch,
                     model=MODEL, items=[{"name": "Mara", "emotion": "sadness", "strength": 3,
                                          "quote": "", "told": False}])
    ct.store(p, kept)
    items, source = es.reading(p, ch, CHAPTER, start, end, llm)
    assert source == "kept" and len(llm.calls) == 1 and items[0]["emotion"] == "sadness"
    changed = "Now " + CHAPTER
    items, source = es.reading(p, ch, changed, start, end, None)
    assert (items, source) == ([], "")                                  # no model: nothing
    mine = FakeLLM(llm.reply)
    monkeypatch.setattr(ct, "choice", lambda: ct.Choice(MODEL, "mlx:" + MODEL, "Character"))
    monkeypatch.setattr(ct, "build_llm", lambda chosen: mine)
    items, source = es.reading(p, ch, changed, start + 4, end + 4, llm)
    assert source == "read" and len(mine.calls) == 1 and len(llm.calls) == 1   # the Character
    true = _project(_dir(tmp_path, "t"),
                    true_story=True)
    assert es.reading(true, true.manuscript.chapters[1], CHAPTER, start, end, llm)[0] == []


def test_the_worker_adds_the_reading_and_says_so(tmp_path, monkeypatch):
    from src.ui.passage_critique_dialog import SuggestionWorker
    monkeypatch.setattr(ct, "choice", lambda: ct.Choice("claude", "", "default"))
    p = _project(tmp_path)
    ch = p.manuscript.chapters[1]
    prompts = []

    def reply(prompt):
        prompts.append(prompt)
        if "THE PASSAGE (paragraphs numbered)" in prompt:
            return ("CHARACTER: Mara\nFELT: fear | 4\nSHOWN BY: \"hands would not stop "
                    "shaking\" [1]\nTOLD OR SHOWN: TOLD\nEND\n")
        return "WHAT WORKS:\n- fine\n\nSUGGESTION 1 (tightened):\nMara shook.\nWHY: short.\n"
    llm = FakeLLM(reply)
    end = len(SCENE_1)
    w = SuggestionWorker(p, ch, CHAPTER, 0, end, "", llm_factory=lambda: (llm, ""),
                         search_factory=lambda project: None, review=False)
    said = []
    w.progress.connect(said.append)
    w.run()
    assert w.emotion_from == "read" and any("one more call" in m for m in said)
    assert any("WHAT THE CHARACTERS FEEL HERE" in q and "show the feeling" in q
               for q in prompts)
    # with no Character tier (T2) nothing is read: the Suggestions as before
    monkeypatch.setattr(ct, "choice", lambda: None)
    prompts.clear()
    w = SuggestionWorker(p, ch, CHAPTER, 0, end, "", llm_factory=lambda: (llm, ""),
                         search_factory=lambda project: None, review=False)
    w.run()
    assert w.emotion_from == "" and not any("WHAT THE CHARACTERS FEEL" in q for q in prompts)
    assert not any("THE PASSAGE (paragraphs numbered)" in q for q in prompts)


def test_with_no_model_suggestions_are_unchanged(tmp_path, monkeypatch):
    from src.ai import emotion_suggestions as es
    p = _project(tmp_path)
    ctx = _ctx()
    before = dict(vars(ctx))
    assert es.add(ctx, p, p.manuscript.chapters[1], CHAPTER, 0, len(SCENE_1), None) == ""
    assert vars(ctx) == before


# ── The rewrite check ──────────────────────────────────────────────────

def test_the_rewrite_check_notes_a_changed_emotion_only_with_a_reading():
    from src.ai.rewrite_quality import check_rewrite
    original = "Mara trembled at the rail, afraid of the water."
    calm = "Mara stood calm and steady at the rail, watching the water."
    reading = [{"name": "Mara", "emotion": "fear", "strength": 4}]
    with_note = check_rewrite(original, calm, known_names=["Mara"], emotion=reading)
    assert "changes Mara's fear to calm" in with_note.minor and with_note.ok
    plain = check_rewrite(original, calm, known_names=["Mara"])
    assert not any("changes Mara" in m for m in plain.minor)
    assert with_note.serious == plain.serious
    same = check_rewrite(original, "Mara shook at the rail, terrified of the water.",
                         known_names=["Mara"], emotion=reading)
    assert not any("changes Mara" in m for m in same.minor)


def test_the_safety_check_reports_the_tick(tmp_path):
    import check_project_safety as cps
    p = _project(tmp_path)
    assert cps._emotion_line(p) == ""
    er.remember_tick(p, True)
    assert cps._emotion_line(p) == "Critique: the Emotion report is ticked"
    er.remember_tick(p, False)
    assert er.TICK_KEY not in rs.load(p)
