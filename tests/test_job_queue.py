"""8.1b: the job queue: the whole-book check as a job.

Fake models and a stand-in server on 127.0.0.1 (completions and the box's
``/tasks``); no real model, no real network, no real keep-awake helper.
Every project, job file, readiness file and settings file is temporary.
"""

import json
import os
import re
import threading
import time
import urllib.parse
import sys
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.ai import book_check_job as bcj
from src.ai import readiness as rd
from src.data import job_store
from src.data import readiness_state as rs
from src.models.project import Chapter, Manuscript, Subproject, WriterProject

TEXT = "She walked slowly to the door. He smiled warmly at the dog. The boats rocked.\n"


def answer(prompt: str) -> str:
    if "Look for three kinds of problem" in prompt:
        return "NONE"
    if prompt.startswith("Proofread the text below"):
        return "NONE"
    if "Outline this chapter" in prompt:
        return "SCENE | She | they wait | she decides to go | NONE\nREADER | 3 | fine | NONE"
    if prompt.startswith("OUTLINE OF THE BOOK"):
        return "NONE"
    n = len(re.findall(r"^\d+\. \[", prompt, re.M))
    return "\n".join(f"{i + 1}. REAL — weak" for i in range(n)) or "NONE"


class Fake:
    """A model that records its prompts, can block on one chapter (as if it
    were working on it when the app quit) and counts overlapping requests."""
    model = "fake"

    def __init__(self, block_on=None, fail_on=None, device=False, shared=None):
        self.prompts, self.block_on, self.fail_on = [], block_on, fail_on
        self.blocked, self.release = threading.Event(), threading.Event()
        self.active = self.most = 0
        self.lock = threading.Lock()
        self.shared = shared                       # a lock shared with "another feature"
        if device:
            self.compact_prompts = True            # on this computer (model_profile.on_device)

    def generate_text(self, prompt, system="", **kw):
        if self.shared is not None:
            self.shared.acquire()
        with self.lock:
            self.active += 1
            self.most = max(self.most, self.active)
        try:
            self.prompts.append(prompt)
            if self.block_on and self.block_on in prompt and not self.blocked.is_set():
                self.blocked.set()
                self.release.wait(15)
            if self.fail_on and self.fail_on in prompt:
                raise RuntimeError("a reply the app could not read")
            return answer(prompt)
        finally:
            with self.lock:
                self.active -= 1
            if self.shared is not None:
                self.shared.release()


def _project(tmp_path, n=4, novella=False, name="book"):
    p = WriterProject(name="Book", manuscript=Manuscript(title="Book"))
    p.project_path = str(tmp_path / f"{name}.writerproj")
    for i in range(n):
        ch = Chapter(id=f"c{i + 1}", number=i + 1, title=f"Chapter {i + 1}",
                     folder_root=p.manuscript.folder_root)
        ch.content = TEXT.replace("dog", f"dog number {i + 1}")
        p.manuscript.chapters.append(ch)
    if novella:
        sp = Subproject(id="nov1", name="The Long Night",
                        manuscript=Manuscript(title="The Long Night"))
        for i in range(2):
            sp.manuscript.chapters.append(Chapter(
                id=f"n{i + 1}", number=i + 1, title=f"Night {i + 1}",
                content=TEXT.replace("dog", f"night dog {i + 1}")))
        p.subprojects.append(sp)
    return p


@pytest.fixture(autouse=True)
def _quick(monkeypatch, tmp_path):
    from src.ai import task_model, task_server, server_profiles
    from src.config import creativeos_config as cc
    from src.ui import job_queue as jq
    monkeypatch.setattr(rd.Scanner, "_languagetool_ready", staticmethod(lambda: False))
    monkeypatch.setattr(jq, "RESUME_DELAY_MS", 30)
    monkeypatch.setattr(jq, "LIVE_MS", 20)
    monkeypatch.setattr(bcj, "GIVE_WAY_S", 0.0)
    monkeypatch.setattr(task_server, "_sleep", lambda s: None)
    folder = tmp_path / "creativeos"
    monkeypatch.setattr(cc, "CREATIVEOS_DIR", folder)
    monkeypatch.setattr(cc, "CREATIVEOS_CONFIG_FILE", folder / "config.json")
    monkeypatch.setattr(cc, "LEGACY_WRITER_CONFIG", tmp_path / "no_legacy.json")
    monkeypatch.setattr(cc, "TRAINED_MODELS_REGISTRY", folder / "trained_models.json")
    monkeypatch.setattr(cc, "_instance", None)
    from src.ai import box_route
    monkeypatch.setattr(box_route, "POLL_FIRST", 0.02)
    monkeypatch.setattr(box_route, "POLL_MOST", 0.05)
    task_model.forget()
    server_profiles.reset_memory(answered_too=True)
    yield
    task_model.forget()
    server_profiles.reset_memory(answered_too=True)


