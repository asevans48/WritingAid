"""F.11: the video and podcast packages (per video or episode, and for a
series or season) in the Publishing tab, and the Script and Transcript
exports. The no-model tier is the full one; the model tier is tried only
with fake models."""

import json
import os
import shutil
import sys
import threading
from datetime import datetime
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).parent))

from src.ai import media_package as mp
from src.data import runtime, safe_store
from src.data import submission_store as store
from src.export import script_export as se
from src.models import project_kind as pk
from src.models.project import Chapter, Character, Manuscript, WriterProject

SAY = "It was raining hard and the lamps were out. "            # 9 words

SCRIPT = ("## Cold open\n"
          "NARRATOR: Nobody saw the truck leave the pier that night. By the end of this "
          "episode you'll know who drove it.\n"                 # 20 spoken words
          "[B-ROLL: the pier at night, rain]\n\n"
          "## The call\n"
          "WALT: I told them twice. " + SAY * 15 + "\n"           # 4 + 135 spoken words
          "[MUSIC: low drone fades in]\n\n"
          "## What happened next\n"
          "HOST: Why did nobody listen? " + SAY * 6 + "\n"
          "HOST: Next week, the driver speaks. Subscribe so you don't miss it.")


@pytest.fixture(autouse=True)
def _no_real_settings(monkeypatch):
    import src.data.writer_contact as wc
    from src.ui import notify
    monkeypatch.setattr(notify, "_notify", lambda parent, title, text, kind, path: None)
    monkeypatch.setattr(wc, "load", lambda config=None: {"name": "Ann Writer", "phone": "",
                                                         "email": "", "address": ""})
    safe_store._reset_for_tests()
    yield
    pk.set_current(None)


def _project(tmp_path, kind="podcast"):
    path = tmp_path / "Night Shift.writerproj"
    p = WriterProject(name="Night Shift", manuscript=Manuscript(title="Night Shift"))
    p.project_path = str(path)
    p.characters = [Character(id="w", name="Walt Hensley", character_type="major",
                              personality="A night watchman on the pier for thirty years.")]
    pk.set_kind(p, kind)
    c1 = Chapter(id="c1", number=1, title="Cold Case", content=SCRIPT,
                 folder_root=p.manuscript.folder_root)
    c1.planning.description = "Walt remembers the night the truck left"
    c2 = Chapter(id="c2", number=2, title="The Pier",
                 content="## Recap\nHOST: Last time, Walt told us about the truck. " + SAY * 20,
                 folder_root=p.manuscript.folder_root)
    p.manuscript.chapters = [c1, c2]
    return path, p


def _secs(words, pace=150):
    return int(round(words * 60 / pace))


# ── Without a model: every document from the script ─────────────────────

@pytest.mark.parametrize("kind", ["podcast", "video_series"])
def test_every_document_is_filled_in_from_the_script(tmp_path, kind):
    _, p = _project(tmp_path, kind)
    for scope in ("chapter:c1", "main"):
        for doc in mp.docs(p):
            text = mp.template(doc, p, scope)
            assert text.strip(), (doc, scope)
            assert "None" not in text and "{" not in text, (doc, scope)
            assert mp.notes(doc, p, scope).strip()
    empty = WriterProject(name="Blank", manuscript=Manuscript(title=""))
    pk.set_kind(empty, kind)
    for doc in mp.docs(empty):                 # nothing written yet: still complete, with gaps
        assert "[" in mp.template(doc, empty, "main"), doc


