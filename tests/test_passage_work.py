"""A.43 (5 Dec): rephrasings, revisions and suggestions of one passage.

Fake models on the made-up chapter 5 (with its planted faults); no Qt,
no real model."""

import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import drafting_project as dp  # noqa: E402

from src.ai import passage_ref as pr, passage_work as pw  # noqa: E402

ADVERBS = dp.PLANTED[1]["faulted"]          # paragraph 3
AGE = dp.PLANTED[7]["faulted"]              # paragraph 31

GOOD = [
    "Presently, swollen with conceit, I went up-stairs and gave my prisoner his liberty. He "
    "gave me good-morning civilly enough; and I gave the same to him, smiling down upon him "
    "from the heights of my sufficiency. Soon we were set to breakfast, as it might have been "
    "the day before.",
    "Presently, all swollen with conceit, I went up-stairs and gave my prisoner his liberty. "
    "He gave me good-morning; and I gave the same to him, smiling down upon him from the "
    "heights of my sufficiency. Soon we were set to breakfast, as it might have been the day "
    "before.",
    "Presently, swollen with conceit, I went up-stairs and set my prisoner at liberty. He "
    "gave me good-morning very civilly; and I gave the same to him, smiling down from the "
    "heights of my sufficiency. Soon we sat to breakfast, just as it might have been the day "
    "before.",
]
NAMED = GOOD[1].replace("He gave me", "Mr Fotheringay gave me")
EVENT = GOOD[1].replace("Soon we were set to breakfast",
                        "Then a man with a pistol burst in, and soon we were set to breakfast")


class Fake:
    """A model that gives the replies it is handed, in order, and keeps
    every request."""

    def __init__(self, replies):
        self.replies = list(replies)
        self.prompts, self.systems = [], []
        self.model_name = "fake"

    def generate_text(self, prompt, system_prompt="", **k):
        self.prompts.append(prompt)
        self.systems.append(system_prompt)
        return self.replies.pop(0) if self.replies else ""


def three(*texts):
    return "\n\n".join(f"=== VERSION {i + 1} ===\n{t}" for i, t in enumerate(texts))


@pytest.fixture(scope="module")
def made(tmp_path_factory):
    p = dp.build(tmp_path_factory.mktemp("work"), faulted=True)
    ch = p.manuscript.chapters[4]
    return p, ch, ch.content


def _ref(text, para):
    a = text.index(para)
    return pr.at(text, a, a + len(para), "place")


# ── kind_of ───────────────────────────────────────────────────────────

REPHRASES = ["rephrase this", "reword the paragraph", "say it another way", "tighten this",
             "shorter, please", "make it smoother", "give me another version",
             "can you rephrase paragraph 3", "say this differently", "some alternatives?"]
REVISES = ["make this angrier", "cut the adverbs", "fix the tense here",
           "he should be seventeen, not fourteen", "add the cold in his face",
           "remove the dream", "make the dialogue sharper", "let the boy dance on the step",
           "change the age to seventeen", "revise this from the critique"]
SUGGESTS = ["any thoughts on this paragraph?", "is this working?", "what would you change?",
            "suggestions for the opening", "critique this scene", "does this read well?",
            "how can I improve this paragraph", "what do you think of this?",
            "is it too long?", "give me feedback on this"]


@pytest.mark.parametrize("message", REPHRASES)
def test_kind_of_rephrase(message):
    assert pw.kind_of(message) == "rephrase"


@pytest.mark.parametrize("message", REVISES)
def test_kind_of_revise(message):
    assert pw.kind_of(message) == "revise"


@pytest.mark.parametrize("message", SUGGESTS)
def test_kind_of_suggest(message):
    assert pw.kind_of(message) == "suggest"


@pytest.mark.parametrize("message", ["this paragraph", "the opening", "paragraph 3", ""])
def test_a_bare_place_has_no_kind(message):
    assert pw.kind_of(message) == ""


