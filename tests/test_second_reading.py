"""L.4: a second reading. Ask another model ▾ on a Tests card: the same test
on the same words with a second model, the two readings on one card (the
larger first), "differs" and "two models say", Right · Not right per model
(M.2), both stored, a failed second model, no link without a second model,
and a project from before unchanged. Fake models and a stand-in server on
127.0.0.1 only: no model is loaded and the writer's box is never called.
"""

import json
import os
import shutil
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from src.ai import character_tests as ct
from src.ai import second_reading as sr
from src.data import check_outcomes as co
from src.data import readiness_state as rs
from src.models import project_kind as pk
from src.models.project import WriterProject

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from test_tests_tab import (EMOTION_REPLY, PIER, Frozen, _editor, _project,  # noqa: E402
                            _select, _settle)

GEMMA = "mlx-community/gemma-3-12b-it-4bit"      # "Gemma 12B"
CRITIC = "critic"
SERVER_SPEC = "server:http://127.0.0.1:9|critic"

# The second model: Mara's emotion differs (anger, not fear), Jonah's is the
# same, and only this model notes a third character.
OTHER_REPLY = ("CHARACTER: Mara\nFELT: anger | 2\nALSO: NONE\n"
               "SHOWN BY: \"hands would not stop shaking\" [1]\n"
               "SHIFT: NONE\nHELD BACK: NONE\nTOLD OR SHOWN: SHOWN\nEND\n"
               "CHARACTER: Jonah\nFELT: tenderness | 2\nALSO: NONE\n"
               "SHOWN BY: \"I only meant to help\" [3]\n"
               "SHIFT: NONE\nHELD BACK: NONE\nTOLD OR SHOWN: SHOWN\nEND\n")


class Fake:
    def __init__(self, model, reply, compact=None, raises=None):
        self.model, self.reply, self.raises = model, reply, raises
        if compact is not None:
            self.compact_prompts = compact
        self.calls = []

    def generate_text(self, prompt, system_prompt="", **kw):
        self.calls.append({"prompt": prompt, "system": system_prompt, **kw})
        if self.raises:
            raise self.raises
        return self.reply


@pytest.fixture(autouse=True)
def _quiet(monkeypatch):
    from src.ai import readiness as rd
    monkeypatch.setattr(rd.Scanner, "_languagetool_ready", staticmethod(lambda: False))
    from src.utils.proofing import LanguageToolEngine
    monkeypatch.setattr(LanguageToolEngine, "ensure_started", lambda self: False)
    from src.ui import companion_panel, test_result_card
    monkeypatch.setattr(companion_panel, "_companion_ai_enabled", lambda: False)
    monkeypatch.setattr(ct, "downloaded_models", lambda: [])
    monkeypatch.setattr(ct, "task_servers", lambda: [])
    monkeypatch.setattr(ct, "_cloud_model", lambda provider: "")
    monkeypatch.setattr(ct, "let_go_of_other_model", lambda: None)
    ct.set_session(None)
    sr.forget()
    test_result_card.forget()
    pk.set_current(None)
    yield
    ct.set_session(None)
    sr.forget()
    test_result_card.forget()
    pk.set_current(None)
    pk.forget()


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def _two_models(monkeypatch, first, second, server=True):
    """The Tests tab's model is ``first``; ``second`` is a task's server."""
    monkeypatch.setattr(ct, "_settings_choice",
                        lambda: ct.Choice(first.model, "mlx:" + first.model, "Character"))
    if server:
        monkeypatch.setattr(ct, "task_servers", lambda: [("critic on 127.0.0.1:9",
                                                          SERVER_SPEC)])
    built = []

    def build(chosen):
        built.append(chosen)
        return second if chosen.source == sr.SECOND else first
    monkeypatch.setattr(ct, "build_llm", build)
    return built


