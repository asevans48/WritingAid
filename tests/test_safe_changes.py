"""A.5 (3 Dec): the tool registry, the forgiving reading, one repair round,
the caps, private values kept out, redirects checked, and every change a
chat reply makes asked first where needed and undoable. Fakes only."""

import os
from types import SimpleNamespace as NS

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from src.ai import model_tier as mt, project_lookup as pl, tool_registry as tr


# ── The forgiving reading ────────────────────────────────────────────

@pytest.mark.parametrize("body,want", [
    ('{"name": "Mara"}', {"name": "Mara"}),
    ('```json\n{"name": "Mara"}\n```', {"name": "Mara"}),
    ("{'name': 'Mara'}", {"name": "Mara"}),
    ('{"name": "Mara",}', {"name": "Mara"}),
    ('{"ok": True, "x": None}', {"ok": True, "x": None}),
    ('{“name”: “Mara”}', {"name": "Mara"}),
    ("Here it is: {\"name\": \"Mara\"}", {"name": "Mara"}),
    ("", {}),
    ("{'name': 'Mara', 'ok': True,}", {"name": "Mara", "ok": True}),     # all together
])
def test_a_tags_json_is_read_forgivingly(body, want):
    assert tr.loads(body) == want


def test_what_cannot_be_read_is_reported_not_leaked():
    calls, broken = tr.find_calls(
        '<manuscript_map/> <read_chapter></read_chapter> '
        '<lookup_character>{name: Mara</lookup_character> <find_in_manuscript>{"q": 1}',
        pl._LOOKUP_TAGS)
    assert [c["tool"] for c in calls] == ["manuscript_map", "read_chapter"]
    assert {b.tool for b in broken} == {"lookup_character", "find_in_manuscript"}
    assert "<manuscript_map/>" not in pl.strip_lookup_calls("Here.<manuscript_map/>")


def test_the_documentation_by_tier():
    names = tr.names("lookups")
    small = tr.doc(names, mt.SMALL, "LOOKUP TOOLS", full_block=pl.LOOKUP_TOOLS_PROMPT_BLOCK)
    mid = tr.doc(names, mt.MID, "LOOKUP TOOLS", full_block=pl.LOOKUP_TOOLS_PROMPT_BLOCK)
    big = tr.doc(names, mt.FRONTIER, "LOOKUP TOOLS", full_block=pl.LOOKUP_TOOLS_PROMPT_BLOCK)
    assert big == pl.LOOKUP_TOOLS_PROMPT_BLOCK                       # as sent before A.5
    assert len(small) < len(mid) < len(big)
    assert '<lookup_character>{"name": "Marcus"}</lookup_character>' in small
    assert len(small) < len(big) / 3
    assert "in parallel" not in pl.LOOKUP_TOOLS_PROMPT_BLOCK


# ── The loop: repair, caps, repeats ──────────────────────────────────

class Fake:
    def __init__(self, replies):
        self.replies, self.prompts = list(replies), []

    def generate_text(self, prompt="", **kw):
        self.prompts.append(prompt)
        return self.replies.pop(0) if self.replies else "Done."


def _project():
    ch = [NS(number=i, title=f"Night {i}", content=f"Chapter {i} text.",
             planning=NS(description="", outline="", pov_character="")) for i in (1, 2, 3, 4)]
    return NS(manuscript=NS(chapters=ch), characters=[], worldbuilding=None)


def test_a_broken_tag_is_written_again_once():
    llm = Fake(['<read_chapter>{ref: 2</read_chapter>',
                '<read_chapter>{"ref": "2"}</read_chapter>', "Ch 2 is quiet."])
    reply, log = pl.run_with_lookups(llm, "Read chapter 2", "s", _project(), max_lookup_rounds=4)
    assert reply == "Ch 2 is quiet."
    assert log[0] == {"round": 1, "repair": ["read_chapter"]}
    assert "could not be read" in llm.prompts[1] and '{"ref": "3", "part": 1}' in llm.prompts[1]


