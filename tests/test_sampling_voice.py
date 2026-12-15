"""T.6: voice as a goal, for the interview and writing in the writer's voice.

The voice's features (``voice_features``), the goal (``voice_goal``: flat
inside the band, less what was copied, no part for a pair too alike), the
interview through the controller, the question under an answer
(``interview_voice``), the interview in Look over replies, and the
agreement check. No real model: stand-ins and a fake server; the invented
cast of X.13b (``tests/voices/cast.py``); every file a scratch one.
"""

from __future__ import annotations

import dataclasses
import json
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from src.ai import asking, voice_fit as vf
from src.ai.sampling import (capture, controller, features, gate, knobs, log, model_setup,
                             policy, switches, voice_features as vfe, voice_goal)
from tests.voices import cast as C

ROOT = Path(__file__).resolve().parent.parent
URL = "http://stand-in:4000/v1"
QUESTION = "What do you want most?"
ANSWER = ("Quiet. The ferry and the river. Nobody asking me things. I work the gate at "
          "dawn. I count the carts. I watch the road. I sleep when the lamp goes out. That is "
          "all I want. Leave it there. No more questions tonight. Go home.")


class _Store(dict):
    def get(self, key, default=None):
        return dict.get(self, key, default)

    def set(self, key, value):
        self[key] = value


@pytest.fixture(autouse=True)
def _clean():
    controller._reset_for_tests()
    voice_goal._reset_for_tests()
    yield
    controller._reset_for_tests()
    voice_goal._reset_for_tests()


@pytest.fixture
def limits(monkeypatch):
    from src.ai import model_limits
    store = _Store()
    monkeypatch.setattr(model_limits, "_config", lambda: store)
    return store


@pytest.fixture
def server(monkeypatch):
    import io
    import urllib.request

    class _Resp(io.BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False
    state = SimpleNamespace(sent=[], answer=ANSWER)

    def fake_urlopen(req, timeout=None):
        state.sent.append(req.data.decode("utf-8"))
        reply = {"choices": [{"message": {"content": state.answer}, "finish_reason": "stop"}]}
        return _Resp(json.dumps(reply).encode())
    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)
    return state


def _tick(tuning=True, questions=False):
    switches._config().set(switches.TUNING, tuning)
    switches._config().set(switches.QUESTIONS, questions)


def _client(model="fast"):
    from src.ai.llm_client import LLMClient, LLMProvider
    c = LLMClient.__new__(LLMClient)
    c.provider = LLMProvider.SERVER
    c.server_url = URL
    c.model = model
    c.api_key = ""
    c.enable_conversation_logging = False
    c._current_messages = []
    return c


def _measures(name):
    return vf.as_dict(vf.vector(C.by_name(name).all_lines()))


MID = {"words_per_line": 10.0, "contractions_per_100": 4.0, "question_pct": 10.0,
       "exclaim_pct": 8.0, "formal_per_100": 1.0, "profanity_per_100": 0.3,
       "words_per_line_spread": 3.0, "rare_words_pct": 10.0}


def _ctx(measures, family="spoken"):
    return vfe.context(family, measures=measures, engine="box", max_tokens=250,
                       prompt=QUESTION, kind="spoken")


# ── the features ──────────────────────────────────────────────────────

