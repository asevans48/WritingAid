"""S.10 to S.13: the Critique, Analyze, Tests and judges' prompts brought to
the standard (``src/ai/prompt_standard.py``).

* a Novel is sent the same request as before, with the house rules after
  its instructions, once;
* with a group's switch off, its requests are exactly as they were;
* a Podcast is sent its own words, with the project's text, every tag and
  every label the app reads unchanged;
* the answers are still read: the reports' tagged lines, a small model's
  lines about one character, the promise check, claims, the hook, the flag
  judges and the tests, in a Podcast as in a Novel (fake models).

Invented text only; nothing is sent anywhere.
"""

from __future__ import annotations

import json
import re
import tempfile
from pathlib import Path
from types import SimpleNamespace as NS

import pytest

from tests.fits import sweep, tasks

GROUPS = {
    "rules_critique": [n for n in tasks.TASKS if n.startswith("critique: ")],
    "rules_analyze": [n for n in tasks.TASKS if n.startswith("analyze: ")] + ["promise check"],
    "rules_tests": [n for n in tasks.TASKS if n.startswith("tests tab: ")]
    + ["emotional arc", "relationships"],
    "rules_judges": ["flag judge: style", "flag judge: grammar", "flag judge: spelling",
                     "repetition judge", "readiness judge", "story check",
                     "overly descriptive: passage", "overly descriptive: chapter",
                     "overly descriptive: expand"],
}
#: S.14: without the house rules, because they did worse with them.
PUT_BACK = {"analyze: claims", "tests tab: knows", "tests tab: wants", "tests tab: emotion",
            "tests tab: hook", "tests tab: setups"}
PASSAGE = ["passage critique", "passage: suggest"]           # had the rules since A.9
ALL = sorted(n for names in GROUPS.values() for n in names)
CASES = ((131072, 8192, "small"), (1_000_000, 8192, "large"))
RULES = "\n\n=== HOUSE RULES ==="
#: A tag, a label or a separator the app reads in an answer.
LABELS = re.compile(r"^\s*(?:[-*\d.]*\s*)?(\[[A-Z ]{3,}\]|[A-Z][A-Z _]{2,}:)", re.M)


@pytest.fixture(scope="module")
def big():
    from tests.fits import big_project, env
    tmp = Path(tempfile.mkdtemp(prefix="s10_"))
    with env.isolated(tmp):
        b = big_project.build(tmp / "big")
        tasks.prepare(b)
        yield b


@pytest.fixture
def pm(monkeypatch):
    """The switches as each test was written: the last batch's (S.15 to S.22)
    all off at the start (S.23 turned some on); a test turns its own on."""
    from src.ai import prompt_mends
    monkeypatch.setattr(prompt_mends, "OFF", set(prompt_mends.OFF) | prompt_mends.BATCH)
    return prompt_mends


def _sent(name, case, big, kind="novel"):
    from src.models import project_kind as pk
    pk.set_current(big.project)
    was = pk.kind_of(big.project)
    if kind != was:
        pk.set_kind(big.project, kind)
    try:
        _f, rec, _r = sweep.run(tasks.TASKS[name], case, big)
        return [(s.prompt or "", s.system or "") for s in rec.sent]
    finally:
        if kind != was:
            pk.set_kind(big.project, was)


@pytest.mark.parametrize("name", ALL)
def test_a_novels_request_is_the_same_but_for_the_rules(big, pm, name):
    for case in CASES:
        on = _sent(name, case, big)
        was = set(pm.OFF)
        pm.OFF |= set(pm.STANDARD)
        off = _sent(name, case, big)
        pm.OFF = was
        assert on and len(on) == len(off)
        for (p1, s1), (p0, s0) in zip(on, off):
            assert p1 == p0                                   # what is asked, word for word
            if name in PUT_BACK:                              # S.14: its old words
                assert s1 == s0
                continue
            head, mark, rules = s1.partition(RULES)
            assert mark and head.strip() == s0.strip()        # then the rules, once
            assert "=== HOUSE RULES" not in rules and "=== HOUSE RULES" not in s0


def test_each_groups_switch_is_its_own(big, pm):
    for switch, names in GROUPS.items():
        pm.OFF |= {switch}
        for name in (names[0], names[-1]):
            assert all(RULES.strip() not in s for _p, s in _sent(name, CASES[1], big)), name
        other = next(n for s, ns in GROUPS.items() if s != switch for n in ns)
        assert any(RULES.strip() in s for _p, s in _sent(other, CASES[1], big))
        pm.OFF -= {switch}


@pytest.mark.parametrize("name", ALL + PASSAGE)
def test_a_podcast_keeps_every_label_and_the_writers_text(big, pm, name):
    case = CASES[0] if name == "critique: character" else CASES[1]
    novel, pod = _sent(name, case, big), _sent(name, case, big, "podcast")
    assert len(novel) == len(pod)
    for (p1, _s1), (p0, _s0) in zip(pod, novel):
        assert LABELS.findall(p1) == LABELS.findall(p0)
        for para in (big.chapter(2).content or "").split("\n\n")[:3]:
            if len(para) > 60 and para in p0:
                assert para in p1


@pytest.mark.parametrize("kind", ["podcast", "video_series", "journalism", "editorial_series"])
def test_no_kind_is_called_a_novel(big, pm, kind):
    for name in ("critique: pacing", "critique: overall summary", "analyze: prose_fit",
                 "tests tab: pov", "flag judge: style"):
        for _p, system in _sent(name, CASES[1], big, kind):
            own = system.replace("nonfiction", "")
            assert not re.search(r"\b(fiction|novel)\b", own), (name, kind)


# ── The bank ───────────────────────────────────────────────────────────

def test_the_instructions_come_from_the_bank(big, monkeypatch):
    from src.ai import prompt_bank
    for job, name in (("critique.pacing", "critique: pacing"), ("analyze.hook", "analyze: hook"),
                      ("tests.pov", "tests tab: pov"), ("judge.flags", "flag judge: style"),
                      ("passage.critique", "passage critique")):
        assert job in prompt_bank.jobs()
        kept = dict(prompt_bank._BANK[job])
        try:
            prompt_bank.register(job, "ANOTHER WORDING.")
            assert all(s.startswith("ANOTHER WORDING.") for _p, s in _sent(name, CASES[1], big)), job
        finally:
            prompt_bank._BANK[job] = kept


# ── The answers are still read ─────────────────────────────────────────

class _Says:
    """A model that gives its replies in turn and keeps what it was sent."""
    model = "fake"

    def __init__(self, *replies):
        self.replies, self.asked = list(replies), []

    def generate_text(self, prompt, system_prompt="", **_kw):
        self.asked.append((prompt, system_prompt))
        return self.replies[min(len(self.asked), len(self.replies)) - 1]


@pytest.fixture(params=["novel", "podcast"])
def kind(request, big):
    from src.models import project_kind as pk
    pk.set_current(big.project)
    was = pk.kind_of(big.project)
    if request.param != was:
        pk.set_kind(big.project, request.param)
    yield request.param
    if request.param != was:
        pk.set_kind(big.project, was)


def _report(big, llm, rt, compact=False, monkeypatch=None):
    from src.ai import chapter_analysis_agent as ca
    monkeypatch.setattr(ca, "is_local_llm", lambda _l: compact)
    ch = big.chapter(2)
    orch = ca.CritiqueOrchestrator(primary_llm=llm, project=big.project)
    rep = orch.run_chapter(chapter_text=ch.content, chapter_title=ch.title, chapter_index=1,
                           report_types=[rt], genre=ca.resolve_genre_profile("default"),
                           manuscript_context="", critique_context=None)
    return rep.sections[0]


def test_a_characters_report_is_read(big, kind, monkeypatch):
    from src.ai import chapter_analysis_agent as ca
    who = big.project.characters[0].name
    llm = _Says(f"## {who}\nShe waits.\n\n{ca._TAGGED_MARKER}\n"
                f"- [ON TRACK] {who} — keeps her word\n- [DRIFT] {who} — fear: climbs at once\n"
                f"- [RECOMMEND] {who} — let her hesitate\n")
    s = _report(big, llm, ca.ReportType.CHARACTER, False, monkeypatch)
    assert s.strengths[-1].endswith("keeps her word")
    assert any("climbs at once" in x for x in s.major_issues)
    assert any("let her hesitate" in x for x in s.suggestions)
    assert "HOUSE RULES" in s.system_prompt and s.system_prompt == llm.asked[0][1]


def test_a_small_models_lines_about_one_character_are_read(big, kind, monkeypatch):
    from src.ai import chapter_analysis_agent as ca
    llm = _Says("PORTRAYAL: She waits on the wall.\n[ON TRACK] Fears — \"she let go\"\n"
                "[DRIFT] Want — she gives up the boat\n[RECOMMEND] Keep the oar in her hand")
    s = _report(big, llm, ca.ReportType.CHARACTER, True, monkeypatch)
    assert any("gives up the boat" in x for x in s.major_issues)
    assert any("Keep the oar" in x for x in s.suggestions)
    prompt, system = llm.asked[0]
    assert ("episode" in system) == (kind == "podcast")
    assert s.calls[0]["prompt"] == prompt and s.calls[0]["system"] == system   # kept as sent


