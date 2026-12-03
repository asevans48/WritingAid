"""Voice profiling's own model, any task on its own server (piece V.6).

Fake models, and a fake OpenAI-compatible server on 127.0.0.1 (shut down
after each test). No real model, no real network. The settings file is a
temporary one; the writer's ``~/.creativeos/config.json`` is never read.
"""

import json
import random
import shutil
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from src.ai import task_server, voice_llm, voice_naming as vn, voice_profiles as vp
from src.ai import voice_groups as vg
from src.config import creativeos_config as cc
from src.data import voice_groups_store as vgs
from src.data import voice_ratings as vr


# ── Settings in a temporary file ─────────────────────────────────────

@pytest.fixture(autouse=True)
def cfg(tmp_path, monkeypatch):
    folder = tmp_path / "creativeos"
    monkeypatch.setattr(cc, "CREATIVEOS_DIR", folder)
    monkeypatch.setattr(cc, "CREATIVEOS_CONFIG_FILE", folder / "config.json")
    monkeypatch.setattr(cc, "LEGACY_WRITER_CONFIG", tmp_path / "no_legacy.json")
    monkeypatch.setattr(cc, "TRAINED_MODELS_REGISTRY", folder / "trained_models.json")
    monkeypatch.setattr(cc, "_instance", None)
    task_server.reset()
    task_server.set_notifier(None)
    voice_llm.forget()
    yield cc.get_creativeos_config()
    task_server.reset()
    task_server.set_notifier(None)
    voice_llm.forget()


# ── A fake OpenAI-compatible server ──────────────────────────────────

class FakeServer:
    def __init__(self, reply="NAME: Server voice\nDESCRIPTION: From the server.",
                 models=("qwen3.5-122b", "small-one")):
        self.reply = reply
        self.models = list(models)
        self.requests = []
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def _send(self, data, code=200):
                body = json.dumps(data).encode()
                self.send_response(code)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def do_GET(self):
                outer.requests.append(("GET", self.path, self.headers.get("Authorization"),
                                       None))
                if self.path.endswith("/models"):
                    self._send({"data": [{"id": m} for m in outer.models]})
                else:
                    self._send({}, 404)

            def do_POST(self):
                n = int(self.headers.get("Content-Length") or 0)
                payload = json.loads(self.rfile.read(n) or b"{}")
                outer.requests.append(("POST", self.path, self.headers.get("Authorization"),
                                       payload))
                reply = outer.reply(payload) if callable(outer.reply) else outer.reply
                self._send({"choices": [{"message": {"content": reply}}]})

        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self.httpd.server_address[1]}"
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self.thread.start()

    def close(self):
        self.httpd.shutdown()
        self.httpd.server_close()
        self.thread.join(5)


@pytest.fixture
def server():
    s = FakeServer()
    yield s
    s.close()


def _closed_port() -> str:
    import socket
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    return f"http://127.0.0.1:{port}"


class FakeLLM:
    def __init__(self, *replies, model="fake-local", local=False):
        self.replies = list(replies) or ["NAME: Plain\nDESCRIPTION: Plain."]
        self.prompts = []
        self.model = model
        self.compact_prompts = local

    def generate_text(self, prompt, system_prompt=None, max_tokens=0, temperature=0.7, **kw):
        self.prompts.append(prompt)
        return self.replies.pop(0) if len(self.replies) > 1 else self.replies[0]


PROFILE = ("DICTION: Plain, concrete words; no Latinate fuss.\n"
           "RHYTHM: Short sentences that stop and look.\n"
           "IMAGERY: Weather and streets, seen not felt.\n"
           "AVOID: Long clauses and abstractions.")


# ── 1. The setting and its format ────────────────────────────────────

def test_voice_profiling_is_a_task_beside_the_others():
    keys = cc.TASK_MODEL_KEYS
    assert "model_for_voice" in keys
    assert keys.index("model_for_critique") < keys.index("model_for_voice") < keys.index(
        "model_for_general")
    assert cc.TASK_MODEL_LABELS["model_for_voice"] == "Voice profiling"
    assert cc.SHARED_LLM_DEFAULTS["model_for_voice"] == ""
    assert "Writing & rephrasing" in cc.TASK_MODEL_HELP["model_for_voice"]


