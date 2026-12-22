"""Where a picture's prompt goes, and whether it may go there (pieces PC.11
and PC.11b; points_of_change.md, *Models*; question PC (g), answered yes
20 Dec).

A picture is made by the backend the writer chose in Settings ▸ Image
Generation (rule 2). Two of the four ways it is made can send words online:

* **the backend itself**, when it is an online service (OpenAI's image
  models, Stability AI, Replicate): the prompt goes to that service;
* **"enhance prompt"**, when its model is an online one (Claude, ChatGPT,
  Gemini): the prompt, and for a portrait the person's description, go to
  that model.

For a project kept on the writer's own machines (``own_machines.kept``)
neither is sent: the backend is refused with a sentence that says why
(``refused``), and the prompt is used as written, not enhanced
(``may_enhance``), as every other feature does. A backend on this computer
(MLX, PyTorch) is never refused. Whatever is sent has the project's private
values taken out first (``clean``; CLAUDE.md: private details never reach a
model).

No Qt.
"""

from __future__ import annotations

from typing import Any, Dict, Optional

ONLINE_BACKENDS = {"openai_dalle": "OpenAI's image models", "stability_ai": "Stability AI",
                   "replicate": "Replicate"}
ON_THIS_COMPUTER = {"local_mlx", "local_torch"}


def _settings(settings: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    if settings is not None:
        return settings
    try:
        from src.config.genai_config import get_genai_config
        return get_genai_config().get_settings()
    except Exception:
        return {}


def provider(settings: Optional[Dict[str, Any]] = None) -> str:
    s = _settings(settings)
    raw = s.get("image_provider")
    if not raw:
        try:
            from src.ai.mlx_utils import can_use_mlx
            raw = "local_mlx" if can_use_mlx() else "local_torch"
        except Exception:
            raw = "local_torch"
    return str(getattr(raw, "value", raw))


def is_online_backend(settings: Optional[Dict[str, Any]] = None) -> bool:
    return provider(settings) in ONLINE_BACKENDS


def no_backend(settings: Optional[Dict[str, Any]] = None) -> str:
    """Why no picture can be made here ("" when one can): generating turned
    off in Settings, or a backend this version does not know."""
    s = _settings(settings)
    if not s.get("image_generation_enabled", True):
        return "Picture generation is turned off in Settings ▸ Image Generation."
    if provider(s) not in ONLINE_BACKENDS and provider(s) not in ON_THIS_COMPUTER:
        return "The picture backend in Settings ▸ Image Generation is not one this version knows."
    return ""


def _kept(project: Any = None) -> bool:
    try:
        from src.ai import own_machines
        return bool(own_machines.kept(project))
    except Exception:
        return True                       # could not tell: the safe side


def refused(project: Any = None, settings: Optional[Dict[str, Any]] = None) -> str:
    """The sentence to show when a picture's prompt would go to an online
    backend for a project kept on the writer's own machines; "" when it may
    be sent. ``project``: by default the job's own (``own_machines.for_project``)
    or the one open."""
    if not is_online_backend(settings) or not _kept(project):
        return ""
    name = ONLINE_BACKENDS.get(provider(settings), "an online service")
    return (f"This project stays on your own machines, and the picture backend set in "
            f"Settings ▸ Image Generation is online ({name}), so nothing was sent. Choose a "
            f"backend on this computer there, or bring a picture in from a file.")


# ── PC.11b: every send asks first ─────────────────────────────────────

GUARD_ANSWER = "Error generating text"       # own_machines' answer when nothing was sent


def _project() -> Any:
    """The job's own project (``own_machines.for_project``), else the one open."""
    try:
        from src.ai import own_machines
        got = getattr(own_machines._tls, "project", None)     # noqa: SLF001
        if got is not None:
            return got
    except Exception:
        pass
    try:
        from src.models import project_kind
        return project_kind.current()
    except Exception:
        return None


def may_enhance(llm: Any) -> bool:
    """Whether "enhance prompt" may ask ``llm``: never an online model for a
    project kept on the writer's own machines (the writer told once)."""
    if llm is None:
        return False
    try:
        from src.ai import own_machines
        if own_machines.is_online(llm) and _kept():
            own_machines._say("This project stays on your own machines, so the picture's "   # noqa: SLF001
                              f"prompt was not sent to {own_machines.name_of(llm)} to be "
                              "enhanced; it is drawn as written.")
            return False
    except Exception:
        return False
    return True


def usable_reply(reply: Any) -> bool:
    """A prompt model's reply that can be drawn: not empty, not an error."""
    text = (reply or "").strip() if isinstance(reply, str) else ""
    return bool(text) and not text.startswith((GUARD_ANSWER, "Error:"))


def clean(text: str, project: Any = None) -> str:
    """``text`` with the project's private values taken out (CLAUDE.md:
    private details never reach a model)."""
    try:
        from src.ai import privacy
        return privacy.redact(text or "", privacy.terms(project if project is not None
                                                         else _project()))
    except Exception:
        return text or ""
