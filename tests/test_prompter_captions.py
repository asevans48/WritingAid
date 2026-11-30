"""G.4: teleprompter text and captions, in Export Script / Export Transcript.

Read from the script with F.4's one parser (``src/data/prompter.py``),
written by ``src/export/prompter_export.py``, offered as more types in the
save box (``script_export.save_types``). No model anywhere; nothing stored.
"""

import os
import re
import shutil
import sys
from datetime import datetime
from html.parser import HTMLParser
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).parent))     # test_project_compat

from src.data import prompter as pr
from src.data import runtime
from src.data import safe_store
from src.data import script_marks as sm
from src.export import prompter_export as pe
from src.export import script_export as se
from src.models import project_kind as pk
from src.models.project import Chapter, Character, Manuscript, WriterProject

SCRIPT = ("## Cold open\n"
          "NARRATOR: Nobody saw the truck leave the pier that night, not one person on "
          "the whole long waterfront, and nobody asked why.\n"
          "[B-ROLL: the pier at night, rain]\n"
          "[TEXT: Pier 9, 2:14 a.m.]\n"
          "WALT: I told them twice. [MUSIC: low drone fades in] Nobody wrote it down.\n"
          "\n"
          "* * *\n"
          "## The call\n"
          "HOST: Welcome back. [AD BREAK: sponsor, 1:30] The call log tells a different "
          "story. [GFX: map of the coast]\n"
          "[SOUND: a phone rings]\n"
          "[NOTE: check the date with Walt]\n"
          "HOST: Here is what it says.\n"
          "[AD BREAK]\n")
SECOND = "HOST: The pier was quiet. Walt Hensley was not.\n"
ONE_VOICE = "## Intro\nSo here we are, at the end of the line. [MUSIC: sting]\nAnd then nothing.\n"


@pytest.fixture(autouse=True)
def _quiet(monkeypatch):
    safe_store._reset_for_tests()
    pk.set_current(None)
    yield
    pk.set_current(None)


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def _project(tmp_path, kind="video_series", text=SCRIPT, second=SECOND):
    p = WriterProject(name="Night Shift", manuscript=Manuscript(title="Night Shift"))
    p.project_path = str(tmp_path / "Night Shift.writerproj")
    p.characters = [Character(id="w", name="Walt Hensley", character_type="major")]
    for n, t, body in ((1, "Cold Case", text), (2, "The Pier", second)):
        ch = Chapter(id=f"c{n}", number=n, title=t, folder_root=p.manuscript.folder_root)
        ch.content = body
        ch.word_count = len(body.split())
        p.manuscript.chapters.append(ch)
    pk.set_kind(p, kind)
    return p


class _Main:
    def __init__(self, project):
        self.current_project = project

    def _collect_project_data(self):
        pass


_LABEL = re.compile(r"^(NARRATOR|WALT|HOST):$")


def _said(p, *texts):
    return " ".join(sm.spoken_text(p, t) for t in texts).split()


# ── Captions files, read back ──────────────────────────────────────────

_TIME = re.compile(r"^(\d\d):(\d\d):(\d\d)[,.](\d{3}) --> (\d\d):(\d\d):(\d\d)[,.](\d{3})$")


def _secs(h, m, s, ms):
    return int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000


def _parse(body, vtt=False):
    """[(start, end, [lines])], strictly: a number line (.srt), a time line,
    then the text up to a blank line."""
    blocks = body.strip("\n").split("\n\n")
    if vtt:
        assert blocks[0] == "WEBVTT"
        blocks = [b for b in blocks[1:] if not b.startswith("NOTE ")]
    out = []
    for i, b in enumerate(blocks, 1):
        lines = b.split("\n")
        if not vtt:
            assert lines.pop(0) == str(i)
        m = _TIME.match(lines.pop(0))
        assert m, b
        g = m.groups()
        out.append((_secs(*g[:4]), _secs(*g[4:]), lines))
        assert lines and all(ln.strip() for ln in lines)
    return out


def _words_of(caps):
    out = []
    for _s, _e, lines in caps:
        words = " ".join(lines).split()
        if words and _LABEL.match(words[0]):
            words = words[1:]
        out += words
    return out