def test_timestamps_follow_the_headings_and_the_pace(tmp_path):
    _, p = _project(tmp_path, "video_series")
    stamps = mp.template("video_timestamps", p, "chapter:c1").splitlines()
    first, second = 20, 20 + 139                  # spoken words before each heading
    assert stamps == ["0:00 Cold open", f"0:{_secs(first):02d} The call",
                      f"{_secs(second) // 60}:{_secs(second) % 60:02d} What happened next"]
    runtime.set_pace(p, 100)                      # a slower speaker: later times
    slow = mp.template("video_timestamps", p, "chapter:c1").splitlines()
    assert slow[1] == f"0:{_secs(first, 100):02d} The call"
    assert slow[2].startswith(f"{_secs(second, 100) // 60}:")
    # No heading before the first words: the first section is still 0:00.
    p.manuscript.chapters[1].content = "HOST: Hello again. " + SAY * 3 + "\n## Part two\nMore."
    lines = mp.template("video_timestamps", p, "chapter:c2").splitlines()
    assert lines[0] == "0:00 [Intro]" and lines[1].endswith("Part two")
    # The whole series: where each video starts, played one after another.
    whole = mp.template("video_timestamps", p, "main").splitlines()
    assert whole[0] == "0:00 1. Cold Case" and whole[1].endswith("2. The Pier")
    assert not whole[1].startswith("0:00")


def test_the_transcript_keeps_speakers_and_leaves_out_cues(tmp_path):
    _, p = _project(tmp_path)
    t = mp.template("podcast_transcript", p, "chapter:c1")
    assert "NARRATOR: Nobody saw the truck" in t and "WALT: I told them twice." in t
    assert "## The call" in t
    assert "B-ROLL" not in t and "MUSIC" not in t and "[" not in t
    assert p.manuscript.chapters[0].content == SCRIPT          # the script is never changed
    season = mp.template("podcast_transcript", p, "main")
    assert season.startswith("1. Cold Case") and "2. The Pier" in season


def test_the_cue_list_speakers_and_show_notes(tmp_path):
    _, p = _project(tmp_path, "video_series")
    cues = mp.template("video_cues", p, "chapter:c1")
    assert "B-roll" in cues and "the pier at night, rain" in cues and "(Cold open)" in cues
    assert "Music" in cues and "(The call)" in cues
    pk.set_kind(p, "podcast")
    sp_doc = mp.template("podcast_speakers", p, "chapter:c1")
    assert "Walt Hensley (WALT): 1 line, first heard at 0:08" in sp_doc
    assert "A night watchman" in sp_doc and "Narrator" in sp_doc and "Host: 2 lines" in sp_doc
    notes = mp.template("podcast_notes", p, "chapter:c1")
    assert "In this episode\n0:00 Cold open\n0:08 The call" in notes
    assert "Speakers\n" in notes
    summary = mp.template("podcast_summary", p, "chapter:c1")
    assert "By the end of this episode you'll know who drove it." in summary   # F.6's promise
    assert "Walt remembers the night the truck left." in summary


def test_titles_description_tags_thumbnail_and_pinned_comment(tmp_path):
    _, p = _project(tmp_path, "video_series")
    titles = mp.template("video_titles", p, "chapter:c1")
    assert titles.startswith("1. Cold Case\n2. Cold Case | Night Shift #1")
    assert "[A title in your own words" in titles
    desc = mp.template("video_description", p, "chapter:c1")
    assert "Video 1 of Night Shift." in desc and "Chapters\n0:00 Cold open" in desc
    tags = mp.template("video_tags", p, "chapter:c1")
    assert tags.startswith("cold case, night shift") and len(tags) <= mp.TAG_CHARS
    assert "lamps" in tags                                       # said again and again
    assert mp.template("video_thumbnail", p, "chapter:c1").startswith("1. COLD CASE")
    pinned = mp.template("video_pinned", p, "chapter:c1")
    assert "Subscribe so you don't miss it." in pinned and "Next: “The Pier”." in pinned


def test_corrected_timestamps_are_used_in_the_description(tmp_path):
    """F.10: once the video exists, the times are corrected by hand; the
    description then uses the writer's times."""
    _, p = _project(tmp_path, "video_series")
    made = mp.template("video_timestamps", p, "chapter:c1")
    store.put_draft(p, "chapter:c1", "video_timestamps", made, "template")
    store.set_text(p, "chapter:c1", "video_timestamps", "0:00 Cold open\n0:12 The call\n"
                                                       "1:30 What happened next")
    desc = mp.template("video_description", p, "chapter:c1")
    assert "0:12 The call" in desc and "1:30 What happened next" in desc


