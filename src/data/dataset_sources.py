"""Where a training or validation set can come from (decision 38).

Dataset Curation's Corpus Library always took a text file at a URL, a
Hugging Face dataset, and a folder or zip on disk. This module adds the
other common places a dataset lives, each as a corpus ``format`` the
library stores like any other custom entry:

    dataset_file   a file on this computer: rows (JSONL, JSON, CSV, TSV,
                   Parquet) or plain text, or a folder of them
    dataset_url    a rows file at an http(s) URL
    dvc            a file or folder tracked by DVC in a git repository
    git            a file or folder in a git repository
    cloud          an object or prefix in S3 (s3://), Google Cloud
                   Storage (gs://) or Azure (az://, abfs://)

A repository source is written ``<repo>::<path>``, with an optional
``#<revision>`` (a branch, tag or commit) at the end, for example
``https://github.com/org/data::stories/train.jsonl#v2``.

Nothing here runs on its own: a fetch starts only when the writer ticks
a row and presses ⬇ Download checked, after the license gate in
``corpus_downloader.ingest``. The command-line tools (``dvc``, ``git``,
``aws``, ``gsutil``) are used only when present; a missing one is a
plain message saying what to install, never a crash.
"""

from __future__ import annotations

import csv
import io
import json
import re
import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Iterable, List, Optional, Tuple

FORMATS = ("dataset_file", "dataset_url", "dvc", "git", "cloud")

ROW_SUFFIXES = {".jsonl", ".ndjson", ".json", ".csv", ".tsv", ".parquet"}
TEXT_SUFFIXES = {".txt", ".md", ".markdown", ".text", ".rtf", ".tex"}
CLOUD_SCHEMES = ("s3://", "gs://", "gcs://", "az://", "abfs://", "abfss://")

# The kinds the Add Custom Corpus dialog offers, beside its text formats:
# (label, format, placeholder for the location box).
SOURCE_CHOICES: List[Tuple[str, str, str]] = [
    ("Hugging Face dataset", "hf_dataset",
     "owner/name  (or its huggingface.co link; add :config or @split)"),
    ("File or folder on this computer", "dataset_file",
     "/path/to/train.jsonl, .csv, .parquet, .txt, or a folder"),
    ("Rows file at a URL (JSONL, CSV, Parquet)", "dataset_url",
     "https://…/train.jsonl"),
    ("DVC repository", "dvc",
     "https://github.com/org/repo::data/train.jsonl  (optional #rev)"),
    ("Git repository", "git",
     "https://github.com/org/repo::data/train.jsonl  (optional #rev)"),
    ("Cloud bucket (S3, GCS, Azure)", "cloud",
     "s3://bucket/path/train.jsonl  or  gs://…  or  az://…"),
]


class SourceError(RuntimeError):
    """A source could not be fetched or read; the message says why."""


# ── Locations ──────────────────────────────────────────────────────────

def split_repo_location(location: str) -> Tuple[str, str, str]:
    """``repo::path#rev`` → ``(repo, path, rev)``. Path and rev may be
    empty (the whole repository, its default branch)."""
    text = (location or "").strip()
    rev = ""
    if "#" in text:
        text, rev = text.rsplit("#", 1)
    repo, _, path = text.partition("::")
    return repo.strip(), path.strip().strip("/"), rev.strip()


def hf_dataset_id(text: str) -> Tuple[str, str, str]:
    """A Hugging Face dataset as typed → ``(id, config, split)``.

    Takes ``owner/name``, ``hf://datasets/owner/name`` or a
    ``huggingface.co/datasets/owner/name/…`` link, each with an optional
    ``:config`` and ``@split`` (``owner/name:labeled_final@train``)."""
    t = (text or "").strip()
    split = ""
    if "@" in t:
        t, split = t.rsplit("@", 1)
    m = re.match(r"^(?:https?://(?:www\.)?huggingface\.co/datasets/|hf://datasets/)"
                 r"([^/\s]+/[^/\s:]+)", t)
    if m:
        rest = t[m.end():]
        t = m.group(1) + (rest if rest.startswith(":") else "")
    config = ""
    if ":" in t:
        t, config = t.split(":", 1)
    return t.strip().strip("/"), config.strip(), split.strip()