# ── Rephrase ──────────────────────────────────────────────────────────

def test_three_good_rephrasings_come_back_ordered_each_with_its_changes(made):
    p, ch, t = made
    llm = Fake([three(*GOOD)])
    res = pw.run(p, ch, _ref(t, ADVERBS), "rephrase", "plainer", llm=llm)
    assert not res.refused and len(res.versions) == 3, res.left_out
    assert all(v.changes for v in res.versions)
    assert [len(v.notes) for v in res.versions] == sorted(len(v.notes) for v in res.versions)
    assert all(v.request and "THE PASSAGE (rephrase this)" in v.request for v in res.versions)
    assert res.request == res.versions[0].request and res.requests == 1


def test_a_rephrasing_that_changes_a_name_is_left_out_with_why(made):
    p, ch, t = made
    res = pw.run(p, ch, _ref(t, ADVERBS), "rephrase", "",
                 llm=Fake([three(GOOD[0], NAMED, GOOD[2])]))
    assert len(res.versions) == 2 and len(res.left_out) == 1
    assert "Fotheringay" in res.left_out[0]
    assert all("Fotheringay" not in v.text for v in res.versions)


def test_a_rephrasing_that_adds_an_event_is_left_out(made):
    p, ch, t = made
    res = pw.run(p, ch, _ref(t, ADVERBS), "rephrase", "",
                 llm=Fake([three(GOOD[0], EVENT)]))
    assert [v.text for v in res.versions] == [GOOD[0]]
    assert res.left_out and "pistol" in res.left_out[0]


TENSE = dp.PLANTED[5]["faulted"]            # paragraph 26, already in the present
PRESENT = ("The wind, from that cold quarter the north-west, blows nearly in our faces as we "
           "go. It is June; the grass is white with daisies, and the trees with blossom; but, "
           "by our blue nails and aching wrists, it might have been winter and the whiteness "
           "a December frost.")
PAST = ("The wind, from that cold quarter the north-west, blew nearly in our faces as we "
        "went. It was June; the grass was white with daisies, and the trees with blossom; "
        "but, by our blue nails and aching wrists, it might have been winter and the "
        "whiteness a December frost.")


def test_a_rephrasing_keeping_the_passages_own_tense_is_offered_with_a_note(made):
    """A.46 (5 Dec, Gemma): the passage is in the present in a chapter told
    in the past; a rephrasing that keeps its tense was left out for
    "switches to present tense", which the passage already did."""
    p, ch, t = made
    assert dp.PLANTED[5]["kind"] == "tense"
    res = pw.run(p, ch, _ref(t, TENSE), "rephrase", "", llm=Fake([three(PRESENT, PAST)]))
    assert [v.text for v in res.versions] == [PAST, PRESENT], res.left_out
    assert "present tense" in res.versions[1].why and not res.left_out


def test_a_revision_keeping_the_wrong_tense_is_still_left_out(made):
    """Only a rephrasing keeps them: a revision's note asked for the fix."""
    from src.ai import revise_engine as re_
    p, ch, t = made
    eng = re_.Engine(p, ch, None, llm=Fake([]), tier="mid")
    eng.text = t
    a = t.index(TENSE)
    res = pw.Result(kind="revise", ref=None)
    pw._shared(eng, re_.Passage(a, a + len(TENSE), [], TENSE), [(PRESENT, None, "r")], res)
    assert not res.versions and "present tense" in res.left_out[0]


def test_the_passage_unchanged_or_rewrapped_is_not_a_version(made):
    p, ch, t = made
    wrapped = ADVERBS.replace(" He very civilly", "\nHe very civilly")
    res = pw.run(p, ch, _ref(t, ADVERBS), "rephrase", "",
                 llm=Fake([three(ADVERBS, wrapped, GOOD[0])]))
    assert [v.text for v in res.versions] == [GOOD[0]]
    assert "unchanged" in res.left_out[0] and "re-wrapped" in res.left_out[1]