def test_a_small_model_runs_three_tools_a_round_and_a_repeat_is_not_run_again():
    many = "".join(f'<read_chapter>{{"ref": "{i}"}}</read_chapter>' for i in (1, 2, 3, 4))
    llm = Fake([many, '<read_chapter>{"ref": "1"}</read_chapter>', "Done."])
    reply, log = pl.run_with_lookups(llm, "Read them", "s", _project(), max_lookup_rounds=4,
                                     tier=mt.SMALL)
    first = [r["result"] for r in log[0]["results"]]
    assert sum(r.startswith("CHAPTER") for r in first) == 3
    assert first[3].startswith("(not run: at most 3 tools a round")
    assert log[1]["results"][0]["result"] == "(the same as in round 1: use that result)"


def test_a_rounds_results_are_kept_to_the_room():
    # A chat run earlier on this worker (ChatWorker.run) sets the part size
    # for the thread; this test is about the default part (J.11's suite run).
    from src.ai import manuscript_tools
    manuscript_tools.set_part_chars(manuscript_tools.DEFAULT_PART_CHARS)
    big = _project()
    for c in big.manuscript.chapters:
        c.content = "word " * 3000
    calls = "".join(f'<read_chapter>{{"ref": "{i}"}}</read_chapter>' for i in (1, 2, 3))
    llm = Fake([calls, "Done."])
    _r, log = pl.run_with_lookups(llm, "Read", "s", big, max_lookup_rounds=3, result_chars=20000)
    texts = [r["result"] for r in log[0]["results"]]
    assert sum(len(t) for t in texts) <= 20000 + 300
    assert "reached the room" in texts[-1]


# ── Private values ───────────────────────────────────────────────────

def test_private_values_never_leave(monkeypatch):
    from src.ai import privacy, web_research as wr
    monkeypatch.setattr(privacy, "terms", lambda project: ["Dana Reyes", "07700 900123"])
    p = _project()
    p.manuscript.chapters[0].content = "Dana Reyes rang 07700 900123 at dawn."
    got = pl.dispatch_lookups([{"tool": "read_chapter", "params": {"ref": "1"}}], p)
    assert "Dana Reyes" not in got[0]["result"] and "[private] rang [private]" in got[0]["result"]
    monkeypatch.setattr(wr, "_kept", lambda project: False)
    wr.set_fetcher(lambda url: (_ for _ in ()).throw(AssertionError("searched")))
    try:
        assert "not searched" in wr.handle_web_search({"query": "Dana Reyes lighthouse"}, p)
    finally:
        wr.set_fetcher(None)


def test_readers_names_and_sources_are_private_in_fiction(monkeypatch):
    from src.ai import privacy
    from src.data import reader_notes, sources_store  # noqa: F401 (read through private_terms)
    monkeypatch.setattr(reader_notes, "read", lambda project: {
        "notes": [{"reader": "Priya", "text": "slow"}], "parts": {"x": {"notes": [
            {"reader": "Tom Hale"}]}}})
    monkeypatch.setattr(sources_store, "sources", lambda project: [
        {"name": "Deep Throat", "on_record": False, "reach": "garage level 2", "notes": "nervous"},
        {"name": "The Times", "on_record": True, "reach": "", "notes": ""}])
    terms = privacy.terms(NS())
    assert {"Priya", "Tom Hale", "Deep Throat", "garage level 2", "nervous"} <= set(terms)
    assert "The Times" not in terms


def test_a_redirect_to_a_home_address_is_never_followed():
    from src.ai import web_research as wr
    handler = wr._redirect_handler()()
    with pytest.raises(ValueError):
        handler.redirect_request(None, None, 302, "Found", {}, "http://192.168.1.10/admin")


# ── Safe changes ─────────────────────────────────────────────────────

class Window:
    """A stand-in for the main window's two change-makers."""
    def __init__(self, read_web=False):
        from src.models.project import Character, Manuscript, WriterProject
        self.current_project = WriterProject(name="N", manuscript=Manuscript(title="N"))
        self.current_project.characters = [Character(id="c1", name="Mara",
                                                     character_type="protagonist")]
        self._chat_worker = NS(read_web=read_web)
        self.made, self.acted = [], []

    def _parse_and_create_elements(self, text):
        import re
        from src.models.project import Character
        made = []
        for body in re.findall(r"<create_character>(.*?)</create_character>", text, re.S):
            import json
            name = json.loads(body)["name"]
            self.current_project.characters.append(Character(id=name, name=name,
                                                             character_type="minor"))
            made.append(("character", name))
        self.made += made
        return re.sub(r"<create_\w+>.*?</create_\w+>", "", text, flags=re.S).strip(), made

    def _apply_chat_actions(self, actions):
        self.acted += actions
        return [f"done {t}" for t, _d in actions], []

    def _refresh_project_widgets(self):
        pass

    def _on_content_changed(self):
        pass


