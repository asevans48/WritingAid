"""S.9: the Video Studio's requests by phase X's budget
(``src/video_studio/studio_requests.py``). Fake models, invented text, no
ffmpeg, no backend. The sizes are in the sweep (``tests/fits/tasks.py``,
"studio: …"); that a request which fits is as before, byte for byte, is in
``tests/test_studio_context.py`` (B.9's saved copies)."""

from __future__ import annotations

import json
import os
import re
from types import SimpleNamespace as NS

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from src.ai import request_budget as rb
from src.video_studio import ai_director as ad
from src.video_studio import studio_requests as sr
from tests.fits.recorder import Recorder


def chapter(words=600, events=0):
    text = "\n\n".join(" ".join(f"w{p}x{i}" for i in range(50)) for p in range(words // 50))
    return NS(id="c1", number=1, title="The Quay", content=text, planning=NS(
        events=[NS(text=f"Beat {i}", description="It turns.", stage="", order=i)
                for i in range(events)],
        scene_list=[], characters_featured=[], locations=[], description="", pov_character="",
        tone=""))


def scenes(prompt, _system, _n):
    m = re.search(r"Produce (\d+) scenes", prompt)
    names = [f"S{i}" for i in range(int(m.group(1)))] if m else re.findall(
        r"^  \d+\. (Beat \d+)", prompt, re.M)
    return json.dumps({"scenes": [{"name": n, "description": "d", "prompt": f"p {n}",
                                   "character_refs": []} for n in names]})


@pytest.fixture(autouse=True)
def _clean():
    sr.take_lines()
    yield
    sr.take_lines()


def test_a_long_plan_is_asked_for_in_rounds_and_no_beat_is_lost():
    llm = Recorder(32768, 1024, "mid", reply=scenes)
    got = ad.generate_scenes_for_chapter(chapter(events=14), None, llm=llm)
    assert [s.name for s in got] == [f"Beat {i}" for i in range(14)]
    assert len(llm.sent) > 1 and not llm.refused
    for s in llm.sent:
        n = len(re.findall(r"^  \d+\. Beat", s.prompt, re.M))
        assert rb.need(llm, rb.Reply(per_item=sr.SCENE, items=n, format=60)) <= s.max_tokens


def test_a_round_that_cannot_be_read_leaves_its_beats_as_planned():
    calls = []

    def second_fails(p, s, n):
        calls.append(1)
        return "sorry" if len(calls) == 2 else scenes(p, s, n)
    llm = Recorder(32768, 1024, "mid", reply=second_fails)
    got = ad.generate_scenes_for_chapter(chapter(events=9), None, llm=llm)
    assert [s.name for s in got] == [f"Beat {i}" for i in range(9)]
    assert any(s.description == "It turns." for s in got) and \
        any(s.description == "d" for s in got)


def test_scenes_from_the_prose_in_rounds_read_every_word():
    llm = Recorder(32768, 600, "mid", reply=scenes)
    ch = chapter(900)
    got = ad.generate_scenes_for_chapter(ch, None, llm=llm, scene_count=6)
    assert len(got) == 6 and len(llm.sent) > 1
    read = " ".join(s.prompt for s in llm.sent)
    assert all(w in read for w in ch.content.split())
    assert "CHAPTER PROSE (part 1 of" in llm.sent[0].prompt


def test_a_long_chapter_is_read_whole_where_there_is_room():
    llm = Recorder(131072, 8192, "large", reply=scenes)
    ch = chapter(5000)
    ad.generate_scenes_for_chapter(ch, None, llm=llm)
    assert ch.content.split()[-1] in llm.sent[0].prompt            # before: the first 2,500
    assert "CHAPTER PROSE (all 5,000 words):" in llm.sent[0].prompt
    assert sr.take_lines() == []


def test_shares_hold_every_word_once():
    words = [str(i) for i in range(101)]
    got = sr.shares(words, [4, 4, 3])
    assert " ".join(got).split() == words and len(got) == 3


def test_what_was_shortened_is_said_once():
    llm = Recorder(4096, 2048, "small", reply="A stair at dusk.")
    long = "The stair is wet. " * 3000
    assert ad.refine_visual_prompt(long, "image", llm) == "A stair at dusk."
    s = llm.sent[0]
    assert "SOURCE DETAIL:" in s.prompt and s.system.startswith("You are an expert")
    said = sr.tell("Done.")
    assert said.startswith("Done.") and "the card's detail" in said
    assert sr.tell("Done.") == "Done."


def test_the_passage_in_the_middle_of_a_long_chapter_is_found():
    pytest.importorskip("PyQt6")
    from src.ui.video_studio import chapter_text_picker as ctp
    middle = "Mara rang the drowned bell twice and nobody on the quay answered her."
    prose = "\n\n".join(["The tide turned at the quay again. " * 12] * 60 + [middle]
                        + ["The boats knocked at their ropes. " * 12] * 60)

    def find(p, _s, _n):
        return middle if middle in p else "NONE"
    for size in (8192, 131072):
        llm = Recorder(size, 2048, "small", reply=find)
        got = ctp._ask_llm_to_find_passage(llm, NS(name="The bell"), prose)
        assert got == middle and not llm.refused
        assert (len(llm.sent) > 1) == (size == 8192)
    assert ctp._ask_llm_to_find_passage(Recorder(8192, 2048, "small", reply="NONE"),
                                        NS(name="x"), prose) == ""


def test_the_cards_chat_drops_the_oldest_turns_and_says_so():
    from PyQt6.QtWidgets import QApplication
    _app = QApplication.instance() or QApplication([])
    from src.ui.video_studio.conversation_panel import _ConversationWorker
    turns = [{"role": "user" if i % 2 == 0 else "assistant", "content": f"turn{i} " * 150}
             for i in range(20)]
    last = {"role": "user", "content": "Colder light."}
    small = Recorder(4096, 1024, "small", reply="ok")
    w = _ConversationWorker(lambda: small, turns + [last], "You help.\nCURRENT STATE:\nRULES:\n-")
    w.run()
    p = small.sent[0].prompt
    assert p.endswith("\n\nUser: Colder light.") and "turn19" in p and "turn0 " not in p
    assert any("earliest message" in x for x in w.lines)
    roomy = Recorder(131072, 8192, "large", reply="ok")
    w = _ConversationWorker(lambda: roomy, turns + [last], "You help.")
    w.run()
    assert "turn0 " in roomy.sent[0].prompt and w.lines == []
    assert roomy.sent[0].max_tokens == 1500


def test_a_small_reply_asks_for_the_actions_it_can_hold():
    llm = Recorder(32768, 512, "mid", reply=json.dumps({"actions": [
        {"name": "Mara looks", "description": "She looks."}] * 8}))
    card = NS(name="x", description="d", prompt="p", character_refs=[], source_prose="",
              chapter_id="")
    got = ad.extract_actions_from_scene(card, "She looks at the water.", None, llm)
    n = len(got)
    assert 1 <= n < 8 and f"Break this scene into 1-{n} actions" in llm.sent[0].prompt
    assert any("Task Routing" in x for x in sr.take_lines())


def test_no_studio_file_sends_a_request_past_the_budget():
    from pathlib import Path
    root = Path(__file__).resolve().parents[1] / "src"
    bad = [str(p) for d in ("video_studio", "ui/video_studio")
           for p in (root / d).rglob("*.py")
           if ".generate_text(" in p.read_text(encoding="utf-8")
           and p.name != "studio_requests.py"]
    assert not bad