_APP = []      # held for the process: dropping the QApplication would break later files


@pytest.fixture
def qapp():
    from PyQt6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    if not _APP:
        _APP.append(app)
    return app


@pytest.fixture
def made(qapp):
    """Everything a test makes; let go (threads finished, objects deleted)."""
    things = {"fakes": [], "objects": [], "boxes": []}
    yield things
    for f in things["fakes"]:
        f.release.set()
    from src.ui import background
    for r in things["objects"]:
        if hasattr(r, "_retry_timer"):
            for t in (r._retry_timer, r._resume_timer, r._live_timer):
                t.stop()
    background.wait_all(15000)
    qapp.processEvents()
    from PyQt6 import sip
    for o in reversed(things["objects"]):
        if not sip.isdeleted(o):
            sip.delete(o)
    for b in things["boxes"]:
        b.close()


def until(qapp, cond, timeout=20.0):
    end = time.time() + timeout
    while time.time() < end:
        qapp.processEvents()
        if cond():
            return True
        time.sleep(0.01)
    qapp.processEvents()
    return cond()


def runner_for(made, p, make, window=None):
    from src.ui.job_queue import JobQueue
    from src.ui.scorecard_widget import ScorecardWidget
    sc = ScorecardWidget()
    sc.llm_factory = make
    sc.set_project(p)
    r = JobQueue()
    r.window = window
    r.attach_scorecard(sc)
    r.set_project(p)
    made["objects"] += [sc, r]
    return sc, r


def last(p, scope=None):
    mine = [j for j in job_store.jobs(p) if (j.get("scope") or None) == scope]
    return mine[-1] if mine else {}


def idle(r):
    return r._task is None and not any(t.isRunning() for t in r._ending)


def chapter_prompts(fake):
    return [x for x in fake.prompts if not x.startswith("OPENING PAGES")
            and "CHAPTER (Chapter " not in x]         # a chapter's read quotes the one before


# ── 1, 7: interrupted half-way (the app quit), resumes from the next chapter ──

def test_a_job_quit_half_way_carries_on_from_the_next_chapter_after_opening(qapp, tmp_path,
                                                                            made):
    p = _project(tmp_path)
    first = Fake(block_on="dog number 3")
    made["fakes"].append(first)
    sc, r = runner_for(made, p, lambda: first)
    assert r.start(None)
    assert until(qapp, first.blocked.is_set)              # working on chapter 3
    assert set(rs.load(p)["manuscripts"]["main"]["chapters"]) == {"c1", "c2"}
    r.closing()                                           # the app quits
    job = last(p)
    assert job["state"] == "running" and job.get("closed") and job["why"] == "The app was closed"
    first.release.set()
    assert until(qapp, lambda: idle(r))
    # A fresh runner (a new process) on the same project carries on by itself.
    second = Fake()
    made["fakes"].append(second)
    sc2, r2 = runner_for(made, p, lambda: second)
    assert r2.soon() and "carries on in" in r2.line()[0]
    assert until(qapp, lambda: last(p)["state"] == "done" and idle(r2))
    assert all("dog number 1" not in x and "dog number 2" not in x
               for x in chapter_prompts(second))          # chapters 1 and 2 are not asked again
    assert rd.model_work(p) == (0, 4)
    assert not (tmp_path / "crash.log").exists()          # it closed normally


# ── 2, 3: the server goes away part-way, then comes back ────────────

