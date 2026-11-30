"""Before anything goes online (piece L.6).

What counts as the writer's own machines; Keep this project on my own
machines (a side file, only when ticked); an online model never asked for a
kept project (the model at home instead, said, or the plain result); a
server's stand-in never online (section 3 (d)); the whole-book run's line on
an online model; the editorial letter asked once; and a project from before
unchanged. Fake models and a stand-in server on 127.0.0.1 only: nothing is
sent anywhere else, no model is loaded, and the writer's box is never
called.
"""

import json
import shutil
import sys
from pathlib import Path
from types import SimpleNamespace as NS

import pytest

from src.ai import own_machines as om
from src.ai import task_model, task_server
from src.ai.llm_client import LLMClient as RealLLMClient, LLMProvider
from src.models import project_kind as pk

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from test_any_task_on_any_model import (CLOUD, HOME_TOO, Built, FakeServer,  # noqa: E402,F401
                                        _closed_port, _set, ai, built, cfg, notices, server)

GEMMA = "mlx-community/gemma-4-12b-it-4bit"


@pytest.fixture(autouse=True)
def _no_project():
    pk.set_current(None)
    om._LAST[0] = None
    yield
    pk.set_current(None)
    om._LAST[0] = None


@pytest.fixture
def project(tmp_path):
    """A project open in the main window, not kept (no side file)."""
    p = NS(name="Teller County", project_path=str(tmp_path / "Teller County.writerproj"))
    pk.set_current(p)
    return p


@pytest.fixture
def kept(project):
    assert om.set_kept(project, True)
    return project


@pytest.fixture
def qapp():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def _asked(made):
    return [b for b in made if b.asked]


def _side(project) -> Path:
    return Path(project.project_path).with_name("Teller County.private.json")


# ── What counts as my own machines ───────────────────────────────────

@pytest.mark.parametrize("url,home", [
    ("http://127.0.0.1:8000", True), ("localhost:4000", True), ("http://[::1]:80/v1", True),
    ("192.168.1.50", True), ("http://10.0.0.50:4000/v1", True), ("172.16.0.9", True),
    ("172.31.255.1", True), ("http://acemagic-ai.local:8000", True), ("http://box:8000", True),
    ("169.254.3.4", True), ("http://[fd00::5]:8080", True),
    ("172.32.0.1", False), ("203.0.113.9", False), ("https://api.anthropic.com", False),
    ("http://8.8.8.8:4000", False), ("box.example.com", False), ("", False)])
def test_what_counts_as_my_own_machines(url, home):
    assert om.is_home_address(url) is home


def test_where_a_model_runs():
    assert om.where(Built(provider=LLMProvider.CLAUDE)) == om.ONLINE
    assert om.where(Built(provider=LLMProvider.GEMINI)) == om.ONLINE
    assert om.where(Built(provider=LLMProvider.HUGGINGFACE)) == om.ONLINE
    assert om.where(Built(provider=LLMProvider.MLX_LOCAL)) == om.DEVICE
    assert om.where(task_server.TaskServerClient("http://10.0.0.50:4000")) == om.HOME
    assert om.where(task_server.TaskServerClient("http://127.0.0.1:9")) == om.HOME
    public = task_server.TaskServerClient("http://203.0.113.9:4000")
    assert om.where(public) == om.ONLINE and om.name_of(public) == "the server at 203.0.113.9"
    assert om.name_of(Built(provider=LLMProvider.CLAUDE)) == "Claude"
    assert om.where(NS(model="a fake")) == "" and om.where(None) == ""   # a stand-in: not online


def test_where_a_setting_runs_without_building_it(ai, built):
    assert om.spec_where("cloud:claude") == (om.ONLINE, "Claude")
    assert om.spec_where("server:http://192.168.1.50:8080|critic") == (om.HOME, "critic")
    assert om.spec_where("server:http://203.0.113.9:8080|critic")[0] == om.ONLINE
    assert om.spec_where(f"mlx:{GEMMA}")[0] == om.DEVICE
    ai(dict(CLOUD, server_url="http://10.0.0.50:4000"))          # the app-wide server
    assert om.spec_where("cloud:server")[0] == om.HOME
    assert not built


# ── The side file ────────────────────────────────────────────────────