def _first_reading(app, tmp_path, monkeypatch, first=None, second=None):
    from src.ui import tests_tab
    first = first or Fake(GEMMA, EMOTION_REPLY, compact=True)
    second = second or Fake(CRITIC, OTHER_REPLY, compact=False)
    built = _two_models(monkeypatch, first, second)
    p = _project(tmp_path)
    ed = _editor(app, p)
    _select(ed, 0, len(PIER) - 1)
    tests_tab.run(ed, ct.EMOTION)
    _settle(app, ed)
    panel = ed.companion.panel
    res = panel._tests[0]
    assert res["by"] == ct.MODEL and res["model"] == GEMMA
    return p, ed, panel, res, first, second, built


def _ask_server(app, ed, panel, res):
    from src.ui import second_reading_ui
    menu = second_reading_ui.menu_for(panel, res)
    acts = [a for a in menu.actions() if a.text() and not a.isSeparator()]
    act = next(a for a in acts if "critic" in a.text())
    act.trigger()
    _settle(app, ed)
    menu.deleteLater()


# ── The way in ─────────────────────────────────────────────────────────

def test_the_link_is_on_a_models_card_and_lists_the_others_without_the_one_that_made_it(
        app, tmp_path, monkeypatch):
    from src.ui import second_reading_ui
    p, ed, panel, res, *_ = _first_reading(app, tmp_path, monkeypatch)
    try:
        monkeypatch.setattr(ct, "downloaded_models", lambda: [
            ("Gemma 4 E4B - MLX", "mlx:" + GEMMA), ("Cydonia 24B", "mlx:cydonia-24b")])
        monkeypatch.setattr(ct, "_cloud_model",
                            lambda provider: "claude-opus" if provider == "claude" else "")
        sr.forget()
        from src.ui import tests_cards
        tests_cards.draw(panel)
        assert f"another:{res['_id']}" in panel.tests_label.text()
        assert sr.ASK_ANOTHER in panel.tests_label.text()
        menu = second_reading_ui.menu_for(panel, res)
        words = [a.text() for a in menu.actions() if a.text()]
        assert not any("gemma" in w.lower() for w in words)          # the one that made it
        assert any("Cydonia" in w for w in words)
        assert any("critic" in w for w in words)
        assert any("(online)" in w for w in words)
        online = next(a for a in menu.actions() if "(online)" in a.text())
        assert "sent to it, this once" in online.toolTip()
        menu.deleteLater()
        # the link is a link: no button was added to the card
        from PyQt6.QtWidgets import QAbstractButton
        from src.ui import test_result_card
        card = test_result_card.cards_of(panel)[0]
        assert not card.findChildren(QAbstractButton)
        assert any("Ask another model" in lab.text()
                   for lab in card.findChildren(type(card.rows[0].words)))
    finally:
        ed.close()


def test_with_only_one_model_set_up_there_is_no_link(app, tmp_path, monkeypatch):
    from src.ui import tests_tab
    first = Fake(GEMMA, EMOTION_REPLY, compact=True)
    _two_models(monkeypatch, first, None, server=False)
    p = _project(tmp_path)
    ed = _editor(app, p)
    try:
        _select(ed, 0, len(PIER) - 1)
        tests_tab.run(ed, ct.EMOTION)
        _settle(app, ed)
        panel = ed.companion.panel
        assert panel._tests[0]["by"] == ct.MODEL
        assert "another:" not in panel.tests_label.text()
        assert sr.ASK_ANOTHER not in panel.tests_label.text()
    finally:
        ed.close()


def test_with_no_model_nothing_changes(app, tmp_path, monkeypatch):
    from src.ui import tests_tab
    monkeypatch.setattr(ct, "_settings_choice", lambda: None)
    monkeypatch.setattr(ct, "task_servers", lambda: [("critic on 127.0.0.1:9", SERVER_SPEC)])
    p = _project(tmp_path)
    ed = _editor(app, p)
    try:
        _select(ed, 0, len(PIER) - 1)
        scan = tests_tab.run(ed, ct.EMOTION)
        assert scan["by"] == ct.SCAN
        assert "another:" not in ed.companion.panel.tests_label.text()
        assert ct.KEY not in rs.load(p)
    finally:
        ed.close()


