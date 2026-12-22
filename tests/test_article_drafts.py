"""Z.8: headlines suggested, and a pitch (``src/ai/article_drafts.py``,
``src/ui/article_drafts_ui.py``, the Article package's call lines).

Written first; run in the test round (phase Z: built first, tested after).
Invented text; fake models only; ``tmp_path``."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT / "scripts"))

from src.ai import article_drafts as ad  # noqa: E402
from src.ai import article_package as ap  # noqa: E402
from src.ai import media_package as mp  # noqa: E402
from src.data import part_forms as pf  # noqa: E402
from src.data import safe_store  # noqa: E402
from src.data import submission_store as store  # noqa: E402
from src.data import title_variants as tv  # noqa: E402
from src.models import project_kind as pk  # noqa: E402
from src.models.project import Chapter, Manuscript, StoryEvent, WriterProject  # noqa: E402

C1 = "chapter:c1"
BASELINE = ROOT / "docs" / "publishing" / "fits_baseline.json"
ARTICLE = ("Harlow Bay council voted 6-3 on Monday to close the Elm Street library, the "
           "town's only public building open after six.\n\n"
           "“We found out from the agenda,” said Rosa Lindqvist, who runs the reading group.\n\n"
           + "The meeting ran late and the public seats were full. " * 20)
REACH = "555 0134"
NOTES = "PRIVATE-NOTE met her at the bakery"


@pytest.fixture(autouse=True)
def _quiet(monkeypatch):
    from src.ai import readiness as rd
    monkeypatch.setattr(rd.Scanner, "_languagetool_ready", staticmethod(lambda: False))
    from src.utils.proofing import LanguageToolEngine
    monkeypatch.setattr(LanguageToolEngine, "ensure_started", lambda self: False)
    from src.ui import notify
    for name in ("done", "empty", "notice"):
        monkeypatch.setattr(notify, name, lambda *a, **k: None)
    import src.data.writer_contact as wc
    monkeypatch.setattr(wc, "load", lambda config=None: {"name": "Ann Writer", "phone": "",
                                                         "email": "", "address": ""})
    monkeypatch.setattr(ap, "today", lambda: "21 December 2026")
    monkeypatch.setattr("src.ui.submission_package_view.ai_available", lambda: False)
    safe_store._reset_for_tests()
    pk.forget()
    yield
    pk.set_current(None)
    pk.forget()


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def _project(tmp_path, kind="journalism", form="news", text=ARTICLE, nut=""):
    p = WriterProject(name="Harlow Bay", manuscript=Manuscript(title="Harlow Bay"))
    p.project_path = str(tmp_path / f"{kind}.writerproj")
    for n, body in enumerate((text, "A second piece."), 1):
        ch = Chapter(id=f"c{n}", number=n, title=f"Library {n}",
                     folder_root=p.manuscript.folder_root)
        ch.content = body
        ch.word_count = len(body.split())
        p.manuscript.chapters.append(ch)
    if kind != "novel":
        pk.set_kind(p, kind)
    pk.set_current(p)
    if form and kind != "novel":
        pf.set_form(p, "c1", form)
    if nut:
        p.manuscript.chapters[0].planning.events = [
            StoryEvent(id="e1", text="Beat 2: Nut graf", description=nut, order=1)]
    return p


class Fake:
    """A drafting model that answers with ``reply`` and keeps what it was sent."""

    model = "fake-writer"

    def __init__(self, reply):
        self.reply = reply
        self.prompts, self.systems = [], []

    def generate_text(self, prompt, system="", **k):
        self.prompts.append(prompt)
        self.systems.append(system)
        return self.reply


FIVE = ("1. Harlow Bay votes to close Elm Street library\n"
        "2) Council shuts the town's late-night library\n"
        "- Library vote: 6-3 to close\n"
        "• Elm Street library to close after council vote\n"
        "* Readers lose Harlow Bay's only evening building\n"
        "6. A sixth that is never added")


# ── Headlines: read, added under the writer's own ───────────────────────

def test_a_numbered_or_bulleted_reply_is_read_line_by_line_at_most_five():
    got = ad.parse_headlines("Here are five headlines:\n" + FIVE)
    assert got == ["Harlow Bay votes to close Elm Street library",
                   "Council shuts the town's late-night library",
                   "Library vote: 6-3 to close",
                   "Elm Street library to close after council vote",
                   "Readers lose Harlow Bay's only evening building"]
    assert ad.parse_headlines("") == [] and ad.parse_headlines("Headlines:\n\n") == []


def test_suggestions_go_under_the_writers_lines_which_stay_word_for_word():
    mine = "1. Library 1\n2. My own: the vote nobody saw coming"
    new = ad.add_under(mine, ["Council shuts library", "My own: the vote nobody saw coming",
                              "A headline far too long for any front page of any newspaper "
                              "anywhere in the world"])
    assert new.startswith(mine + "\n")
    assert tv.variants(ap.HEADLINE, new)[:2] == tv.variants(ap.HEADLINE, mine)
    assert new.count("the vote nobody saw coming") == 1          # one already there: not again
    long = tv.variants(ap.HEADLINE, new)[-1]
    assert long.startswith("A headline far too long")             # kept, over the limit
    assert "over)" in tv.length_line(ap.HEADLINE, long)          # and shows its length
    assert ad.add_under(mine, []) == mine


def test_an_empty_reply_adds_nothing_and_raises(tmp_path):
    p = _project(tmp_path)
    with pytest.raises(RuntimeError, match="no headlines"):
        ad.suggest(Fake(""), p, C1)
    with pytest.raises(RuntimeError) as e:
        ad.suggest(None, p, C1)
    assert str(e.value) == ad.NO_MODEL and "Settings" in ad.NO_MODEL


def test_the_headline_request_holds_the_opening_the_standfirst_and_the_form(tmp_path):
    p = _project(tmp_path)
    store.set_text(p, C1, ap.STANDFIRST, "The town loses its only evening room.")
    fake = Fake(FIVE)
    got = ad.suggest(fake, p, C1)
    assert len(got["headlines"]) == ad.HEADLINES and got["model"] == "fake-writer"
    prompt = fake.prompts[0]
    assert pf.says(p, p.manuscript.chapters[0]) in prompt
    assert "The town loses its only evening room." in prompt
    opening = prompt.split("OPENING:\n", 1)[1].split("\n\n", 1)[0]
    assert len(opening.replace(" …", "").split()) <= tv.OPENING_WORDS
    assert prompt.rstrip().endswith(ad.HEADLINE_FORMAT)
    assert str(ad.headline_limit()) in fake.systems[0]


def test_a_suggested_headline_holding_a_figure_the_article_does_not_is_marked(tmp_path):
    p = _project(tmp_path)
    line = ad.not_in_line("Council closes library to save $4 million", ARTICLE)
    assert line.startswith("Not in the article:") and "$4 million" in line
    assert ad.not_in_line("Harlow Bay votes 6-3 to close Elm Street library", ARTICLE) == ""


# ── The pitch ───────────────────────────────────────────────────────────

def test_the_pitchs_template_has_the_five_prompts(tmp_path):
    p = _project(tmp_path)
    doc = ad.pitch_doc(mp.part(p, C1))
    for prompt in (ad.STORY_PROMPT, ad.WHY_NOW_PROMPT, ad.HAVE_PROMPT, ad.WHY_ME_PROMPT,
                   ad.WHEN_PROMPT):
        assert prompt in doc
    assert "400 to 800 words, a news story" in doc                # the form's length


def test_draft_fills_three_and_leaves_what_i_have_and_why_me(tmp_path):
    p = _project(tmp_path, nut="The library is the only public room open after six.")
    fake = Fake("STORY: Harlow Bay is closing the Elm Street library after a 6-3 vote.\n"
                "WHY NOW: The doors shut next month and the reading group has nowhere to go.")
    got = ad.draft_pitch(fake, p, C1)
    text = got["text"]
    assert "Harlow Bay is closing the Elm Street library" in text
    assert "The doors shut next month" in text
    assert ad.STORY_PROMPT not in text and ad.WHY_NOW_PROMPT not in text
    assert ad.HAVE_PROMPT in text and ad.WHY_ME_PROMPT in text
    assert "Length and filing:" in text
    assert len(text.split()) <= ad.PITCH_MOST + len(ad.HAVE_PROMPT.split()) \
        + len(ad.WHY_ME_PROMPT.split())
    assert "only public room open after six" in fake.prompts[0]        # the Nut graf card
    with pytest.raises(RuntimeError):
        ad.draft_pitch(Fake("Sure, here is a pitch."), p, C1)          # unreadable: unchanged
    with pytest.raises(RuntimeError):
        ad.draft_pitch(None, p, C1)


def test_a_pitch_the_writer_typed_is_never_lost_to_a_draft(tmp_path):
    """The standfirst's way: a new draft keeps the earlier text as an
    earlier version (the brief said "asks first"; the package keeps it)."""
    p = _project(tmp_path)
    mine = "Pitch: my own words, typed by me."
    store.set_text(p, C1, ap.PITCH, mine)
    got = store.put_draft(p, C1, ap.PITCH, "Pitch: the model's.", "model", model="fake")
    assert got["kept"]
    assert any(mine in (v.get("text") or "")
               for v in store.document(p, C1, ap.PITCH).get("versions") or [])


def test_a_pitch_is_for_one_part_never_the_whole_series(tmp_path):
    p = _project(tmp_path)
    assert ad.offered(mp.part(p, C1))
    assert not ad.offered(mp.part(p, None))
    with pytest.raises(RuntimeError):
        ad.draft_pitch(Fake("STORY: x\nWHY NOW: y"), p, None)


# ── Private stays private ───────────────────────────────────────────────

def test_nothing_private_is_in_either_request_or_the_pitch(tmp_path):
    from src.data import sources_store
    p = _project(tmp_path, text=f"Jo Marsh, reached at {REACH}, said the vote was rushed.\n\n"
                 + ARTICLE)                          # typed into the opening, which is sent
    sources_store.add(p, "Jo Marsh", notes=NOTES, reach=REACH, on_record=False)
    sources_store.add(p, "Rosa Lindqvist", notes="another PRIVATE-NOTE", reach="rosa@x.test")
    fake = Fake(FIVE)
    ad.suggest(fake, p, C1)
    pitch = Fake("STORY: The library closes.\nWHY NOW: Next month.")
    got = ad.draft_pitch(pitch, p, C1)
    for sent in fake.prompts + pitch.prompts + [got["text"], ad.pitch_doc(mp.part(p, C1))]:
        for secret in (REACH, "PRIVATE-NOTE", "rosa@x.test", "Jo Marsh"):
            assert secret not in sent, (secret, sent[:200])


# ── The fit, the other kinds ────────────────────────────────────────────

def test_both_requests_are_in_the_sweep_and_nothing_is_added_to_the_baseline():
    src = (ROOT / "tests" / "fits" / "tasks.py").read_text(encoding="utf-8")
    assert "article package: headlines" in src and "article package: pitch" in src
    assert json.loads(BASELINE.read_text(encoding="utf-8")) == {}


@pytest.mark.parametrize("kind", ["video_series", "podcast", "novel"])
def test_other_kinds_packages_are_the_same_documents_as_before(tmp_path, kind):
    from types import SimpleNamespace
    from src.ui import article_drafts_ui as adu
    p = _project(tmp_path, kind=kind, form=None)
    view = SimpleNamespace(project=p, scope=C1)
    base = ("a", "b")
    assert adu.docs(view, base) == base and not adu.offered(view)


# ── Z.19: the house rules, each request its own switch ──────────────────

SWITCHES = ("rules_headlines", "rules_pitch", "rules_abstract")
PITCH_REPLY = ("STORY: Harlow Bay is closing the Elm Street library after a 6-3 vote.\n"
               "WHY NOW: The doors shut next month and the reading group has nowhere to go.")


def _switches(monkeypatch, on=()):
    """Every Z.19 switch off but ``on`` (the rest of OFF as it is)."""
    from src.ai import prompt_mends as pm
    monkeypatch.setattr(pm, "OFF", (set(pm.OFF) | set(SWITCHES)) - set(on))


def _send(which, p):
    if which == "headlines":
        fake = Fake(FIVE)
        got = ad.suggest(fake, p, C1)["headlines"]
    else:
        fake = Fake(PITCH_REPLY)
        got = ad.draft_pitch(fake, p, C1)["text"]
    return fake, got


TODAY = {"headlines": lambda: ad.HEADLINE_SYSTEM.replace("{limit}", str(ad.headline_limit())),
         "pitch": lambda: ad.PITCH_SYSTEM}
OWN = {"headlines": "rules_headlines", "pitch": "rules_pitch"}


@pytest.mark.parametrize("which", ["headlines", "pitch"])
def test_with_its_own_switch_off_the_request_is_letter_for_letter_as_before(tmp_path,
                                                                            monkeypatch, which):
    """Every other Z.19 switch on: a call line that named the wrong switch
    would carry the house rules here."""
    p = _project(tmp_path, nut="The library is the only public room open after six.")
    _switches(monkeypatch)
    before, _ = _send(which, p)
    _switches(monkeypatch, on=[s for s in SWITCHES if s != OWN[which]])
    after, _ = _send(which, p)
    assert before.systems[0] == after.systems[0] == TODAY[which]()
    assert before.prompts == after.prompts


@pytest.mark.parametrize("which", ["headlines", "pitch"])
def test_with_its_switch_on_the_house_rules_come_once_after_the_instructions(tmp_path,
                                                                            monkeypatch, which):
    from src.ai import prompt_standard
    p = _project(tmp_path, nut="The library is the only public room open after six.")
    _switches(monkeypatch, on=[OWN[which]])
    fake, _ = _send(which, p)
    system, prompt = fake.systems[0], fake.prompts[0]
    assert (system + prompt).count(prompt_standard.HEAD) == 1
    assert system.startswith(TODAY[which]())                        # the instructions first
    assert system.index(prompt_standard.HEAD) > len(TODAY[which]()) - 1
    fmt = ad.HEADLINE_FORMAT if which == "headlines" else ad.PITCH_FORMAT
    assert prompt.rstrip().endswith(fmt)                            # the task's own words last


@pytest.mark.parametrize("which", ["headlines", "pitch"])
def test_a_reply_in_the_apps_format_is_read_the_same_with_the_rules_on(tmp_path, monkeypatch,
                                                                       which):
    p = _project(tmp_path, nut="The library is the only public room open after six.")
    _switches(monkeypatch)
    _f, off = _send(which, p)
    _switches(monkeypatch, on=[OWN[which]])
    _f, on = _send(which, p)
    assert off == on and off


@pytest.mark.parametrize("on", [False, True])
def test_the_planted_private_values_are_in_neither_request_off_or_on(tmp_path, monkeypatch, on):
    from src.data import sources_store
    p = _project(tmp_path, text=f"Jo Marsh, reached at {REACH}, said the vote was rushed.\n\n"
                 + ARTICLE, nut="The library is the only public room open after six.")
    sources_store.add(p, "Jo Marsh", notes=NOTES, reach=REACH, on_record=False)
    sources_store.add(p, "Rosa Lindqvist", notes="another PRIVATE-NOTE", reach="rosa@x.test")
    _switches(monkeypatch, on=SWITCHES if on else ())
    for which in ("headlines", "pitch"):
        fake, _ = _send(which, p)
        sent = "\n".join(fake.prompts + fake.systems)
        for secret in (REACH, "PRIVATE-NOTE", "rosa@x.test", "Jo Marsh"):
            assert secret not in sent, (which, on, secret)


@pytest.mark.parametrize("kind", ["journalism", "editorial_series"])
def test_the_house_rules_say_no_novels_words_to_an_article(tmp_path, monkeypatch, kind):
    from src.ai import prompt_standard
    p = _project(tmp_path, kind=kind, form="op_ed",
                 nut="The library is the only public room open after six.")
    _switches(monkeypatch, on=SWITCHES)
    for which in ("headlines", "pitch"):
        fake, _ = _send(which, p)
        rules = fake.systems[0].split(prompt_standard.HEAD, 1)[1].lower()
        for word in ("chapter", "novel", "manuscript", "book"):
            assert word not in rules, (kind, which, word)


# ── On screen ───────────────────────────────────────────────────────────

def _settle(app):
    from src.ui import background
    for _ in range(6):
        background.wait_all(10000)
        app.processEvents()


def _package(app, p, part=C1, doc=None):
    from src.ui.agent_manager_widget import AgentManagerWidget
    w = AgentManagerWidget()
    w.load_data(p.agent_contacts)
    w.set_project(p)
    w.resize(1024, 600)
    w.show()
    w.agent_list.setCurrentRow(0)
    _settle(app)
    view = w.package_view
    view.part_pick.setCurrentIndex(view.part_pick.findData(part))
    if doc:
        view.doc_pick.setCurrentIndex(view.doc_pick.findData(doc))
    _settle(app)
    return w, view


def test_pitch_is_in_the_list_for_a_part_and_suggest_lands_under_yours(app, tmp_path,
                                                                     monkeypatch):
    from PyQt6.QtWidgets import QMessageBox
    from src.ai import word_suggest
    from src.ui import article_drafts_ui as adu
    monkeypatch.setattr(QMessageBox, "exec", lambda *a, **k: pytest.fail("a box was shown"))
    monkeypatch.setattr("src.ui.submission_package_view.ai_available", lambda: True)
    fake = Fake(FIVE)
    monkeypatch.setattr(word_suggest, "get_llm", lambda *a, **k: fake)
    p = _project(tmp_path)
    w, view = _package(app, p)
    try:
        items = [view.doc_pick.itemData(i) for i in range(view.doc_pick.count())]
        assert items[-1] == ap.PITCH
        view.editor.setPlainText("1. Library 1\n2. My own headline")
        part = view.variants_part
        part.refresh()
        assert adu.SUGGEST in part.variants.text()
        assert adu.suggest(part)
        _settle(app)
        text = store.text(p, C1, ap.HEADLINE)
        assert text.startswith("1. Library 1\n2. My own headline\n")
        assert "headlines suggested by the model (fake-writer), under yours" in view.status.text()
        assert "suggested by the model" in part.variants.text()
        assert not adu.is_suggested(part, "My own headline")
        # an empty reply: nothing added, said in the status line, no box
        fake.reply = ""
        before = store.text(p, C1, ap.HEADLINE)
        assert adu.suggest(part)
        _settle(app)
        assert store.text(p, C1, ap.HEADLINE) == before
        assert adu.EMPTY in view.status.text()
        # the whole series: no Pitch
        view.part_pick.setCurrentIndex(0 if view.part_pick.itemData(0) != C1 else 1)
        _settle(app)
        if view.scope is None or store.chapter_of(view.scope) is None:
            assert ap.PITCH not in [view.doc_pick.itemData(i)
                                    for i in range(view.doc_pick.count())]
    finally:
        w.close()


def test_with_no_model_suggest_says_which_setting(app, tmp_path):
    from src.ui import article_drafts_ui as adu
    p = _project(tmp_path)
    w, view = _package(app, p)
    try:
        before = store.text(p, C1, ap.HEADLINE)
        view.editor.setPlainText("1. Library 1")
        part = view.variants_part
        part.refresh()
        assert not adu.suggest(part)
        assert ad.NO_MODEL in view.status.text()
        # Nothing changes: the stored lines are as they were, the typed line is
        # still in the page (the page's own save keeps it, as always).
        assert store.text(p, C1, ap.HEADLINE) == before
        assert view.editor.toPlainText() == "1. Library 1"
    finally:
        w.close()
