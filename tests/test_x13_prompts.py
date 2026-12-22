"""X.13: the critique, check and chat prompts mended (``src/ai/chat_short.py``,
``src/ai/check_prompts.py``, X.13's switches in ``src/ai/prompt_mends.py``).

- as before: with X.13's switches off every request of every task in the
  sweep is the stored copy made before this piece
  (``tests/data/x13_requests_before.json``, six cases a task);
- a Novel with the switches on: every request as before, except the faults
  mended on purpose (listed) and a small model's short prompts;
- a small model gets the short version of each chat mode, under half the
  full one's words, every rule in it found in the full one; mid and above
  get today's text;
- for a podcast, a journalism piece and a video series: no prompt in this
  area says "chapter", "novel", "book" or "manuscript" (a block's name in
  capitals keeps its words, as the block it names does); the writer's text
  is never changed;
- no code comment and no emoji in a built prompt of this area;
- the Worldbuilding chat uses the Worldbuilding model when one is set;
- Write mode on an 8,192 model leaves at least half the context for the
  writing; story check on a small model asks its two jobs apart;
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
BEFORE = ROOT / "tests" / "data" / "x13_requests_before.json"

NOVEL_WORDS = re.compile(r"(?i)\b(chapters?|novels?|novellas?|books?|manuscripts?|fiction)\b")
#: A block's name in capitals ("CURRENT CHAPTER CONTENT") keeps its words.
CAPS = re.compile(r"\b[A-Z][A-Z'’\-]*(?:\s+[A-Z][A-Z'’\-]*)*\b")
OTHER_KINDS = ("podcast", "journalism", "video_series")
EMOJI = re.compile("[\U0001F300-\U0001FAFF☀-⛿✀-➿️]")
CODE_COMMENT = re.compile(r"(?m)(?:^|\s)#\s+[A-Za-z]")

#: X.13's changes on purpose for a Novel at every size (each a fault in step 4).
CHANGED_ON_PURPOSE = {
    # (P10, the judges' answer line, was measured and put back: as before)
    # P7: no code comment, no emoji
    "promise check", "analyze: promises",
    # the passage critique: no "give one option" beside three rewrites
    "passage critique", "passage: suggest",
    # P4 (the anchor rule once) and P8 (the real figure in the chapter's label)
    "critique: pacing", "critique: voice", "critique: tension", "critique: plot",
    "critique: dialog", "critique: style", "critique: canon", "critique: grammar",
    "critique: character", "critique: worldbuilding"}
#: A small model's (and a Large one held to the small wording on 8,192):
#: the short prompts; story check's two jobs apart.
SMALL_ONLY = {"chat: chapter_focus", "chat: plot", "chat: worldbuilding", "chat: writer",
              "plot tab: discuss"}            # story check's split was put back (as before)


@pytest.fixture
def pm():
    from src.ai import prompt_mends
    old, off = prompt_mends.OLD_WAY, set(prompt_mends.OFF)
    yield prompt_mends
    prompt_mends.OLD_WAY, prompt_mends.OFF = old, off


def _x13(pm):
    return set(pm.CHANGES[pm.CHANGES.index("chat_short"):])


def _x13b(pm):
    """X.13b's changes (the voice prompts), tested in test_voice_block.py:
    kept off where this file compares X.13's own."""
    return set(pm.CHANGES[pm.CHANGES.index("voice_upto"):])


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


#: A key or value the app reads ("chapter", "Chapter Title") or the kind's
#: own note ("Each 'chapter' below is one episode") keeps its words.
SHORT_QUOTE = re.compile(r"\"[^\"\s]+(?: [^\"\s]+)?\"|'[^'\s]+'")


def _bare(text: str) -> str:
    """``text`` without the names of blocks in capitals and short quoted keys."""
    text = SHORT_QUOTE.sub("", text or "")
    return CAPS.sub(lambda m: "" if NOVEL_WORDS.search(m.group(0)) else m.group(0), text)


# ── As before ────────────────────────────────────────────────────────

@pytest.fixture(scope="module")
def big():
    from tests.fits import big_project, env, tasks
    tmp = Path(tempfile.mkdtemp(prefix="x13_"))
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


def _tasks():
    return sorted({k.split("|")[0] for k in _before()})


