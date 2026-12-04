"""One way to get a task's model (piece L.1).

Every model call names a task (rule L3), and every task can use any
model the writer sets for it in Settings ▸ Task Routing: a trained
model, a model on this computer, an online model, or a server of its own
(V.6). This module is the one place a feature asks for that model.

* :func:`chosen` is the model the writer chose for the task, by the chain
  the task already has (its own setting, then General where the task falls
  back to it, and for the Critique the Plot model), or None when nothing is
  chosen. It calls the existing choosers (``task_llm``, ``voice_llm``,
  ``adaptation``), which keep their chains.
* :func:`for_task` is :func:`chosen`, else the default model: the caller's
  own (``default_models``, exactly as that place built it before L.1), or
  the task's usual one (``word_suggest.get_llm`` for writing,
  ``task_llm.build_default_llm`` for the rest).
* :func:`book_llm` is the new task, **Book check & long reads**
  (``model_for_book``): the book check with a model, proofreading inside
  it and the editorial letter. Empty, it is the Critique's model, and with
  no Critique or Plot model the default model (the writer's answer to
  section 3 (b), 29 Nov).
* :func:`forget` drops every client kept between uses, so a changed setting
  (a new server address, a new key) is used without a restart.
* :func:`stood_in` / :func:`made_by`: a result made by a server's stand-in
  says so (rule L4).

No Qt here.
"""

from __future__ import annotations

from typing import Any, Callable, Optional

BOOK = "book"
BOOK_KEY = "model_for_book"
STANDING_IN = "standing in for the server"


def _config():
    from src.config.creativeos_config import get_creativeos_config
    return get_creativeos_config()


def _setting(key: str) -> str:
    try:
        return (_config().get(key, "") or "").strip()
    except Exception:
        return ""


def _kind(task: str) -> str:
    """The kind of model the task's chain resolves to ("" when none)."""
    try:
        res = _config().resolve_task_model(task) or {}
        return ((res.get("spec") or {}).get("kind") or "")
    except Exception:
        return ""


def _ai_off() -> bool:
    """Disable all AI (A.4: the one check, ``adapter.ai_off``)."""
    from src.ai.adapter import ai_off
    return ai_off()


# ── The chosen model ─────────────────────────────────────────────────

def is_set(task: str) -> bool:
    """A model is chosen for ``task`` (its own setting or General's),
    without building it."""
    return bool(_kind(task))


def chosen(task: str, default: Optional[Callable[[], Any]] = None, *,
           trained: bool = True) -> Any:
    """The model the writer chose for ``task``, or None (the caller's
    default then). ``default`` is what a server that doesn't answer hands
    over to (the task's next model; else the task's default chain).
    ``trained=False`` leaves a trained model to a caller that already
    reaches it its own way (the Assistant's chat, the Rephrase window)."""
    if _ai_off():                                   # A.4: no route builds a model with AI off
        return None
    from src.ai import task_llm
    if task == BOOK:
        return book_llm(include_default=False)
    if task == "critique":
        return task_llm.build_critique_llm()
    if task == "adaptation":
        from src.ai import adaptation
        if adaptation.own_model_set():
            llm = task_llm.build_task_llm_override(task, fallback=default)
            if llm is not None:
                return llm
        return chosen("rephrase", default, trained=trained)
    if task == "voice":
        from src.ai import voice_llm
        if not voice_llm.configured():
            return None
        return task_llm.build_task_llm_override(task, fallback=default)
    if not trained and _kind(task) == "trained":
        return None
    try:
        return task_llm.build_task_llm_override(task, fallback=default)
    except Exception as e:
        print(f"[task model] {task}: {e}")
        return None


def for_task(task: str, default: Optional[Callable[[], Any]] = None, *,
             trained: bool = True, unless_off: bool = False) -> Any:
    """The task's model: :func:`chosen`, else ``default()`` (the caller's
    default model, built as it always was), else the task's usual default.
    ``unless_off``: None when AI is turned off in Settings (the places that
    checked that first still do)."""
    if _ai_off():                                   # A.4: always, not only ``unless_off``
        return None
    llm = chosen(task, default, trained=trained)
    if llm is not None:
        return llm
    if default is not None:
        return default()
    from src.ai import task_llm
    if task in ("rephrase", "voice"):
        from src.ai import word_suggest
        return word_suggest.get_llm()
    if task == "adaptation":
        from src.ai import adaptation
        return adaptation.get_llm()
    if task == BOOK:
        return book_llm()
    return task_llm.build_default_llm()


