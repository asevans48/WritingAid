"""Whether a renderer can be used here, asked as cheaply as it can be (SP.2).

Answering means loading ``diffusers`` and ``torch``: about a second and 250
MB. So a library that is not on this computer is answered for without
loading anything, and a yes is kept for the run. A no is asked again each
time, as it always was: the writer may have installed the library since.
"""

from __future__ import annotations

import importlib
import importlib.util
import sys
from typing import Any, Callable, Set

_LIBRARIES = ("diffusers", "torch")
_yes: Set[str] = set()


def is_there(library: str) -> bool:
    """Whether ``library`` can be found, without loading it. One that is
    found may still fail to load: only loading it says that."""
    if library in sys.modules:
        return sys.modules[library] is not None
    try:
        return importlib.util.find_spec(library) is not None
    except Exception:
        return True                         # cannot tell: let the loading say


def has_diffusers() -> bool:
    if not is_there("diffusers"):
        return False
    try:
        importlib.import_module("diffusers")
        return True
    except Exception:
        return False


def has_torch_with_gpu() -> bool:
    if not is_there("torch"):
        return False
    try:
        import torch
        return torch.cuda.is_available() or (
            hasattr(torch.backends, "mps")
            and torch.backends.mps.is_available())
    except Exception:
        return False


def kept(name: str, ask: Callable[[], bool]) -> bool:
    """``ask()``, or the yes it gave before for the renderer ``name``."""
    if name in _yes:
        return True
    answer = bool(ask())
    if answer:
        _yes.add(name)
    return answer


def forget() -> None:
    """Ask again from here on: an install has just finished."""
    _yes.clear()


def would_load(backend: Any) -> bool:
    """Whether asking ``backend.is_installed()`` now would load a library."""
    if not hasattr(backend, "_has_diffusers") or getattr(backend, "name", "") in _yes:
        return False
    return is_there("diffusers") and any(sys.modules.get(n) is None for n in _LIBRARIES)
