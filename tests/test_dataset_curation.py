"""Decision 38 (12 Dec): model training moved to its own tool. What stayed
is Dataset Curation: gathering, curating, splitting and exporting training
and validation sets, the Corpus Library, and new places a set can come
from (a file or folder here, a rows file at a URL, DVC, git, a cloud
bucket, and Hugging Face from the Add Custom Corpus dialog).

No network, no model, no real ``dvc`` / ``git`` / ``aws``: every fetch
goes through a stand-in runner.
"""

import json
import os
import subprocess
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def app():
    from PyQt6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    from src.ui.styles import get_modern_style
    before = app.styleSheet()
    app.setStyleSheet(get_modern_style())
    yield app
    app.setStyleSheet(before)


@pytest.fixture
def db(tmp_path, monkeypatch):
    import src.ui.dataset_curation_window as dc
    path = tmp_path / "rephrase_history.db"
    monkeypatch.setattr(dc, "DEFAULT_DB_PATH", path)
    return path


# ── 1. The old name still opens it ─────────────────────────────────────

def test_the_old_module_is_the_new_one():
    import src.ui.dataset_curation_window as dc
    import src.ui.training_tool_window as tt
    assert tt is dc
    assert tt.TrainingToolWindow is dc.DatasetCurationWindow
    from src.ui.training_tool_window import (  # noqa: F401  every old import
        _AddCorpusDialog, _AddLocalCorpusDialog, _ChoiceTileDialog, _CorpusBrowserDialog,
        _CorpusLibraryDialog, _CorpusQualityDialog, _FixDataPickerDialog)


def test_patching_the_old_name_patches_the_window(db, monkeypatch, tmp_path):
    import src.ui.dataset_curation_window as dc
    import src.ui.training_tool_window as tt
    other = tmp_path / "other.db"
    monkeypatch.setattr(tt, "DEFAULT_DB_PATH", other)
    assert dc.DEFAULT_DB_PATH == other


def test_the_launcher_keeps_the_tool_id_and_shows_the_new_name():
    from src.config.creativeos_config import default_tools
    tile = next(t for t in default_tools() if t.id == "training")
    assert tile.name == "Dataset Curation"
    assert "dvc" in tile.keywords and "train" in tile.keywords   # old searches still find it
    src = (ROOT / "main.py").read_text()
    start = src.index('elif tool_id == "training":')
    branch = src[start:src.index("elif tool_id", start + 10)]
    assert "DatasetCurationWindow()" in branch


def test_the_window_is_one_page_with_the_curation_and_the_hub_shortcut(app, db, monkeypatch):
    from src.ui.dataset_curation_window import DatasetCurationWindow
    w = DatasetCurationWindow()
    assert w.windowTitle() == "Dataset Curation"
    assert w.stack.count() == 1
    assert w.val_hold_cb.isChecked() and w.val_split_spin.value() == 15
    for gone in ("start_btn", "_start_training", "_run_test", "_go_next"):
        assert not hasattr(w, gone)
    opened = []

    class Hub:
        def show(self):
            opened.append(self)

        def isVisible(self):
            return bool(opened)

        def raise_(self):
            opened.append("raised")

        def activateWindow(self):
            pass

    import src.ui.model_hub_window as hub
    monkeypatch.setattr(hub, "ModelHubWindow", Hub)
    w.manage_trained_btn.click()
    w.manage_trained_btn.click()                    # a second click raises it
    assert len(opened) == 2 and opened[1] == "raised"
    w.deleteLater()


# ── 2. The validation set ───────────────────────────────────────────────

def _rows(n):
    return [{"instruction": "Rewrite.", "input": f"line {i}", "output": f"out {i}"}
            for i in range(n)]