class Box:
    """A stand-in for the writer's box: completions (``/v1``) and ``/tasks``."""

    def __init__(self, key=None):
        self.off, self.key, self.hold = False, key, False
        self.prompts, self.posts, self.tasks, self.fetches = [], 0, {}, []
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

            def _ok(self):
                if outer.key and self.headers.get("Authorization") != f"Bearer {outer.key}":
                    self._send({"error": {"message": "No api key passed in."}}, 401)
                    return False
                if outer.off:
                    self._send({"error": {"message": "Service Unavailable"}}, 503)
                    return False
                return True

            def do_GET(self):
                path = self.path.split("?", 1)[0]
                if not self._ok():
                    return
                if path == "/v1/models":
                    return self._send({"data": [{"id": "critic"}]})
                if path == "/openapi.json":
                    return self._send({"paths": {"/tasks": {"post": {"parameters": [
                        {"name": "prompt", "in": "query"},
                        {"name": "model", "in": "query", "schema": {"default": "critic"}}]}},
                        "/tasks/{job_id}": {"get": {}}}})
                if path.startswith("/tasks/"):
                    n = path.split("/tasks/", 1)[1]
                    outer.fetches.append(n)
                    if n not in outer.tasks:
                        return self._send({"status": "unknown"})
                    if outer.hold:
                        return self._send({"status": "running"})
                    return self._send({"status": "done", "result": answer(outer.tasks[n])})
                self._send({"detail": "Not Found"}, 404)

            def do_POST(self):
                path, _, query = self.path.partition("?")
                if not self._ok():
                    return
                if path == "/tasks":
                    q = urllib.parse.parse_qs(query)
                    n = uuid.uuid4().hex
                    outer.posts += 1
                    outer.tasks[n] = q.get("prompt", [""])[0]
                    outer.prompts.append(outer.tasks[n])
                    return self._send({"job_id": n})
                length = int(self.headers.get("Content-Length") or 0)
                body = json.loads(self.rfile.read(length) or b"{}")
                prompt = (body.get("messages") or [{}])[-1].get("content", "")
                outer.prompts.append(prompt)
                if outer.go_off_on and outer.go_off_on in prompt:
                    outer.off = True
                    return self._send({"error": {"message": "Service Unavailable"}}, 503)
                self._send({"choices": [{"message": {"content": answer(prompt)},
                                         "finish_reason": "stop"}]})

        self.go_off_on = None
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    @property
    def url(self):
        return f"http://127.0.0.1:{self.port}/v1"

    def close(self):
        self.server.shutdown()
        self.server.server_close()


def _server_llm(box, key=""):
    from src.ai.task_server import TaskServerClient
    return lambda: TaskServerClient(box.url, "critic", key, task="book")


def test_the_server_going_away_part_way_waits_with_a_plain_message_then_carries_on(qapp,
                                                                                tmp_path,
                                                                                made):
    from src.ui import job_queue as jq
    box = Box()
    made["boxes"].append(box)
    box.go_off_on = "dog number 3"
    p = _project(tmp_path)
    said = []
    sc, r = runner_for(made, p, _server_llm(box))
    r._notice = said.append
    assert r.start(None)
    assert until(qapp, lambda: last(p).get("state") == "waiting" and idle(r))
    job = last(p)
    assert "chapter 3 of 4" in job["why"] and "Service Unavailable" in job["error"]
    assert r._retry_timer.isActive() and r._retry_timer.interval() == jq.RETRY_MS
    assert set(rs.load(p)["manuscripts"]["main"]["chapters"]) >= {"c1", "c2"}
    assert not any("dog number 4" in x for x in box.prompts)   # nothing sent once it was gone
    assert rd.model_work(p) == (2, 4)                          # 1 and 2 kept
    assert any("stopped answering at chapter 3 of 4" in s and "2 chapters are kept" in s
               for s in said)
    sc.show_job()
    assert sc.check_btn.text() == "Resume" and sc.job_cancel.isVisibleTo(sc)
    assert "Trying again every 5 minutes" in sc.progress_label.text()
    assert r.line()[0] == "⚠ Book check waiting for the model server"
    # The server comes back: the next try carries on by itself.
    box.off, box.go_off_on = False, None
    sent_before = len(box.prompts)
    r._retry()
    assert until(qapp, lambda: last(p).get("state") == "done" and idle(r))
    assert any("The model server is back; carrying on at chapter 3" in s for s in said)
    later = box.prompts[sent_before:]
    assert any("dog number 3" in x for x in later)
    assert not any("dog number 1" in x for x in later if "CHAPTER (Chapter" not in x
                   and not x.startswith("OPENING PAGES"))
    assert rd.model_work(p) == (0, 4)


def test_a_refused_key_pauses_with_the_servers_words_and_is_not_tried_again(qapp, tmp_path,
                                                                          made):
    from src.ai import task_server
    task_server.reset()
    box = Box(key="right")
    made["boxes"].append(box)
    p = _project(tmp_path)
    sc, r = runner_for(made, p, _server_llm(box, key="wrong"))
    r._notice = lambda s: None
    assert r.start(None)
    assert until(qapp, lambda: last(p).get("state") == "paused" and idle(r))
    job = last(p)
    assert job["why"] == "The server wants a key" and not r._retry_timer.isActive()
    assert "key" in job["error"].lower() or "401" in job["error"]
    task_server.reset()