def check_location(fmt: str, location: str) -> str:
    """'' when ``location`` suits ``fmt``, else what is wrong (shown to
    the writer before the entry is saved)."""
    loc = (location or "").strip()
    if not loc:
        return "Give a location."
    if fmt == "hf_dataset":
        ident, _, _ = hf_dataset_id(loc)
        return "" if re.match(r"^[\w.\-]+/[\w.\-]+$", ident) else (
            "A Hugging Face dataset is written owner/name.")
    if fmt == "dataset_file":
        return "" if Path(loc).expanduser().exists() else "No file or folder is there."
    if fmt == "dataset_url":
        return "" if loc.startswith(("http://", "https://")) else (
            "A URL starts with http:// or https://.")
    if fmt in ("dvc", "git"):
        repo, _, _ = split_repo_location(loc)
        return "" if repo else "Give the repository, then :: and the path."
    if fmt == "cloud":
        return "" if loc.startswith(CLOUD_SCHEMES) else (
            "A bucket location starts with s3://, gs:// or az://.")
    return ""


# ── Fetching ───────────────────────────────────────────────────────────

Runner = Callable[..., subprocess.CompletedProcess]


def _run(cmd: List[str], runner: Runner, what: str) -> None:
    try:
        done = runner(cmd, capture_output=True, text=True, timeout=1800)
    except FileNotFoundError:
        raise SourceError(f"{what}: the '{cmd[0]}' command is not installed.")
    except subprocess.TimeoutExpired:
        raise SourceError(f"{what}: '{cmd[0]}' took more than 30 minutes.")
    if done.returncode != 0:
        tail = (done.stderr or done.stdout or "").strip().splitlines()[-3:]
        raise SourceError(f"{what} failed: " + (" ".join(tail) or f"exit {done.returncode}"))


def _fresh(dest: Path) -> None:
    if dest.is_dir():
        shutil.rmtree(dest)
    elif dest.exists():
        dest.unlink()
    dest.parent.mkdir(parents=True, exist_ok=True)


def fetch(fmt: str, location: str, dest: Path, *, force: bool = False,
          runner: Runner = subprocess.run,
          download: Optional[Callable[..., int]] = None,
          log: Callable[[str], None] = lambda *_: None,
          on_progress=None) -> Path:
    """Bring the source to this computer; return the local file or folder.

    ``dest`` is this entry's own folder under the corpus downloads. A
    source already fetched is reused unless ``force``. ``dataset_file``
    is read where it is and never copied."""
    loc = (location or "").strip()
    if fmt == "dataset_file":
        path = Path(loc).expanduser()
        if not path.exists():
            raise SourceError(
                f"Nothing is at {path} any more. It may have been moved; "
                "remove the entry and add it again.")
        return path

    target = dest / "data"
    if target.exists() and not force:
        log(f"Using the copy fetched before: {target}")
        return _only_child(target)
    _fresh(target)

    if fmt == "dataset_url":
        name = Path(loc.split("?", 1)[0]).name or "data.jsonl"
        target.mkdir(parents=True)
        if download is None:
            from src.data.corpus_downloader import _download as download
        log(f"Downloading {loc}…")
        download(loc, target / name, on_progress=on_progress)
        return target / name

    if fmt == "dvc":
        repo, path, rev = split_repo_location(loc)
        name = Path(path).name or "data"
        target.mkdir(parents=True)
        cmd = ["dvc", "get", repo, path or ".", "-o", str(target / name)]
        if rev:
            cmd += ["--rev", rev]
        log(f"Fetching with DVC: {repo} {path} {rev}".rstrip())
        if shutil.which("dvc") or runner is not subprocess.run:
            _run(cmd, runner, "DVC")
        else:
            _dvc_api(repo, path, rev, target / name)
        return target / name

    if fmt == "git":
        repo, path, rev = split_repo_location(loc)
        clone = dest / "repo"
        _fresh(clone)
        log(f"Cloning {repo}{' at ' + rev if rev else ''}…")
        cmd = ["git", "clone", "--depth", "1"]
        if rev:
            cmd += ["--branch", rev]
        try:
            _run(cmd + [repo, str(clone)], runner, "git clone")
        except SourceError:
            if not rev:
                raise
            # A commit is not a branch: clone whole, then check it out.
            _fresh(clone)
            _run(["git", "clone", repo, str(clone)], runner, "git clone")
            _run(["git", "-C", str(clone), "checkout", rev], runner, "git checkout")
        found = clone / path if path else clone
        if not found.exists():
            raise SourceError(f"The repository has no {path}.")
        if found.is_dir():
            shutil.copytree(found, target, ignore=shutil.ignore_patterns(".git"))
            return target
        target.mkdir(parents=True)
        shutil.copy2(found, target / found.name)
        return target / found.name

    if fmt == "cloud":
        name = Path(loc.rstrip("/")).name or "data"
        target.mkdir(parents=True)
        out = target / name
        log(f"Fetching {loc}…")
        if _fsspec_get(loc, out):
            return _only_child(target)
        if loc.startswith("s3://"):
            cmd = ["aws", "s3", "cp", loc, str(out)]
            if loc.endswith("/"):
                cmd.append("--recursive")
            _run(cmd, runner, "aws s3 cp")
        elif loc.startswith(("gs://", "gcs://")):
            _run(["gsutil", "-m", "cp", "-r", loc.replace("gcs://", "gs://", 1), str(out)],
                 runner, "gsutil cp")
        else:
            raise SourceError(
                "Reading an Azure bucket needs the 'adlfs' package "
                "(pip install fsspec adlfs).")
        return _only_child(target)

    raise SourceError(f"Unknown source kind '{fmt}'.")