def _differs(big, key) -> list:
    """What differs from the stored copy for ``key`` ([] when nothing)."""
    from tests.fits import sweep, tasks
    from src.models import project_kind as pk
    name, case_key = key.split("|")
    c, o, t = case_key.split("/")
    pk.set_current(big.project)
    with tasks.as_recorded(name):           # round 297: the builder's input as when copied
        _f, rec, _r = sweep.run(tasks.TASKS[name], (int(c), int(o), t), big)
    was = _before()[key]
    if was is None:
        return []
    got = [[_h(s.prompt), _h(s.system), _h(json.dumps(s.history, sort_keys=True)),
            s.asked_tokens] for s in rec.sent]
    if len(got) != len(was):
        return [f"{len(was)} requests before, {len(got)} now"]
    out = []
    for i, (w, g) in enumerate(zip(was, got)):
        for j, what in enumerate(("prompt", "system", "history", "reply asked")):
            if w[j] is not None and w[j] != g[j]:
                out.append(f"request {i + 1}: the {what}")
    return out


@pytest.mark.parametrize("name", _tasks())
def test_with_x13s_switches_off_every_request_is_as_before(big, pm, name):
    pm.OFF = _x13(pm)
    bad = {k: d for k in sorted(_before()) if k.split("|")[0] == name
           for d in [_differs(big, k)] if d}
    assert bad == {}


def _small(case_key: str) -> bool:
    c, _o, t = case_key.split("/")
    return t == "small" or (t == "large" and int(c) <= 8192)


@pytest.mark.parametrize("name", sorted(set(_tasks()) - CHANGED_ON_PURPOSE))
def test_a_novel_is_sent_what_it_was_but_the_listed(big, pm, name):
    pm.OFF = pm.OFF | _x13b(pm)
    bad = {}
    for k in sorted(_before()):
        task, case_key = k.split("|")
        if task != name or (task in SMALL_ONLY and _small(case_key)):
            continue
        d = _differs(big, k)
        if d:
            bad[k] = d
    assert bad == {}


@pytest.mark.parametrize("name", sorted(SMALL_ONLY))
def test_the_small_only_changes_are_small_only(big, pm, name):
    """A mid or roomier model's requests are as before."""
    pm.OFF = pm.OFF | _x13b(pm)
    keys = [k for k in _before() if k.startswith(name + "|") and not _small(k.split("|")[1])]
    assert keys
    assert {k: d for k in keys for d in [_differs(big, k)] if d} == {}


# ── The chat's short prompts (P5) ────────────────────────────────────

@pytest.fixture(scope="module")
def bank():
    import src.ui.main_window  # noqa: F401  (registers the chat's prompts)
    from src.ai import chat_short, prompt_bank
    chat_short.register()
    return prompt_bank


@pytest.mark.parametrize("job", sorted(__import__("src.ai.chat_short", fromlist=["RULES"]).RULES))
def test_a_short_prompt_is_under_half_and_says_nothing_new(job):
    from src.ai import chat_short
    short, full = chat_short.short(job), chat_short.full(job)
    assert len(short.split()) < len(full.split()) / 2
    for rule, words in chat_short.RULES[job]:
        assert words in full, f"{job}: {rule[:40]!r} is not in the full prompt"
        assert rule in short


@pytest.mark.parametrize("job", chat_short_jobs := ("chat.writer.prose", "chat.writer.outline",
                                                    "chat.chapter_focus", "chat.plot",
                                                    "chat.worldbuilding", "plot.assistant"))
def test_a_small_model_gets_the_short_one_and_the_rest_todays(bank, pm, job):
    from src.ai import chat_short
    assert bank.get(job, "small") == chat_short.short(job)
    for tier in ("mid", "large", "frontier"):
        assert bank.get(job, tier) == chat_short.full(job)
    pm.OFF = pm.OFF | {"chat_short", "plot_short"}
    assert bank.get(job, "small") == chat_short.full(job)


def test_chat_system_gives_each_mode_its_tiers_version(bank):
    from src.ai import chat_short
    assert bank.chat_system("writer", "small", "") == chat_short.short("chat.writer.prose")
    assert bank.chat_system("writer", "small", "outline") == chat_short.short("chat.writer.outline")
    assert bank.chat_system("writer", "mid", "") == chat_short.full("chat.writer.prose")
    for mode in ("chapter_focus", "plot", "worldbuilding"):
        assert bank.chat_system(mode, "small", "", "Tell me") == chat_short.short(f"chat.{mode}")
        assert bank.chat_system(mode, "large", "", "Tell me") == chat_short.full(f"chat.{mode}")