def test_the_twelve_hours_end_in_a_pause(qapp, tmp_path, made):
    from datetime import datetime, timedelta
    p = _project(tmp_path)
    sc, r = runner_for(made, p, lambda: None)
    long_ago = (datetime.now() - timedelta(hours=13)).isoformat(timespec="seconds")
    job_store.add(p, {"id": "j1", "kind": "book_check", "scope": None, "state": "waiting",
                      "why": "The model server stopped answering at chapter 2 of 4",
                      "gone_since": long_ago, "done": 1, "total": 4})
    r._retry()
    job = last(p)
    assert job["state"] == "paused" and job["why"].startswith(
        "Paused: the model server has not answered since")


# ── 5: other errors are that chapter's alone ─────────────────────────

def test_a_bad_reply_on_one_chapter_leaves_its_scan_and_the_job_goes_on(qapp, tmp_path,
                                                                        made):
    p = _project(tmp_path)
    fake = Fake(fail_on="dog number 2")
    sc, r = runner_for(made, p, lambda: fake)
    assert r.start(None)
    assert until(qapp, lambda: last(p).get("state") == "done" and idle(r))
    assert rd.model_work(p) == (2, 4)                     # 2 and 3 (its read quotes 2)
    assert any("dog number 4" in x for x in fake.prompts)


# ── 6: pause and resume, across a restart ───────────────────────────

def test_pause_keeps_finished_chapters_survives_a_restart_and_resume_finishes(qapp, tmp_path,
                                                                             made):
    p = _project(tmp_path)
    first = Fake(block_on="dog number 2")
    made["fakes"].append(first)
    sc, r = runner_for(made, p, lambda: first)
    r.start(None)
    assert until(qapp, first.blocked.is_set)
    sc._on_check_clicked()                                # the button reads Pause
    assert last(p)["state"] == "paused" and last(p)["why"] == "You paused it"
    sc.show_job()
    assert sc.check_btn.text() == "Resume"
    asked = len(first.prompts)
    first.release.set()
    assert until(qapp, lambda: idle(r))
    assert len(first.prompts) == asked                    # only the request in hand finished
    r.closing()
    second = Fake()
    sc2, r2 = runner_for(made, p, lambda: second)
    qapp.processEvents()
    time.sleep(0.1)
    qapp.processEvents()
    assert last(p)["state"] == "paused" and not second.prompts     # not carried on by itself
    assert r2.line()[0].startswith("⏸ Book check paused")
    sc2._on_check_clicked()                               # Resume
    assert until(qapp, lambda: last(p).get("state") == "done" and idle(r2))
    assert rd.model_work(p) == (0, 4)
    assert all("dog number 1" not in x for x in chapter_prompts(second))


def test_cancel_ends_the_job_and_keeps_what_was_judged(qapp, tmp_path, made):
    p = _project(tmp_path)
    fake = Fake(block_on="dog number 2")
    made["fakes"].append(fake)
    sc, r = runner_for(made, p, lambda: fake)
    r.start(None)
    assert until(qapp, fake.blocked.is_set)
    r.pause()
    fake.release.set()
    assert until(qapp, lambda: idle(r))
    sc.show_job()
    sc.job_cancel.linkActivated.emit("cancel")
    assert last(p)["state"] == "cancelled"
    assert "c1" in rs.load(p)["manuscripts"]["main"]["chapters"]
    assert r.line() == ("", "")
    assert r.start(None) and until(qapp, lambda: last(p).get("state") == "done" and idle(r))


# ── 8: a crash ───────────────────────────────────────────────────────

def test_a_job_left_running_without_a_closed_stamp_carries_on_and_says_so(qapp, tmp_path,
                                                                          made):
    p = _project(tmp_path)
    job_store.add(p, {"id": "j1", "kind": "book_check", "scope": None, "state": "running",
                      "why": "", "done": 2, "total": 4})
    fake = Fake()
    sc, r = runner_for(made, p, lambda: fake)
    log = (tmp_path / "crash.log").read_text()
    assert "The book check for Book was interrupted at chapter 3 of 4 (the app did not " \
           "close normally)." in log
    assert len(log.strip().splitlines()) == 1
    assert until(qapp, lambda: last(p).get("state") == "done" and idle(r))


# ── 9, 10, 11: the on-device model ──────────────────────────────────

