"""A task's own model server (piece V.6).

Any task in Settings ▸ Task Routing can use its own OpenAI-compatible
server (llama.cpp, vLLM, Ollama, LM Studio…), separate from the app-wide
one (``ai_config`` ``server_url`` / ``server_model`` / ``server_api_key``,
which keeps working as before, ``cloud:server``). The task's setting holds
``server:<address>|<model>`` (``creativeos_config.parse_task_model_spec``);
the optional key is kept the way the cloud keys are kept, in the settings
file (``~/.creativeos/config.json``), under ``task_server_keys`` by
address, never inside the spec. An older app ignores that key. Since K.1
the key itself is in the system keychain once Settings has moved the keys
(``config.key_store``; the file keeps the address with an empty value).

**When the server does not answer** the request goes to the task's
default chain instead (what the task would use with its own setting
empty), the writer is told once in a quiet status message, and for a few
minutes later requests go straight there without waiting on the server
again. The app is never blocked (model work runs on background threads)
and nothing is sent to another server without that message. The
app-wide server's key is never sent to a task's server.

A server task holds no weights, so it never takes the on-device model
lock and never counts towards ``max_loaded_models``.

**Since L.2** (the server as a connection): an address speaks the
completions route or the box's own ``/tasks`` (``box_route``), found by
Test and kept in the server's profile (``server_profiles``,
``task_server_profiles`` in the settings file); each model on it has a
setup (thinking, time limit, tries, waits). One question at a time goes
to a server, the writer's before background work (:class:`background`);
the time limit follows the size of the question and the measured speeds
(:func:`time_limit`); tries and waits are done in one place
(:func:`ask_with_tries`); a refused key is not "down": the A server… box
is opened once (:func:`set_key_asker`) and the stand-in answers until a
key is saved. :func:`examine` is the box's Test.

No Qt here: notices go through :func:`set_notifier` (the main window
installs one, ``ui/model_notice.py``) and :func:`set_wait_notifier`
(``ui/server_wait_notice.py``).
"""

from __future__ import annotations

import re
import threading
import time
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional

from src.ai.llm_client import LLMClient, LLMProvider

KEYS_SETTING = "task_server_keys"     # in ~/.creativeos/config.json, by address
DOWN_FOR = 300.0                      # seconds a silent server is skipped

_lock = threading.Lock()
_down: Dict[str, float] = {}          # address -> when it last failed
_told: set = set()                    # addresses the writer was told about
_notifier: Optional[Callable[[str], None]] = None


# ── The spec and the key ─────────────────────────────────────────────

def spec_for(url: str, model: str = "") -> str:
    from src.config.creativeos_config import format_task_model_spec
    return format_task_model_spec("server", url=url, model=model)


def address(url: str) -> str:
    """The address as it is stored and compared (``…/v1``)."""
    from src.ai import model_server
    return model_server.normalize_url(url)


def _config():
    from src.config.creativeos_config import get_creativeos_config
    return get_creativeos_config()


def key_for(url: str) -> str:
    """The key saved for this server, or ""."""
    try:
        keys = _config().get(KEYS_SETTING, {})
        return str((keys if isinstance(keys, dict) else {}).get(address(url), "") or "")
    except Exception:
        return ""


def remember_key(url: str, key: str) -> bool:
    """Keep (or, when empty, forget) a server's key beside the other keys."""
    at = address(url)
    if not at:
        return False
    try:
        cfg = _config()
        keys = cfg.get(KEYS_SETTING, {})
        keys = dict(keys) if isinstance(keys, dict) else {}
        key = (key or "").strip()
        if key:
            if keys.get(at) == key:
                return True
            keys[at] = key
        elif at in keys:
            keys.pop(at)
        else:
            return True
        cfg.set(KEYS_SETTING, keys)
        with _lock:                            # a new key: the next question goes to it
            _refused.pop(at, None)
            _key_asked.discard(at)
        return True
    except Exception as e:
        print(f"[task server] key not saved: {e}")
        return False


def describe(spec: Dict[str, Any]) -> str:
    """"qwen3.5-122b on 192.168.1.50:8080" for a parsed server spec."""
    url = (spec.get("url") or "").strip()
    shown = url.split("://", 1)[-1].rstrip("/")
    if shown.endswith("/v1"):
        shown = shown[:-3]
    model = (spec.get("model") or "").strip()
    return f"{model or 'the server’s default model'} on {shown}"


# ── Notices ──────────────────────────────────────────────────────────

def set_notifier(fn: Optional[Callable[[str], None]]) -> None:
    global _notifier
    _notifier = fn


def _notice(at: str, message: str) -> None:
    with _lock:
        if at in _told:
            return
        _told.add(at)
    print(f"[task server] {message}")
    fn = _notifier
    if fn is not None:
        try:
            fn(message)
        except Exception as e:                 # a closed window: the console has it
            print(f"[task server] notice not shown: {e}")


def is_down(url: str) -> bool:
    at = address(url)
    with _lock:
        when = _down.get(at)
    return when is not None and time.monotonic() - when < DOWN_FOR


def _mark_down(at: str) -> None:
    with _lock:
        _down[at] = time.monotonic()


def _mark_up(at: str) -> None:
    with _lock:
        _down.pop(at, None)
        _told.discard(at)


def reset() -> None:
    """Forget which servers were down, which refused their key, and who was
    told (tests, Settings, the A server… box's OK)."""
    with _lock:
        _down.clear()
        _told.clear()
        _refused.clear()
        _key_asked.clear()
    try:
        from src.ai import server_profiles
        server_profiles.reset_memory()
    except Exception:
        pass


# ── Waiting: one question at a time, the writer's first (L.2, L8) ────

#: After this long waiting, the status bar says so, with Cancel.
WAIT_NOTICE_S = 5.0
BUSY_MESSAGE = ("The server is answering another question. This will start when it ends.")
TASK_MESSAGE = ("The box is working on this question. Cancel stops waiting; the box "
                "keeps the task.")

