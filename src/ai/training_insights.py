"""Training insights — dataset readiness and a leak-free validation split.

Pure Python (no Qt, no torch) so it can be unit-tested. Dataset
Curation uses it (decision 38; model training moved to a tool of its
own, and the run assessment, the training report and the
anti-overfitting recommendation went with it):

  * :func:`analyze_dataset` measures the size and quality of an
    exported JSONL against the task(s) it is for: "you have N
    effective examples, the task needs ~M".
  * :func:`grouped_split_indices` builds a validation split that cannot
    leak duplicated rows (``src.data.dataset_split`` uses it on export).

Sample-size targets are rules of thumb for LoRA fine-tunes of
instruction-tuned 1-8B bases, not guarantees: a few hundred curated
examples teach a format or style (cf. LIMA: ~1k examples), while
skills that must generalise to new inputs (copyediting, critique)
need low thousands. Quality matters more than raw count, so counts
are discounted for duplicates, defects and low ratings.
"""

from __future__ import annotations

import hashlib
import json
import math
import random
import re
from dataclasses import asdict, dataclass, field
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple


# ── Task catalogue ─────────────────────────────────────────


@dataclass(frozen=True)
class TaskSpec:
    key: str
    label: str
    # Database source types whose rows can teach this task.
    source_types: Tuple[str, ...]
    # Effective (unique, quality-weighted) examples needed.
    minimum: int        # below this the model mostly memorises
    recommended: int    # reliable results for most users
    strong: int         # diminishing returns beyond this
    description: str


# Rows from these sources are rewrites of a passage; copyediting rows
# are the subset whose rewrite is a light touch.
_REWRITE_SOURCES = ("rephrase", "agent", "chat_writing")

TASKS: Dict[str, TaskSpec] = {
    "rephrase": TaskSpec(
        "rephrase", "Rephrasing", _REWRITE_SOURCES,
        minimum=150, recommended=600, strong=2000,
        description="Rewrite passages in a target voice or tone."),
    "worldbuilding": TaskSpec(
        "worldbuilding", "Worldbuilding", ("worldbuilding",),
        minimum=100, recommended=500, strong=1500,
        description="Generate setting elements consistent with your world."),
    "copyedit": TaskSpec(
        "copyedit", "Copyediting", _REWRITE_SOURCES,
        minimum=300, recommended=1200, strong=4000,
        description=("Light-touch corrections that keep wording. Learned from "
                     "rewrite pairs whose output stays close to the input.")),
    "critique": TaskSpec(
        "critique", "Critiquing", ("critique",),
        minimum=150, recommended=600, strong=2000,
        description="Structured feedback on a passage or chapter."),
}

TASK_ORDER = ("rephrase", "worldbuilding", "copyedit", "critique")

# Rating → how much one example is worth relative to an excellent one.
_RATING_WEIGHT = {"excellent": 1.0, "good": 0.9, "neutral": 0.7}
_UNRATED_WEIGHT = 0.8

# A rewrite counts as a copyedit when its words mostly survive.
COPYEDIT_MIN_SIMILARITY = 0.75
# Similarity is O(n²); beyond this many candidates we sample.
_SIMILARITY_SAMPLE_CAP = 4000

_MIN_OUTPUT_CHARS = 20


def tasks_label(tasks: Sequence[str]) -> str:
    return " + ".join(TASKS[t].label for t in tasks if t in TASKS) or "—"


# ── Row helpers ────────────────────────────────────────────


def _row_texts(rec: Dict[str, Any]) -> Tuple[str, str, str]:
    """(instruction, input, output) for Alpaca or chat-format rows."""
    if "messages" in rec:
        msgs = rec.get("messages") or []
        user = "\n".join(m.get("content", "") for m in msgs
                         if m.get("role") == "user")
        out = "\n".join(m.get("content", "") for m in msgs
                        if m.get("role") == "assistant")
        return "", user, out
    return (rec.get("instruction", "") or "", rec.get("input", "") or "",
            rec.get("output", "") or "")