def test_the_actions_and_insertion_blocks_are_short_only_for_a_small_model():
    from src.ai import chat_short
    from src.ai.chat_actions import ACTIONS_PROMPT_BLOCK
    from src.ai.edit_insertion_tool import EDIT_INSERTION_PROMPT_BLOCK
    assert chat_short.actions_block("mid") == ACTIONS_PROMPT_BLOCK
    assert chat_short.insertion_block("large") == EDIT_INSERTION_PROMPT_BLOCK
    assert chat_short.actions_block("small") == chat_short.short("chat.actions")
    assert chat_short.insertion_block("small") == chat_short.short("chat.insertion")


def test_the_short_prompts_keep_the_tags_the_app_reads():
    """Every tag a short prompt shows is one its full prompt shows."""
    from src.ai import chat_short
    for job in chat_short.RULES:
        tags = set(re.findall(r"</?([a-z]+_[a-z_]+)>", chat_short.short(job)))
        full = set(re.findall(r"</?([a-z]+_[a-z_]+)>", chat_short.full(job)))
        assert tags - full == set(), job


def test_the_writer_json_keys_are_in_the_short_write_prompts():
    from src.ai import chat_short
    prose = chat_short.short("chat.writer.prose")
    for key in ("phase", "questions", "beat_number", "prose", "writing_summary", "word_count",
                "writing_complete", "ROUND CAP REACHED", "CURRENT BEAT FOCUS"):
        assert key in prose
    outline = chat_short.short("chat.writer.outline")
    for key in ("start_suggestion", "suggested_beat_number", "what_happens", "who_is_in_it",
                "where_when", "sensory_hooks", "subplot_theme", "leave_vs_imply",
                "outline_complete", "OUTLINE SESSION", "ROUND CAP REACHED"):
        assert key in outline


def test_write_mode_on_8192_leaves_half_the_context_for_the_writing(big):
    from src.ai import context_budget as cb
    from tests.fits import sweep, tasks
    from src.models import project_kind as pk
    pk.set_current(big.project)
    _f, rec, _r = sweep.run(tasks.TASKS["chat: writer"], (8192, 8192, "small"), big)
    prose = rec.sent[-1]
    instructions = prose.system.split("\n\n" + "=" * 60 + "\nPROJECT CONTEXT:")[0]
    assert cb.count(rec, instructions) < 8192 // 2
    assert prose.max_tokens >= 3000


# ── The kind of writing (P2) ─────────────────────────────────────────

class _Rec:
    """A stand-in model that keeps every request and gives a fixed reply."""
    model = "stand-in"
    compact_prompts = False

    def __init__(self, reply: str = "NONE"):
        self.reply = reply
        self.sent = []

    def generate_text(self, prompt="", system_prompt=None, max_tokens=0, temperature=0.7,
                      *a, **k):
        self.sent.append((prompt, system_prompt if system_prompt is not None else k.get("system")))
        return self.reply


_FRESH = __import__("itertools").count(1)