def test_the_promise_check_claims_and_hook_are_read(big, kind):
    from src.ai import claims_report, hook_report
    from src.ai.chapter_analysis_agent import PromiseChecker
    llm = _Says("1. PROMISE VIOLATIONS\n- Promise: No one drowns\n- Type: plot\n"
                "- Quote: \"He went under\"\n- Issue: he drowns\n- Severity: high\n"
                "- Suggestion: pull him out\n- Promise: The boat returns\n- Type: plot\n\n2. CHARACTER INCONSISTENCIES\nNo issues found.\n\n"
                "3. OVERALL ASSESSMENT\n- Tone Assessment: dark\n- Plot Alignment: partly\n"
                "- Overall Adherence: needs_attention\n- Summary: One promise is broken.")
    got = PromiseChecker(llm).check_chapter(
        "He went under and did not come up.", "The Ferry",
        [{"promise_type": "plot", "title": "No one drowns", "description": "ever"}],
        [{"name": "Mara", "character_type": "major"}])
    first = got.promise_violations[0]
    assert (first.promise_title, first.severity) == ("No one drowns", "high")
    assert got.overall_adherence == "needs_attention"
    assert "One promise is broken" in got.summary
    claims = claims_report.ask_model(_Says("2: ninety boats were lost"),
                                     ["The sea was grey.", "Ninety boats were lost."])
    assert claims["picks"] == [1] and "HOUSE RULES" not in claims["system"]
    hook = hook_report.ask_model(
        _Says("HOOK: YES — a question is asked\nPROMISE: who took the boat\nKEPT: NO — it never says"),
        big.project, "Who took the boat? Nobody knows. " * 40, [])
    assert hook["hook"] is True and hook["kept"] is False and hook["promise"] == "who took the boat"


def test_the_last_of_each_list_is_kept_when_another_heading_follows():
    """S.11 (a), mended 20 Dec: the last broken promise and the last
    character at odds with their notes were dropped when the next heading
    came straight after them, as it always does."""
    from src.ai.chapter_analysis_agent import PromiseChecker
    answer = ("1. PROMISE VIOLATIONS\n"
              "- Promise: No one drowns\n- Type: plot\n- Quote: \"He went under\"\n"
              "- Issue: he drowns\n- Severity: high\n- Suggestion: pull him out\n"
              "- Promise: The boat returns\n- Type: plot\n- Quote: \"The boat sank\"\n"
              "- Issue: it never comes back\n- Severity: medium\n- Suggestion: bring it in\n"
              "2. CHARACTER INCONSISTENCIES\n"
              "- Character: Mara\n- Type: voice\n- Quote: \"Whatever, dude\"\n"
              "- Expected: formal speech\n- Suggestion: keep her formal\n"
              "- Character: Tobin\n- Type: knowledge\n- Quote: \"I knew the code\"\n"
              "- Expected: he never learned it\n- Suggestion: cut the line\n"
              "3. OVERALL ASSESSMENT\n- Tone Assessment: dark\n- Plot Alignment: partly\n"
              "- Overall Adherence: problematic\n- Summary: Two promises are broken.")
    got = PromiseChecker(_Says(answer)).check_chapter(
        "He went under. The boat sank. Whatever, dude. I knew the code.", "The Ferry",
        [{"promise_type": "plot", "title": "No one drowns"},
         {"promise_type": "plot", "title": "The boat returns"}],
        [{"name": "Mara", "character_type": "major"}, {"name": "Tobin", "character_type": "minor"}])
    assert [(v.promise_title, v.severity, v.quote) for v in got.promise_violations] == [
        ("No one drowns", "high", "He went under"), ("The boat returns", "medium", "The boat sank")]
    assert [(c.character_name, c.inconsistency_type, c.expected_behavior)
            for c in got.character_inconsistencies] == [
        ("Mara", "voice", "formal speech"), ("Tobin", "knowledge", "he never learned it")]
    assert got.overall_adherence == "problematic" and got.tone_assessment == "dark"
    assert "Two promises are broken" in got.summary


def test_the_judges_are_read(big, kind):
    from src.ai import flag_judge, repetition_judge
    flag_judge._CACHE.clear()
    items = [{"key": f"k{i}", "text": t, "sentence": f"He {t} ran."}
             for i, t in enumerate(("quickly", "very"))]
    got = flag_judge.judge(_Says("1. KEEP — a weak adverb\n2. DROP — it is speech"), "style", items)
    assert got["k0"][0] is True and got["k1"][0] is False
    flag_judge._CACHE.clear()
    rep = repetition_judge.judge(_Says("1. FLAG — an echo"),
                                 [{"key": "w:lamp", "text": "lamp", "count": 9,
                                   "sentences": ["The lamp."]}])
    assert rep["w:lamp"][0] is True
    repetition_judge._CACHE.clear()


def test_the_overall_summary_names_the_kinds_parts(big, kind):
    from src.ai import report_fit
    sec = NS(summary="Slow in the middle.", major_issues=["The wait is long"],
             report_type=NS(value="pacing"))
    rep = NS(genre=NS(name="General Fiction", notes="Balanced"),
             chapters=[NS(chapter_title="The Book of Tides", word_count=900, sections=[sec])] * 2)
    llm = _Says("A steady pair of parts.")
    orch = NS(primary_llm=llm)
    assert report_fit.overall(orch, rep) == "A steady pair of parts."
    prompt, system = llm.asked[0]
    assert "The Book of Tides" in prompt and "The wait is long" in prompt
    assert ("Episode: The Book" in prompt) == (kind == "podcast")
    assert orch._overall_system == system and system.count("HOUSE RULES") == 1


def test_a_line_of_names_keeps_the_names(big, kind):
    from src.ai import prompt_standard as ps
    said = ps.line(None, "- Planned characters not named in chapter prose: Book Tower, Chapter")
    if kind == "podcast":
        assert said == "- Planned characters not named in episode prose: Book Tower, Chapter"
    else:
        assert "chapter prose" in said
    assert ps.line(None, 'Next chapter — "The Chapter House"').endswith('"The Chapter House"')


# ── S.15: drafting's own lines in the kind's words (``kind_drafting``) ──

DRAFTING = ["draft: beat", "draft: ideas for the chapter", "draft: ideas for the story",
            "draft: interview", "draft: outline", "plan from what was told"]


@pytest.mark.parametrize("name", DRAFTING)
def test_drafting_a_novels_requests_are_the_same_with_its_words_on(big, pm, name):
    off = _sent(name, CASES[1], big)
    pm.OFF -= {"kind_drafting"}
    assert _sent(name, CASES[1], big) == off                # byte for byte


@pytest.mark.parametrize("name", DRAFTING)
def test_drafting_a_podcast_keeps_the_writers_words(big, pm, name):
    from tests.fits import standard
    mat = standard.material(big)
    off = _sent(name, CASES[1], big, "podcast")
    pm.OFF -= {"kind_drafting"}
    on = _sent(name, CASES[1], big, "podcast")
    assert len(on) == len(off)
    for (p1, s1), (p0, s0) in zip(on, off):
        assert LABELS.findall(p1) == LABELS.findall(p0)
        now = (p1 + "\n" + s1).splitlines()
        for ln in (p0 + "\n" + s0).splitlines():
            if len(ln.strip()) > 20 and " ".join(ln.split()) in mat:
                assert ln in now, ln[:80]                    # the writer's line, as it was


def test_drafting_the_agreed_payoff_and_the_told_plan_are_sent_as_written(big, pm):
    pm.OFF -= {"kind_drafting"}
    beat = _sent("draft: beat", CASES[1], big, "podcast")
    assert any("pays: the debt in chapter 7" in p + s for p, s in beat)
    told = _sent("plan from what was told", CASES[1], big, "podcast")
    first = big.passage(500, 20).split("\n\n")[0]
    assert any(first in p for p, _s in told)


def test_drafting_with_its_switch_off_says_what_it_said(big, pm):
    sent = _sent("draft: outline", CASES[1], big, "podcast")
    assert any("The chapters before are told in" in p + s for p, s in sent)


@pytest.mark.parametrize("name", DRAFTING)
def test_drafting_says_no_novels_word_to_a_podcast(big, pm, name):
    from tests.fits import standard
    pm.OFF -= {"kind_drafting"}
    st = standard.measure(tasks.TASKS[name], big, standard.material(big))
    assert st.meets, (name, st.kind_words, st.kind_line)


# ── S.16: the chats, the Plot tab, the planner, the older long-form writer ──
# (``kind_chats`` for the words, ``rules_chats`` for the house rules)

CHATS = ["chat: general", "chat: chapter_focus", "chat: plot", "chat: search tools",
         "chat: worldbuilding", "chat: writer", "research brief", "plot tab: discuss",
         "chapter planner: chat", "older long-form writer: plan",
         "older long-form writer: write"]
CHATS_ON = {"kind_chats", "rules_chats"}
_A_RULES_BLOCK = re.compile(r"\n\n=== HOUSE RULES ===\n(?:- [^\n]*(?:\n|$))+")
#: A tag the app reads, and a JSON key in an example.
_TAG = re.compile(r"</?([a-z_]+)>")
_KEY = re.compile(r'"([a-z_]+)":')


@pytest.mark.parametrize("name", CHATS)
def test_chats_a_novels_requests_are_the_same_with_their_words_on(big, pm, name):
    for case in CASES:
        off = _sent(name, case, big)
        pm.OFF -= {"kind_chats"}
        on = _sent(name, case, big)
        pm.OFF |= {"kind_chats"}
        assert on == off                                      # byte for byte


@pytest.mark.parametrize("name", CHATS)
def test_chats_a_novel_is_given_only_the_house_rules(big, pm, name):
    off = _sent(name, CASES[1], big)
    pm.OFF -= {"rules_chats"}
    on = _sent(name, CASES[1], big)
    assert len(on) == len(off)
    for (p1, s1), (p0, s0) in zip(on, off):
        for now, was in ((p1, p0), (s1, s0)):
            assert now.count("=== HOUSE RULES ===") <= 1
            if now != was:                                    # the rules, once, and nothing else
                assert "=== HOUSE RULES ===" not in was
                assert " ".join(_A_RULES_BLOCK.sub("\n", now).split()) == " ".join(was.split())


@pytest.mark.parametrize("name", CHATS)
def test_chats_a_podcast_keeps_the_writers_words(big, pm, name):
    from tests.fits import standard
    mat = standard.material(big)
    off = _sent(name, CASES[1], big, "podcast")
    pm.OFF -= CHATS_ON
    on = _sent(name, CASES[1], big, "podcast")
    assert len(on) == len(off)
    for (p1, s1), (p0, s0) in zip(on, off):
        assert LABELS.findall(p1) == LABELS.findall(p0)
        now = (p1 + "\n" + s1).splitlines()
        for ln in (p0 + "\n" + s0).splitlines():
            if len(ln.strip()) > 20 and " ".join(ln.split()) in mat:
                assert ln in now, ln[:80]                     # the writer's line, as it was
    asked = [q for q in tasks.ASKED if any(q in p + s for p, s in off)]
    assert all(any(q in p + s for p, s in on) for q in asked)  # what the writer asked, as asked