# ── The second reading ────────────────────────────────────────────────

def test_the_second_reading_reads_the_same_words_both_are_stored_and_the_tabs_model_stays(
        app, tmp_path, monkeypatch):
    p, ed, panel, res, first, second, built = _first_reading(app, tmp_path, monkeypatch)
    try:
        before = {k: v for k, v in res.items() if not k.startswith("_")}
        _ask_server(app, ed, panel, res)
        assert len(first.calls) == 1 and len(second.calls) == 1
        # the same passage, numbered the same way (each at its own prompt size, L.3)
        assert "[1] Mara's hands would not stop shaking" in second.calls[0]["prompt"]
        assert built[-1].source == sr.SECOND and built[-1].spec == SERVER_SPEC
        # the first is untouched; both are stored, the second marked as such
        assert {k: v for k, v in res.items() if not k.startswith("_")} == before
        kept = ct.stored(p, "c2")
        models = sorted(r["model"] for r in kept)
        assert models == sorted([GEMMA, CRITIC])
        two = next(r for r in kept if r["model"] == CRITIC)
        assert two["second"] is True and two["size"] == "standard"
        assert not next(r for r in kept if r["model"] == GEMMA).get("second")
        # the Tests tab's model is still the first
        assert ct.session_spec() is None
        assert ct.choice().name == GEMMA
    finally:
        ed.close()


def test_one_card_the_larger_first_each_headed_with_its_model(app, tmp_path, monkeypatch):
    from src.ui import test_result_card
    p, ed, panel, res, *_ = _first_reading(app, tmp_path, monkeypatch)
    try:
        _ask_server(app, ed, panel, res)
        from src.ui import tests_cards
        top = tests_cards.top(panel)
        assert len(top) == 1                                   # one card
        assert top[0]["model"] == CRITIC                       # the larger model first
        assert [r["model"] for r in top[0]["_also"]] == [GEMMA]
        cards = test_result_card.cards_of(panel)
        assert len(cards) == 1
        assert test_result_card.chip_text(top[0]) == "critic"
        also = [w for w in cards[0].findChildren(type(cards[0].rows[0].words))
                if w.objectName() == "testCardAlso"]
        assert len(also) == 1 and "Also read by Gemma 12B" in also[0].text()
        assert "▾" in also[0].text()                            # open the first time
        text = panel.tests_label.text()
        assert "Also read by" in text
    finally:
        ed.close()


def test_differs_and_two_models_say(app, tmp_path, monkeypatch):
    p, ed, panel, res, *_ = _first_reading(app, tmp_path, monkeypatch)
    try:
        _ask_server(app, ed, panel, res)
        text = panel.tests_label.text()
        # Mara: fear 4 against anger 2 → differs, naming what the other said
        assert "differs: critic says anger 2/5" in text
        assert "differs: Gemma 12B says fear" in text
        # Jonah: tenderness 2 from both → two models say
        assert text.count("two models say") == 2
    finally:
        ed.close()


