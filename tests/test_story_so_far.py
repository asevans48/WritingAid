"""A.39 (4 Dec): the story so far, kept and given to the model. Fake
models only."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import drafting_project as dp  # noqa: E402
from test_plan_told import Host  # noqa: E402

from src.ai import story_so_far as ssf  # noqa: E402
from src.models.project import Chapter, Manuscript, WriterProject  # noqa: E402
from src.ui import story_so_far_ui as ui  # noqa: E402


class Book:
    def __init__(self, extra=""):
        self.prompts, self.extra = [], extra

    def generate_text(self, prompt, system_prompt="", **kw):
        self.prompts.append(prompt)
        n = prompt.split(":", 1)[0]
        return f"In {n} David walks on.{self.extra}"


def _project(tmp_path, subproject=False):
    p = WriterProject(name="Saga", manuscript=Manuscript(title="Main"))
    chs = [Chapter(id=f"c{i}", number=i, title=f"Part {i}",
                   content=f"David walked to the house number {i}. It rained on him.")
           for i in range(1, 7)]
    chs[-1].content = ""
    chs[-1].planning.description = "David reaches the sea."
    if subproject:
        p.manuscript.chapters = [Chapter(id="m1", number=1, title="Main one", content="Other.")]
        sp = p.create_subproject("The Fall")
        sp.manuscript.chapters = chs
        p.activate_subproject(sp.id)
    else:
        p.manuscript.chapters = chs
    p.project_path = str(tmp_path / "Saga.writerproj")
    return p, chs


def test_nothing_is_written_until_a_summary_is_made(tmp_path):
    p, chs = _project(tmp_path)
    assert ssf.up_to(p, chs[3], 4000)                    # given, from plain rules
    assert not (tmp_path / "Saga.story.json").exists()
    ssf.summary(p, chs[0], None)
    assert (tmp_path / "Saga.story.json").exists()


def test_with_no_model_the_summary_says_where_it_came_from(tmp_path):
    p, chs = _project(tmp_path)
    e = ssf.summary(p, chs[0], None)
    assert e.by in (ssf.RULES, ssf.PLAN) and e.summary
    e = ssf.summary(p, chs[5], None)
    assert e.by == ssf.PLAN and e.summary.startswith("Planned, not written: David reaches")


def test_a_models_summary_is_kept_and_a_made_up_name_dropped(tmp_path):
    p, chs = _project(tmp_path)
    e = ssf.summary(p, chs[0], Book(extra=" Then Marcus arrives."))
    assert e.by == ssf.MODEL and "David walks on." in e.summary and "Marcus" not in e.summary
    back = ssf.store_for(p).get("c1")
    assert back.summary == e.summary


def test_a_changed_chapter_is_stale_and_the_writers_words_survive(tmp_path):
    p, chs = _project(tmp_path)
    book = Book()
    ssf.summary(p, chs[0], book)
    chs[0].content += " And then the sun came out."
    st = ssf.store_for(p)
    assert st.get("c1").stale(chs[0])
    assert ssf.missing(p, None, st) == [chs[0], chs[1], chs[2], chs[3], chs[4]]
    ssf.correct(p, chs[1], "My own words for part two.", st)
    chs[1].content += " More."
    e = ssf.summary(p, chs[1], book, st, again=True)
    assert e.summary == "My own words for part two." and e.by == ssf.WRITER
    assert "may be out of date" in ssf.shown(p, st)


def test_up_to_is_in_order_within_the_room_and_holds_nothing_later(tmp_path):
    p, chs = _project(tmp_path)
    text = ssf.up_to(p, chs[4], 4000)
    lines = text.splitlines()
    assert [ln.split(",")[0] for ln in lines] == [f"Chapter {i}" for i in range(1, 5)]
    assert "Part 5" not in text and "Part 6" not in text
    small = ssf.up_to(p, chs[4], 300)
    assert len(small) <= 300 and small.startswith("Chapters 1 to 3:")
    assert small.splitlines()[-1].startswith("Chapter 4, Part 4:")     # the nearest kept whole


def test_in_a_subproject_only_its_chapters(tmp_path):
    p, chs = _project(tmp_path, subproject=True)
    text = ssf.up_to(p, chs[3], 4000)
    assert "Main one" not in text and "Part 1" in text


def test_an_unreadable_file_is_left_alone_and_said(tmp_path):
    p, chs = _project(tmp_path)
    bad = tmp_path / "Saga.story.json"
    bad.write_text("{not json", encoding="utf-8")
    st = ssf.store_for(p)
    assert st.unreadable
    ssf.summary(p, chs[0], None, st)
    kept = [f for f in tmp_path.iterdir() if f.name.startswith("Saga.story")]
    assert any(f.read_text(encoding="utf-8") == "{not json" for f in kept)   # never written over


def test_a_private_term_never_reaches_the_model_or_the_summary(tmp_path, monkeypatch):
    from src.ai import privacy
    monkeypatch.setattr(privacy, "terms", lambda project: ["house number"])
    p, chs = _project(tmp_path)
    book = Book()
    ssf.summary(p, chs[0], book)
    assert "house number" not in book.prompts[0]
    assert "house number" not in ssf.up_to(p, chs[3], 4000)


def test_the_drafting_brief_holds_the_story_so_far(tmp_path):
    from src.ai.draft_brief import brief_for
    p = dp.build(tmp_path)
    ch = p.manuscript.chapters[6]
    b = brief_for(p, ch)
    assert "Chapter 6" in b.parts.get("so_far", "") or "Part 6" in b.parts.get("so_far", "") \
        or b.parts.get("so_far")


def test_the_chat_prints_corrects_and_reads_again(tmp_path):
    p, chs = _project(tmp_path)
    host = Host(p, None, None)
    assert ui.route_host(host, "show me the story so far")
    assert "Chapter 1, Part 1" in host.said[-1] and "no summary kept yet" in host.said[-1]
    assert ui.route_host(host, "chapter 2's summary is wrong: David meets his uncle.")
    assert ssf.store_for(p).get("c2").summary == "David meets his uncle."
    assert ui.route_host(host, "what do you have for chapter 2")
    assert "David meets his uncle." in host.said[-1]
    assert ui.route_host(host, "read chapter 2 again")
    assert ssf.store_for(p).get("c2").by != ssf.WRITER
    assert not ui.route_host(host, "what do you think of chapter 2?")


def test_with_a_model_it_asks_before_reading_every_chapter(tmp_path):
    p, chs = _project(tmp_path)

    class H(Host):
        def llm(self, task):
            return self.book if task == "book" else None
    host = H(p, None, None)
    host.book = Book()
    assert ui.route_host(host, "summarise the story")
    lead, opts = host.offered[-1]
    assert "chapters 1 to 5" in lead and [w for w, _f in opts] == ["Read them", "Go on without"]
    assert not host.book.prompts
    host.follow("Read them")
    assert len(host.book.prompts) == 5
    assert any("the model's" in s for s in host.said[-2:])


def test_a_novel_that_never_used_it_saves_unchanged(tmp_path):
    p, chs = _project(tmp_path)
    before = p.model_dump_json(exclude={"updated_at"})
    ssf.up_to(p, chs[3], 4000)
    assert p.model_dump_json(exclude={"updated_at"}) == before
    assert not (tmp_path / "Saga.story.json").exists()