def test_ticked_writes_one_key_unticked_removes_the_file(project):
    side = _side(project)
    assert not om.kept(project) and not side.exists()
    assert om.set_kept(project, True)
    assert json.loads(side.read_text()) == {"own_machines": True}
    assert om.kept(project) and om.kept()                 # the open project by default
    assert om.set_kept(project, False)
    assert not side.exists() and not om.kept(project)


def test_a_newer_apps_keys_are_kept_when_unticked(project):
    side = _side(project)
    side.write_text(json.dumps({"own_machines": True, "later": {"x": 1}}))
    assert om.kept(project)
    assert om.set_kept(project, False)
    assert json.loads(side.read_text()) == {"later": {"x": 1}}


def test_an_unreadable_side_file_counts_as_kept_and_is_left_as_it_is(project):
    side = _side(project)
    side.write_text("{not json")
    assert om.kept(project)
    assert not om.set_kept(project, False)
    assert side.read_text() == "{not json"


def test_with_no_project_nothing_is_kept():
    assert not om.kept()


# ── Ticked: an online model is never asked ───────────────────────────

def test_ticked_a_task_set_to_a_cloud_model_asks_the_model_on_this_computer(
        ai, built, cfg, notices, kept):
    ai(HOME_TOO)
    cfg.set("model_for_plot", "cloud:claude")
    llm = task_model.for_task("plot")
    assert isinstance(llm, om.HomeModel) and llm.model == GEMMA
    from src.ai import model_profile
    assert model_profile.size(llm) == "compact"        # the prompts of a model on this computer
    assert model_profile.on_device(llm) and om.where(llm) == om.DEVICE
    assert not [b for b in built if om.where(b) == om.DEVICE]      # not loaded until asked
    assert notices == []
    assert llm.generate_text("Where is Mara?") == "Answer from the usual model."
    assert om.where(llm.llm()) == om.DEVICE
    assert all(om.where(b) != om.ONLINE for b in _asked(built))
    assert notices == ["Claude is set for this task; this project stays on your machines, "
                       "so Gemma 12B is used."]


def test_ticked_with_no_model_at_home_the_plain_result(ai, built, cfg, notices, kept):
    cfg.set("model_for_plot", "cloud:claude")
    assert task_model.for_task("plot") is None              # the feature's plain result
    assert not _asked(built)
    assert "no model on this computer or your home network is set up" in notices[0]


def test_ticked_a_silent_server_hands_over_to_this_computer_never_the_cloud(
        ai, built, cfg, notices, kept):
    from src.ai import task_llm
    ai(HOME_TOO)
    _set(cfg, "critique", _closed_port())
    llm = task_llm.build_critique_llm()
    assert llm.generate_text("x") == "Answer from the usual model."
    assert [om.where(b) for b in _asked(built)] == [om.DEVICE]
    assert task_model.stood_in(llm)


def test_ticked_a_silent_server_with_nothing_at_home_gives_the_plain_result(
        ai, built, cfg, notices, kept):
    from src.ai import task_llm
    _set(cfg, "critique", _closed_port())
    out = task_llm.build_critique_llm().generate_text("x")
    assert out.startswith("Error generating text:")
    assert not _asked(built)


def test_ticked_a_server_outside_the_home_network_is_not_asked(ai, built, cfg, notices, kept):
    ai(HOME_TOO)
    llm = task_server.build({"url": "http://203.0.113.9:4000/v1", "model": "critic"}, "plot")
    assert isinstance(llm, om.HomeModel)
    llm.generate_text("x")
    assert "the server at 203.0.113.9 is set for this task" in notices[0]


def test_ticked_the_last_guard_stops_a_client_built_before(ai, built, notices, project,
                                                           monkeypatch):
    """A Claude client built before the tick (or by a place that builds its
    own) asks the model at home, or sends nothing."""
    pytest.importorskip("anthropic")
    claude = RealLLMClient(provider=LLMProvider.CLAUDE, api_key="k-test", model="m")
    monkeypatch.setattr(claude, "_generate_claude",
                        lambda *a, **k: pytest.fail("sent online"))
    om.set_kept(project, True)
    out = claude.generate_text("x")
    assert out.startswith("Error generating text: This project stays on your machines")
    assert "Claude (online)" in out
    ai(HOME_TOO)
    claude2 = RealLLMClient(provider=LLMProvider.CLAUDE, api_key="k-test", model="m")
    monkeypatch.setattr(claude2, "_generate_claude",
                        lambda *a, **k: pytest.fail("sent online"))
    assert claude2.generate_text("x") == "Answer from the usual model."