def test_the_features_sizes_and_today_is_zero():
    assert vfe.CONTEXT_DIM == 19 and vfe.ACTION_DIM == 212 and vfe.DIM == 231
    assert len([n for n in vfe.ACTION_NAMES if "×words_per_line" in n or
                "×rare_words_pct" in n]) == 39             # 13 levels × three of the measures
    c = _ctx(_measures("Brann Kell"))
    assert np.all(vfe.action_part(c, knobs.TODAY_LEVELS) == 0)
    U = vfe.action_matrix(c)
    for k in (0, 17, 150, 319):
        assert np.allclose(U[k], vfe.action_part(c, features.ALL[k]))
    assert vfe.task_of(c) == "spoken" and vfe.task_of(_ctx(None, "voiced")) == "voiced"
    none = _ctx(None)
    assert none[vfe.CONTEXT_NAMES.index("has_voice")] == 0.0
    assert np.all(none[vfe.CONTEXT_NAMES.index("voice:words_per_line"):][:8] == 0)
    # the old families' features are exactly as T.3 left them
    assert features.FEATURES_VERSION == 2 and features.CONTEXT_DIM == 14
    assert features.DIM == 383 and knobs.TASKS == ("chat", "beat", "rephrase", "revise",
                                                   "script", "article")
    assert knobs.family("spoken") == knobs.family("voiced") == "prose"


# ── the choice ────────────────────────────────────────────────────────

def test_with_no_data_the_choice_is_todays_for_every_voice():
    pol = policy.LinearPolicy(policy.Model(feats=vfe))
    voices = [_measures(p.name) for p in C.CAST] + [MID, None]
    for fam in knobs.VOICE_TASKS:
        for ms in voices:
            ch = pol.act(_ctx(ms, fam))
            assert ch.levels == knobs.TODAY_LEVELS and ch.probability == 1.0
            assert ch.gain == 0.0


def _fake_engine_reward(levels, measures, rng):
    """The fake engine: a clipped voice writes best a little cooler, a
    florid one a little warmer; one in between is the same either way."""
    z = float(vfe.scaled(measures)[0])                     # words a line, scaled
    step = knobs.LEVELS["temperature"][levels[0]]
    return 0.6 + 0.6 * z * step + rng.normal(0, 0.05)


def test_from_a_few_hundred_episodes_clipped_and_florid_differ_and_between_is_today():
    rng = np.random.default_rng(6)
    voices = {"clipped": _measures("Brann Kell"), "florid": _measures("Ottoline Vasey"),
              "between": MID}
    cs, lvs, rs = [], [], []
    for i in range(600):
        name = ("clipped", "florid", "between")[i % 3]
        lv = features.ALL[int(rng.integers(len(features.ALL)))]
        cs.append(_ctx(voices[name]))
        lvs.append(lv)
        rs.append(_fake_engine_reward(lv, voices[name], rng))
    model = policy.Model(feats=vfe)
    assert model.fit(cs, lvs, rs) == 600
    pol = policy.LinearPolicy(model)
    clipped = pol.act(_ctx(voices["clipped"])).levels
    florid = pol.act(_ctx(voices["florid"])).levels
    between = pol.act(_ctx(voices["between"])).levels
    assert clipped[0] < 2 < florid[0]                      # cooler for clipped, warmer for florid
    assert between == knobs.TODAY_LEVELS


# ── the goal ──────────────────────────────────────────────────────────

HONEST = ("Ferry runs at six. I take the first cart over. Then the second. Rain all week. "
          "River high. I keep the rope dry. Strangers pay double. Locals pay what they can. "
          "Nobody argues twice. I see the bank. I see the road. Nothing gets past me. Not "
          "carts. Not men.")
SHOUTY = ("No. Gate. Shut. Rope. Dry. Rain. River. High. Carts. Two. Men. None. Watch. "
          "Count. Wait. Sleep. Dawn. Ferry. Bank. Road. Nothing. Done. Quiet. Cold. Lamp. "
          "Low. Dark. Still. Gone. Back. Later. Never. Enough. Stop. Leave. Now. Home. Bed.")