def row_content_key(rec: Dict[str, Any]) -> str:
    """Stable hash of a row's content; copies share a key."""
    instr, inp, out = _row_texts(rec)
    norm = "\x1f".join(" ".join(s.split()).lower() for s in (instr, inp, out))
    return hashlib.sha1(norm.encode("utf-8")).hexdigest()


def _passage_of(input_text: str) -> str:
    """The passage being rewritten (exporter puts it after 'Passage:')."""
    marker = "Passage:\n"
    idx = input_text.rfind(marker)
    return input_text[idx + len(marker):] if idx >= 0 else input_text


_WORD = re.compile(r"\w+|[^\w\s]")


def edit_similarity(source: str, output: str, max_words: int = 200) -> float:
    """Word-level similarity in [0, 1] between a passage and its rewrite."""
    a = _WORD.findall(source.lower())[:max_words]
    b = _WORD.findall(output.lower())[:max_words]
    if not a or not b:
        return 0.0
    return SequenceMatcher(None, a, b, autojunk=False).ratio()


def _length_ratio_ok(source: str, output: str) -> bool:
    ls, lo = len(source), len(output)
    return ls > 0 and 0.7 <= lo / ls <= 1.4


# ── Dataset analysis ───────────────────────────────────────


@dataclass
class TaskCoverage:
    task: str
    rows: int = 0                 # unique on-task rows
    effective: float = 0.0        # rows × quality
    minimum: int = 0
    recommended: int = 0
    strong: int = 0
    status: str = "insufficient"  # insufficient | workable | good | strong
    estimated: bool = False       # count extrapolated from a sample

    @property
    def label(self) -> str:
        return TASKS[self.task].label if self.task in TASKS else self.task

    @property
    def shortfall(self) -> int:
        return max(0, int(math.ceil(self.recommended - self.effective)))


@dataclass
class DatasetReport:
    tasks: List[str] = field(default_factory=list)
    n_rows: int = 0
    n_unique: int = 0
    n_empty: int = 0              # no output
    n_identity: int = 0           # output == passage (nothing to learn)
    n_too_short: int = 0
    n_truncated: int = 0          # longer than max_length tokens
    n_off_task: int = 0           # unique rows not serving any chosen task
    rating_counts: Dict[str, int] = field(default_factory=dict)
    by_source: Dict[str, int] = field(default_factory=dict)
    median_output_chars: int = 0
    max_length_tokens: int = 512
    quality_score: float = 0.0    # 0..1
    quality_notes: List[str] = field(default_factory=list)
    coverage: List[TaskCoverage] = field(default_factory=list)
    total_recommended: int = 0
    readiness: str = "insufficient"
    eval_fraction: float = 0.15

    @property
    def duplicate_rate(self) -> float:
        return 1 - self.n_unique / self.n_rows if self.n_rows else 0.0

    @property
    def effective_total(self) -> float:
        return sum(c.effective for c in self.coverage)

    @property
    def eval_rows(self) -> int:
        """Validation rows a grouped split would hold out."""
        return int(round(self.n_unique * self.eval_fraction))

    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        d["duplicate_rate"] = self.duplicate_rate
        d["eval_rows"] = self.eval_rows
        return d


_STATUS_ORDER = ("insufficient", "workable", "good", "strong")


def _status_for(effective: float, spec: TaskSpec) -> str:
    if effective >= spec.strong:
        return "strong"
    if effective >= spec.recommended:
        return "good"
    if effective >= spec.minimum:
        return "workable"
    return "insufficient"


def _classify_task(source_type: str, is_light_edit: Optional[bool],
                   tasks: Sequence[str]) -> Optional[str]:
    """The single chosen task a row counts toward, or None (off-task).

    Light-edit rewrites go to copyediting when it's chosen; other
    rewrites go to rephrasing. Each row counts once so combined
    targets aren't met by double counting.
    """
    if (source_type in _REWRITE_SOURCES and "copyedit" in tasks
            and is_light_edit):
        return "copyedit"
    for t in tasks:
        if t == "copyedit":
            continue
        if source_type in TASKS[t].source_types:
            return t
    return None