_cancel_gen = 0
_waits = 0
_wait_notifier: Optional[Callable[[str, str], None]] = None
_key_asker: Optional[Callable[[str], None]] = None
_refused: Dict[str, str] = {}         # address -> the key it refused ("" for none)
_key_asked: set = set()
_tls = threading.local()


class _Gate:
    def __init__(self):
        self.cond = threading.Condition()
        self.busy = False
        self.writer_waiting = 0


_gates: Dict[str, _Gate] = {}


def set_wait_notifier(fn: Optional[Callable[[str, str], None]]) -> None:
    """``fn("waiting", message)`` when a question starts waiting (on another
    question, between tries, or on the box) and ``fn("done", "")`` when no
    question waits any more. The main window installs one
    (``ui/server_wait_notice.py``)."""
    global _wait_notifier
    _wait_notifier = fn


def set_key_asker(fn: Optional[Callable[[str], None]]) -> None:
    """``fn(address)`` once when a server refuses its key (or has none); the
    main window opens the A server… box from its own thread."""
    global _key_asker
    _key_asker = fn


def cancel_waits() -> None:
    """Cancel: every question waiting in this process stops waiting (on
    another question, between tries, or on a task on the box). Nothing is
    sent to the server and no task is dropped."""
    global _cancel_gen
    _cancel_gen += 1


def _say_wait(event: str, message: str = "") -> None:
    global _waits
    with _lock:
        if event == "waiting":
            _waits += 1
        else:
            _waits = max(0, _waits - 1)
            if _waits:
                return
    fn = _wait_notifier
    if fn is None:
        if event == "waiting":
            print(f"[task server] {message}")
        return
    try:
        fn(event, message)
    except Exception as e:
        print(f"[task server] wait not shown: {type(e).__name__}")


class background:
    """``with task_server.background(): …`` marks the questions asked inside
    as background work (voice names, a job): a question the writer is
    waiting for goes ahead of them."""

    def __enter__(self):
        self._was = getattr(_tls, "background", False)
        _tls.background = True
        return self

    def __exit__(self, *exc):
        _tls.background = self._was
        return False


def _is_background() -> bool:
    return bool(getattr(_tls, "background", False))


class Cancelled(Exception):
    pass


def _one_at_a_time(at: str) -> bool:
    try:
        from src.ai import server_profiles
        return bool(server_profiles.get(at).get("one_at_a_time", True))
    except Exception:
        return True


class _turn:
    """Hold the address's turn: one question at a time to a server (unless
    the writer unticked One question at a time), the writer's before
    background work."""

    def __init__(self, at: str, cancelled: Callable[[], bool]):
        self.at = at
        self.cancelled = cancelled
        self.gate: Optional[_Gate] = None

    def __enter__(self):
        if not _one_at_a_time(self.at):
            return self
        with _lock:
            gate = _gates.setdefault(self.at, _Gate())
        writer = not _is_background()
        start = time.monotonic()
        told = False
        try:
            with gate.cond:
                if writer:
                    gate.writer_waiting += 1
                try:
                    while gate.busy or (not writer and gate.writer_waiting > 0):
                        if self.cancelled():
                            raise Cancelled()
                        gate.cond.wait(0.2)
                        if not told and time.monotonic() - start >= WAIT_NOTICE_S:
                            told = True
                            _say_wait("waiting", BUSY_MESSAGE)
                    gate.busy = True
                finally:
                    if writer:
                        gate.writer_waiting -= 1
                    gate.cond.notify_all()
        finally:
            if told:
                _say_wait("done")
        self.gate = gate
        return self

    def __exit__(self, *exc):
        gate = self.gate
        if gate is not None:
            with gate.cond:
                gate.busy = False
                gate.cond.notify_all()
        return False


# ── Time limits and tries (L.2) ──────────────────────────────────────

#: The shortest automatic time limit, and the limit when no speed is known.
FLOOR_S = 120.0
NO_SPEED_S = float(900)
#: A question asking for this many tokens or fewer (about 300 words) is
#: short: asked with thinking off where the model's setup allows it.
SHORT_TOKENS = 400
#: Failures asked again; every other failure is not.
TRIED_AGAIN = ("timeout", "dropped", "busy")
#: Failures that mean "the server is not answering": skipped for DOWN_FOR.
DOWN_KINDS = ("unreachable", "timeout", "dropped", "busy", "missing", "http")
THINKING_OFF = {"chat_template_kwargs": {"enable_thinking": False}}


def thinking_off_for(setup: Dict[str, Any], max_tokens: int, prose: bool = False) -> bool:
    """True when this question is asked with thinking off from the start:
    the setup's "Thinking can be turned off" for a short question, and for
    every question with "Always off". A.38 (4 Dec): also for a request
    that writes prose (a drafted beat): the box spent 6,825 of 8,000 tokens
    thinking and the prose was cut, where thinking off gave 3,041 words."""
    return bool(setup.get("thinking_off")) and (
        bool(setup.get("always_off")) or bool(prose) or int(max_tokens or 0) <= SHORT_TOKENS)


def thinking_always_on(setup: Dict[str, Any]) -> bool:
    """S.2: the setup says thinking stays on: Test saw the model think and
    the "Thinking can be turned off" tick is clear (Test found the server
    refuses the switch, or the writer cleared it). Such a model is never
    asked again with thinking off after an empty answer."""
    return setup.get("thinks") is True and not setup.get("thinking_off")


def thinking_room(setup: Dict[str, Any], thinking_off: bool) -> int:
    """S.2: tokens added to a request's allowance for the thinking, so the
    answer is not crowded out: L.7's figure for a model Test saw thinking,
    when thinking is left on; none otherwise (a model with no setup is
    asked for exactly what the caller asked)."""
    if thinking_off or setup.get("thinks") is not True:
        return 0
    from src.ai.context_budget import THINKING
    return THINKING


