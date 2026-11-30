"""G.13: a voice for each format.

In a project whose manuscripts are of more than one kind, the writer's
voice is read per kind (written, spoken, article), and every "in my voice"
action is handed the voice of the manuscript it works on. A project with
one voice reads, stores and keys its voice exactly as before.
"""

import dataclasses
import json
import os
import sys
from datetime import datetime
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from src.ai import format_voice as fv
from src.ai import voice_profile as vp
from src.ai import writer_voice as wv
from src.data import script_marks as sm
from src.models import project_kind as pk
from src.models.project import Chapter, WriterProject

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import kind_samples as ks  # noqa: E402

NOVEL = "\n\n".join([
    "Mara crossed the square before the lamps were lit, and she kept her collar up "
    "against the wind that came off the harbour in long cold sheets.",
    "The bakery had closed early. She stood at its window a long while, watching her "
    "own reflection fade as the light went out of the street behind her.",
    "Somewhere a bell rang twice. She counted the seconds after it, as her father had "
    "taught her, and walked on when the counting stopped meaning anything.",
    "The old boathouse leaned toward the water as if it were listening for something "
    "that had been promised to it years before and never delivered.",
] * 3)
HOST_LINES = [
    "HOST: We're back tonight, and I'm telling you this one because it matters to me.",
    "HOST: I've read the call log twice now. It doesn't add up, and you'll hear why.",
    "HOST: So here's the thing. Nobody called the harbour office that night. Nobody.",
    "HOST: I'm not saying it's a cover-up. I'm saying somebody's lying to us tonight.",
    "HOST: Stick with me. We'll get to the tape after the break, I promise you that.",
    "HOST: That's what we know. It's not much, but it's more than they'd like.",
]
GUEST_LINES = [
    "GUEST: Zebras gallop across the moonlit savanna whenever distant thunder rolls.",
    "GUEST: Zebras gather by the watering hole and stamp their striped hooves.",
]
SCRIPT = "\n".join(["## Cold open", "[MUSIC: low drone fades in]"] + HOST_LINES[:2]
                   + GUEST_LINES + HOST_LINES[2:] + ["[AD BREAK]", "## The call"]
                   + HOST_LINES * 3)
REPLY = ("VOICE: Close, urgent, talking straight to the listener.\n"
         "STYLE: Short spoken sentences with contractions.\n"
         "HABIT: Repeats \"tonight\" as a drumbeat.\nHABIT: Fragments.")


class FakeLLM:
    model = "fake-cloud-model"

    def __init__(self, reply=None):
        self.reply, self.calls = reply, []

    def generate_text(self, prompt, system_prompt="", **kw):
        self.calls.append(prompt)
        if self.reply is not None:
            return self.reply
        return ("A tight draft written for the test, long enough to be used as the "
                "package's text, about the harbour, the call log and the night the "
                "truck left the pier with nobody watching it go.")


@pytest.fixture(autouse=True)
def _clean(monkeypatch):
    monkeypatch.setattr(vp, "ai_enabled", lambda: True)
    pk.set_current(None)
    yield
    pk.set_current(None)
    pk.forget()


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def _hybrid(tmp_path, season_text=SCRIPT):
    """The harness's hybrid sample (a Novel with a podcast season and a
    video series) with enough text in each to read a voice."""
    p = ks.build_hybrid(tmp_path / "hybrid")
    for ch in p.manuscript.chapters:
        ch.content = NOVEL
    for sp in p.subprojects:
        for ch in sp.manuscript.chapters:
            ch.content = season_text
    p.save_project(p.project_path)
    return p


def _old_voice(p, chapter=None, text="", selection=""):
    """``project_voice`` as it was before G.13."""
    pp = p.prose_profile
    targets = {"Voice": pp.voice, "Style": pp.style, "Tone": pp.tone, "Notes": pp.notes}
    sample = sm.for_speech(p, wv.manuscript_sample(p, chapter, text))
    voice = wv.analyze_writer_voice(sample, selection=selection, stated_targets=targets)
    return vp.attach_cached(voice, p, vp.scope_of_chapter(p, chapter))


