"""The AI adapter: one place every AI feature asks (piece A.4, 2 Dec).

The brief (``docs/publishing/pieces/174-A.4-…``):

    feature ──► adapter.plan(task, model or spec, message, project)
                    ├─ tier          model_tier
                    ├─ prompt        the prompt bank        (A.6)
                    ├─ rules         house rules            (A.6)
                    ├─ tools         the tool registry      (A.5)
                    ├─ context       the context plan       (A.7)
                    ├─ contract      the reply's format     (A.5)
                    └─ plain         the result with no model (A.8)

**A.4 builds the frame and changes no reply.** A :class:`Plan` carries the
task, the tier, the model and the plain result; its ``prompt``, ``rules``,
``tools`` and ``context`` are None, which means "as the feature builds
them today". A feature that asks gets exactly what it sent before.

Three things are true from A.4 on:

* **Disable all AI** is honoured here (:func:`ai_off`): the plan has no
  model, whatever a task's own setting names. ``task_model`` and the
  default routes ask the same function, so no route builds a model with
  it on.
* :func:`llm_failed` is the one test for a model's failure text
  ("Error generating text: …"); :func:`failure_words` says it plainly.
* :func:`register_plain` keeps each task's deterministic result (A.8
  registers the rest).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Dict, Optional

from src.ai import model_tier

FAILED = "Error generating text:"
OFF_WORDS = "AI is switched off in Settings (Disable all AI)."


def ai_off() -> bool:
    """Disable all AI, as the writer set it (shared with the launcher's
    settings since round 135). Never raises: when it cannot be read, AI
    is taken as on, as before."""
    try:
        from src.config.ai_config import get_ai_config
        return bool(get_ai_config().is_ai_disabled())
    except Exception:
        return False


def llm_failed(text: Any) -> bool:
    """True when ``text`` is a model's failure, not its answer."""
    return isinstance(text, str) and text.lstrip().startswith(FAILED)


def failure_words(text: str) -> str:
    """The failure in plain words, without the internal prefix."""
    why = (text or "").strip()
    if why.startswith(FAILED):
        why = why[len(FAILED):].strip()
    return f"The model did not answer: {why}" if why else "The model did not answer."


PLAIN: Dict[str, Callable[..., Any]] = {}


def register_plain(task: str, fn: Callable[..., Any]) -> None:
    """The task's result with no model (A.8)."""
    PLAIN[task] = fn


@dataclass
class Plan:
    task: str
    tier: str
    llm: Any = None
    why: str = ""                       # when tier is none: why, in plain words
    plain: Optional[Callable[..., Any]] = None
    prompt: Any = None                  # A.6: None = as the feature builds it
    rules: Any = None                   # A.6
    tools: Any = None                   # A.5
    context: Any = None                 # A.7
    extra: Dict[str, Any] = field(default_factory=dict)

    @property
    def has_model(self) -> bool:
        return self.tier != model_tier.NONE and self.llm is not None


def plan(task: str, llm: Any = None, spec: Any = None, *, build: bool = False,
         message: str = "", project: Any = None) -> Plan:
    """The plan for one request.

    ``llm``: the model the feature already has. ``spec``: a task setting
    to size without building it. ``build``: build the task's model
    (``task_model.for_task``) when neither is given."""
    if ai_off():
        return Plan(task, model_tier.NONE, None, OFF_WORDS, PLAIN.get(task))
    if llm is None and spec is None and build:
        try:
            from src.ai import task_model
            llm = task_model.for_task(task)
        except Exception as e:
            return Plan(task, model_tier.NONE, None, f"No model could be set up ({e}).",
                        PLAIN.get(task))
    if llm is not None:
        tier = model_tier.tier_of(llm)
    elif spec is not None:
        tier = model_tier.tier_of_spec(spec)
    else:
        tier = model_tier.NONE
    why = "" if tier != model_tier.NONE else "No model is set up for this task."
    return Plan(task, tier, llm, why, PLAIN.get(task))
