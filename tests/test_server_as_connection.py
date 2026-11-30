"""The server as a connection (piece L.2).

A stand-in for the writer's box on 127.0.0.1 speaking both of its real
shapes (read from the box on 29 Nov): a LiteLLM-style completions route
(``/v1/models``, ``/v1/chat/completions``, a bearer key, ``reasoning_content``
while thinking) and the FastAPI ``/tasks`` route (``POST /tasks?prompt=…&model=…``
gives ``{"job_id"}``; ``GET /tasks/{id}`` gives ``running``, then ``done`` with
``result``; an unknown id ``{"status": "unknown"}``; an unknown model stays
``running``). No real model, no real network; every fake server is shut down
after its test. The settings file is a temporary one.
"""

import json
import threading
import time
import urllib.parse
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

from src.ai import box_route, model_server, server_profiles, task_model, task_server
from src.config import creativeos_config as cc

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(autouse=True)
def cfg(tmp_path, monkeypatch):
    folder = tmp_path / "creativeos"
    monkeypatch.setattr(cc, "CREATIVEOS_DIR", folder)
    monkeypatch.setattr(cc, "CREATIVEOS_CONFIG_FILE", folder / "config.json")
    monkeypatch.setattr(cc, "LEGACY_WRITER_CONFIG", tmp_path / "no_legacy.json")
    monkeypatch.setattr(cc, "TRAINED_MODELS_REGISTRY", folder / "trained_models.json")
    monkeypatch.setattr(cc, "_instance", None)
    monkeypatch.setattr(box_route, "POLL_FIRST", 0.05)
    monkeypatch.setattr(box_route, "POLL_MOST", 0.1)
    task_model.forget()
    server_profiles.reset_memory(answered_too=True)
    yield cc.get_creativeos_config()
    task_model.forget()
    server_profiles.reset_memory(answered_too=True)
    task_server.set_notifier(None)
    task_server.set_wait_notifier(None)
    task_server.set_key_asker(None)


@pytest.fixture
def notices():
    said = []
    task_server.set_notifier(said.append)
    yield said
    task_server.set_notifier(None)


# ── The stand-in box ─────────────────────────────────────────────────