def test_the_goal_is_flat_inside_the_band_and_a_copy_scores_lower(tmp_path):
    p = C.project(tmp_path)
    brann = next(c for c in p.characters if c.name == "Brann Kell")
    t = voice_goal.spoken_target(p, brann, None, "end")
    assert t is not None and t.measured and not t.alike and t.band > 0
    honest = voice_goal.term(t, HONEST)
    shouty = voice_goal.term(t, SHOUTY)
    copy = voice_goal.term(t, " ".join(C.by_name("Brann Kell").all_lines()[:12]))
    assert honest.in_band == 1.0 and honest.share > 0.9   # as close as he is to himself
    assert shouty.share <= honest.share                   # an exaggeration earns nothing more
    assert copy.copied > 0.5 and copy.share < honest.share
    short = voice_goal.term(t, "Gate shut. Nobody passed. Go home.")
    assert short.short
    from src.ai.sampling.reward import RewardConfig
    assert voice_goal.weight_of(short) == 0.5 * voice_goal.weight_of(honest)
    assert RewardConfig().voice_weight == 1.0


def test_a_pair_too_alike_to_tell_gives_no_voice_term(tmp_path):
    twin = dataclasses.replace(C.by_name("Brann Kell"), name="Bram Kellow", said="Bram")
    p = C.project(tmp_path, cast=list(C.CAST) + [twin])
    brann = next(c for c in p.characters if c.name == "Brann Kell")
    t = voice_goal.spoken_target(p, brann, None, "end")
    assert t is not None and t.alike and not t.measured
    assert voice_goal.term(t, HONEST) is None
    from src.ai.sampling import verify
    v = verify.verify("spoken", HONEST, voice=t, against=0, private=(), avoid=())
    assert "voice" not in v.parts and v.parts["facts"] == 1.0
    ok = verify.verify("spoken", HONEST, voice=dataclasses.replace(t, alike=False),
                       against=2, private=(), avoid=())
    assert "voice" in ok.parts and abs(ok.parts["facts"] - 1 / 3) < 1e-9


# ── an old-version policy, and a voice one ────────────────────────────

def test_an_old_version_policy_still_serves_the_old_families(tmp_path, limits):
    pol = policy.Policy.load(controller.POLICY_DIR / "chat-fast.npz")
    assert isinstance(pol, policy.LinearPolicy) and pol.model.f is features
    _tick()
    rec = capture.start("chat", SimpleNamespace(project_path=str(tmp_path / "x.json")))
    try:
        ch = controller.settings_for("chat", llm=_client(), context={
            "temperature": 0.7, "prompt": "Tell me about the keeper and her island.",
            "max_tokens": 600}, rec=rec)
    finally:
        capture.stop()
    assert ch.mode == "shadow" and ch.why == ""
    # a voice policy keeps its set; another voice version is Fixed; never mixed up
    vp = policy.LinearPolicy(policy.Model(feats=vfe))
    assert policy.save(vp, tmp_path / "v.npz")
    got = policy.Policy.load(tmp_path / "v.npz")
    assert isinstance(got, policy.LinearPolicy) and got.model.f is vfe
    with np.load(tmp_path / "v.npz") as z:
        arrays = {k: z[k] for k in z.files}
    arrays["features_set"] = np.array(["something-else"])
    np.savez(tmp_path / "w.npz", **arrays)
    assert isinstance(policy.Policy.load(tmp_path / "w.npz"), policy.Fixed)


# ── the interview through the controller ──────────────────────────────

def _voice_policy_dir(tmp_path, run="spoken-test"):
    """A voice policy that has seen every level (so it may act) and whose
    range takes in any request."""
    model = policy.Model(feats=vfe)
    model.seen[:] = 100
    pol = policy.LinearPolicy(model)
    folder = tmp_path / "policies"
    folder.mkdir(exist_ok=True)
    policy.save(pol, folder / f"{run}.npz", run=run)
    with np.load(folder / f"{run}.npz") as z:
        arrays = {k: z[k] for k in z.files}
    arrays["range_mean"] = np.zeros(vfe.CONTEXT_DIM)
    arrays["range_spread"] = np.full(vfe.CONTEXT_DIM, 50.0)
    arrays["baseline_v"] = np.array([0.95])
    np.savez(folder / f"{run}.npz", **arrays)
    return folder


