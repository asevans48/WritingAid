"""A.52 (6 Dec): drafting is told what a reader of the genre expects of
the scene, after the writer's voice, in a few words. Fake models only."""

import json
import re
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import genre_draft_cases as cases  # noqa: E402

from src.ai import draft_brief  # noqa: E402
from src.data import genre_cards as gc  # noqa: E402
from src.data import prose_extras as px  # noqa: E402

BEFORE = json.loads((HERE / "fixtures" / "genre_draft_before.json").read_text(encoding="utf-8"))
TITLE = "=== " + draft_brief.TITLES["genre"] + " ==="

@pytest.fixture(autouse=True)
def every_use_on(monkeypatch):
    """These tests prove what each use does when on (A.53 turned some off)."""
    monkeypatch.setattr(gc, "OFF", ())


@pytest.fixture(autouse=True)
def prompts_as_stored(monkeypatch):
    """The stored copies are the requests before X.12, which moved the
    format last and said each thing once (``test_x12_prompts`` proves
    those changes): the genre's part is compared on the requests as they
    were."""
    from src.ai import prompt_mends
    monkeypatch.setattr(prompt_mends, "OLD_WAY", True)



@pytest.fixture(autouse=True)
def none_of_mine(tmp_path, monkeypatch):
    monkeypatch.setattr(gc, "own_folder", lambda: tmp_path / "genre_cards")
    gc._PROBLEMS.clear()


def _project(genre, purposes=()):
    from types import SimpleNamespace as NS
    pp = NS(genre=genre)
    p = NS(prose_profile=pp, project_path="")
    return p


_BEFORE_PART = re.compile(r"(=== HOW THE CHAPTER BEFORE ENDS ===\n)(.*?)(?=\n\n=== |\n\nBEAT \d|\Z)", re.S)


def _cut_before(m):
    """X.3 (finding B3): when the chapter before is cut to its share it now
    keeps how it ends, not how it begins; a cut one is left out on both
    sides (``test_request_budget`` proves the rest of the brief unchanged)."""
    body = m.group(2)
    if body.startswith("…") or body.endswith("…"):
        return m.group(1) + "<cut to its share>"
    return m.group(0)


def _same(d):
    """The voice brief's "Your comparisons come from …" line needs WordNet,
    which a bare process with a scratch HOME (where the fixture was made)
    does not find and pytest does; it has nothing to do with genre, so it
    is left out on both sides."""
    return {k: _BEFORE_PART.sub(_cut_before, "\n".join(
        x for x in v.split("\n") if not x.startswith("Your comparisons")))
            for k, v in d.items()}


def test_no_genre_gives_todays_beat_request_and_brief(tmp_path):
    assert _same(cases.prompts(tmp_path, "")) == _same(BEFORE[""])


def test_with_thriller_only_the_genre_part_is_added(tmp_path):
    now = cases.prompts(tmp_path, "thriller")
    for key, before in _same(BEFORE["thriller"]).items():
        if key.startswith("request"):
            assert TITLE in now[key]
            assert _same({key: now[key].replace(_part_of(now[key]), "")})[key] == before, key


def _part_of(request):
    i = request.index(TITLE)
    j = request.index("THE OUTLINE:", i)
    return request[i:j]


def test_the_part_follows_the_voice_and_holds_the_promise_and_one_register_line(tmp_path):
    from test_draft_engine import Writer, _engine, _ready
    p, ch, store, s = _ready(tmp_path)
    p.prose_profile.genre = "thriller"
    eng = _engine(p, ch, store, s, Writer(), tier="large")
    eng.beats[0]["description"] = "She hides in the cellar, waiting, watching the stairs."
    req = eng.request([0])
    part = _part_of(req)
    assert req.index(TITLE) < req.index("THE OUTLINE:")
    voice_end = req.index(TITLE)
    assert req[:voice_end].strip()                           # the voice brief comes first
    card = gc.load("thriller")
    assert card.promise in part
    regs = [r.line for r in card.register if r.line in part]
    assert regs == ["A scene of waiting usually lets the reader see the danger the character "
                    "cannot."]
    body = part.replace(TITLE, "").strip()
    assert len(body.split()) <= 60 and body.endswith(gc.DRAFT_END)


def test_a_small_tier_is_40_words_or_fewer():
    for genre in ("thriller", "gothic romance", "mystery", "literary"):
        for beat in ("", "She hides in the cellar, waiting", "They meet at the door"):
            text = gc.for_task(_project(genre), "draft", "small", beat=beat)
            assert text and len(text.split()) <= 40, (genre, beat, text)
            assert len(gc.for_task(_project(genre), "draft", "large", beat=beat).split()) <= 60


def test_a_beat_matching_no_register_line_gets_the_promise_alone():
    text = gc.for_task(_project("thriller"), "draft", "large", beat="Breakfast in silence.")
    card = gc.load("thriller")
    assert card.promise in text
    assert not any(r.line in text for r in card.register)


def test_no_happy_ending_on_purpose_is_in_the_prompt(tmp_path):
    from test_draft_engine import Writer, _engine, _ready
    p, ch, store, s = _ready(tmp_path)
    p.prose_profile.genre = "romance"
    px.set_purposes(p.prose_profile, ["no happy ending"])
    req = _engine(p, ch, store, s, Writer(), tier="small").request([0])
    assert "On purpose: no happy ending." in _part_of(req)


def test_the_genre_part_is_cut_first_and_the_voice_never_for_it(tmp_path):
    from test_draft_engine import _ready
    p, ch, store, s = _ready(tmp_path)
    p.prose_profile.genre = "thriller"
    p.prose_profile.voice = "Close third, clipped."
    b = draft_brief.brief_for(p, ch)
    assert b.parts.get("genre") and b.parts.get("voice")
    roomy = b.as_prompt(10 ** 6)
    assert roomy.index("THE WRITER'S VOICE") < roomy.index(TITLE)
    tight = b.as_prompt(len(roomy) - 50)
    assert TITLE not in tight and "THE WRITER'S VOICE" in tight
    assert b.as_prompt(len(roomy) - 50, only=("voice",)) == \
        b.as_prompt(10 ** 6, only=("voice",))


def test_rephrasing_and_revising_are_not_given_it():
    from src.ai import draft_prompts, house_rules, passage_work, revise_prompts
    p = _project("thriller")
    assert "GENRE" not in passage_work.system("large", p) if hasattr(passage_work, "system") \
        else True
    for job in ("draft.revise", "draft.join"):
        assert "GENRE" not in draft_prompts.system(job, "large", p, task="revise")
    for task in ("rephrase", "revise", "passage"):
        assert "GENRE" not in house_rules.block(task, "large", p)


def test_write_mode_gets_the_short_part_and_the_chat_the_outline():
    from src.ai import house_rules
    p = _project("thriller")
    w = house_rules.block("writer", "large", p)
    assert TITLE in w and gc.DRAFT_END in w and "Often:" not in w
    assert house_rules.block("writer", "large", _project("")).count("GENRE") == 0


def test_no_check_is_added():
    src = (HERE.parent / "src" / "ai" / "draft_checks.py").read_text(encoding="utf-8")
    assert "genre_cards" not in src
