"""PC.11d: a local model is loaded offline when all of its files are here.

Fake loaders only; ``tmp_path`` stands in for the Hugging Face cache. No
model is loaded, nothing is downloaded, no network is asked.
"""

import os
import re
import sys
import types
from pathlib import Path

import pytest

from src.ai import offline_load
from src.data import model_sources

ROOT = Path(__file__).resolve().parent.parent
ID = "someone/invented-model-4bit"


@pytest.fixture
def cache(tmp_path, monkeypatch):
    hub = tmp_path / "hub"
    hub.mkdir()
    monkeypatch.setattr(model_sources, "hub_cache", lambda: hub)
    return hub


def _put(hub, model_id=ID, *, ref=True, half=False, files=("config.json",)):
    root = hub / ("models--" + model_id.replace("/", "--"))
    snap = root / "snapshots" / "abc123"
    snap.mkdir(parents=True)
    (root / "blobs").mkdir()
    (root / "blobs" / "b1").write_bytes(b"x" * 10)
    for name in files:
        (snap / name).write_text("{}")
    if half:
        (root / "blobs" / "b2.incomplete").write_bytes(b"x")
    if ref:
        (root / "refs").mkdir()
        (root / "refs" / "main").write_text("abc123\n")
    return snap


class _Kind:
    """Stands in for AutoModelForCausalLM, AutoTokenizer or a pipeline."""

    def __init__(self, fail=None):
        self.calls = []
        self.fail = list(fail or [])

    def from_pretrained(self, *args, **kwargs):
        self.calls.append((args, kwargs))
        if self.fail:
            raise self.fail.pop(0)
        return "loaded"


# ── where ────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("ref", [True, False])
def test_where_finds_a_finished_snapshot(cache, ref):
    snap = _put(cache, ref=ref)
    assert offline_load.where(ID) == snap


@pytest.mark.parametrize("case", ["missing", "half", "empty-id"])
def test_where_says_none_when_not_all_here(cache, case):
    if case == "half":
        _put(cache, half=True)
    assert offline_load.where("" if case == "empty-id" else ID) is None


def test_where_takes_a_local_folder_as_it_is(tmp_path, cache):
    folder = tmp_path / "my-model"
    folder.mkdir()
    assert offline_load.where(str(folder)) == folder


# ── transformers and diffusers ───────────────────────────────────────────

def test_on_disk_loads_with_local_files_only(cache):
    _put(cache)
    kind = _Kind()
    assert offline_load.pretrained(kind, ID, token="t", torch_dtype="bf16") == "loaded"
    assert kind.calls == [((ID,), {"local_files_only": True, "token": "t",
                                   "torch_dtype": "bf16"})]


@pytest.mark.parametrize("half", [False, True])
def test_not_all_here_loads_as_before(cache, half):
    if half:
        _put(cache, half=True)
    kind = _Kind()
    offline_load.pretrained(kind, ID, token="t")
    assert kind.calls == [((ID,), {"token": "t"})]


def test_a_file_missing_offline_is_loaded_once_more_as_before(cache):
    _put(cache)
    kind = _Kind(fail=[OSError("generation_config.json not in the cache")])
    assert offline_load.pretrained(kind, ID, token="t") == "loaded"
    assert kind.calls == [((ID,), {"local_files_only": True, "token": "t"}),
                          ((ID,), {"token": "t"})]


@pytest.mark.parametrize("error", [RuntimeError("out of memory"), ValueError("bad config")])
def test_other_failures_are_not_retried(cache, error):
    _put(cache)
    kind = _Kind(fail=[error])
    with pytest.raises(type(error)):
        offline_load.pretrained(kind, ID)
    assert len(kind.calls) == 1


def test_a_local_folder_failing_is_not_retried(tmp_path, cache):
    folder = tmp_path / "trained"
    folder.mkdir()
    kind = _Kind(fail=[OSError("no weights")])
    with pytest.raises(OSError):
        offline_load.pretrained(kind, str(folder))
    assert kind.calls == [((str(folder),), {"local_files_only": True})]