def _only_child(folder: Path) -> Path:
    """The folder's one file or folder, else the folder."""
    if folder.is_dir():
        kids = [p for p in folder.iterdir() if not p.name.startswith(".")]
        if len(kids) == 1:
            return kids[0]
    return folder


def _dvc_api(repo: str, path: str, rev: str, out: Path) -> None:
    try:
        import dvc.api  # type: ignore
    except ImportError:
        raise SourceError(
            "Fetching from DVC needs DVC: pip install dvc "
            "(and dvc-s3, dvc-gs … for the repository's remote).")
    try:
        with dvc.api.open(path, repo=repo, rev=rev or None, mode="rb") as src, \
                open(out, "wb") as dst:
            shutil.copyfileobj(src, dst)
    except Exception as e:      # DVC raises many kinds; the message is what matters
        raise SourceError(f"DVC failed: {e}")


def _fsspec_get(url: str, out: Path) -> bool:
    """Copy with fsspec when it and the bucket's driver are installed."""
    try:
        import fsspec  # type: ignore
    except ImportError:
        return False
    try:
        fs, path = fsspec.core.url_to_fs(url)
        fs.get(path, str(out), recursive=fs.isdir(path))
        return True
    except ImportError:
        return False            # the driver (s3fs, gcsfs, adlfs) is missing
    except Exception as e:
        raise SourceError(f"Fetching {url} failed: {e}")


# ── Reading ────────────────────────────────────────────────────────────

@dataclass
class Read:
    """What a file or folder held: rows that are already pairs, and
    plain texts still to be cut into pairs."""
    pairs: List[Tuple[str, str]] = field(default_factory=list)
    texts: List[Tuple[str, str]] = field(default_factory=list)     # (label, text)
    skipped: List[str] = field(default_factory=list)


def _chat_pair(messages) -> Optional[Tuple[str, str]]:
    if not isinstance(messages, list):
        return None
    user = next((m for m in messages if isinstance(m, dict)
                 and m.get("role", m.get("from")) in ("user", "human")), None)
    reply = next((m for m in messages if isinstance(m, dict)
                  and m.get("role", m.get("from")) in ("assistant", "gpt")), None)
    if not user or not reply:
        return None
    a = user.get("content", user.get("value", ""))
    b = reply.get("content", reply.get("value", ""))
    return (str(a), str(b)) if a and b else None