def test_two_jobs_never_run_at_once(qapp, tmp_path, made):
    p = _project(tmp_path, novella=True)
    fake = Fake(device=True, block_on="dog number 2")
    made["fakes"].append(fake)
    sc, r = runner_for(made, p, lambda: fake)
    assert r.start(None) and r.start("nov1")
    assert until(qapp, fake.blocked.is_set)
    assert last(p, "nov1")["state"] == "queued"
    sc.manuscript_combo.setCurrentIndex(sc.manuscript_combo.findData("nov1"))
    sc.show_job()
    assert "Waits for the Book check" in sc.progress_label.text()
    fake.release.set()
    assert until(qapp, lambda: last(p, "nov1").get("state") == "done" and idle(r))
    assert last(p)["state"] == "done" and fake.most == 1


def test_a_job_on_this_computer_gives_way_to_the_writer(qapp, tmp_path, made, monkeypatch):
    monkeypatch.setattr(bcj, "GIVE_WAY_S", 0.3)
    shared = threading.Lock()                     # the on-device model's lock, as in the app
    p = _project(tmp_path, n=2)
    fake = Fake(device=True, shared=shared)
    order = []
    real = fake.generate_text

    def logged(prompt, system="", **kw):
        order.append("job")
        return real(prompt, system, **kw)
    fake.generate_text = logged
    sc, r = runner_for(made, p, lambda: fake)
    asked = threading.Event()

    def writer():
        while len(order) < 1:
            time.sleep(0.005)
        with shared:                              # the writer's Rephrase, say
            order.append("writer")
        asked.set()
    t = threading.Thread(target=writer)
    t.start()
    r.start(None)
    assert until(qapp, lambda: last(p).get("state") == "done" and idle(r))
    t.join(5)
    assert asked.is_set() and order.index("writer") == 1     # straight after the job's first


def test_a_job_starts_no_second_program(qapp, tmp_path, made, monkeypatch):
    import subprocess
    started = []
    monkeypatch.setattr(subprocess, "Popen", lambda *a, **k: started.append(a) or None)
    monkeypatch.setattr(bcj, "AWAKE_COMMAND", ["caffeinate", "-i", "-w", "{pid}"])

    class Helper:
        def __init__(self, cmd, **kw):
            started.append(("helper", cmd[0]))

        def terminate(self):
            started.append(("stopped",))
    monkeypatch.setattr(bcj, "_popen", Helper)
    p = _project(tmp_path)
    sc, r = runner_for(made, p, Fake)
    r.start(None)
    assert until(qapp, lambda: last(p).get("state") == "done" and idle(r))
    assert started == [("helper", "caffeinate"), ("stopped",)]   # only the keep-awake helper


# ── 12, 13, 16: the writer's text ───────────────────────────────────

def _saved(tmp_path):
    p = _project(tmp_path, name="Saved Book")
    p.save_project(p.project_path)
    return WriterProject.load_project(p.project_path)


def _files(folder):
    return {str(f.relative_to(folder)): f.read_bytes() for f in sorted(folder.rglob("*"))
            if f.is_file() and ".jobs." not in f.name and ".readiness." not in f.name}


def test_a_full_job_changes_no_chapter_and_not_the_project_file(qapp, tmp_path, made):
    folder = tmp_path / "proj"
    folder.mkdir()
    p = _saved(folder)
    before = _files(folder)
    sc, r = runner_for(made, p, Fake)
    r.start(None)
    assert until(qapp, lambda: last(p).get("state") == "done" and idle(r))
    assert _files(folder) == before
    names = sorted(f.name for f in folder.iterdir() if f.is_file())
    assert "Saved Book.jobs.json" in names and "Saved Book.readiness.json" in names


def test_a_chapter_changed_during_the_job_is_still_to_judge_and_its_result_is_not_kept(
        qapp, tmp_path, made):
    p = _project(tmp_path)
    fake = Fake(block_on="dog number 2")
    made["fakes"].append(fake)
    sc, r = runner_for(made, p, lambda: fake)
    r.start(None)
    assert until(qapp, fake.blocked.is_set)
    changed = TEXT.replace("dog", "cat that changed")
    p.manuscript.chapters[1].content = changed             # the writer edits chapter 2
    fake.release.set()
    assert until(qapp, lambda: last(p).get("state") == "done" and idle(r))
    stored = rs.stored_chapter(p, None, "c2")
    assert stored.get("text_hash") != rd.text_hash(TEXT.replace("dog", "dog number 2"))
    todo, total = rd.model_work(p)
    assert todo >= 1 and total == 4                         # chapter 2 is still to judge