def test_ticked_a_server_client_outside_the_home_network_sends_nothing(
        ai, built, server, notices, kept, monkeypatch):
    ai(HOME_TOO)
    client = task_server.TaskServerClient(server.url, "critic")
    monkeypatch.setattr(om, "is_home_address", lambda url: False)   # as if far away
    assert client.generate_text("x") == "Answer from the usual model."
    assert server.requests == []


# ── Unticked (or no side file): every choice as before (rule 11) ─────

@pytest.mark.parametrize("side", [None, {"own_machines": False}, {"later": 1}])
def test_unticked_a_chosen_cloud_model_is_asked_as_before(ai, built, cfg, notices, project,
                                                         side):
    if side is not None:
        _side(project).write_text(json.dumps(side))
    cfg.set("model_for_plot", "cloud:claude")
    llm = task_model.for_task("plot")
    assert llm.generate_text("x") == "Answer from the usual model."
    assert [om.where(b) for b in _asked(built)] == [om.ONLINE]
    assert notices == []


def test_unticked_the_default_cloud_model_is_asked_as_before(ai, built, project):
    llm = task_model.for_task("general")
    llm.generate_text("x")
    assert [om.where(b) for b in _asked(built)] == [om.ONLINE]


def test_unticked_a_server_outside_the_home_network_is_asked_as_chosen(ai, built, project):
    llm = task_server.build({"url": "http://203.0.113.9:4000/v1", "model": "critic"}, "plot")
    assert isinstance(llm, task_server.TaskServerClient)


# ── A server's stand-in is never online (section 3 (d)) ──────────────

def test_a_silent_servers_stand_in_is_never_online_and_it_is_said(ai, built, cfg, notices,
                                                                  project):
    _set(cfg, "plot", _closed_port())
    llm = task_model.chosen("plot")
    out = llm.generate_text("x")
    assert out.startswith("Error generating text:")
    assert not _asked(built)
    assert "Claude (online) was not asked in its place: a stand-in is never an online model" \
        in notices[0]
    assert "“Plot / outline generation”" in notices[0]


def test_a_silent_servers_stand_in_is_the_model_on_this_computer(ai, built, cfg, notices,
                                                                 project):
    ai(HOME_TOO)
    _set(cfg, "plot", _closed_port())
    llm = task_model.chosen("plot")
    assert llm.generate_text("x") == "Answer from the usual model."
    assert [om.where(b) for b in _asked(built)] == [om.DEVICE]
    assert "so mlx-community/gemma-4-12b-it-4bit is used instead for now" in notices[0]


# ── The whole-book run says its size first ───────────────────────────

def _send(monkeypatch, project, model, todo=31, total=31, words=91734, sized=("standard", "")):
    from src.ai import readiness as rd
    from src.ui import scorecard_model_run as smr
    monkeypatch.setattr(rd, "model_work_words", lambda *a, **k: words)
    return smr.send_line(project, None, {}, todo, total, sized, model)


@pytest.mark.parametrize("spec,name", [
    ("cloud:claude", "Claude"), ("server:http://203.0.113.9:4000|critic",
                                 "the server at 203.0.113.9")])
def test_the_line_for_an_online_model(ai, cfg, project, monkeypatch, spec, name):
    cfg.set("model_for_book", spec)
    line, _ = _send(monkeypatch, project, om.book_model())
    assert line == f"This sends all 31 chapters (about 92,000 words) to {name}, in about " \
                   "217 requests."
    line, _ = _send(monkeypatch, project, om.book_model(), todo=5, words=12345)
    assert line == f"This sends 5 of 31 chapters (about 12,000 words) to {name}, in about " \
                   "35 requests."


@pytest.mark.parametrize("spec", ["server:http://127.0.0.1:8000|critic",
                                  "server:http://192.168.1.50:8080|critic", f"mlx:{GEMMA}"])
def test_no_line_on_the_server_or_this_computer(ai, cfg, project, monkeypatch, spec):
    cfg.set("model_for_book", spec)
    assert _send(monkeypatch, project, om.book_model())[0] == ""


def test_the_default_model_online_has_the_line(ai, cfg, project, monkeypatch):
    assert om.book_model() == (om.ONLINE, "Claude")
    assert "to Claude" in _send(monkeypatch, project, om.book_model())[0]