def test_compare_a_tone_a_strength_one_and_four_and_a_note_from_one_only():
    a = {"kind": ct.TONE, "by": ct.MODEL, "model": "A", "tone": "dread", "strength": 3,
         "items": []}
    b = {"kind": ct.TONE, "by": ct.MODEL, "model": "B", "tone": "wistful", "strength": 3,
         "items": []}
    ma, mb, _ = sr.compare(a, b)
    assert ma[("tone",)].state == sr.DIFFERS and "wistful" in ma[("tone",)].words
    e1 = {"kind": ct.EMOTION, "model": "A", "items": [
        {"name": "Mara", "emotion": "fear", "strength": 1},
        {"name": "Jonah", "emotion": "calm", "strength": 2}]}
    e2 = {"kind": ct.EMOTION, "model": "B", "items": [
        {"name": "Mara", "emotion": "fear", "strength": 4},
        {"name": "Jonah", "emotion": "calm", "strength": 3},
        {"name": "Ash", "emotion": "joy", "strength": 3}]}
    ma, mb, twins = sr.compare(e1, e2)
    assert ma[("name", "mara")].state == sr.DIFFERS                 # 1 and 4
    assert ma[("name", "jonah")].state == sr.SAME                   # 2 and 3: within one
    assert mb[("name", "ash")].state == sr.DIFFERS                  # only one made it
    assert "A did not note this" in mb[("name", "ash")].words
    assert ("1", "1") in twins
    # who said it: a different speaker on the same line
    w1 = {"kind": ct.WHO, "model": "A", "items": [{"line": "Not now.", "chosen": "Mara"}]}
    w2 = {"kind": ct.WHO, "model": "B", "items": [{"line": "Not now.", "chosen": "Jonah"}]}
    assert sr.compare(w1, w2)[0][("line", "not now")].state == sr.DIFFERS
    # whose head: a slip only one saw
    p1 = {"kind": ct.POV, "model": "A", "items": [{"para": 2, "who": "", "quote": "x"}]}
    p2 = {"kind": ct.POV, "model": "B", "items": []}
    assert sr.compare(p1, p2)[0][("para", 2)].state == sr.DIFFERS


def test_a_reading_that_read_less_is_not_said_to_differ_by_what_it_did_not_read():
    a = {"kind": ct.EMOTION, "model": "A", "read": "read the first 1,500 and last 500 of "
         "6,100 words", "items": [{"name": "Mara", "emotion": "fear"}]}
    b = {"kind": ct.EMOTION, "model": "B", "items": [
        {"name": "Mara", "emotion": "fear"}, {"name": "Ash", "emotion": "joy"}]}
    ma, mb, _ = sr.compare(a, b)
    assert ("name", "ash") not in mb
    assert ma[("name", "mara")].state == sr.SAME
    from src.ui import test_result_card
    a.update(by=ct.MODEL, what="3 paragraphs", title="The Pier", short="A")
    assert test_result_card.chip_text(a) == "A"                     # not the read note
    assert test_result_card.read_text(a).endswith("of 6,100 words")


def test_right_on_a_shared_note_counts_once_for_each_model_under_each_name(
        app, tmp_path, monkeypatch):
    from src.data import answer_scores as sc
    from src.ui import tests_cards
    p, ed, panel, res, *_ = _first_reading(app, tmp_path, monkeypatch)
    try:
        _ask_server(app, ed, panel, res)
        top = tests_cards.top(panel)[0]
        other = top["_also"][0]
        # Jonah (item 1) is the shared note
        tests_cards.on_link(panel, f"score:{top['_id']}:1:right")
        tests_cards.on_link(panel, f"score:{other['_id']}:1:right")     # already counted
        a, b = sc.model_check("emotion", CRITIC), sc.model_check("emotion", GEMMA)
        assert co.outcome(p, a).accepted == 1
        assert co.outcome(p, b).accepted == 1
        # Mara (item 0) differs: Not right counts only for the model whose line it is
        tests_cards.on_link(panel, f"score:{top['_id']}:0:wrong")
        assert co.outcome(p, a).rejected == 1
        assert co.outcome(p, b).rejected == 0
        # agreement alone counted nothing: only the writer's two answers
        assert co.outcome(p, a).accepted + co.outcome(p, a).rejected == 2
    finally:
        ed.close()