def _area(p) -> dict:
    """Every instruction this area sends, built by its own code for ``p``
    (the invented project's material holds none of the words)."""
    from src.ai import (chapter_digest, chat_room, chat_short, check_prompts, editorial_letter,
                        flag_judge, hook_report, overdescription, passage_critique, prompt_bank,
                        prompts_setups, proofread, repetition_judge, scene_tension,
                        series_recap, story_read, submission_package, world_check)
    from src.ai.continuity_analysis import ContinuityAnalyzer
    from src.ai.editorial_standards import with_standards
    out = {}
    for tier in ("small", "mid", "large"):
        for mode in ("general", "chapter_focus", "plot", "worldbuilding"):
            out[f"chat.{mode}/{tier}"] = chat_short.say(
                p, prompt_bank.chat_system(mode, tier, "", "Add a place called Greywater"))
        for wout in ("", "outline"):
            out[f"chat.writer{wout}/{tier}"] = chat_short.say(
                p, prompt_bank.chat_system("writer", tier, wout))
        out[f"actions/{tier}"] = chat_short.actions_block(tier, p)
        out[f"insertion/{tier}"] = chat_short.insertion_block(tier, p)
        out[f"plot assistant/{tier}"] = chat_short.say(p, prompt_bank.get("plot.assistant", tier))
    out["reading"] = chat_room.reading_block(None)
    ch = p.manuscript.chapters[0]
    text = ch.content
    llm = _Rec()
    try:
        story_read.read_chapter(llm, p, ch, text)
    except Exception:
        pass
    prompt, system = llm.sent[-1]
    out["story check"] = system + "\n" + prompt.replace(text, "")
    llm = _Rec("SCENE | Mara | waits | NONE | \"Mara waited at the quay\"\nREADER | 3 | ok | NONE")
    chapter_digest.read_chapter(llm, ch, text)
    out["digest"] = llm.sent[-1][1] + "\n" + llm.sent[-1][0].replace(text, "")
    llm = _Rec("TENSION | 1 | 2 | waiting")
    try:
        scene_tension.rate_chapter(llm, ch, text)
    except Exception:
        pass
    out["tension"] = llm.sent[-1][1] + "\n" + llm.sent[-1][0].replace(text, "")
    llm = _Rec("NONE")
    proofread.proofread_text(llm, f"{text} Then {next(_FRESH)} gulls.\n", project=p)
    out["proofread"] = llm.sent[-1][1] if llm.sent else ""
    out["letter"] = (chat_short.say(p, with_standards(editorial_letter.SYSTEM)) + "\n"
                     + editorial_letter.build_prompt("", [], {}))
    item = {"kind": "character", "name": "Mara Penhallow", "record": "A ferry pilot.",
            "passages": "Mara waited at the quay.", "element_type": "character"}
    llm = _Rec('{"verdict": "consistent", "reason": "fine"}')
    world_check.ask(llm, item)
    out["world check"] = llm.sent[-1][1] + "\n" + llm.sent[-1][0]
    out["package"] = chat_short.say(None, submission_package.SYSTEM) + "\n" + "\n".join(
        chat_short.say(None, submission_package.ASK[k]) for k in submission_package.ASK)
    s, u = prompts_setups.setups_prompt([], "[1] Mara waited at the quay.")
    out["setups"] = s + "\n" + u
    out["continuity"] = ContinuityAnalyzer(p)._system()
    out["recap"] = (chat_short.say(p, series_recap.SYSTEM, book="manuscript") + "\n"
                    + series_recap.build_prompt(p, None, ""))
    llm = _Rec("1. KEEP — fine")
    n = next(_FRESH)                    # the judges keep their verdicts: a new item each time
    items = [{"key": f"k{n}", "text": "slowly", "sentence": f"Mara walked slowly {n} times."}]
    flag_judge.judge(llm, "style", items)
    out["flag judge"] = llm.sent[-1][1] + "\n" + llm.sent[-1][0]
    llm = _Rec("1. OK — fine")
    repetition_judge.judge(llm, [{"key": f"w:quay{n}", "text": f"quay{n}", "count": 3,
                                  "sentences": [f"Mara waited at quay {n}."]}])
    out["repetition judge"] = llm.sent[-1][1] + "\n" + llm.sent[-1][0]
    out["overly descriptive"] = check_prompts.say(None, overdescription.SYSTEM_PROMPT)
    out["passage critique"] = check_prompts.without_one_option(
        with_standards(check_prompts.say(None, passage_critique.SYSTEM_PROMPT)))
    out["hook"] = hook_report.SYSTEM
    return out


@pytest.mark.parametrize("kind", OTHER_KINDS)
def test_no_prompt_here_says_chapter_for_another_kind(kind):
    from src.models import project_kind as pk
    import src.ui.main_window  # noqa: F401
    p = _project(kind)
    pk.set_current(p)
    try:
        bad = {k: NOVEL_WORDS.findall(_bare(v)) for k, v in _area(p).items()
               if NOVEL_WORDS.search(_bare(v))}
    finally:
        pk.set_current(None)
    assert bad == {}


