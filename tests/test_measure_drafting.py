"""A.25 (4 Dec): the drafting measurement runs with a stand-in model."""

import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _script():
    spec = importlib.util.spec_from_file_location("measure_drafting",
                                                  ROOT / "scripts" / "measure_drafting.py")
    mod = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(ROOT / "scripts"))
    spec.loader.exec_module(mod)
    return mod


def test_the_script_runs_with_fake(monkeypatch, tmp_path):
    mod = _script()
    monkeypatch.setattr(mod.mt, "_scratch_home", lambda: None)
    sys.path.insert(0, str(ROOT / "tests"))
    import drafting_project as dp
    llm = mod.Counting(mod.Fake(dp.other_writer()))
    out = mod.run(llm, "mid", "fake")
    assert out["payoff"]["flat_questioned"] and out["payoff"]["already_paid_questioned"]
    assert out["must_missing_wrote"] is False
    assert out["prose_before_write_it"] == 0
    assert out["clashes"]["caught"] == 3
    assert out["thin_warns"] is True
    assert out["draft"]["beats"] == out["draft"]["of"] > 0
    assert out["state_break_caught"] is True
