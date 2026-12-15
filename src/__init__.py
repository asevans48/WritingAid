"""Writer Platform - Core package."""

# Tests and scripts only: with WRITINGAID_SCRATCH_SETTINGS set, every
# QSettings goes to a scratch folder instead of the writer's preferences
# (src/utils/scratch_settings.py). The app never sets it.
import os as _os
if _os.environ.get("WRITINGAID_SCRATCH_SETTINGS"):
    from src.utils.scratch_settings import from_env as _from_env
    _from_env()