def test_a_novels_prompts_here_are_unchanged_by_the_kind(pm):
    from src.ai import chat_short
    from src.models import project_kind as pk
    p = _project()
    pk.set_current(p)
    try:
        on = _area(p)
        pm.OFF = pm.OFF | {"kind_checks"}
        off = _area(p)
    finally:
        pk.set_current(None)
    count = lambda d: {k: re.sub(r"\d+", "#", v) for k, v in d.items()}   # the fresh items
    assert count(on) == count(off)
    assert chat_short.say(p, "Read the chapter of the novel.") == "Read the chapter of the novel."


def test_the_writers_text_is_never_changed_for_another_kind():
    """A critique report's chapter and context keep their words; its format
    after the chapter and its system are in the kind's."""
    from types import SimpleNamespace as NS
    from src.ai import check_prompts
    from src.models import project_kind as pk
    p = _project("podcast")
    pk.set_current(p)
    try:
        chapter = "The chapter of the book began on a Tuesday."     # the writer's own words
        an = NS(_x10_chapter=(chapter, 9, 2500))
        prompt = (f"Chapter: The Ferry\nAUTHOR CONTEXT:\nthe novel's notes\n\n"
                  f"CHAPTER TEXT (first 2500 words):\n{chapter}\n\n"
                  "Write a pacing report on this chapter.")
        sent, system = check_prompts.report(an, prompt, "You edit a novel.", p)
    finally:
        pk.set_current(None)
    assert chapter in sent and "the novel's notes" in sent
    assert sent.endswith("Write a pacing report on this episode.")
    assert sent.startswith("Episode: The Ferry")
    assert system.startswith("You edit a season.\n\n")        # S.10: the standards and rules after


def test_say_words():
    from src.ai import chat_short
    from src.models import project_kind as pk
    p = _project("podcast")
    pk.set_current(p)
    try:
        assert chat_short.say(p, "You are an experienced fiction editor reading a novel.") == \
            "You are an experienced editor reading a season."
        assert chat_short.say(p, "Use <read_chapter> and the CURRENT CHAPTER CONTENT block "
                                 "for the chapter.") == \
            "Use <read_chapter> and the CURRENT CHAPTER CONTENT block for the episode."
        assert chat_short.say(p, "Several books share one world.", book="manuscript") == \
            "Several seasons share one world."
        assert chat_short.say(p, "“The Book of Tides” is a chapter title.") == \
            "“The Book of Tides” is an episode title."
    finally:
        pk.set_current(None)


# ── No code comment, no emoji (P7) ───────────────────────────────────

def test_no_code_comment_and_no_emoji_in_a_built_prompt():
    import src.ui.main_window  # noqa: F401
    from src.models import project_kind as pk
    p = _project()
    pk.set_current(p)
    try:
        built = _area(p)
    finally:
        pk.set_current(None)
    from src.ai.chapter_analysis_agent import PromiseChecker
    checker = PromiseChecker.__new__(PromiseChecker)
    built["promises"] = checker._format_promises([
        {"promise_type": t, "title": "A promise"} for t in ("tone", "plot", "genre", "character",
                                                            "other")])
    bad = {k: (EMOJI.findall(v), CODE_COMMENT.findall(v)) for k, v in built.items()
           if EMOJI.search(v) or CODE_COMMENT.search(v)}
    assert bad == {}


def test_the_promise_check_sends_no_code_comment(big):
    from tests.fits import sweep, tasks
    from src.models import project_kind as pk
    pk.set_current(big.project)
    _f, rec, _r = sweep.run(tasks.TASKS["promise check"], (131072, 8192, "large"), big)
    sent = rec.sent[0].prompt
    assert "# Truncate" not in sent and not EMOJI.search(sent)


def test_the_old_way_keeps_the_comment(pm):
    from src.ai import check_prompts
    pm.OFF = pm.OFF | {"comment_out"}
    assert check_prompts.promise_comment() == "  # Truncate if too long"
    assert check_prompts.promise_labels()[0]["tone"] == "🎭 TONE"


# ── Small plain faults (P4, P8, P10) ─────────────────────────────────

def test_the_anchor_rule_is_said_once_in_a_report():
    from src.ai import check_prompts
    system = ("You are an editor. **Every actionable suggestion must anchor to a specific "
              "passage in the chapter — quote the passage, then explain how that exact passage "
              "could be strengthened. No generic advice.**")
    prompt = "6. NEXT REVISION PASS … skip the item if you cannot name a specific passage."
    assert "anchor" not in check_prompts.anchor_once(system, prompt)
    assert "**No generic advice.**" in check_prompts.anchor_once(system, prompt)
    assert check_prompts.anchor_once(system, "no format line") == system