def row_pair(row: dict) -> Tuple[Optional[Tuple[str, str]], str]:
    """One row → ``((prompt, completion), '')``, or ``(None, text)`` for
    a row that is only text, or ``(None, '')`` for a row with neither.

    Knows the common shapes: prompt/completion, instruction/input/output
    (Alpaca), question/answer, prompt/chosen (DPO: the chosen reply),
    messages or conversations (chat, ShareGPT), and text."""
    if not isinstance(row, dict):
        return None, ""
    low = {str(k).lower(): v for k, v in row.items()}
    for key in ("messages", "conversations"):
        if key in low:
            pair = _chat_pair(low[key])
            if pair:
                return pair, ""
    if low.get("instruction") and low.get("output"):
        prompt = str(low["instruction"])
        if low.get("input"):
            prompt += "\n\n" + str(low["input"])
        return (prompt, str(low["output"])), ""
    for a, b in (("prompt", "completion"), ("prompt", "response"),
                 ("prompt", "chosen"), ("question", "answer"),
                 ("input", "output"), ("source", "target")):
        if low.get(a) and low.get(b):
            return (str(low[a]), str(low[b])), ""
    for key in ("text", "content", "story", "passage"):
        if isinstance(low.get(key), str) and low[key].strip():
            return None, low[key]
    return None, ""


def _rows_in(path: Path) -> Iterable[dict]:
    suffix = path.suffix.lower()
    if suffix in (".jsonl", ".ndjson"):
        with open(path, encoding="utf-8", errors="replace") as f:
            for line in f:
                line = line.strip()
                if line:
                    try:
                        yield json.loads(line)
                    except ValueError:
                        continue
    elif suffix == ".json":
        data = json.loads(path.read_text(encoding="utf-8", errors="replace"))
        if isinstance(data, dict):
            data = next((v for v in data.values() if isinstance(v, list)), [data])
        yield from (r for r in data if isinstance(r, dict))
    elif suffix in (".csv", ".tsv"):
        text = path.read_text(encoding="utf-8", errors="replace")
        yield from csv.DictReader(io.StringIO(text),
                                  delimiter="\t" if suffix == ".tsv" else ",")
    elif suffix == ".parquet":
        try:
            import pyarrow.parquet as pq  # type: ignore
        except ImportError:
            raise SourceError("Reading Parquet needs pyarrow: pip install pyarrow")
        yield from pq.read_table(path).to_pylist()


def read(path: Path, *, max_rows: int = 0) -> Read:
    """Every pair and text in a file, or in a folder's files (hidden
    files and ``.git`` skipped). ``max_rows`` caps the pairs (0: none)."""
    out = Read()
    files = ([path] if path.is_file() else
             sorted(p for p in path.rglob("*") if p.is_file()
                    and not any(part.startswith(".") for part in p.relative_to(path).parts)))
    for f in files:
        suffix = f.suffix.lower()
        if suffix in ROW_SUFFIXES:
            try:
                for row in _rows_in(f):
                    pair, text = row_pair(row)
                    if pair:
                        out.pairs.append(pair)
                    elif text:
                        out.texts.append((f.stem, text))
                    if max_rows and len(out.pairs) >= max_rows:
                        return out
            except (OSError, ValueError, csv.Error) as e:
                out.skipped.append(f"{f.name}: {e}")
        elif suffix in TEXT_SUFFIXES:
            try:
                out.texts.append((f.stem, f.read_text(encoding="utf-8", errors="replace")))
            except OSError as e:
                out.skipped.append(f"{f.name}: {e}")
        elif path.is_file():
            out.skipped.append(f"{f.name}: not a rows or text file")
    return out


def text_pairs(text: str) -> List[Tuple[str, str]]:
    """A plain text cut into (opener, rest) pairs the way a local folder
    is (paragraphs of 100 to 2,500 characters, lists and headings left)."""
    from src.data.corpus_adapters import _split_paragraph_for_training
    pairs = []
    for para in (p.strip() for p in re.split(r"\n\s*\n+", text or "")):
        if len(para) < 100 or len(para) > 2500 or para.lstrip()[:1] in "#-*•":
            continue
        opener, rest = _split_paragraph_for_training(para)
        if opener and rest:
            pairs.append((opener, rest))
    return pairs