def test_rephrase_has_its_own_prompt_and_the_house_rules_once(made):
    p, ch, t = made
    llm = Fake([three(*GOOD)])
    pw.run(p, ch, _ref(t, ADVERBS), "rephrase", "", llm=llm, tier="large")
    sysp = llm.systems[0]
    assert sysp.startswith(pw.REPHRASE_LARGE[:40]) and sysp.count("=== HOUSE RULES ===") == 1
    assert "Change only what the notes ask" not in sysp


def test_a_small_tier_gets_the_small_prompt(made):
    p, ch, t = made
    llm = Fake([three(*GOOD)])
    pw.run(p, ch, _ref(t, ADVERBS), "rephrase", "", llm=llm, tier="small")
    assert llm.systems[0].startswith(pw.REPHRASE_SMALL[:40])


def test_a_private_term_never_reaches_the_model(made, monkeypatch):
    from src.ai import privacy
    p, ch, t = made
    monkeypatch.setattr(privacy, "terms", lambda project: ["Ransome", "prisoner"])
    for kind, replies in (("rephrase", [three(*GOOD)]), ("revise", [GOOD[0]] * 4),
                          ("suggest", ["WHAT WORKS\n- fine\nISSUES\n- slow"] * 4)):
        llm = Fake(replies)
        pw.run(p, ch, _ref(t, ADVERBS), kind, "plainer", llm=llm)
        assert llm.prompts, kind
        for s in llm.prompts + llm.systems:
            assert "prisoner" not in s.lower() and "ransome" not in s.lower(), kind


def test_the_changed_passage_is_refused(made):
    p, ch, t = made
    ref = _ref(t, ADVERBS)
    res = pw.run(p, ch, ref, "rephrase", "", llm=Fake([]), text="Other words." + t)
    assert res.refused.startswith("That passage has changed")


# ── Revise ────────────────────────────────────────────────────────────

def test_a_revision_mends_the_quoted_sentence_and_keeps_the_rest(made):
    p, ch, t = made
    first = "I went quickly up-stairs and happily gave my prisoner his liberty"
    mended = ADVERBS.replace("I went quickly up-stairs and happily gave",
                             "I went up-stairs and gave")
    everything = GOOD[0]
    llm = Fake([mended, everything, mended])
    res = pw.run(p, ch, _ref(t, ADVERBS), "revise", f"cut the adverbs in “{first}”", llm=llm)
    assert res.versions and res.versions[0].text == mended
    assert all(v.text != everything for v in res.versions)
    assert any("word for word" in why for why in res.left_out)
    assert len(res.versions) == 1 and len(res.versions[0].changes) == 1


def test_a_note_about_the_whole_paragraph_may_change_every_sentence(made):
    p, ch, t = made
    llm = Fake([GOOD[0], GOOD[1], GOOD[2]])
    res = pw.run(p, ch, _ref(t, ADVERBS), "revise",
                 "cut every adverb and every 'very' in this paragraph", llm=llm)
    assert len(res.versions) >= 2, res.left_out


def test_the_engine_leaving_it_alone_gives_no_version_and_its_reason(made):
    p, ch, t = made
    cannot = '{"cannot": "his age is not given anywhere"}'
    res = pw.run(p, ch, _ref(t, AGE), "revise", "make his age agree with his page",
                 llm=Fake([cannot] * 3))
    assert res.versions == [] and "could not" in res.why and "his age" in res.why