def test_reopening_shows_the_larger_models_reading_first_the_other_folded(
        app, tmp_path, monkeypatch):
    from src.ui import test_result_card, tests_cards
    p, ed, panel, res, *_ = _first_reading(app, tmp_path, monkeypatch)
    try:
        _ask_server(app, ed, panel, res)
    finally:
        ed.close()
    test_result_card.forget()
    q = WriterProject.load_project(p.project_path)
    pk.set_current(q)
    ed2 = _editor(app, q)
    try:
        panel = ed2.companion.panel
        top = tests_cards.top(panel)
        assert len(top) == 1 and top[0]["model"] == CRITIC
        assert top[0]["_also"][0]["model"] == GEMMA
        card = test_result_card.cards_of(panel)[0]
        also = [w for w in card.findChildren(type(card.rows[0].words))
                if w.objectName() == "testCardAlso"]
        assert also and "▸" in also[0].text()                     # folded
        # the newer of two the same size comes first
        older = dict(top[0], model="other", short="other", date="2020-01-01 10:00",
                     size="standard")
        assert sr.order([older, top[0]])[0] is top[0]
    finally:
        ed2.close()


def test_a_failed_second_model_leaves_the_first_card_as_it_was_with_one_sentence(
        app, tmp_path, monkeypatch):
    second = Fake(CRITIC, "", raises=RuntimeError("the server said no"))
    p, ed, panel, res, *_ = _first_reading(app, tmp_path, monkeypatch, second=second)
    try:
        n = len(panel._tests)
        _ask_server(app, ed, panel, res)
        assert len(panel._tests) == n                          # no new card
        said = panel._tests_said.get((res["_id"], "status"), "")
        assert said.startswith("critic couldn't answer (the server said no)")
        assert said.endswith("so there is no second reading.")
        assert [r["model"] for r in ct.stored(p, "c2")] == [GEMMA]
    finally:
        ed.close()


def test_a_server_with_no_stand_in_fails_plainly(app, tmp_path, monkeypatch):
    second = Fake(CRITIC, "Error generating text: This request is too long for critic.")
    p, ed, panel, res, *_ = _first_reading(app, tmp_path, monkeypatch, second=second)
    try:
        _ask_server(app, ed, panel, res)
        said = panel._tests_said.get((res["_id"], "status"), "")
        assert "This request is too long for critic" in said
    finally:
        ed.close()


def test_a_second_model_is_built_from_its_spec_with_no_stand_in(monkeypatch):
    from src.ai import task_llm
    got = {}

    def fake(spec, fallback=None, task=""):
        got.update(spec=spec, fallback=fallback, task=task)
        return "llm"
    monkeypatch.setattr(task_llm, "build_llm_from_spec", fake)
    assert ct.build_llm(ct.Choice(CRITIC, SERVER_SPEC, sr.SECOND)) == "llm"
    assert got["spec"] == SERVER_SPEC and got["task"] == "character"
    assert got["fallback"]() is None


def test_an_on_device_second_model_lets_the_first_go_and_the_card_says_it_waits(
        app, tmp_path, monkeypatch):
    from src.ui import second_reading_ui, test_result_card, tests_tab
    p, ed, panel, res, *_ = _first_reading(app, tmp_path, monkeypatch)
    let_go = []
    monkeypatch.setattr(ct, "let_go_of_other_model", lambda: let_go.append(1))
    started = {}
    monkeypatch.setattr(tests_tab, "_start",
                        lambda ce, row, chosen, request: started.update(c=chosen, r=request))
    try:
        second_reading_ui.ask(ed, res, ct.Choice("Cydonia 24B", "mlx:cydonia-24b", "x"))
        assert let_go == [1]
        assert started["r"]["second"]["on_device"] is True
        assert started["r"]["passage"] is res["_request"]["passage"]
        card = test_result_card.RunningCard(panel, {"kind": ct.EMOTION, "short": "Cydonia 24B",
                                                    "beside": "Gemma 4B", "on_device": True})
        words = " ".join(w.text() for w in card.findChildren(type(card.rows[0].words)))
        assert "beside Gemma 4B" in words and "let go" in words
        card.deleteLater()
        let_go.clear()
        second_reading_ui.ask(ed, res, ct.Choice(CRITIC, SERVER_SPEC, "x"))
        assert let_go == []                                     # a server needs no wait
    finally:
        ed.close()


