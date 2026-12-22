"""X.12: the drafting and revising prompts mended (``src/ai/prompt_mends.py``).

- as before: with ``OLD_WAY`` every request in this area is the stored copy
  X.9 made (``tests/data/x9_requests_before.json``); with only the kind's
  mend on, a Novel's are too (step 1 changes nothing for a Novel);
- for a podcast, a journalism piece and a video series: no prompt in this
  area says "chapter", "novel", "book" or "manuscript";
- the beat is told its kind's form; a Novel's beat as before;
- no rule twice in a built prompt (sentences of over six words);
- the contradictions of step 2 cannot be built (one test each);
- every prompt in this area is in the prompt bank;
- beat talk's first turn on a small model asks the critique and the
  question only; a mid model's as before;
- the Rephrase window's found world context and thesaurus are not under
  "Scene:";
- rule 11: a project from before opens and saves unchanged.

Invented text only; stand-in models only.
"""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import sys
import tempfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))

ROOT = Path(__file__).resolve().parents[1]
BEFORE = ROOT / "tests" / "data" / "x9_requests_before.json"

#: Words no prompt here may use for a kind that is not a Novel (none of
#: them is a podcast's, a video series' or a journalism piece's own word).
NOVEL_WORDS = re.compile(r"(?i)\b(chapters?|novels?|novellas?|books?|manuscripts?|fiction)\b")
OTHER_KINDS = ("podcast", "journalism", "video_series")


@pytest.fixture
def pm():
    from src.ai import prompt_mends
    old, off = prompt_mends.OLD_WAY, set(prompt_mends.OFF)
    yield prompt_mends
    prompt_mends.OLD_WAY, prompt_mends.OFF = old, off


def _project(kind: str = "novel"):
    from src.models import project_kind as pk
    from src.models.project import Chapter, Character, Manuscript, WriterProject
    p = WriterProject(name="Night Shift", manuscript=Manuscript(title="Night Shift"))
    p.manuscript.chapters = [Chapter(id="c1", number=1, title="The Ferry",
                                     content="Mara waited at the quay. The ferry was late."),
                             Chapter(id="c2", number=2, title="The Ledger",
                                     content="Owen found the ledger under the casks.")]
    p.characters = [Character(id="m", name="Mara Penhallow", character_type="protagonist"),
                    Character(id="o", name="Owen Darrow", character_type="major")]
    if kind != "novel":
        pk.set_kind(p, kind)
    return p


# ── As before ────────────────────────────────────────────────────────

@pytest.fixture(scope="module")
def big():
    from tests.fits import big_project, env, tasks
    tmp = Path(tempfile.mkdtemp(prefix="x12_"))
    with env.isolated(tmp):
        b = big_project.build(tmp / "big")
        tasks.prepare(b)
        yield b
    shutil.rmtree(tmp, ignore_errors=True)


def _h(s):
    return hashlib.sha256((s or "").encode()).hexdigest()


def _before():
    data = json.loads(BEFORE.read_text())
    return {k: v for k, v in data.items() if not k.startswith("_")}


#: X.9's own changes on purpose (its test skips them too).
X9_CHANGED = {"draft: ideas for the chapter", "read aloud: prepare for speech"}


def _same_as_before(big, key):
    from tests.fits import sweep, tasks
    from src.models import project_kind as pk
    name, case_key = key.split("|")
    c, o, t = case_key.split("/")
    pk.set_current(big.project)
    with tasks.as_recorded(name):           # round 297: the builder's input as when copied
        _f, rec, _r = sweep.run(tasks.TASKS[name], (int(c), int(o), t), big)
    was = _before()[key]
    got = [[_h(s.prompt), _h(s.system), _h(json.dumps(s.history, sort_keys=True))]
           for s in rec.sent]
    assert len(got) == len(was)
    for i, (w, g) in enumerate(zip(was, got)):
        for j, what in enumerate(("prompt", "system", "history")):
            if w[j] is not None:
                assert w[j] == g[j], f"{key}: request {i + 1}: the {what} changed"


