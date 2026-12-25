"""Reusable local-model picker — catalog, downloader, and UI widget.

The Writing Tool's settings dialog used to own all of this. We pulled
it out so the CreativeOS settings dialog (and any future tool) can
drop in the same picker without copy-pasting hundreds of lines.

Public surface:
  * ``LocalModelInfo`` — dataclass describing one downloadable model
  * ``MLX_MODELS`` / ``PYTORCH_MODELS`` — platform-specific catalogs
  * ``get_available_models()`` — picks the right catalog for the host
  * ``ModelDownloadWorker`` — QThread that calls ``snapshot_download``
  * ``ModelPickerWidget`` — self-contained QGroupBox with list, details,
    progress, and a ``model_selected(model_id)`` signal callers consume

The catalogs are MLX-first on Apple Silicon (pre-quantized 4-bit) and
fall back to PyTorch wheels everywhere else.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional

from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import (
    QGroupBox, QVBoxLayout, QHBoxLayout, QLabel, QListWidget,
    QListWidgetItem, QProgressBar, QPushButton, QMessageBox,
    QDialog, QDialogButtonBox, QCheckBox, QWidget, QScrollArea, QLineEdit,
)

from src.ai.mlx_utils import can_use_mlx
from src.ui.ui_kit import PALETTE  # one look (D.8)
from src.ui.seen import word_ink


@dataclass
class LocalModelInfo:
    """Information about a local model available for download."""
    model_id: str
    display_name: str
    size_gb: float
    description: str
    ram_required: str
    best_for: str
    requires_trust_remote_code: bool = False


# MLX Models for Apple Silicon (M1/M2/M3/M4/M5)
MLX_MODELS: List[LocalModelInfo] = [
    # === Small (8GB RAM) — Gemma, Qwen, Phi ===
    LocalModelInfo(
        model_id="mlx-community/gemma-4-E2B-it-4bit",
        display_name="Gemma 4 E2B - MLX",
        size_gb=1.4,
        description="Smallest Gemma 4 — efficient mode, multimodal",
        ram_required="6GB+",
        best_for="Fastest Gemma 4, drafts and quick rephrasing",
        requires_trust_remote_code=False,
    ),
    LocalModelInfo(
        model_id="unsloth/gemma-4-E4B-it-UD-MLX-4bit",
        display_name="Gemma 4 E4B - MLX",
        size_gb=2.5,
        description="Google Gemma 4, multimodal, very fast",
        ram_required="8GB+",
        best_for="General writing, creative tasks, fast inference",
        requires_trust_remote_code=False,
    ),
    LocalModelInfo(
        model_id="mlx-community/gemma-3-4b-it-4bit",
        display_name="Gemma 3 (4B) - MLX",
        size_gb=2.0,
        description="Google's solid 4B model, great on MLX",
        ram_required="8GB+",
        best_for="Creative writing, dialogue",
        requires_trust_remote_code=False,
    ),
    LocalModelInfo(
        model_id="mlx-community/Qwen3-4B-4bit",
        display_name="Qwen 3 (4B) - MLX",
        size_gb=2.0,
        description="Latest Qwen, fast and capable",
        ram_required="8GB+",
        best_for="General writing, latest features",
        requires_trust_remote_code=False,
    ),
    LocalModelInfo(
        model_id="mlx-community/Phi-3-mini-4k-instruct-4bit",
        display_name="Phi-3 Mini (3.8B) - MLX",
        size_gb=2.0,
        description="Microsoft's efficient model",
        ram_required="8GB+",
        best_for="General writing, rephrasing, fast",
        requires_trust_remote_code=False,
    ),
    # === Medium (16GB RAM) ===
    LocalModelInfo(
        model_id="mlx-community/Qwen3-8B-4bit",
        display_name="Qwen 3 (8B) - MLX [Recommended]",
        size_gb=4.0,
        description="Excellent all-around model",
        ram_required="8GB+",
        best_for="All-around best choice for most tasks",
        requires_trust_remote_code=False,
    ),
    LocalModelInfo(
        model_id="mlx-community/gemma-3-12b-it-4bit",
        display_name="Gemma 3 (12B) - MLX",
        size_gb=6.0,
        description="Google's high-quality 12B model",
        ram_required="16GB+",
        best_for="Creative writing, complex tasks",
        requires_trust_remote_code=False,
    ),
    LocalModelInfo(
        model_id="mlx-community/Qwen3-14B-4bit",
        display_name="Qwen 3 (14B) - MLX",
        size_gb=7.0,
        description="High-quality, 128K context",
        ram_required="16GB+",
        best_for="Storytelling, long chapters, worldbuilding",
        requires_trust_remote_code=False,
    ),
    # === Large (32GB RAM) ===
    LocalModelInfo(
        model_id="mlx-community/gemma-4-26b-a4b-it-4bit",
        display_name="Gemma 4 26B-A4B - MLX [MoE, Fast]",
        size_gb=14.0,
        description="Gemma 4 MoE — only 4B params active, fast for its size",
        ram_required="24GB+",
        best_for="High quality with fast inference",
        requires_trust_remote_code=False,
    ),
    LocalModelInfo(
        model_id="mlx-community/gemma-4-26b-a4b-it-8bit",
        display_name="Gemma 4 26B-A4B 8-bit - MLX [MoE, Higher Fidelity]",
        size_gb=28.0,
        description="Gemma 4 MoE at 8-bit — closer to full quality than 4-bit, "
                    "about twice the memory",
        ram_required="48GB+",
        best_for="Best 26B quality on high-memory machines",
        requires_trust_remote_code=False,
    ),
    LocalModelInfo(
        model_id="mlx-community/gemma-3-27b-it-4bit",
        display_name="Gemma 3 (27B) - MLX",
        size_gb=14.0,
        description="Google's top-tier Gemma 3",
        ram_required="32GB+",
        best_for="Maximum quality creative writing",
        requires_trust_remote_code=False,
    ),
    LocalModelInfo(
        model_id="mlx-community/Qwen3-30B-A3B-4bit",
        display_name="Qwen 3 (30B) - MLX",
        size_gb=15.0,
        description="Qwen MoE with exceptional quality",
        ram_required="32GB+",
        best_for="Highest quality, latest features",
        requires_trust_remote_code=False,
    ),
    LocalModelInfo(
        model_id="mlx-community/gemma-4-31b-it-4bit",
        display_name="Gemma 4 31B - MLX [Frontier]",
        size_gb=17.0,
        description="Gemma 4 31B — frontier quality, 256K context",
        ram_required="32GB+",
        best_for="Maximum quality, nuanced dialogue, worldbuilding",
        requires_trust_remote_code=False,
    ),
    LocalModelInfo(
        model_id="mlx-community/gemma-4-31b-it-8bit",
        display_name="Gemma 4 31B 8-bit - MLX [Frontier, Higher Fidelity]",
        size_gb=34.0,
        description="Gemma 4 31B at 8-bit — closer to full quality than 4-bit, "
                    "about twice the memory",
        ram_required="64GB+",
        best_for="Top local quality on very high-memory machines",
        requires_trust_remote_code=False,
    ),
    # Cydonia 24B v3.1 — TheDrummer's creative-writing fine-tune
    # of Mistral Small 24B. Tuned hard for fiction / RP / longform
    # storytelling; ranks well on creative-writing leaderboards.
    # 4-bit MLX weights: ~13 GB on disk, ~16-20 GB peak RAM during
    # generation depending on context length.
    LocalModelInfo(
        model_id="mlx-community/Cydonia-24B-v3.1-4bit",
        display_name="Cydonia 24B v3.1 - MLX [Creative]",
        size_gb=13.0,
        description="Drummer's creative-writing tune of Mistral "
                    "Small 24B — strong fiction / RP voice",
        ram_required="24GB+",
        best_for="Long-form fiction, character voice, dialogue",
        requires_trust_remote_code=False,
    ),
    # Skyfall 31B v4.2 — TheDrummer's creative fine-tune of Mistral's
    # Magistral Small 2509 (a reasoning model: its thinking blocks are
    # stripped before an answer is read, character_prompts.strip_thinking).
    # Added by C.1 for character voice and the Tests tab. A 4-bit MLX
    # conversion by an individual (not mlx-community), checked on Hugging
    # Face's API on 28 Nov 2026: ~18 GB on disk, 32 GB+ memory.
    LocalModelInfo(
        model_id="darthcrawl/skyfall-31b-v4.2-mlx-4bit",
        display_name="Skyfall 31B v4.2 - MLX [Creative]",
        size_gb=18.0,
        description="Drummer's creative tune of Magistral Small 2509 — "
                    "character voice and long-form fiction",
        ram_required="32GB+",
        best_for="Character voice, dialogue, long-form fiction",
        requires_trust_remote_code=False,
    ),
    # Qwen 3.6 35B-A3B — newer Qwen MoE; 35B total params with
    # only ~3B active per token, so wall-clock generation speed is
    # closer to a 7B model while quality tracks the full weight
    # set. 4-bit MLX weights ~18 GB on disk; all weights still
    # load into RAM, MoE only saves compute not memory.
    LocalModelInfo(
        model_id="mlx-community/Qwen3.6-35B-A3B-4bit",
        display_name="Qwen 3.6 35B-A3B - MLX [MoE, Fast]",
        size_gb=18.0,
        description="Qwen 3.6 MoE — 35B total / 3B active, fast "
                    "generation with frontier-tier quality",
        ram_required="32GB+",
        best_for="Highest quality with fast wall-clock inference",
        requires_trust_remote_code=False,
    ),
]


# PyTorch Models for Windows/Linux/Intel Macs
PYTORCH_MODELS: List[LocalModelInfo] = [
    LocalModelInfo(
        model_id="google/gemma-4-E2B-it",
        display_name="Gemma 4 E2B",
        size_gb=4.0,
        description="Smallest Gemma 4 — efficient mode, multimodal",
        ram_required="8GB+",
        best_for="Fast Gemma 4 inference on smaller machines",
        requires_trust_remote_code=False,
    ),
    LocalModelInfo(
        model_id="google/gemma-4-E4B-it",
        display_name="Gemma 4 E4B",
        size_gb=8.0,
        description="Google Gemma 4, multimodal, efficient",
        ram_required="8GB+",
        best_for="General writing, fast inference",
        requires_trust_remote_code=False,
    ),
    LocalModelInfo(
        model_id="google/gemma-3-4b-it",
        display_name="Gemma 3 (4B)",
        size_gb=8.0,
        description="Google's solid 4B model",
        ram_required="8GB+",
        best_for="Creative writing, dialogue",
        requires_trust_remote_code=False,
    ),
    LocalModelInfo(
        model_id="Qwen/Qwen2.5-3B-Instruct",
        display_name="Qwen 2.5 (3B)",
        size_gb=6.0,
        description="Fast and capable",
        ram_required="6GB+",
        best_for="Instructions, rephrasing, multilingual",
        requires_trust_remote_code=True,
    ),
    LocalModelInfo(
        model_id="microsoft/Phi-4-mini-instruct",
        display_name="Phi-4 Mini (3.8B)",
        size_gb=7.6,
        description="Microsoft's efficient model",
        ram_required="8GB+",
        best_for="General writing, rephrasing",
        requires_trust_remote_code=True,
    ),
    LocalModelInfo(
        model_id="Qwen/Qwen2.5-7B-Instruct",
        display_name="Qwen 2.5 (7B) [Recommended]",
        size_gb=14.0,
        description="Excellent all-around, 128K context",
        ram_required="16GB+",
        best_for="Long chapters, worldbuilding, all tasks",
        requires_trust_remote_code=True,
    ),
    LocalModelInfo(
        model_id="google/gemma-3-12b-it",
        display_name="Gemma 3 (12B)",
        size_gb=24.0,
        description="Google's high-quality 12B model",
        ram_required="24GB+",
        best_for="Creative writing, complex tasks",
        requires_trust_remote_code=False,
    ),
    LocalModelInfo(
        model_id="Qwen/Qwen3-14B",
        display_name="Qwen 3 (14B)",
        size_gb=28.0,
        description="Latest Qwen 3, 128K context",
        ram_required="32GB+",
        best_for="Storytelling, long chapters, worldbuilding",
        requires_trust_remote_code=True,
    ),
    LocalModelInfo(
        model_id="google/gemma-4-26b-a4b-it",
        display_name="Gemma 4 26B-A4B (MoE)",
        size_gb=26.0,
        description="Gemma 4 MoE — 4B active, fast for its size",
        ram_required="24GB+",
        best_for="High quality with fast inference",
        requires_trust_remote_code=False,
    ),
    LocalModelInfo(
        model_id="google/gemma-3-27b-it",
        display_name="Gemma 3 (27B)",
        size_gb=54.0,
        description="Google's top-tier Gemma 3",
        ram_required="32GB+",
        best_for="Advanced creative writing, multilingual",
        requires_trust_remote_code=False,
    ),
    LocalModelInfo(
        model_id="Qwen/Qwen3-30B-A3B",
        display_name="Qwen 3 (30B-A3B)",
        size_gb=60.0,
        description="Qwen MoE with exceptional quality",
        ram_required="32GB+",
        best_for="Highest quality, professional writing",
        requires_trust_remote_code=True,
    ),
    LocalModelInfo(
        model_id="google/gemma-4-31b-it",
        display_name="Gemma 4 31B",
        size_gb=62.0,
        description="Google Gemma 4 31B — frontier-quality, 256K context",
        ram_required="32GB+",
        best_for="Maximum quality writing, nuanced dialogue",
        requires_trust_remote_code=False,
    ),
]


def get_available_models() -> List[LocalModelInfo]:
    """Return the *running* catalog appropriate for this host plus
    any user-added custom models.

    MLX models on Apple Silicon, PyTorch models everywhere else. The
    user's custom models (saved via the Local Models picker's
    "+ Add custom model" row) are appended so new HF releases work
    without waiting for a code-side catalog update — handy when a
    fresh model lands between releases (e.g. a brand-new Gemma).
    """
    base = MLX_MODELS if can_use_mlx() else PYTORCH_MODELS
    # Dedupe by model_id when the writer adds a custom that
    # already exists in the built-in catalog.
    seen = {m.model_id for m in base}
    extras = [
        m for m in load_custom_models()
        if m.model_id not in seen
    ]
    try:                                   # X.7b: an embedding model never writes
        from src.ai.retrieval.embedding_models import not_embedding
        keep = set(not_embedding([m.model_id for m in extras]))
        extras = [m for m in extras if m.model_id in keep]
    except Exception as e:
        print(f"[models] embedding models not told apart: {e}")
    return base + extras


# ── Custom model registry — writers add new models without waiting
# for a built-in catalog update. Persists across sessions as JSON
# under the user's config dir so a writer who tested Gemma 5 on
# Monday still sees it on Tuesday.
_CUSTOM_MODELS_FILENAME = "custom_models.json"


def _custom_models_path():
    """JSON store for user-added models. Mirrors how the rest of
    the app stores per-user state under ``~/.writer_platform``."""
    from pathlib import Path as _P
    cfg_dir = _P.home() / ".writer_platform"
    cfg_dir.mkdir(parents=True, exist_ok=True)
    return cfg_dir / _CUSTOM_MODELS_FILENAME


def load_custom_models() -> List[LocalModelInfo]:
    """Read user-added models. Returns [] when the file is
    missing or unparseable — degrade quietly so a corrupt file
    doesn't break the model picker."""
    path = _custom_models_path()
    if not path.exists():
        return []
    try:
        import json
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception as e:
        print(f"[model_picker] custom_models load failed: {e}")
        return []
    out: List[LocalModelInfo] = []
    for entry in data if isinstance(data, list) else []:
        try:
            out.append(LocalModelInfo(
                model_id=str(entry.get("model_id", "")).strip(),
                display_name=str(entry.get(
                    "display_name",
                    entry.get("model_id", ""))).strip(),
                size_gb=float(entry.get("size_gb", 0.0)),
                description=str(entry.get(
                    "description", "User-added model.")),
                ram_required=str(entry.get(
                    "ram_required", "Unknown")),
                best_for=str(entry.get(
                    "best_for", "Writer-curated.")),
                requires_trust_remote_code=bool(entry.get(
                    "requires_trust_remote_code", False)),
            ))
        except Exception:
            continue
    return [m for m in out if m.model_id]