def test_kept_the_box_says_which_model_is_used_instead(ai, cfg, kept, monkeypatch):
    ai(HOME_TOO)
    line, sized = _send(monkeypatch, kept, om.book_model())
    assert line == ("Claude is set for this task; this project stays on your machines, so "
                    "Gemma 12B is used.")
    assert sized == ("compact", "device")


def test_the_line_sits_in_the_estimate():
    from src.ui import scorecard_model_run as smr
    text = smr.estimate(31, 31, "standard", "online", line="This sends all 31 chapters.")
    first, second, *_ = text.split("\n\n")
    assert second == "This sends all 31 chapters."
    assert smr.estimate(31, 31, "standard", "online") == text.replace(
        "\n\nThis sends all 31 chapters.", "")


def test_the_words_counted_are_the_chapters_to_judge(tmp_path):
    from src.ai import readiness as rd
    from test_tests_tab import _project
    p = _project(tmp_path)
    want = sum(len(c.content.split()) for c in p.manuscript.chapters if c.content.strip())
    assert rd.model_work_words(p) == want
    assert rd.model_work(p)[0] == 2


def test_the_book_check_passes_the_line_to_its_box(qapp, ai, project, monkeypatch):
    from src.ai import readiness as rd
    from src.ui import scorecard_model_run as smr
    from src.ui.scorecard_widget import ScorecardWidget
    asked = []
    monkeypatch.setattr(smr, "confirm", lambda parent, todo, total, sized=(None, ""), line="":
                        asked.append(line) or (False, False))
    monkeypatch.setattr(rd, "model_work", lambda *a, **k: (3, 9))
    monkeypatch.setattr(rd, "model_work_words", lambda *a, **k: 4200)
    sc = ScorecardWidget()
    try:
        sc.project = project
        sc._live = lambda: ({}, None)
        sc.scope = lambda: None
        sc.model_size = lambda: ("standard", "online")
        sc.model_where = lambda: (om.ONLINE, "Claude")
        sc.start_model_check()
        sc.model_where = lambda: (om.HOME, "critic")
        sc.start_model_check()
        assert asked == ["This sends 3 of 9 chapters (about 4,200 words) to Claude, in about "
                         "21 requests.", ""]
    finally:
        sc._bg_timer.stop()
        sc.deleteLater()


def test_the_box_shows_the_line(qapp):
    from src.ui import scorecard_model_run as smr
    box, _keep, _start = smr.make_box(None, 31, 31, ("standard", "online"),
                                      "This sends all 31 chapters (about 92,000 words) to "
                                      "Claude, in about 217 requests.")
    try:
        assert "to Claude, in about 217 requests." in box.text()
    finally:
        box.deleteLater()


# ── The editorial letter asks once on an online model ────────────────

def _letter_card(qapp, project, where):
    from src.ui.scorecard_widget import ScorecardWidget
    sc = ScorecardWidget()
    sc.project = project
    sc.report = NS(scope=None, chapters=[NS(chapter_id=f"c{i}", title=f"T{i}")
                                         for i in range(31)])
    sc.llm_factory = lambda: None
    sc.model_where = lambda: where
    return sc


def test_the_letter_on_an_online_model_says_what_it_sends_and_asks(qapp, ai, project,
                                                                  monkeypatch):
    from src.ui import scorecard_model_run as smr
    asked = []
    monkeypatch.setattr(smr, "confirm_letter", lambda parent, line: asked.append(line) or False)
    sc = _letter_card(qapp, project, (om.ONLINE, "Claude"))
    try:
        sc._letter("write")
        assert asked == ["This sends an outline of the book's 31 chapters (at most about 4,000 "
                         "words, not the chapters themselves) and what the checks found to "
                         "Claude, in one request."]
        assert getattr(sc, "_letter_task", None) is None          # Cancel: nothing written
    finally:
        sc._bg_timer.stop()
        sc.deleteLater()


@pytest.mark.parametrize("where", [(om.HOME, "critic"), (om.DEVICE, GEMMA)])
def test_the_letter_at_home_is_not_asked(qapp, ai, project, monkeypatch, where):
    from src.ui import scorecard_model_run as smr
    monkeypatch.setattr(smr, "confirm_letter", lambda *a: pytest.fail("asked"))
    sc = _letter_card(qapp, project, where)
    try:
        assert sc._letter_asked()
    finally:
        sc._bg_timer.stop()
        sc.deleteLater()