@pytest.mark.parametrize("key", sorted(k for k in _before() if k.split("|")[0] not in X9_CHANGED))
def test_the_old_way_sends_what_was_sent_before(big, pm, key):
    pm.OLD_WAY = True
    _same_as_before(big, key)


@pytest.mark.parametrize("key", sorted(k for k in _before() if k.split("|")[0] not in X9_CHANGED))
def test_a_novel_is_unchanged_by_the_kind_of_writing(big, pm, key):
    """Step 1 alone (every other mend off): a Novel's requests as before."""
    pm.OFF = set(pm.CHANGES) - {"kind"}
    _same_as_before(big, key)


# ── The kind of writing (P1, P2) ─────────────────────────────────────

def _systems(p):
    """Every system prompt in this area, at every tier, for project ``p``."""
    from src.ai import beat_prompts, draft_prompts, lf_fit, passage_work, prompt_mends, \
        revise_prompts
    from src.ai.long_form_writer_agent import EXECUTE_SYSTEM_PROMPT, PLAN_SYSTEM_PROMPT
    out = {}
    for tier in ("small", "mid", "large"):
        for job, task in (("draft.interview", "interview"), ("draft.payoff", "interview"),
                          ("draft.ideas", "ideas"), ("draft.outline", "outline"),
                          ("draft.beat", "long_form"), ("plan.told", "outline")):
            out[f"{job}/{tier}"] = draft_prompts.system(job, tier, p, task=task)
        for job in prompt_mends.MENDS:
            out[f"{job}/{tier}"] = draft_prompts.system(job, tier, p,
                                                        task=prompt_mends.draft_task(job))
        for job, task in (("revise.notes", "notes"), ("revise.passage", "revise"),
                          ("revise.mend", "revise"), ("revise.join", "revise"),
                          ("revise.talk", "revise_talk")):
            for explain in (False, True):
                out[f"{job}/{tier}/{explain}"] = revise_prompts.system(job, tier, p, task=task,
                                                                       explain=explain)
        for explain in (False, True):
            out[f"passage.rephrase/{tier}/{explain}"] = passage_work.system(tier, p, explain)
    for job in beat_prompts.TASKS:
        out[job] = beat_prompts.system(job, None, p)
    for which, old in (("plan", PLAN_SYSTEM_PROMPT), ("execute", EXECUTE_SYSTEM_PROMPT)):
        # the lookup tools' block keeps its tools' own names ("lookup_chapter")
        # (the block follows the last rule of "=" and is left out here)
        out[f"lf.{which}"] = lf_fit.system(which, old, None, p, "").rsplit("=" * 60, 1)[0]
    return out


@pytest.mark.parametrize("kind", OTHER_KINDS)
def test_no_system_prompt_here_says_chapter_for_another_kind(kind):
    from src.models import project_kind as pk
    p = _project(kind)
    pk.set_current(p)
    try:
        bad = {k: NOVEL_WORDS.findall(v) for k, v in _systems(p).items() if NOVEL_WORDS.search(v)}
    finally:
        pk.set_current(None)
    assert bad == {}


def _requests(p):
    """The instructions this area writes into its requests (the material is
    the invented project's, which holds none of the words)."""
    from src.ai import beat_questions, beat_reshape, beat_seams, beat_talk, passage_work, talk
    from src.ai import request_fit
    beat = {"id": "b1", "text": "The ferry", "description": "Mara waits; the ferry is late.",
            "people": ["Mara Penhallow"], "place": "the quay", "words": 300}
    out = {}
    for turns in ([], [talk.Turn("model", "What does she want?"),
                       talk.Turn("writer", "To leave.")]):
        out[f"talk/{len(turns)}"] = request_fit.text_of(beat_talk.parts_for(
            beat, 2, 3, "", turns, most=4, project=p))
    out["talk/short"] = request_fit.text_of(beat_talk.parts_for(
        beat, 2, 3, "", [], most=2, short="Return JSON only: {}", project=p))
    out["questions"] = beat_questions._prompt(beat, 2, 3, "", p)
    out["reshape"] = beat_reshape._prompt(beat, 0, "Make it night.", p)
    out["seams"] = beat_seams.prompt_for(beat_seams.Seam(0, 0, 10, "Mara waited.\n\nOwen ran."),
                                         "", p)
    out["rephrase format"] = passage_work.format_text(3, True)
    return out