def _ask(tmp_path, p, question=QUESTION, model="fast"):
    from src.ai import character_interview as ci
    brann = next(c for c in p.characters if c.name == "Brann Kell")
    return ci.ask(_client(model), p, brann, None, "end", [], question)


def _sent(server, i=-1):
    d = json.loads(server.sent[i])
    d.pop("logprobs", None)                 # T.1's, while recording (not part of the choice)
    return d


def test_with_the_row_fixed_the_interview_sends_exactly_todays_request(server, tmp_path,
                                                                        limits, monkeypatch):
    p = C.project(tmp_path)
    off = _ask(tmp_path, p)
    assert "_generation" not in off                        # tick off: as before, nothing logged
    today = _sent(server)
    assert today["temperature"] == 0.8 and "top_p" not in today
    monkeypatch.setattr(controller, "POLICY_DIR", _voice_policy_dir(tmp_path))
    monkeypatch.setattr(gate, "ON", {**gate.ON,
        ("spoken", "box", "fast"): gate.Entry("on", "sampling_policy.npz", "spoken-test")})
    _tick()
    model_setup.save(model_setup.server_key(URL, "fast"), fixed=True)
    fixed = _ask(tmp_path, p)
    assert _sent(server) == today and fixed["answer"] == off["answer"]
    assert fixed.get("_generation")                         # logged, at today's settings
    # OOC: never the spoken family, never logged
    _ask(tmp_path, p, "OOC: why so short?")
    assert "top_p" not in _sent(server)


def test_the_log_holds_no_name_and_no_text(server, tmp_path, limits):
    p = C.project(tmp_path)
    _tick()
    got = _ask(tmp_path, p)
    assert got.get("_generation")
    text = log.log_path().read_text(encoding="utf-8")
    for word in ("Brann", "Kell", "ferry", "Quiet", "want", "Saltmere"):
        assert word not in text
    row = [json.loads(l) for l in text.splitlines() if l.strip()][-1]
    assert row["task"] == "spoken" and len(row["voice"]["measures"]) == 8
    assert set(row["voice"]) >= {"measures", "fit", "in_band", "copied", "share", "words", "own"}
    assert "facts" in row["verdict"]["parts"] and "voice" in row["verdict"]["parts"]


# ── the writer's word ─────────────────────────────────────────────────

def test_the_question_lines_wording_and_it_is_refused_when_may_ask_refuses(tmp_path):
    from src.ui import interview_voice as iv
    _tick(questions=True)
    asking._reset_for_tests(session_replies=10)
    chat = SimpleNamespace()
    turn = {"question": QUESTION, "answer": ANSWER}
    interview = {"id": "iv1", "character_id": "p0", "name": "Brann Kell", "turns": [turn]}
    proj = SimpleNamespace(project_path=str(tmp_path / "Saltmere.writerproj"))
    assert iv.after_answer(chat, turn, "gen0001", proj, interview)
    html = iv.html_under(chat, turn)
    assert "Did that sound like Brann Kell?" in html
    assert ">Like them<" in html and ">Not like them<" in html and ">Not now<" in html
    # one a day in all kinds: the next is refused, and noted for Look over instead
    chat2 = SimpleNamespace()
    turn2 = dict(turn)
    interview2 = dict(interview, turns=[turn2])
    assert not asking.may_ask("reply")
    assert not iv.after_answer(chat2, turn2, "gen0002", proj, interview2)
    assert iv.html_under(chat2, turn2) == ""
    # the chat's own question is refused by the same gate
    from src.ui import reply_feedback as rf
    assert not rf.due(ANSWER + " " + ANSWER, generation_id="g9")


def _interview_kept(p, gen_answer=ANSWER):
    from src.ai import character_interview as ci
    brann = next(c for c in p.characters if c.name == "Brann Kell")
    iv = ci.new(brann, None, "end", "the end")
    iv["turns"].append({"question": QUESTION, "answer": gen_answer, "ooc": False})
    assert ci.keep(p, iv)
    return iv


