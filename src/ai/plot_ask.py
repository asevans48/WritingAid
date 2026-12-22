"""The Plot tab's request, built in one place (piece S.8; X.14 (g)).

``plot_manager._ask_plot_ai`` sends what :func:`request` builds, and the
tab's **Preview context** shows what :func:`preview` builds with it: the
short instructions a small model is given, the kind's words, the other
subprojects when they are sent, every block fitted to the model, and the
earlier turns as they go. Before S.8 the preview showed the full
instructions and the blocks before they were fitted.

The preview sends nothing: :class:`Unsent` stands in front of the model,
with its size and its name, and answers "" to any request.

No Qt here.
"""

from __future__ import annotations

import copy
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Sequence

WANT = 1500                      #: the reply asked for before X.11


@dataclass
class Request:
    prompt: str
    system: str
    history: List[Dict[str, Any]] = field(default_factory=list)
    max_tokens: int = WANT
    lines: List[str] = field(default_factory=list)   #: what was shortened, in words


def model(ctx: Dict[str, Any]) -> Any:
    """The model a question goes to: the Plot task's, else the one the
    window was handed, else the writer's default (None: none is set up)."""
    llm = None
    try:
        from src.ai.task_llm import build_task_llm_override
        llm = build_task_llm_override("plot")
    except Exception as e:                                  # noqa: BLE001
        print(f"[plot-ai] task LLM lookup failed: {e}")
    if llm is None and (ctx or {}).get("llm_client") is not None:
        llm = ctx["llm_client"]
    if llm is None:
        from src.ai import default_models
        llm = default_models.cloud_only()
    return llm


def request(prompt: str, history: Sequence[Dict[str, Any]], ctx: Dict[str, Any], llm: Any,
            chat: str = "plot") -> Request:
    """``prompt`` (the tab's blocks and the question) as it is sent to
    ``llm``. ``chat``: whose kept summary and lines are used."""
    from src.ai import chat_fit, chat_kind, chat_parts, chat_short, subproject_uses
    project = (ctx or {}).get("_project")
    prompt = subproject_uses.into_plot_ai(prompt, ctx, llm)   # J.11: when on
    system = chat_short.plot_system(llm, project)   # X.13
    system = chat_kind.rules(system, "plot", llm, project)   # S.16: the house rules (rules_chats)
    prompt, sent, reply = chat_parts.fit_plot(llm, prompt, system, history, WANT, chat=chat)
    prompt = chat_kind.lines(project, prompt)   # S.16: the app's lines in the kind's words, after
                                                # the fitting, which reads the blocks' headings
    lines = chat_fit.take_lines(chat) if chat != "plot" else []
    return Request(prompt, system, sent, reply, lines)


class Unsent:
    """A model's size, name and counter, and no way to ask it anything."""

    def __init__(self, llm: Any) -> None:
        self.__dict__["_llm"] = llm

    def __getattr__(self, name: str) -> Any:
        return getattr(self.__dict__["_llm"], name)

    def generate_text(self, *_a: Any, **_k: Any) -> str:
        return ""


PREVIEW = "plot preview"
#: The one thing a preview cannot show: a summary only the model can write.
SUMMARY_LATER = ("Your earliest messages do not fit this model: when you ask, it summarises "
                 "them first. They are left out here.")


def preview(build: Callable[[str, Dict[str, Any]], str], question: str, ctx: Dict[str, Any],
            turns: Sequence[Dict[str, Any]], summary: str, fold: Callable[..., Any]) -> Request:
    """What asking ``question`` now would send, with nothing sent and
    nothing kept changed. ``build`` makes the tab's blocks; ``turns`` are
    the earlier turns still sent word for word, and ``fold`` the tab's own
    shortening of them."""
    from src.ai import chat_fit
    ctx = dict(ctx or {})
    asked = [dict(t) for t in turns or []]
    if question:                     # as _on_ai_ask: the question is the last turn too
        asked.append({"role": "user", "content": question})
    cut, summary = fold(asked, summary)
    if summary and not ctx.get("history_summary"):
        ctx["history_summary"] = summary
    prompt = build(question or "<your question here>", ctx)
    llm = model(ctx)
    if llm is None:
        from src.ai import chat_kind, chat_short
        project = ctx.get("_project")
        return Request(chat_kind.lines(project, prompt),
                       chat_kind.rules(chat_short.plot_system(None, project), "plot", None, project),
                       asked[cut:],
                       lines=["No model is set up yet: shown as it would go to one with room."])
    chat_fit.forget(PREVIEW)
    chat_fit.store(PREVIEW).update(copy.deepcopy(
        {k: v for k, v in chat_fit.store("plot").items() if not k.startswith("said_")}))
    try:
        got = request(prompt, asked[cut:], ctx, Unsent(llm), chat=PREVIEW)
        got.lines = [SUMMARY_LATER if x == chat_fit.LEFT_OUT_LINE else x for x in got.lines]
        return got
    finally:
        chat_fit.forget(PREVIEW)