def test_one_test_at_a_time_and_changed_words_are_not_read_again(app, tmp_path, monkeypatch):
    from src.ui import second_reading_ui
    p, ed, panel, res, *_ = _first_reading(app, tmp_path, monkeypatch)
    try:
        ed.tests_row.task = object()
        assert not second_reading_ui.ask(ed, res, ct.Choice(CRITIC, SERVER_SPEC, "x"))
        assert "One test at a time" in panel._tests_status
        ed.tests_row.task = None
        ed.editor.setPlainText("Something else entirely.\n")
        assert not second_reading_ui.ask(ed, res, ct.Choice(CRITIC, SERVER_SPEC, "x"))
        assert panel._tests_said[(res["_id"], "status")] == second_reading_ui.TEXT_CHANGED
    finally:
        ed.close()


def test_a_kept_reading_can_be_asked_again_from_its_stored_place(app, tmp_path, monkeypatch):
    from src.ui import second_reading_ui
    p, ed, panel, res, *_ = _first_reading(app, tmp_path, monkeypatch)
    try:
        kept = dict(ct.stored(p, "c2")[0])
        request, why = second_reading_ui.request_for(ed, kept)
        assert why == "" and request["passage"].text == PIER.rstrip("\n")
        assert request["passage"].start == res["start"]
    finally:
        ed.close()


# ── A stand-in server on 127.0.0.1 ─────────────────────────────────────

class _Box:
    def __init__(self, reply):
        asked = self.asked = []

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_GET(self):
                self.send_response(404)
                self.end_headers()

            def do_POST(self):
                body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
                asked.append((self.path, json.loads(body or b"{}")))
                out = json.dumps({"choices": [{"message": {"content": reply},
                                               "finish_reason": "stop"}]}).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(out)))
                self.end_headers()
                self.wfile.write(out)
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self.server.server_address[1]}"
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def close(self):
        self.server.shutdown()
        self.server.server_close()


def test_a_stand_in_server_gives_the_second_reading(app, tmp_path, monkeypatch):
    from src.config import creativeos_config as cc
    from src.ai import task_model, task_server
    from src.ui import second_reading_ui, tests_tab
    folder = tmp_path / "creativeos"
    monkeypatch.setattr(cc, "CREATIVEOS_DIR", folder)
    monkeypatch.setattr(cc, "CREATIVEOS_CONFIG_FILE", folder / "config.json")
    monkeypatch.setattr(cc, "LEGACY_WRITER_CONFIG", tmp_path / "no_legacy.json")
    monkeypatch.setattr(cc, "TRAINED_MODELS_REGISTRY", folder / "trained_models.json")
    monkeypatch.setattr(cc, "_instance", None)
    task_model.forget()
    box = _Box(OTHER_REPLY)
    spec = f"server:{box.url}|critic"
    first = Fake(GEMMA, EMOTION_REPLY, compact=True)
    monkeypatch.setattr(ct, "_settings_choice",
                        lambda: ct.Choice(first.model, "mlx:" + first.model, "Character"))
    monkeypatch.setattr(ct, "task_servers", lambda: [(f"critic on {box.url}", spec)])
    real = ct.build_llm
    monkeypatch.setattr(ct, "build_llm",
                        lambda chosen: real(chosen) if chosen.source == sr.SECOND else first)
    p = _project(tmp_path)
    ed = _editor(app, p)
    try:
        _select(ed, 0, len(PIER) - 1)
        tests_tab.run(ed, ct.EMOTION)
        _settle(app, ed)
        panel = ed.companion.panel
        res = panel._tests[0]
        menu = second_reading_ui.menu_for(panel, res)
        next(a for a in menu.actions() if "critic" in a.text()).trigger()
        _settle(app, ed)
        menu.deleteLater()
        assert len(box.asked) == 1                              # one request
        path, body = box.asked[0]
        assert path.endswith("/v1/chat/completions") and body["model"] == "critic"
        assert "hands would not stop shaking" in json.dumps(body)
        kept = {r["model"]: r for r in ct.stored(p, "c2")}
        assert set(kept) == {GEMMA, "critic"} and kept["critic"]["second"] is True
        assert "differs: critic says anger 2/5" in panel.tests_label.text()
    finally:
        ed.close()
        box.close()
        task_model.forget()
        task_server.reset()