def test_split_file_writes_the_validation_set_beside_the_training_set(tmp_path):
    from src.data import dataset_split
    path = tmp_path / "set.jsonl"
    rows = _rows(40) + [_rows(1)[0]] * 5             # copies of one row
    path.write_text("".join(json.dumps(r) + "\n" for r in rows))
    n_train, n_val, val = dataset_split.split_file(path, 0.2)
    assert val == tmp_path / "set.val.jsonl"
    train = [json.loads(x) for x in path.read_text().splitlines()]
    held = [json.loads(x) for x in val.read_text().splitlines()]
    assert (len(train), len(held)) == (n_train, n_val) and n_val >= 1
    keys = lambda rs: {dataset_split.row_key(r) for r in rs}   # noqa: E731
    assert not keys(train) & keys(held)              # copies never straddle
    again = tmp_path / "again.jsonl"
    again.write_text("".join(json.dumps(r) + "\n" for r in rows))
    assert dataset_split.split_file(again, 0.2)[:2] == (n_train, n_val)   # same split each time


def test_preference_pairs_for_one_prompt_stay_together(tmp_path):
    from src.data import dataset_split
    rows = [{"prompt": f"p{i % 10}", "chosen": f"c{i}", "rejected": f"r{i}"} for i in range(40)]
    train, val = dataset_split.split_rows(rows, 0.3)
    assert {r["prompt"] for r in train}.isdisjoint({r["prompt"] for r in val})
    assert dataset_split.val_path(Path("a.dpo.jsonl")).name == "a.dpo.val.jsonl"


def test_too_few_rows_leave_the_file_alone(tmp_path):
    from src.data import dataset_split
    path = tmp_path / "one.jsonl"
    path.write_text(json.dumps(_rows(1)[0]) + "\n")
    before = path.read_bytes()
    assert dataset_split.split_file(path, 0.15)[1] == 0
    assert path.read_bytes() == before and not dataset_split.val_path(path).exists()


def test_a_broken_line_writes_nothing(tmp_path):
    from src.data import dataset_split
    path = tmp_path / "bad.jsonl"
    path.write_text(json.dumps(_rows(1)[0]) + "\nnot json\n")
    before = path.read_bytes()
    with pytest.raises(ValueError):
        dataset_split.split_file(path, 0.15)
    assert path.read_bytes() == before


def test_export_writes_both_sets_and_a_recent_preset(app, db, tmp_path, monkeypatch):
    from src.data.rephrase_database import RephraseDatabase
    rdb = RephraseDatabase(db)
    for i in range(30):
        rdb.log_corpus_pair(prompt=f"The lamp guttered {i} times in the hall.",
                            completion=f"Then the dark came on, slow as ink, number {i}.",
                            title="Invented")
    from PyQt6.QtWidgets import QFileDialog, QMessageBox
    from src.config import training_presets
    from src.ui.dataset_curation_window import DatasetCurationWindow
    out = tmp_path / "voice.jsonl"
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *a, **k: (str(out), ""))
    told = []
    monkeypatch.setattr(QMessageBox, "information", lambda *a, **k: told.append(a[2]))
    monkeypatch.setattr(QMessageBox, "warning", lambda *a, **k: told.append(a[2]))
    recent = []
    monkeypatch.setattr(training_presets, "add_recent", lambda p: recent.append(p))
    w = DatasetCurationWindow()
    w.format_combo.setCurrentIndex(w.format_combo.findData("instruction"))
    w._export_dataset()
    assert out.exists() and (tmp_path / "voice.val.jsonl").exists(), told
    n_train = len(out.read_text().splitlines())
    n_val = len((tmp_path / "voice.val.jsonl").read_text().splitlines())
    assert n_train + n_val == 30 and n_val >= 3
    assert "Validation set" in told[-1]
    assert recent and recent[0].is_recent
    w.val_hold_cb.setChecked(False)                  # off: one file, as before
    out.unlink()
    (tmp_path / "voice.val.jsonl").unlink()
    w._export_dataset()
    assert len(out.read_text().splitlines()) == 30
    assert not (tmp_path / "voice.val.jsonl").exists()
    w.deleteLater()