def analyze_dataset(jsonl_path: Path, tasks: Sequence[str], *,
                    max_length_tokens: int = 512,
                    chars_per_token: float = 4.0,
                    eval_fraction: float = 0.15,
                    seed: int = 42) -> DatasetReport:
    """Measure size and quality of an exported dataset for ``tasks``."""
    tasks = [t for t in TASK_ORDER if t in set(tasks)] or ["rephrase"]
    report = DatasetReport(tasks=list(tasks),
                           max_length_tokens=max_length_tokens,
                           eval_fraction=eval_fraction)
    seen: set = set()
    output_lens: List[int] = []
    rating_weight_sum = 0.0
    # Unique rows per task (rewrite rows are resolved after sampling).
    task_rows: Dict[str, int] = {t: 0 for t in tasks}
    rewrite_rows: List[Tuple[str, str]] = []  # (passage, output) to score
    max_chars = max_length_tokens * chars_per_token

    path = Path(jsonl_path)
    if not path.exists():
        return _finalize(report, task_rows, 0, 0, 0, output_lens, 0.0)

    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                continue
            report.n_rows += 1
            key = row_content_key(rec)
            if key in seen:
                continue          # copies add no information
            seen.add(key)
            report.n_unique += 1

            meta = rec.get("metadata") or {}
            st = (meta.get("source_type") or "unknown").lower()
            report.by_source[st] = report.by_source.get(st, 0) + 1
            rating = (meta.get("rating") or "").lower()
            report.rating_counts[rating or "unrated"] = (
                report.rating_counts.get(rating or "unrated", 0) + 1)
            rating_weight_sum += _RATING_WEIGHT.get(rating, _UNRATED_WEIGHT)

            instr, inp, out = _row_texts(rec)
            passage = _passage_of(inp)
            output_lens.append(len(out))
            if not out.strip():
                report.n_empty += 1
                continue
            if passage.strip() and " ".join(passage.split()) == " ".join(out.split()):
                report.n_identity += 1
                continue
            if len(out.strip()) < _MIN_OUTPUT_CHARS:
                report.n_too_short += 1
            if len(instr) + len(inp) + len(out) > max_chars:
                report.n_truncated += 1

            if (st in _REWRITE_SOURCES and "copyedit" in tasks
                    and passage.strip()):
                rewrite_rows.append((passage, out))
                continue
            t = _classify_task(st, None, tasks)
            if t is None:
                report.n_off_task += 1
            else:
                task_rows[t] += 1

    # Score rewrite rows for edit distance (sampled when large).
    n_light, n_heavy, estimated = _split_rewrites(rewrite_rows, seed)
    if n_light:
        task_rows["copyedit"] = task_rows.get("copyedit", 0) + n_light
    if n_heavy:
        if "rephrase" in tasks:
            task_rows["rephrase"] += n_heavy
        else:
            report.n_off_task += n_heavy
    avg_rating = (rating_weight_sum / report.n_unique) if report.n_unique else 0.0
    return _finalize(report, task_rows, n_light, n_heavy, estimated,
                     output_lens, avg_rating)


def _split_rewrites(rows: List[Tuple[str, str]], seed: int) -> Tuple[int, int, bool]:
    if not rows:
        return 0, 0, False
    candidates = rows
    estimated = len(rows) > _SIMILARITY_SAMPLE_CAP
    if estimated:
        candidates = random.Random(seed).sample(rows, _SIMILARITY_SAMPLE_CAP)
    light = sum(1 for src, out in candidates
                if _length_ratio_ok(src, out)
                and edit_similarity(src, out) >= COPYEDIT_MIN_SIMILARITY)
    if estimated:
        light = int(round(light / len(candidates) * len(rows)))
    return light, len(rows) - light, estimated