class Box:
    """Both routes, as the writer's box answers them. Options make it
    stall, refuse, think, or lack a route."""

    def __init__(self, *, chat=True, tasks=False, key=None, models=("critic", "coder", "fast"),
                 reply="Blue.", think=False, reject_thinking=False, json_tasks=False,
                 drop_route=False, model_ctx=None, props_ctx=None, timings=True,
                 stall_first=0, stall=0.0, busy_first=0, done_after=1, models_route=True,
                 chat_route=True, always_bad=False):
        self.chat, self.tasks, self.key, self.models = chat, tasks, key, list(models)
        self.reply, self.think, self.reject_thinking = reply, think, reject_thinking
        self.json_tasks, self.drop_route = json_tasks, drop_route
        self.model_ctx, self.props_ctx, self.timings = model_ctx, props_ctx, timings
        self.stall_first, self.stall, self.busy_first = stall_first, stall, busy_first
        self.done_after, self.models_route = done_after, models_route
        self.chat_route, self.always_bad = chat_route, always_bad
        self.requests, self.bodies, self.jobs, self.order = [], [], {}, []
        self.posts = 0
        self.active = self.most_active = 0
        self.lock = threading.Lock()
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def _send(self, data, code=200):
                body = json.dumps(data).encode()
                try:
                    self.send_response(code)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                except OSError:
                    pass

            def _authorised(self):
                if outer.key and self.headers.get("Authorization") != f"Bearer {outer.key}":
                    self._send({"error": {"message": "No api key passed in."}}, 401)
                    return False
                return True

            def do_GET(self):
                path, _, query = self.path.partition("?")
                outer.requests.append(("GET", path, self.headers.get("Authorization"), query))
                if not self._authorised():
                    return
                if path == "/v1/models" and outer.chat and outer.models_route:
                    entry = lambda m: dict({"id": m}, **({"context_length": outer.model_ctx}  # noqa
                                                        if outer.model_ctx else {}))
                    return self._send({"data": [entry(m) for m in outer.models]})
                if path == "/props" and outer.props_ctx:
                    return self._send({"default_generation_settings": {"n_ctx": outer.props_ctx}})
                if path == "/openapi.json" and outer.tasks:
                    return self._send(outer.openapi())
                if path.startswith("/tasks/") and outer.tasks:
                    return self._send(outer.task_state(path.split("/tasks/", 1)[1]))
                self._send({"detail": "Not Found"}, 404)

            def do_DELETE(self):
                outer.requests.append(("DELETE", self.path, self.headers.get("Authorization"),
                                       ""))
                if outer.drop_route and self.path.startswith("/tasks/"):
                    outer.jobs.pop(self.path.split("/tasks/", 1)[1], None)
                    return self._send({"dropped": True})
                self._send({"detail": "Method Not Allowed"}, 405)

            def do_POST(self):
                path, _, query = self.path.partition("?")
                n = int(self.headers.get("Content-Length") or 0)
                raw = self.rfile.read(n) if n else b""
                payload = json.loads(raw or b"{}")
                outer.requests.append(("POST", path, self.headers.get("Authorization"),
                                       payload if raw else query))
                outer.bodies.append(raw)
                if not self._authorised():
                    return
                if path == "/tasks" and outer.tasks:
                    values = payload if raw else dict(urllib.parse.parse_qsl(query))
                    job = str(uuid.uuid4())
                    outer.jobs[job] = dict(values, polls=0)
                    outer.order.append(values.get("prompt"))
                    return self._send({"job_id": job})
                if path != "/v1/chat/completions" or not outer.chat or not outer.chat_route:
                    return self._send({"detail": "Not Found"}, 404)
                if outer.always_bad:
                    return self._send({"error": "bad request"}, 400)
                with outer.lock:
                    outer.posts += 1
                    number = outer.posts
                    outer.active += 1
                    outer.most_active = max(outer.most_active, outer.active)
                try:
                    msgs = payload.get("messages") or []
                    outer.order.append(msgs[-1]["content"] if msgs else "")
                    if outer.reject_thinking and "chat_template_kwargs" in payload:
                        return self._send({"error": "unknown field chat_template_kwargs"}, 400)
                    if number <= outer.busy_first:
                        return self._send({"error": "busy"}, 503)
                    if number <= outer.stall_first or (outer.stall and not outer.stall_first):
                        time.sleep(outer.stall)
                    self._send(outer.answer(payload))
                finally:
                    with outer.lock:
                        outer.active -= 1

        class Server(ThreadingHTTPServer):
            daemon_threads = True

            def handle_error(self, request, client_address):
                pass
        self.httpd = Server(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self.httpd.server_address[1]}"
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self.thread.start()

    def answer(self, payload):
        if callable(self.reply):
            got = self.reply(payload)
            if isinstance(got, dict):
                return got
            text = got
        else:
            text = self.reply
        off = (payload.get("chat_template_kwargs") or {}).get("enable_thinking") is False
        msg = {"role": "assistant", "content": text}
        if self.think and not off:
            msg["reasoning_content"] = "The asker wants a colour. Blue is a colour."
        prompt = sum(len(m.get("content") or "") for m in payload.get("messages") or [])
        out = {"choices": [{"message": msg, "finish_reason": "stop"}],
               "usage": {"prompt_tokens": prompt // 4 + 1,
                         "completion_tokens": len(text) // 4 + 1}}
        if self.timings:
            out["timings"] = {"predicted_per_second": 40.0, "prompt_per_second": 500.0}
        return out

    def openapi(self):
        post = {"summary": "Create Task"}
        if self.json_tasks:
            post["requestBody"] = {"content": {"application/json": {"schema": {
                "$ref": "#/components/schemas/TaskIn"}}}}
        else:
            post["parameters"] = [
                {"name": "prompt", "in": "query", "required": True, "schema": {"type": "string"}},
                {"name": "model", "in": "query", "required": False,
                 "schema": {"type": "string", "default": "critic"}}]
        fetch = {"get": {"summary": "Get Task"}}
        if self.drop_route:
            fetch["delete"] = {"summary": "Drop Task"}
        return {"openapi": "3.1.0", "paths": {"/tasks": {"post": post},
                                              "/tasks/{job_id}": fetch},
                "components": {"schemas": {"TaskIn": {"properties": {
                    "prompt": {"type": "string"}, "model": {"type": "string",
                                                            "default": "critic"},
                    "system": {"type": "string"}}}}}}

    def task_state(self, job):
        got = self.jobs.get(job)
        if got is None:
            return {"status": "unknown"}
        got["polls"] += 1
        if got.get("model") and got["model"] not in self.models:
            return {"status": "running"}                 # the real box: running for ever
        if "fail" in (got.get("prompt") or ""):
            return {"status": "failed", "error": "CUDA out of memory"}
        if got["polls"] <= self.done_after:
            return {"status": "running"}
        text = self.reply if isinstance(self.reply, str) else "done"
        return {"status": "done", "result": text}

    def posts_to(self, path):
        return [r for r in self.requests if r[0] == "POST" and r[1] == path]

    def close(self):
        self.httpd.shutdown()
        self.httpd.server_close()
        self.thread.join(5)


@pytest.fixture
def boxes():
    made = []

    def make(**kw):
        b = Box(**kw)
        made.append(b)
        return b
    yield make
    for b in made:
        b.close()


class FakeLLM:
    def __init__(self, reply="the stand-in's answer", model="gemma-local"):
        self.reply, self.model, self.prompts = reply, model, []

    def generate_text(self, prompt, system_prompt=None, max_tokens=0, temperature=0.7, **kw):
        self.prompts.append(prompt)
        return self.reply


def client(url, model="critic", key="", stand_in=None, task="critique"):
    return task_server.TaskServerClient(url, model, key, task=task,
                                        fallback=(lambda: stand_in) if stand_in else None)


def setup_model(url, name="critic", **values):
    prof = server_profiles.get(url)
    prof.setdefault("models", {}).setdefault(name, {}).update(values)
    server_profiles.save(url, prof)


# ── The completions route ────────────────────────────────────────────

def test_a_model_with_no_setup_is_asked_exactly_as_before(boxes):
    """The same request, byte for byte, as model_server.chat sent before."""
    box, old = boxes(), boxes()
    msgs = [{"role": "system", "content": "Be brief."}, {"role": "user", "content": "Hello"}]
    model_server.chat(old.url, "critic", msgs, max_tokens=300, temperature=0.4)
    got = client(box.url).generate_text("Hello", "Be brief.", max_tokens=300, temperature=0.4)
    assert got == "Blue."
    assert box.bodies == old.bodies and len(box.bodies) == 1


def test_thinking_goes_off_for_a_short_question_when_the_setup_allows(boxes):
    box = boxes(think=True)
    setup_model(box.url, thinking_off=True)
    llm = client(box.url)
    llm.generate_text("Name a colour.", max_tokens=200)
    llm.generate_text("Write a chapter.", max_tokens=4000)
    short, long = box.posts_to("/v1/chat/completions")
    assert short[3]["chat_template_kwargs"] == {"enable_thinking": False}
    assert "chat_template_kwargs" not in long[3]           # a long read keeps thinking on
    setup_model(box.url, always_off=True)
    llm.generate_text("Write a chapter.", max_tokens=4000)
    assert box.posts_to("/v1/chat/completions")[-1][3]["chat_template_kwargs"]


def test_a_server_that_rejects_the_thinking_switch_is_asked_again_without_it_once(boxes):
    box = boxes(reject_thinking=True)
    setup_model(box.url, thinking_off=True)
    llm = client(box.url)
    assert llm.generate_text("Name a colour.", max_tokens=100) == "Blue."
    first, second = box.posts_to("/v1/chat/completions")
    assert "chat_template_kwargs" in first[3] and "chat_template_kwargs" not in second[3]
    assert server_profiles.model(box.url, "critic")["thinking_off"] is False   # remembered
    llm.generate_text("Again.", max_tokens=100)
    assert len(box.posts_to("/v1/chat/completions")) == 3


def test_reasoning_is_not_an_answer_and_an_empty_answer_is_asked_once_more(boxes):
    def reply(payload):
        if "chat_template_kwargs" not in payload:   # the allowance went on thinking
            return {"choices": [{"message": {"content": "", "reasoning_content": "Hmm…"},
                                 "finish_reason": "length"}]}
        return {"choices": [{"message": {"content": "<think>x</think>Blue.",
                                         "reasoning_content": "Hmm"},
                             "finish_reason": "stop"}]}
    box = boxes(reply=reply)
    assert client(box.url).generate_text("Colour?", max_tokens=60) == "Blue."
    sizes = [r[3]["max_tokens"] for r in box.posts_to("/v1/chat/completions")]
    assert sizes == [60, 60]           # S.2: once more with thinking off, not doubled


def test_an_answer_still_empty_after_thinking_is_no_answer(boxes, notices):
    box = boxes(reply=lambda p: {"choices": [{"message": {"content": "",
                                                          "reasoning_content": "…"},
                                              "finish_reason": "length"}]})
    llm = client(box.url, stand_in=FakeLLM())
    assert llm.generate_text("Colour?", max_tokens=60) == "the stand-in's answer"
    assert len(box.posts_to("/v1/chat/completions")) == 2
    assert "thinking" in notices[0] and not task_server.is_down(box.url)


def test_a_cut_off_answer_is_carried_on(boxes):
    def reply(payload):
        if len(payload["messages"]) == 1:
            return {"choices": [{"message": {"content": "The harbour was"},
                                 "finish_reason": "length"}]}
        return {"choices": [{"message": {"content": "quiet at dawn."},
                             "finish_reason": "stop"}]}
    box = boxes(reply=reply)
    got = client(box.url).generate_text("Describe.", continue_if_truncated=True)
    assert got == "The harbour was quiet at dawn."
    follow = box.posts_to("/v1/chat/completions")[1][3]["messages"]
    assert follow[1] == {"role": "assistant", "content": "The harbour was"}
    # Not asked for: not carried on (as before).
    assert client(box.url).generate_text("Describe.") == "The harbour was"


def test_an_unreadable_reply_goes_to_the_stand_in_and_is_said(boxes, notices):
    box = boxes(reply=lambda p: {"nothing": "here"})
    llm = client(box.url, stand_in=FakeLLM())
    assert llm.generate_text("x") == "the stand-in's answer"
    assert llm.last_used == "fallback" and "no answer" in notices[0]
    assert not task_server.is_down(box.url)


# ── Tries and the time limit ─────────────────────────────────────────

def test_a_server_that_times_out_twice_is_asked_three_times_each_longer(boxes, monkeypatch):
    box = boxes(stall_first=2, stall=1.2)
    setup_model(box.url, time_limit_min=0.005)          # 0.3 s, then 0.45, then 0.675
    limits, waits = [], []
    real = model_server.chat_data

    def spy(*a, **k):
        limits.append(k["timeout"])
        return real(*a, **k)
    monkeypatch.setattr(model_server, "chat_data", spy)
    monkeypatch.setattr(task_server, "_pause", lambda s, cancelled: waits.append(s))
    llm = client(box.url, stand_in=FakeLLM())
    assert llm.generate_text("x", max_tokens=50) == "Blue."
    assert len(limits) == 3 and limits[0] < limits[1] < limits[2]
    assert limits[1] == pytest.approx(limits[0] * 1.5)
    assert waits == [5.0, 30.0] and llm.last_tries == 3


def test_a_busy_server_is_tried_again_without_a_longer_limit(boxes, monkeypatch):
    box = boxes(busy_first=1)
    limits = []
    real = model_server.chat_data
    monkeypatch.setattr(model_server, "chat_data",
                        lambda *a, **k: limits.append(k["timeout"]) or real(*a, **k))
    monkeypatch.setattr(task_server, "_pause", lambda s, c: None)
    assert client(box.url).generate_text("x") == "Blue."
    assert len(limits) == 2 and limits[0] == limits[1]


@pytest.mark.parametrize("kind", ["key", "bad"])
def test_a_refused_key_and_a_wrong_question_are_asked_once(boxes, monkeypatch, kind):
    box = boxes(key="right") if kind == "key" else boxes(always_bad=True)
    monkeypatch.setattr(task_server, "_pause", lambda s, c: pytest.fail("tried again"))
    llm = client(box.url, key="wrong", stand_in=FakeLLM())
    assert llm.generate_text("x", max_tokens=50) == "the stand-in's answer"
    assert len(box.posts_to("/v1/chat/completions")) == 1
    assert not task_server.is_down(box.url)


def test_after_the_last_try_the_stand_in_answers_and_says_how_many(boxes, monkeypatch,
                                                                    notices):
    box = boxes(busy_first=9)
    monkeypatch.setattr(task_server, "_pause", lambda s, c: None)
    llm = client(box.url, stand_in=FakeLLM())
    assert llm.generate_text("x") == "the stand-in's answer"
    assert len(box.posts_to("/v1/chat/completions")) == 3
    assert "asked 3 times" in notices[0]
    assert task_model.made_by(llm, "Gemma 4") == \
        "Gemma 4, standing in for the server (asked 3 times)"
    assert task_server.is_down(box.url)


def test_cancel_during_a_wait_between_tries_ends_it(boxes, monkeypatch):
    box = boxes(busy_first=9)
    monkeypatch.setattr(task_server, "_sleep", lambda s: task_server.cancel_waits())
    llm = client(box.url, stand_in=FakeLLM())
    got = llm.generate_text("x")
    assert got.startswith("Error generating text: Cancelled")
    assert len(box.posts_to("/v1/chat/completions")) == 1


def test_the_time_limit_follows_the_size_of_the_question():
    speeds = {"write_tps": 30.0, "read_tps": 400.0}
    six_thousand = task_server.time_limit(4000, 6000, speeds)
    assert six_thousand > 200 * 2 and six_thousand < 15 * 60           # about 7 minutes
    huge = task_server.time_limit(400_000, 16_000, speeds)
    assert huge > 15 * 60                                               # not held to 15 min
    assert task_server.time_limit(100, 80, speeds) == 120               # never under 2 min
    assert task_server.time_limit(100, 80, {}) == 900                   # no speed known
    assert task_server.time_limit(100, 80, dict(speeds, time_limit_min=7)) == 420   # as typed


def test_a_stalled_server_hands_over_by_the_short_questions_limit(boxes, monkeypatch):
    box = boxes(stall=3.0)
    monkeypatch.setattr(task_server, "FLOOR_S", 0.4)
    setup_model(box.url, write_tps=30.0, tries=1)
    started = time.monotonic()
    assert client(box.url, stand_in=FakeLLM()).generate_text("x", max_tokens=5) == \
        "the stand-in's answer"
    assert time.monotonic() - started < 2.0


# ── One question at a time ───────────────────────────────────────────

def _ask_in_thread(llm, prompt, out, background=False):
    def run():
        if background:
            with task_server.background():
                out[prompt] = llm.generate_text(prompt, max_tokens=20)
        else:
            out[prompt] = llm.generate_text(prompt, max_tokens=20)
    t = threading.Thread(target=run, daemon=True)
    t.start()
    return t


def test_two_questions_to_one_address_run_one_after_the_other(boxes):
    box = boxes(stall=0.4)
    out = {}
    threads = [_ask_in_thread(client(box.url), p, out) for p in ("a", "b")]
    for t in threads:
        t.join(5)
    assert out == {"a": "Blue.", "b": "Blue."} and box.most_active == 1


def test_the_writers_question_goes_ahead_of_background_work(boxes):
    box = boxes(stall=0.5)
    out = {}
    first = _ask_in_thread(client(box.url), "first", out)
    time.sleep(0.15)
    bg = _ask_in_thread(client(box.url), "background", out, background=True)
    time.sleep(0.15)
    mine = _ask_in_thread(client(box.url), "mine", out)
    for t in (first, bg, mine):
        t.join(5)
    assert box.order == ["first", "mine", "background"]


def test_cancel_ends_the_wait_and_asks_nothing(boxes, monkeypatch):
    box = boxes(stall=0.8)
    said = []
    monkeypatch.setattr(task_server, "WAIT_NOTICE_S", 0.1)
    task_server.set_wait_notifier(lambda ev, msg: said.append((ev, msg)))
    out = {}
    first = _ask_in_thread(client(box.url), "first", out)
    time.sleep(0.1)
    second = _ask_in_thread(client(box.url), "second", out)
    time.sleep(0.35)
    task_server.cancel_waits()
    second.join(5)
    first.join(5)
    assert out["second"].startswith("Error generating text: Cancelled")
    assert box.order == ["first"]
    assert ("waiting", task_server.BUSY_MESSAGE) in said and said[-1][0] == "done"


def test_two_addresses_do_not_wait_for_each_other_and_unticked_runs_together(boxes):
    one, two = boxes(stall=0.6), boxes(stall=0.6)
    out = {}
    started = time.monotonic()
    ts = [_ask_in_thread(client(one.url), "a", out), _ask_in_thread(client(two.url), "b", out)]
    for t in ts:
        t.join(5)
    assert time.monotonic() - started < 1.1
    prof = server_profiles.get(one.url)
    prof["one_at_a_time"] = False
    server_profiles.save(one.url, prof)
    ts = [_ask_in_thread(client(one.url), p, out) for p in ("c", "d")]
    for t in ts:
        t.join(5)
    assert one.most_active == 2


# ── The key ──────────────────────────────────────────────────────────

def test_the_key_is_sent_as_a_bearer_header_on_both_routes_and_only_to_its_address(
        boxes, cfg):
    comp, tasks, other = boxes(key="k-123"), boxes(chat=False, tasks=True, key="k-123"), boxes()
    task_server.remember_key(comp.url, "k-123")
    task_server.remember_key(tasks.url, "k-123")
    task_server.build({"url": comp.url, "model": "critic"}).generate_text("x")
    task_server.build({"url": tasks.url, "model": "critic"}).generate_text("x")
    task_server.build({"url": other.url, "model": "critic"}).generate_text("x")
    assert all(r[2] == "Bearer k-123" for r in comp.requests + tasks.requests)
    assert all(r[2] is None for r in other.requests)
    assert tasks.posts_to("/tasks") and tasks.jobs


def test_a_refused_key_asks_for_the_key_once_and_is_not_down(boxes, cfg, notices, capsys):
    box = boxes(key="the-right-key")
    asked = []
    task_server.set_key_asker(asked.append)
    cfg.set("model_for_critique", task_server.spec_for(box.url, "critic"))
    task_server.remember_key(box.url, "a-wrong-key")
    llm = task_server.build({"url": box.url, "model": "critic"}, "critique",
                            fallback=lambda: FakeLLM())
    assert llm.generate_text("one") == "the stand-in's answer"
    assert llm.generate_text("two") == "the stand-in's answer"
    assert asked == [task_server.address(box.url)]             # once, not once per request
    assert len(box.posts_to("/v1/chat/completions")) == 1      # the second went straight by
    assert not task_server.is_down(box.url)
    assert "wants a key" in notices[0] and "127.0.0.1" in notices[0]
    task_server.remember_key(box.url, "the-right-key")         # the box's OK
    assert llm.generate_text("three") == "Blue."
    # The key appears in no notice, log line or stored file.
    out = capsys.readouterr()
    stored = cc.CREATIVEOS_CONFIG_FILE.read_text(encoding="utf-8")
    for key in ("the-right-key", "a-wrong-key"):
        assert key not in out.out + out.err and not any(key in n for n in notices)
        assert key not in json.dumps(json.loads(stored).get("task_server_profiles", {}))


def test_test_says_the_server_wants_a_key(boxes):
    box = boxes(key="secret")
    got = task_server.examine(box.url)
    assert not got["ok"] and got["wants_key"] and "wants a key" in got["message"]
    assert task_server.examine(box.url, "secret")["ok"]


# ── The box's /tasks route ───────────────────────────────────────────

def test_test_finds_the_tasks_route_and_its_fields(boxes):
    box = boxes(chat=False, tasks=True)
    how = box_route.find(box.url)
    assert how["in"] == "query" and how["prompt"] == "prompt" and how["model"] == "model"
    assert how["model_default"] == "critic" and not how["drop"] and not how["system"]
    got = task_server.examine(box.url, model="critic")
    assert got["ok"] and got["route"] == "tasks"
    assert "one prompt at a time" in got["message"]
    assert server_profiles.get(box.url)["route"] == "tasks"


def test_a_question_arrives_in_the_address_with_the_system_prompt_joined(boxes):
    box = boxes(chat=False, tasks=True, reply="Harbour.")
    llm = client(box.url)
    got = llm.generate_text("Name a place.", "Be brief.", max_tokens=50,
                            conversation_history=[{"role": "user", "content": "Hi"},
                                                  {"role": "assistant", "content": "Hello"}])
    assert got == "Harbour." and llm.last_route == "tasks"
    query = dict(urllib.parse.parse_qsl(box.posts_to("/tasks")[0][3]))
    assert query["model"] == "critic"
    assert query["prompt"].startswith("Be brief.") and query["prompt"].endswith("Name a place.")
    assert "Me: Hi\nYou: Hello" in query["prompt"]
    polls = [r for r in box.requests if r[0] == "GET" and r[1].startswith("/tasks/")]
    assert len(polls) == 2                                  # running, then done


def test_with_a_json_route_the_question_arrives_as_json(boxes):
    box = boxes(chat=False, tasks=True, json_tasks=True, reply="Harbour.")
    assert client(box.url).generate_text("Name a place.", "Be brief.") == "Harbour."
    body = box.posts_to("/tasks")[0][3]
    assert body == {"system": "Be brief.", "prompt": "Name a place.", "model": "critic",
                    }


def test_send_then_fetch_not_yet_failed_and_a_new_client(boxes):
    box = boxes(chat=False, tasks=True, reply="Kept.", done_after=2)
    number = box_route.send(box.url, "Name a place.", "critic")
    with pytest.raises(box_route.NotYet):
        box_route.fetch(box.url, number)
    with pytest.raises(box_route.NotYet):
        box_route.fetch(box.url, number)
    assert box_route.fetch(box.url, number) == "Kept."
    assert box_route.fetch(box.url, number) == "Kept."     # fetched again: the same answer
    failed = box_route.send(box.url, "please fail", "critic")
    with pytest.raises(model_server.ServerError) as e:
        box_route.fetch(box.url, failed)
    assert e.value.kind == "failed" and "CUDA out of memory" in str(e.value)
    with pytest.raises(model_server.ServerError) as e:
        box_route.fetch(box.url, "no-such-number")
    assert e.value.kind == "unknown"                        # not done, not failed


def test_a_model_name_the_box_does_not_list_is_never_sent(boxes, cfg, notices):
    comp = boxes(models=("critic", "coder", "fast"))
    tasks = boxes(chat=False, tasks=True)
    assert task_server.examine(comp.url)["ok"]             # its list: critic, coder, fast
    llm = client(tasks.url, model="no-such-model", stand_in=FakeLLM())
    assert llm.generate_text("x") == "the stand-in's answer"
    assert not tasks.posts_to("/tasks") and "no model called" in notices[0]


def test_a_long_question_goes_by_completions_not_in_the_address(boxes, notices):
    comp = boxes(reply="By completions.")
    tasks = boxes(chat=False, tasks=True)
    long = "word " * 3000
    lonely = client(tasks.url, stand_in=FakeLLM())
    assert lonely.generate_text(long) == "the stand-in's answer"      # no neighbour known yet
    assert not tasks.posts_to("/tasks") and "too long" in notices[0]
    assert task_server.examine(comp.url)["ok"]
    assert task_server.examine(tasks.url)["ok"]
    got = client(tasks.url).generate_text(long)
    assert got == "By completions." and not tasks.posts_to("/tasks")[1:]


def test_a_task_past_its_limit_is_failed_and_dropped_when_the_box_can(boxes, monkeypatch):
    box = boxes(chat=False, tasks=True, drop_route=True, models=())   # never finishes
    setup_model(box.url, "critic", time_limit_min=0.005, tries=1)
    llm = client(box.url, stand_in=FakeLLM())
    assert llm.generate_text("x") == "the stand-in's answer"
    assert [r for r in box.requests if r[0] == "DELETE"]
    plain = boxes(chat=False, tasks=True, models=())
    setup_model(plain.url, "critic", time_limit_min=0.005, tries=1)
    assert client(plain.url, stand_in=FakeLLM()).generate_text("x") == "the stand-in's answer"
    assert not [r for r in plain.requests if r[0] == "DELETE"]


def test_cancel_on_a_tasks_question_sends_nothing_to_the_box(boxes):
    box = boxes(chat=False, tasks=True, drop_route=True, models=())   # never finishes
    out = {}
    t = _ask_in_thread(client(box.url), "x", out)
    time.sleep(0.4)
    task_server.cancel_waits()
    t.join(5)
    assert out["x"].startswith("Error generating text: Cancelled")
    assert not [r for r in box.requests if r[0] == "DELETE"] and box.jobs   # kept on the box


def test_an_untested_address_is_asked_by_completions_then_by_tasks(boxes):
    both, tasks_only = boxes(tasks=True), boxes(chat=False, tasks=True, reply="T.")
    assert client(both.url).generate_text("x") == "Blue."           # completions first
    assert not both.posts_to("/tasks")
    assert client(tasks_only.url).generate_text("x") == "T."
    assert tasks_only.posts_to("/tasks")


# ── Test says what the box can do ────────────────────────────────────

def test_test_fills_the_names_the_thinking_tick_and_the_two_speeds(boxes, cfg):
    box = boxes(think=True, model_ctx=32768)
    cfg.set("model_for_plot", "cloud:claude")
    before = json.loads(cc.CREATIVEOS_CONFIG_FILE.read_text(encoding="utf-8"))
    got = task_server.examine(box.url, model="critic")
    assert got["ok"] and got["models"] == ["critic", "coder", "fast"]
    setup = server_profiles.model(box.url, "critic")
    assert setup["thinking_off"] is True and setup["thinks"] is True
    assert setup["write_tps"] == 40.0 and setup["read_tps"] == 500.0
    assert "about 30 words a second" in got["message"] and "375" in got["message"]
    assert "Context size: 32,768 tokens." in got["message"]
    assert "thinks before answering" in got["message"]
    after = json.loads(cc.CREATIVEOS_CONFIG_FILE.read_text(encoding="utf-8"))
    assert set(after) - set(before) == {"task_server_profiles"}
    assert {k: v for k, v in after.items() if k != "task_server_profiles"} == before
    # The reading was about 1,000 words of filler, never the writer's.
    reading = max((r[3]["messages"][0]["content"] for r in box.posts_to("/v1/chat/completions")),
                  key=len)
    assert 900 < len(reading.split()) < 1200


def test_test_says_not_reported_and_measures_without_timings(boxes):
    box = boxes(timings=False)
    got = task_server.examine(box.url)
    assert "Context size: not reported." in got["message"]
    setup = server_profiles.model(box.url, "critic")
    assert setup["write_tps"] and setup["read_tps"]                # from usage and the clock
    assert "answers without thinking first" in got["message"]


def test_a_context_size_from_props(boxes):
    box = boxes(props_ctx=65536)
    assert "65,536" in task_server.examine(box.url)["message"]


def test_a_server_with_models_but_no_chat_route_gets_the_plain_sentence(boxes):
    box = boxes(chat_route=False)
    got = task_server.examine(box.url)
    assert not got["ok"] and got["message"] == task_server.NO_CHAT


# ── Settings and projects (rule 11) ──────────────────────────────────

def test_the_settings_file_gains_nothing_without_a_test(boxes, cfg):
    box = boxes()
    cfg.set("model_for_plot", task_server.spec_for(box.url, "critic"))
    before = cc.CREATIVEOS_CONFIG_FILE.read_bytes()
    llm = task_server.build({"url": box.url, "model": "critic"}, "plot")
    for _ in range(3):
        assert llm.generate_text("x") == "Blue."
    assert cc.CREATIVEOS_CONFIG_FILE.read_bytes() == before
    assert server_profiles.last_answered(box.url).startswith("last answered")


def test_an_older_settings_file_opens_unchanged(tmp_path, monkeypatch):
    path = tmp_path / "old" / "config.json"
    path.parent.mkdir()
    text = json.dumps({"default_llm": "claude", "model_for_plot":
                       "server:http://10.0.0.50:4000/v1|critic"}, indent=2)
    path.write_text(text, encoding="utf-8")
    monkeypatch.setattr(cc, "CREATIVEOS_DIR", path.parent)
    monkeypatch.setattr(cc, "CREATIVEOS_CONFIG_FILE", path)
    monkeypatch.setattr(cc, "_instance", None)
    assert server_profiles.get("10.0.0.50:4000") == {}
    assert server_profiles.model("10.0.0.50:4000", "critic")["set_up"] is False
    assert server_profiles.last_answered("10.0.0.50:4000") == "has not answered yet"
    assert path.read_text(encoding="utf-8") == text


@pytest.mark.parametrize("kind", ["novel", "video_series", "podcast", "editorial_series",
                                  "journalism"])
def test_a_project_of_each_kind_opens_and_saves_unchanged(kind, cfg, tmp_path, monkeypatch,
                                                          boxes):
    import sys
    from datetime import datetime
    import src.models.project as model
    sys.path.insert(0, str(ROOT / "scripts"))
    from kind_samples import build
    from src.models.project import WriterProject

    class Frozen(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime(2026, 11, 30, 9, 0, 0)
    monkeypatch.setattr(model, "datetime", Frozen)
    folder = tmp_path / "proj"
    p = build(kind, folder)
    WriterProject.load_project(p.project_path).save_project(p.project_path)

    def files():
        return {f: f.read_bytes() for f in folder.rglob("*") if f.is_file()}
    before = files()
    box = boxes()
    assert task_server.examine(box.url)["ok"]
    for key in cc.TASK_MODEL_KEYS:
        cfg.set(key, task_server.spec_for(box.url, "critic"))
    task_model.forget()
    WriterProject.load_project(p.project_path).save_project(p.project_path)
    assert files() == before


def test_a_novel_from_before_opens_and_saves_byte_for_byte(cfg, monkeypatch, boxes):
    import shutil
    import sys
    from datetime import datetime
    import src.models.project as model
    sys.path.insert(0, str(Path(__file__).parent))
    from test_project_compat import _v1_project_dir
    from src.models.project import WriterProject

    class Frozen(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime(2026, 11, 30, 9, 0, 0)
    monkeypatch.setattr(model, "datetime", Frozen)
    d, path = _v1_project_dir()
    try:
        WriterProject.load_project(str(path)).save_project(str(path))
        first = {f: f.read_bytes() for f in d.rglob("*") if f.is_file()}
        box = boxes()
        task_server.examine(box.url)
        cfg.set("model_for_book", task_server.spec_for(box.url, "critic"))
        WriterProject.load_project(str(path)).save_project(str(path))
        assert {f: f.read_bytes() for f in d.rglob("*") if f.is_file()} == first
    finally:
        shutil.rmtree(d, ignore_errors=True)


# ── The A server… box ────────────────────────────────────────────────

@pytest.fixture
def qapp():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def test_the_box_lists_the_models_and_shows_a_setup_under_the_chosen_one(qapp, boxes, cfg):
    from src.ui.task_server_dialog import TaskServerDialog
    box = boxes(think=True)
    dlg = TaskServerDialog("Critique & analysis")
    try:
        dlg.url.setText(box.url)
        dlg.model.setCurrentText("critic")
        dlg.test(run=lambda work: work())
        assert dlg.status.text().startswith("✓")
        names = [dlg.models.item(i).text() for i in range(dlg.models.count())]
        assert names == ["critic", "coder", "fast"]
        assert dlg.models.currentItem().text() == "critic" and not dlg.setup.isHidden()
        assert dlg.thinking_off.isChecked() and dlg.time_limit.text() == "Automatic"
        assert dlg.tries.value() == 3 and (dlg.wait1.value(), dlg.wait2.value()) == (5, 30)
        assert "words a second written" in dlg.speed.text()
        dlg.tries.setValue(5)
        dlg.one_at_a_time.setChecked(False)
        dlg._ok()
        assert server_profiles.model(box.url, "critic")["tries"] == 5
        assert server_profiles.get(box.url)["one_at_a_time"] is False
        assert dlg.spec() == f"server:{box.url}|critic"
    finally:
        dlg.deleteLater()


def test_remove_asks_first(qapp, boxes):
    from src.ui.task_server_dialog import TaskServerDialog
    asked = []
    answer = {"yes": False}
    dlg = TaskServerDialog("Plot / outline generation",
                           confirm_remove=lambda n: asked.append(n) or answer["yes"])
    try:
        dlg.add_model("fast")
        dlg.add_model("critic")
        assert not dlg.remove_model() and asked == ["critic"] and dlg.models.count() == 2
        answer["yes"] = True
        assert dlg.remove_model() and dlg.models.count() == 1
    finally:
        dlg.deleteLater()


def test_a_model_with_no_setup_keeps_the_settings_file_as_it_was_on_ok(qapp, boxes, cfg):
    from src.ui.task_server_dialog import TaskServerDialog
    box = boxes()
    cfg.save()
    before = json.loads(cc.CREATIVEOS_CONFIG_FILE.read_text(encoding="utf-8"))
    dlg = TaskServerDialog("Plot / outline generation")
    try:
        dlg.url.setText(box.url)
        dlg._ok()
    finally:
        dlg.deleteLater()
    after = json.loads(cc.CREATIVEOS_CONFIG_FILE.read_text(encoding="utf-8"))
    assert "task_server_profiles" not in after and after.keys() == before.keys()


def test_the_box_asked_for_a_key_is_headed_so_and_scrolls_at_1024x600(qapp):
    from PyQt6.QtWidgets import QScrollArea
    from src.ui.task_server_dialog import TaskServerDialog
    dlg = TaskServerDialog("Critique & analysis", "server:http://10.0.0.50:4000/v1|critic",
                           wants_key="http://10.0.0.50:4000/v1")
    try:
        assert dlg.key_head.text() == "The server at 10.0.0.50 wants a key"
        assert dlg.every.isHidden()
        assert dlg.findChildren(QScrollArea)
        dlg.resize(560, 560)
        assert dlg.height() <= 600
    finally:
        dlg.deleteLater()


def test_the_wait_line_and_the_key_box_in_the_window(qapp, monkeypatch):
    from PyQt6 import sip
    from PyQt6.QtWidgets import QMainWindow
    from src.ui import model_notice
    win = QMainWindow()
    try:
        model_notice.install(win)
        task_server._say_wait("waiting", task_server.BUSY_MESSAGE)
        qapp.processEvents()
        line = win._server_wait_line
        assert line.label.text() == task_server.BUSY_MESSAGE and not line.isHidden()
        gen = task_server._cancel_gen
        from PyQt6.QtWidgets import QPushButton
        [b for b in line.findChildren(QPushButton) if b.text() == "Cancel"][0].click()
        assert task_server._cancel_gen == gen + 1
        task_server._say_wait("done")
        qapp.processEvents()
        assert line.isHidden()
        opened = []
        import src.ui.task_server_dialog as tsd
        monkeypatch.setattr(tsd, "ask_for_key", lambda at, parent: opened.append(at))
        task_server._key_asker("http://10.0.0.50:4000/v1")      # window not shown: no box
        qapp.processEvents()
        assert opened == []
        win.show()
        task_server._key_asker("http://10.0.0.50:4000/v1")
        qapp.processEvents()
        assert opened == ["http://10.0.0.50:4000/v1"]
    finally:
        win.close()
        sip.delete(win)
        qapp.processEvents()
    assert task_server._wait_notifier is None and task_server._key_asker is None


def test_no_thread_is_left_running():
    names = [t.name for t in threading.enumerate() if t.is_alive()
             and t is not threading.main_thread() and not t.daemon]
    assert names == []