@pytest.mark.parametrize("name", CHATS)
def test_chats_every_tag_key_and_category_the_app_reads_is_kept(big, pm, name):
    from src.ai import chat_kind, tool_registry
    off = _sent(name, CASES[1], big, "podcast")
    pm.OFF -= CHATS_ON
    on = _sent(name, CASES[1], big, "podcast")
    for (p1, s1), (p0, s0) in zip(on, off):
        for now, was in ((p1, p0), (s1, s0)):
            assert sorted(_TAG.findall(now)) == sorted(_TAG.findall(was))
            assert sorted(_KEY.findall(now)) == sorted(_KEY.findall(was))
            for keep in chat_kind.KEEP:
                assert now.count(keep) == was.count(keep)
    # a stand-in reply written from the tools' own examples, as sent, is read
    text = "\n".join(p + s for p, s in on)
    names = [n for n in tool_registry.names() if f"<{n}>" in text]
    reply = "\n".join(tool_registry.signature(tool_registry.REGISTRY[n]) for n in names)
    calls, broken = tool_registry.find_calls(reply, names)
    assert not broken and [c["tool"] for c in calls] == names


@pytest.mark.parametrize("name", CHATS)
def test_chats_say_no_novels_word_to_a_podcast(big, pm, name):
    from tests.fits import standard
    pm.OFF -= CHATS_ON
    st = standard.measure(tasks.TASKS[name], big, standard.material(big))
    assert st.meets, (name, st.bank, st.rules, st.kind_words, st.kind_line, st.ends)


def test_chats_with_their_switches_off_say_what_they_said(big, pm):
    focus = _sent("chat: chapter_focus", CASES[1], big, "podcast")
    assert any("=== CHAPTER GOAL (the chapter's intended purpose" in s for _p, s in focus)
    brief = _sent("research brief", CASES[1], big, "podcast")
    assert any("a research librarian for a fiction writer" in s for _p, s in brief)
    plot = _sent("plot tab: discuss", CASES[1], big)
    assert all("=== HOUSE RULES ===" not in p + s for p, s in plot)


def test_chats_the_genre_is_the_writers_and_the_default_reads_general(big, pm):
    from src.ai import chat_kind
    from src.models import project_kind as pk
    pm.OFF -= CHATS_ON
    text = ("=== GENRE PACING TARGETS (General Fiction) ===\n"
            "=== GENRE PACING TARGETS (Literary Fiction) ===\n"
            "=== CHAPTER GOAL (the chapter's intended purpose) ===\n"
            "The chapter opens at the quay.")                 # the writer's line
    pk.set_current(big.project)
    assert chat_kind.lines(big.project, text) == text         # a Novel's, as it was
    was = pk.kind_of(big.project)
    pk.set_kind(big.project, "podcast")
    try:
        got = chat_kind.lines(big.project, text).split("\n")
    finally:
        pk.set_kind(big.project, was)
    assert got == ["=== GENRE PACING TARGETS (General) ===",
                   "=== GENRE PACING TARGETS (Literary Fiction) ===",
                   "=== CHAPTER GOAL (the episode's intended purpose) ===",
                   "The chapter opens at the quay."]


def test_chats_the_planners_question_is_sent_as_asked(big, pm):
    from src.ai import chat_kind
    from src.models import project_kind as pk
    question = "Should the chapter end at the quay, or in the book-lined office?"
    context = "Chapter prose (the actual text — use this as the primary signal for what " \
              "happens in this chapter):\nThe chapter's ledger lay open."
    prompt = f"{context}\n\n{'=' * 60}\n\n{chat_kind.planner_prompt(question)}"
    pk.set_current(big.project)
    was = pk.kind_of(big.project)
    pk.set_kind(big.project, "podcast")
    try:
        assert chat_kind.planner(big.project, prompt) == prompt     # switches off: as it was
        pm.OFF -= CHATS_ON
        got = chat_kind.planner(big.project, prompt)
    finally:
        pk.set_kind(big.project, was)
    assert f"USER QUESTION:\n{question}\n\nINSTRUCTIONS:\n" in got
    assert "\nThe chapter's ledger lay open.\n" in got                  # the writer's prose
    assert got.startswith("Episode prose (the actual text")
    assert got.count("=== HOUSE RULES ===") == 1 and "chapter-planner sub-agent" not in got


# The private values of ``tests/test_phase_x.py``, planted again (the batch's rule 8).
_SECRET = "Buried the zinc bellwether under Quarry Nine"
_NOTE = "PLANTED NOTE: meets the quinceflower informant on Tuesdays"


@pytest.fixture(scope="module")
def planted_chats():
    from src.models import project_kind as pk
    from tests.fits import big_project, env
    tmp = Path(tempfile.mkdtemp(prefix="s16_private_"))
    with env.isolated(tmp):
        b = big_project.build(tmp / "big")
        b.project.characters[3].secret = _SECRET
        b.project.characters[3].notes += "\nPrivate: " + _NOTE
        pk.set_true_story(b.project, True)
        b.project.save_project(b.path)
        tasks.prepare(b)
        yield b


@pytest.mark.parametrize("name", CHATS)
def test_chats_nothing_private_reaches_them(planted_chats, pm, name):
    from src.ai import privacy
    assert _SECRET in " ".join(privacy.terms(planted_chats.project))
    for on in (False, True):
        if on:
            pm.OFF -= CHATS_ON
        for kind in ("novel", "podcast"):
            for p, s in _sent(name, CASES[1], planted_chats, kind):
                low = (p + s).lower()
                assert _SECRET.lower() not in low and _NOTE.lower() not in low, (name, on, kind)


# ── S.17: the book check's and the editor's readings ───────────────────
# (``kind_readings`` for the words, ``rules_readings`` for the bank and the house rules)

READINGS = ["chapter digest", "editorial letter", "loose threads", "open promises",
            "opening hook", "reader's eye", "scene tension", "series recap", "story so far",
            "scene moment", "cross-manuscript continuity"]
READINGS_ON = {"kind_readings", "rules_readings"}
#: A tag or a line's label the app reads in an answer: "[CONFLICT]", "SCENE |",
#: "PROMISE |", "TENSION |", "HOOK:", "HOOKS:".
_READ_TAG = re.compile(r"\[[A-Z]{3,}\]|^\s*-?\s*([A-Z]{3,})(?: \||:)", re.M)


def _read_tags(text):
    return sorted(m.group(0).strip(" -") for m in _READ_TAG.finditer(text))


@pytest.mark.parametrize("name", READINGS)
def test_readings_a_novels_requests_are_the_same_with_their_words_on(big, pm, name):
    for case in CASES:
        off = _sent(name, case, big)
        pm.OFF -= {"kind_readings"}
        on = _sent(name, case, big)
        pm.OFF |= {"kind_readings"}
        assert on == off                                      # byte for byte


@pytest.mark.parametrize("name", READINGS)
def test_readings_a_novel_is_given_only_the_house_rules(big, pm, name):
    off = _sent(name, CASES[1], big)
    pm.OFF -= {"rules_readings"}
    on = _sent(name, CASES[1], big)
    assert len(on) == len(off)
    for (p1, s1), (p0, s0) in zip(on, off):
        assert p1 == p0                                       # what is asked, word for word
        assert s1.count("=== HOUSE RULES ===") == 1 and "=== HOUSE RULES ===" not in s0
        assert " ".join(_A_RULES_BLOCK.sub("\n", s1).split()) == " ".join(s0.split())


@pytest.mark.parametrize("name", READINGS)
def test_readings_a_podcast_keeps_the_writers_words(big, pm, name):
    from tests.fits import standard
    mat = standard.material(big)
    off = _sent(name, CASES[1], big, "podcast")
    pm.OFF -= READINGS_ON
    on = _sent(name, CASES[1], big, "podcast")
    assert len(on) == len(off)
    for (p1, s1), (p0, s0) in zip(on, off):
        assert LABELS.findall(p1) == LABELS.findall(p0)
        now = (p1 + "\n" + s1).splitlines()
        for ln in (p0 + "\n" + s0).splitlines():
            if len(ln.strip()) > 20 and " ".join(ln.split()) in mat:
                assert ln in now, ln[:80]                     # the writer's line, as it was


@pytest.mark.parametrize("name", READINGS)
def test_readings_every_tag_and_label_the_app_reads_is_kept(big, pm, name):
    off = _sent(name, CASES[1], big, "podcast")
    pm.OFF -= READINGS_ON
    on = _sent(name, CASES[1], big, "podcast")
    for (p1, s1), (p0, s0) in zip(on, off):
        assert _read_tags(p1) == _read_tags(p0)
        assert _read_tags(_A_RULES_BLOCK.sub("\n", s1)) == _read_tags(s0)
        assert sorted(_KEY.findall(p1)) == sorted(_KEY.findall(p0))


#: When a result was made: the clock's, never the reading's (round 294: the
#: snapshot's ``created_at`` and the story so far's ``when`` differed by the
#: time between two runs). A scene's own "when" (a dict) is kept.
_WHEN = ("made_at", "date", "at", "created_at", "when")
_STAMP = re.compile(r"\d{4}-\d\d-\d\dT\d\d:\d\d")


def _clock(k, v):
    return k in _WHEN and (k != "when" or isinstance(v, str) and bool(_STAMP.match(v)))


def _plain(x):
    """A result as plain data, to compare one reading with another."""
    if isinstance(x, dict):
        return {k: _plain(v) for k, v in x.items() if not _clock(k, v)}
    if isinstance(x, (list, tuple)):
        return [_plain(v) for v in x]
    if hasattr(x, "__dict__"):
        return {k: _plain(v) for k, v in vars(x).items()
                if k not in ("calls", "system_prompt") and not _clock(k, v)
                and not k.startswith("_")}
    return x