def time_limit(prompt_chars: int, max_tokens: int, setup: Dict[str, Any]) -> float:
    """Seconds the app waits for one answer. A fixed limit is used as typed.
    Automatic: the words asked for at the measured writing speed plus the
    prompt at the measured reading speed, doubled, never under 2 minutes
    and not held to 15 minutes when the arithmetic needs longer; 15 minutes
    when no speed is known."""
    fixed = float(setup.get("time_limit_min") or 0)
    if fixed > 0:
        return fixed * 60.0
    write = float(setup.get("write_tps") or 0)
    if write <= 0:
        return NO_SPEED_S
    read = float(setup.get("read_tps") or 0)
    need = max(1, int(max_tokens or 0)) / write
    if read > 0:
        need += (max(0, int(prompt_chars or 0)) / 4.0) / read
    return max(FLOOR_S, 2.0 * need)


def _sleep(seconds: float) -> None:
    time.sleep(seconds)


def _pause(seconds: float, cancelled: Callable[[], bool]) -> None:
    """Wait between tries; Cancel ends it (``Cancelled``)."""
    left = float(seconds)
    while left > 0:
        if cancelled():
            raise Cancelled()
        bit = min(0.25, left)
        _sleep(bit)
        left -= bit
    if cancelled():
        raise Cancelled()


def ask_with_tries(attempt: Callable[[float], Any], setup: Dict[str, Any], first_limit: float,
                   *, cancelled: Optional[Callable[[], bool]] = None,
                   on_wait: Optional[Callable[[int, int, float], None]] = None):
    """``(answer, tries made)``. ``attempt(limit)`` asks once within
    ``limit`` seconds. A time-out, a dropped connection or a busy server is
    asked again, up to the setup's tries, after its waits (5 s, then 30);
    the limit grows by "Longer each try" only on a try that follows a
    time-out. Anything else is raised at once. After the last try the last
    failure is raised with ``.tries`` set."""
    from src.ai.model_server import ServerError
    cancelled = cancelled or (lambda: False)
    tries = max(1, int(setup.get("tries") or 1))
    waits = [float(w) for w in (setup.get("waits") or []) if w is not None]
    grow = max(1.0, float(setup.get("grow") or 1.0))
    limit = float(first_limit)
    last: Optional[ServerError] = None
    for n in range(tries):
        if n:
            wait = waits[min(n - 1, len(waits) - 1)] if waits else 0.0
            if on_wait is not None:
                on_wait(n, tries, wait)
            _pause(wait, cancelled)
            if last is not None and last.kind == "timeout":
                limit *= grow
        try:
            return attempt(limit), n + 1
        except ServerError as e:
            e.tries = n + 1
            last = e
            if e.kind not in TRIED_AGAIN:
                raise
    raise last                                              # type: ignore[misc]


# ── The client ───────────────────────────────────────────────────────