def _files(folder):
    return {str(f): f.read_bytes() for f in Path(folder).rglob("*")
            if f.is_file() and not f.name.startswith("backup_")}


# ── A project with one voice: as before ────────────────────────────────

@pytest.mark.parametrize("kind", list(pk.ORDER))
def test_a_one_kind_project_reads_stores_and_keys_its_voice_as_before(tmp_path, kind):
    p = ks.build(kind, tmp_path / kind)
    for ch in p.manuscript.chapters:
        ch.content = SCRIPT if sm.draws(kind) else NOVEL
    p.save_project(p.project_path)
    assert not fv.several(p) and not fv.applies(p)
    if sm.draws(kind):
        assert fv.offered(p)                       # offered, but off to start
    ch = p.manuscript.chapters[0]
    for args in ((None, "", ""), (ch, ch.content, ch.content[40:90])):
        new = wv.project_voice(p, *args[:2], selection=args[2])
        assert dataclasses.asdict(new) == dataclasses.asdict(_old_voice(p, *args))
        assert new.voice_name == "" and fv.note(new) == ""
        assert "This is the author's" not in new.to_prompt()

    # The model's reading: the same sample, the same key, the same entry.
    sample = vp.voice_sample(p, None)
    import src.ai.format_voice as mod
    real = mod.reading_text
    mod.reading_text = lambda *a: (_ for _ in ()).throw(AssertionError("not used"))
    try:
        assert vp.voice_sample(p, None) == sample  # the G.13 hook is never reached
    finally:
        mod.reading_text = real
    llm = FakeLLM(REPLY)
    vp.ensure(wv.project_voice(p), p, None, llm)
    entry = vp.cached(p, None)
    assert entry["sample"] == vp.sample_key(sample) and len(llm.calls) == 1
    before = _files(tmp_path / kind)
    vp.ensure(wv.project_voice(p), p, None, llm)   # cached: no call, nothing written
    assert len(llm.calls) == 1 and _files(tmp_path / kind) == before
    stored = json.loads(pk.kind_path(p).read_text()) if pk.kind_path(p).exists() else {}
    assert "voice_speaker" not in stored


