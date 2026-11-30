"""The box's own route: ``POST /tasks`` and ``GET /tasks/{job_id}`` (L.2).

The writer's server (FastAPI) has a route of its own beside the
completions route. Read from the box on 29 Nov:

- ``POST /tasks?prompt=…&model=…`` (query parameters; ``model`` defaults
  to ``critic``) answers ``{"job_id": "<uuid>"}`` at once;
- ``GET /tasks/<job_id>`` answers ``{"status": "running"}`` while it
  works, then ``{"status": "done", "result": "<text>"}``; an id it does
  not know gives ``{"status": "unknown"}`` with 200;
- a model name the box does not know stays ``running`` for ever, so a
  name is checked against the server's list first (when one is known)
  and a task still running past its time limit is a failure.

:func:`find` reads ``/openapi.json`` and says how to ask (the route, each
field's name, in the address or as JSON). :func:`send` gives the task
number and :func:`fetch` the answer or "not yet", separately, so a job
(8.1b) can keep the number and fetch the answer after a restart.
:func:`ask` does both, asking every 2 seconds at first and slowing to
every 15, within the time limit. A task is dropped on the box only when
it passes its time limit, and only if the box has a route for that
(the writer: drop a task only on success, failure or its time limit);
Cancel stops the app waiting and drops nothing.

A question too long for an address (the box takes it in the address
itself) is refused here with ``kind == "too_long"``; the caller sends it
by completions instead. No Qt here.
"""

from __future__ import annotations

import json
import time
import urllib.parse
from typing import Any, Callable, Dict, List, Optional

from src.ai import model_server
from src.ai.model_server import ServerError

#: The longest address the app sends: a question longer than this goes by
#: completions (servers refuse long addresses, often near 8 KB).
MAX_URL = 7000
POLL_FIRST = 2.0
POLL_MOST = 15.0
POLL_GROW = 1.5

PROMPT_NAMES = ("prompt", "text", "input", "query", "question", "message")
SYSTEM_NAMES = ("system", "system_prompt", "instructions")
TOKENS_NAMES = ("max_tokens", "max_new_tokens", "n_predict")


class NotYet(Exception):
    """The task is still running."""


def _get(url: str, key: str = "", timeout: float = 10) -> Dict[str, Any]:
    return model_server._request(url, key, None, timeout=timeout)


def find(address: str, key: str = "", timeout: float = 10) -> Optional[Dict[str, Any]]:
    """How to ask ``/tasks`` at this address, from its ``/openapi.json``;
    None when it has no such route (or does not describe itself).

    ``{"post": "/tasks", "fetch": "/tasks/{job_id}", "in": "query"|"json",
    "prompt": "prompt", "model": "model", "model_default": "critic",
    "system": "" or its field, "max_tokens": "" or its field,
    "drop": True when ``DELETE /tasks/{id}`` exists, "fields": [...]}``"""
    root = model_server.root_of(address)
    try:
        spec = _get(root + "/openapi.json", key, timeout)
    except ServerError as e:
        if e.kind in ("missing", "unreadable"):
            return None
        raise
    return read_openapi(spec)


