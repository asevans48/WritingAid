"""A.41 (5 Dec): the passage the writer means. No model, no Qt."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import drafting_project as dp  # noqa: E402

from src.ai import passage_ref as pr  # noqa: E402


@pytest.fixture(scope="module")
def made(tmp_path_factory):
    p = dp.build(tmp_path_factory.mktemp("ref"), faulted=True)
    ch = p.manuscript.chapters[4]
    return p, ch, ch.content


def _at(text, words):
    return text.index(words)


def test_a_selection_is_the_passage_widened_to_whole_sentences(made):
    p, ch, t = made
    a = _at(t, "pity for any one")
    ref = pr.resolve("rephrase it", t, selection=(a, a + 30), project=p)
    assert ref.how == "selection" and ref.sure and ref.label == "your selection"
    assert ref.text.startswith("I have never felt such pity") and ref.widened
    assert "widened to whole sentences" in pr.reply_line(ref)


def test_a_two_word_selection_gives_way_to_a_quote(made):
    p, ch, t = made
    a = _at(t, "Uncle Ebenezer")
    ref = pr.resolve("rephrase “I have never felt such pity for any one”", t,
                     selection=(a, a + 14), project=p)
    assert ref.how == "quote" and ref.text.startswith("I have never felt such pity")


def test_a_quote_once_twice_and_not_there(made):
    p, ch, t = made
    once = pr.resolve('tighten "a bitter wintry wind out of the north-west"', t)
    assert once.how == "quote" and once.sure and once.text.startswith("Much rain fell")
    doubled = t + "\n\nThen a bitter\nwintry wind out of the north-west came again."
    twice = pr.resolve('tighten "a bitter wintry wind out of the north-west"', doubled)
    assert twice.how == "quote" and not twice.sure and len(twice.choices) == 2
    assert "2 places" in twice.why
    gone = pr.resolve("fix “the dragon flew over the castle”", t)
    assert gone.how == "none" and "not in the text" in gone.why


def test_curly_quotes_spacing_and_case_are_forgiven(made):
    p, ch, t = made
    ref = pr.resolve("rephrase ‘what   CHEER, mate?” says he’", t)
    assert ref.how == "quote" and "What cheer, mate?" in ref.text


@pytest.mark.parametrize("where", ["Much rain fell", "Uncle Ebenezer trudged",
                                   "“Well, well,” he said, “we’ll have"])
def test_this_paragraph_is_the_paragraph_at_the_cursor(made, where):
    p, ch, t = made
    at = _at(t, where) + 5
    ref = pr.resolve("make this paragraph tighter", t, cursor=at)
    assert ref.how == "place" and ref.sure and ref.start <= at <= ref.end
    assert ref.text.startswith(where[:10])


def test_the_named_places(made):
    p, ch, t = made
    cur = _at(t, "Uncle Ebenezer trudged")
    cases = {"tighten paragraph 3": "I sat there nursing",
             "the third paragraph is slow": "I sat there nursing",
             "fix the first paragraph": "Much rain fell",
             "make the last paragraph angrier": "“Well, well,” he said, “we’ll",
             "rework the ending": "“Well, well,” he said, “we’ll",
             "look at the opening": "Much rain fell"}
    for message, start in cases.items():
        ref = pr.resolve(message, t, cursor=cur, project=p)
        assert ref.how == "place" and ref.text.startswith(start), message
    opening = pr.resolve("look at the opening", t, project=p)
    assert opening.label == "the opening" and 250 <= opening.words <= 400


def test_paragraph_99_says_how_many_there_are(made):
    p, ch, t = made
    ref = pr.resolve("revise paragraph 99", t)
    assert ref.how == "none" and "only 44 paragraphs" in ref.why


def test_scenes_by_number_and_at_the_cursor():
    text = ("Mara walked the pier. The boats were in.\n\nShe counted them twice.\n\n***\n\n"
            "Tobin waited at the inn. He drank alone.\n\nThe fire was low.")
    two = pr.resolve("speed up scene 2", text)
    assert two.how == "place" and two.text.startswith("Tobin waited") and two.label == "scene 2"
    here = pr.resolve("make this scene sadder", text, cursor=text.index("counted"))
    assert here.text.startswith("Mara walked") and here.text.endswith("twice.")
    last = pr.resolve("the last scene drags", text)
    assert last.text.startswith("Tobin")


def test_the_dialogue_here(made):
    p, ch, t = made
    ref = pr.resolve("make the dialogue here sharper", t, cursor=_at(t, "What cheer, mate"))
    assert ref.how == "place" and ref.label == "the dialogue here"
    assert "What cheer, mate" in ref.text
    away = pr.resolve("make the dialogue here sharper", t, cursor=_at(t, "Much rain fell"))
    assert away.how == "none"


def test_a_beat_by_its_title_gives_where_it_is(made):
    from src.models.project import StoryEvent
    p, ch, t = made
    ch.planning.events = [StoryEvent(id="b1", text="Beat 3: The tattoos — rising",
                                     description="Ransome bares his breast to show his "
                                                 "tattoo marks in the wind.")]
    try:
        ref = pr.resolve("tighten the beat The tattoos", t, project=p, chapter=ch)
        assert ref.how == "beat" and "tattoo marks" in ref.text
        ref2 = pr.resolve("the tattoos beat is too long", t, project=p, chapter=ch)
        assert ref2.how == "beat" and "tattoo marks" in ref2.text
    finally:
        ch.planning.events = []


def test_three_descriptions_sure_sure_and_asked(made):
    p, ch, t = made
    two_people = pr.resolve("where Ransome shows me his tattoo marks", t, project=p)
    assert two_people.how == "described" and two_people.sure
    assert "tattoo marks" in two_people.text
    a_thing = pr.resolve("the scene with the cutlass and the rusty old coat", t, project=p)
    assert a_thing.sure and "rusty cutlass" in a_thing.text
    vague = pr.resolve("the part where my uncle gives me the letter from Hoseason", t, project=p)
    assert not vague.sure and 2 <= len(vague.choices) <= 3
    assert vague.why and all(c.text for c in vague.choices)


def test_a_description_that_matches_nothing_is_none_never_the_chapter(made):
    p, ch, t = made
    ref = pr.resolve("where the dragon burns the castle", t, project=p)
    assert ref.how == "none" and ref.text == ""


def test_with_nothing_named_the_passage_in_hand_comes_back(made):
    p, ch, t = made
    hand = pr.at(t, _at(t, "Uncle Ebenezer"), _at(t, "Uncle Ebenezer") + 200)
    ref = pr.resolve("shorter, please", t, in_hand=hand)
    assert ref.how == "in_hand" and ref.start == hand.start


def test_rephrase_this_with_nothing_in_hand_is_the_paragraph_at_the_cursor(made):
    p, ch, t = made
    ref = pr.resolve("rephrase this", t, cursor=_at(t, "I asked him of the brig"))
    assert ref.how == "place" and ref.text.startswith("I asked him of the brig")


def test_a_long_scene_is_offered_not_taken(made):
    p, ch, t = made
    ref = pr.resolve("make this scene faster", t, cursor=10)
    assert not ref.sure and "more than the 900" in ref.why
    first = ref.choices[0]
    assert first.words <= pr.MOST_WORDS and first.text.startswith("Much rain fell")
    assert t[first.end - 1] in ".”!?’"                     # ends at a paragraph


def test_the_label_follows_the_kind():
    from src.models import project_kind as pk
    from src.models.project import WriterProject
    proj = WriterProject(name="pod")
    pk.set_kind(proj, "podcast")
    text = "One line here, said well.\n\nAnother line there, said badly."
    ref = pr.resolve("tighten paragraph 2", text, project=proj)
    assert ref.label == "paragraph 2"
    line = pr.reply_line(ref, pk.word(proj, "chapter", capital=True) + " 1")
    assert "chapter" not in line.lower() or pk.word(proj, "chapter") == "chapter"


@pytest.mark.parametrize("message,about", [
    ("what happens in chapter 3?", False), ("write the next chapter", False),
    ("revise chapter 7 from the critique", False), ("rephrase this", True),
    ("tighten paragraph 3", True), ("where Mara meets Tobin", True),
    ("fix “the tide went out at six and Mara rowed”", True), ("hello", False)])
def test_about_a_piece(message, about):
    assert pr.about_a_piece(message) is about


def test_with_a_selection_any_kind_of_work_is_about_it():
    assert pr.about_a_piece("tighten", selection=True)
    assert not pr.about_a_piece("tighten", selection=False)


def test_a_weak_description_gives_way_to_the_selection(made):
    p, ch, t = made
    a = _at(t, "pity for any one")
    ref = pr.resolve("rephrase this so it is clear when she leaves", t, selection=(a, a + 30))
    assert ref.how == "selection"