def test_the_process_environment_is_unchanged(cache, monkeypatch):
    monkeypatch.delenv("HF_HUB_OFFLINE", raising=False)
    monkeypatch.delenv("TRANSFORMERS_OFFLINE", raising=False)
    _put(cache)
    before = dict(os.environ)
    seen = []

    class Kind(_Kind):
        def from_pretrained(self, *args, **kwargs):
            seen.append(os.environ.get("HF_HUB_OFFLINE"))
            return super().from_pretrained(*args, **kwargs)

    offline_load.pretrained(Kind(), ID)
    offline_load.mlx(lambda m: seen.append(os.environ.get("HF_HUB_OFFLINE")), ID)
    assert seen == [None, None]
    assert dict(os.environ) == before


# ── MLX ──────────────────────────────────────────────────────────────────

def test_mlx_on_disk_is_given_the_folder(cache):
    snap = _put(cache)
    calls = []
    offline_load.mlx(lambda m, **kw: calls.append((m, kw)), ID, tokenizer_config={"a": 1})
    assert calls == [(str(snap), {"tokenizer_config": {"a": 1}})]


def test_mlx_not_all_here_is_given_the_id(cache):
    _put(cache, half=True)
    calls = []
    offline_load.mlx(lambda m: calls.append(m), ID)
    assert calls == [ID]


def test_mlx_a_file_missing_is_loaded_once_more_with_the_id(cache):
    snap = _put(cache)
    calls = []

    def load(m):
        calls.append(m)
        if len(calls) == 1:
            raise FileNotFoundError("No safetensors found")
        return "model", "tok"

    assert offline_load.mlx(load, ID) == ("model", "tok")
    assert calls == [str(snap), ID]


def test_the_shared_mlx_loader_goes_through_it(cache, monkeypatch):
    """mlx_utils._load_with_fallback: the one MLX load path of the app."""
    from src.ai import mlx_utils as mu
    snap = _put(cache)
    calls = []
    lm = types.ModuleType("mlx_lm")
    lm.load = lambda m, **kw: calls.append(m) or ("model", "tok")
    monkeypatch.setitem(sys.modules, "mlx_lm", lm)
    monkeypatch.setattr(mu, "guard_torchvision_if_mismatched", lambda: None)
    monkeypatch.setattr(mu, "ensure_torchvision_usable", lambda: None)
    monkeypatch.setattr(mu, "load_quietly", lambda *a: None)
    monkeypatch.setattr(mu, "mistral_tokenizer_fix", lambda m: {})
    assert mu._load_with_fallback(ID) == ("model", "tok")
    assert mu._load_with_fallback("someone/not-downloaded") == ("model", "tok")
    assert calls == [str(snap), "someone/not-downloaded"]


# ── every loader in the app goes through it ──────────────────────────────

_LOADERS = ["src/ai/llm_client.py", "src/ai/model_cache.py", "src/ai/rephrasing_agent.py",
            "src/ai/image_generation_agent.py", "src/video_studio/backends/flux_schnell.py",
            "src/video_studio/backends/sdxl.py", "src/video_studio/backends/flux2.py"]


@pytest.mark.parametrize("path", _LOADERS)
def test_no_loader_calls_from_pretrained_directly(path):
    """A model by id is never loaded around offline_load (PeftModel takes a
    local adapter folder, and comments may name the call)."""
    code = [line for line in (ROOT / path).read_text(encoding="utf-8").splitlines()
            if not line.strip().startswith("#")]
    direct = [line for line in code
              if re.search(r"(=|return)\s*[\w.]+\.from_pretrained\(", line)
              and "PeftModel" not in line]
    assert direct == []
    assert "offline_load" in "\n".join(code)


def test_the_mlx_loads_go_through_it():
    text = (ROOT / "src/ai/mlx_utils.py").read_text(encoding="utf-8")
    assert not re.search(r"return (mlx_load|vlm_load)\(", text)
    assert text.count("offline_load.mlx(") == 3