@pytest.mark.parametrize("url,model", [
    ("http://192.168.1.50:8080/v1", "qwen3.5:122b"),     # Ollama-style name with a colon
    ("minipc.local:11434", ""),                          # the server's default model
    ("https://box.example:443/v1", "org/Model-7B@q4"),
])
def test_a_server_spec_round_trips(url, model):
    spec = cc.format_task_model_spec("server", url=url, model=model)
    assert spec == f"server:{url}|{model}"
    assert cc.parse_task_model_spec(spec) == {"kind": "server", "url": url, "model": model}
    assert cc.format_task_model_spec("server", url="", model="x") == ""


def test_an_old_settings_file_opens_and_every_task_is_as_before(cfg, tmp_path):
    old = {"model_for_rephrase": "", "model_for_critique": "cloud:claude",
           "default_llm": "claude", "max_loaded_models": 2}
    cc.CREATIVEOS_CONFIG_FILE.parent.mkdir(parents=True, exist_ok=True)
    cc.CREATIVEOS_CONFIG_FILE.write_text(json.dumps(old))
    cc._instance = None
    c = cc.get_creativeos_config()
    assert c.get("model_for_voice") == ""
    assert c.resolve_task_model("critique")["spec"] == {"kind": "cloud", "provider": "claude",
                                                        "model": None}
    assert c.resolve_task_model("voice")["source"] == "fallback"
    assert not voice_llm.configured()


def test_an_older_app_reads_a_server_spec_as_a_missing_model():
    """An older app's parser had no ``server:`` kind: it took the whole string
    as a trained model's name, which is never registered, so the task fell
    through to its next tier. The new parser keeps that for other prefixes."""
    assert cc.parse_task_model_spec("serverx:foo") == {"kind": "trained", "name": "serverx:foo"}
    c = cc.get_creativeos_config()
    c.settings["model_for_plot"] = "server:|"           # no address: not usable
    assert c.resolve_task_model("plot")["source"] == "fallback"


def test_the_key_is_kept_beside_the_other_keys_by_address_not_in_the_spec(cfg):
    assert task_server.remember_key("192.168.1.50:8080", "sk-secret")
    spec = task_server.spec_for("192.168.1.50:8080", "qwen")
    assert "sk-secret" not in spec
    assert task_server.key_for("http://192.168.1.50:8080/v1") == "sk-secret"
    on_disk = json.loads(cc.CREATIVEOS_CONFIG_FILE.read_text())
    assert on_disk["task_server_keys"] == {"http://192.168.1.50:8080/v1": "sk-secret"}
    assert task_server.remember_key("192.168.1.50:8080", "")
    assert task_server.key_for("192.168.1.50:8080") == ""


# ── 2. Empty means today's behaviour ─────────────────────────────────

def test_empty_voice_setting_keeps_todays_models(cfg, monkeypatch):
    critique = FakeLLM(model="critique-model")
    assert not voice_llm.configured()
    assert voice_llm.for_critique(critique) is critique
    assert voice_llm.for_background(lambda: None) is None
    by_stage = {"scene": [type("S", (), {"name": "dialogue_fit"})(),
                          type("S", (), {"name": "dialogue_problems"})()]}
    assert voice_llm.batches(by_stage, critique) == [("scene", by_stage["scene"], critique)]
    writing = FakeLLM(model="rephrase-model")
    monkeypatch.setattr(vn, "_writing_model_if_ready", lambda: writing)
    assert vn.model_if_ready() is writing


def test_the_general_model_does_not_take_over_the_voice_jobs(cfg, monkeypatch):
    cfg.settings["model_for_general"] = "cloud:gemini"
    assert cfg.resolve_task_model("voice")["source"] == "general"
    assert not voice_llm.configured()
    critique = FakeLLM()
    assert voice_llm.for_critique(critique) is critique


def test_a_broken_voice_setting_falls_back_to_todays(cfg):
    cfg.settings["model_for_voice"] = "trained:gone-model"
    assert not voice_llm.configured()


# ── 3. A task's own server ───────────────────────────────────────────