def test_a_novel_from_before_opens_and_saves_byte_for_byte_with_or_without_a_job_file(
        qapp, made, monkeypatch):
    import shutil
    from pathlib import Path
    import src.models.project as model
    from test_project_compat import _v1_project_dir
    from test_tests_tab import Frozen
    monkeypatch.setattr(model, "datetime", Frozen)
    d, path = _v1_project_dir()
    try:
        def round_trip(job=False):
            q = WriterProject.load_project(str(path))
            sc, r = runner_for(made, q, Fake)             # the runner opens it
            qapp.processEvents()
            assert (r.line()[0].startswith("⏸") if job else r.line() == ("", ""))
            q.save_project(str(path))
            return q
        q = round_trip()
        first = path.read_bytes()
        assert not job_store.path(q).exists()                # nothing written without a job
        round_trip()
        assert path.read_bytes() == first
        job_store.add(q, {"id": "j1", "kind": "book_check", "scope": None, "state": "paused",
                          "why": "You paused it", "done": 1, "total": 4})
        again = round_trip(job=True)
        assert path.read_bytes() == first
        assert [c.content for c in again.manuscript.chapters] == \
            [c.content for c in q.manuscript.chapters]
    finally:
        shutil.rmtree(d, ignore_errors=True)


# ── 14: two projects ─────────────────────────────────────────────────

def test_opening_another_project_pauses_the_job_and_reopening_carries_it_on(qapp, tmp_path,
                                                                           made):
    a_dir, b_dir = tmp_path / "a", tmp_path / "b"
    a_dir.mkdir(), b_dir.mkdir()
    a, b = _project(a_dir, name="A"), _project(b_dir, name="B")
    fake = Fake(block_on="dog number 2")
    made["fakes"].append(fake)
    sc, r = runner_for(made, a, lambda: fake)
    r.start(None)
    assert until(qapp, fake.blocked.is_set)
    sc.set_project(b)
    r.set_project(b)
    assert last(a)["why"] == "You opened another project" and last(a).get("closed")
    fake.release.set()
    assert until(qapp, lambda: idle(r))
    assert "c2" not in rs.load(a)["manuscripts"]["main"].get("chapters", {})  # dropped (rule 15)
    assert not list(b_dir.iterdir()) or not job_store.path(b).exists()
    assert not rs.readiness_path(b).exists() or "c1" not in json.dumps(rs.load(b))
    sc.set_project(a)
    r.set_project(a)
    assert until(qapp, lambda: last(a).get("state") == "done" and idle(r))
    assert rd.model_work(a) == (0, 4)


def test_a_job_carries_its_own_projects_tick(qapp, tmp_path, made):
    from src.ai import own_machines
    from src.models import project_kind
    a_dir, b_dir = tmp_path / "a", tmp_path / "b"
    a_dir.mkdir(), b_dir.mkdir()
    a, b = _project(a_dir, name="A"), _project(b_dir, name="B")
    assert own_machines.set_kept(a, True)
    seen = []

    def make():
        seen.append(own_machines.kept())
        return None
    old = project_kind.current
    try:
        project_kind.current = lambda: b                     # another project is open
        bcj.run(a, None, make_llm=make)
    finally:
        project_kind.current = old
    assert seen == [True]


# ── 15: the job file ─────────────────────────────────────────────────

def test_the_job_file_missing_empty_unreadable_or_newer(qapp, tmp_path, made):
    from src.data import safe_store
    told = []
    safe_store.set_notifier(told.append)
    p = _project(tmp_path)
    assert job_store.jobs(p) == [] and not job_store.path(p).exists()
    job_store.path(p).write_text("")
    assert job_store.jobs(p) == []                          # empty: no job
    job_store.path(p).write_text("{not json")
    assert job_store.jobs(p) == []
    aside = [f for f in tmp_path.iterdir() if ".jobs.json.unreadable-" in f.name]
    assert len(aside) == 1 and aside[0].read_text() == "{not json" and told
    newer = {"format_version": 9, "jobs": [{"id": "x", "state": "paused", "scope": None}]}
    job_store.path(p).write_text(json.dumps(newer))
    assert job_store.jobs(p)[0]["id"] == "x"               # read
    sc, r = runner_for(made, p, Fake)
    assert not r.start(None)                                # never written
    assert json.loads(job_store.path(p).read_text()) == newer
    safe_store.set_notifier(None)