# ── Where it is kept ────────────────────────────────────────────────────

def test_per_chapter_and_per_manuscript_beside_the_novel_documents(tmp_path):
    path, p = _project(tmp_path)
    store.put_draft(p, None, "synopsis", "A Novel-era synopsis.", "writer")
    store.put_draft(p, "chapter:c1", "podcast_summary", "Episode one.", "template")
    store.put_draft(p, "main", "podcast_summary", "The season.", "template")
    data = json.loads(store.path_for(p).read_text(encoding="utf-8"))
    assert data["chapters"]["c1"]["podcast_summary"]["text"] == "Episode one."
    assert data["manuscripts"]["main"]["podcast_summary"]["text"] == "The season."
    assert data["manuscripts"]["main"]["synopsis"]["text"] == "A Novel-era synopsis."
    assert store.text(p, "chapter:c1", "podcast_summary") == "Episode one."
    assert store.text(p, "chapter:c2", "podcast_summary") == ""
    assert "submission" not in path.name and not path.exists()     # never in the project file
    # A kind change hides them and keeps them; the Novel's are still there.
    pk.set_kind(p, "novel")
    assert store.text(p, None, "synopsis") == "A Novel-era synopsis."
    assert json.loads(store.path_for(p).read_text())["chapters"]["c1"]


def test_a_novel_package_writes_nothing_new_and_an_older_app_keeps_the_new_keys(tmp_path):
    """The submission file of a Novel is as 9.3 wrote it; one with F.11's
    keys keeps them through the Novel's (older) code path."""
    _, p = _project(tmp_path, "novel")
    old = {"format_version": 1, "someday": {"kept": True}, "manuscripts": {"main": {
        "synopsis": {"text": "Mine.", "generated": "", "source": "writer", "versions": []},
        "query": {"text": "Dear Ada,", "versions": [], "to": {"name": "Ada"}},
        "comps": {"chosen": ["Dracula — Bram Stoker"], "own": ""}}}}
    store.path_for(p).write_text(json.dumps(old), encoding="utf-8")
    before = store.path_for(p).read_bytes()
    for kind in ("synopsis", "query", "blurb"):
        store.document(p, None, kind)
    store.comps(p, None)
    assert store.path_for(p).read_bytes() == before                  # reading writes nothing
    store.set_text(p, None, "blurb", "A blurb.")
    data = json.loads(store.path_for(p).read_text())
    assert "chapters" not in data and data["someday"] == {"kept": True}
    # A file a newer app wrote (F.11's keys) is kept by every write.
    data["chapters"] = {"c1": {"video_titles": {"text": "1. Cold Case", "versions": []}}}
    store.path_for(p).write_text(json.dumps(data), encoding="utf-8")
    store.set_text(p, None, "synopsis", "Mine, again.")
    again = json.loads(store.path_for(p).read_text())
    assert again["chapters"]["c1"]["video_titles"]["text"] == "1. Cold Case"


def test_a_moved_chapters_package_follows_a_new_id(tmp_path):
    _, p = _project(tmp_path)
    store.put_draft(p, "chapter:c1", "podcast_summary", "Episode one.", "template")
    assert store.copy_chapters(p, [("c1", "c9")]) is True
    assert store.text(p, "chapter:c9", "podcast_summary") == "Episode one."
    store.set_text(p, "chapter:c9", "podcast_summary", "Edited at the new id.")
    assert store.copy_chapters(p, [("c1", "c9")]) is None              # never written over
    assert store.text(p, "chapter:c9", "podcast_summary") == "Edited at the new id."
    assert store.copy_chapters(p, [("zz", "yy")]) is None