@pytest.mark.parametrize("kind", ["video_series", "podcast"])
def test_captions_parse_rise_never_overlap_and_end_with_the_minutes(tmp_path, kind):
    p = _project(tmp_path, kind)
    ch = p.manuscript.chapters[:1]
    for fmt in ("srt", "vtt"):
        body = pe.caption_text(p, ch, fmt)
        caps = _parse(body, vtt=fmt == "vtt")
        assert _words_of(caps) == _said(p, SCRIPT)                   # every word once, in order
        assert "B-roll" not in body and "Cold open" not in body and "[" not in body
        for (s1, e1, l1), (s2, _e2, _l2) in zip(caps, caps[1:]):
            assert s1 < e1 <= s2                                      # rise, never overlap
        assert all(len(l1) <= 2 and all(len(x) <= pr.CAPTION_WIDTH for x in l1)
                   for _s, _e, l1 in caps)
        total = sm.seconds_at(p, SCRIPT)                              # F.3's minutes + breaks
        last = caps[-1][1] - caps[-1][0]
        assert abs(caps[-1][1] - total) <= last + 1
    vtt = pe.caption_text(p, ch, "vtt")
    assert "NOTE Estimated times" in vtt and "for a draft or a rehearsal" in vtt
    assert ("recording" if kind == "podcast" else "video") in pr.estimate_note(p)


def test_captions_follow_the_pace_and_a_timed_break(tmp_path):
    p = _project(tmp_path)
    caps = pr.captions(p, [SCRIPT])
    runtime.set_pace(p, 120)
    slow = pr.captions(p, [SCRIPT])
    assert slow[-1].end > caps[-1].end
    # The 1:30 sponsor break moves the words after it on by 90 seconds.
    after = next(c for c in caps if c.text.startswith("The call log"))
    before = next(c for c in caps if "Welcome back." in c.text)
    words_before = len(_said(p, SCRIPT[:SCRIPT.index("[AD BREAK: sponsor")]))
    runtime.set_pace(p, 150)
    assert after.start == pytest.approx(words_before * 60 / 150 + 90, abs=0.01)
    assert after.start - before.end >= 89
    # A script with no timed break: the end is F.3's minutes.
    plain = SCRIPT.replace("[AD BREAK: sponsor, 1:30]", "[AD BREAK: sponsor]")
    caps = pr.captions(p, [plain])
    assert caps[-1].end - (caps[-1].end - caps[-1].start) <= runtime.seconds(
        p, sm.spoken_words(p, plain)) <= caps[-1].end + 1


def test_a_caption_never_runs_over_a_speaker_or_a_paragraph(tmp_path):
    p = _project(tmp_path)
    caps = pr.captions(p, [SCRIPT])
    texts = [c.text.replace("\n", " ") for c in caps]
    assert texts[0].startswith("NARRATOR: Nobody saw")
    walt = next(i for i, t in enumerate(texts) if t.startswith("WALT:"))
    assert texts[walt] == "WALT: I told them twice."                  # a sentence; then music
    assert not any("HOST:" in t and "WALT" in t for t in texts)
    assert sum(t.startswith("HOST:") for t in texts) == 1              # one name per turn
    one = _project(tmp_path, "podcast", ONE_VOICE)
    assert not any(":" in c.text for c in pr.captions(one, [ONE_VOICE]))   # one voice: no names


def test_a_season_runs_on(tmp_path):
    p = _project(tmp_path, "podcast")
    one = pr.captions(p, [SCRIPT])
    both = pr.captions(p, [SCRIPT, SECOND])
    assert both[:len(one)][0].start == one[0].start
    nxt = both[len(one)]
    assert nxt.start == pytest.approx(len(_said(p, SCRIPT)) * 0.4 + 90, abs=0.01)
    assert _words_of(_parse(pr.to_srt(both))) == _said(p, SCRIPT, SECOND)


# ── The teleprompter ───────────────────────────────────────────────────

