"""The old name of the Dataset Curation window (decision 38, 12 Dec).

Model training moved to its own tool; what stayed here (gathering,
curating, splitting and exporting training and validation sets, and
the Corpus Library) now lives in ``src/ui/dataset_curation_window.py``.
This module is kept so every older import still works:
``from src.ui.training_tool_window import TrainingToolWindow`` and the
private dialogs alike. It *is* that module (one object, not a copy), so
a test that patches ``training_tool_window.DEFAULT_DB_PATH`` patches
the window it opens.
"""

import sys

from src.ui import dataset_curation_window as _curation

sys.modules[__name__] = _curation