def read_openapi(spec: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    paths = (spec or {}).get("paths") or {}
    post_path = next((p for p in paths if p.rstrip("/") == "/tasks"
                      and "post" in (paths[p] or {})), None)
    if post_path is None:
        return None
    post = paths[post_path]["post"] or {}
    fields: List[str] = []
    where = "query"
    model_default = ""
    for prm in post.get("parameters") or []:
        if (prm or {}).get("in") == "query" and prm.get("name"):
            fields.append(prm["name"])
            if prm["name"] == "model":
                model_default = str(((prm.get("schema") or {}).get("default")) or "")
    body = (((post.get("requestBody") or {}).get("content") or {})
            .get("application/json") or {}).get("schema") or {}
    if body:
        props = _props(spec, body)
        if props:
            where = "json"
            fields = list(props)
            m = props.get("model") or {}
            model_default = str(m.get("default") or model_default or "")
    lower = {f.lower(): f for f in fields}
    prompt = next((lower[n] for n in PROMPT_NAMES if n in lower), "")
    if not prompt:
        return None
    fetch_path = next((p for p in paths if p.startswith("/tasks/{")), "/tasks/{job_id}")
    drop = "delete" in (paths.get(fetch_path) or {})
    return {"post": post_path, "fetch": fetch_path, "in": where, "fields": fields,
            "prompt": prompt, "model": lower.get("model", ""),
            "model_default": model_default,
            "system": next((lower[n] for n in SYSTEM_NAMES if n in lower), ""),
            "max_tokens": next((lower[n] for n in TOKENS_NAMES if n in lower), ""),
            "drop": drop}


def _props(spec: Dict[str, Any], schema: Dict[str, Any]) -> Dict[str, Any]:
    ref = schema.get("$ref") or ""
    if ref.startswith("#/"):
        node: Any = spec
        for part in ref[2:].split("/"):
            node = (node or {}).get(part) or {}
        schema = node
    return dict(schema.get("properties") or {})


def join_prompt(prompt: str, system_prompt: Optional[str] = None,
                conversation_history: Optional[List[Dict[str, str]]] = None) -> str:
    """One prompt for a route that takes the prompt only: the instructions,
    the conversation so far, then the question."""
    parts = []
    if system_prompt:
        parts.append(system_prompt.strip())
    if conversation_history:
        said = []
        for turn in conversation_history:
            who = "You" if turn.get("role") == "assistant" else "Me"
            said.append(f"{who}: {turn.get('content', '')}")
        parts.append("The conversation so far:\n" + "\n".join(said))
    parts.append(prompt)
    return "\n\n".join(p for p in parts if p)


def _post_url(address: str, how: Dict[str, Any], values: Dict[str, Any]) -> str:
    root = model_server.root_of(address)
    url = root + how.get("post", "/tasks")
    if how.get("in") == "query":
        url += "?" + urllib.parse.urlencode({k: v for k, v in values.items() if v != ""})
    return url


def fits(address: str, how: Dict[str, Any], prompt: str, model: str = "") -> bool:
    """False when the question would make too long an address."""
    if how.get("in") != "query":
        return True
    values = {how.get("prompt") or "prompt": prompt}
    if model and how.get("model"):
        values[how["model"]] = model
    return len(_post_url(address, how, values)) <= MAX_URL


def send(address: str, prompt: str, model: str = "", *, key: str = "",
         how: Optional[Dict[str, Any]] = None, system_prompt: str = "",
         max_tokens: int = 0, timeout: float = 30) -> str:
    """Hand the question to the box; its task number."""
    how = how or {"post": "/tasks", "fetch": "/tasks/{job_id}", "in": "query",
                  "prompt": "prompt", "model": "model"}
    values: Dict[str, Any] = {}
    if system_prompt and how.get("system"):
        values[how["system"]] = system_prompt
    elif system_prompt:
        prompt = join_prompt(prompt, system_prompt)
    values[how.get("prompt") or "prompt"] = prompt
    if model and how.get("model"):
        values[how["model"]] = model
    if max_tokens and how.get("max_tokens"):
        values[how["max_tokens"]] = int(max_tokens)
    if not fits(address, how, prompt, model):
        raise ServerError("The question is too long to send to this address (it takes "
                          "the question in the address itself).", "too_long")
    url = _post_url(address, how, values)
    if how.get("in") == "json":
        got = model_server._request(url, key, values, timeout=timeout)
    else:
        got = model_server._request(url, key, None, timeout=timeout, method="POST")
    number = got.get("job_id") or got.get("id") or got.get("task_id")
    if not number:
        raise ServerError("The box took the question but gave no task number.", "unreadable")
    return str(number)


def _fetch_url(address: str, number: str, how: Optional[Dict[str, Any]] = None) -> str:
    path = (how or {}).get("fetch") or "/tasks/{job_id}"
    head = path.split("{", 1)[0]
    return model_server.root_of(address) + head + urllib.parse.quote(str(number), safe="")


def fetch(address: str, number: str, *, key: str = "",
          how: Optional[Dict[str, Any]] = None, timeout: float = 30) -> str:
    """The answer to task ``number``. Raises :class:`NotYet` while it runs,
    and ``ServerError`` when it failed (with the box's own words) or the box
    does not know the number (``kind == "unknown"``)."""
    got = _get(_fetch_url(address, number, how), key, timeout)
    status = str(got.get("status") or got.get("state") or "").lower()
    if status in ("running", "queued", "pending", "waiting", "started", "processing"):
        raise NotYet()
    if status in ("done", "finished", "complete", "completed", "success", "succeeded"):
        text = got.get("result")
        if isinstance(text, dict):
            text = text.get("text") or text.get("content") or json.dumps(text)
        if text is None:
            text = got.get("text") or got.get("output") or ""
        return model_server._THINK_RX.sub("", str(text)).strip()
    if status == "unknown":
        raise ServerError("The box does not know that task (it may have restarted).",
                          "unknown")
    words = got.get("error") or got.get("detail") or got.get("result") or status or "no reason"
    raise ServerError(f"The box says the task failed: {str(words)[:300]}", "failed")


def drop(address: str, number: str, *, key: str = "",
         how: Optional[Dict[str, Any]] = None) -> bool:
    """Tell the box to drop a task (only when it has a route for that)."""
    if not (how or {}).get("drop"):
        return False
    try:
        model_server._request(_fetch_url(address, number, how), key, None, timeout=10,
                              method="DELETE")
        return True
    except ServerError:
        return False


def ask(address: str, prompt: str, model: str = "", *, key: str = "",
        how: Optional[Dict[str, Any]] = None, system_prompt: str = "", max_tokens: int = 0,
        limit: float = 900.0, cancelled: Optional[Callable[[], bool]] = None,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.monotonic,
        on_number: Optional[Callable[[str], None]] = None, number: str = "",
        elapsed: float = 0.0) -> str:
    """Send, then fetch until done, failed or past ``limit`` seconds.
    Past the limit the task is dropped (when the box can) and a
    ``timeout`` ServerError raised. ``cancelled()`` True stops the asking
    (``kind == "cancelled"``) and drops nothing. ``number`` (8.1b): a task
    sent before (kept in a job's file across a restart) is fetched first,
    with ``elapsed`` seconds already spent on it; one the box no longer
    knows is sent again."""
    start = clock() - max(0.0, float(elapsed or 0.0))
    if number:
        try:
            return fetch(address, number, key=key, how=how)
        except NotYet:
            pass
        except ServerError as e:
            if e.kind != "unknown":
                raise
            number = ""                          # the box restarted: asked again
            start = clock()
    if not number:
        number = send(address, prompt, model, key=key, how=how, system_prompt=system_prompt,
                      max_tokens=max_tokens, timeout=min(30.0, max(5.0, limit)))
        if on_number is not None:
            on_number(number)
    every = POLL_FIRST
    while True:
        try:
            return fetch(address, number, key=key, how=how)
        except NotYet:
            pass
        left = limit - (clock() - start)
        if left <= 0:
            drop(address, number, key=key, how=how)
            raise ServerError(f"The box was still working after {int(limit)} seconds, so "
                              "the question is treated as failed.", "timeout")
        step = min(every, left)
        waited = 0.0
        while waited < step:                     # Cancel is heard within half a second
            if cancelled is not None and cancelled():
                raise ServerError("Cancelled: the app stopped waiting (the box keeps the "
                                  "task).", "cancelled")
            bit = min(0.5, step - waited)
            sleep(bit)
            waited += bit
        every = min(POLL_MOST, every * POLL_GROW)