# ── Book check & long reads ──────────────────────────────────────────

def book_llm(spec_override: str = "", include_default: bool = True) -> Any:
    """The model for the book check, proofreading inside it and the
    editorial letter: Book check & long reads when set, else the Critique's
    model (``spec_override``: the Critique tab's own picker), else the
    default model. A Book server that doesn't answer hands over to the
    Critique's chain."""
    from src.ai import task_llm
    spec = _setting(BOOK_KEY)
    if spec:
        def rest():
            return task_llm.build_critique_llm(spec_override) or task_llm.build_default_llm()
        try:
            llm = task_llm.build_llm_from_spec(spec, fallback=rest, task=BOOK)
        except Exception as e:
            print(f"[task model] book: {e}")
            llm = None
        if llm is not None:
            return llm
    llm = task_llm.build_critique_llm(spec_override)
    if llm is None and include_default:
        llm = task_llm.build_default_llm()
    return llm


# ── Forgetting kept clients ──────────────────────────────────────────

def forget() -> None:
    """Drop every model client kept between uses (after Settings or the
    A server… box is saved): word suggestions' writing model, the voice
    jobs' models, the Tests tab's Change… choice for this session, and
    which servers were thought to be off. The Rephrase window builds its
    agent each time it opens, so it keeps nothing to drop."""
    try:
        from src.ai import word_suggest
        with word_suggest._LOCK:
            word_suggest._LLM.clear()
    except Exception as e:
        print(f"[task model] word suggestions: {e}")
    try:
        from src.ai import voice_llm
        voice_llm.forget()
    except Exception as e:
        print(f"[task model] voice: {e}")
    try:
        from src.ai import character_tests
        character_tests.set_session(None)
    except Exception as e:
        print(f"[task model] tests: {e}")
    try:
        from src.ai import task_server
        task_server.reset()
    except Exception as e:
        print(f"[task model] servers: {e}")


# ── Who made a result (L4) ───────────────────────────────────────────

def stood_in(llm: Any) -> bool:
    """True when a server didn't answer and its stand-in made the result."""
    try:
        from src.ai.task_server import TaskServerClient
        return isinstance(llm, TaskServerClient) and getattr(llm, "last_used", "") == "fallback"
    except Exception:
        return False


def made_by(llm: Any, name: str = "") -> str:
    """The name a result heads with: "Gemma 4 12B, standing in for the
    server" when the stand-in answered, else the name."""
    if not name:
        from src.data import answer_scores
        name = answer_scores.model_name(llm) or "the model"
    return f"{name}, {_standing_in(llm)}" if stood_in(llm) else name


def _standing_in(llm: Any) -> str:
    """"standing in for the server", and "(asked 3 times)" when the server
    was tried more than once (L.2)."""
    tries = getattr(llm, "last_tries", 0) or 0
    return STANDING_IN + (f" (asked {tries} times)" if isinstance(tries, int) and tries > 1
                          else "")


def say_stood_in(llm: Any, result: Any) -> Any:
    """A result (a dict with "short" and "model") made by a server's
    stand-in, marked so its card heads "Gemma 4, standing in for the
    server" (the model's own name stays in "model", which scores use)."""
    if isinstance(result, dict) and stood_in(llm):
        who = result.get("short") or result.get("model") or "the model"
        if STANDING_IN not in who:
            result["short"] = f"{who}, {_standing_in(llm)}"
        result["stood_in"] = True
    return result


def short(llm: Any) -> str:
    """A model's short name ("Cydonia 24B", "qwen3.5-122b")."""
    try:
        from src.ai import character_tests
        from src.data import answer_scores
        return character_tests.short_name(answer_scores.model_name(llm)) or "the model"
    except Exception:
        return "the model"


# ── Names, for the A server… box's question ──────────────────────────

def spec_name(spec: str) -> str:
    """A short name for a stored model spec ("Cydonia 24B", "claude"), ""
    for none."""
    spec = (spec or "").strip()
    if not spec:
        return ""
    try:
        from src.ai import character_tests
        from src.config.creativeos_config import parse_task_model_spec
        name = character_tests.short_name(character_tests._spec_name(spec))
        if name:
            return name
        parsed = parse_task_model_spec(spec)
        return parsed.get("provider") or parsed.get("name") or spec
    except Exception:
        return spec