def save_custom_model(model: LocalModelInfo) -> None:
    """Append (or update) a custom model in the persistent store.
    Keyed by ``model_id`` so re-adding the same id replaces
    instead of duplicating."""
    import json
    existing = load_custom_models()
    by_id = {m.model_id: m for m in existing}
    by_id[model.model_id] = model
    path = _custom_models_path()
    payload = [
        {
            "model_id": m.model_id,
            "display_name": m.display_name,
            "size_gb": m.size_gb,
            "description": m.description,
            "ram_required": m.ram_required,
            "best_for": m.best_for,
            "requires_trust_remote_code":
                m.requires_trust_remote_code,
        }
        for m in by_id.values()
    ]
    path.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False),
        encoding="utf-8")


def delete_custom_model(model_id: str) -> bool:
    """Drop a custom model from the persistent store. Returns True
    when something was removed. Built-in catalog entries can't be
    deleted this way — they're code-defined."""
    import json
    existing = load_custom_models()
    keep = [m for m in existing if m.model_id != model_id]
    if len(keep) == len(existing):
        return False
    path = _custom_models_path()
    payload = [
        {
            "model_id": m.model_id,
            "display_name": m.display_name,
            "size_gb": m.size_gb,
            "description": m.description,
            "ram_required": m.ram_required,
            "best_for": m.best_for,
            "requires_trust_remote_code":
                m.requires_trust_remote_code,
        }
        for m in keep
    ]
    path.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False),
        encoding="utf-8")
    return True