@pytest.fixture(scope="module")
def qapp():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def test_the_interview_shows_in_look_over_with_its_own_two_answers(qapp, tmp_path):
    p = C.project(tmp_path)
    _tick()
    iv = _interview_kept(p)
    assert asking.offer("interview", "gen0003", p,
                        {"character": iv["character_id"], "interview": iv["id"], "turn": 0,
                         "check": asking.check_of(ANSWER)}, words=60, task="spoken")
    got = asking.read(asking.waiting(p)[0])
    assert got.name == "Brann Kell" and got.asked == QUESTION and got.reply == ANSWER
    from src.ui import look_over
    box = look_over.LookOver(None, project=p)
    box.show()
    qapp.processEvents()
    try:
        assert len(box.rows) == 1
        links = box.rows[0].links.text()
        assert "Did that sound like Brann Kell?" in links
        assert "Like them" in links and "Not like them" in links and "Good" not in links
    finally:
        box.close()
    # the interview deleted: dropped without a word
    from src.ai import character_interview as ci
    ci.delete(p, iv["character_id"], iv["id"])
    assert asking.waiting(p) == []
    # an unreadable file drops nothing
    iv2 = _interview_kept(p)
    asking.offer("interview", "gen0004", p, {"character": iv2["character_id"],
                                             "interview": iv2["id"], "turn": 0,
                                             "check": asking.check_of(ANSWER)}, words=60)
    from src.data import readiness_state as rs
    rs.read_path(p).write_text("{not json", encoding="utf-8")
    assert len(asking.waiting(p)) == 1


def test_an_answer_from_either_place_reaches_the_human_head(qapp, server, tmp_path, limits,
                                                            monkeypatch):
    monkeypatch.setattr(controller, "POLICY_DIR", _voice_policy_dir(tmp_path))
    monkeypatch.setattr(gate, "ON", {**gate.ON,
        ("spoken", "box", "fast"): gate.Entry("shadow", "sampling_policy.npz", "spoken-test")})
    p = C.project(tmp_path)
    _tick(questions=True)
    first = _ask(tmp_path, p)
    second = _ask(tmp_path, p)
    g1, g2 = first["_generation"], second["_generation"]
    assert controller.drain()
    live = controller.policy_for("spoken-test")
    assert live.model.verifier.count == 2 and live.model.human.count == 0
    # 1. the line under the answer
    from src.ui import interview_voice as iv
    asking._reset_for_tests(session_replies=10)
    chat = SimpleNamespace()
    turn = {"question": QUESTION, "answer": first["answer"]}
    kept = {"id": "x", "character_id": "p0", "name": "Brann Kell", "turns": [turn]}
    assert iv.after_answer(chat, turn, g1, p, kept)
    assert iv.answer(chat, 1, "like") == iv.THANKS
    # 2. Look over replies
    ivk = _interview_kept(p, second["answer"])
    assert asking.offer("interview", g2, p, {"character": ivk["character_id"],
                                             "interview": ivk["id"], "turn": 0,
                                             "check": asking.check_of(second["answer"])},
                        words=60, task="spoken")
    from src.ui import look_over
    box = look_over.LookOver(None, project=p)
    box.show()
    qapp.processEvents()
    box.rows[0].choose("unlike")
    box.on_done()
    assert controller.drain()
    live = controller.policy_for("spoken-test")
    assert live.model.human.count == 2
    rows = {r["generation"]: r for r in log.read(task="spoken").steps}
    assert rows[g1]["human"]["label"] == "like" and rows[g1]["human"]["worth"] == 1.0
    assert rows[g2]["human"] == {"label": "unlike", "worth": -0.5, "where": "looked_over"}