@pytest.mark.parametrize("kind", OTHER_KINDS)
def test_no_request_here_says_chapter_for_another_kind(kind):
    from src.models import project_kind as pk
    p = _project(kind)
    pk.set_current(p)
    try:
        bad = {k: NOVEL_WORDS.findall(v) for k, v in _requests(p).items()
               if NOVEL_WORDS.search(v)}
    finally:
        pk.set_current(None)
    assert bad == {}


def test_the_kinds_line_in_the_house_rules_says_neither_word():
    from src.ai import house_rules
    for kind in OTHER_KINDS:
        line = house_rules._kind_words(_project(kind))
        assert line and not NOVEL_WORDS.search(line), line


def test_a_podcast_beat_is_told_its_form_and_a_novels_is_not(pm):
    from src.ai import draft_prompts
    novel = draft_prompts.system("draft.beat", "mid", _project(), task="long_form")
    assert "You draft fiction" in novel and "HOST:" not in novel
    pod = draft_prompts.system("draft.beat", "mid", _project("podcast"), task="long_form")
    assert "HOST:" in pod and "fiction" not in pod and "episode" in pod
    art = draft_prompts.system("draft.beat", "large", _project("journalism"), task="long_form")
    assert "article" in art and "Show it in scene" not in art and "speaker labels" in art
    video = draft_prompts.system("draft.beat", "mid", _project("video_series"), task="long_form")
    assert "[VISUAL: …]" in video
    pm.OFF = {"kind"}
    assert "You draft fiction" in draft_prompts.system("draft.beat", "mid", _project("podcast"),
                                                       task="long_form")


# ── Said once (P4) ───────────────────────────────────────────────────

def _sentences(text):
    out = []
    for s in re.split(r"(?<=[.!?:])\s+|\n+", text or ""):
        s = " ".join(s.split()).strip(" -•")
        if len(s.split()) > 6:
            out.append(s.lower())
    return out


def _repeats(text):
    seen, twice = set(), set()
    for s in _sentences(text):
        if s in seen:
            twice.add(s)
        seen.add(s)
    return twice


@pytest.fixture(scope="module")
def drafted():
    """The made-up drafting project with a do-not-write list and a beat
    session, the engine's built requests for one beat."""
    import drafting_project as dp
    from src.data import prose_extras
    tmp = Path(tempfile.mkdtemp(prefix="x12d_"))
    p = dp.build(tmp)
    prose_extras.set_rules(p.prose_profile, ["suddenly", "all of a sudden"])
    yield p
    shutil.rmtree(tmp, ignore_errors=True)


class _Say:
    """A stand-in that records what it is sent and answers prose."""
    model_name = "stand-in"

    def __init__(self, reply="He stood in the dark and listened to the ship."):
        self.sent, self.reply = [], reply

    def generate_text(self, prompt, system_prompt="", **kw):
        self.sent.append((prompt, system_prompt))
        return self.reply


def _engine(p, llm):
    from src.ai import beat_draft as bd
    ch = p.manuscript.chapters[6]
    beats = bd.plan_beats(ch, 1200)
    run = bd.Run(p, ch, llm, tier="mid", beats=beats)
    return run, run.engine()


