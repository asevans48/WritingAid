"""9 Dec: the chat's "I left out …" line reads as proper sentences:
repeated reasons are counted once, verbs agree with the number, and a
reason that is a whole sentence is framed as one."""
from src.ui.left_out_words import left_out_line, lead_line


def test_nothing_left_out_says_nothing():
    assert left_out_line([]) == ""


def test_one_reason_once():
    assert left_out_line(["it was the passage unchanged"]) == \
        "I left out one version: it was the passage unchanged."


def test_the_same_reason_twice_is_said_once_with_both():
    assert left_out_line(["it was the passage unchanged"] * 2) == \
        "I left out two versions: both were the passage unchanged."


def test_the_same_reason_three_times_says_all_three_and_the_plural_verb():
    r = "retells “I put in a work order.”, which comes before the passage"
    assert left_out_line([r] * 3) == ("I left out three versions: all three retell "
                                       "“I put in a work order.”, which comes before the passage.")


def test_mixed_reasons_are_counted_and_joined():
    line = left_out_line(["it was the passage unchanged", "switches to past tense",
                          "it was the passage unchanged"])
    assert line == ("I left out three versions: two were the passage unchanged, "
                    "and one switches to past tense.")


def test_plural_verbs():
    line = left_out_line(["it only re-wrapped the lines"] * 2 + ["introduces “x”, which isn't "
                                                              "in the passage or your notes"] * 2)
    assert "two only re-wrapped the lines" in line
    assert "two introduce “x”" in line
    assert left_out_line(["is much shorter (4 words vs 40)"] * 2).endswith(
        "both are much shorter (4 words vs 40).")
    assert "both reverse the order" in left_out_line(
        ["reverses the order of events: “a” now happens before “b”"] * 2)
    assert "both switch the narration" in left_out_line(
        ["switches the narration to first person"] * 2)


def test_a_whole_sentence_reason_is_framed():
    line = left_out_line(["“Mara” is still named after the passage, but the passage "
                          "no longer names her."])
    assert line == ("I left out one version: it failed a check (“Mara” is still named "
                    "after the passage, but the passage no longer names her).")
    two = left_out_line(["the model said it could not: too short"] * 2)
    assert two == "I left out two versions: for both, the model said it could not: too short."


def test_no_doubled_full_stop():
    assert not left_out_line(["it was the same as another version."]).endswith("..")
    assert left_out_line(["adds “x”…"]).endswith("…")


def test_more_than_three_kinds_are_summed_up():
    line = left_out_line(["switches to past tense", "is empty", "it was the passage unchanged",
                          "repeats text from before or after the passage",
                          "leans on stock phrasing (a, b)"])
    assert line.startswith("I left out five versions: ")
    assert line.endswith("and two for other reasons.")
    assert line.count("one ") == 3


def test_the_lead_is_a_sentence():
    assert lead_line(1, "revise", "your selection") == \
        "Here is one revision of your selection, written by the model. Nothing changes until you choose."
    assert lead_line(3, "rephrase", "paragraph 2") == \
        "Here are three ways to say paragraph 2, written by the model. Nothing changes until you choose."
    assert lead_line(12, "revise", "it").startswith("Here are 12 revisions of it")