def test_a_task_server_is_asked_with_its_own_model_and_key(cfg, server, monkeypatch):
    # The app-wide server has another address and key: neither is used.
    from src.config.ai_config import get_ai_config
    monkeypatch.setitem(get_ai_config().settings, "server_url", "http://10.9.9.9:1")
    monkeypatch.setitem(get_ai_config().settings, "server_api_key", "app-wide-key")
    task_server.remember_key(server.url, "task-key")
    cfg.settings["model_for_voice"] = task_server.spec_for(server.url, "qwen3.5-122b")
    llm = voice_llm.for_critique(FakeLLM())
    assert isinstance(llm, task_server.TaskServerClient)
    assert llm.generate_text("Hello", "Be brief.", max_tokens=20) == \
        "NAME: Server voice\nDESCRIPTION: From the server."
    method, path, auth, payload = server.requests[-1]
    assert path == "/v1/chat/completions" and auth == "Bearer task-key"
    assert payload["model"] == "qwen3.5-122b"
    assert payload["messages"][0] == {"role": "system", "content": "Be brief."}


def test_any_task_can_use_its_own_server(cfg, server):
    from src.ai.task_llm import build_task_llm_override, build_llm_from_spec
    cfg.settings["model_for_plot"] = task_server.spec_for(server.url, "")
    llm = build_task_llm_override("plot")
    assert isinstance(llm, task_server.TaskServerClient)
    assert llm.generate_text("x").startswith("NAME: Server voice")
    assert "model" not in server.requests[-1][3]              # the server's default
    assert server.requests[-1][2] is None                     # no key, no header
    assert isinstance(build_llm_from_spec(task_server.spec_for(server.url, "m")),
                      task_server.TaskServerClient)


def test_the_agent_suite_caches_a_server_like_a_cloud_model(cfg, server):
    from collections import OrderedDict
    from src.ai.agent_suite import AgentSuite
    suite = AgentSuite.__new__(AgentSuite)
    suite.primary_llm = FakeLLM(model="primary")
    suite._task_local_llms = OrderedDict()
    suite._task_local_llm_cap = 2
    suite._read_max_models_from_config = lambda: 2
    cfg.settings["model_for_character"] = task_server.spec_for(server.url, "qwen")
    first = suite.get_llm_for_task("character")
    assert isinstance(first, task_server.TaskServerClient)
    assert suite.get_llm_for_task("character") is first
    assert list(suite._task_local_llms) == [f"server:{server.url}|qwen"]


def test_a_server_that_does_not_answer_hands_over_and_says_so_once(cfg):
    told = []
    task_server.set_notifier(told.append)
    stand_in = FakeLLM("the stand-in's answer", model="gemma-local")
    cfg.settings["model_for_voice"] = task_server.spec_for(_closed_port(), "qwen")
    llm = voice_llm.for_critique(stand_in)
    assert llm.generate_text("one") == "the stand-in's answer"
    assert llm.generate_text("two") == "the stand-in's answer"
    assert stand_in.prompts == ["one", "two"]
    assert len(told) == 1 and "gemma-local" in told[0] and "Voice profiling" in told[0]
    assert task_server.is_down(llm.server_url)


def test_with_nothing_to_stand_in_the_reply_is_an_error_not_an_exception(cfg):
    cfg.settings["model_for_plot"] = task_server.spec_for(_closed_port(), "qwen")
    from src.ai.task_llm import build_task_llm_override
    llm = build_task_llm_override("plot")
    assert llm.generate_text("x").startswith("Error generating text:")


def test_a_critique_server_hands_over_to_the_rest_of_the_critique_chain(cfg, monkeypatch):
    import src.ai.task_llm as tl
    default = FakeLLM("default answer", model="default-model")
    monkeypatch.setattr(tl, "build_default_llm", lambda: default)
    cfg.settings["model_for_critique"] = task_server.spec_for(_closed_port(), "big")
    llm = tl.build_critique_llm()
    assert isinstance(llm, task_server.TaskServerClient)
    assert llm.generate_text("judge this") == "default answer"


def test_settings_test_lists_the_servers_models_or_says_why(server):
    got = task_server.test(server.url)
    assert got["ok"] and got["models"] == ["qwen3.5-122b", "small-one"]
    assert all(r[0] == "GET" for r in server.requests)        # lists only, asks no model
    bad = task_server.test(_closed_port(), timeout=2)
    assert not bad["ok"] and "Couldn't reach" in bad["message"]
    assert not task_server.test("")["ok"]


def test_a_server_task_never_takes_the_on_device_lock(cfg, server):
    from src.ai.mlx_utils import MLX_GENERATE_LOCK
    cfg.settings["model_for_voice"] = task_server.spec_for(server.url, "qwen")
    llm = voice_llm.for_background(lambda: None)
    assert MLX_GENERATE_LOCK.acquire(timeout=5)
    try:                                   # another feature is generating on-device
        assert vn.ask(llm, "Name it", wait=0).startswith("NAME:")
    finally:
        MLX_GENERATE_LOCK.release()