def test_no_rule_is_said_twice_in_a_built_prompt(drafted):
    from src.ai import draft_prompts, passage_work, prompt_mends as pm, revise_prompts
    llm = _Say()
    run, eng = _engine(drafted, llm)
    built = {"beat": draft_prompts.system("draft.beat", "mid", drafted, task="long_form")
             + "\n" + eng.request([0])}
    for job in pm.MENDS:
        built[job] = draft_prompts.system(job, "mid", drafted, task=pm.draft_task(job))
    for explain in (False, True):
        built[f"revise {explain}"] = revise_prompts.system("revise.passage", "mid", drafted,
                                                           task="revise", explain=explain)
        built[f"rephrase {explain}"] = passage_work.system("mid", drafted, explain) + "\n" \
            + passage_work.format_text(3, explain)
    twice = {k: _repeats(v) for k, v in built.items() if _repeats(v)}
    assert twice == {}


def test_the_do_not_write_list_is_said_once(drafted):
    from src.ai import draft_prompts
    llm = _Say()
    run, eng = _engine(drafted, llm)
    text = draft_prompts.system("draft.beat", "mid", drafted, task="long_form") + "\n" \
        + eng.request([0])
    assert text.count("all of a sudden") == 1          # the house rules' line, not the brief's
    assert "Never write:" not in eng.request([0])


def test_the_beats_description_is_said_once(drafted):
    run, eng = _engine(drafted, _Say())
    desc = " ".join(str(eng.beats[0].get("description") or "").split())
    assert desc
    text = " ".join(eng.request([0]).split())
    assert text.count(desc) == 1
    assert "<- WRITE THIS (BEAT 1 below)" in text


def test_the_old_way_says_the_beat_three_times_as_before(drafted, pm):
    pm.OLD_WAY = True
    run, eng = _engine(drafted, _Say())
    desc = " ".join(str(eng.beats[0].get("description") or "").split())
    assert " ".join(eng.request([0]).split()).count(desc) >= 2


# ── Rules that contradict the task (P3) ──────────────────────────────

SAY_SO = "If the project does not say, say so"


def test_a_prose_only_task_is_not_told_to_say_so():
    from src.ai import beat_prompts, draft_prompts, house_rules, prompt_mends as pm
    for task in house_rules.PROSE_ONLY:
        assert SAY_SO not in house_rules.block(task, "mid")
        assert "Do not invent story facts." in house_rules.block(task, "mid")
    assert SAY_SO not in draft_prompts.system("draft.beat", "small", None, task="long_form")
    assert SAY_SO not in beat_prompts.system("beat.seams")
    assert SAY_SO in house_rules.block("chat", "mid")           # a task that may answer


def test_a_why_line_is_never_beside_passage_only(pm):
    from src.ai import passage_work, revise_prompts
    for off in (set(), {"format_last"}):
        pm.OFF = off
        for tier in ("small", "mid"):
            r = revise_prompts.system("revise.passage", tier, None, task="revise", explain=True)
            assert "passage only" not in r and "no commentary" not in r
            m = revise_prompts.system("revise.mend", tier, None, task="revise", explain=True)
            assert "passage only" not in m
            ph = passage_work.system(tier, None, True)
            assert "nothing else" not in ph and "No commentary" not in ph
    pm.OFF = set()
    assert "WHY:" in revise_prompts.format_part("revise.passage", True)
    assert "WHY:" in passage_work.format_text(3, True)


def test_sharpen_and_mend_ending_ask_for_the_sentence_and_the_paragraph(drafted, monkeypatch):
    from types import SimpleNamespace
    from src.ai import draft_checks
    flat = "It was a strange and difficult night."
    monkeypatch.setattr(draft_checks, "flat", lambda *a, **k: [SimpleNamespace(
        sentence=flat, score=9.0)])
    llm = _Say("The wind came off the Forth and smelled of tar.")
    run, eng = _engine(drafted, llm)
    eng.sharpen(0, flat + " He went below.")
    text = "He went below.\n\nIn the end it had all been worth it, and he knew it."
    run._mend_ending(0, text)
    systems = [s for _p, s in llm.sent]
    assert systems, "the stand-in was asked"
    for s in systems:
        assert "whole passage" not in s
    assert any("one sentence" in s for s in systems)
    assert any("last paragraph" in s for s in systems)