def test_a_preset_keeps_its_training_settings_through_curation(app, db):
    from src.config.training_presets import TrainingPreset
    from src.ui.dataset_curation_window import DatasetCurationWindow
    old = TrainingPreset(name="gothic", base_model="Qwen/Qwen2.5-7B-Instruct", epochs=5,
                         learning_rate=1e-4, lora_r=16, use_qlora=True, neftune=True,
                         preference_method="dpo", continue_from="/models/v1",
                         eval_fraction=0.2, export_min_rating="excellent",
                         extras={"from_a_later_version": 1})
    w = DatasetCurationWindow()
    w._apply_preset(old)
    got = w._capture_current_preset(name="again")
    for name in ("base_model", "epochs", "learning_rate", "lora_r", "use_qlora", "neftune",
                 "preference_method", "continue_from", "extras"):
        assert getattr(got, name) == getattr(old, name), name
    assert got.eval_fraction == pytest.approx(0.2)    # the validation share is shown here
    assert got.export_min_rating == "excellent"
    w.deleteLater()


# ── 3. Where a set can come from ────────────────────────────────────────

def test_locations_are_read_as_written():
    from src.data import dataset_sources as ds
    assert ds.split_repo_location("https://github.com/o/r::data/train.jsonl#v2") == (
        "https://github.com/o/r", "data/train.jsonl", "v2")
    assert ds.split_repo_location("git@github.com:o/r.git::d") == ("git@github.com:o/r.git", "d", "")
    assert ds.hf_dataset_id("owner/name") == ("owner/name", "", "")
    assert ds.hf_dataset_id("https://huggingface.co/datasets/owner/name/viewer") == (
        "owner/name", "", "")
    assert ds.hf_dataset_id("hf://datasets/o/n:labeled_final@validation") == (
        "o/n", "labeled_final", "validation")
    assert ds.check_location("hf_dataset", "just-a-name")
    assert not ds.check_location("cloud", "s3://b/k.jsonl")
    assert ds.check_location("cloud", "https://b/k")
    assert ds.check_location("dataset_file", "/no/such/place")
    assert not ds.check_location("dvc", "https://x/r::p")


@pytest.mark.parametrize("row, pair, text", [
    ({"prompt": "a", "completion": "b"}, ("a", "b"), ""),
    ({"instruction": "Do", "input": "x", "output": "y"}, ("Do\n\nx", "y"), ""),
    ({"Question": "q", "Answer": "a"}, ("q", "a"), ""),
    ({"prompt": "p", "chosen": "c", "rejected": "r"}, ("p", "c"), ""),
    ({"messages": [{"role": "system", "content": "s"}, {"role": "user", "content": "u"},
                   {"role": "assistant", "content": "a"}]}, ("u", "a"), ""),
    ({"conversations": [{"from": "human", "value": "h"}, {"from": "gpt", "value": "g"}]},
     ("h", "g"), ""),
    ({"text": "Only text."}, None, "Only text."),
    ({"id": 3}, None, ""),
])
def test_the_common_row_shapes(row, pair, text):
    from src.data.dataset_sources import row_pair
    assert row_pair(row) == (pair, text)


def test_a_folder_of_files_is_read_whole(tmp_path):
    from src.data import dataset_sources as ds
    (tmp_path / "a.jsonl").write_text('{"prompt": "p1", "completion": "c1"}\nbroken\n'
                                      '{"text": "loose text"}\n')
    (tmp_path / "b.csv").write_text("question,answer\nq1,a1\nq2,a2\n")
    (tmp_path / "c.tsv").write_text("input\toutput\ni1\to1\n")
    (tmp_path / "d.json").write_text(json.dumps({"data": [{"prompt": "p2", "response": "r2"}]}))
    (tmp_path / "e.txt").write_text("A story.")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".git" / "x.jsonl").write_text('{"prompt": "no", "completion": "no"}\n')
    got = ds.read(tmp_path)
    assert sorted(got.pairs) == [("i1", "o1"), ("p1", "c1"), ("p2", "r2"), ("q1", "a1"),
                                 ("q2", "a2")]
    assert sorted(t for _, t in got.texts) == ["A story.", "loose text"]