_CONTINUITY_REPLY = ("[CONSISTENT] Carrick Down — still a ruin (\"the fallen wall\")\n"
                     "[CONFLICT] Carrick Down — Season One vs Season Two: \"burned\" vs "
                     "\"flooded\"\n[TIMELINE] the storm comes twice\n"
                     "[RECOMMEND] say which storm it was")


def _first_promise(p, s, n):
    """An open promise quoting the first sentence of the prompt's PART 1."""
    part = re.search(r"^PART 1\b[^\n]*\n(.+?[.!?])(?:\s|$)", p, re.M)
    return f'PROMISE | 1 | "{part.group(1)}" | what was hidden' if part else "NONE"


#: Round 294: a reply each of these readings can read (their stand-ins in
#: ``tests/fits/tasks.py`` are read as nothing: "NONE", or a line too short).
_READINGS_REPLY = {
    "cross-manuscript continuity": _CONTINUITY_REPLY,
    "editorial letter": ("WORKS | the weather off the water carries the mood\n"
                         "CANNOT | judge how the market will take it"),
    "open promises": _first_promise,
    "reader's eye": "OVERALL:\nA steady read; the bell keeps the reader turning pages.",
    "series recap": " ".join(["Last time, the bell was hidden at the Drowned Abbey and the "
                              "lantern was kept through the storm while the tide went out."] * 2),
}


@pytest.mark.parametrize("kind", ["novel", "podcast"])
@pytest.mark.parametrize("name", READINGS)
def test_readings_answers_are_read_the_same_with_their_switches_on(big, pm, monkeypatch,
                                                                   name, kind):
    """Danger 2: a stand-in reply is read as it was, switches on, Novel and
    Podcast (every parser untouched; no key or label changed)."""
    from src.models import project_kind as pk
    task = tasks.TASKS[name]
    if name in _READINGS_REPLY:
        monkeypatch.setattr(task, "reply", _READINGS_REPLY[name])

    def result():
        pk.set_current(big.project)
        was = pk.kind_of(big.project)
        pk.set_kind(big.project, kind)
        try:
            _f, _rec, got = sweep.run(task, CASES[1], big)
            return _plain(got)
        finally:
            pk.set_kind(big.project, was)
    off = result()
    pm.OFF -= READINGS_ON
    assert result() == off and off not in (None, {}, [])
    if name == "cross-manuscript continuity":
        assert "flooded" in str(off)


@pytest.mark.parametrize("name", READINGS)
def test_readings_say_no_novels_word_to_a_podcast(big, pm, name):
    from tests.fits import standard
    pm.OFF -= READINGS_ON
    st = standard.measure(tasks.TASKS[name], big, standard.material(big))
    assert st.meets, (name, st.bank, st.rules, st.kind_words, st.kind_line, st.ends)


def test_readings_with_their_switches_off_say_what_they_said(big, pm):
    from src.ai import prompt_bank
    assert {"reading.digest", "reading.continuity", "reading.so_far"} <= set(prompt_bank.jobs())
    so_far = _sent("story so far", CASES[1], big, "podcast")
    assert any("You summarise a writer's chapter" in s and "<chapter>" in p for p, s in so_far)
    threads = _sent("loose threads", CASES[1], big, "podcast")
    assert any("checking a novel's outline" in s for _p, s in threads)
    assert all("=== HOUSE RULES ===" not in p + s for name in ("chapter digest", "opening hook")
               for p, s in _sent(name, CASES[1], big))


def test_readings_a_writers_name_in_a_format_is_kept(big, pm):
    from src.ai import reading_kind as rk
    from src.models import project_kind as pk
    pm.OFF -= READINGS_ON
    line = "[CONFLICT] The Book of Tides — <book A> vs <book B>: <the contradiction>"
    pk.set_current(big.project)
    assert rk.slots(big.project, line, "manuscript", ("The Book of Tides",)) == line   # a Novel
    was = pk.kind_of(big.project)
    pk.set_kind(big.project, "podcast")
    try:
        got = rk.slots(big.project, line, "manuscript", ("The Book of Tides",))
    finally:
        pk.set_kind(big.project, was)
    assert got.startswith("[CONFLICT] The Book of Tides — <") and "book" not in got.lower()[30:]


@pytest.mark.parametrize("on", [False, True])
def test_readings_a_kept_digest_is_used_whatever_the_switches(big, pm, on):
    """A stored digest is kept by its text's hash and its version, never by the
    prompt: turning the switches on makes none again (question S.17 (a))."""
    from src.ai import chapter_digest
    from src.ai.readiness import text_hash
    if on:
        pm.OFF -= READINGS_ON
    ch = big.long
    d = chapter_digest.Digests(big.project, None, [ch], {ch.id: ch.content})
    entry = {"scenes": [{"what": "kept"}], "text_hash": text_hash(ch.content),
             "v": chapter_digest.VERSION}
    d.entries[ch.id] = entry

    class _NoModel:
        def generate_text(self, *_a, **_k):
            raise AssertionError("a kept digest was made again")
    assert d.ensure(_NoModel(), ch, ch.content) is entry


@pytest.mark.parametrize("name", READINGS)
def test_readings_nothing_private_reaches_them(planted_chats, pm, name):
    from src.ai import privacy
    assert _SECRET in " ".join(privacy.terms(planted_chats.project))
    for on in (False, True):
        if on:
            pm.OFF -= READINGS_ON
        for kind in ("novel", "podcast"):
            for p, s in _sent(name, CASES[1], planted_chats, kind):
                low = (p + s).lower()
                assert _SECRET.lower() not in low and _NOTE.lower() not in low, (name, on, kind)


# ── S.18: characters, voice and proofreading ───────────────────────────
# (``kind_people`` for the words, ``rules_people`` for the bank, the house rules
# and the format after the text)

PEOPLE = ["character arc", "personality snapshot", "character interview", "voice naming",
          "voice reading", "proofread"]
PEOPLE_ON = {"kind_people", "rules_people"}


def _lines_of(prompt, system):
    """Every line sent, the house rules taken out, in any order (the
    snapshot's and proofreading's formats move after the text)."""
    return sorted(ln for ln in (prompt + "\n" + _A_RULES_BLOCK.sub("\n", system)).splitlines()
                  if ln.strip())


@pytest.mark.parametrize("name", PEOPLE)
def test_people_a_novels_requests_are_the_same_with_their_words_on(big, pm, name):
    for case in CASES:
        off = _sent(name, case, big)
        pm.OFF -= {"kind_people"}
        on = _sent(name, case, big)
        pm.OFF |= {"kind_people"}
        assert on == off                                      # byte for byte


@pytest.mark.parametrize("name", PEOPLE)
def test_people_a_novel_is_given_only_the_house_rules_and_the_format_last(big, pm, name):
    off = _sent(name, CASES[1], big)
    pm.OFF -= {"rules_people"}
    on = _sent(name, CASES[1], big)
    assert len(on) == len(off)
    for (p1, s1), (p0, s0) in zip(on, off):
        assert s1.count("=== HOUSE RULES ===") == 1 and "=== HOUSE RULES ===" not in s0
        assert _lines_of(p1, s1) == _lines_of(p0, s0)       # nothing else added or taken
        if name in ("personality snapshot", "proofread"):
            assert p1.rstrip().endswith(("in this chapter", "answer NONE."))


@pytest.mark.parametrize("name", PEOPLE)
def test_people_a_podcast_keeps_the_writers_words(big, pm, name):
    from tests.fits import standard
    mat = standard.material(big)
    off = _sent(name, CASES[1], big, "podcast")
    pm.OFF -= PEOPLE_ON
    on = _sent(name, CASES[1], big, "podcast")
    assert len(on) == len(off)
    for (p1, s1), (p0, s0) in zip(on, off):
        assert sorted(LABELS.findall(p1 + "\n" + s1)) == sorted(LABELS.findall(p0 + "\n" + s0))
        now = (p1 + "\n" + s1).splitlines()
        for ln in (p0 + "\n" + s0).splitlines():
            if len(ln.strip()) > 20 and " ".join(ln.split()) in mat:
                assert ln in now, ln[:80]                     # the writer's line, as it was


_PROOF_TEXT = ("Mara said she would of gone to the quay, but the tide was to high.\n"
               "\"We was never there,\" said Fenwick, and he ment it.")
_PROOF_REPLY = ('"would of gone" -> "would have gone" | could of\n'
                '"was to high" -> "was too high" | wrong word\n'
                '"he ment it" -> "he meant it" | misspelling\n'
                '"We was never" -> "We were never" | agreement')


@pytest.mark.parametrize("kind", ["novel", "podcast"])
def test_people_proofreadings_corrections_are_read_the_same_with_its_switches_on(
        big, pm, kind):
    """The writer's words change only as they did: the same corrections kept
    from the same reply, switches off and on (the parser untouched)."""
    from src.ai import proofread
    from src.models import project_kind as pk
    from src.utils import proof_store

    class _Stand:
        model = "stand-in"

        def __init__(self):
            self.prompts = []

        def generate_text(self, prompt, system, **_k):
            self.prompts.append(prompt)
            return _PROOF_REPLY

    def read():
        proof_store.clear()
        llm = _Stand()
        pk.set_current(big.project)
        was = pk.kind_of(big.project)
        pk.set_kind(big.project, kind)
        try:
            proofread.proofread_text(llm, _PROOF_TEXT, names=["Mara", "Fenwick"],
                                     is_known=lambda w: w != "ment")
        finally:
            pk.set_kind(big.project, was)
        return ({p: proof_store.corrections(p) for p in _PROOF_TEXT.split("\n")},
                llm.prompts)
    off, sent_off = read()
    pm.OFF -= PEOPLE_ON
    on, sent_on = read()
    proof_store.clear()
    assert on == off and sum(len(v) for v in off.values()) >= 3
    assert sent_on[0].rstrip().endswith("answer NONE.")       # the format last
    for p in _PROOF_TEXT.split("\n"):
        assert p in sent_on[0]                                # the text, as written