def test_the_job_file_keeps_twenty_dropping_the_oldest_finished(tmp_path):
    p = _project(tmp_path)
    for i in range(25):
        job_store.add(p, {"id": f"j{i}", "state": "paused" if i == 0 else "done"})
    ids = [j["id"] for j in job_store.jobs(p)]
    assert len(ids) == 20 and ids[0] == "j0" and ids[-1] == "j24"


# ── 17: progress shows ──────────────────────────────────────────────

def test_the_scorecard_and_the_status_line_show_the_job(qapp, tmp_path, made):
    from PyQt6.QtWidgets import QMainWindow
    p = _project(tmp_path)
    fake = Fake(block_on="dog number 3")
    made["fakes"].append(fake)

    class Window(QMainWindow):
        pass
    win = Window()
    made["objects"].append(win)
    shown = []
    from src.ui import job_queue as jq, screen_groups
    sc, r = runner_for(made, p, lambda: fake, window=win)
    win.grader_widget = sc
    line = jq._Line(r, win)
    win.statusBar().addPermanentWidget(line)
    assert not line.isVisibleTo(win)                        # no job: no line
    r.start(None)
    assert until(qapp, fake.blocked.is_set)
    assert until(qapp, lambda: line.text() == "📖 Book check · 3 of 4")
    assert line.isVisibleTo(win) and "Book" in line.toolTip()
    assert sc.check_btn.text() == "Pause" and sc.progress_row.isVisibleTo(sc)
    assert "of 4" in sc.progress_bar.format()
    fake.release.set()
    assert until(qapp, lambda: last(p).get("state") == "done" and idle(r))
    line.refresh()
    assert line.text() == "✓ Book check done · see the scorecard"
    assert sc.check_btn.text() == "Check readiness"
    old = screen_groups.show
    try:
        screen_groups.show = lambda w, widget: shown.append(widget)
        from PyQt6.QtCore import QPointF, Qt
        from PyQt6.QtGui import QMouseEvent
        line.mousePressEvent(QMouseEvent(QMouseEvent.Type.MouseButtonPress, QPointF(1, 1),
                                         QPointF(1, 1), Qt.MouseButton.LeftButton,
                                         Qt.MouseButton.LeftButton,
                                         Qt.KeyboardModifier.NoModifier))
    finally:
        screen_groups.show = old
    assert shown == [sc] and not line.isVisibleTo(win)     # looked at: the line goes


# ── 18: the background option ────────────────────────────────────────

def test_the_background_option_adds_a_quiet_job_only_when_chapters_changed(qapp, tmp_path,
                                                                           made, monkeypatch):
    import src.ui.scorecard_model_run as smr
    monkeypatch.setattr(smr, "background_on", lambda: True)
    monkeypatch.setattr(smr, "ai_available", lambda: True)
    p = _project(tmp_path)
    said = []
    sc, r = runner_for(made, p, Fake)
    r._notice = said.append
    job_store.add(p, {"id": "j0", "kind": "book_check", "scope": None, "state": "paused",
                      "why": "You paused it", "done": 0, "total": 4})
    sc._background_tick()
    assert len(job_store.jobs(p)) == 1                      # none while one is unfinished
    job_store.update(p, "j0", state="cancelled")
    sc._background_tick()
    assert until(qapp, lambda: last(p).get("state") == "done" and idle(r))
    assert last(p)["quiet"] is True and not any("done" in s.lower() for s in said)
    n = len(job_store.jobs(p))
    sc._background_tick()                                   # nothing changed: no job
    assert len(job_store.jobs(p)) == n


# ── 19, 20 ───────────────────────────────────────────────────────────

def test_a_job_that_dies_is_marked_failed_and_says_so(qapp, tmp_path, made, monkeypatch):
    p = _project(tmp_path)
    fake = Fake()
    calls = {"n": 0}
    real = rd.book_report

    def dies(*a, **k):
        calls["n"] += 1
        raise RuntimeError("something unexpected")
    monkeypatch.setattr(rd, "book_report", dies)
    said = []
    sc, r = runner_for(made, p, lambda: fake)
    r._notice = said.append
    r.start(None)
    assert until(qapp, lambda: last(p).get("state") == "failed" and idle(r))
    assert "something unexpected" in last(p)["error"]
    assert "stopped with an error" in (tmp_path / "crash.log").read_text()
    assert said and "Chapters already judged are kept" in said[-1]
    assert r.line()[0].startswith("⚠ Book check stopped with an error")
    monkeypatch.setattr(rd, "book_report", real)