def test_the_chapter_label_says_the_real_figure(pm):
    from src.ai import report_fit
    prompt = "CHAPTER TEXT (first 2500 words):\nMara waited."
    assert report_fit.label(prompt, 812, "").startswith("CHAPTER TEXT (all 812 words):")
    pm.OFF = pm.OFF | {"true_figures"}
    assert report_fit.label(prompt, 812, "") == prompt


def test_the_hook_line_says_the_opening_seconds():
    from src.ai import hook_report, hook_retention
    prompt = hook_report.model_prompt(_project("podcast"), "One two three. " * 80, [])
    assert f"after the first {hook_retention.OPENING_SECONDS} seconds" in prompt


def test_the_judges_answer_line_was_put_back(pm):
    """Measured on the box the placeholder line was no better (every reply
    read both ways) and averaged lower: the two example lines, as before."""
    from src.ai import flag_judge, repetition_judge
    assert "judge_example" in pm.OFF
    items = [{"key": "k", "text": "slowly", "sentence": "She walked slowly."}]
    assert "\n1. KEEP — <why, under 12 words>" in flag_judge.build_prompt("style", items)
    assert repetition_judge.answer_line().startswith("1. FLAG — <why it weakens")


def test_the_judges_answer_line_cannot_be_returned_as_an_answer(pm):
    from src.ai import flag_judge, repetition_judge
    pm.OFF = set()                                  # the placeholder line, kept for a later try
    items = [{"key": "k", "text": "slowly", "sentence": "She walked slowly."}]
    for prompt in (flag_judge.build_prompt("style", items),
                   repetition_judge.build_prompt([{"key": "w:x", "text": "x", "count": 3,
                                                   "sentences": ["x"]}])):
        assert "\n1. KEEP" not in prompt and "\n2. DROP" not in prompt
        assert "\n1. FLAG" not in prompt and "\n2. OK" not in prompt
        assert "<item number>." in prompt
    # a reply in the asked form is read
    got = flag_judge.parse("style", "1. DROP — the adverb is right here", items)
    assert got["k"][0] is False
    pm.OFF = pm.OFF | {"judge_example"}
    assert "\n1. KEEP — <why, under 12 words>" in flag_judge.build_prompt("style", items)


def test_the_overly_descriptive_verdict_is_asked_at_three_tenths(pm):
    from src.ai import check_prompts
    assert check_prompts.overdesc_temperature() == 0.3
    pm.OFF = pm.OFF | {"overdesc_temp"}
    assert check_prompts.overdesc_temperature() == 0.7


def test_the_passage_critique_asks_no_one_option_and_every_call_has_its_rules(pm):
    from src.ai import check_prompts, passage_critique
    from src.ai.editorial_standards import with_standards
    first = check_prompts.without_one_option(with_standards(passage_critique.SYSTEM_PROMPT))
    assert "give one option" not in first and "quote the passage" in first
    assert check_prompts.passage_system(first, passage_critique.SYSTEM_PROMPT) == first
    pm.OFF = pm.OFF | {"one_option"}
    assert check_prompts.passage_system(first, passage_critique.SYSTEM_PROMPT) == \
        passage_critique.SYSTEM_PROMPT
    assert "give one option" in check_prompts.without_one_option(
        with_standards(passage_critique.SYSTEM_PROMPT))


def test_the_passage_critiques_top_up_carries_the_first_calls_rules():
    from types import SimpleNamespace as NS
    from src.ai import passage_fit
    llm = _Rec("")
    ctx = NS()
    import src.ai.passage_critique as pc
    real = pc.build_more_prompt
    pc.build_more_prompt = lambda ctx, have, wanted: "more"
    try:
        passage_fit.more(llm, ctx, [], 2, False, system="THE FIRST CALL'S RULES")
    finally:
        pc.build_more_prompt = real
    assert llm.sent[-1][1] == "THE FIRST CALL'S RULES"


# ── Story check's two jobs on a small model ──────────────────────────