def test_facts_follow_the_script_until_the_writer_changes_them(tmp_path, app, monkeypatch):
    w, p = _tab(tmp_path, app, monkeypatch, "video_series")
    view = _open(w, app, "video_timestamps")
    first = store.document(p, view.scope, "video_timestamps")
    assert first["text"].startswith("0:00 Cold open")
    # The script changes: an untouched document follows it, no version added.
    ch = p.manuscript.chapters[0]
    ch.content = ch.content.replace("## The call", "## The phone call")
    view.show_document("video_timestamps")
    doc = store.document(p, view.scope, "video_timestamps")
    assert "The phone call" in doc["text"] and doc["versions"] == []
    # Corrected by hand: never refilled without being asked; the status says so.
    view.editor.setPlainText("0:00 Cold open\n0:20 The phone call\n2:00 What happened next")
    view.flush()
    ch.content = ch.content.replace("## The phone call", "## The call again")
    view.show_document("video_cues")
    _settle(app)
    view.show_document("video_timestamps")
    doc = store.document(p, view.scope, "video_timestamps")
    assert "0:20 The phone call" in doc["text"]
    assert "The script has changed since" in view.status.text()
    # Asked (the button): read again, the writer's times kept.
    view.draft()
    _settle(app)
    doc = store.document(p, view.scope, "video_timestamps")
    assert "The call again" in doc["text"]
    assert any("0:20 The phone call" in v["text"] for v in doc["versions"])
    w.close()


# ── With a model (fakes only) ────────────────────────────────────────────

class _Fake:
    model = "fake-model"

    def __init__(self, reply, local=False):
        self.reply, self.prompts, self.locked = reply, [], []
        self.compact_prompts = local

    def generate_text(self, prompt, system=None, max_tokens=0, temperature=0.0):
        from src.ai.mlx_utils import MLX_GENERATE_LOCK
        self.prompts.append((prompt, system))
        held = {}

        def probe():
            got = MLX_GENERATE_LOCK.acquire(blocking=False)
            held["free"] = got
            if got:
                MLX_GENERATE_LOCK.release()
        t = threading.Thread(target=probe)
        t.start()
        t.join()
        self.locked.append(not held["free"])
        return self.reply


def test_the_model_drafts_from_the_script_and_the_facts_stay_the_apps(tmp_path):
    _, p = _project(tmp_path)
    fake = _Fake("Walt spent thirty years on the pier. Tonight he tells us why nobody "
                 "listened when the truck left.\n\n- The night of the truck\n- The call")
    got = mp.draft(fake, "podcast_notes", p, "chapter:c1")
    prompt, system = fake.prompts[0]
    assert "THE SCRIPT, as it is heard" in prompt and "I told them twice" in prompt
    heard = prompt.split("THE SCRIPT, as it is heard", 1)[1].split("\n\n", 1)[0]
    assert "B-ROLL" not in heard and "WALT:" not in heard       # cues and labels not heard
    assert "This project is a podcast" in prompt                 # the kind's line (F.1)
    assert "never invent" in system and "podcast episode" in system
    t = got["text"]
    assert t.startswith("Walt spent thirty years")
    assert "In this episode\n0:00 Cold open" in t and "Speakers\n" in t   # the app's facts
    assert got["model"] == "fake-model"


def test_the_model_never_writes_the_facts_and_local_models_wait_their_turn(tmp_path):
    _, p = _project(tmp_path, "video_series")
    fake = _Fake("anything at all " * 10)
    for doc in mp.FACTS & set(mp.docs(p)):
        with pytest.raises(RuntimeError):
            mp.draft(fake, doc, p, "chapter:c1")
    assert fake.prompts == []
    local = _Fake("night shift, cold case, harbour, pier, truck, walt, lamps", local=True)
    got = mp.draft(local, "video_tags", p, "chapter:c1")
    assert local.locked == [True] and got["text"].startswith("night shift, cold case")
    assert len(local.prompts[0][0]) < len(_prompt_for(p))       # a compact prompt
    with pytest.raises(RuntimeError):
        mp.draft(_Fake("Error generating text: offline"), "video_description", p, "chapter:c1")
    with pytest.raises(RuntimeError):
        mp.draft(_Fake("Too short."), "video_description", p, "chapter:c1")


