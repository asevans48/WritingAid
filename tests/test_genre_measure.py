"""A.53 (6 Dec): the genre measurement's own checks. No model."""

import json
import re
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "scripts"))

import genre_project as gp  # noqa: E402

from src.data import genre_cards as gc  # noqa: E402


@pytest.fixture(autouse=True)
def none_of_mine(tmp_path, monkeypatch):
    monkeypatch.setattr(gc, "own_folder", lambda: tmp_path / "genre_cards")
    gc._PROBLEMS.clear()


def test_each_planted_paragraph_is_in_its_chapter_once_and_holds_its_words():
    for key in gp.keys():
        d = gp.PLANTED[key]
        text = gp.text(key)
        for what in ("fault", "break"):
            para = d["paras"][d[what]["para"]]
            assert text.count(para) == 1, (key, what)
            conv = d[what]["convention"]
            assert any(c.convention(conv) for c in gc.cards_for(gp.build(key))), (key, conv)
        assert re.search(d["fault"]["words"], "The answer rests on a clue never shown.",
                         re.I) or key != "mystery"


def test_the_breaks_are_read_as_their_conventions():
    for key in gp.keys():
        p = gp.build(key)
        d = gp.PLANTED[key]
        stand = gc.standing(gc.cards_for(p), [d["break"]["line"]])
        assert any(cid == d["break"]["convention"] for _l, hits in stand.matched
                   for _k, cid in hits), key


def test_the_fake_run_writes_every_figure_with_and_without(tmp_path):
    import measure_genre as mg
    out = tmp_path / "genre.json"
    assert mg.main(["--fake", "--out", str(out)]) == 0
    data = json.loads(out.read_text(encoding="utf-8"))
    assert set(data["uses"]) == set(mg.USES)
    for use, figs in data["uses"].items():
        assert set(figs) == {"with", "without"}
        for how in ("with", "without"):
            assert figs[how]["table"], (use, how)
    assert set(data["uses"]["critique"]["with"]["table"]) >= {
        "fault_named", "break_left_alone", "lands_answered", "rules"}
    assert set(data["uses"]["outline"]["with"]["table"]) >= {"alike", "usual_shape",
                                                             "departures"}
    assert set(data["uses"]["draft"]["with"]["table"]) >= {"distance", "rescue_mentions"}
    assert data["uses"]["critique"]["with"]["rows"]["mystery"]["prompt_has_card"]
    assert not data["uses"]["critique"]["without"]["rows"]["mystery"]["prompt_has_card"]


def test_a_use_turned_off_gives_the_prompts_of_no_genre(monkeypatch):
    from src.ai import draft_prompts
    from src.ai import genre_prompt
    with_genre, no_genre = gp.build("romance"), gp.build("romance")
    no_genre.prose_profile.genre = ""
    monkeypatch.setattr(gc, "OFF", ("critique", "outline", "draft"))
    for job, task in (("draft.outline", "outline"), ("draft.ideas", "ideas")):
        assert draft_prompts.system(job, "large", with_genre, task=task) == \
            draft_prompts.system(job, "large", no_genre, task=task)
    assert genre_prompt.join("X", with_genre) == "X"
    assert gc.for_task(with_genre, "draft", "large", beat="They meet") == ""


def test_the_run_leaves_the_settings_and_the_project_as_they_were(tmp_path, monkeypatch):
    import measure_genre as mg

    class Quiet(mg.Fake):
        pass
    p = gp.build("gothic")
    before = p.model_dump_json()
    off = gc.OFF
    mg.measure(Quiet(), "mid", ["critique"], tmp_path)
    assert gc.OFF == off
    assert p.model_dump_json() == before
    assert not (tmp_path / "genre_cards").exists()
