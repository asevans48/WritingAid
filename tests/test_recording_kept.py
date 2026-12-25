"""LF.17: in the Video Studio, a recording edited over itself is there until the
edited one, whole, takes its name (rule 15). An invented tone, in ``tmp_path``; the
edit itself (ffmpeg's) is stood in for."""

from __future__ import annotations

import errno
import os
import wave
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtWidgets import QApplication  # noqa: E402

from src.ui.video_studio import audio_editor_dialog as dialog  # noqa: E402
from src.video_studio.audio_edit import AudioEditResult  # noqa: E402


def _wav(path, value, frames=800):
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(8000)
        w.writeframes(bytes([value, 0]) * frames)
    return Path(path).read_bytes()


@pytest.fixture
def edited(tmp_path, monkeypatch):
    """The editor open on a recording; pressing Apply makes ``frames`` of a new one."""
    app = QApplication.instance()
    take = tmp_path / "take.wav"
    old = _wav(take, 1)
    frames, applied = [800], []

    def edit(_src, dest, **_k):
        _wav(dest, 2, frames[0])
        return AudioEditResult(success=True, output_path=dest, duration_seconds=frames[0] / 8000)
    monkeypatch.setattr(dialog, "edit_audio", edit)
    monkeypatch.setattr(dialog, "ffmpeg_available", lambda: True)
    dlg = dialog.AudioEditorDialog(take, lambda p, s: applied.append((Path(p), s)))
    dlg._gain_spin.setValue(3.0)
    yield dlg, take, old, frames, applied
    dlg.close()
    dlg.deleteLater()
    app.processEvents()


def test_the_edited_recording_takes_the_old_ones_name(edited):
    dlg, take, old, _frames, applied = edited
    dlg._on_apply()
    assert take.read_bytes() != old and applied == [(take, 0.1)]
    assert [f.name for f in take.parent.glob("*.wav")] == ["take.wav"]


def test_a_refused_rename_leaves_the_old_recording(edited, monkeypatch):
    dlg, take, old, _frames, applied = edited

    def refuse(*_a, **_k):
        raise PermissionError(errno.EACCES, "Permission denied")
    for owner, name in ((os, "rename"), (os, "replace"), (Path, "rename"), (Path, "replace")):
        monkeypatch.setattr(owner, name, refuse)
    dlg._on_apply()
    assert take.read_bytes() == old                   # and the edit is beside it, and in use
    new = applied[0][0]
    assert new != take and new.exists()
    assert "Permission denied" in dlg._status_label.text() and "kept as take.wav" in dlg._status_label.text()


def test_an_edit_with_no_sound_in_it_replaces_nothing(edited):
    dlg, take, old, frames, applied = edited
    frames[0] = 0
    dlg._on_apply()
    assert take.read_bytes() == old and not applied
    assert "as it was" in dlg._status_label.text()