def test_story_check_apart_was_put_back(pm):
    """Measured on the box, the findings and facts apart fell (1 and 2 false
    findings in three runs, none before): one request, as before."""
    from src.ai import story_read
    p = _project()
    ch = p.manuscript.chapters[0]
    assert "story_split" in pm.OFF and not story_read.apart()
    llm = _Rec("NONE")
    story_read.read_chapter(llm, p, ch, ch.content, compact=True)
    assert len(llm.sent) == 1


def test_story_check_on_a_small_model_asks_findings_then_facts(pm):
    from src.ai import story_read
    p = _project()
    ch = p.manuscript.chapters[0]
    pm.OFF = set()                                  # the split itself, kept for a later try
    llm = _Rec("NONE")
    story_read.read_chapter(llm, p, ch, ch.content, compact=True)
    assert len(llm.sent) == 2
    first, second = llm.sent[0][0], llm.sent[1][0]
    assert "FACT |" not in first and "CHARACTER |" in first
    assert "FACT |" in second and "CHARACTER |" not in second and ch.content in second
    assert "On separate lines, list" in second
    llm = _Rec("NONE")
    story_read.read_chapter(llm, p, ch, ch.content, compact=False)
    assert len(llm.sent) == 1                       # mid and above: one request, as before
    pm.OFF = pm.OFF | {"story_split"}
    llm = _Rec("NONE")
    story_read.read_chapter(llm, p, ch, ch.content, compact=True)
    assert len(llm.sent) == 1


def test_story_checks_facts_from_the_second_reply_are_read(pm):
    from src.ai import story_read
    pm.OFF = set()
    p = _project()
    ch = p.manuscript.chapters[0]

    class Two(_Rec):
        def generate_text(self, prompt="", system_prompt=None, *a, **k):
            self.sent.append((prompt, system_prompt))
            return "NONE" if len(self.sent) == 1 else \
                'FACT | Mara | waits at the quay | "Mara waited at the quay"'
    llm = Two()
    found = story_read.read_chapter(llm, p, ch, ch.content, compact=True)
    assert [f["subject"] for f in found["facts"]] == ["Mara"]


# ── The model the writer set (P9) ────────────────────────────────────

def test_the_worldbuilding_chat_uses_the_worldbuilding_model_when_set(pm, monkeypatch):
    from src.ai import chat_short
    monkeypatch.setattr(chat_short, "worldbuilding_model_set", lambda: True)
    assert chat_short.chat_task("worldbuilding") == "worldbuilding"
    monkeypatch.setattr(chat_short, "worldbuilding_model_set", lambda: False)
    assert chat_short.chat_task("worldbuilding") == "general"
    assert chat_short.chat_task("general") == "general"
    assert chat_short.chat_task("writer") == "rephrase"
    assert chat_short.chat_task("plot") == "plot" and chat_short.chat_task("chapter_focus") == "plot"
    monkeypatch.setattr(chat_short, "worldbuilding_model_set", lambda: True)
    pm.OFF = pm.OFF | {"wb_model"}
    assert chat_short.chat_task("worldbuilding") == "general"


def test_a_worldbuilding_model_is_read_from_its_own_setting():
    from src.ai import chat_short
    from src.config.creativeos_config import get_creativeos_config
    cfg = get_creativeos_config()
    old = cfg.settings.get("model_for_worldbuilding", "")
    try:
        cfg.settings["model_for_worldbuilding"] = ""
        assert chat_short.worldbuilding_model_set() is False
        cfg.settings["model_for_worldbuilding"] = "cloud:claude"
        assert chat_short.worldbuilding_model_set() is True
    finally:
        cfg.settings["model_for_worldbuilding"] = old


# ── Rule 11 ──────────────────────────────────────────────────────────

def test_a_project_from_before_opens_and_saves_unchanged(tmp_path):
    """Nothing here is stored: the prompts change, never the project."""
    from src.models.project import WriterProject
    from src.ai import chat_short, check_prompts
    for kind in ("novel", "podcast"):
        p = _project(kind)
        path = tmp_path / f"{kind}.json"
        path.write_text(p.model_dump_json(), encoding="utf-8")
        before = path.read_bytes()
        again = WriterProject.model_validate_json(path.read_text(encoding="utf-8"))
        chat_short.say(again, "Read the chapter of the novel.")
        check_prompts.say(again, "Read the chapter.")
        chat_short.plot_system(None, again)
        path.write_text(again.model_dump_json(), encoding="utf-8")
        assert path.read_bytes() == before