def _finalize(report: DatasetReport, task_rows: Dict[str, int],
              n_light: int, n_heavy: int, estimated: bool,
              output_lens: List[int], avg_rating: float) -> DatasetReport:
    if output_lens:
        output_lens.sort()
        report.median_output_chars = output_lens[len(output_lens) // 2]

    u = report.n_unique
    notes = report.quality_notes
    if u:
        unusable = report.n_empty + report.n_identity
        defect_rate = (unusable + 0.5 * report.n_too_short
                       + 0.5 * report.n_truncated) / u
        quality = max(0.0, min(1.0, avg_rating * (1.0 - defect_rate)))
        report.quality_score = round(quality, 3)
        if report.duplicate_rate > 0.05:
            notes.append(
                f"{report.duplicate_rate:.0%} of rows are copies (oversampling "
                f"or duplicates); only {u:,} unique examples carry information.")
        if unusable:
            notes.append(f"{unusable:,} rows have an empty output or an output "
                         f"identical to the input — nothing to learn from them.")
        if report.n_too_short:
            notes.append(f"{report.n_too_short:,} outputs are under "
                         f"{_MIN_OUTPUT_CHARS} characters.")
        if report.n_truncated / u > 0.05:
            notes.append(
                f"{report.n_truncated / u:.0%} of rows exceed the "
                f"{report.max_length_tokens}-token context and will be cut off "
                f"mid-answer during training.")
        if avg_rating < 0.8:
            notes.append("Most rows are neutral or unrated — rate your best "
                         "outputs 👍/⭐ to raise quality.")
        if report.n_off_task / u > 0.25:
            notes.append(
                f"{report.n_off_task / u:.0%} of rows don't match the chosen "
                f"task(s) and dilute training. Untick unrelated sources on Step 1.")

    for t in report.tasks:
        spec = TASKS[t]
        rows = task_rows.get(t, 0)
        eff = rows * report.quality_score
        report.coverage.append(TaskCoverage(
            task=t, rows=rows, effective=round(eff, 1),
            minimum=spec.minimum, recommended=spec.recommended,
            strong=spec.strong, status=_status_for(eff, spec),
            estimated=estimated and t in ("copyedit", "rephrase")))

    report.total_recommended = sum(c.recommended for c in report.coverage)
    worst = min((_STATUS_ORDER.index(c.status) for c in report.coverage),
                default=0)
    report.readiness = _STATUS_ORDER[worst]
    if len(report.coverage) > 1:
        shares = [c.effective for c in report.coverage]
        if min(shares) > 0 and max(shares) / min(shares) > 5:
            notes.append(
                "Tasks are badly imbalanced — the smallest task will be "
                "under-learned. Add data for it or train it separately.")
    return report


# ── Leakage-free validation split ──────────────────────────


def grouped_split_indices(keys: Sequence[str], eval_fraction: float, *,
                          seed: int = 42, min_eval: int = 1
                          ) -> Tuple[List[int], List[int]]:
    """Split row indices so identical rows never straddle train/eval.

    Rows sharing a content key (e.g. oversampled copies) are grouped;
    whole groups go to one side. The eval side keeps one copy per
    group so validation loss isn't skewed by repetition. Returns
    ``(train_idx, eval_idx)``; eval is empty when too few groups.
    """
    groups: Dict[str, List[int]] = {}
    for i, k in enumerate(keys):
        groups.setdefault(k, []).append(i)
    order = list(groups)
    n_eval_groups = int(round(len(order) * eval_fraction))
    if n_eval_groups < min_eval or len(order) - n_eval_groups < 1:
        return list(range(len(keys))), []
    random.Random(seed).shuffle(order)
    eval_keys = set(order[:n_eval_groups])
    train_idx: List[int] = []
    eval_idx: List[int] = []
    for k in groups:
        if k in eval_keys:
            eval_idx.append(groups[k][0])
        else:
            train_idx.extend(groups[k])
    return sorted(train_idx), sorted(eval_idx)
