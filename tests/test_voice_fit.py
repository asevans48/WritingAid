"""X.13b: the voice measure with no model (``src/ai/voice_fit.py``), on the
invented cast of ``tests/voices/cast.py``. No model."""

import math

import pytest

from src.ai import dialogue_craft as dc
from src.ai import voice_fit as vf
from tests.voices import cast as C


def _lines():
    return {p.name: p.all_lines() for p in C.CAST}


def test_eight_measures_in_order():
    assert vf.MEASURES == ("words_per_line", "contractions_per_100", "question_pct",
                           "exclaim_pct", "formal_per_100", "profanity_per_100",
                           "words_per_line_spread", "rare_words_pct")
    v = vf.vector(C.by_name("Corvin Ashe").all_lines())
    assert len(v) == 8
    assert v[2] > 50                       # Corvin speaks in questions
    assert vf.vector("") is None


def test_rarity_reads_the_frequency_table():
    plain = vf.rarity(vf.units(["I went to the shop and got some bread."]))
    rare = vf.rarity(vf.units(["The iridescent gossamer was resplendent and effulgent."]))
    assert rare > plain


def test_feature_distance_lifted_out_unchanged():
    """``line_fit``'s nested distance is now ``feature_distance``: the same
    notes as the old form gives."""
    profiles = dc.speech_profiles(None, texts=[C.chapter_text(n) for n in range(1, 7)])
    assert profiles == {}                  # no characters, no profiles
    from src.models.project import Character

    class P:
        characters = [Character(id=str(i), name=p.name, character_type="major")
                      for i, p in enumerate(C.CAST)]
    profiles = dc.speech_profiles(P(), texts=[C.chapter_text(n) for n in range(1, 7)])

    def old(line, speaker):
        mine = profiles.get(speaker)
        if mine is None or not mine.measured or len(dc._words(line)) < 4:
            return ""
        probe = dc._measure(speaker, [line]).features()

        def distance(p):
            return sum((a - b) ** 2 for a, b in zip(probe, p.features())) ** 0.5
        others = [p for n, p in profiles.items() if n != speaker and p.measured]
        nearest = min(others, key=distance)
        if distance(nearest) + 0.15 < distance(mine):
            return f"{speaker}'s line “{dc._short(line, 50)}” sounds more like {nearest.name}"
        return ""

    tries = [(l, p.name) for p in C.CAST for l in p.all_lines()[:6]]
    tries += [(l, "Brann Kell") for l in C.by_name("Ottoline Vasey").all_lines()[:6]]
    for line, who in tries:
        assert dc.line_fit(line, who, profiles) == old(line, who)
    assert dc.feature_distance((0, 0), (3, 4)) == 5.0
    assert dc.feature_distance((0, 0), (3, 4), (3, 4)) == pytest.approx(math.sqrt(2))


def test_held_out_lines_nearest_their_own_four_in_five():
    rep = vf.check(_lines())
    assert rep.groups == 36
    assert rep.meets and rep.share >= 0.8
    for name, (right, total) in rep.by_name.items():
        assert right / total >= 0.8, name
    assert rep.alike == []


def test_too_alike_is_reported():
    """Two characters with the same lines cannot be told apart: the pair is
    reported and can be left out of scoring."""
    lines = _lines()
    lines["Twin"] = list(lines["Brann Kell"])
    rep = vf.check(lines)
    assert any({"Twin", "Brann Kell"} == {a, b} for a, b in rep.alike)
    assert "Twin" in vf.too_alike(rep, "Brann Kell")
    cast = vf.cast_of(lines)
    fit = vf.spoken(" ".join(lines["Brann Kell"][:5]), "Brann Kell", cast, ignore=["Twin"])
    assert fit.nearest


def test_spoken_fit():
    cast = vf.cast_of(_lines())
    pip = vf.spoken("Blimey! I'm off to the fair, mate, and I ain't paying for nothing! Hell, "
                    "you're buying the bloody cider! Come on, we'll miss the races!",
                    "Pip Larkin", cast)
    assert pip.nearest and pip.margin > 0 and pip.nearest_name == "Pip Larkin"
    wrong = vf.spoken("Blimey! I'm off to the fair, mate, and I ain't paying for nothing!",
                      "Edmund Hesketh", cast)
    assert not wrong.nearest and wrong.margin < 0 and wrong.nearest_name != "Edmund Hesketh"


def test_short_answers_are_not_sure():
    cast = vf.cast_of(_lines())
    short = vf.spoken("Burn it. Tell no one.", "Brann Kell", cast)
    assert short.words < 40 and not short.sure
    long = vf.spoken(" ".join(C.by_name("Brann Kell").all_lines()[:14]), "Brann Kell", cast)
    assert long.words >= 40 and long.sure
    s = vf.summary([short, long])
    assert s["answers"] == 2 and s["sure"] == 1 and s["nearest"] == 1.0


def test_copied_catches_a_repeated_example():
    ex = ["Rope cut clean. A knife did that.", "Watch the gate. Count the carts."]
    assert vf.copied("Rope cut clean. A knife did that. Nothing else.", ex) > 0.6
    assert vf.copied("Somebody cut the rope with a blade, I think.", ex) == 0.0
    assert vf.copied("Watch the gate.", ex) == 0.0          # under five words in a row
    cast = vf.cast_of(_lines())
    fit = vf.spoken("Rope cut clean. A knife did that.", "Brann Kell", cast, examples=ex)
    assert fit.copied == 1.0


def test_in_band_gives_nothing_for_a_copy_or_a_parody():
    for p in C.CAST:
        lines = _lines()
        held, rest = p.all_lines()[-5:], p.all_lines()[:-5]
        lines[p.name] = rest
        cast = vf.cast_of(lines)
        spread = vf.own_spread(p.name, cast)
        assert spread > 0
        honest = vf.in_band(vf.spoken(" ".join(held), p.name, cast), spread)
        copy = vf.in_band(vf.spoken(" ".join(rest[:5]), p.name, cast), spread)
        louder = " ".join((l.rstrip(".?!") + "!") * 2 for l in held)
        parody = vf.in_band(vf.spoken(louder, p.name, cast), spread)
        assert honest == 1.0, p.name
        assert copy <= honest and parody <= honest, p.name
    assert vf.in_band(vf.Fit(), 1.0) == 0.0                 # not measured: nothing


def test_written_needs_four_hundred_words():
    w = C.WRITERS[1]
    short = vf.written("He sat. He waited. Nothing came.", w.text)
    assert not short.sure and short.distance != short.distance
    own = vf.written(w.chapters[0], w.text)
    assert own.sure and own.distance < 1.2
    other = vf.written(C.WRITERS[0].chapters[1], w.text)
    assert other.sure and other.distance > own.distance


def test_written_joined_reaches_the_floor():
    w = C.WRITERS[2]
    paras = w.chapters[0].split("\n\n")
    fits = vf.written_joined(paras, w.text)
    assert fits and all(f.sure for f in fits)
    assert len(fits) == 1 or all(f.words >= 400 for f in fits)
    assert vf.written_joined(["Too short."], w.text)[0].sure is False