def _people_reply(name):
    return {"personality snapshot": "TRAITS ACTIVE: proud, wary\nEMOTIONAL STATE: tense\n"
                                    "BEHAVIOR EXAMPLES: \"aye\"\nGROWTH NOTES: none\n"
                                    "FULL ASSESSMENT: She holds firm.",
            "voice reading": "VOICE: plain and close.\nSTYLE: short lines.\n"
                             "HABIT: fragments, for the pace."}.get(name)


@pytest.mark.parametrize("kind", ["novel", "podcast"])
@pytest.mark.parametrize("name", PEOPLE)
def test_people_answers_are_read_the_same_with_their_switches_on(big, pm, monkeypatch,
                                                                 name, kind):
    from src.models import project_kind as pk
    from src.utils import proof_store
    task = tasks.TASKS[name]
    if _people_reply(name):
        monkeypatch.setattr(task, "reply", _people_reply(name))

    def result():
        proof_store.clear()
        pk.set_current(big.project)
        was = pk.kind_of(big.project)
        pk.set_kind(big.project, kind)
        try:
            _f, _rec, got = sweep.run(task, CASES[1], big)
            return _plain(got)
        finally:
            pk.set_kind(big.project, was)
    off = result()
    pm.OFF -= PEOPLE_ON
    assert result() == off and off not in (None, {}, [], "")


@pytest.mark.parametrize("name", PEOPLE)
def test_people_meet_the_standard_with_their_switches_on(big, pm, name):
    from tests.fits import standard
    pm.OFF -= PEOPLE_ON
    st = standard.measure(tasks.TASKS[name], big, standard.material(big))
    assert st.meets, (name, st.bank, st.rules, st.kind_words, st.kind_line, st.ends)


def test_people_with_their_switches_off_say_what_they_said(big, pm):
    from src.ai import prompt_bank
    assert {"character.arc", "character.snapshot", "character.interview", "voice.naming",
            "voice.reading", "proofread"} <= set(prompt_bank.jobs())
    arc = _sent("character arc", CASES[1], big, "podcast")
    assert any("changes across a novel" in s for _p, s in arc)
    proof = _sent("proofread", CASES[1], big)
    assert all(p.rstrip().endswith(p.split("TEXT:\n", 1)[1].rstrip()) for p, _s in proof)
    assert all("=== HOUSE RULES ===" not in p + s for name in PEOPLE
               for p, s in _sent(name, CASES[1], big))


def test_people_a_characters_later_lines_never_reach_the_interview(big, pm):
    """X.13b's promise, switches on: the interview at part 20 is shown none of
    the character's lines from after it."""
    from src.ai import voice_block as vb
    from src.models import project_kind as pk
    pk.set_current(big.project)
    name = big.project.characters[0].name
    point = big.chapter(20).id
    every = vb.lines_upto(big.project, [name], None, "end")[name]
    upto = {ln for _k, ln in vb.lines_upto(big.project, [name], None, point)[name]}
    later = {ln for _k, ln in every if ln not in upto and len(ln) > 12}
    assert later                                              # the story has some to leak
    pm.OFF -= PEOPLE_ON
    for case in CASES:
        for p, s in _sent("character interview", case, big):
            assert not [ln for ln in later if ln in p + s]


def test_people_a_kept_voice_reading_and_proofreading_are_used_whatever_the_switches(
        big, pm, monkeypatch):
    """Nothing stored is made again: a voice reading is kept by its sample's
    hash and the reading's version, a proofread paragraph by its words."""
    from src.ai import proofread, voice_profile
    from src.utils import proof_store

    class _NoModel:
        model = "none"

        def generate_text(self, *_a, **_k):
            raise AssertionError("something kept was made again")
    pm.OFF -= PEOPLE_ON
    sample = voice_profile.voice_sample(big.project, None, voice_profile.SAMPLE_WORDS)
    entry = {"sample": voice_profile.sample_key(sample), "voice": "kept", "style": "kept"}
    monkeypatch.setattr(voice_profile, "ai_enabled", lambda: True)
    monkeypatch.setattr(voice_profile, "cached", lambda *_a, **_k: entry)
    voice = NS(ai_voice="", ai_style="", ai_habits=[], ai_model="", ai_read="")
    assert voice_profile.ensure(voice, big.project, None, _NoModel()).ai_voice == "kept"
    proof_store.clear()
    for p in _PROOF_TEXT.split("\n"):
        proof_store.put(p, [], "kept")
    try:
        assert proofread.proofread_text(_NoModel(), _PROOF_TEXT) == 0
    finally:
        proof_store.clear()


@pytest.mark.parametrize("name", PEOPLE)
def test_people_nothing_private_reaches_them(planted_chats, pm, name):
    from src.ai import privacy
    assert _SECRET in " ".join(privacy.terms(planted_chats.project))
    for on in (False, True):
        if on:
            pm.OFF -= PEOPLE_ON
        for kind in ("novel", "podcast"):
            for p, s in _sent(name, CASES[1], planted_chats, kind):
                low = (p + s).lower()
                assert _SECRET.lower() not in low and _NOTE.lower() not in low, (name, on, kind)


# ── S.19: the companion and the submission package ─────────────────────
# (``kind_companion`` for the words of both, ``rules_companion`` and
# ``rules_package_book`` for the bank and the house rules)

COMPANION = ["companion: reader pass", "companion: judge notes", "companion: three fixes",
             "companion: fix options"]
PACKAGE = ["submission package: blurb", "submission package: query",
           "submission package: synopsis"]
FINISH = COMPANION + PACKAGE
FINISH_ON = {"kind_companion", "rules_companion", "rules_package_book"}
#: The package's first line, which the app writes and never reads back.
_WORK_LINE = re.compile(r"^THE [A-Z]+:", re.M)


@pytest.mark.parametrize("name", FINISH)
def test_finish_a_novels_requests_are_the_same_with_their_words_on(big, pm, name):
    for case in CASES:
        off = _sent(name, case, big)
        pm.OFF -= {"kind_companion"}
        on = _sent(name, case, big)
        pm.OFF |= {"kind_companion"}
        assert on and on == off                               # byte for byte


@pytest.mark.parametrize("name", FINISH)
def test_finish_a_novel_is_given_only_the_house_rules(big, pm, name):
    off = _sent(name, CASES[1], big)
    pm.OFF -= {"rules_companion", "rules_package_book"}
    on = _sent(name, CASES[1], big)
    assert on and len(on) == len(off)
    for (p1, s1), (p0, s0) in zip(on, off):
        assert p1 == p0                                       # what is asked, word for word
        head, mark, rules = s1.partition(RULES)
        assert mark and head.strip() == s0.strip()            # then the rules, once
        assert "=== HOUSE RULES" not in rules and "=== HOUSE RULES" not in s0
    if name == "companion: judge notes":                      # a model's judgement is a note
        assert "not a ruling" in on[0][1]


@pytest.mark.parametrize("name", FINISH)
def test_finish_a_podcast_keeps_the_writers_words(big, pm, name):
    from tests.fits import standard
    mat = standard.material(big)
    off = _sent(name, CASES[1], big, "podcast")
    pm.OFF -= FINISH_ON
    on = _sent(name, CASES[1], big, "podcast")
    assert on and len(on) == len(off)
    for (p1, s1), (p0, s0) in zip(on, off):
        def labels(t):
            return sorted(x for x in LABELS.findall(t) if not _WORK_LINE.match(x))
        assert labels(p1 + "\n" + s1) == labels(p0 + "\n" + s0)
        now = (p1 + "\n" + s1).splitlines()
        for ln in (p0 + "\n" + s0).splitlines():
            if len(ln.strip()) > 20 and " ".join(ln.split()) in mat:
                assert ln in now, ln[:80]                     # the writer's line, as it was


def test_finish_the_package_keeps_the_title_genre_and_byline(big, pm):
    from src.ai import submission_package as sp
    f = sp.facts(big.project)
    pm.OFF -= FINISH_ON
    for name in PACKAGE:
        for p, _s in _sent(name, CASES[1], big, "podcast"):
            first = p.split("\n", 1)[0]
            assert first.startswith("THE SHOW: ") and " podcast of 30 episodes " in first
            assert f["title"] in first and f["byline"] in first
            assert f["genre_label"].lower() in first          # as the package says it
            assert sp._words_about(f["words"]) in first
        for p, _s in _sent(name, CASES[1], big):
            assert p.startswith(f"THE BOOK: {f['title']}, a ")  # a Novel's, as it was


_FINISH_REPLIES = {
    "companion: reader pass": ("HOOKS:\n- \"the lamp on the sill\" — I wanted to know who lit it\n"
                               "DIPS:\n- \"the long list of nets\" — it slowed\n"
                               "QUESTIONS:\n- Who lit the lamp?\n"
                               "BEATS:\n- \"she did not turn\" — it landed\n"
                               "OVERALL:\nIt held me to the end."),
    "companion: judge notes": ("1. KEEP\n2. DROP\n3. KEEP\n"
                               "NOTE P2: The lamp was out in the scene before."),
    "companion: fix options": ("SUGGESTION 1 (fix):\nThe tide came in slow over the stones.\n"
                               "WHY: shorter.\n\nSUGGESTION 2 (alternative):\n"
                               "Slow, the tide came over the stones.\nWHY: the rhythm."),
}
_PACKAGE_REPLY = ("The Lantern Coast follows a keeper who finds the lamp lit on a night no one "
                  "should have been on the cliff, and the question of who lit it pulls her "
                  "back to the harbour she left.")


@pytest.mark.parametrize("kind", ["novel", "podcast"])
@pytest.mark.parametrize("name", FINISH)
def test_finish_answers_are_read_the_same_with_their_switches_on(big, pm, monkeypatch,
                                                                 name, kind):
    from src.models import project_kind as pk
    task = tasks.TASKS[name]
    reply = _PACKAGE_REPLY if name in PACKAGE else _FINISH_REPLIES.get(name)
    if reply:
        monkeypatch.setattr(task, "reply", reply)

    def result():
        pk.set_current(big.project)
        was = pk.kind_of(big.project)
        pk.set_kind(big.project, kind)
        try:
            _f, _rec, got = sweep.run(task, CASES[1], big)
            return _plain(got)
        finally:
            pk.set_kind(big.project, was)
    off = result()
    pm.OFF -= FINISH_ON
    assert result() == off and off not in (None, {}, [], "")


