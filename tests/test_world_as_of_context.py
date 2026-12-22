"""PC.13: the world as of the part, for a model (src/ai/world_as_of_context.py,
the hook in src/ai/retrieval/gather.py).

The invented project is the measurement's own (*The Wend*,
scripts/measure_world_as_of.py): no model runs here.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from src.ai import world_as_of_context as wac  # noqa: E402


def _wend(folder: Path, records: bool = True):
    import measure_world_as_of as m
    p = m.build(folder)
    if not records:
        from src.data import change_store
        Path(change_store.path(p)).unlink()
    return p


def _found(p, task: str, query: str, chapter: int) -> str:
    from src.ai import retrieval
    from src.ai.retrieval import index
    cid = f"c{chapter}"
    rag = index.for_project(p)
    q = retrieval.build(task, message=query, project=p, rag=rag)
    upto = None if task == "chat" else cid
    return retrieval.find(p, task, q, 1200, None, retrieval.Have.of(chapter_ids=[cid]), None,
                          upto, rag=rag).text()


ASKS = [("chat", "Is the Wend Bridge standing? What of Corvel Mill?", 5),
        ("beat", "Ilse takes the grain cart from Harrowby to Corvel Mill.", 5),
        ("critique", "Ilse drove the cart across the Wend Bridge to Corvel Mill.", 7)]


@pytest.mark.parametrize("task,query,chapter", ASKS)
def test_with_no_record_every_request_is_as_before(tmp_path, monkeypatch, task, query, chapter):
    """No changes file: the request is byte for byte what it was with the
    lines off (rule 11)."""
    p = _wend(tmp_path, records=False)
    monkeypatch.setitem(wac.ON, task, False)
    before = _found(p, task, query, chapter)
    monkeypatch.setitem(wac.ON, task, True)
    assert wac.lines_for(p, task, f"c{chapter}") == {}
    assert _found(p, task, query, chapter) == before


@pytest.mark.parametrize("task,query,chapter", ASKS)
def test_a_task_off_or_no_part_sends_as_before(tmp_path, monkeypatch, task, query, chapter):
    p = _wend(tmp_path)
    monkeypatch.setitem(wac.ON, task, False)
    assert wac.lines_for(p, task, f"c{chapter}") == {}
    monkeypatch.setitem(wac.ON, task, True)
    assert wac.lines_for(p, task, None) == {}
    assert wac.part_of(None, ["c1", "c2"]) is None
    assert wac.part_of(None, ["c3"]) == "c3" and wac.part_of("c4", ["c3"]) == "c4"


def test_the_element_is_sent_as_of_the_right_point(tmp_path, monkeypatch):
    p = _wend(tmp_path)
    monkeypatch.setitem(wac.ON, "chat", True)
    # Chapter 3: after the flood (chapter 2), before the fire (chapter 4).
    at3 = wac.lines_for(p, "chat", "c3")
    assert any("As of The flood" in line for line in at3[("place", "bridge")])
    assert ("place", "mill") not in at3 and ("faction", "toll") not in at3
    # Chapter 7: after all three.
    at7 = wac.lines_for(p, "chat", "c7")
    assert any("burned shell" in line for line in at7[("place", "mill")])
    assert any("Mara Quell" in line for line in at7[("faction", "toll")])
    # Chapter 1: before any of them, nothing is added.
    assert wac.lines_for(p, "chat", "c1") == {}
    text = _found(p, "chat", "What state is Corvel Mill in? Is the Wend Bridge standing?", 5)
    assert "As of The fire" in text and "As of The flood" in text
    assert "Mara Quell" not in text          # the vote is in chapter 6


def test_a_private_value_in_a_note_is_never_sent(tmp_path, monkeypatch):
    """The search takes the project's private values out of the whole item,
    the as-of lines with it."""
    from src.ai import privacy
    p = _wend(tmp_path)
    monkeypatch.setitem(wac.ON, "chat", True)
    monkeypatch.setattr(privacy, "terms", lambda project: ["ferry at Low Stair"])
    text = _found(p, "chat", "How does a cart cross the Wend Bridge now?", 5)
    assert "As of The flood" in text
    assert "ferry at low stair" not in text.lower() and privacy.MARK in text


def test_the_lines_keep_to_the_items_room():
    lines = ["As of A: " + "x" * 300, "As of B: short"]
    kept = wac.within(lines, 100)
    assert kept == ["As of B: short"]
    assert len(wac.extend("", wac.within(["y" * 500], 100))) <= 101
    assert wac.extend("base", None) == "base"


def test_reading_the_lines_writes_nothing(tmp_path, monkeypatch):
    from src.data import change_store
    p = _wend(tmp_path)
    side = Path(change_store.path(p))
    before = side.read_bytes()
    project_file = Path(p.project_path).read_bytes()
    monkeypatch.setitem(wac.ON, "beat", True)
    _found(p, "beat", "Ilse takes the grain cart to Corvel Mill.", 7)
    assert side.read_bytes() == before
    assert Path(p.project_path).read_bytes() == project_file


# ── S.20 (PC.13 (a)): the world check told the world as of the part ─────

CHECKED = ("Ilse drove the cart across the Wend Bridge to Corvel Mill, where the wheel turned. "
           "At the gate The Tollmen waved her through.")


def _both_off(monkeypatch):
    from src.ai import prompt_mends
    monkeypatch.setattr(prompt_mends, "OFF", set(prompt_mends.OFF) | {"world_check_as_of"})
    monkeypatch.setitem(wac.ON, "world_check", False)


@pytest.fixture
def both(monkeypatch):
    """``world_check_as_of`` and the task on (on since S.23; set here all the same)."""
    from src.ai import prompt_mends
    monkeypatch.setattr(prompt_mends, "OFF", set(prompt_mends.OFF) - {"world_check_as_of"})
    monkeypatch.setitem(wac.ON, "world_check", True)


def _check(p, chapters):
    """(the requests the world check sends, its items) for ``chapters``."""
    from types import SimpleNamespace as NS
    from src.ai import world_check as wc
    from tests.fits.recorder import Recorder
    rec = Recorder(1_000_000, 8192, "large", reply='{"verdict": "consistent"}')
    parts = [NS(id=f"c{n}", title=f"Part {n}", content=CHECKED) for n in chapters]
    items = wc.model_items(p, parts)
    for item in items:
        wc.ask(rec, item, "test", p)
    return [(s.prompt, s.system) for s in rec.sent], items


def test_the_switches_are_on_as_measured():
    """S.23 measured the world check told the world as of the part and turned
    both on (its Outcome has the figures)."""
    from src.ai import prompt_mends
    assert "world_check_as_of" in prompt_mends.CHANGES and prompt_mends.on("world_check_as_of")
    assert wac.ON["world_check"] is True


@pytest.mark.parametrize("chapter", [1, 5, 7])
def test_the_world_checks_request_with_no_record_is_as_before(tmp_path, monkeypatch, chapter):
    """No changes file: byte for byte what it was with the lines off."""
    p = _wend(tmp_path, records=False)
    from src.ai import prompt_mends
    _both_off(monkeypatch)                       # S.23 turned them on: "before" is off
    before, _items = _check(p, [chapter])
    monkeypatch.setattr(prompt_mends, "OFF", set(prompt_mends.OFF) - {"world_check_as_of"})
    monkeypatch.setitem(wac.ON, "world_check", True)
    after, items = _check(p, [chapter])
    assert before and after == before and not any("sent_record" in i for i in items)


@pytest.mark.parametrize("on", ["switch", "task"])
def test_the_world_check_needs_both_on(tmp_path, monkeypatch, on):
    p = _wend(tmp_path)
    _both_off(monkeypatch)                       # S.23 turned them on: start with both off
    before, _items = _check(p, [5])
    if on == "switch":
        from src.ai import prompt_mends
        monkeypatch.setattr(prompt_mends, "OFF", set(prompt_mends.OFF) - {"world_check_as_of"})
    else:
        monkeypatch.setitem(wac.ON, "world_check", True)
    after, _items = _check(p, [5])
    assert after == before and "As of" not in "".join(x for pair in after for x in pair)


def test_the_world_check_is_told_the_world_as_of_the_part(tmp_path, both):
    p = _wend(tmp_path)
    sent, items = _check(p, [5])                 # after the flood and the fire, before the vote
    by = {i["name"]: i for i in items}
    assert "As of The flood" in by["Wend Bridge"]["sent_record"]
    assert "As of The fire" in by["Corvel Mill"]["sent_record"]
    text = "\n".join(prompt for prompt, _s in sent)
    assert "As of The flood" in text and "As of The fire" in text
    # Danger 1: a change at a later point (the vote, chapter 6) is never sent.
    assert "The Tollmen" in by and "sent_record" not in by["The Tollmen"]
    assert "Mara Quell" not in text and "As of The vote" not in text
    # The finding keeps the World screen's record: the screen is untouched.
    assert "As of" not in by["Wend Bridge"]["record"]


def test_before_any_change_and_for_the_whole_work_nothing_is_added(tmp_path, both):
    p = _wend(tmp_path)
    for chapters in ([1], [5, 7]):               # before the flood; no one part
        sent, items = _check(p, chapters)
        assert sent and not any("sent_record" in i for i in items)
        assert "As of" not in "\n".join(prompt for prompt, _s in sent)


def test_the_world_checks_lines_keep_to_the_elements_room(tmp_path, monkeypatch, both):
    from src.ai import world_check_as_of as wca
    p = _wend(tmp_path)
    p.worldbuilding.places[0].description = "A stone bridge. " * 60      # a long summary
    _sent, items = _check(p, [5])
    bridge = next(i for i in items if i["name"] == "Wend Bridge")
    label = bridge["record"].split("\n", 1)[0]
    assert len(bridge["record"]) > len(label) + wca.ROOM - 5            # the summary filled it
    assert len(bridge["sent_record"]) <= len(label) + 1 + wca.ROOM      # and is no longer
    assert "As of The flood" in bridge["sent_record"]


def test_a_private_value_in_a_note_never_reaches_the_world_check(tmp_path, monkeypatch, both):
    """Danger 2 (PC.13 (b)): taken out of the element as sent, lines and all."""
    from src.ai import privacy
    p = _wend(tmp_path)
    monkeypatch.setattr(privacy, "terms", lambda project: ["ferry at Low Stair"])
    sent, items = _check(p, [5])
    text = "\n".join(prompt + system for prompt, system in sent)
    assert "As of The flood" in text
    assert "ferry at low stair" not in text.lower() and privacy.MARK in text


def test_the_world_check_writes_nothing(tmp_path, both):
    from src.data import change_store
    p = _wend(tmp_path)
    side = Path(change_store.path(p))
    before, project_file = side.read_bytes(), Path(p.project_path).read_bytes()
    _check(p, [5])
    assert side.read_bytes() == before
    assert Path(p.project_path).read_bytes() == project_file


def test_the_measure_has_a_world_check_case(tmp_path):
    """S.23's case: with the lines a stand-in reading only what it is sent
    gets all four verdicts right; without, the two after the changes wrong."""
    import measure_world_as_of as m
    p = m.build(tmp_path)
    got = {on: m.check_side(m.Fake(), p, on) for on in (False, True)}
    assert got[True]["score"] == 4 and got[False]["score"] == 0
    from src.ai import prompt_mends
    assert prompt_mends.on("world_check_as_of") and wac.ON["world_check"] is True   # S.23