class TaskServerClient(LLMClient):
    """An ``LLMClient`` for a task's own server that falls back to the
    task's default chain when the server does not answer.

    Since L.2: asked by the completions route or the box's ``/tasks``
    (whichever Test found; an untested address by completions, then by
    ``/tasks`` when that is all it has), one question at a time, within a
    time limit fitted to the question, tried again as the model's setup
    says; a refused key asks for the key and is not "down"; thinking off
    for a short question where the setup allows it; a cut-off answer
    carried on; an empty answer after thinking asked once more, with
    thinking off (S.2)."""

    def __init__(self, url: str, model: str = "", api_key: str = "", *,
                 task: str = "", fallback: Optional[Callable[[], Any]] = None,
                 timeout: Optional[float] = None):
        super().__init__(provider=LLMProvider.SERVER, api_key=api_key or "",
                         model=model or "", server_url=url)
        self.task = task
        self.timeout = timeout
        self._fallback_fn = fallback
        self._fallback: Any = None
        self._fallback_built = False
        self.last_used = ""                    # "server" or "fallback"
        self._passed_over = ""                 # L.6: an online stand-in not used
        self.last_tries = 0                    # tries made for the last question
        self.last_route = ""                   # "completions" or "tasks"
        self.last_finish = ""                  # A.38: the last reply's finish_reason
        # 8.1b: a job's client never stands in (the job waits for the server
        # instead) and says why its last question failed; a job keeps the
        # box's task numbers across a restart (``tasks_held``).
        self.for_job = False
        self.last_failure: Optional[tuple] = None   # (kind, words) or None
        self.tasks_held: Any = None

    def fallback_llm(self):
        if not self._fallback_built:
            self._fallback_built = True
            try:
                self._fallback = self._fallback_fn() if self._fallback_fn else None
            except Exception as e:
                print(f"[task server] fallback model unavailable: {e}")
                self._fallback = None
            # L.6: a stand-in is never an online model (section 3 (d)): a
            # model on this computer or the home network, else none.
            from src.ai import own_machines
            try:
                self._fallback, self._passed_over = own_machines.stand_in(self._fallback,
                                                                          exclude=self)
            except Exception as e:
                print(f"[task server] stand-in not checked: {e}")
                self._fallback, self._passed_over = None, ""
            # A.4: a server never stands in for itself (it would only fail
            # again, and its failure was shown as the chat's answer).
            if own_machines.same_server(self._fallback, self):
                self._fallback = None
        return self._fallback

    def _use_fallback(self, why: str, prompt, system_prompt, max_tokens, temperature,
                      conversation_history, kwargs, *, lead: str = "") -> str:
        if self.for_job:                       # 8.1b: the job waits; nothing stands in
            if self.last_failure is None:
                self.last_failure = ("other", why)
            return f"Error generating text: {why}"
        fb = self.fallback_llm()
        where = describe({"url": self.server_url, "model": self.model})
        lead = lead or f"The {self._task_words()} server ({where}) didn’t answer"
        if fb is None:
            online = getattr(self, "_passed_over", "")
            if online:                         # L.6: said, and nothing sent online
                _notice(self.server_url, f"{lead}. {online} (online) was not asked in its "
                        "place: a stand-in is never an online model, and no model on this "
                        f"computer or your home network is set up. ({why})")
            else:
                _notice(self.server_url, f"{lead}: {why} No other model is set up to stand in.")
            return f"Error generating text: {why}"
        name = getattr(fb, "model", "") or "the default model"
        fb_url = getattr(fb, "server_url", "") or ""
        if fb_url and isinstance(fb_url, str):
            # Another server stands in (e.g. General's, on the same box): its
            # address is named, so it never reads as the same server (the
            # try against the box, 30 Nov: "so fast is used instead").
            name = describe({"url": fb_url, "model": getattr(fb, "model", "")})
        _notice(self.server_url, f"{lead}, so {name} is used instead for now. ({why})")
        self.last_used = "fallback"
        if conversation_history:
            kwargs = dict(kwargs, conversation_history=conversation_history)
        return fb.generate_text(prompt, system_prompt, max_tokens=max_tokens,
                                temperature=temperature, **kwargs)

    def _task_words(self) -> str:
        try:
            from src.config.creativeos_config import TASK_MODEL_LABELS
            label = TASK_MODEL_LABELS.get(f"model_for_{self.task}", "")
        except Exception:
            label = ""
        return f"“{label}”" if label else "task’s"

    def _key_now(self) -> str:
        """The key saved for this address now (a key given since the client
        was built is used at once), else the one it was built with."""
        saved = key_for(self.server_url)
        if saved:
            self.api_key = saved
        return self.api_key or ""

    def generate_text(self, prompt: str, system_prompt: Optional[str] = None,
                      max_tokens: int = 4096, temperature: float = 0.7,
                      task_type: str = "general",
                      conversation_history: Optional[List[Dict[str, str]]] = None,
                      continue_if_truncated: bool = False, max_continuations: int = 2) -> str:
        from src.ai import model_server, own_machines
        home = own_machines.before_sending(self)     # L.6: a server outside the home network
        if home is not None:
            if isinstance(home, str):
                return home
            return home.generate_text(prompt, system_prompt, max_tokens=max_tokens,
                                      temperature=temperature, task_type=task_type,
                                      conversation_history=conversation_history,
                                      continue_if_truncated=continue_if_truncated,
                                      max_continuations=max_continuations)
        from src.ai.sampling import capture as _capture; _capture.new_call()   # T.1: nothing while not recording
        extra = {}
        if continue_if_truncated:
            extra = {"continue_if_truncated": True, "max_continuations": max_continuations}
        at = self.server_url
        self.last_tries = 0
        self.last_failure = None
        self.last_finish = ""
        args = (prompt, system_prompt, max_tokens, temperature, conversation_history, extra)
        key = self._key_now()
        with _lock:
            refused = at in _refused and _refused[at] == key
        if refused:
            self.last_failure = ("key", "The server wants a key.")
            return self._use_fallback("It wants a key: give it in Settings ▸ Task Routing "
                                      "▸ A server….", *args, lead=self._key_lead())
        if is_down(at):
            self.last_failure = ("unreachable", "It did not answer a few minutes ago.")
            return self._use_fallback("It did not answer a few minutes ago.", *args)
        from src.ai import context_budget
        fitted = context_budget.guard(self, prompt, system_prompt, conversation_history,
                                      max_tokens)               # L.7: the last guard
        if fitted.refused:
            return f"Error generating text: {fitted.refused}"
        if fitted.changed:
            conversation_history, max_tokens = fitted.history, fitted.max_tokens
        gen = _cancel_gen
        cancelled = lambda: _cancel_gen != gen               # noqa: E731
        try:
            try:
                reply = self._ask(prompt, system_prompt, max_tokens, temperature,
                                  conversation_history, continue_if_truncated,
                                  max_continuations, key, cancelled)
            except model_server.ServerError as e:
                if not context_budget.is_too_long(e):
                    raise
                # L.7: the server said the request was too long. Its context
                # is corrected downward in the model's setup and the request
                # shrunk one step and sent once more (not counted as a try).
                again = self._shrunk(e, prompt, system_prompt, conversation_history,
                                     max_tokens)
                if again.refused:
                    return f"Error generating text: {again.refused}"
                reply = self._ask(again.prompt, again.system, again.max_tokens, temperature,
                                  again.history, continue_if_truncated, max_continuations,
                                  key, cancelled)
        except Cancelled:
            self.last_failure = ("cancelled", "the app stopped waiting for the server")
            return "Error generating text: Cancelled: the app stopped waiting for the server."
        except model_server.ServerError as e:
            self.last_tries = getattr(e, "tries", 1) or 1
            self.last_failure = (e.kind or "other", str(e))
            if e.kind == "cancelled":
                return f"Error generating text: {e}"
            if e.kind == "key":
                self._key_was_refused(key)
                return self._use_fallback("It wants a key: give it in Settings ▸ Task "
                                          "Routing ▸ A server….", *args,
                                          lead=self._key_lead())
            if e.kind in DOWN_KINDS:
                _mark_down(at)
            why = str(e)
            if self.last_tries > 1:
                why += f" (asked {self.last_tries} times)"
            return self._use_fallback(why, *args)
        except Exception as e:                  # a reply the app can't read: said, stood in
            return self._use_fallback(f"Its reply could not be read ({type(e).__name__}).",
                                      *args)
        _mark_up(at)
        try:
            from src.ai import server_profiles
            server_profiles.answered(at)
        except Exception:
            pass
        self.last_used = "server"
        from src.ai.output_sanitizer import clean_reply   # A.4: as every model's reply
        return clean_reply(reply)

    def _shrunk(self, error, prompt, system_prompt, history, max_tokens):
        """The request one step smaller after a server's "too long", with the
        model's context lowered to the figure the server named (else three
        quarters of what was sent)."""
        from src.ai import context_budget
        sent = context_budget.count_messages(self, prompt, system_prompt, history)
        ctx, _source, known = context_budget.context_of(self)
        figure = context_budget.figure_in(error) or int(min(sent, ctx if known else sent) * 0.75)
        context_budget.lower(self, figure)
        got = context_budget.guard(self, prompt, system_prompt, history, max_tokens)
        if not got.changed and not got.refused:
            # Counted as fitting at the lowered figure: shorten it once anyway.
            hist = list(history or [])
            if len(hist) > 1:
                got.history, got.changed = hist[len(hist) // 2:], True
            else:
                got.refused = context_budget.too_long_words(self.model, sent, figure)
        return got

    def _key_lead(self) -> str:
        return f"The server at {_host(self.server_url)} wants a key"

    def _key_was_refused(self, key: str) -> None:
        at = self.server_url
        with _lock:
            _refused[at] = key
            first = at not in _key_asked
            _key_asked.add(at)
        fn = _key_asker
        if first and fn is not None:
            try:
                fn(at)
            except Exception as e:
                print(f"[task server] key not asked for: {type(e).__name__}")

    # ── asking ──

    def _ask(self, prompt, system_prompt, max_tokens, temperature, history,
             carry_on, max_continuations, key, cancelled) -> str:
        from src.ai import model_server, server_profiles
        at = self.server_url
        prof = server_profiles.get(at)
        route = prof.get("route") or "completions"
        if route == "tasks":
            return self._ask_tasks(prof, prompt, system_prompt, max_tokens, history, key,
                                   cancelled)
        try:
            return self._ask_completions(at, self.model, key, prompt, system_prompt,
                                         max_tokens, temperature, history, carry_on,
                                         max_continuations, cancelled)
        except model_server.ServerError as e:
            if e.kind != "missing" or prof.get("route"):
                raise
            from src.ai import box_route            # never tested: has it /tasks instead?
            try:
                how = box_route.find(at, key)
            except model_server.ServerError:
                how = None
            if not how:
                raise
            server_profiles.learn(at, route="tasks", tasks=how)
            return self._ask_tasks(server_profiles.get(at), prompt, system_prompt,
                                   max_tokens, history, key, cancelled)

    def _ask_completions(self, at, model, key, prompt, system_prompt, max_tokens,
                         temperature, history, carry_on, max_continuations,
                         cancelled) -> str:
        from src.ai import server_profiles
        from src.ai.llm_client import _looks_truncated
        setup = server_profiles.model(at, model)
        messages: List[Dict[str, str]] = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.extend(history or [])
        messages.append({"role": "user", "content": prompt})
        chars = sum(len(m.get("content") or "") for m in messages)
        state = {"off": thinking_off_for(setup, max_tokens,
                                         prose=bool(getattr(self, "prose", False)))}
        # S.2: where the model thinks, the allowance includes room for it.
        allowance = int(max_tokens) + thinking_room(setup, state["off"])

        def once(msgs, allowance, limit):
            return self._completion(at, model, key, msgs, allowance, temperature, limit,
                                    state["off"], cancelled)

        text, finish = self._tried(lambda limit: once(messages, allowance, limit), setup,
                                   self.timeout or time_limit(chars, allowance, setup),
                                   cancelled)
        if not text:
            from src.ai.model_server import ServerError
            if state["off"] or thinking_always_on(setup):
                raise ServerError("The model spent its allowance thinking and gave no "
                                  "answer." if not state["off"] else
                                  "The model gave an empty answer.", "empty")
            # S.2: the allowance went on thinking: asked once more with
            # thinking off, at the same allowance (L.2 doubled it, which
            # went on thinking too). Nothing is said unless this fails.
            state["off"] = True
            text, finish = self._tried(lambda limit: once(messages, allowance, limit), setup,
                                       self.timeout or time_limit(chars, allowance, setup),
                                       cancelled)
            if not text:
                raise ServerError("The model spent its allowance thinking and gave no "
                                  "answer, and none with thinking off.", "empty")
        rounds = 0
        while carry_on and rounds < max_continuations and (
                finish == "length" or _looks_truncated(text)):
            rounds += 1
            follow = messages + [{"role": "assistant", "content": text},
                                 {"role": "user", "content":
                                  "Continue exactly from where you left off — do not repeat "
                                  "any text you already produced."}]
            more, finish = self._tried(lambda limit: once(follow, allowance, limit), setup,
                                       self.timeout or time_limit(chars + len(text),
                                                                  allowance, setup),
                                       cancelled)
            if not more.strip():
                break
            glue = "" if text.endswith((" ", "\n")) else " "
            text = (text + glue + more).strip()
        self.last_route = "completions"
        self.last_finish = finish or ""        # A.38: "length" when the reply was cut
        return text

    def _tried(self, attempt, setup, first_limit, cancelled):
        def on_wait(n, tries, wait):
            _say_wait("waiting", f"The server didn’t answer (try {n} of {tries}). Asking "
                                 f"again in {int(wait)} seconds.")
        told = {"n": 0}

        def waiting(n, tries, wait):
            told["n"] += 1
            on_wait(n, tries, wait)
        try:
            got, tries = ask_with_tries(attempt, setup, first_limit, cancelled=cancelled,
                                        on_wait=waiting)
        finally:
            for _ in range(told["n"]):
                _say_wait("done")
        self.last_tries = max(self.last_tries, tries)
        return got

    def _completion(self, at, model, key, messages, allowance, temperature, limit,
                    thinking_off, cancelled):
        """One request on the completions route, holding the address's turn.
        ``(text, finish_reason)``."""
        from src.ai import model_server, server_profiles
        with _turn(at, cancelled):
            extra = THINKING_OFF if thinking_off else None
            data = None
            sampling = getattr(self, "sampling", None)      # A.40: only when a way sets it
            from src.ai.sampling import capture as _capture; _logp = _capture.request_extra(temperature)   # T.1: logprobs only while recording
            if sampling or _logp:
                try:
                    data = model_server.chat_data(at, model, messages, api_key=key,
                                                  max_tokens=allowance, temperature=temperature,
                                                  timeout=limit,
                                                  extra=dict(extra or {}, **(sampling or {}), **_logp))
                except model_server.ServerError as e:
                    if e.kind != "bad":
                        raise
                    data = None                             # refused: asked as before
            try:
                if data is None:
                    data = model_server.chat_data(at, model, messages, api_key=key,
                                                  max_tokens=allowance, temperature=temperature,
                                                  timeout=limit, extra=extra)
            except model_server.ServerError as e:
                if extra is None or e.kind != "bad":
                    raise
                # The server rejects the thinking switch: asked again without it,
                # once, and the setup remembers.
                server_profiles.learn_model(at, model, thinking_off=False)
                data = model_server.chat_data(at, model, messages, api_key=key,
                                              max_tokens=allowance, temperature=temperature,
                                              timeout=limit)
        _capture.note_reply(data)                           # T.1: nothing while not recording
        if isinstance(data, dict) and data.get("truncated") is True:
            # L.7: the server cut the prompt and said so only in its figures:
            # what it read is the most this model takes.
            used = (data.get("usage") or {}).get("prompt_tokens") or 0
            if isinstance(used, int) and used > 0:
                server_profiles.learn_model(at, model, context_found=used)
        text = model_server.reply_text(data)
        if re.match(r"\s*<think>", text or "", re.I):        # thinking cut off unclosed
            text = ""
        return text, model_server.finish_reason(data)

    def _ask_tasks(self, prof, prompt, system_prompt, max_tokens, history, key,
                   cancelled) -> str:
        from src.ai import box_route, model_server, server_profiles
        at = self.server_url
        how = prof.get("tasks") or box_route.find(at, key) or {}
        if not how:
            raise model_server.ServerError("This address has no /tasks route any more.",
                                           "missing")
        model = self.model
        known = known_names(at)
        if model and known and model not in known:
            raise model_server.ServerError(
                f"The server has no model called “{model}” (it has {', '.join(known)}).",
                "bad")
        joined = prompt if not history else box_route.join_prompt(prompt, None, history)
        sys_in = system_prompt or ""
        whole = joined if how.get("system") else box_route.join_prompt(joined, sys_in)
        if not box_route.fits(at, how, whole, model):
            # Long work goes by completions: the same machine's completions
            # address, when Test found one.
            for other in server_profiles.on_same_host(at, "completions"):
                return self._ask_completions(other, model, key_for(other) or key, prompt,
                                             system_prompt, max_tokens, 0.7, history,
                                             False, 0, cancelled)
            raise model_server.ServerError(
                "The question is too long for this address's /tasks route (it takes the "
                "question in the address). Give the task the server's completions address "
                "for long work.", "too_long")
        setup = server_profiles.model(at, model)
        started = {"t": time.monotonic(), "told": False}

        def stop() -> bool:
            if not started["told"] and time.monotonic() - started["t"] >= WAIT_NOTICE_S:
                started["told"] = True
                _say_wait("waiting", TASK_MESSAGE)
            return cancelled()

        held = self.tasks_held                 # 8.1b: a job keeps the box's numbers
        mark = held.key(at, model, joined, sys_in) if held is not None else ""

        def attempt(limit):
            with _turn(at, cancelled):
                number, elapsed = held.get(mark) if held is not None else ("", 0.0)
                try:
                    got = box_route.ask(at, joined, model, key=key, how=how,
                                        system_prompt=sys_in, max_tokens=max_tokens,
                                        limit=limit, cancelled=stop, number=number,
                                        elapsed=elapsed,
                                        on_number=(lambda n: held.put(mark, n, at, model))
                                        if held is not None else None)
                except model_server.ServerError as e:
                    # A kept number is let go only on failure or the time
                    # limit, never on Cancel, a pause or a dropped line (the
                    # box keeps the task; it is fetched later).
                    if held is not None and e.kind in ("failed", "timeout", "unknown"):
                        held.drop(mark)
                    raise
                if held is not None:
                    held.drop(mark)            # succeeded: the number is done with
                return got
        try:
            text = self._tried(attempt, setup,
                               self.timeout or time_limit(len(whole), max_tokens, setup),
                               cancelled)
        finally:
            if started["told"]:
                _say_wait("done")
        if not text:
            raise model_server.ServerError("The box finished the task with an empty answer.",
                                           "empty")
        self.last_route = "tasks"
        return text


def known_names(url: str) -> List[str]:
    """The model names a /tasks address is known to have: its own list and
    its machine's completions list (the box lists its names only there),
    then the names set up for it. Empty when nothing was ever listed: then
    no name is refused. A model set up in the A server… box is not a list
    of what the box has: the try against the box (30 Nov) found the
    /tasks address, tested with ``fast``, refusing ``critic`` ("it has
    fast")."""
    from src.ai import server_profiles
    names = list(server_profiles.get(url).get("listed") or [])
    for other in server_profiles.on_same_host(url, "completions"):
        for name in server_profiles.models_of(other):
            if name not in names:
                names.append(name)
    if names:
        for name in server_profiles.models_of(url):
            if name not in names:
                names.append(name)
    return names


def _host(url: str) -> str:
    from urllib.parse import urlsplit
    try:
        return urlsplit(address(url)).hostname or url
    except Exception:
        return url


def build(spec: Dict[str, Any], task: str = "",
          fallback: Optional[Callable[[], Any]] = None) -> Optional[TaskServerClient]:
    """The client for a parsed ``server:`` spec, or None without an address."""
    url = (spec.get("url") or "").strip()
    if not url:
        return None
    from src.ai import own_machines
    if not own_machines.is_home_address(url) and own_machines.kept():
        return own_machines.instead(f"the server at {_host(url)}")     # L.6
    try:
        return TaskServerClient(url, spec.get("model") or "", key_for(url), task=task,
                                fallback=fallback)
    except Exception as e:
        print(f"[task server] not built: {e}")
        return None

# ── Settings' Test link ──────────────────────────────────────────────

def test(url: str, key: str = "", timeout: float = 10) -> Dict[str, Any]:
    """``{"ok", "message", "models"}``: the server's models (``/v1/models``)
    or why it could not be reached. Lists only; no model is asked."""
    from src.ai import model_server
    if not (url or "").strip():
        return {"ok": False, "message": "Enter the server's address first.", "models": []}
    try:
        models = model_server.list_models(url, key, timeout=timeout)
    except model_server.ServerError as e:
        return {"ok": False, "message": str(e), "models": []}
    except Exception as e:
        return {"ok": False, "message": f"Couldn't reach the server: {e}", "models": []}
    if not models:
        return {"ok": True, "message": f"Connected to {address(url)}; it lists no models "
                                       "(leave the name blank for its default).",
                "models": []}
    shown = ", ".join(models[:6]) + ("…" if len(models) > 6 else "")
    return {"ok": True, "message": f"Connected. Models: {shown}", "models": models}


# ── The A server… box's Test (L.2) ───────────────────────────────────

NO_CHAT = ("This address answers, but has no /v1/chat/completions. The app needs that "
           "route (larger_models.md, The box).")
WANTS_KEY = "This server wants a key. Type it in Key, then Test again."
SHORT_QUESTION = "Name one colour. Answer with the one word."
WRITE_QUESTION = ("Write about sixty words describing a quiet harbour at dawn, in plain "
                  "sentences.")
_FILLER = ("The surveyor walked the length of the old canal and counted every lock, "
           "noting the depth of the water, the state of the gates, the colour of the moss "
           "on the stones and the names carved into the beams by the men who built them. ")


def reading_prompt(nonce: str = "") -> str:
    """About 1,000 words of plain filler (never the writer's words), led by
    a fresh mark so a server that keeps earlier readings reads it anew."""
    words = _FILLER * 22
    return (f"[{nonce or time.time()}] Read this passage, then reply with the single word "
            f"OK.\n\n{words}\n\nReply with the single word OK.")


def _words_a_second(tokens_a_second: Optional[float]) -> str:
    if not tokens_a_second:
        return ""
    words = tokens_a_second * 0.75
    return f"{words:.0f}" if words >= 10 else f"{words:.1f}"


def _context_of(entry: Any) -> Optional[int]:
    if not isinstance(entry, dict):
        return None
    for k in ("context_length", "max_model_len", "context_window", "n_ctx",
              "max_input_tokens", "max_context_length"):
        v = entry.get(k)
        if isinstance(v, (int, float)) and v > 0:
            return int(v)
    for k in ("meta", "model_info", "litellm_params"):
        got = _context_of(entry.get(k))
        if got:
            return got
    return None


def _find_context(at: str, key: str, entries: List[Any], model: str,
                  timeout: float) -> Optional[int]:
    """The model's context size when the server reports one (its entry in
    /v1/models, llama.cpp's /props, LiteLLM's /model/info); None otherwise,
    never a guess."""
    from src.ai import model_server
    for e in entries:
        if isinstance(e, dict) and (e.get("id") or e.get("name")) in (model, None, ""):
            got = _context_of(e)
            if got:
                return got
    root = model_server.root_of(at)
    for url in (root + "/props", at + "/model/info", root + "/model/info"):
        try:
            data = model_server._request(url, key, None, timeout=timeout)
        except Exception:
            continue
        settings = data.get("default_generation_settings") if isinstance(data, dict) else None
        if isinstance(settings, dict) and settings.get("n_ctx"):
            return int(settings["n_ctx"])
        for e in (data.get("data") or []) if isinstance(data, dict) else []:
            if isinstance(e, dict) and e.get("model_name") in (model, None, ""):
                got = _context_of(e)
                if got:
                    return got
    return None


def _timed(fn):
    start = time.monotonic()
    got = fn()
    return got, max(0.001, time.monotonic() - start)


def _usage(data: Dict[str, Any]) -> Dict[str, Any]:
    u = data.get("usage") if isinstance(data, dict) else None
    return u if isinstance(u, dict) else {}


def examine(url: str, key: str = "", model: str = "", *, timeout: float = 10,
            save: bool = True) -> Dict[str, Any]:
    """Test, in the A server… box: which route the address speaks, its
    models, then (for the chosen model) one short question with thinking on
    and one with it off, a short piece of writing and a 1,000-word reading,
    to say in plain words that it answered, how fast it writes and reads,
    its context size when reported, and whether it thinks first. What was
    learned is kept in the server's profile (``task_server_profiles``).

    ``{"ok", "message", "models", "wants_key", "route", "profile"}``.
    One request at a time, holding the address's turn."""
    from src.ai import box_route, model_server, server_profiles
    out: Dict[str, Any] = {"ok": False, "message": "", "models": [], "wants_key": False,
                           "route": "", "profile": {}}
    if not (url or "").strip():
        out["message"] = "Enter the server's address first."
        return out
    at = address(url)
    shown = at.split("://", 1)[-1]
    if shown.endswith("/v1"):
        shown = shown[:-3]
    entries: List[Any] = []
    models: List[str] = []
    route = ""
    how: Optional[Dict[str, Any]] = None
    try:
        data = model_server._request(at + "/models", key, None, timeout=timeout)
        entries = list(data.get("data") or data.get("models") or [])
        for m in entries:
            name = (m.get("id") or m.get("name") or m.get("model")) if isinstance(m, dict) else m
            if name and str(name) not in models:
                models.append(str(name))
        route = "completions"
    except model_server.ServerError as e:
        if e.kind == "key":
            out.update(wants_key=True, message=WANTS_KEY)
            return out
        if e.kind not in ("missing", "unreadable"):
            out["message"] = str(e)
            return out
    except Exception as e:
        out["message"] = f"Couldn't reach the server: {type(e).__name__}"
        return out
    if not route:
        try:
            how = box_route.find(at, key, timeout=timeout)
        except model_server.ServerError as e:
            if e.kind == "key":
                out.update(wants_key=True, message=WANTS_KEY)
                return out
            how = None
        if not how:
            out["message"] = ("This address answers, but has neither /v1/chat/completions "
                              "nor /tasks. The app needs one of them (larger_models.md, "
                              "The box).")
            return out
        route = "tasks"
    prof = server_profiles.get(at)
    if route == "completions":
        prof.pop("tasks", None)
    prof.update(route=route, tested=datetime.now().strftime("%Y-%m-%dT%H:%M"))
    prof.setdefault("one_at_a_time", True)
    if how:
        prof["tasks"] = how
    if models:
        prof["listed"] = models
    use = model or (models[0] if models else "")
    setup = dict((prof.get("models") or {}).get(use) or {})
    lines: List[str] = []
    try:
        with _turn(at, lambda: False):
            if route == "completions":
                said = _examine_completions(at, key, use, entries, setup, timeout)
                if said.get("no_chat"):
                    how = None
                    try:
                        how = box_route.find(at, key, timeout=timeout)
                    except Exception:
                        how = None
                    if not how:
                        out.update(message=NO_CHAT, models=models)
                        return out
                    prof.update(route="tasks", tasks=how)
                    route = "tasks"
                    said = _examine_tasks(at, key, use or how.get("model_default", ""), how,
                                          models, setup)
            else:
                use = use or (how or {}).get("model_default", "")
                known = models
                for other in server_profiles.on_same_host(at, "completions"):
                    known = known or server_profiles.models_of(other)
                said = _examine_tasks(at, key, use, how or {}, known, setup)
    except model_server.ServerError as e:
        if e.kind == "key":
            out.update(wants_key=True, message=WANTS_KEY, models=models)
            return out
        out.update(message=f"Found the server, but the model didn’t answer: {e}",
                   models=models)
        return out
    if said.get("wants_key"):
        out.update(wants_key=True, message=WANTS_KEY, models=models)
        return out
    if said.get("error"):
        out.update(message=said["error"], models=models)
        return out
    setup.update(said.get("setup") or {})
    if use:
        prof.setdefault("models", {})[use] = {k: v for k, v in setup.items()
                                              if k in server_profiles.MODEL_DEFAULTS}
    if said.get("context"):
        prof["context"] = said["context"]
    elif "context" in said:
        prof.pop("context", None)
    if save:
        server_profiles.save(at, prof)
    server_profiles.answered(at)
    _mark_up(at)
    lines.append(f"Connected to {shown}" + (" (its own /tasks route; long questions go by "
                                            "completions)" if route == "tasks" else "") + ".")
    if models:
        lines.append("Models: " + ", ".join(models[:6]) + ("…" if len(models) > 6 else "") + ".")
    lines.extend(said.get("lines") or [])
    out.update(ok=True, message=" ".join(lines), models=models, route=route,
               profile=server_profiles.get(at) if save else prof)
    return out


def _examine_completions(at: str, key: str, use: str, entries: List[Any],
                         setup: Dict[str, Any], timeout: float) -> Dict[str, Any]:
    from src.ai import model_server
    who = f"“{use}”" if use else "The server’s default model"
    ask = lambda msgs, n, extra=None, limit=120: model_server.chat_data(  # noqa: E731
        at, use, msgs, api_key=key, max_tokens=n, temperature=0, timeout=limit, extra=extra)
    try:
        first, took = _timed(lambda: ask([{"role": "user", "content": SHORT_QUESTION}], 200))
    except model_server.ServerError as e:
        if e.kind == "missing":
            return {"no_chat": True}
        if e.kind == "key":
            return {"wants_key": True}
        raise
    answer = model_server.reply_text(first)
    thinks = bool(model_server.reasoning_of(first))
    learned: Dict[str, Any] = {"thinks": thinks}
    # Thinking off, asked once: accepted (and no thinking back) means it can
    # be turned off per question.
    try:
        off = ask([{"role": "user", "content": SHORT_QUESTION}], 200, THINKING_OFF)
        learned["thinking_off"] = not model_server.reasoning_of(off)
    except model_server.ServerError as e:
        if e.kind != "bad":
            raise
        learned["thinking_off"] = False
    quiet = THINKING_OFF if learned["thinking_off"] else None
    # Writing speed: a short piece; reading speed: about 1,000 words.
    write_tps = read_tps = None
    wrote, w_took = _timed(lambda: ask([{"role": "user", "content": WRITE_QUESTION}], 160,
                                       quiet))
    t = wrote.get("timings") if isinstance(wrote, dict) else None
    made = _usage(wrote).get("completion_tokens")
    if isinstance(t, dict) and t.get("predicted_per_second"):
        write_tps = float(t["predicted_per_second"])
    elif made:
        write_tps = float(made) / w_took
    read, r_took = _timed(lambda: ask([{"role": "user", "content": reading_prompt()}], 16,
                                      quiet, 300))
    t = read.get("timings") if isinstance(read, dict) else None
    u = _usage(read)
    if isinstance(t, dict) and t.get("prompt_per_second"):
        read_tps = float(t["prompt_per_second"])
    elif u.get("prompt_tokens"):
        cached = ((u.get("prompt_tokens_details") or {}).get("cached_tokens") or 0)
        fresh = max(1, int(u["prompt_tokens"]) - int(cached or 0))
        writing = (float(u.get("completion_tokens") or 0) / write_tps) if write_tps else 0.0
        read_tps = fresh / max(0.05, r_took - writing)
    if write_tps:
        learned["write_tps"] = round(write_tps, 1)
    if read_tps:
        learned["read_tps"] = round(read_tps, 1)
    context = _find_context(at, key, entries, use, timeout)
    lines = [f"{who} answered (“{answer[:30]}”) in {took:.1f} s."]
    if write_tps:
        speed = f"It writes about {_words_a_second(write_tps)} words a second"
        speed += (f" and reads about {_words_a_second(read_tps)}." if read_tps else ".")
        lines.append(speed)
    else:
        lines.append("Its speed was not reported.")
    lines.append(f"Context size: {context:,} tokens." if context
                 else "Context size: not reported.")
    if thinks:
        lines.append("It thinks before answering" + (
            "; thinking can be turned off for short questions." if learned["thinking_off"]
            else "; this server does not let the app turn that off."))
    else:
        lines.append("It answers without thinking first.")
    return {"setup": learned, "context": context, "lines": lines}


def _examine_tasks(at: str, key: str, use: str, how: Dict[str, Any], known: List[str],
                   setup: Dict[str, Any]) -> Dict[str, Any]:
    from src.ai import box_route
    if use and known and use not in known:
        return {"error": f"The server has no model called “{use}” (it has "
                         f"{', '.join(known)})."}
    text, took = _timed(lambda: box_route.ask(at, SHORT_QUESTION, use, key=key, how=how,
                                              limit=120))
    lines = [f"“{use or 'The default model'}” answered (“{text[:30]}”) in about "
             f"{took:.0f} s, by its /tasks route."]
    if not how.get("system"):
        lines.append("This server takes one prompt at a time: the instructions and the "
                     "question are sent together.")
    if how.get("in") == "query":
        lines.append("It takes the question in the address, so long questions go by the "
                     "completions route.")
    return {"setup": {}, "lines": lines, "context": None}