def test_an_on_device_voice_model_is_never_loaded_for_background_work(cfg, monkeypatch):
    cfg.settings["model_for_voice"] = "mlx:some/local-model"
    built = []
    monkeypatch.setattr("src.ai.task_llm._build_local_llm",
                        lambda *a, **k: built.append(a) or FakeLLM())
    monkeypatch.setattr(voice_llm, "_resident", lambda mid: False)
    assert voice_llm.for_background(lambda: None) is None and built == []
    monkeypatch.setattr(voice_llm, "_resident", lambda mid: True)
    assert voice_llm.for_background(lambda: None) is not None and len(built) == 1
    # One on-device client for every job: its weights once.
    assert voice_llm.for_critique(FakeLLM()) is voice_llm.for_background(lambda: None)


# ── 4. The voice jobs use it ─────────────────────────────────────────

def test_voice_checks_go_to_the_voice_model_and_the_rest_stay(cfg, server):
    cfg.settings["model_for_voice"] = task_server.spec_for(server.url, "qwen")
    critique = FakeLLM(model="critique")
    fit = type("S", (), {"name": "dialogue_fit"})()
    probs = type("S", (), {"name": "dialogue_problems"})()
    echo = type("S", (), {"name": "echoes"})()
    got = voice_llm.batches({"scene": [fit, probs], "line": [echo]}, critique)
    assert [(st, [s.name for s in specs], m is critique) for st, specs, m in got] == [
        ("scene", ["dialogue_problems"], True), ("scene", ["dialogue_fit"], False),
        ("line", ["echoes"], True)]


def test_the_readiness_judge_asks_the_voice_model_for_dialogue_fit(cfg, server, monkeypatch):
    """``_judge_chapter`` with the Voice profiling model: dialogue fit is
    judged in its own request, by the server; dialogue problems by the
    Critique's model."""
    from src.ai import readiness, readiness_judge as rj
    from src.ai.readiness import CheckResult, Item
    cfg.settings["model_for_voice"] = task_server.spec_for(server.url, "qwen")
    asked = []
    monkeypatch.setattr(rj, "judge_stage",
                        lambda llm, stage, items, *a: asked.append(
                            (getattr(llm, "model", ""), [sp.name for sp, _ in items])) or 1)
    monkeypatch.setattr(rj, "voice_block", lambda p, s: "")
    readiness._load_checks()
    specs = [readiness.REGISTRY["dialogue_fit"], readiness.REGISTRY["dialogue_problems"]]
    raws = {s.name: CheckResult(check=s.name, stage=s.stage, status="problem", count=1,
                                items=[Item(start=0, end=4, text="Hi", reason="r")])
            for s in specs}
    ctx = type("C", (), {"threshold": lambda self, n: None, "words": 100})()
    monkeypatch.setattr(readiness, "_status_from", lambda *a: "ready")
    fresh = {}
    keys = {s.name: ("scan", "judged") for s in specs}
    ok = readiness._judge_chapter(None, None, "Hi there", FakeLLM(model="critique"), specs,
                                  raws, ctx, keys, fresh)
    assert ok
    assert ("critique", ["dialogue_problems"]) in asked and ("qwen", ["dialogue_fit"]) in asked
    assert fresh["dialogue_fit"]["tier"] == "model:qwen"
    assert fresh["dialogue_problems"]["tier"] == "model:critique"


def test_the_critiques_voice_reading_uses_the_voice_model(cfg, server):
    """``voice_profile.ensure`` is given ``voice_llm.for_critique(llm)`` by
    the Critique (grader_widget); with the setting empty that is the same
    model as before."""
    from pathlib import Path
    src = Path("src/ui/grader_widget.py").read_text()
    assert "for_critique(llm), progress_cb)" in src
    critique = FakeLLM()
    assert voice_llm.for_critique(critique) is critique
    cfg.settings["model_for_voice"] = task_server.spec_for(server.url, "qwen")
    assert voice_llm.for_critique(critique).model == "qwen"


# ── Ratings and groups for naming and profiles ───────────────────────

WORDS = ["door", "rain", "street", "window", "car", "light", "phone", "dog", "coat", "wall"]