# ── Training base models ─────────────────────────────────────
# PyTorch-format instruct bases a model is fine-tuned against
# via HuggingFace Trainer + PEFT (LoRA). Same families as the running
# catalog — Gemma 2/3/4, Qwen 2.5/3, Llama 3.2, Phi-3/4 — but always
# in the original PyTorch repo so AutoModelForCausalLM can load them.
# (MLX-format ids in MLX_MODELS aren't usable here; they're inference-
# only.) The user picks which entries are visible via the
# BaseModelManagerDialog (the Hub's 👁 Hidden models…).
TRAINING_BASE_MODELS: List[LocalModelInfo] = [
    # ── Tiny / fastest training loop ──
    LocalModelInfo(
        model_id="meta-llama/Llama-3.2-1B-Instruct",
        display_name="Llama 3.2 (1B Instruct)",
        size_gb=2.5,
        description="Smallest fine-tune-friendly Llama",
        ram_required="6GB+",
        best_for="Fastest training loop, prototyping",
        requires_trust_remote_code=False,
    ),
    LocalModelInfo(
        model_id="Qwen/Qwen2.5-1.5B-Instruct",
        display_name="Qwen 2.5 (1.5B Instruct)",
        size_gb=3.0,
        description="Compact, multilingual, 32K context",
        ram_required="6GB+",
        best_for="Fast iteration, structured generation",
        requires_trust_remote_code=True,
    ),

    # ── Small (2-4B) ──
    LocalModelInfo(
        model_id="google/gemma-2-2b-it",
        display_name="Gemma 2 (2B Instruct)",
        size_gb=5.0,
        description="Small, fast, fine-tunes well with LoRA",
        ram_required="8GB+",
        best_for="Voice/style imitation, instruction tuning",
        requires_trust_remote_code=False,
    ),
    LocalModelInfo(
        model_id="Qwen/Qwen2.5-3B-Instruct",
        display_name="Qwen 2.5 (3B Instruct)",
        size_gb=6.0,
        description="Capable mid-size base, good for voice training",
        ram_required="8GB+",
        best_for="Voice training, longer contexts",
        requires_trust_remote_code=True,
    ),
    LocalModelInfo(
        model_id="Qwen/Qwen3-4B",
        display_name="Qwen 3 (4B Instruct)",
        size_gb=8.0,
        description="Latest Qwen, fast and capable",
        ram_required="12GB+",
        best_for="General writing, latest features",
        requires_trust_remote_code=True,
    ),
    LocalModelInfo(
        model_id="meta-llama/Llama-3.2-3B-Instruct",
        display_name="Llama 3.2 (3B Instruct)",
        size_gb=6.0,
        description="Solid mid-size Llama, popular for fine-tunes",
        ram_required="8GB+",
        best_for="Voice/style, balanced speed and quality",
        requires_trust_remote_code=False,
    ),
    LocalModelInfo(
        model_id="microsoft/Phi-3-mini-4k-instruct",
        display_name="Phi-3 Mini (3.8B Instruct)",
        size_gb=7.0,
        description="Microsoft's reasoning-focused small base",
        ram_required="8GB+",
        best_for="Q&A, structured tasks, plot generation",
        requires_trust_remote_code=True,
    ),
    LocalModelInfo(
        model_id="microsoft/Phi-4-mini-instruct",
        display_name="Phi-4 Mini (3.8B Instruct)",
        size_gb=7.6,
        description="Latest Phi mini, improved reasoning",
        ram_required="8GB+",
        best_for="Q&A, plot/outline tasks",
        requires_trust_remote_code=True,
    ),
    LocalModelInfo(
        model_id="google/gemma-3-4b-it",
        display_name="Gemma 3 (4B Instruct)",
        size_gb=8.0,
        description="Google's solid 4B base for fine-tuning",
        ram_required="12GB+",
        best_for="Higher-quality voice and creative training",
        requires_trust_remote_code=False,
    ),
    LocalModelInfo(
        model_id="google/gemma-4-E2B-it",
        display_name="Gemma 4 E2B (Instruct)",
        size_gb=4.0,
        description="Smallest Gemma 4 — efficient mode, multimodal",
        ram_required="8GB+",
        best_for="Fastest Gemma 4 fine-tunes, voice training",
        requires_trust_remote_code=False,
    ),
    LocalModelInfo(
        model_id="google/gemma-4-E4B-it",
        display_name="Gemma 4 E4B (Instruct)",
        size_gb=8.0,
        description="Google's efficient Gemma 4, multimodal",
        ram_required="12GB+",
        best_for="General writing, fast inference, latest Gemma",
        requires_trust_remote_code=False,
    ),

    # ── Medium (7-14B) — needs a beefy GPU or 32GB+ RAM ──
    LocalModelInfo(
        model_id="Qwen/Qwen2.5-7B-Instruct",
        display_name="Qwen 2.5 (7B Instruct) [Recommended]",
        size_gb=14.0,
        description="Excellent all-around base, 128K context",
        ram_required="16GB+",
        best_for="Long chapters, worldbuilding, all tasks",
        requires_trust_remote_code=True,
    ),
    LocalModelInfo(
        model_id="Qwen/Qwen3-8B",
        display_name="Qwen 3 (8B Instruct)",
        size_gb=16.0,
        description="Latest Qwen 3, strong all-rounder",
        ram_required="16GB+",
        best_for="High-quality voice training",
        requires_trust_remote_code=True,
    ),
    LocalModelInfo(
        model_id="google/gemma-3-12b-it",
        display_name="Gemma 3 (12B Instruct)",
        size_gb=24.0,
        description="Google's high-quality 12B base",
        ram_required="24GB+",
        best_for="Creative writing, complex tasks",
        requires_trust_remote_code=False,
    ),
    LocalModelInfo(
        model_id="Qwen/Qwen3-14B",
        display_name="Qwen 3 (14B Instruct)",
        size_gb=28.0,
        description="Larger Qwen 3 for serious fine-tunes",
        ram_required="32GB+",
        best_for="Storytelling, long chapters, worldbuilding",
        requires_trust_remote_code=True,
    ),

    # ── Large (26B+) — frontier quality, hefty RAM bill ──
    LocalModelInfo(
        model_id="google/gemma-4-26b-a4b-it",
        display_name="Gemma 4 26B-A4B (MoE)",
        size_gb=26.0,
        description="Gemma 4 MoE — 4B active params, fast for its size",
        ram_required="32GB+",
        best_for="High-quality fine-tunes with MoE efficiency",
        requires_trust_remote_code=False,
    ),
    LocalModelInfo(
        model_id="google/gemma-3-27b-it",
        display_name="Gemma 3 (27B Instruct)",
        size_gb=54.0,
        description="Google's top-tier Gemma 3",
        ram_required="64GB+",
        best_for="Advanced creative writing, multilingual",
        requires_trust_remote_code=False,
    ),
    LocalModelInfo(
        model_id="Qwen/Qwen3-30B-A3B",
        display_name="Qwen 3 (30B-A3B MoE)",
        size_gb=60.0,
        description="Qwen MoE with exceptional quality",
        ram_required="64GB+",
        best_for="Highest quality, professional writing",
        requires_trust_remote_code=True,
    ),
    LocalModelInfo(
        model_id="google/gemma-4-31b-it",
        display_name="Gemma 4 31B (Frontier)",
        size_gb=62.0,
        description="Gemma 4 31B — frontier quality, 256K context",
        ram_required="64GB+",
        best_for="Maximum quality fine-tunes (workstation only)",
        requires_trust_remote_code=False,
    ),
]