def _prompt_for(p):
    cloud = _Fake("night shift, cold case, harbour, pier, truck, walt, lamps")
    mp.draft(cloud, "video_tags", p, "chapter:c1")
    return cloud.prompts[0][0]


# ── The Publishing tab ───────────────────────────────────────────────────

@pytest.fixture
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def _settle(app):
    from src.ui import background
    for _ in range(6):
        background.wait_all(10000)
        app.processEvents()


def _tab(tmp_path, app, monkeypatch, kind="podcast", model=False):
    from src.ui import submission_package_view as spv
    from src.ui.agent_manager_widget import AgentManagerWidget
    monkeypatch.setattr(spv, "ai_available", lambda: model)
    _path, p = _project(tmp_path, kind)
    w = AgentManagerWidget()
    w.load_data(p.agent_contacts)
    w.set_project(p)
    w.resize(1024, 600)
    w.show()
    return w, p


def _open(w, app, doc=None):
    w.agent_list.setCurrentRow(0)
    _settle(app)
    view = w.package_view
    if doc:
        view.doc_pick.setCurrentIndex(view.doc_pick.findData(doc))
        _settle(app)
    return view


def test_a_podcast_sees_its_own_package_in_the_same_place(tmp_path, app, monkeypatch):
    w, p = _tab(tmp_path, app, monkeypatch, "podcast")
    assert w.agent_list.item(0).text() == "📦 Podcast package"
    view = _open(w, app)
    assert view.title_label.text() == "Podcast package"
    assert [view.doc_pick.itemData(i) for i in range(view.doc_pick.count())] == \
        list(mp.DOCS["podcast"])
    assert view.part_pick.isVisibleTo(w) and not view.scope_pick.isVisibleTo(w)
    assert [view.part_pick.itemText(i) for i in range(view.part_pick.count())] == \
        ["Night Shift: whole season", "1. Cold Case", "2. The Pier"]
    assert view.scope == "chapter:c1"                             # the first episode
    assert "Cold Case" in view.editor.toPlainText()               # filled in, no model
    assert view.draft_btn.text() == "✍ Fill in from the script"
    assert "about" in view.status.text() and "Night Shift.submission.json" in view.status.text()
    # Another part, another document; the first is kept.
    view.part_pick.setCurrentIndex(0)
    _settle(app)
    assert view.scope == "main" and "Night Shift" in view.editor.toPlainText()
    assert store.text(p, "chapter:c1", "podcast_title").startswith("1. Cold Case")
    w.close()


def test_the_model_drafts_off_the_gui_thread_and_keeps_the_earlier_text(tmp_path, app,
                                                                       monkeypatch):
    from src.ai import word_suggest
    w, p = _tab(tmp_path, app, monkeypatch, "video_series", model=True)
    threads = []

    class Fake(_Fake):
        def generate_text(self, *a, **k):
            threads.append(threading.current_thread())
            return super().generate_text(*a, **k)
    monkeypatch.setattr(word_suggest, "get_llm",
                        lambda: Fake("Walt kept the pier lamps for thirty years. " * 3))
    view = _open(w, app, "video_description")                    # the template fills it first
    assert view.draft_btn.text() == "✍ Draft in my voice"
    view.editor.setPlainText("My own description.")
    view.flush()
    view.draft()
    _settle(app)
    assert threads and threading.main_thread() not in threads
    doc = store.document(p, "chapter:c1", "video_description")
    assert doc["source"] == "model" and doc["text"].startswith("Walt kept the pier lamps")
    assert "Chapters\n0:00 Cold open" in doc["text"]
    assert "My own description." in [v["text"] for v in doc["versions"]]
    # A fact of the script: the button reads it again, the model's entry is off.
    view.doc_pick.setCurrentIndex(view.doc_pick.findData("video_cues"))
    _settle(app)
    assert view.draft_btn.text() == "✍ Fill in from the script"
    view._menu_state()
    assert not view.act_model.isEnabled()
    n = len(threads)
    view.draft()
    _settle(app)
    assert len(threads) == n                                     # no model call
    w.close()


