"""A chapter named in the chat is looked for in the manuscript that is
open (4 Dec: in a subproject "chapter 8" was looked for in the main
manuscript and never found)."""

from src.ai import chat_reach, plan_changes
from src.models.project import Chapter, Manuscript, WriterProject


def _project():
    p = WriterProject(name="Saga", manuscript=Manuscript(title="Main"))
    p.manuscript.chapters = [Chapter(id="m1", number=1, title="The Storm", content="x")]
    sub = p.create_subproject("The Fall")
    sub.manuscript.chapters = [Chapter(id=f"f{i}", number=i, title=t, content="x")
                               for i, t in enumerate(["Low Tide", "The Pier", "Matters of the Occult"], 1)]
    return p, sub


def test_a_number_names_a_chapter_of_the_open_subproject():
    p, sub = _project()
    assert p.activate_subproject(sub.id)
    for ref in (3, "3", "chapter 3", "Matters of the Occult", "f3"):
        assert plan_changes.chapter_by_ref(p, ref).id == "f3", ref
    hit, words = plan_changes.target(p, None, {"chapter": "3"})
    assert hit.id == "f3" and words == ""
    assert chat_reach._chapter(p, "f3").id == "f3"


def test_the_main_manuscript_is_still_found_when_it_is_open():
    p, _sub = _project()
    assert plan_changes.chapter_by_ref(p, 1).id == "m1"
    assert plan_changes.chapter_by_ref(p, "Low Tide") is None
    assert chat_reach._chapter(p, "m1").id == "m1"