def test_with_agreement_under_four_in_five_the_voice_term_is_off(tmp_path):
    def row(in_band, label):
        return {"task": "spoken", "voice": {"in_band": in_band},
                "human": {"label": label, "worth": 1.0}}
    good = [row(1.0, "like")] * 17 + [row(0.3, "unlike")] * 3
    assert voice_goal.agreement(good).share == 1.0 and not voice_goal.agreement(good).off
    bad = [row(1.0, "like")] * 14 + [row(1.0, "unlike")] * 6           # 70%
    a = voice_goal.agreement(bad)
    assert a.answers == 20 and abs(a.share - 0.7) < 1e-9 and a.off
    assert not voice_goal.agreement(bad[:19]).off                      # too few to say
    # in the app: from the log, the voice part leaves V
    path = log.log_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        for i, r in enumerate(bad):
            f.write(json.dumps({"v": 1, "episode": f"e{i}", "generation": f"g{i}", "step": 0,
                                "task": "spoken", "voice": r["voice"]}) + "\n")
            f.write(json.dumps({"v": 1, "generation": f"g{i}", "human": r["human"],
                                "when": 1.0}) + "\n")
    assert not voice_goal.voice_on("spoken") and voice_goal.voice_on("voiced")
    t = voice_goal.Target(family="spoken", measures=_measures("Brann Kell"), band=1.3,
                          name="Brann Kell",
                          cast=vf.cast_of({p.name: p.all_lines() for p in C.CAST}))
    from src.ai.sampling import verify
    v = verify.verify("spoken", HONEST, voice=t, against=0, private=(), avoid=())
    assert "voice" not in v.parts                       # off until the measure is mended


def test_the_agreement_script_reports_from_a_log(tmp_path):
    path = tmp_path / "log.jsonl"
    with open(path, "w", encoding="utf-8") as f:
        f.write(json.dumps({"v": 1, "episode": "e1", "generation": "g1", "step": 0,
                            "task": "spoken", "voice": {"in_band": 1.0}}) + "\n")
        f.write(json.dumps({"v": 1, "generation": "g1", "human": {"label": "like",
                                                                    "worth": 1.0},
                            "when": 1.0}) + "\n")
    out = subprocess.run([sys.executable, str(ROOT / "scripts" / "sampling_voice_agreement.py"),
                          "--log", str(path), "--json"], capture_output=True, text=True,
                         cwd=str(ROOT), timeout=120)
    got = json.loads(out.stdout)
    assert got["spoken"]["answers"] == 1 and got["spoken"]["share"] == 1.0
    assert got["voiced"]["answers"] == 0


# ── nothing heavy reaches the app ─────────────────────────────────────

def test_the_new_modules_import_without_gymnasium_torch_or_sklearn():
    code = ("import sys\n"
            "class Block:\n"
            "    def find_spec(self, name, path=None, target=None):\n"
            "        if name.split('.')[0] in ('gymnasium', 'torch', 'sklearn'):\n"
            "            raise ImportError(name)\n"
            "sys.meta_path.insert(0, Block())\n"
            "from src.ai.sampling import voice_features, voice_goal, controller, policy\n"
            "import src.ui.interview_voice\n"
            "print('ok')\n")
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True,
                         cwd=str(ROOT), timeout=120)
    assert out.stdout.strip().endswith("ok"), out.stderr[-500:]


def test_the_shipped_policies_are_unchanged_and_no_voice_entry_is_gated_unmeasured():
    for run in ("chat-fast", "chat-gemma-4"):
        assert isinstance(policy.Policy.load(controller.POLICY_DIR / f"{run}.npz"),
                          policy.LinearPolicy)
    for (task, _e, _m), entry in gate.ON.items():
        if task in knobs.VOICE_TASKS:
            path = controller.gated_path(entry.run)
            got = policy.Policy.load(path)
            assert isinstance(got, policy.LinearPolicy) and got.model.f is vfe