def test_parquet_is_read_when_pyarrow_is_there(tmp_path):
    pa = pytest.importorskip("pyarrow")
    import pyarrow.parquet as pq
    from src.data import dataset_sources as ds
    pq.write_table(pa.table({"prompt": ["p"], "completion": ["c"]}), tmp_path / "s.parquet")
    assert ds.read(tmp_path / "s.parquet").pairs == [("p", "c")]


class _Runner:
    """Stands in for subprocess.run: records each command and makes the
    file the real tool would have made."""

    def __init__(self, fail=()):
        self.calls = []
        self.fail = set(fail)

    def __call__(self, cmd, **kw):
        self.calls.append(cmd)
        if cmd[0] in self.fail or (cmd[:2] == ["git", "clone"] and "--branch" in cmd
                                   and "branch" in self.fail):
            return subprocess.CompletedProcess(cmd, 1, "", "fatal: no such ref")
        if cmd[:2] == ["dvc", "get"]:
            out = Path(cmd[cmd.index("-o") + 1])
            out.write_text('{"prompt": "dvc p", "completion": "dvc c"}\n')
        elif cmd[:2] == ["git", "clone"]:
            clone = Path(cmd[-1])
            (clone / "data").mkdir(parents=True)
            (clone / "data" / "train.jsonl").write_text('{"prompt": "g", "completion": "h"}\n')
            (clone / ".git").mkdir()
        elif cmd[:3] == ["aws", "s3", "cp"]:
            Path(cmd[4]).write_text('{"prompt": "s3", "completion": "x"}\n')
        return subprocess.CompletedProcess(cmd, 0, "", "")


def test_dvc_fetches_with_dvc_get_and_reuses_the_copy(tmp_path):
    from src.data import dataset_sources as ds
    run = _Runner()
    got = ds.fetch("dvc", "https://x/repo::data/train.jsonl#v3", tmp_path, runner=run)
    assert run.calls[0][:4] == ["dvc", "get", "https://x/repo", "data/train.jsonl"]
    assert run.calls[0][-2:] == ["--rev", "v3"]
    assert ds.read(got).pairs == [("dvc p", "dvc c")]
    assert ds.fetch("dvc", "https://x/repo::data/train.jsonl#v3", tmp_path, runner=run) == got
    assert len(run.calls) == 1                       # fetched once


def test_git_clones_shallow_then_whole_for_a_commit(tmp_path):
    from src.data import dataset_sources as ds
    run = _Runner(fail={"branch"})
    got = ds.fetch("git", "https://x/repo::data#abc123", tmp_path, runner=run)
    assert run.calls[0][:4] == ["git", "clone", "--depth", "1"]
    assert run.calls[1] == ["git", "clone", "https://x/repo", str(tmp_path / "repo")]
    assert run.calls[2][-2:] == ["checkout", "abc123"]
    assert ds.read(got).pairs == [("g", "h")]
    assert not (got / ".git").exists()


def test_a_missing_tool_is_a_plain_message(tmp_path):
    from src.data import dataset_sources as ds

    def missing(cmd, **kw):
        raise FileNotFoundError(cmd[0])
    with pytest.raises(ds.SourceError, match="not installed"):
        ds.fetch("git", "https://x/repo::d", tmp_path, runner=missing)
    with pytest.raises(ds.SourceError, match="failed"):
        ds.fetch("dvc", "https://x/r::p", tmp_path / "b", runner=_Runner(fail={"dvc"}),
                 force=True)


def test_s3_without_fsspec_uses_the_aws_command(tmp_path, monkeypatch):
    from src.data import dataset_sources as ds
    monkeypatch.setattr(ds, "_fsspec_get", lambda url, out: False)
    run = _Runner()
    got = ds.fetch("cloud", "s3://bucket/sets/train.jsonl", tmp_path, runner=run)
    assert run.calls[0][:4] == ["aws", "s3", "cp", "s3://bucket/sets/train.jsonl"]
    assert ds.read(got).pairs == [("s3", "x")]
    with pytest.raises(ds.SourceError, match="adlfs"):
        ds.fetch("cloud", "az://c/p.jsonl", tmp_path / "az", runner=run)