@pytest.mark.parametrize("name", FINISH)
def test_finish_meets_the_standard_with_their_switches_on(big, pm, name):
    from tests.fits import standard
    pm.OFF -= FINISH_ON
    st = standard.measure(tasks.TASKS[name], big, standard.material(big))
    assert st.meets, (name, st.bank, st.rules, st.kind_words, st.kind_line, st.ends)


def test_finish_with_their_switches_off_say_what_they_said(big, pm):
    from src.ai import prompt_bank
    assert {"reading.reader", "companion.judge", "companion.fixes", "passage.critique",
            "package.book"} <= set(prompt_bank.jobs())
    reader = _sent("companion: reader pass", CASES[1], big, "podcast")
    assert any("of a novel in progress" in s for _p, s in reader)
    for name in PACKAGE:
        assert all(p.startswith("THE BOOK: ") for p, _s in _sent(name, CASES[1], big, "podcast"))
    assert all("=== HOUSE RULES ===" not in p + s for name in FINISH
               for p, s in _sent(name, CASES[1], big))


# The private values of ``tests/test_phase_x.py``: a reader's name among them (X9).
_CONTACT = "ring Ysolde Pemberthy on 0161 555 0177"
_READER = "Thaddeus Wrenfold"


@pytest.fixture(scope="module")
def planted_readers():
    from src.data import reader_notes, sources_store
    from src.models import project_kind as pk
    from tests.fits import big_project, env
    tmp = Path(tempfile.mkdtemp(prefix="s19_private_"))
    with env.isolated(tmp):
        b = big_project.build(tmp / "big")
        p = b.project
        p.characters[3].secret = _SECRET
        p.characters[3].notes += "\nPrivate: " + _NOTE
        sources_store.add(p, "Harbour clerk", "person", reach=_CONTACT, on_record=False)
        reader_notes.save(p, {"format_version": 1, "imports": [], "manuscripts": {"main": {
            "notes": [{"id": "r1", "fp": "x", "import": "", "reader": _READER,
                       "kind": "comment", "text": "Too slow here.", "quote": "", "offset": 0,
                       "place": "", "page": "", "when": "", "dismissed": False}]}}})
        pk.set_true_story(p, True)
        p.save_project(b.path)
        tasks.prepare(b)
        yield b


@pytest.mark.parametrize("name", FINISH)
def test_finish_nothing_private_reaches_them(planted_readers, pm, name):
    from src.ai import privacy
    terms = " ".join(privacy.terms(planted_readers.project))
    assert _READER in terms and _SECRET in terms and _CONTACT in terms
    for on in (False, True):
        if on:
            pm.OFF -= FINISH_ON
        for kind in ("novel", "podcast"):
            for p, s in _sent(name, CASES[1], planted_readers, kind):
                low = (p + s).lower()
                for value in (_SECRET, _NOTE, _CONTACT, _READER):
                    assert value.lower() not in low, (name, on, kind, value)


# ── S.20: the world, the cards and the chat's helpers ───────────────────
# (``kind_world`` for the words, ``rules_world`` for the bank, the house rules
# and the field prompts' format after the evidence)

WORLD = ["canon: fill an element", "world check", "world: character profile",
         "world: strengthen a field", "story memory: decisions", "chats: compact",
         "search summary (older index)", "summary export: plot"]
WORLD_ON = {"kind_world", "rules_world"}
#: The two whose format moves after the evidence (X7).
WORLD_FORMAT_LAST = {"world: character profile", "world: strengthen a field"}


def _squash(text):
    return " ".join((text or "").split())


@pytest.mark.parametrize("name", WORLD)
def test_world_a_novels_requests_are_the_same_with_their_words_on(big, pm, name):
    for case in CASES:
        off = _sent(name, case, big)
        pm.OFF -= {"kind_world"}
        on = _sent(name, case, big)
        pm.OFF |= {"kind_world"}
        assert on and on == off                               # byte for byte


@pytest.mark.parametrize("name", WORLD)
def test_world_a_novel_is_given_only_the_house_rules_and_the_format_last(big, pm, name):
    off = _sent(name, CASES[1], big)
    pm.OFF -= {"rules_world"}
    on = _sent(name, CASES[1], big)
    assert on and len(on) == len(off)
    for (p1, s1), (p0, s0) in zip(on, off):
        head, mark, rules = s1.partition(RULES)
        assert mark and "=== HOUSE RULES" not in rules and "=== HOUSE RULES" not in s0
        if name not in WORLD_FORMAT_LAST:
            assert p1 == p0 and head.strip() == s0.strip()    # the rules, once, and no more
            continue
        assert p1.startswith(p0)                              # the request as it was, then
        tail = p1[len(p0):].strip()                           # its format, moved, not new
        assert tail and _squash(s0).endswith(_squash(tail).rstrip("."))
        assert _squash(s0).startswith(_squash(head)) and tail.split("\n")[0] not in s1


@pytest.mark.parametrize("name", WORLD)
def test_world_a_podcast_keeps_the_writers_words(big, pm, name):
    from tests.fits import standard
    mat = standard.material(big)
    off = _sent(name, CASES[1], big, "podcast")
    pm.OFF -= WORLD_ON
    on = _sent(name, CASES[1], big, "podcast")
    assert on and len(on) == len(off)
    for (p1, s1), (p0, s0) in zip(on, off):
        assert sorted(LABELS.findall(p1 + "\n" + s1)) == sorted(LABELS.findall(p0 + "\n" + s0))
        assert sorted(_KEY.findall(p1 + s1)) == sorted(_KEY.findall(p0 + s0))
        now = (p1 + "\n" + s1).splitlines()
        for ln in (p0 + "\n" + s0).splitlines():
            if len(ln.strip()) > 20 and " ".join(ln.split()) in mat:
                assert ln in now, ln[:80]                     # the writer's line, as it was


def test_world_the_writers_names_stay_in_the_field_prompts(big, pm):
    """A name is filled in after the kind's words: nothing in it is changed."""
    from src.ai import field_synthesizer as fs
    from src.models import project_kind as pk
    from tests.fits.recorder import Recorder
    pm.OFF -= WORLD_ON
    pk.set_current(big.project)
    was = pk.kind_of(big.project)
    pk.set_kind(big.project, "podcast")
    try:
        rec = Recorder(1_000_000, 8192, "large", reply="The book is kept at the quay.")
        fs.synthesize_field("The Book of Chapters", "faction", "description",
                            "The Book of Chapters keeps the manuscript of the tides.", "", "",
                            llm_client=rec)
        fs.synthesize_character_profile("Novella Fiction", [("x", "Novella Fiction reads.")],
                                        "", {}, llm_client=rec)
    finally:
        pk.set_kind(big.project, was)
    sent = [s.text() for s in rec.sent]
    assert '"The Book of Chapters"' in sent[0] and "Describe The Book of Chapters" in sent[0]
    assert "The Book of Chapters keeps the manuscript of the tides." in sent[0]
    assert '"Novella Fiction"' in sent[1] and "profile for Novella Fiction." in sent[1]


_WORLD_REPLIES = {
    "canon: fill an element": "ROLE: supporting\nPERSONALITY: Guarded and kind.\n"
                              "NOTES: Busy at dawn.",
    "world check": json.dumps({"verdict": "conflict", "reason": "The record has the guild "
                               "on the quay.", "quote": "", "field": "description",
                               "record_fix": "", "text_fix": ""}),
    "story memory: decisions": "DECISION: Mara never returns to the Weir House.",
}


@pytest.mark.parametrize("kind", ["novel", "podcast"])
@pytest.mark.parametrize("name", WORLD)
def test_world_answers_are_read_the_same_with_their_switches_on(big, pm, monkeypatch,
                                                                name, kind):
    from src.models import project_kind as pk
    task = tasks.TASKS[name]
    if name in _WORLD_REPLIES:
        monkeypatch.setattr(task, "reply", _WORLD_REPLIES[name])

    def result():
        pk.set_current(big.project)
        was = pk.kind_of(big.project)
        pk.set_kind(big.project, kind)
        try:
            _f, _rec, got = sweep.run(task, CASES[1], big)
            return _plain(got)
        finally:
            pk.set_kind(big.project, was)
    off = result()
    pm.OFF -= WORLD_ON
    assert result() == off and off not in (None, {}, [], "")


@pytest.mark.parametrize("name", WORLD)
def test_world_meet_the_standard_with_their_switches_on(big, pm, name):
    from tests.fits import standard
    pm.OFF -= WORLD_ON
    st = standard.measure(tasks.TASKS[name], big, standard.material(big))
    assert st.meets, (name, st.bank, st.rules, st.kind_words, st.kind_line, st.ends)


def test_world_with_their_switches_off_say_what_they_said(big, pm):
    from src.ai import prompt_bank
    assert {"canon.fill", "world.check", "world.profile", "world.field", "memory.decisions",
            "chat.compact", "search.summary", "export.summary"} <= set(prompt_bank.jobs())
    said = {name: _sent(name, CASES[1], big, "podcast") for name in WORLD}
    assert any("help a novelist record" in s for _p, s in said["canon: fill an element"])
    assert any("from a manuscript." in s for _p, s in said["world: character profile"])
    assert any("You keep a fiction writer's" in s for _p, s in said["story memory: decisions"])
    assert any("scene or chapter." in s for _p, s in said["search summary (older index)"])
    assert all("=== HOUSE RULES ===" not in p + s for got in said.values() for p, s in got)