def get_training_base_models() -> List[LocalModelInfo]:
    """Full training-base catalog (no exclusion filter applied)."""
    return list(TRAINING_BASE_MODELS)


def get_included_training_base_models() -> List[LocalModelInfo]:
    """Training catalog filtered by the user's exclusion list.

    Used by the Model Builder Agent (Dataset Curation's recipes). Falls back to the full catalog when the config
    layer is unreachable — better to show too much than to silently
    empty the picker.
    """
    try:
        from src.config.creativeos_config import get_creativeos_config
        excluded = set(get_creativeos_config().excluded_base_models())
    except Exception:
        excluded = set()
    return [m for m in TRAINING_BASE_MODELS if m.model_id not in excluded]


def included_training_base_model_ids() -> List[str]:
    """Just the HF ids — handy for agents and recipe validators."""
    return [m.model_id for m in get_included_training_base_models()]


# ── Downloader thread ────────────────────────────────────────

class ModelDownloadWorker(QThread):
    """Background worker that fetches a HuggingFace model snapshot.

    Signals:
        progress(str, int) — status line + percentage (-1 = indeterminate)
        finished(bool, str) — success flag + final message
    """

    progress = pyqtSignal(str, int)
    finished = pyqtSignal(bool, str)

    def __init__(self, model_id: str,
                 trust_remote_code: bool = False,
                 hf_token: Optional[str] = None,
                 patterns: Optional[List[str]] = None):
        super().__init__()
        self.patterns = patterns          # X.7b: an embedding model's files only
        self.model_id = model_id
        self.trust_remote_code = trust_remote_code
        self.hf_token = hf_token
        self._cancelled = False

    def cancel(self) -> None:
        self._cancelled = True

    def run(self):
        try:
            self.progress.emit(
                f"Initializing download for {self.model_id}…", -1)

            try:
                from huggingface_hub import snapshot_download
            except ImportError as e:
                import sys
                self.finished.emit(
                    False,
                    f"huggingface_hub not installed in this Python env.\n"
                    f"Python: {sys.executable}\n"
                    f"Install with:\n"
                    f"  {sys.executable} -m pip install huggingface_hub\n\n"
                    f"Error: {e}")
                return

            if self._cancelled:
                self.finished.emit(False, "Download cancelled")
                return

            self.progress.emit("Downloading model files…", 25)

            if self.patterns:                    # X.7b: only what is read
                cache_dir = snapshot_download(
                    repo_id=self.model_id, allow_patterns=list(self.patterns),
                    token=self.hf_token if self.hf_token else None)
            else:
                cache_dir = snapshot_download(
                    repo_id=self.model_id,
                    allow_patterns=["*.json", "*.safetensors", "*.bin",
                                    "*.model", "*.txt", "*.py"],
                    ignore_patterns=["*.gguf", "*.ggml", "*.h5", "*.ot",
                                     "*.msgpack"],
                    token=self.hf_token if self.hf_token else None,
                )

            if self._cancelled:
                self.finished.emit(False, "Download cancelled")
                return

            self.progress.emit("Verifying model files…", 75)

            cache_path = Path(cache_dir)
            if not cache_path.exists():
                self.finished.emit(
                    False, "Download failed - cache directory not found")
                return

            has_model = any(cache_path.glob("*.safetensors")) or \
                        any(cache_path.glob("*.bin"))
            if not has_model:
                self.finished.emit(
                    False,
                    "Download incomplete - model weights not found.\n"
                    "The model may require authentication or may not be "
                    "available.")
                return

            self.progress.emit("Download complete!", 100)
            self.finished.emit(
                True,
                f"Successfully downloaded {self.model_id}\n\n"
                f"Location: {cache_dir}")
        except Exception as e:
            import traceback
            traceback.print_exc()
            self.finished.emit(False, f"Download failed: {e}")