def test_the_teleprompter_is_what_is_said_in_short_lines(tmp_path):
    p = _project(tmp_path, "podcast")
    rows = pr.prompter_rows(p, SCRIPT)
    words = [w for what, t in rows if what == pr.LINE for w in t.split()]
    assert words == _said(p, SCRIPT)                                   # every word once
    assert all(len(t) <= pr.PROMPTER_WIDTH for what, t in rows if what == pr.LINE)
    lines = pr.prompter_lines(p, SCRIPT)
    assert lines[0] == "NARRATOR"                                      # names in capitals
    assert lines[1].startswith("Nobody saw")
    # Broken at sentence and clause ends.
    assert "I told them twice." in lines and "Nobody wrote it down." in lines
    assert any(ln.endswith("night,") for ln in lines)
    # A blank line at each paragraph; the name only when it changes.
    i = lines.index("WALT")
    assert lines[i - 1] == ""
    assert lines.count("HOST") == 1
    assert "PAUSE" not in " ".join(lines).upper() and "[" not in " ".join(lines)
    assert "Cold open" not in lines and "The call" not in lines
    paused = pr.prompter_lines(p, SCRIPT, pauses=True)
    # The music, the sponsor break, the sound and the last ad break; not the
    # B-roll, the on-screen text, the graphic or the note.
    assert paused.count(pr.PAUSE) == 4
    assert [w for w in " ".join(paused).split() if w != pr.PAUSE] == \
        [w for w in " ".join(lines).split()]
    one = _project(tmp_path, "video_series", ONE_VOICE)
    assert pr.prompter_lines(one, ONE_VOICE)[0].startswith("So here we are")   # no name


def test_say_it_as_on_the_teleprompter_not_in_the_captions(tmp_path):
    from src.data import people_timeline as pt
    p = _project(tmp_path, "podcast")
    pk.set_true_story(p, True)
    pt.set_person(p, "w", say_as="Wawlt Hen-slee")
    assert pt.person(p, "w").get("say_as") == "Wawlt Hen-slee"
    said = " ".join(pr.prompter_lines(p, SECOND))
    assert "Wawlt Hen-slee was not." in said and "Hensley" not in said
    caps = " ".join(c.text for c in pr.captions(p, [SECOND]))
    assert "Walt Hensley was not." in caps.replace("\n", " ")
    assert sm.aloud(p, SECOND).strip().endswith("Wawlt Hen-slee was not.")   # aloud as before


def test_the_web_page_is_large_type_on_dark_with_the_pauses_behind_a_tick(tmp_path):
    p = _project(tmp_path)
    page = pe.to_html(p, p.manuscript.chapters[:1], "Cold Case")

    class Read(HTMLParser):
        def __init__(self):
            super().__init__()
            self.rows, self._cls = [], None

        def handle_starttag(self, tag, attrs):
            self._cls = dict(attrs).get("class") if tag == "p" else None

        def handle_data(self, data):
            if self._cls:
                self.rows.append((self._cls, data))
                self._cls = None
    r = Read()
    r.feed(page)
    assert [w for c, t in r.rows if c == "l" for w in t.split()] == _said(p, SCRIPT)
    assert [t for c, t in r.rows if c == "who"] == ["NARRATOR", "WALT", "HOST"]
    assert [t for c, t in r.rows if c == "pause"] == [pr.PAUSE] * 4
    assert "background:#000" in page and 'id="pauses"' in page
    assert "#pauses:not(:checked)~main .pause{display:none}" in page
    assert "<title>Cold Case</title>" in page and "B-ROLL" not in page


# ── Export Script / Export Transcript ──────────────────────────────────

def test_the_save_box_offers_the_new_types_after_the_old(tmp_path):
    for what in (se.SCRIPT, se.TRANSCRIPT):
        labels = [t[0] for t in se.save_types(what)]
        old = ["Word (*.docx)"] + ([se.WITH_SHOTS] if what == se.SCRIPT else []) + \
            ["Plain text (*.txt)", "Rich Text (*.rtf)", "OpenDocument (*.odt)"]
        assert labels[:len(old)] == old                                 # as before
        assert labels[len(old):] == [v[0] for v in pe.FORMATS.values()]
        assert "Captions, estimated times (*.srt)" in labels
    assert [se.extension(k) for k in pe.FORMATS] == ["txt", "txt", "html", "srt", "vtt"]