@pytest.mark.parametrize("name", WORLD)
def test_world_nothing_private_reaches_them(planted_readers, pm, name):
    from src.ai import privacy
    terms = " ".join(privacy.terms(planted_readers.project))
    assert _READER in terms and _SECRET in terms and _CONTACT in terms
    for on in (False, True):
        if on:
            pm.OFF -= WORLD_ON
        for kind in ("novel", "podcast"):
            for p, s in _sent(name, CASES[1], planted_readers, kind):
                low = (p + s).lower()
                for value in (_SECRET, _NOTE, _CONTACT, _READER):
                    assert value.lower() not in low, (name, on, kind, value)


# ── S.21: rewording, word suggestions and speech ────────────────────────
# (``kind_rewording`` for the words, ``rules_rewording`` for the bank, the house
# rules and speech's format after the text, never read aloud)

REWORD = ["rephrase window", "rephrase window: who speaks", "rephrase: chat turn",
          "passage pick", "word suggestions", "word suggestions: world words", "adaptation",
          "audio export: format for speech", "read aloud: prepare for speech"]
REWORD_ON = {"kind_rewording", "rules_rewording"}
SPEECH = {"audio export: format for speech": "Output ONLY the complete reformatted text.",
          "read aloud: prepare for speech": "Output the complete reformatted text only."}
#: The S.7 fitting of the Rephrase window, at a window that gives parts up.
SMALL_WINDOW = (4096, 512, "small")


@pytest.mark.parametrize("name", REWORD)
def test_reword_a_novels_requests_are_the_same_with_their_words_on(big, pm, name):
    for case in CASES:
        off = _sent(name, case, big)
        pm.OFF -= {"kind_rewording"}
        on = _sent(name, case, big)
        pm.OFF |= {"kind_rewording"}
        assert on and on == off                               # byte for byte


@pytest.mark.parametrize("name", REWORD)
def test_reword_a_novel_is_given_only_the_house_rules(big, pm, name):
    from src.ai.rephrasing_agent import RephrasingAgent
    off = _sent(name, CASES[1], big)
    pm.OFF -= {"rules_rewording"}
    on = _sent(name, CASES[1], big)
    assert on and len(on) == len(off)
    if name == "rephrase window":                             # its rules were there: the
        assert on == off                                      # bank's words are the same
        return
    for (p1, s1), (p0, s0) in zip(on, off):
        head, mark, rules = s1.partition(RULES)
        assert mark and "=== HOUSE RULES" not in rules and "=== HOUSE RULES" not in s0
        if name == "rephrase: chat turn":                     # the window's own system, from
            assert head.strip() == RephrasingAgent.REPHRASE_SYSTEM.strip()   # the bank
            assert p1 == p0
            continue
        assert head.strip() == s0.strip()                     # the rules, once, and no more
        if name not in SPEECH:
            assert p1 == p0
            continue
        fmt = SPEECH[name]                                    # the format moved after the text,
        assert p1.endswith("\n\n" + fmt) and fmt in p0        # no word added or taken
        assert _squash(p1[:-len(fmt)]) == _squash(p0.replace(" " + fmt, "", 1))


def test_reword_the_rephrase_windows_fitting_is_untouched(big, pm):
    """S.7: what a small window gives up (and says) is the same, switches on."""
    off = _sent("rephrase window", SMALL_WINDOW, big)
    pm.OFF -= REWORD_ON
    assert _sent("rephrase window", SMALL_WINDOW, big) == off


@pytest.mark.parametrize("name", REWORD)
def test_reword_a_podcast_keeps_the_writers_words(big, pm, name):
    from tests.fits import standard
    mat = standard.material(big)
    off = _sent(name, CASES[1], big, "podcast")
    pm.OFF -= REWORD_ON
    on = _sent(name, CASES[1], big, "podcast")
    assert on and len(on) == len(off)
    for (p1, s1), (p0, s0) in zip(on, off):
        if name == "rephrase: chat turn":       # the sweep's stand-in system gives way to the
            s1 = s0 = ""                        # window's own, from the bank (a test above)
        assert sorted(LABELS.findall(p1 + "\n" + s1)) == sorted(LABELS.findall(p0 + "\n" + s0))
        now = (p1 + "\n" + s1).splitlines()
        for ln in (p0 + "\n" + s0).splitlines():
            if len(ln.strip()) > 20 and " ".join(ln.split()) in mat:
                assert ln in now, ln[:80]                     # the writer's line, as it was


@pytest.mark.parametrize("kind", ["novel", "podcast"])
@pytest.mark.parametrize("name", REWORD)
def test_reword_the_passage_is_sent_whole_and_unchanged(big, pm, name, kind):
    """Every paragraph of the words being reworded that was sent is sent as
    written with the switches on; where it fits, all of it."""
    about = tasks.TASKS[name].about
    text = about(big) if about else ""
    off = "\n".join(p for p, _s in _sent(name, CASES[1], big, kind))
    pm.OFF -= REWORD_ON
    on = "\n".join(p for p, _s in _sent(name, CASES[1], big, kind))
    for para in (text or "").split("\n\n"):
        if len(para.strip()) > 40:
            assert (para in on) == (para in off), para[:60]
            if name in SPEECH or name in ("rephrase window", "passage pick"):
                assert para in on, para[:60]


def _copies_everything(prompt, system, _n):
    """A stand-in that gives back its whole request: the prompt's own lines
    would be read aloud unless they are taken out."""
    return f"{system}\n{prompt}"


@pytest.mark.parametrize("kind", ["novel", "podcast"])
@pytest.mark.parametrize("name", sorted(SPEECH))
def test_reword_speech_never_reads_a_line_of_the_prompt_aloud(big, pm, monkeypatch, name,
                                                              kind):
    from src.models import project_kind as pk
    task = tasks.TASKS[name]
    monkeypatch.setattr(task, "reply", _copies_everything)
    words = task.about(big)

    def read():
        pk.set_current(big.project)
        was = pk.kind_of(big.project)
        pk.set_kind(big.project, kind)
        try:
            _f, rec, got = sweep.run(task, CASES[1], big)
            return rec, got
        finally:
            pk.set_kind(big.project, was)
    rec, got = read()
    assert SPEECH[name] in got or _squash(got) == _squash(words)   # off: as before
    pm.OFF -= REWORD_ON
    rec, got = read()
    assert rec.sent and _squash(got) == _squash(words)        # the writer's words, all of them
    writer = _squash(words).lower()
    for s in rec.sent:
        for ln in (s.prompt + "\n" + (s.system or "")).splitlines():
            n = _squash(ln).lower()
            if len(n) > 3 and n not in writer:
                assert n not in _squash(got).lower(), ln[:80]


@pytest.mark.parametrize("name", sorted(SPEECH))
def test_reword_speech_sends_nothing_new(big, pm, name):
    """With the switches on, a speech pass sends the lines it sent before,
    its format moved, and the house rules: nothing of the project's besides."""
    off = _sent(name, CASES[1], big, "podcast")
    pm.OFF -= REWORD_ON
    on = _sent(name, CASES[1], big, "podcast")
    assert on and len(on) == len(off)
    for (p1, s1), (p0, s0) in zip(on, off):
        was = {_squash(x) for x in (p0 + "\n" + s0).splitlines()}
        head, _m, rules = s1.partition(RULES)
        for ln in (p1 + "\n" + head).splitlines():
            assert not ln.strip() or _squash(ln) in was or _squash(ln) == SPEECH[name] \
                or _squash(ln) in _squash(p0), ln[:80]
        for ln in rules.strip().splitlines():
            assert ln.startswith("- ") or not ln.strip()       # the house rules' own lines


_REWORD_REPLIES = {
    "passage pick": '"By evening the tide had"',
    "word suggestions": "WORDS: dim; faint; wan\nREWRITE: The lamp burned low.\n"
                        "REWRITE: Its light was thin.",
}


@pytest.mark.parametrize("kind", ["novel", "podcast"])
@pytest.mark.parametrize("name", REWORD)
def test_reword_answers_are_read_the_same_with_their_switches_on(big, pm, monkeypatch,
                                                                 name, kind):
    from src.ai import word_suggest
    from src.models import project_kind as pk
    task = tasks.TASKS[name]
    if name in _REWORD_REPLIES:
        monkeypatch.setattr(task, "reply", _REWORD_REPLIES[name])

    def result():
        word_suggest._CACHE.clear()
        pk.set_current(big.project)
        was = pk.kind_of(big.project)
        pk.set_kind(big.project, kind)
        try:
            _f, _rec, got = sweep.run(task, CASES[1], big)
            return _plain(got)
        finally:
            pk.set_kind(big.project, was)
    off = result()
    pm.OFF -= REWORD_ON
    assert result() == off


@pytest.mark.parametrize("name", REWORD)
def test_reword_meet_the_standard_with_their_switches_on(big, pm, name):
    from tests.fits import standard
    pm.OFF -= REWORD_ON
    st = standard.measure(tasks.TASKS[name], big, standard.material(big))
    assert st.meets, (name, st.bank, st.rules, st.kind_words, st.kind_line, st.ends)


def test_reword_with_their_switches_off_say_what_they_said(big, pm):
    import src.ai.adaptation  # noqa: F401  (each registers its own where it is written)
    import src.ai.passage_pick  # noqa: F401
    import src.ai.rephrasing_agent  # noqa: F401
    import src.ai.rewording_kind  # noqa: F401
    import src.ai.word_suggest  # noqa: F401
    from src.ai import prompt_bank
    assert {"rephrase.window", "rephrase.speaker", "rephrase.infer", "rephrase.lines",
            "passage.pick", "word.suggest", "world_word.auto", "world_word.chosen",
            "adaptation.draft", "speech.read_aloud", "speech.audio_export"} \
        <= set(prompt_bank.jobs())
    said = {name: _sent(name, CASES[1], big, "podcast") for name in REWORD}
    assert any("a writer means in their chapter" in s for _p, s in said["passage pick"])
    assert any("times in this chapter" in p for p, _s in said["word suggestions"])
    for name, fmt in SPEECH.items():                          # the format before the text
        assert all(fmt in p and not p.rstrip().endswith(fmt) for p, _s in said[name]), name
    for name in REWORD:
        if name != "rephrase window":                         # its rules were there before
            assert all("=== HOUSE RULES ===" not in p + s for p, s in said[name]), name