def _first(rng):
    return " ".join(f"I see the {rng.choice(WORDS)}{rng.choice(['', ' again', ' and stop'])}. "
                    + ("It is cold. " if rng.random() < 0.5 else "")
                    for _ in range(rng.randint(14, 20)))


def _third(rng):
    return " ".join(f"He had wandered {rng.choice(['slowly', 'idly', 'warily'])} past the "
                    f"{rng.choice(WORDS)} towards the old harbour, where the boats had lain "
                    f"for years" + rng.choice(["", ", and thought of the coat his father had left"])
                    + "." for _ in range(rng.randint(5, 8)))


@pytest.fixture(scope="module")
def _built(tmp_path_factory):
    from src.data.rephrase_database import RephraseDatabase
    folder = tmp_path_factory.mktemp("voice_v6")
    db = RephraseDatabase(folder / "ratings.db")
    rng = random.Random(2)
    paths = {n: str(folder / f"{n}.writerproj") for n in ("Near", "Far")}
    for name, make in (("Near", _first), ("Far", _third)):
        for i in range(32):
            db.log(f"{name} passage {i}", f"{name} rewrite {i}", source_type="rephrase",
                   surrounding_before=make(rng), project_path=paths[name], rating="good")
    db._conn().close()
    db._local.conn = None
    return folder / "ratings.db", paths


@pytest.fixture
def made(_built, tmp_path):
    from src.data.rephrase_database import RephraseDatabase
    src, paths = _built
    shutil.copy(src, tmp_path / "ratings.db")
    db = RephraseDatabase(tmp_path / "ratings.db")
    vgs.run_check(db)
    yield db, paths
    try:
        db._conn().close()
    except Exception:
        pass


def gid_of(db, paths, name):
    return vr.overview(db)["sources"][vg.source_key(paths[name])]["group"]


def test_naming_uses_the_voice_server_and_not_the_rephrase_model(cfg, made, server,
                                                                 monkeypatch):
    db, _ = made
    writing = FakeLLM("NAME: Rephrase name\nDESCRIPTION: No.")
    monkeypatch.setattr(vn, "_writing_model_if_ready", lambda: writing)
    names = iter(["NAME: Clipped looker\nDESCRIPTION: Short.",
                  "NAME: Harbour drifter\nDESCRIPTION: Long."])
    server.reply = lambda payload: next(names)
    cfg.settings["model_for_voice"] = task_server.spec_for(server.url, "qwen")
    got = vn.name_groups(db)
    assert len(got["named"]) == 2 and writing.prompts == []
    assert {g["name"] for g in vgs.load_state()["groups"].values()} == {
        "Clipped looker", "Harbour drifter"}
    assert all(r[3]["model"] == "qwen" for r in server.requests if r[0] == "POST")


def test_naming_with_the_setting_empty_uses_the_rephrase_model(cfg, made, monkeypatch):
    db, _ = made
    writing = FakeLLM("NAME: One\nDESCRIPTION: A.", "NAME: Two\nDESCRIPTION: B.")
    monkeypatch.setattr(vn, "_writing_model_if_ready", lambda: writing)
    assert len(vn.name_groups(db)["named"]) == 2 and len(writing.prompts) == 2


# ── 5. Model-made voice profiles ─────────────────────────────────────

def test_profiles_are_written_for_each_group_and_the_writer_with_model_and_date(cfg, made):
    db, paths = made
    llm = FakeLLM(PROFILE, model="qwen3.5-122b")
    got = vp.make_profiles(db, llm, asked=True)
    near, far = gid_of(db, paths, "Near"), gid_of(db, paths, "Far")
    assert sorted(got["made"]) == sorted([near, far, vp.YOU])
    profiles = vp.load()
    e = profiles[near]
    assert e["text"].splitlines() == [
        "Diction: Plain, concrete words; no Latinate fuss.",
        "Rhythm: Short sentences that stop and look.",
        "Imagery: Weather and streets, seen not felt.",
        "Avoid: Long clauses and abstractions."]
    assert e["model"] == "qwen3.5-122b" and e["made_at"][:4].isdigit() and not e["edited"]
    assert vp.profiles_path().parent == vgs.groups_path().parent
    # The prompt: the group's own passages and its V.1 numbers.
    first = llm.prompts[0]
    assert "Measured over their rated passages:" in first and "sentence length" in first
    assert "DICTION:" in first and "AVOID:" in first
    near_prompt = next(p for p in llm.prompts if "Near passage" in p or "I see the" in p)
    assert "harbour" not in near_prompt
    assert "from all their voices" in llm.prompts[-1]