def test_the_letter_for_a_kept_project_is_not_asked(qapp, ai, kept, monkeypatch):
    from src.ui import scorecard_model_run as smr
    monkeypatch.setattr(smr, "confirm_letter", lambda *a: pytest.fail("asked"))
    sc = _letter_card(qapp, kept, (om.ONLINE, "Claude"))
    try:
        assert sc._letter_asked()                  # it never goes online: the model at home
    finally:
        sc._bg_timer.stop()
        sc.deleteLater()


def test_the_letter_box(qapp):
    from src.ui import scorecard_model_run as smr
    box, send = smr.make_letter_box(None, "This sends an outline.")
    try:
        assert box.text() == "This sends an outline." and send.text() == "Write it"
    finally:
        box.deleteLater()


# ── The Tests tab's Model line and Ask another model ▾ ───────────────

def test_the_model_line_says_the_model_at_home(ai, cfg, project, monkeypatch):
    from src.ai import character_tests as ct
    cfg.set("model_for_character", "cloud:claude")
    monkeypatch.setattr(ct, "_cloud_model", lambda provider: "claude-opus")
    assert ct.choice().source == "Character"                       # unticked: as before
    om.set_kept(project, True)
    assert ct.choice() is None                                     # nothing at home: plain
    assert "stays on your machines" in om.none_note()
    ai(HOME_TOO)
    got = ct.choice()
    assert got.source == "home" and got.name == GEMMA and got.instead_of == "Claude"
    assert got.spec == f"local:{GEMMA}"


def test_a_session_choice_online_is_the_model_at_home_when_kept(ai, kept, monkeypatch):
    from src.ai import character_tests as ct
    ai(HOME_TOO)
    monkeypatch.setattr(ct, "_cloud_model", lambda provider: "claude-opus")
    ct.set_session("cloud:claude")
    try:
        assert ct.choice().source == "home"
    finally:
        ct.set_session(None)


def test_the_model_lines_tooltip_says_so(qapp, ai, built, tmp_path, monkeypatch):
    from src.ai import character_tests as ct
    from src.ai import readiness as rd
    from src.ui import companion_panel
    from src.utils.proofing import LanguageToolEngine
    from test_tests_tab import _editor, _project
    monkeypatch.setattr(rd.Scanner, "_languagetool_ready", staticmethod(lambda: False))
    monkeypatch.setattr(LanguageToolEngine, "ensure_started", lambda self: False)
    monkeypatch.setattr(companion_panel, "_companion_ai_enabled", lambda: False)
    monkeypatch.setattr(ct, "_cloud_model", lambda provider: "claude-opus")
    ai(HOME_TOO)
    p = _project(tmp_path)
    om.set_kept(p, True)
    ed = _editor(qapp, p)
    try:
        # Opening a kept project's chapter loads no model (the planner's client
        # is the model at home, built on its first request).
        assert not [b for b in built if om.where(b) == om.DEVICE and b.hf_config]
        row = ed.tests_row
        row.sync()
        assert row.model.text() == "Model: Gemma 12B"
        assert row.model.toolTip() == (
            f"Model: {GEMMA}, Claude is set for this task; this project stays on your "
            "machines, so Gemma 12B is used.")
        ai(CLOUD)
        row.sync()
        assert row.model.text() == "Model: none"
        assert row.model.toolTip().endswith("This project stays on your machines, and no model "
                                            "on this computer or your home network is set up.")
    finally:
        ed.close()
        ed.deleteLater()


def test_ask_another_model_leaves_out_online_models_when_kept(ai, project, monkeypatch):
    from src.ai import character_tests as ct
    from src.ai import second_reading as sr
    monkeypatch.setattr(ct, "_settings_choice", lambda: None)
    monkeypatch.setattr(ct, "downloaded_models", lambda: [("Gemma", f"mlx:{GEMMA}")])
    monkeypatch.setattr(ct, "task_servers", lambda: [
        ("critic on 192.168.1.50:8080", "server:http://192.168.1.50:8080|critic"),
        ("remote on 203.0.113.9:4000", "server:http://203.0.113.9:4000|remote")])
    monkeypatch.setattr(ct, "_cloud_model", lambda p: "claude-opus" if p == "claude" else "")
    before = [(o.display, o.where) for o in sr.others([])]
    assert ("remote on 203.0.113.9:4000 (online)", "online") in before
    assert any(w == "online" and "(online)" in d and "laude" in d for d, w in before)
    om.set_kept(project, True)
    after = [(o.display, o.where) for o in sr.others([])]
    assert [w for _d, w in after] == ["device", "server"]