def test_a_mend_is_not_given_the_outlines_rules():
    from src.ai import draft_prompts, prompt_mends as pm
    for job in pm.MENDS:
        s = draft_prompts.system(job, "mid", None, task=pm.draft_task(job))
        assert "the outline ends it" not in s and "the chapter so far has them" not in s
    beat = draft_prompts.system("draft.beat", "mid", None, task="long_form")
    assert "the outline ends it" in beat


# ── The format, once, last ───────────────────────────────────────────

def test_the_beats_format_is_said_once_and_last(drafted):
    from src.ai import draft_prompts
    run, eng = _engine(drafted, _Say())
    system = draft_prompts.system("draft.beat", "mid", drafted, task="long_form")
    prompt = eng.request([0])
    assert "prose only" not in system
    assert prompt.rstrip().endswith("and stop where it ends.")
    assert prompt.count("prose only") == 1


def test_the_revisions_format_is_last(drafted):
    from src.ai import revise_engine as re_, revise_notes as rn
    ch = drafted.manuscript.chapters[4]
    eng = re_.Engine(drafted, ch, None, llm=None, tier="mid")
    eng.text = ch.content
    para = ch.content.split("\n\n")[2]
    start = ch.content.index(para)
    note = rn.Note(problem="Too long.", fix="Cut it.", weight="major", by="writer",
                   state="taken", words="cut it")
    passage = re_.Passage(start, start + len(para), [note], para)
    eng.explain = True
    prompt = eng.request(passage)
    assert prompt.rstrip().endswith("That line is not part of the passage.")


# ── The bank (P6) ────────────────────────────────────────────────────

def test_every_prompt_here_is_in_the_bank():
    import src.ai.long_form_writer_agent  # noqa: F401  (registers lf.*)
    from src.ai import beat_prompts, draft_prompts, passage_work, prompt_bank, \
        revise_prompts  # noqa: F401
    want = {"draft.interview", "draft.payoff", "draft.ideas", "draft.outline", "draft.beat",
            "draft.revise", "draft.join", "draft.sharpen", "draft.ending", "plan.told",
            "revise.notes", "revise.passage", "revise.mend", "revise.talk", "revise.join",
            "passage.rephrase", "beat.talk", "beat.questions", "beat.reshape", "beat.seams",
            "beat.talk.first", "lf.plan", "lf.execute"}
    assert want <= set(prompt_bank.jobs())


def test_the_talks_get_the_house_rules_and_the_old_way_does_not(pm):
    from src.ai import beat_prompts
    for job in beat_prompts.TASKS:
        if job in beat_prompts.NO_RULES:
            continue
        assert "=== HOUSE RULES ===" in beat_prompts.system(job)
    pm.OFF = {"bank"}
    assert beat_prompts.system("beat.talk") == beat_prompts.TALK


def test_the_long_form_writer_gets_the_house_rules_and_its_tiers_lookups(pm):
    from src.ai import lf_fit
    from src.ai.long_form_writer_agent import EXECUTE_SYSTEM_PROMPT
    from src.ai.project_lookup import LOOKUP_TOOLS_PROMPT_BLOCK as full
    got = lf_fit.system("execute", EXECUTE_SYSTEM_PROMPT, None, None, full)
    assert "=== HOUSE RULES ===" in got
    pm.OFF = {"bank"}
    assert lf_fit.system("execute", EXECUTE_SYSTEM_PROMPT, None, None, full) == \
        f"{EXECUTE_SYSTEM_PROMPT}\n\n{'=' * 60}\n{full}"


# ── Beat talk on a small model (P12) ─────────────────────────────────