def test_a_novel_shows_the_submission_package_as_before(tmp_path, app, monkeypatch):
    w, p = _tab(tmp_path, app, monkeypatch, "novel")
    assert w.agent_list.item(0).text() == "📦 Submission package"
    assert w.agent_list.item(0).toolTip() == \
        "Synopsis, query letter, blurb, and readers and comparable titles"
    view = _open(w, app)
    assert view.title_label.text() == "Submission package"
    assert [view.doc_pick.itemText(i) for i in range(view.doc_pick.count())] == \
        ["Synopsis", "Query letter", "Blurb", "Readers and comps"]
    assert not view.part_pick.isVisibleTo(w)
    assert view.scope is None and view.draft_btn.text() == "✍ Fill in from the story"
    assert view.act_template.text() == "Fill in from the story (no model)"
    data = json.loads(store.path_for(p).read_text())
    assert "chapters" not in data and list(data["manuscripts"]["main"]) == ["synopsis"]
    # Changing the kind and back: the same screen, both packages kept.
    pk.set_kind(p, "podcast")
    view.hide()
    view.show()
    _settle(app)
    assert view.title_label.text() == "Podcast package" and view.kind == "podcast_title"
    pk.set_kind(p, "novel")
    view.hide()
    view.show()
    _settle(app)
    assert view.title_label.text() == "Submission package" and view.kind == "synopsis"
    assert view.doc_pick.count() == 4 and not view.part_pick.isVisibleTo(w)
    assert store.text(p, None, "synopsis").strip()
    w.close()


def test_exporting_one_document_and_the_whole_package(tmp_path, app, monkeypatch):
    w, p = _tab(tmp_path, app, monkeypatch, "podcast")
    view = _open(w, app, "podcast_transcript")
    out = tmp_path / "out"
    out.mkdir()
    assert view.export(everything=False, path=str(out / "transcript.txt"), fmt="txt")
    one = (out / "transcript.txt").read_text(encoding="utf-8")
    assert "WALT: I told them twice." in one and "B-ROLL" not in one
    assert view.export(everything=True, path=str(out / "package.docx"), fmt="docx")
    from docx import Document
    doc = Document(str(out / "package.docx"))
    text = "\n".join(par.text for par in doc.paragraphs)
    assert "Night Shift: Cold Case" in text and "Episode title" in text
    assert "Transcript" in text and "Summary" not in text       # only documents with text
    w.close()


# ── The Export menu: Script and Transcript in Publisher Ready's place ────

def _menu():
    from PyQt6.QtGui import QAction
    from PyQt6.QtWidgets import QMenu
    menu = QMenu()
    act = QAction("Export &Publisher Ready", menu)
    menu.addAction(act)
    return menu, act


@pytest.mark.parametrize("kind,text", [("video_series", "Export &Script"),
                                       ("podcast", "Export &Transcript"),
                                       ("novel", "Export &Publisher Ready"),
                                       ("journalism", "Export &Article")])     # F.12
def test_the_kinds_export_takes_publisher_readys_place(tmp_path, app, kind, text):
    from src.ui import script_export_ui as seu
    _, p = _project(tmp_path, kind)
    menu, act = _menu()
    seu.relabel(act, p)
    assert act.text() == text and len(menu.actions()) == 1
    assert seu.takes(p, "publisher") == (kind != "novel")
    assert not seu.takes(p, "kindle") and not seu.takes(p, "docx")
    pk.set_kind(p, "novel")                                      # back: as it was
    seu.relabel(act, p)
    assert act.text() == "Export &Publisher Ready" and act.toolTip() in ("", "Export Publisher Ready")