def test_from_the_critique_uses_the_kept_note_on_the_passage(made, monkeypatch):
    from src.ai import revise_notes as rn, revise_tools
    p, ch, t = made
    f = dp.PLANTED[7]
    kept = rn.Note(problem=f["problem"], fix=f["fix"], quote=f["quote"], state="taken",
                   source="critique:canon", by="model")
    other = rn.Note(problem="elsewhere", fix="x", quote=dp.PLANTED[1]["quote"], state="taken")
    monkeypatch.setattr(revise_tools, "notes_for", lambda project, chapter: ([other, kept],
                                                                             None))
    llm = Fake([AGE.replace("fourteen", "seventeen")] * 3)
    res = pw.run(p, ch, _ref(t, AGE), "revise", "revise this from the critique", llm=llm)
    assert "seventeen on his character page" in llm.prompts[0]
    assert "elsewhere" not in llm.prompts[0]
    assert res.versions and "seventeen" in res.versions[0].text
    llm2 = Fake([AGE.replace("fourteen", "seventeen")] * 3)
    pw.run(p, ch, _ref(t, AGE), "revise", "use note 2", llm=llm2)
    assert "seventeen on his character page" in llm2.prompts[0]


def test_stopping_between_requests_returns_what_is_done(made):
    p, ch, t = made
    llm = Fake([GOOD[0], GOOD[1], GOOD[2]])
    res = pw.run(p, ch, _ref(t, ADVERBS), "revise", "cut every adverb in this paragraph",
                 llm=llm, should_stop=lambda: len(llm.prompts) >= 1)
    assert len(llm.prompts) == 1 and res.stopped
    assert len(res.versions) == 1 and res.versions[0].request == llm.prompts[0]


def test_each_revision_keeps_its_request(made):
    p, ch, t = made
    llm = Fake([GOOD[0], GOOD[1], GOOD[2]])
    res = pw.run(p, ch, _ref(t, ADVERBS), "revise", "cut every adverb in this paragraph",
                 llm=llm)
    assert {v.request for v in res.versions} <= set(llm.prompts)
    assert all("THE PASSAGE (revise this)" in v.request for v in res.versions)


# ── Suggest ───────────────────────────────────────────────────────────

CRITIQUE = """WHAT WORKS
- The conceit carries the paragraph.

ISSUES
- Thick with adverbs.
- 'very' twice.

Suggestion 1 (tightened):
{a}
Why: the conceit is already there.

Suggestion 2 (plainer):
{b}
Why: fewer words.

Suggestion 3 (the smile kept):
{c}
Why: it is the one gesture.
"""


def test_suggestions_come_back_with_what_works_issues_and_up_to_three(made):
    p, ch, t = made
    reply = CRITIQUE.format(a=GOOD[0], b=GOOD[1], c=GOOD[2])
    llm = Fake([reply] * 4)
    res = pw.run(p, ch, _ref(t, ADVERBS), "suggest", "is this working?", llm=llm)
    assert res.said is not None and res.said.works and res.said.issues
    assert 1 <= len(res.versions) <= 3 and len(res.said.suggestions) <= 3
    assert res.request and "is this working?" in llm.prompts[0]
    assert all(isinstance(v.notes, list) for v in res.versions)


# ── No model ──────────────────────────────────────────────────────────

@pytest.mark.parametrize("kind,name", [("rephrase", "Writing & rephrasing"),
                                       ("revise", "Writing & rephrasing")])
def test_with_no_model_rephrase_and_revise_name_the_task(made, kind, name):
    p, ch, t = made
    res = pw.run(p, ch, _ref(t, ADVERBS), kind, "", llm=None)
    assert name in res.refused and not res.versions


def test_with_no_model_suggest_gives_the_rules_reading(made):
    p, ch, t = made
    res = pw.run(p, ch, _ref(t, ADVERBS), "suggest", "", llm=None)
    assert "Critique" in res.refused and res.reading
    assert any(re.search(r"Sentences here average \d+ words", r) for r in res.reading)


def test_split_versions_reads_the_markers():
    raw = "=== VERSION 1 ===\nOne.\n\n**Version 2:**\nTwo.\n\nVERSION 3\nThree."
    assert pw.split_versions(raw) == ["One.", "Two.", "Three."]