def test_the_first_turn_on_a_small_model_asks_critique_and_question_only(monkeypatch, pm):
    from src.ai import beat_prompts, beat_talk, request_fit
    beat = {"id": "b1", "text": "The ferry", "description": "Mara waits; the ferry is late."}
    monkeypatch.setattr(beat_prompts, "_tier", lambda llm: "small")
    short = beat_prompts.first_turn(object())
    assert short == beat_prompts.FIRST_SHORT
    text = request_fit.text_of(beat_talk.parts_for(beat, 0, 3, "", [], most=2, short=short))
    assert '"critique"' in text and '"question"' in text
    assert '"change"' not in text and "no reply from the writer" not in text
    monkeypatch.setattr(beat_prompts, "_tier", lambda llm: "mid")
    assert beat_prompts.first_turn(object()) == ""
    full = request_fit.text_of(beat_talk.parts_for(beat, 0, 3, "", [], most=4))
    assert '"change"' in full


def test_a_small_models_short_step_is_read(monkeypatch):
    from src.ai import beat_prompts, beat_talk

    class Reply:
        model_name = "stand-in"

        def generate_text(self, prompt, system_prompt="", **kw):
            return json.dumps({"critique": "It repeats the last beat.", "ready": False,
                               "question": "What changes for Mara here?"})
    monkeypatch.setattr(beat_prompts, "_tier", lambda llm: "small")
    beat = {"id": "b1", "text": "The ferry", "description": "Mara waits; the ferry is late."}
    st = beat_talk.step(Reply(), beat, 0, 3, "", [], most=2)
    assert st is not None and st.question == "What changes for Mara here?"
    assert st.critique == "It repeats the last beat." and st.reading is None


# ── The Rephrase window (P11) ────────────────────────────────────────

def test_found_world_and_thesaurus_are_not_under_scene(pm):
    from src.ai import rephrase_fit
    got = rephrase_fit.scene_and_found("Night at the quay.", "Thesaurus synonyms: dark: dim",
                                       "Greywater: a drowned harbour town.")
    line = rephrase_fit.scene_line(got)
    assert line.startswith("Scene: Night at the quay.\n")
    assert "Scene: Night at the quay.\n=== THESAURUS" in line
    assert "=== WORLDBUILDING REFERENCE" in line and "Greywater" in line.split("REFERENCE")[1]
    alone = rephrase_fit.scene_line(rephrase_fit.scene_and_found("", "", "Greywater."))
    assert not alone.startswith("Scene:")
    pm.OLD_WAY = True
    old = rephrase_fit.scene_and_found("Night.", "Thesaurus synonyms: dark: dim", "Greywater.")
    assert old == "Night.\nThesaurus synonyms: dark: dim\nWORLDBUILDING CONTEXT:\nGreywater."
    assert rephrase_fit.scene_line(old) == "Scene: " + old


# ── Rule 11 ──────────────────────────────────────────────────────────

def test_a_project_from_before_opens_and_saves_unchanged(tmp_path):
    """Nothing here is stored: the prompts change, never the project."""
    from src.models.project import WriterProject
    p = _project()
    path = tmp_path / "p.json"
    path.write_text(p.model_dump_json(), encoding="utf-8")
    before = path.read_bytes()
    again = WriterProject.model_validate_json(path.read_text(encoding="utf-8"))
    from src.ai import draft_prompts
    draft_prompts.system("draft.beat", "mid", again, task="long_form")
    path.write_text(again.model_dump_json(), encoding="utf-8")
    assert path.read_bytes() == before


def test_reshape_was_put_back_and_sends_what_it_sent_before(pm):
    """Measured on the box, reshape with the house rules fell (11 of 12
    right in two runs of three, 12 of 12 before): it keeps its own line."""
    from src.ai import beat_prompts
    assert "beat.reshape" in beat_prompts.NO_RULES
    assert beat_prompts.system("beat.reshape") == beat_prompts.RESHAPE
    from src.ai import prompt_bank
    assert prompt_bank.get("beat.reshape", "small", "") == beat_prompts.RESHAPE
