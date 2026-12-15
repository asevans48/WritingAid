"""The sweep's own settings folder (piece X.1).

:func:`isolated` points the app's settings, its server profiles and its
per-project stores at a scratch folder for as long as it is open, and
stores the stand-in server's profile, so neither the test nor the
scripts ever read or write the writer's settings. LanguageTool is never
started. Used by ``tests/test_every_task_fits.py`` and by the two
scripts.

No Qt here.
"""

from __future__ import annotations

import contextlib
import os
from pathlib import Path
from typing import Iterator


@contextlib.contextmanager
def isolated(folder: Path) -> Iterator[None]:
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from src.config import creativeos_config as cc
    from src.ai import server_profiles, task_model
    from tests.fits.recorder import set_up_profiles
    from tests.fits.tasks import patched
    conf = folder / "creativeos"
    swaps = [(cc, "CREATIVEOS_DIR", conf), (cc, "CREATIVEOS_CONFIG_FILE", conf / "config.json"),
             (cc, "LEGACY_WRITER_CONFIG", folder / "no_legacy.json"),
             (cc, "TRAINED_MODELS_REGISTRY", conf / "trained_models.json"),
             (cc, "_instance", None)]
    try:
        from src.ai import readiness as rd
        swaps.append((rd.Scanner, "_languagetool_ready", staticmethod(lambda: False)))
    except Exception:
        pass
    try:                                     # the Grammar report's own LanguageTool
        from src.ai.chapter_analysis_agent import GrammarAnalyzer
        swaps.append((GrammarAnalyzer, "_langtool", False))
    except Exception:
        pass
    try:
        from src.utils.proofing import LanguageToolEngine
        swaps.append((LanguageToolEngine, "ensure_started", lambda self: False))
    except Exception:
        pass
    with patched(*swaps):
        task_model.forget()
        server_profiles.reset_memory(answered_too=True)
        set_up_profiles()
        try:
            yield
        finally:
            from src.models import project_kind as pk
            pk.set_current(None)
            pk.forget()
            task_model.forget()
            server_profiles.reset_memory(answered_too=True)