# ── Before the piece ───────────────────────────────────────────────────

def test_a_novel_from_before_opens_and_saves_byte_for_byte(app, monkeypatch):
    from test_project_compat import _v1_project_dir
    import src.models.project as model
    from src.ui import write_ribbon
    from src.ui.manuscript_editor import ChapterEditor
    monkeypatch.setattr(model, "datetime", Frozen)
    d, path = _v1_project_dir()
    try:
        def round_trip():
            q = WriterProject.load_project(str(path))
            ed = ChapterEditor(q.manuscript.chapters[-1], project=q)
            write_ribbon.show_tab(ed, "Tests", remember=False)
            assert ed.companion.panel.tests_section.isHidden()
            q.save_project(str(path))
            ed.close()
            return q
        round_trip()
        first = path.read_bytes()
        q = round_trip()
        assert path.read_bytes() == first
        assert ct.KEY not in rs.load(q)
    finally:
        shutil.rmtree(d, ignore_errors=True)


@pytest.mark.parametrize("kind", ["video_series", "podcast", "editorial_series", "journalism"])
def test_a_project_of_each_kind_opens_and_saves_unchanged(app, tmp_path, kind, monkeypatch):
    import src.models.project as model
    from kind_samples import build
    from src.ui import tests_cards, write_ribbon
    from src.ui.manuscript_editor import ChapterEditor
    monkeypatch.setattr(model, "datetime", Frozen)
    folder = tmp_path / kind
    path = build(kind, folder).project_path

    def round_trip():
        q = WriterProject.load_project(path)
        pk.set_current(q)
        ed = ChapterEditor(q.manuscript.chapters[-1], project=q)
        write_ribbon.show_tab(ed, "Tests", remember=False)
        assert tests_cards.top(ed.companion.panel) == []
        q.save_project(path)
        ed.close()
        pk.set_current(None)
        return q

    def files():
        return {str(f.relative_to(folder)): f.read_bytes()
                for f in sorted(Path(folder).rglob("*")) if f.is_file()
                and "backup_" not in str(f) and "companion_state" not in str(f)}
    round_trip()
    before = files()
    q = round_trip()
    assert files() == before
    assert ct.KEY not in rs.load(q)


def test_a_reading_from_before_the_piece_still_shows_alone(tmp_path):
    old = {"kind": ct.EMOTION, "by": ct.MODEL, "model": GEMMA, "chapter_id": "c2",
           "start": 0, "end": 10, "fingerprint": "x", "date": "2026-11-28 10:00",
           "items": [], "compact": True}
    other = dict(old, kind=ct.PERSONALITY)
    got = sr.group([old, other])
    assert got == [old, other] and "_also" not in old


def test_the_safety_check_counts_second_readings(tmp_path):
    from check_project_safety import _tests_line
    p = _project(tmp_path)
    ct.store(p, ct.result(ct.EMOTION, ct.MODEL, None, p.manuscript.chapters[1], model=GEMMA))
    ct.store(p, dict(ct.result(ct.EMOTION, ct.MODEL, None, p.manuscript.chapters[1],
                               model=CRITIC), second=True, size="large"))
    assert "1 second reading" in _tests_line(p)