def test_a_rows_file_at_a_url(tmp_path):
    from src.data import dataset_sources as ds

    def download(url, dest, on_progress=None):
        dest.write_text('{"prompt": "u", "completion": "v"}\n')
        return 10
    got = ds.fetch("dataset_url", "https://h/sets/train.jsonl?dl=1", tmp_path, download=download)
    assert got.name == "train.jsonl" and ds.read(got).pairs == [("u", "v")]


def test_the_library_ingests_a_local_set_as_one_collection(tmp_path, monkeypatch):
    from src.data import corpus_downloader
    from src.data.corpus_catalog import CorpusEntry
    from src.data.rephrase_database import RephraseDatabase
    monkeypatch.setattr(corpus_downloader, "CORPUS_DIR", tmp_path / "downloads")
    sets = tmp_path / "sets"
    sets.mkdir()
    (sets / "train.jsonl").write_text("".join(
        json.dumps({"instruction": f"Rewrite {i}.", "output": f"Rewritten {i}."}) + "\n"
        for i in range(12)))
    para = ("The house stood at the end of the lane, and nobody had lived in it for "
            "years. Its windows were dark. The garden had run to seed and the gate hung "
            "from one hinge, creaking whenever the wind came off the moor.")
    (sets / "story.txt").write_text(para + "\n\n" + para)
    db = RephraseDatabase(tmp_path / "r.db")
    entry = CorpusEntry(id="my-set", name="My set", description="", url=str(sets),
                        license="user-attested", format="dataset_file")
    res = corpus_downloader.ingest(entry, db=db)
    assert res.passages_logged == res.passages_found == 14
    assert not (tmp_path / "downloads" / "my-set").exists()   # read where it is
    import sqlite3
    with sqlite3.connect(tmp_path / "r.db") as con:
        notes = [n for (n,) in con.execute("SELECT notes FROM rephrases")]
    assert len(notes) == 14 and all("corpus_id=my-set" in n for n in notes)
    plot = CorpusEntry(id="plots", name="Plots", description="", url=str(sets / "train.jsonl"),
                       license="user-attested", format="dataset_file", purpose="plot")
    corpus_downloader.ingest(plot, db=db)
    assert db.counts_by_source().get("plot") == 12


def test_the_license_gate_still_comes_first(tmp_path):
    from src.data import corpus_downloader
    from src.data.corpus_catalog import CorpusEntry
    entry = CorpusEntry(id="x", name="x", description="", url="s3://b/k", license="unknown",
                        format="cloud")
    with pytest.raises(corpus_downloader.CorpusLicenseError):
        corpus_downloader.ingest(entry, db=object())


# ── 4. The registry keeps what it saved ─────────────────────────────────

def test_a_custom_entry_comes_back_whole_and_an_old_file_still_reads(tmp_path, monkeypatch):
    from src.data import corpus_registry
    from src.data.corpus_catalog import CorpusEntry
    monkeypatch.setattr(corpus_registry, "REGISTRY_PATH", tmp_path / "corpus_registry.json")
    old = [{"id": "old", "name": "Old", "description": "d", "url": "https://x/a.txt",
            "license": "user-attested", "format": "txt", "author": "", "tags": ["a"],
            "size_hint_kb": "12", "source_page": ""}]
    corpus_registry.REGISTRY_PATH.write_text(json.dumps(old))
    (got,) = corpus_registry._load_user_entries()
    assert (got.id, got.size_hint_kb, got.tags, got.purpose) == ("old", 12, ["a"], "voice")
    hf = CorpusEntry(id="hf", name="HF", description="", url="o/n", license="user-attested",
                     format="hf_dataset", hf_config="cfg", hf_split="validation",
                     hf_text_field="body", purpose="plot", medium="short")
    assert corpus_registry.add_user_entry(hf)
    back = {e.id: e for e in corpus_registry._load_user_entries()}["hf"]
    assert back == hf
    assert corpus_registry._load_user_entries()[0].id == "old"


# ── 5. The Add Custom Corpus dialog ─────────────────────────────────────