def test_the_mac_is_kept_awake_only_while_a_job_runs(qapp, tmp_path, made, monkeypatch):
    events = []

    class Helper:
        def __init__(self, cmd, **kw):
            events.append("on")

        def terminate(self):
            events.append("off")
    monkeypatch.setattr(bcj, "AWAKE_COMMAND", ["caffeinate", "-i", "-w", "{pid}"])
    monkeypatch.setattr(bcj, "_popen", Helper)
    p = _project(tmp_path)
    fake = Fake(block_on="dog number 2")
    made["fakes"].append(fake)
    sc, r = runner_for(made, p, lambda: fake)
    r.start(None)
    assert until(qapp, fake.blocked.is_set)
    assert events == ["on"]
    r.pause()
    assert events == ["on", "off"]
    fake.release.set()
    assert until(qapp, lambda: idle(r))
    r.resume()
    assert until(qapp, lambda: last(p).get("state") == "done" and idle(r))
    assert events == ["on", "off", "on", "off"]


# ── The box's /tasks numbers, kept across a restart ─────────────────

def test_a_box_task_in_hand_at_quit_is_fetched_after_a_restart_not_asked_again(qapp, tmp_path,
                                                                             made):
    from src.ai import box_route, server_profiles
    from src.ai.task_server import TaskServerClient
    box = Box()
    made["boxes"].append(box)
    root = f"http://127.0.0.1:{box.port}"
    how = box_route.find(root)
    p = _project(tmp_path, n=2)

    def make():
        c = TaskServerClient(root, "critic", "", task="book")
        server_profiles.learn(c.server_url, route="tasks", tasks=how)
        return c
    box.hold = True                                        # the box is still working
    sc, r = runner_for(made, p, make)
    r.start(None)
    assert until(qapp, lambda: box.posts >= 1 and job_store.HeldTasks(
        p, last(p)["id"]).numbers())
    held = job_store.HeldTasks(p, last(p)["id"]).numbers()
    assert held == [list(box.tasks)[0]]                    # the number is in the job file
    r.closing()                                            # quit while the box works
    from src.ai import task_server
    task_server.cancel_waits()                             # the old thread stops waiting
    assert until(qapp, lambda: idle(r))
    posts = box.posts
    box.hold = False
    sc2, r2 = runner_for(made, p, make)
    assert until(qapp, lambda: last(p).get("state") == "done" and idle(r2))
    assert held[0] in box.fetches
    first_prompt = box.tasks[held[0]]
    assert sum(1 for x in box.prompts if x == first_prompt) == 1    # not asked again
    assert box.posts >= posts and job_store.HeldTasks(p, last(p)["id"]).numbers() == []


def test_opening_and_closing_a_project_with_an_unfinished_job_changes_nothing(qapp, tmp_path,
                                                                             made, monkeypatch):
    from src.ui import job_queue as jq
    monkeypatch.setattr(jq, "RESUME_DELAY_MS", 60_000)
    p = _project(tmp_path)
    job_store.add(p, {"id": "j1", "kind": "book_check", "scope": None, "state": "running",
                      "why": "The app was closed", "closed": "2026-11-30T21:40:00",
                      "done": 2, "total": 4})
    before = job_store.path(p).read_bytes()
    sc, r = runner_for(made, p, Fake)
    assert r.soon() and r.line()[0] == "📖 Book check carries on in 1 minute · 3 of 4"
    sc.show_job()
    assert sc.check_btn.text() == "Pause" and "Carries on by itself" in sc.progress_label.text()
    r.closing()
    assert job_store.path(p).read_bytes() == before
    assert not (tmp_path / "crash.log").exists()


def test_install_follows_the_windows_project_and_keeps_no_window_alive(qapp, tmp_path, made):
    import gc
    import weakref
    from PyQt6.QtCore import pyqtSignal
    from PyQt6.QtWidgets import QMainWindow
    from src.ui import job_queue as jq
    from src.ui.scorecard_widget import ScorecardWidget

    class Window(QMainWindow):
        project_changed = pyqtSignal()

    class Grader:
        pass
    p = _project(tmp_path)
    win = Window()
    win.grader_widget = Grader()
    win.grader_widget.scorecard = ScorecardWidget()
    made["objects"].append(win.grader_widget.scorecard)
    runner = jq.install(win)
    assert runner is not None and win.job_queue is runner
    win.current_project = p
    win.project_changed.emit()
    assert runner.project is p and win.grader_widget.scorecard.jobs is runner
    jq.closing(win)
    ref = weakref.ref(win)
    del win, runner
    gc.collect()
    assert ref() is None                                # nothing of 8.1b holds the window
