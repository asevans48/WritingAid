"""A.28 (4 Dec): a critique as notes. On A.27's chapter and report; fake models."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import drafting_project as dp  # noqa: E402

from src.ai import revise_notes as rn  # noqa: E402

TITLE = dp.TITLES[4]


def _notes():
    return rn.from_report(dp.critique_report(), TITLE, dp.faulted_chapter())


def test_every_planted_note_is_read_with_its_quote_and_fix():
    notes = _notes()
    text = dp.faulted_chapter()
    for f in dp.PLANTED:
        n = next((n for n in notes if n.quote and n.quote.strip("“”\" ") in f["quote"]), None)
        assert n is not None, f["kind"]
        assert n.found == "exact" and text[n.start:n.end].strip("“”\" ")
        assert f["fix"].split(";")[0][:30] in n.fix + " " + n.problem
        assert n.weight == f["weight"] and n.by == "model"


def test_misquoted_is_near_absent_is_lost_whole_is_whole():
    notes = _notes()
    other = {o["kind"]: o for o in dp.OTHER_NOTES}
    near = next(n for n in notes if n.quote == other["misquoted"]["quote"])
    lost = next(n for n in notes if n.quote == other["not_there"]["quote"])
    whole = next(n for n in notes if n.problem.startswith("The middle drags"))
    assert near.found == "near" and "smell out his secrets" in dp.faulted_chapter()[near.start:near.end]
    assert lost.found == "lost" and lost.start == -1
    assert whole.found == "whole"
    assert "I could not find this passage" in rn.words([lost])


def test_the_lists_and_narrative_are_one_note_each():
    notes = _notes()
    assert len(notes) == 11                   # 8 planted + misquoted + absent + whole
    assert len({n.id for n in notes}) == 11


def test_two_notes_on_one_passage_merge_and_the_major_wins():
    text = dp.faulted_chapter()
    a = rn.locate(rn.Note(problem="Tense slips into the present here.", weight="minor",
                          quote="blows nearly in our faces as we go"), text)
    b = rn.locate(rn.Note(problem="The present tense slips in here.", weight="major",
                          quote="It is the month of June"), text)
    a.end = b.end                                       # both about the same two sentences
    merged = rn.merge([a, b])
    assert len(merged) == 1 and merged[0].weight == "major"


def test_a_readiness_item_becomes_a_note_with_its_offsets():
    from src.ai.readiness import Item
    text = dp.faulted_chapter()
    q = "a lad of fourteen"
    s = text.index(q)
    item = Item(start=s, end=s + len(q), text=q, reason="Age differs from his page.",
                kind="continuity", suggestions=["seventeen"], verdict="problem")
    n = rn.from_readiness([item], text)[0]
    assert (n.start, n.end, n.found) == (s, s + len(q), "exact")
    assert n.source == "readiness" and n.weight == "major" and n.fix == "seventeen"


def test_a_typed_note_is_the_writers():
    n = rn.from_writer('cut "and suddenly a wave of dread washed over me"', dp.faulted_chapter())
    assert n.by == "writer" and n.state == "taken" and n.found == "exact"
    assert "(your note)" in rn.words([n])


def test_after_an_edit_notes_move_and_a_deleted_passage_is_lost():
    text = dp.faulted_chapter()
    notes = _notes()
    tense = next(n for n in notes if "present tense" in n.problem)
    fact = next(n for n in notes if "fourteen" in n.quote)
    was = tense.start
    edited = "A new opening paragraph the writer added.\n\n" + text.replace(
        "though I was but a lad of fourteen myself, ", "")
    out = rn.relocate(notes, edited)
    assert tense.start == was + len("A new opening paragraph the writer added.\n\n")
    assert fact.found == "lost"
    assert out["lost"] == 1 and out["moved"] >= 8


def test_covers_says_how_much_was_read():
    assert rn.covers(None, "mid", 6100) == (2500, 6100)
    assert rn.covers_words(None, "mid", 6100) == "The critique read the first 2,500 words of 6,100."
    assert rn.covers(None, "large", 6100) == (6100, 6100)
    assert rn.covers_words(None, "large", 6100) == ""
    assert rn.covers(None, "small", 6100)[0] == 1200


class Fake:
    def __init__(self, reply):
        self.reply, self.prompts = reply, []

    def generate_text(self, prompt, system_prompt="", **kw):
        self.prompts.append(prompt)
        return self.reply


def _thin_report():
    """A model's report whose prose holds no items the plain reading can use."""
    rep = dp.critique_report([])
    for s in rep.chapters[0].sections:
        s.narrative = "The chapter is lively but the walk drags and the boy talks too long."
        s.major_issues, s.minor_issues, s.suggestions = [], [], []
    return rep


def test_the_model_is_asked_only_when_few_notes_are_found():
    text = dp.faulted_chapter()
    reply = '{"notes": [{"weight": "major", "quote": "though I was but a lad of fourteen myself", ' \
            '"problem": "Age.", "fix": "Seventeen."}]}'
    llm = Fake(reply)
    rn.read_report(dp.critique_report(), TITLE, text, llm=llm)
    assert llm.prompts == []
    notes = rn.read_report(_thin_report(), TITLE, text, llm=llm)
    assert len(llm.prompts) == 1
    m = next(n for n in notes if "fourteen" in n.quote)
    assert m.by == "model" and m.found == "exact"
    assert "(the model's reading)" in rn.words([m])


def test_a_private_term_never_reaches_the_model():
    rep = _thin_report()
    rep.chapters[0].sections[0].narrative += " " + dp.PRIVATE
    llm = Fake('{"notes": []}')
    rn.read_report(rep, TITLE, dp.faulted_chapter() + "\n\n" + dp.PRIVATE, llm=llm,
                   private=[dp.PRIVATE])
    assert llm.prompts and dp.PRIVATE not in llm.prompts[0]


def test_a_report_with_no_narrative_still_gives_its_measured_findings():
    rep = dp.critique_report([])
    rep.has_llm = False
    s = rep.chapters[0].sections[0]
    s.narrative = ""
    s.major_issues = ["Average sentence length is 31 words, above the 14-22 band."]
    notes = rn.from_report(rep, TITLE, dp.faulted_chapter())
    m = next(n for n in notes if "sentence length" in n.problem)
    assert m.by == "app" and m.found == "whole" and m.figure.startswith("31")
    assert "(measured: 31" in rn.words([m])


def test_a_finished_run_is_kept_for_the_chapter(tmp_path):
    p = dp.build(tmp_path, faulted=True)
    rep = dp.critique_report()
    rep.scope_id = None
    try:
        assert rn.keep(p, rep) == 1
        ch = p.manuscript.chapters[4]
        notes, moved = rn.newest(p, ch)
        assert len(notes) == 11 and moved == {"moved": 0, "lost": 0}
        ch.content = ch.content.replace("though I was but a lad of fourteen myself, ", "")
        notes, moved = rn.newest(p, ch)
        assert moved["lost"] == 1
        assert rn.newest(p, p.manuscript.chapters[0]) == ([], {"moved": 0, "lost": 0})
    finally:
        rn.forget(p)
    assert not (tmp_path / "Shaws.revising.json").exists()      # the file is A.29's


def test_the_prompt_is_registered_by_tier():
    from src.ai import prompt_bank
    assert "revise.notes" in prompt_bank.jobs()
    assert prompt_bank.get("revise.notes", "small") != prompt_bank.get("revise.notes", "mid")
    assert prompt_bank.get("revise.notes", "mid") == prompt_bank.get("revise.notes", "large")