# ── The tick, and a project from before ──────────────────────────────

def test_the_tick_in_the_kind_row(qapp, tmp_path):
    from src.ui.project_kind_row import KindRow
    from test_tests_tab import _project
    p = _project(tmp_path)
    before = Path(p.project_path).read_bytes()
    row = KindRow()
    try:
        changed = []
        row.changed.connect(lambda: changed.append(1))
        row.set_project(p)
        assert row.home_box.text() == "Keep this project on my own machines"
        assert not row.home_box.isChecked() and row.home_box.isEnabled()
        assert "online model" in row.home_box.toolTip()
        side = Path(p.project_path).with_name("The Pier.private.json")
        row.home_box.setChecked(True)
        assert json.loads(side.read_text()) == {"own_machines": True} and om.kept(p)
        row.set_project(p)
        assert row.home_box.isChecked()
        row.home_box.setChecked(False)
        assert not side.exists()
        assert changed == [] and Path(p.project_path).read_bytes() == before
        row.set_project(None)
        assert not row.home_box.isEnabled()
    finally:
        row.deleteLater()


def test_opening_another_project_drops_kept_models_when_the_tick_differs(tmp_path, monkeypatch):
    dropped = []
    monkeypatch.setattr(task_model, "forget", lambda: dropped.append(1))
    a = NS(name="A", project_path=str(tmp_path / "A.writerproj"))
    b = NS(name="B", project_path=str(tmp_path / "B.writerproj"))
    (tmp_path / "B.private.json").write_text('{"own_machines": true}')
    om.opened(a)
    om.opened(a)
    assert dropped == []
    om.opened(b)
    assert dropped == [1]


def test_a_novel_from_before_opens_and_saves_byte_for_byte(qapp, monkeypatch):
    import src.models.project as model
    from test_project_compat import _v1_project_dir
    from test_tests_tab import Frozen
    monkeypatch.setattr(model, "datetime", Frozen)
    from src.models.project import WriterProject
    from src.ui.project_kind_row import KindRow
    d, path = _v1_project_dir()
    try:
        def round_trip():
            q = WriterProject.load_project(str(path))
            pk.set_current(q)
            om.opened(q)
            row = KindRow()
            row.set_project(q)
            assert not row.home_box.isChecked() and not om.kept(q)
            q.save_project(str(path))
            row.deleteLater()
            pk.set_current(None)
        round_trip()
        first = path.read_bytes()
        round_trip()
        assert path.read_bytes() == first
        assert not list(Path(d).rglob("*.private.json"))
    finally:
        shutil.rmtree(d, ignore_errors=True)


@pytest.mark.parametrize("kind", ["video_series", "podcast", "editorial_series", "journalism"])
def test_a_project_of_each_kind_opens_and_saves_unchanged(qapp, tmp_path, kind, monkeypatch):
    import src.models.project as model
    from kind_samples import build
    from test_tests_tab import Frozen
    monkeypatch.setattr(model, "datetime", Frozen)
    from src.models.project import WriterProject
    from src.ui.project_kind_row import KindRow
    folder = tmp_path / kind
    path = build(kind, folder).project_path

    def files():
        return {str(f.relative_to(folder)): f.read_bytes()
                for f in sorted(Path(folder).rglob("*")) if f.is_file()
                and "backup_" not in str(f)}

    def round_trip():
        q = WriterProject.load_project(path)
        pk.set_current(q)
        row = KindRow()
        row.set_project(q)
        q.save_project(path)
        row.deleteLater()
        pk.set_current(None)
    round_trip()
    before = files()
    round_trip()
    assert files() == before
    assert not any(k.endswith(".private.json") for k in before)


def test_the_safety_check_knows_the_side_file(tmp_path):
    from check_project_safety import SIDE_FILES, _side_summary, check_side_files
    from test_tests_tab import _project
    assert any(name == "private" for name, _about in SIDE_FILES)
    p = _project(tmp_path)
    om.set_kept(p, True)
    lines, problems = check_side_files(p, {}, {}, tmp_path)
    assert problems == []
    assert "private.json: kept on your own machines: no online model is asked" in lines
    assert _side_summary("private", {"own_machines": True, "x": 1}).endswith(
        "1 other part(s) kept unread")