# ── Reusable picker widget ────────────────────────────────────

class ModelPickerWidget(QGroupBox):
    """Drop-in QGroupBox: catalog list + details + download button.

    Emits ``model_selected(model_id: str)`` whenever a list row's
    radio-style selection changes — caller decides what to do (e.g.
    write the id into a settings field). Emits
    ``model_downloaded(model_id: str)`` after a successful download
    so callers can refresh other pickers (per-task model combos, etc.).

    The widget owns no settings — it only surfaces choices and runs
    downloads. Persistence is the parent's responsibility.
    """

    model_selected = pyqtSignal(str)
    model_downloaded = pyqtSignal(str)

    def __init__(self, title: str = "Download & Manage Local Models",
                 parent=None):
        super().__init__(title, parent)
        self._download_worker: Optional[ModelDownloadWorker] = None
        self._init_ui()
        self._populate_model_list()

    def _init_ui(self) -> None:
        layout = QVBoxLayout(self)

        hint = QLabel(
            "Pick a model from the catalog. Models are downloaded into "
            "your HuggingFace cache; ✓ marks ones you already have. "
            "Selecting a row only previews — click <b>Download Selected "
            "Model</b> to fetch it.")
        hint.setWordWrap(True)
        hint.setStyleSheet(f"color: {PALETTE['ink_soft']}; font-size: 11px; padding: 4px;")
        layout.addWidget(hint)

        self.model_list = QListWidget()
        self.model_list.setMinimumHeight(160)
        self.model_list.setMaximumHeight(220)
        self.model_list.currentRowChanged.connect(self._on_row_changed)
        layout.addWidget(self.model_list)

        self.details_label = QLabel("Select a model to see details…")
        self.details_label.setWordWrap(True)
        self.details_label.setStyleSheet(
            f"background: {PALETTE['surface_soft']}; border: 1px solid {PALETTE['border']}; "
            "border-radius: 4px; padding: 6px 8px; font-size: 11px;")
        layout.addWidget(self.details_label)

        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        layout.addWidget(self.progress_bar)

        self.status_label = QLabel("")
        self.status_label.setVisible(False)
        self.status_label.setStyleSheet(f"font-size: 11px; color: {PALETTE['ink_soft']};")
        layout.addWidget(self.status_label)

        btns = QHBoxLayout()
        self.download_btn = QPushButton("Download Selected Model")
        self.download_btn.setEnabled(False)
        self.download_btn.clicked.connect(self._download_selected)
        btns.addWidget(self.download_btn)
        # Update button — re-runs snapshot_download for an already-
        # downloaded model so HuggingFace's hash check fetches any
        # changed weights (newer revision, fixed tokenizer, etc.).
        # Cheap when nothing's changed, fast for incremental fixes.
        self.update_btn = QPushButton("🔄 Update Selected")
        self.update_btn.setEnabled(False)
        self.update_btn.setToolTip(
            "Re-fetch this model from HuggingFace. Files that "
            "haven't changed remotely stay cached; anything updated "
            "upstream is pulled fresh. Use after the model author "
            "ships a patched revision.")
        self.update_btn.clicked.connect(self._update_selected)
        btns.addWidget(self.update_btn)
        self.refresh_btn = QPushButton("Check Downloaded Models")
        self.refresh_btn.clicked.connect(self._refresh_downloaded)
        btns.addWidget(self.refresh_btn)
        btns.addStretch()
        layout.addLayout(btns)

        # ── Custom model row ─────────────────────────────────────
        # The built-in catalog can't ship a model that landed on HF
        # five minutes ago — let writers paste any model id and
        # download it. The entry persists so it shows up in the
        # list next session.
        custom_row = QHBoxLayout()
        custom_row.addWidget(QLabel("+ Add custom model:"))
        self.custom_id_edit = QLineEdit()
        self.custom_id_edit.setPlaceholderText(
            "HF id, e.g. google/gemma-5-26b-it or "
            "mlx-community/gemma-5-26b-it-4bit")
        self.custom_id_edit.setToolTip(
            "Any HuggingFace model id. Saved as a custom entry "
            "in the catalog so it survives across sessions.")
        self.custom_id_edit.returnPressed.connect(
            self._add_and_download_custom)
        custom_row.addWidget(self.custom_id_edit, stretch=1)
        self.custom_add_btn = QPushButton("Add && Download")
        self.custom_add_btn.setToolTip(
            "Append this id to the catalog and start downloading. "
            "Cancel the download and the entry still sticks.")
        self.custom_add_btn.clicked.connect(
            self._add_and_download_custom)
        custom_row.addWidget(self.custom_add_btn)
        self.custom_remove_btn = QPushButton("Remove custom")
        self.custom_remove_btn.setToolTip(
            "Drop the selected CUSTOM entry from the catalog. "
            "Built-in entries can't be removed this way.")
        self.custom_remove_btn.setEnabled(False)
        self.custom_remove_btn.clicked.connect(
            self._remove_selected_custom)
        custom_row.addWidget(self.custom_remove_btn)
        layout.addLayout(custom_row)

        self.downloaded_label = QLabel("")
        self.downloaded_label.setWordWrap(True)
        self.downloaded_label.setVisible(False)
        self.downloaded_label.setStyleSheet(
            "font-size: 11px; padding: 6px 8px; "
            f"background: {PALETTE['success_tint']}; border-radius: 4px; color: {word_ink('success_ink')};")
        layout.addWidget(self.downloaded_label)

    # ── catalog wiring ──

    def _downloaded_ids(self) -> set:
        """Best-effort scan of the HF cache for downloaded model ids."""
        try:
            from huggingface_hub import scan_cache_dir
            return {repo.repo_id for repo in scan_cache_dir().repos}
        except Exception:
            return set()

    def _populate_model_list(self) -> None:
        self.model_list.clear()
        downloaded = self._downloaded_ids()
        for model in get_available_models():
            is_downloaded = model.model_id in downloaded
            prefix = "✓ " if is_downloaded else ""
            item = QListWidgetItem(
                f"{prefix}{model.display_name} — {model.size_gb}GB")
            item.setData(Qt.ItemDataRole.UserRole, model)
            if is_downloaded:
                item.setForeground(QColor(word_ink('success_ink')))
                item.setToolTip(f"✓ Downloaded: {model.model_id}")
            else:
                item.setToolTip(f"Not downloaded: {model.model_id}")
            self.model_list.addItem(item)

    def _on_row_changed(self, row: int) -> None:
        if row < 0:
            self.details_label.setText("Select a model to see details…")
            self.download_btn.setEnabled(False)
            return
        item = self.model_list.item(row)
        model: LocalModelInfo = item.data(Qt.ItemDataRole.UserRole)
        details = (
            f"<b>{model.display_name}</b><br>"
            f"<b>Model ID:</b> <code>{model.model_id}</code><br>"
            f"<b>Size:</b> ~{model.size_gb}GB download<br>"
            f"<b>RAM Required:</b> {model.ram_required}<br>"
            f"<b>Best for:</b> {model.best_for}<br>"
            f"<b>Description:</b> {model.description}")
        if model.requires_trust_remote_code:
            details += "<br><i>(Requires 'trust remote code' enabled)</i>"
        self.details_label.setText(details)
        self.download_btn.setEnabled(True)
        self.update_btn.setEnabled(model.model_id in self._downloaded_ids())
        self.custom_remove_btn.setEnabled(
            any(m.model_id == model.model_id for m in load_custom_models()))
        self.model_selected.emit(model.model_id)

    # ── download flow ──

    def _hf_token(self) -> str:
        """Pull the HF token via the credential manager (gated models)."""
        try:
            from src.config.credential_manager import get_credential_manager
            return get_credential_manager().get_huggingface_token() or ""
        except Exception:
            return ""

    def _selected_model(self) -> Optional[LocalModelInfo]:
        row = self.model_list.currentRow()
        if row < 0:
            return None
        return self.model_list.item(row).data(Qt.ItemDataRole.UserRole)

    def _download_selected(self) -> None:
        model = self._selected_model()
        if model is None:
            return
        reply = QMessageBox.question(
            self, "Download Model",
            f"Download {model.display_name}?\n\n"
            f"This will download approximately {model.size_gb}GB of data. "
            f"The model will be cached in your HuggingFace cache directory.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No)
        if reply != QMessageBox.StandardButton.Yes:
            return
        self._start_download(model)

    def _update_selected(self) -> None:
        """Re-fetch a downloaded model: unchanged files stay cached, files
        changed upstream are pulled fresh."""
        model = self._selected_model()
        if model is not None:
            self._start_download(model, "Checking for updates…")

    def _add_and_download_custom(self) -> None:
        model_id = self.custom_id_edit.text().strip()
        if not model_id:
            return
        if "/" not in model_id:
            QMessageBox.warning(self, "Add custom model",
                                "Use the full HuggingFace id, e.g. owner/model-name.")
            return
        model = LocalModelInfo(model_id=model_id, display_name=model_id.split("/")[-1],
                               size_gb=0.0, description="User-added model.",
                               ram_required="Unknown", best_for="Writer-curated.")
        try:
            save_custom_model(model)
        except Exception as e:
            QMessageBox.warning(self, "Add custom model", f"Couldn't save it: {e}")
            return
        self.custom_id_edit.clear()
        self._populate_model_list()
        self.select_model_by_id(model_id)
        self._start_download(model)

    def _remove_selected_custom(self) -> None:
        model = self._selected_model()
        if model is None:
            return
        if delete_custom_model(model.model_id):
            self._populate_model_list()
        self.custom_remove_btn.setEnabled(False)

    def _start_download(self, model: LocalModelInfo, status: str = "Starting download…") -> None:

        self.progress_bar.setVisible(True)
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.status_label.setVisible(True)
        self.status_label.setText(status)
        self.download_btn.setEnabled(False)

        self._download_worker = ModelDownloadWorker(
            model.model_id,
            model.requires_trust_remote_code,
            self._hf_token() or None,
        )
        self._download_worker.progress.connect(self._on_progress)
        self._download_worker.finished.connect(
            lambda ok, msg, mid=model.model_id:
            self._on_finished(ok, msg, mid))
        self._download_worker.start()

    def _on_progress(self, status: str, pct: int) -> None:
        self.status_label.setText(status)
        if pct < 0:
            self.progress_bar.setRange(0, 0)
        else:
            self.progress_bar.setRange(0, 100)
            self.progress_bar.setValue(pct)

    def _on_finished(self, ok: bool, msg: str, model_id: str) -> None:
        self.progress_bar.setVisible(False)
        self.status_label.setVisible(False)
        self.download_btn.setEnabled(True)
        if ok:
            QMessageBox.information(self, "Download Complete", msg)
            self._populate_model_list()
            self._refresh_downloaded()
            self.model_downloaded.emit(model_id)
        else:
            QMessageBox.warning(self, "Download Failed", msg)
        self._download_worker = None

    def _refresh_downloaded(self) -> None:
        """Show a summary of cached models from the HF cache."""
        try:
            from huggingface_hub import scan_cache_dir
        except ImportError:
            self.downloaded_label.setText(
                "Install <code>huggingface_hub</code> to scan the cache.")
            self.downloaded_label.setVisible(True)
            return

        try:
            cache_info = scan_cache_dir()
        except Exception as e:
            self.downloaded_label.setText(f"Error scanning cache: {e}")
            self.downloaded_label.setVisible(True)
            return

        catalog = {m.model_id: m for m in get_available_models()}
        rows = []
        for repo in cache_info.repos:
            size_gb = repo.size_on_disk / (1024 ** 3)
            if size_gb < 0.1:
                continue
            label = catalog[repo.repo_id].display_name \
                if repo.repo_id in catalog else repo.repo_id
            rows.append(f"{label} ({size_gb:.1f}GB)")

        if rows:
            self.downloaded_label.setText(
                "<b>Downloaded models:</b><br>" + "<br>".join(rows[:12]))
        else:
            self.downloaded_label.setText("No models downloaded yet.")
        self.downloaded_label.setVisible(True)
        # Refresh checkmarks too
        self._populate_model_list()

    # ── public helpers ──

    def select_model_by_id(self, model_id: str) -> bool:
        """Highlight the row whose model id matches. Returns True on hit."""
        if not model_id:
            return False
        for i in range(self.model_list.count()):
            item = self.model_list.item(i)
            m: LocalModelInfo = item.data(Qt.ItemDataRole.UserRole)
            if m.model_id == model_id:
                self.model_list.setCurrentRow(i)
                return True
        return False


# ── Manage built-in base models ────────────────────────────────

class BaseModelManagerDialog(QDialog):
    """Toggle which built-in *training* base models are available.

    Sources from ``TRAINING_BASE_MODELS`` (not the running catalog) —
    the small, fine-tunable bases. Persists via CreativeOS
    ``excluded_base_models``, the list the Local Models Hub's 🗑 Delete…
    adds a built-in model to; the Model Builder Agent reads the same
    list, so anything hidden here won't be recommended either. Opened
    from the Hub's 👁 Hidden models… (decision 38: it was a Training
    Studio button, and it is the one way to bring a hidden model back).

    Emits ``changed()`` when the user saves so callers can refresh
    dependent pickers.
    """

    changed = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Manage Built-in Models")
        self.setMinimumSize(560, 520)

        try:
            from src.config.creativeos_config import get_creativeos_config
            self._cfg = get_creativeos_config()
            excluded = set(self._cfg.excluded_base_models())
        except Exception:
            self._cfg = None
            excluded = set()

        layout = QVBoxLayout(self)
        intro = QLabel(
            "Tick the built-in base models you want available. Unchecked "
            "models are hidden from the Local Models Hub and from the "
            "recipes' recommendations. Tick one to bring it back.")
        intro.setWordWrap(True)
        intro.setStyleSheet(f"color: {PALETTE['ink_soft']}; padding: 6px;")
        layout.addWidget(intro)

        # Scroll area so the full catalog fits on small screens.
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        body = QWidget()
        body_layout = QVBoxLayout(body)
        body_layout.setSpacing(4)

        self._checkboxes: List[QCheckBox] = []
        for model in get_training_base_models():
            cb = QCheckBox(
                f"{model.display_name}  —  {model.size_gb}GB  "
                f"({model.ram_required})")
            cb.setChecked(model.model_id not in excluded)
            cb.setToolTip(
                f"{model.model_id}\n"
                f"Best for: {model.best_for}\n"
                f"{model.description}")
            cb.setProperty("model_id", model.model_id)
            self._checkboxes.append(cb)
            body_layout.addWidget(cb)
        # A model hidden from the Hub that is not a training base (an
        # MLX or PyTorch inference model) is listed too, unticked, so
        # every hidden model can be brought back here.
        listed = {cb.property("model_id") for cb in self._checkboxes}
        others = {m.model_id: m for m in list(MLX_MODELS) + list(PYTORCH_MODELS)}
        for mid in sorted(excluded - listed):
            info = others.get(mid)
            cb = QCheckBox(info.display_name if info else mid)
            cb.setChecked(False)
            cb.setToolTip(mid)
            cb.setProperty("model_id", mid)
            self._checkboxes.append(cb)
            body_layout.addWidget(cb)
        body_layout.addStretch()
        scroll.setWidget(body)
        layout.addWidget(scroll, 1)

        # Quick-action buttons
        quick_row = QHBoxLayout()
        all_btn = QPushButton("Select all")
        all_btn.clicked.connect(self._select_all)
        quick_row.addWidget(all_btn)
        none_btn = QPushButton("Deselect all")
        none_btn.clicked.connect(self._select_none)
        quick_row.addWidget(none_btn)
        quick_row.addStretch()
        layout.addLayout(quick_row)

        bb = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save |
            QDialogButtonBox.StandardButton.Cancel)
        bb.accepted.connect(self._accept_and_save)
        bb.rejected.connect(self.reject)
        layout.addWidget(bb)

    def _select_all(self) -> None:
        for cb in self._checkboxes:
            cb.setChecked(True)

    def _select_none(self) -> None:
        for cb in self._checkboxes:
            cb.setChecked(False)

    def _accept_and_save(self) -> None:
        if not any(cb.isChecked() for cb in self._checkboxes):
            QMessageBox.warning(
                self, "Nothing selected",
                "Pick at least one built-in model — otherwise the "
                "recipes would have nothing to recommend.")
            return
        excluded = [cb.property("model_id")
                    for cb in self._checkboxes if not cb.isChecked()]
        if self._cfg is not None:
            self._cfg.set_excluded_base_models(excluded)
        self.changed.emit()
        self.accept()