@pytest.mark.parametrize("name", REWORD)
def test_reword_nothing_private_reaches_them(planted_readers, pm, name):
    from src.ai import privacy
    terms = " ".join(privacy.terms(planted_readers.project))
    assert _READER in terms and _SECRET in terms and _CONTACT in terms
    for on in (False, True):
        if on:
            pm.OFF -= REWORD_ON
        for kind in ("novel", "podcast"):
            for p, s in _sent(name, CASES[1], planted_readers, kind):
                low = (p + s).lower()
                for value in (_SECRET, _NOTE, _CONTACT, _READER):
                    assert value.lower() not in low, (name, on, kind, value)


# ── S.22: the Video Studio's requests ───────────────────────────────────
# (``kind_studio`` for the words, ``rules_studio`` for the bank and the house
# rules; no Studio model is read or written differently, no file under
# ``<project>_video_studio`` is touched, nothing runs ffmpeg or a video backend)

STUDIO = sorted(n for n in tasks.TASKS if n.startswith("studio: "))
STUDIO_ON = {"kind_studio", "rules_studio"}
#: The headings the Studio's fitting and background look for (``studio_requests``,
#: ``studio_context.into``), and the JSON keys and tags it reads in a reply.
STUDIO_READS = ("CHAPTER PROSE", "CHAPTER CONTEXT (excerpt):", "PLOT CONTEXT:", "CHARACTERS",
                "SETTINGS", "RAG CONTEXT", "PROSE (grounding", "Output schema (JSON):",
                "Return JSON only.", "SCENE PROMPT", "Task:", "SOURCE DETAIL:", "Prose passage:",
                "Summarize as scene action.", "RULES:", "CURRENT DECK STATE:", "TOOLS:", "NONE",
                "```json")


def test_studio_has_twelve_requests():
    assert len(STUDIO) == 12


@pytest.mark.parametrize("name", STUDIO)
def test_studio_a_novels_requests_are_the_same_with_their_words_on(big, pm, name):
    for case in CASES:
        off = _sent(name, case, big)
        pm.OFF -= {"kind_studio"}
        on = _sent(name, case, big)
        pm.OFF |= {"kind_studio"}
        assert on and on == off                               # byte for byte


def _without_rules(system):
    """``system`` with its house rules taken out (they end at a blank line)."""
    at = system.find("=== HOUSE RULES ===")
    if at < 0:
        return system, ""
    end = system.find("\n\n", at)
    rules = system[at:] if end < 0 else system[at:end]
    return (system[:at].rstrip("\n") + ("\n\n" + system[end + 2:] if end >= 0 else "")), rules


@pytest.mark.parametrize("name", STUDIO)
def test_studio_a_novel_is_given_only_the_house_rules(big, pm, name):
    off = _sent(name, CASES[1], big)
    pm.OFF -= {"rules_studio"}
    on = _sent(name, CASES[1], big)
    assert on and len(on) == len(off)
    for (p1, s1), (p0, s0) in zip(on, off):
        assert p1 == p0                                       # what is asked, word for word
        rest, rules = _without_rules(s1)
        assert rules and s1.count("=== HOUSE RULES ===") == 1 and "=== HOUSE RULES" not in s0
        assert rest.strip() == s0.strip()                     # the rules, once, and no more
        if name == "studio: slide assistant":                 # before the deck, which the
            assert s1.index("=== HOUSE RULES") < s1.index("CURRENT DECK STATE:")   # fitting
        elif s0:                                              # may shorten
            assert s1.startswith(s0.rstrip())                 # after the instructions


@pytest.mark.parametrize("name", STUDIO)
def test_studio_a_podcast_keeps_the_writers_words(big, pm, name):
    from tests.fits import standard
    mat = standard.material(big)
    off = _sent(name, CASES[1], big, "podcast")
    pm.OFF -= STUDIO_ON
    on = _sent(name, CASES[1], big, "podcast")
    assert on and len(on) == len(off)
    for (p1, s1), (p0, s0) in zip(on, off):
        assert p1.count("\n") == p0.count("\n")               # no line added to the request
        assert sorted(_KEY.findall(p1 + s1)) == sorted(_KEY.findall(p0 + s0))
        for mark in STUDIO_READS:
            assert (p1 + s1).count(mark) == (p0 + s0).count(mark), mark
        now = (p1 + "\n" + s1).splitlines()
        for ln in (p0 + "\n" + s0).splitlines():
            if len(ln.strip()) > 20 and " ".join(ln.split()) in mat:
                assert ln in now, ln[:80]                     # the writer's line, as it was
        for title in [c.title for c in big.project.manuscript.chapters if c.title]:
            assert (p1 + s1).count(title) == (p0 + s0).count(title), title


def test_studio_a_found_parts_name_is_kept(big, pm):
    """Only the search's own label for a part's planning changes; the part's
    name after it, and a writer's line that merely starts alike, stay."""
    from src.ai import studio_kind
    from src.models import project_kind as pk
    text = ("Chapter Planning — The Lantern Coast › Ch. 4: The Chapter House\n"
            "Description: Chapter Planning is what Mara calls her notebook.\n"
            "From Ch. 4: The Chapter House (excerpt):\nThe chapter bell rang.")
    pm.OFF -= STUDIO_ON
    was = pk.kind_of(big.project)
    pk.set_kind(big.project, "podcast")
    try:
        got = studio_kind.found(big.project, text)
    finally:
        pk.set_kind(big.project, was)
    assert got.split("\n")[0] == "Episode Planning — The Lantern Coast › Ch. 4: The Chapter House"
    assert got.split("\n")[1:] == text.split("\n")[1:]
    assert studio_kind.found(big.project, text) == text      # a Novel's, as it was


_STUDIO_REPLIES = {
    "studio: find the passage": '"By evening the tide had followed the jar"',
    "studio: card chat": "Keep it wide.\n```\nA cold harbour stair, Mara in the frame.\n```",
    "studio: slide assistant": 'Done.\n```json\n[{"tool":"set_slide_text","args":{"slide":2,'
                               '"title":"The alley"}}]\n```',
}


@pytest.mark.parametrize("kind", ["novel", "podcast"])
@pytest.mark.parametrize("name", STUDIO)
def test_studio_answers_are_read_the_same_with_their_switches_on(big, pm, monkeypatch, name,
                                                                 kind):
    from src.models import project_kind as pk
    task = tasks.TASKS[name]
    if name in _STUDIO_REPLIES:
        monkeypatch.setattr(task, "reply", _STUDIO_REPLIES[name])

    def result():
        pk.set_current(big.project)
        was = pk.kind_of(big.project)
        pk.set_kind(big.project, kind)
        try:
            _f, _rec, got = sweep.run(task, CASES[1], big)
            return _plain(got)
        finally:
            pk.set_kind(big.project, was)
    off = result()
    pm.OFF -= STUDIO_ON
    assert result() == off


@pytest.mark.parametrize("name", STUDIO)
def test_studio_meet_the_standard_with_their_switches_on(big, pm, name):
    from tests.fits import standard
    pm.OFF -= STUDIO_ON
    st = standard.measure(tasks.TASKS[name], big, standard.material(big))
    assert st.meets, (name, st.bank, st.rules, st.kind_words, st.kind_line, st.ends)


def test_studio_with_their_switches_off_say_what_they_said(big, pm):
    import src.ai.studio_kind  # noqa: F401  (each registers its own where it is written)
    import src.ui.video_studio.chapter_text_picker  # noqa: F401
    import src.ui.video_studio.conversation_panel  # noqa: F401
    import src.video_studio.ai_director  # noqa: F401
    import src.video_studio.slide_agent  # noqa: F401
    from src.ai import prompt_bank
    assert {"studio.fill_chapter", "studio.fill_plan", "studio.rewrite", "studio.actions",
            "studio.enrich", "studio.refine_image", "studio.refine_video",
            "studio.find_passage", "studio.action_summary", "studio.card_chat",
            "studio.slides", "studio.export_tip"} <= set(prompt_bank.jobs())
    said = {name: _sent(name, CASES[1], big, "podcast") for name in STUDIO}
    assert any("Given a chapter and" in s for _p, s in said["studio: fill from a chapter"])
    assert any("Chapter title: " in p for p, _s in said["studio: fill from the plan"])
    assert any("Chapter intent: " in p for p, _s in said["studio: rewrite a card"])
    assert any("Chapter Planning — " in p for p, _s in said["studio: enrich an action"])
    assert any("isn't in this chapter." in p for p, _s in said["studio: find the passage"])
    assert any("video-book / audiobook" in s for _p, s in said["studio: slide assistant"])
    assert all(not s for _p, s in said["studio: export tip"])
    assert all("=== HOUSE RULES ===" not in p + s for got in said.values() for p, s in got)


def _files(root):
    import hashlib
    return {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(Path(root).rglob("*")) if p.is_file()}


def test_studio_stores_nothing_whatever_the_switches(big, pm):
    """The twelve write nothing more with the switches on than off: no card,
    storyboard, Studio model or file beside the project changes."""
    root = Path(big.path).parent
    for name in STUDIO:
        _sent(name, CASES[1], big, "podcast")
    was = _files(root)
    pm.OFF -= STUDIO_ON
    for name in STUDIO:
        for kind in ("novel", "podcast"):
            _sent(name, CASES[1], big, kind)
    assert _files(root) == was


@pytest.mark.parametrize("name", STUDIO)
def test_studio_nothing_private_reaches_them(planted_readers, pm, name):
    from src.ai import privacy
    terms = " ".join(privacy.terms(planted_readers.project))
    assert _READER in terms and _SECRET in terms and _CONTACT in terms
    for on in (False, True):
        if on:
            pm.OFF -= STUDIO_ON
        for kind in ("novel", "podcast"):
            for p, s in _sent(name, CASES[1], planted_readers, kind):
                low = (p + s).lower()
                for value in (_SECRET, _NOTE, _CONTACT, _READER):
                    assert value.lower() not in low, (name, on, kind, value)