def test_the_script_keeps_cues_and_the_transcript_leaves_them_out(tmp_path, app):
    from src.ui import script_export_ui as seu

    class Main:
        def __init__(self, project):
            self.current_project = project

        def _collect_project_data(self):
            pass
    _, p = _project(tmp_path, "video_series")
    script = tmp_path / "script.txt"
    assert seu.export(Main(p), path=str(script), fmt="txt")
    s = script.read_text(encoding="utf-8")
    assert "[B-ROLL: the pier at night, rain]" in s and "WALT: I told them twice." in s
    pk.set_kind(p, "podcast")
    tr = tmp_path / "transcript.docx"
    assert seu.export(Main(p), path=str(tr), fmt="docx")
    from docx import Document
    t = "\n".join(par.text for par in Document(str(tr)).paragraphs)
    assert "WALT: I told them twice." in t and "B-ROLL" not in t and "MUSIC" not in t
    assert p.manuscript.chapters[0].content == SCRIPT                # the script unchanged


def test_a_compilation_transcript_has_a_page_per_season(tmp_path):
    from src.export import compilation
    from src.models.project import Subproject
    _, p = _project(tmp_path, "podcast")
    sub = Subproject(id="s2", name="Season 2", manuscript=Manuscript(title="Season 2"))
    sub.manuscript.chapters = [Chapter(id="s2c1", number=1, title="Return",
                                       content="HOST: We're back. [MUSIC: sting]\nHOST: " + SAY)]
    p.subprojects.append(sub)
    comp = compilation.build(p, [None, "s2"], "Night Shift", "Show", {})
    out = tmp_path / "all.txt"
    assert se.export(p, comp, str(out), "txt", se.TRANSCRIPT)
    t = out.read_text(encoding="utf-8")
    assert "Season 2" in t and "HOST: We're back." in t and "sting" not in t


# ── Rule 11: a Novel from before ─────────────────────────────────────────