def test_the_add_dialog_offers_every_source(app, monkeypatch):
    from PyQt6.QtWidgets import QMessageBox
    from src.ui.dataset_curation_window import _AddCorpusDialog
    dlg = _AddCorpusDialog()
    kinds = [dlg.format_combo.itemData(i) for i in range(dlg.format_combo.count())]
    assert kinds[:5] == ["txt", "markdown", "gutenberg", "epub", "llm"]     # as before
    assert {"hf_dataset", "dataset_file", "dataset_url", "dvc", "git", "cloud"} <= set(kinds)
    dlg.format_combo.setCurrentIndex(kinds.index("dataset_file"))
    assert dlg.browse_btn.isVisibleTo(dlg) and dlg._loc_label.text() == "Path:"
    dlg.format_combo.setCurrentIndex(kinds.index("txt"))
    assert not dlg.browse_btn.isVisibleTo(dlg) and dlg._loc_label.text() == "URL:"

    warned = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *a, **k: warned.append(a[2]))
    dlg.id_edit.setText("paws")
    dlg.attest_cb.setChecked(True)
    dlg.format_combo.setCurrentIndex(kinds.index("hf_dataset"))
    dlg.url_edit.setText("not a dataset")
    dlg._on_ok()
    assert warned and dlg.get_entry() is None
    dlg.url_edit.setText("https://huggingface.co/datasets/google/paws:labeled_final@test")
    dlg._on_ok()
    e = dlg.get_entry()
    assert (e.format, e.url, e.hf_config, e.hf_split) == (
        "hf_dataset", "google/paws", "labeled_final", "test")
    dlg.deleteLater()


# ── 6. Hidden built-in models come back from the Hub ────────────────────

def test_the_hub_opens_the_hidden_models_list(app, monkeypatch, tmp_path):
    from src.ui import model_picker_widget as mpw

    class Cfg:
        hidden = [mpw.MLX_MODELS[0].model_id, mpw.TRAINING_BASE_MODELS[0].model_id]

        def excluded_base_models(self):
            return list(self.hidden)

        def set_excluded_base_models(self, ids):
            Cfg.hidden = list(ids)

    import src.config.creativeos_config as cc
    monkeypatch.setattr(cc, "get_creativeos_config", lambda: Cfg())
    dlg = mpw.BaseModelManagerDialog()
    ticks = {cb.property("model_id"): cb for cb in dlg._checkboxes}
    assert mpw.MLX_MODELS[0].model_id in ticks                 # an inference model hidden in the Hub
    assert not ticks[mpw.MLX_MODELS[0].model_id].isChecked()
    ticks[mpw.MLX_MODELS[0].model_id].setChecked(True)
    dlg._accept_and_save()
    assert Cfg.hidden == [mpw.TRAINING_BASE_MODELS[0].model_id]
    src = (ROOT / "src/ui/model_hub_window.py").read_text()
    assert "self.hidden_btn = QPushButton(\"👁 Hidden models…\")" in src
    assert "BaseModelManagerDialog(self)" in src


# ── 7. What went, went everywhere ───────────────────────────────────────

def test_the_dead_code_is_gone_and_nothing_names_it():
    for rel in ("src/cloud", "src/ai/mlx_conversion.py", "src/ai/model_drift.py",
                "src/ai/drift_eval.py", "src/ai/preference_optim.py", "src/ai/sft_format.py",
                "src/ui/model_drift_dialog.py"):
        assert not (ROOT / rel).exists(), rel
    gone = ("src.cloud", "mlx_conversion", "model_drift", "drift_eval", "preference_optim",
            "sft_format", "_TrainingWorker", "TrainingReportDialog", "assess_training",
            "recommend_regularization", "recommend_lora_params", "list_loaded_local_clients")
    for folder in ("src", "scripts"):
        for f in (ROOT / folder).rglob("*.py"):
            text = f.read_text(encoding="utf-8")
            for name in gone:
                assert name not in text, (f, name)
    text = (ROOT / "main.py").read_text()
    assert not any(name in text for name in gone)