@pytest.mark.parametrize("kind", ["video_series", "podcast"])
def test_export_writes_each_new_format_and_changes_nothing(tmp_path, app, monkeypatch, kind):
    from src.ui import notify
    from src.ui import script_export_ui as seu
    said = []
    monkeypatch.setattr(notify, "_notify", lambda parent, title, text, *a: said.append(text))
    p = _project(tmp_path, kind)
    before = [c.content for c in p.manuscript.chapters]
    for fmt in pe.FORMATS:
        out = tmp_path / f"out-{fmt}"
        assert seu.export(_Main(p), path=str(out), fmt=fmt)
        written = Path(f"{out}.{se.extension(fmt)}")
        body = written.read_text(encoding="utf-8")
        assert "B-ROLL" not in body and "## " not in body and "Cold open" not in body
        if fmt in pe.CAPTIONS:
            caps = _parse(body, vtt=fmt == "vtt")
            assert _words_of(caps) == _said(p, SCRIPT, SECOND)          # both parts, run on
            assert "Estimated times" in said[-1]
        else:
            assert "=== Cold Case ===" in body or fmt == "prompter_html"
            assert "Teleprompter exported." in said[-1]
    assert [c.content for c in p.manuscript.chapters] == before          # the scripts unchanged
    typed = tmp_path / "typed.srt"                                       # a typed name picks it
    assert seu.export(_Main(p), path=str(typed))
    assert typed.read_text(encoding="utf-8").startswith("1\n00:00:00,000 --> ")
    plain = tmp_path / "plain.txt"                                       # the old text export
    assert seu.export(_Main(p), path=str(plain), fmt="txt")
    assert "B-ROLL" in plain.read_text(encoding="utf-8") or kind == "podcast"


def test_a_novel_has_no_such_export(tmp_path):
    """A Novel keeps Publisher Ready (no Script, no new types); an article
    keeps its own export, which never writes these formats."""
    from src.ui import script_export_ui as seu
    p = _project(tmp_path, "novel")
    assert not pr.applies(p) and se.entry(p) is None and not seu.takes(p, "publisher")
    for kind in ("journalism", "editorial_series"):
        p = _project(tmp_path, kind)
        assert not pr.applies(p) and se.entry(p) == se.ARTICLE
        assert not se.export(p, p.manuscript, str(tmp_path / "x.srt"), "srt", se.ARTICLE)
        assert not (tmp_path / "x.srt").exists()


# ── Rule 11: nothing changes ───────────────────────────────────────────

def _files(folder):
    return {str(f.relative_to(folder)): f.read_bytes()
            for f in sorted(Path(folder).rglob("*")) if f.is_file()}


@pytest.mark.parametrize("kind", list(pk.ORDER))
def test_a_project_of_each_kind_is_unchanged_byte_for_byte(app, tmp_path, kind, monkeypatch):
    import src.models.project as model
    from src.ui import notify
    from src.ui import script_export_ui as seu
    monkeypatch.setattr(notify, "_notify", lambda *a, **k: None)

    class Frozen(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime(2026, 11, 28, 9, 0, 0)
    monkeypatch.setattr(model, "datetime", Frozen)
    folder = tmp_path / "p"
    folder.mkdir()
    out = tmp_path / "out"
    out.mkdir()
    p = _project(folder, kind)
    p._normalize_manuscript_roots()
    p.save_project(p.project_path)
    path = p.project_path

    def round_trip():
        q = WriterProject.load_project(path)
        pk.set_current(q)
        if se.entry(q) in (se.SCRIPT, se.TRANSCRIPT):
            for fmt in pe.FORMATS:
                assert seu.export(_Main(q), path=str(out / fmt), fmt=fmt)
        q.save_project(path)
        pk.set_current(None)
    round_trip()
    before = _files(folder)
    round_trip()
    assert _files(folder) == before
    assert not any("submission" in k for k in before)


def test_a_novel_from_before_opens_and_saves_byte_for_byte(app, monkeypatch):
    from test_project_compat import _v1_project_dir
    import src.models.project as model

    class Frozen(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime(2026, 11, 28, 9, 0, 0)
    monkeypatch.setattr(model, "datetime", Frozen)
    d, path = _v1_project_dir()
    try:
        def round_trip():
            q = WriterProject.load_project(str(path))
            pk.set_current(q)
            assert se.entry(q) is None                                  # Publisher Ready, as before
            text = q.manuscript.chapters[0].content or ""
            assert pr.paragraphs(q, text)[0] is not None
            q.save_project(str(path))
            pk.set_current(None)
            return q
        round_trip()
        first = path.read_bytes()
        chapters = {f: f.read_bytes() for f in d.rglob("*.md")}
        q = round_trip()
        assert path.read_bytes() == first
        assert {f: f.read_bytes() for f in d.rglob("*.md")} == chapters
        assert not pk.kind_path(q).exists()
    finally:
        shutil.rmtree(d, ignore_errors=True)