def test_a_novel_from_before_opens_shows_its_package_and_saves_unchanged(app, monkeypatch):
    from test_project_compat import _v1_project_dir
    import src.models.project as model
    from src.ui import submission_package_view as spv
    from src.ui.agent_manager_widget import AgentManagerWidget

    class Frozen(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime(2026, 11, 27, 9, 0, 0)
    monkeypatch.setattr(model, "datetime", Frozen)
    monkeypatch.setattr(spv, "ai_available", lambda: False)
    d, path = _v1_project_dir()
    try:
        p = WriterProject.load_project(str(path))
        p.save_project(str(path))
        first = path.read_bytes()
        old = {"format_version": 1, "manuscripts": {"main": {"synopsis": {
            "text": "My synopsis.", "generated": "", "source": "writer", "versions": []}}}}
        store.path_for(p).write_text(json.dumps(old, indent=2), encoding="utf-8")
        drafts = store.path_for(p).read_bytes()
        p = WriterProject.load_project(str(path))
        w = AgentManagerWidget()
        w.load_data(p.agent_contacts)
        w.set_project(p)
        w.show()
        assert w.agent_list.item(0).text() == "📦 Submission package"
        w.agent_list.setCurrentRow(0)
        _settle(app)
        view = w.package_view
        assert view.editor.toPlainText() == "My synopsis." and view.doc_pick.count() == 4
        view.hide()
        view.show()
        _settle(app)
        w.close()
        assert store.path_for(p).read_bytes() == drafts            # nothing refilled or added
        menu, act = _menu()
        from src.ui import script_export_ui as seu
        seu.relabel(act, p)
        assert act.text() == "Export &Publisher Ready" and not seu.takes(p, "publisher")
        p.save_project(str(path))
        assert path.read_bytes() == first
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_the_main_windows_publisher_ready_writes_the_kinds_export(tmp_path, app, monkeypatch):
    """The Export menu's entry and the toolbar's Export (both call
    ``_export_manuscript("publisher")``): a Podcast's Transcript, a Novel's
    Publisher Ready as before."""
    from PyQt6.QtWidgets import QFileDialog, QWidget
    from src.ui import notify
    from src.ui.main_window import MainWindow
    out = tmp_path / "Night Shift - Transcript.docx"
    monkeypatch.setattr(QFileDialog, "getSaveFileName",
                        staticmethod(lambda *a, **k: (str(out), "Word (*.docx)")))
    monkeypatch.setattr(notify, "done", lambda *a, **k: None)
    _, p = _project(tmp_path, "podcast")
    win = QWidget()
    win.current_project = p
    win._collect_project_data = lambda: None
    MainWindow._export_manuscript(win, "publisher")
    from docx import Document
    t = "\n".join(par.text for par in Document(str(out)).paragraphs)
    assert "WALT: I told them twice." in t and "B-ROLL" not in t
    called = []
    from src.export.manuscript_exporter import ManuscriptExporter
    monkeypatch.setattr(ManuscriptExporter, "export_publisher_ready",
                        lambda self, path, **k: called.append(k.get("kind")) or True)
    monkeypatch.setattr(ManuscriptExporter, "get_manuscript_statistics",
                        lambda self: {"total_chapters": 2, "total_words": 1, "estimated_pages": 1})
    pk.set_kind(p, "novel")
    MainWindow._export_manuscript(win, "publisher")
    assert called == ["Novel"]                                   # Publisher Ready, as before


def test_another_project_never_gets_the_text_on_screen(tmp_path, app, monkeypatch):
    """Found while building F.11 (9.3's view): opening the package, or
    switching project, stored the editor's old text (empty on first open)
    over the newly shown document's. Now only the document the editor holds
    is stored."""
    from src.ui.submission_package_view import PackageView
    monkeypatch.setattr("src.ui.submission_package_view.ai_available", lambda: False)
    a_dir, b_dir = tmp_path / "a", tmp_path / "b"
    a_dir.mkdir()
    b_dir.mkdir()
    _, a = _project(a_dir, "novel")
    _, b = _project(b_dir, "novel")
    store.put_draft(a, None, "synopsis", "A's own synopsis.", "writer")
    store.put_draft(b, None, "synopsis", "B's own synopsis.", "writer")
    view = PackageView()
    view.set_project(a)
    assert view.editor.toPlainText() == "A's own synopsis."
    view.set_project(b)
    _settle(app)
    assert view.editor.toPlainText() == "B's own synopsis."
    assert store.text(a, None, "synopsis") == "A's own synopsis."
    assert store.text(b, None, "synopsis") == "B's own synopsis."
    view.close()


def test_a_package_follows_its_chapter_through_an_id_clash_and_undo(tmp_path):
    """D.10's move: a video's package is kept by chapter id, so it stays with
    the chapter; on an id clash it is copied to the new id, and Undo puts
    the file back as it was."""
    from src.data import chapter_move as cm
    path = tmp_path / "Saga.writerproj"
    p = WriterProject(name="Saga", manuscript=Manuscript(title="Main"))
    p.manuscript.chapters = [Chapter(id=f"m{i}", number=i, title=f"Video {i}",
                                     content=f"HOST: Video {i}. " + SAY) for i in (1, 2)]
    fall = p.create_subproject("The Fall")
    fall.manuscript.chapters = [Chapter(id="m2", number=1, title="Clash", content="Text.")]
    p._normalize_manuscript_roots()
    pk.set_kind(p, "video_series")
    p.save_project(str(path))
    store.put_draft(p, "chapter:m2", "video_titles", "1. Video 2", "template")
    before = store.path_for(p).read_bytes()
    r = cm.move_chapters(p, [(None, "m2")], fall.id, project_file=str(path))
    new = r.moved[0].chapter_id
    assert new != "m2"
    assert store.text(p, store.chapter_scope(new), "video_titles") == "1. Video 2"
    cm.undo(p, r, project_file=str(path))
    assert store.path_for(p).read_bytes() == before