def test_projects_of_each_kind_open_and_save_unchanged(tmp_path, app, monkeypatch):
    import src.models.project as model

    class Frozen(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime(2026, 11, 28, 9, 0, 0)
    monkeypatch.setattr(model, "datetime", Frozen)          # the save's own time
    from src.ui.prose_profile_widget import ProseProfileWidget
    for kind in pk.ORDER:
        path = Path(ks.build(kind, tmp_path / kind).project_path)
        q = WriterProject.load_project(str(path))
        q.save_project(str(path))                           # as the app saves it
        before = _files(path.parent)
        q = WriterProject.load_project(str(path))
        w = ProseProfileWidget()
        w.set_project(q)
        w.show()
        app.processEvents()
        assert w.voice_row.isVisible() == sm.draws(kind), kind   # scripts: a speaker offered
        if kind == "novel":
            assert not w.voice_row.isVisibleTo(w)                 # a Novel: no new row
        wv.project_voice(q, q.manuscript.chapters[0], q.manuscript.chapters[0].content)
        w.close()
        q.save_project(str(path))
        assert _files(path.parent) == before, kind


# ── A hybrid project: a voice for each kind ────────────────────────────

def test_a_hybrid_has_two_voices_each_from_its_own_manuscripts(tmp_path):
    p = _hybrid(tmp_path)
    season = p.subprojects[0].id
    assert fv.several(p) and fv.applies(p)
    assert fv.families(p) == {fv.WRITTEN: [None], fv.SPOKEN: [s.id for s in p.subprojects]}
    written = wv.project_voice(p, scope=None)
    spoken = wv.project_voice(p, scope=season)
    assert written.voice_name == "written voice" and spoken.voice_name == "spoken voice"
    assert written.voice_from == [None]
    assert spoken.voice_from == [s.id for s in p.subprojects]
    assert all(e in NOVEL for e in written.exemplars)
    assert spoken.exemplars and not any(e in NOVEL for e in spoken.exemplars)
    assert not any("HOST" in e or "[" in e for e in spoken.exemplars)   # what is said
    assert written.tense == "past" and spoken.contractions_per_100_words > 3
    assert written.contractions_per_100_words < 1
    assert "This is the author's spoken voice" in spoken.to_prompt()
    # A chapter says which manuscript it is in, whatever is open.
    p.activate_subproject(None)
    ep = p.subprojects[0].manuscript.chapters[0]
    assert wv.project_voice(p, ep, ep.content).voice_name == "spoken voice"
    p.activate_subproject(season)
    assert wv.project_voice(p).voice_name == "spoken voice"          # the open one
    assert wv.project_voice(p, p.get_main_manuscript().chapters[0]).voice_name == "written voice"


def test_each_action_is_handed_its_manuscripts_voice(tmp_path):
    from src.ai import media_package as mp
    from src.ai import submission_package as sp
    p = _hybrid(tmp_path)
    season = p.subprojects[0]
    p.activate_subproject(season.id)
    llm = FakeLLM()
    got = mp.draft(llm, "podcast_notes", p, "chapter:" + season.manuscript.chapters[0].id)
    prompt = llm.calls[-1]
    assert "spoken voice" in prompt and "tonight" in prompt
    assert "bakery" not in prompt and "boathouse" not in prompt        # not the novel's
    assert got["voice"] == "In your spoken voice."
    p.activate_subproject(None)
    got = sp.draft(llm, "blurb", p, None)
    prompt = llm.calls[-1]
    assert "This is the author's written voice." in prompt
    assert "HOST" not in prompt and "We're back tonight" not in prompt
    assert got["voice"] == "In your written voice."

    # The Critique's Voice section says which voice it read.
    class Section:
        summary = "Voice diagnostics: …"
    s = Section()
    vp.note_on_section(wv.project_voice(p, scope=season.id), s)
    assert s.summary.startswith("In your spoken voice.")


def test_a_one_kind_draft_is_told_nothing_new(tmp_path):
    from src.ai import submission_package as sp
    p = ks.build("novel", tmp_path / "n")
    for ch in p.manuscript.chapters:
        ch.content = NOVEL
    got = sp.draft(FakeLLM(), "blurb", p, None)
    assert set(got) == {"text", "model", "fit"}


def test_a_kind_with_too_little_text_says_so_and_uses_the_projects_voice(tmp_path):
    p = _hybrid(tmp_path, season_text="HOST: Hello.\n")
    season = p.subprojects[0].id
    v = wv.project_voice(p, scope=season)
    assert v.voice_name == "written voice" and v.has_measurements
    assert v.voice_note.startswith("Too little said in your spoken voice yet (")
    assert v.voice_note.endswith("so your written voice (the project's) is used.")
    assert fv.note(v) == v.voice_note
    assert fv.summary(p, fv.SPOKEN).count("Too little said") == 1


def test_the_models_reading_of_a_script_is_of_what_is_said(tmp_path):
    p = _hybrid(tmp_path)
    season = p.subprojects[0].id
    one = ks.build("novel", tmp_path / "one")
    for ch in one.manuscript.chapters:
        ch.content = NOVEL
    one.save_project(one.project_path)
    assert vp.voice_sample(p, None) == vp.voice_sample(one, None)   # the novel's: as before
    said = vp.voice_sample(p, season)
    assert said and "HOST:" not in said and "[MUSIC" not in said and "## " not in said
    llm = FakeLLM(REPLY)
    vp.ensure(wv.project_voice(p, scope=season), p, season, llm)
    assert vp.cached(p, season)["voice"].startswith("Close, urgent")
    assert wv.project_voice(p, scope=season).ai_voice.startswith("Close, urgent")
    assert not wv.project_voice(p, scope=None).has_ai_reading        # the novel has none yet


# ── A speaker's voice ──────────────────────────────────────────────────

def test_the_spoken_voice_can_be_read_for_one_speaker(tmp_path):
    p = _hybrid(tmp_path)
    season = p.subprojects[0].id
    assert fv.speakers(p)[:2] == ["HOST", "GUEST"] and fv.offered(p)
    assert fv.speaker(p) is None
    assert "Zebras" in fv.sample(p, fv.SPOKEN)[0]
    before = json.loads(pk.kind_path(p).read_text())
    assert fv.set_speaker(p, "Host")
    assert json.loads(pk.kind_path(p).read_text())["voice_speaker"] == "HOST"
    host = wv.project_voice(p, scope=season)
    assert host.voice_name == "spoken voice (Host)"
    assert host.exemplars and "Zebras" not in fv.sample(p, fv.SPOKEN, who="HOST")[0]
    assert "Zebras" not in vp.voice_sample(p, season)
    assert wv.project_voice(p, scope=None).voice_name == "written voice"   # prose: untouched
    assert fv.set_speaker(p, None)
    assert json.loads(pk.kind_path(p).read_text()) == before

    fv.set_speaker(p, "Narrator")                    # too little: every speaker, said so
    v = wv.project_voice(p, scope=season)
    assert v.voice_name == "spoken voice" and v.voice_note.startswith("Too little said by Narrator")


def test_a_speaker_chosen_in_a_one_kind_podcast(tmp_path):
    p = ks.build("podcast", tmp_path / "pod")
    for ch in p.manuscript.chapters:
        ch.content = SCRIPT
    p.save_project(p.project_path)
    assert not fv.applies(p)
    fv.set_speaker(p, "HOST")
    assert fv.applies(p)
    v = wv.project_voice(p)
    assert v.voice_name == "spoken voice (Host)" and fv.note(v) == "In your spoken voice (Host)."
    assert not any("Zebras" in e for e in v.exemplars)


def test_an_unsaved_project_keeps_no_speaker():
    from src.models.project import Manuscript
    p = WriterProject(name="Loose", manuscript=Manuscript(title="Loose"))
    assert fv.set_speaker(p, "HOST") is False and fv.speaker(p) is None


# ── The Prose Profile's Voice row ──────────────────────────────────────

def test_the_voice_row(tmp_path, app):
    from src.ui.prose_profile_widget import ProseProfileWidget
    novel = ks.build("novel", tmp_path / "n")
    w = ProseProfileWidget()
    w.set_project(novel)
    w.show()
    app.processEvents()
    assert not w.voice_row.isVisible()                    # a Novel: as before

    p = _hybrid(tmp_path)
    p.activate_subproject(p.subprojects[0].id)
    w.set_project(p)
    app.processEvents()
    row = w.voice_row
    assert row.isVisible() and row.which.isVisible()
    assert [row.which.itemText(i) for i in range(row.which.count())] == [
        "Written · Novel", "Spoken · Podcast, Video series"]
    assert row.family() == fv.SPOKEN                       # the open manuscript's
    assert row.speaker.isVisible()
    assert [row.speaker.itemText(i) for i in range(row.speaker.count())][:3] == [
        "Every speaker", "Host", "Guest"]
    assert "Used for “The Fall” and “Night Shift: the series”." in row.summary_label.text()
    assert "words said" in row.summary_label.text()
    row.which.setCurrentIndex(0)
    assert not row.speaker.isVisible() and "words written" in row.summary_label.text()
    assert "Used for “Night Shift”." in row.summary_label.text()
    row.which.setCurrentIndex(1)
    row.speaker.setCurrentIndex(1)
    assert fv.speaker(p) == "HOST"
    row.speaker.setCurrentIndex(0)
    assert fv.speaker(p) is None
    w.close()


def test_the_safety_check_names_the_speaker(tmp_path):
    import check_project_safety as cps
    p = _hybrid(tmp_path)
    fv.set_speaker(p, "HOST")
    lines, problems = cps.check_side_files(p, {}, {}, Path(p.project_path).parent)
    assert any(line == "voice: the spoken voice read for HOST" for line in lines)