def test_profiles_are_redone_only_when_asked_or_when_the_samples_change(cfg, made):
    db, paths = made
    vp.make_profiles(db, FakeLLM(PROFILE), asked=True)
    again = FakeLLM(PROFILE)
    cfg.settings["model_for_voice"] = "cloud:claude"           # set, so background runs
    assert vp.make_profiles(db, again)["made"] == [] and again.prompts == []
    # The writer moves a source: that group's samples change, so it is redone.
    near, far = gid_of(db, paths, "Near"), gid_of(db, paths, "Far")
    vr.new_group(db, "Mine", [vg.source_key(paths["Near"])])
    later = FakeLLM(PROFILE)
    got = vp.make_profiles(db, later)
    assert got["made"] and far not in got["made"]


def test_without_a_voice_model_nothing_is_written_in_the_background(cfg, made):
    db, _ = made
    before = vgs.groups_path().read_bytes()
    assert vp.make_profiles(db)["model"] is False
    assert not vp.profiles_path().exists()
    assert vgs.groups_path().read_bytes() == before
    # And start-up naming adds nothing either (today's behaviour).
    assert vn._profiles_after(db, FakeLLM(PROFILE), {}) == {}


def test_an_edited_profile_is_never_overwritten_without_asking(cfg, made):
    db, paths = made
    vp.make_profiles(db, FakeLLM(PROFILE), asked=True)
    near = gid_of(db, paths, "Near")
    assert vp.set_text(near, "Diction: my own words.")
    assert vp.get(near)["edited"] and vp.get(near)["earlier"] == [vp.get(near)["earlier"][0]]
    # Asked again for all: the edited one stays.
    vp.make_profiles(db, FakeLLM(PROFILE.replace("Plain", "Fancy")), asked=True)
    assert vp.get(near)["text"] == "Diction: my own words."
    # Its samples change: kept, and marked so V.5 can say so.
    cfg.settings["model_for_voice"] = "cloud:claude"
    vr.new_group(db, "Mine", [vg.source_key(paths["Far"])])
    state = vgs.load_state()
    if near in state["groups"]:
        state["groups"][near]["sources"] = list(state["groups"][near]["sources"]) + ["x"]
        vgs.save_state(state)
    got = vp.make_profiles(db, FakeLLM(PROFILE))
    assert vp.get(near)["text"] == "Diction: my own words."
    assert near in got["stale"] and vp.get(near)["stale"]
    # The writer says yes: replaced, and the old text kept.
    vp.make_profiles(db, FakeLLM(PROFILE), asked=True, only=[near], overwrite_edited=True)
    assert vp.get(near)["text"].startswith("Diction: Plain")
    assert "Diction: my own words." in vp.get(near)["earlier"]


@pytest.mark.parametrize("reply", ["A lovely voice.", "DICTION: only one line.",
                                   "Error generating text: down"])
def test_an_unreadable_reply_changes_nothing(cfg, made, reply):
    db, _ = made
    got = vp.make_profiles(db, FakeLLM(reply), asked=True)
    assert got["made"] == [] and got["failed"]
    assert not vp.profiles_path().exists()


def test_a_damaged_profiles_file_means_none(cfg, made):
    vp.profiles_path().parent.mkdir(parents=True, exist_ok=True)
    vp.profiles_path().write_text("{not json")
    assert vp.load() == {} and vp.short_for("g1") == ""


def test_rewrites_in_a_voice_carry_the_profile_beside_the_examples(cfg, monkeypatch):
    from src.ai import rewrite_quality as rq, voice_examples
    pick = voice_examples.ExampleChoice(
        chosen=[{"source_text": "a", "output_text": "b"}], group_id="g1", group_name="G")
    monkeypatch.setattr(voice_examples, "choose", lambda *a, **k: pick)
    before = rq.examples_prompt("passage")
    assert "THIS VOICE IN WORDS" not in before                 # no profile: as before
    vp._save({"g1": {"text": "Diction: plain.\nRhythm: short.", "signature": ""},
              vp.YOU: {"text": "Diction: mine.", "signature": ""}})
    got = rq.examples_prompt("passage")
    assert got.startswith("THIS VOICE IN WORDS (keep to it): Diction: plain. Rhythm: short.\n")
    assert got.split("\n", 1)[1] == before                     # V.4's examples stay
    pick.group_id = None                                       # Unsorted: the writer's own
    assert "Diction: mine." in rq.examples_prompt("passage")
    long = "Diction: " + "word " * 200
    vp._save({"g1": {"text": long, "signature": ""}})
    pick.group_id = "g1"
    assert len(vp.short_for("g1")) <= vp.SHORT_CHARS