def test_small_changes_are_made_and_one_undo_puts_them_back(monkeypatch):
    from src.ui import chat_reach_ui, reply_changes
    asked = []
    monkeypatch.setattr(reply_changes, "ask", lambda mw, words, web: asked.append(words) or True)
    w = Window()
    shown, made, notes, _later = reply_changes.apply(
        w, "Added Ivo.<create_character>{'name': 'Ivo',}</create_character>",
        [("update_element", {"element_type": "character", "name": "Mara",
                             "set": {"personality": "wry"}})])
    assert shown == "Added Ivo." and made == [("character", "Ivo")] and asked == []
    assert [c.name for c in w.current_project.characters] == ["Mara", "Ivo"]
    assert chat_reach_ui.undo(w, len(w._reach_undo) - 1) == "The reply's changes are undone."
    assert [c.name for c in w.current_project.characters] == ["Mara"]


def test_big_changes_are_asked_first_and_a_no_keeps_them_out(monkeypatch):
    from src.ui import reply_changes
    asked = []
    monkeypatch.setattr(reply_changes, "ask", lambda mw, words, web: asked.append(words) or False)
    w = Window()
    _s, made, notes, _l = reply_changes.apply(
        w, "<merge_elements>{\"element_type\": \"character\", \"target_name\": \"Mara\", "
           "\"source_name\": \"M.\"}</merge_elements><create_character>{\"name\": \"Ivo\"}"
           "</create_character>",
        [("delete_plot_event", {"title": "The storm"}),
         ("update_element", {"element_type": "faction", "name": "Salt Court",
                             "set": {"leader": "Ana", "size": "small"}}),
         ("update_element", {"name": "Mara", "set": {"age": "40"}})])
    assert asked == [["merge character “M.” into “Mara” (the first is removed)",
                      "delete the plot event “The storm”",
                      "change 2 details of “Salt Court”"]]
    assert made == [("character", "Ivo")]                           # the small one was made
    assert w.acted == [("update_element", {"name": "Mara", "set": {"age": "40"}})]
    assert sum("you said no" in n for n in notes) == 3


def test_after_a_web_page_every_change_is_asked(monkeypatch):
    from src.ui import reply_changes
    asked = []
    monkeypatch.setattr(reply_changes, "ask", lambda mw, words, web: asked.append((words, web))
                        or True)
    w = Window(read_web=True)
    reply_changes.apply(w, "<create_character>{\"name\": \"Ivo\"}</create_character>",
                        [("update_element", {"name": "Mara", "set": {"age": "40"}})])
    assert asked == [(["add the character “Ivo”", "change 1 detail of “Mara”"], True)]


def test_an_unreadable_block_is_said_not_claimed(monkeypatch):
    from src.ai import change_review
    from src.ui import reply_changes
    monkeypatch.setattr(reply_changes, "ask", lambda *a: True)
    w = Window()
    _s, made, notes, _l = reply_changes.apply(
        w, "I've added her.<create_character>{name: </create_character>", [])
    assert made == [] and any("could not be read" in n for n in notes)
    assert change_review.review(made, notes).startswith("No changes made.")


def test_the_prompts_no_longer_promise_add_or_skip():
    from pathlib import Path
    src = (Path(__file__).resolve().parent.parent / "src/ui/main_window.py").read_text(
        encoding="utf-8")
    assert "clicks Add or Skip" not in src
    assert "reply_changes.apply(self, response_wo_actions, chat_actions)" in src


def test_a_tag_missing_its_closing_angle_is_mended():
    # A.9: Gemma 4 26B wrote <create_character{...} once in fifteen
    from src.ui import reply_changes as rc
    got = rc.mend('Added.\n<create_character{"name": "Ilse"}</create_character>')
    assert got == 'Added.\n<create_character>{"name": "Ilse"}</create_character>'
    assert rc.mend("<create_place>{}</create_place>") == "<create_place>{}</create_place>"
    assert rc.mend("a < b {c}") == "a < b {c}"
