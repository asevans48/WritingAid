"""S.7: the Rephrase window answers on a 4,096-token model.

Its prompt comes in parts (``src/ai/rephrase_prompt.py``); what matters
least is given up first and named, the passage, what was asked for, the
rules and the format never. Invented text and a recording model only."""

from __future__ import annotations

import pytest

from src.ai import context_budget as cb
from src.ai import rephrase_fit, rephrase_prompt
from src.ai.rephrasing_agent import RephraseStyle, RephraseTone, RephrasingAgent
from tests.fits.recorder import Recorder

PASSAGE = ("Mara set the lantern on the lowest step and read the ledger again. \"Not yet,\" she "
           "said. Behind her the town went dark, window by window, and the bell kept on. ") * 6
PROFILE = ("Name: Mara Penhallow\nPersonality: stoic, wary, proud\nMotivations: the truth about "
           "the wreck\n" + "She learned early to say little and watch the water. " * 40)
OTHER = "Name: Odile Rooke\nPersonality: anxious, kind\n" + "She counts things twice. " * 60
WORLD = "Greywater is a drowned harbour town. The Oar Guild keeps the ford. " * 60
STYLES = list(RephraseStyle)[:4]
SAYS = ("The text as I have it, in the words asked for, and Mara set the lantern down and read "
        "the ledger again. \"Not yet,\" she said.")


def answer(prompt, system, n):
    if "THIS REPLY: write only OPTION" in prompt:
        i = int(prompt.rsplit("write only OPTION ", 1)[1].split()[0])
        return f"OPTION {i} (x):\n{SAYS} Version {i}.\nEXPLANATION: plainer."
    return "\n\n".join(f"OPTION {i} (x):\n{SAYS} Version {i}.\nEXPLANATION: plainer."
                       for i in range(1, 5))


def rec(context=4096, out=2048, tier="small"):
    return Recorder(context, out, tier, reply=answer)


def rich(llm, **more):
    agent = RephrasingAgent(llm_client=llm)
    scene = rephrase_fit.scene_and_found("Mara waits at the harbour steps.",
                                         "Thesaurus synonyms: dark: dim, black", WORLD)
    kw = dict(styles=STYLES, num_options=4, tones=[RephraseTone.DARK], pov="third person",
              character_context=PROFILE, pov_character_context=OTHER, scene_description=scene,
              surrounding_before="The tide came in early. " * 30,
              surrounding_after="She climbed back up. " * 30,
              examples_note="Earlier you picked: short lines, no adverbs. " * 20)
    kw.update(more)
    return agent.rephrase(PASSAGE, **kw)


REVISE = {"instructions": ["shorter", "keep the bell"], "current_draft": PASSAGE[:400],
          "previous_options": [f"Version shown number {i}. " * 12 for i in range(6)],
          "new_context": "The bell at Greywater rings for the drowned. " * 40}


@pytest.mark.parametrize("more", [{}, {"refinement": REVISE}], ids=["first", "revision"])
@pytest.mark.parametrize("out", [512, 2048])
def test_it_answers_on_4096_and_says_what_was_left_out(more, out):
    llm = rec(out=out)
    got = rich(llm, **more)
    assert not llm.refused and llm.sent
    assert got.options and SAYS.split(",")[0] in got.options[0].text       # still read
    assert got.left_out.startswith("Left out to fit the model: the thesaurus (left out)")
    for s in llm.sent:
        assert cb.count_messages(llm, s.prompt, s.system, None) + s.max_tokens <= 4096 - 409
        assert PASSAGE in s.prompt                                         # the words asked about
        assert "VOICE RULES" in s.prompt or "voice rules" in s.prompt.lower()
        assert "DIALOG TAG RULES" in s.prompt and "third person" in s.prompt
        assert "EMOTIONAL TONE" in s.prompt
        assert "EXPLANATION: [brief explanation]" in s.prompt              # the format
        assert s.system.startswith("You are a skilled editor")
        if more:
            assert "AUTHOR FEEDBACK" in s.prompt and "shorter" in s.prompt
            assert "keep the bell" in s.prompt


def test_the_least_important_goes_first():
    llm = rec(context=7500, out=2048)
    got = rich(llm)
    p = llm.sent[0].prompt
    assert "Thesaurus synonyms" not in p
    assert "Mara waits at the harbour steps." in p and "[BEFORE]" in p
    assert PROFILE.strip() in p                                            # more than the world
    assert "shortened" in got.left_out or "left out" in got.left_out


@pytest.mark.parametrize("more", [{}, {"refinement": REVISE}], ids=["first", "revision"])
def test_with_room_nothing_is_left_out(more):
    llm = rec(context=32768, tier="mid")
    got = rich(llm, **more)
    assert got.left_out == ""
    p = llm.sent[0].prompt
    for whole in (WORLD.strip(), PROFILE.strip(), "Thesaurus synonyms", "[BEFORE]", "[AFTER]"):
        assert whole in p


def test_an_unknown_context_is_sent_whole(monkeypatch):
    """The guard never refuses on a guess, and nothing is given up on one."""
    llm = rec()
    monkeypatch.setattr(cb, "context_of", lambda _l: (4096, "a guess", False))
    assert rich(llm).left_out == ""


def test_the_retrys_words_are_kept():
    p = rephrase_prompt.first(text="One line.", count=1, notes="\nContext: " + "far off. " * 300,
                              variations="1. plain", shape="OPTION 1", loose=[
                                  ("the context given", "far off. " * 300, "start")])
    more = p + "\nSOME EARLIER VERSIONS WERE REJECTED.\n"
    assert isinstance(more, rephrase_prompt.Prompt) and more.loose == p.loose
    got, left = rephrase_prompt.fitted(None, more, 120)
    assert "SOME EARLIER VERSIONS WERE REJECTED." in got and "One line." in got
    assert left and "OPTION 1" in got


def test_a_heading_with_nothing_under_it_goes_too():
    text = ("A\n\nALREADY SHOWN TO THE AUTHOR — do not reproduce or lightly reword these:\n"
            "  - \"one\"\n\nB")
    assert "ALREADY SHOWN" not in rephrase_prompt._without(text, '  - "one"', "")


def test_the_window_shows_what_was_left_out():
    from pathlib import Path
    text = Path("src/ui/rephrase_dialog.py").read_text(encoding="utf-8")
    assert "self.scene_status_label.setText(result.left_out)" in text