def test_profiles_after_naming_only_with_a_voice_model(cfg, made, server):
    db, _ = made
    server.reply = PROFILE
    cfg.settings["model_for_voice"] = task_server.spec_for(server.url, "qwen")
    got = vn._profiles_after(db, None, {"named": []})
    assert len(got["made"]) == 3
    assert all(e["model"] == "qwen" for e in vp.load().values())


# ── 6. The screens ───────────────────────────────────────────────────

@pytest.fixture(scope="module")
def qapp():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def test_every_task_picker_offers_a_server(qapp, cfg):
    from PyQt6.QtWidgets import QComboBox
    from src.ui import per_task_model_picker as pk
    cfg.set("server_url", "http://10.9.9.9:1")                    # N.18: listed once set
    combo = QComboBox()
    state = pk.populate_task_combo(combo, "")
    labels = [combo.itemText(i) for i in range(combo.count())]
    assert any(t.strip().startswith("A server…") for t in labels)
    assert any("My model server" in t for t in labels)          # the app-wide one stays
    asked = []

    def ask(label, start, parent):
        asked.append((label, start))
        return task_server.spec_for("10.0.0.5:8080", "qwen")
    combo.blockSignals(True)
    combo.setCurrentIndex(combo.findData(pk.SERVER_SENTINEL))
    combo.blockSignals(False)
    pk.open_server_dialog(state, None, "Voice profiling", ask=ask)
    assert pk.read_task_combo_spec(state) == "server:10.0.0.5:8080|qwen"
    assert combo.currentText() == "Server: qwen on 10.0.0.5:8080"
    # Opened again: it starts from the server chosen; Cancel keeps it.
    combo.blockSignals(True)
    combo.setCurrentIndex(combo.findData(pk.SERVER_SENTINEL))
    combo.blockSignals(False)
    pk.open_server_dialog(state, None, "Voice profiling", ask=lambda *a: asked.append(a) or None)
    assert asked[-1][1] == "server:10.0.0.5:8080|qwen"
    assert pk.read_task_combo_spec(state) == "server:10.0.0.5:8080|qwen"


def test_a_saved_server_shows_in_its_row(qapp, cfg):
    from PyQt6.QtWidgets import QComboBox
    from src.ui import per_task_model_picker as pk
    combo = QComboBox()
    state = pk.populate_task_combo(combo, "server:http://box:8080/v1|qwen")
    assert combo.currentText() == "Server: qwen on box:8080"
    assert pk.read_task_combo_spec(state) == "server:http://box:8080/v1|qwen"


def test_the_server_box_tests_and_keeps_the_key(qapp, cfg, server):
    from src.ui.task_server_dialog import TaskServerDialog
    dlg = TaskServerDialog("Voice profiling")
    assert dlg.windowTitle() == "A server for Voice profiling"
    dlg.test(run=lambda work: work())
    assert "Enter the server" in dlg.status.text()
    dlg.url.setText(server.url)
    dlg.key.setText("k-123")
    dlg.test(run=lambda work: work())
    assert dlg.status.text().startswith("✓") and dlg.model.count() == 2
    assert dlg.model.currentText() == "qwen3.5-122b"
    assert server.requests[-1][2] == "Bearer k-123"
    dlg.model.setCurrentText("small-one")
    dlg._ok()
    assert dlg.result() == dlg.DialogCode.Accepted
    assert dlg.spec() == f"server:{server.url}|small-one"
    assert task_server.key_for(server.url) == "k-123"
    again = TaskServerDialog("Voice profiling", dlg.spec())
    assert again.url.text() == server.url and again.key.text() == "k-123"
    assert again.model.currentText() == "small-one"
    failing = TaskServerDialog("Plot")
    failing.url.setText(_closed_port())
    failing.test(run=lambda work: work())
    assert failing.status.text().startswith("✗")
    for d in (dlg, again, failing):
        d.deleteLater()


def test_the_settings_rows_come_from_the_task_list_with_call_lines_only():
    """Settings builds one row per ``TASK_MODEL_KEYS`` entry, so Voice
    profiling is a row there; the file over 3,000 lines gained call lines
    only (tested without building the whole Settings window)."""
    from pathlib import Path
    src = Path("src/ui/settings_dialog.py").read_text()
    assert "for key in TASK_MODEL_KEYS:" in src
    assert "combo.setToolTip(TASK_MODEL_HELP.get(key, \"\"))" in src


def test_v5_shows_edits_and_undoes_a_profile(qapp, cfg, made):
    from src.ui.voice_groups_view import VoiceGroupsView
    db, paths = made
    vp.make_profiles(db, FakeLLM(PROFILE, model="qwen"), asked=True)
    view = VoiceGroupsView(db=db)
    view.refresh()
    near = gid_of(db, paths, "Near")
    row = view._find_item(("profile", near))
    assert row is not None and row.text(0).startswith("📝 Diction: Plain")
    assert "Written by qwen" in row.toolTip(0)
    you = view._find_item(("profile", vp.YOU))
    assert you is not None and "Your voice overall" in you.text(0)
    group = view._find_item(("group", near))
    assert "Voice profile:" in group.toolTip(0) and group.child(0) is row
    from PyQt6.QtWidgets import QMenu
    menu = QMenu()
    view._fill_menu(menu, [("group", near)])
    texts = [a.text() for a in menu.actions()]
    assert "Edit voice profile…" in texts and "Rewrite it with the model…" in texts
    assert "Write the voice profiles with the model" in texts
    assert "Rename…" in texts and "Rebuild the groups" in texts      # nothing removed
    from src.ui import voice_profiles_view as vpv
    assert vpv.edit(view, near, "Diction: mine.")
    assert view._find_item(("profile", near)).text(0).endswith("· your words")
    view.undo_last()
    assert vp.get(near)["text"].startswith("Diction: Plain")
    # An edited one is not replaced when the writer says no.
    vpv.edit(view, near, "Diction: mine.")
    assert vpv.write(view, [near], confirm=False) is None
    assert vp.get(near)["text"] == "Diction: mine."
    # Search hides profile rows (they are not ratings).
    view.refresh("passage")
    assert view._find_item(("profile", near)) is None
    view.deleteLater()


def test_v5_writes_profiles_in_the_background_with_undo(qapp, cfg, made):
    from PyQt6.QtWidgets import QApplication
    from src.ui.voice_groups_view import VoiceGroupsView
    from src.ui import voice_profiles_view as vpv
    db, paths = made
    view = VoiceGroupsView(db=db)
    view.show()
    view.refresh()
    t = vpv.write(view, None, llm=FakeLLM(PROFILE))
    t.join(10)
    for _ in range(20):
        QApplication.processEvents()
    near = gid_of(db, paths, "Near")
    assert view._find_item(("profile", near)) is not None
    assert view._undo and view._undo[-1][0] == "write voice profiles"
    view.undo_last()
    assert vp.load() == {}
    view.deleteLater()


def test_v5_says_when_no_model_is_set_up(qapp, cfg, made, monkeypatch):
    from PyQt6.QtWidgets import QApplication
    from src.ui.voice_groups_view import VoiceGroupsView
    from src.ui import voice_profiles_view as vpv
    monkeypatch.setattr(vp, "_writing_model", lambda asked: None)
    db, _ = made
    view = VoiceGroupsView(db=db)
    view.show()
    view.refresh()
    vpv.write(view, None).join(10)
    for _ in range(20):
        QApplication.processEvents()
    assert "Voice profiling" in view.header.text()
    view.deleteLater()


def test_the_notice_goes_to_the_status_bar_and_stops_when_the_window_closes(qapp):
    from PyQt6.QtWidgets import QApplication, QMainWindow
    from src.ui import model_notice
    win = QMainWindow()
    model_notice.install(win)
    task_server._notice("http://a/v1", "The server didn’t answer.")
    for _ in range(5):
        QApplication.processEvents()
    assert win.statusBar().currentMessage() == "The server didn’t answer."
    from PyQt6.QtCore import QEvent
    win.deleteLater()
    QApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)
    assert task_server._notifier is None
    task_server._notice("http://b/v1", "after close")          # console only, no crash
