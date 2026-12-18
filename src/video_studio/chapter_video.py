"""A chapter's video in the Studio (piece F.10). No Qt.

The writer adds a video file to a chapter (the manuscript tree's
right-click, **▶ Add a video…**) or to the project (the Studio's empty
canvas, right-click). It becomes an ordinary Studio card (``Scene``) with
the video as its clip, and is refined there with the Studio's editors.

**What is stored where** (F.0 §4):

* The card, its clip and its edits: ``project.video_studio`` (existing
  fields only; the card's ``chapter_id`` ties it to its chapter, as every
  Studio card is tied).
* The file: **copied**, never moved, into
  ``<project>_video_studio/scenes/<card id>/upload_NNN_<date>.<ext>``, the
  Studio's own rule for uploads (``_upload_clip_for_scene``, F.0 §9
  question 3). A name already there is never written over (the number
  goes up). Nothing large goes in the project file.
* Which cards are a chapter's video: ``<project>.kind.json``, key
  ``"chapter_videos"`` (chapter id → card ids), and ``"project_videos"``
  (card ids of the project's own videos); S.1: ``"manuscript_videos"``
  (``"main"`` or a novella's id → card ids: a series' or season's trailer,
  added from the manuscript's row). Only those cards mark the tree,
  so a project with Studio cards from before shows no new marks. The card's
  own ``chapter_id`` decides which chapter it shows under (so a card the
  writer re-points in the scene editor follows, and a card deleted in the
  Studio simply stops showing); the file's keys are put right the next
  time it is written, and after a chapter move (``follow_cards``).

**A missing file** is looked for in the project's own ``_video_studio``
folder (a project folder that was moved) before it is reported on the card
("⚠ file missing"); the card and the chapter are kept either way.

**Rendering** (``render_deck``) is the chapter-deck editor's MP4 export:
the Studio's ``stitch_with_transitions`` for the pictures and transitions,
``mix_voiceover_segments`` and ``mux_audio`` for the voice-over. It renders
to a hidden file beside the output and puts it in place only when every
step worked, so a failed render never harms a file already there. The
three steps can be replaced (tests fake them; no ffmpeg runs in a test).
"""

from __future__ import annotations

import os
import shutil
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

CHAPTER_KEY = "chapter_videos"
PROJECT_KEY = "project_videos"
MANUSCRIPT_KEY = "manuscript_videos"     # S.1: {"main" | novella id: [card ids]}
VIDEO_EXTS = (".mp4", ".mov", ".m4v", ".webm", ".mkv", ".avi")
BIG = 1024 ** 3                    # over 1 GB: the size and free space are shown first (F.0 §9.3)
MISSING_NOTE = "⚠ file missing"


class VideoError(RuntimeError):
    """A video that could not be added. Nothing was changed."""


# ── Where ──────────────────────────────────────────────────────────────

def studio_root(project: Any) -> Optional[Path]:
    """The project's Studio folder (``<project>_video_studio`` beside the
    project file, as ``VideoStudioWidget._studio_root_dir``), or None for a
    project not yet saved."""
    pp = getattr(project, "project_path", "") or ""
    if not pp:
        return None
    p = Path(pp)
    if p.is_dir():
        return p
    return p.parent / f"{p.stem}_video_studio"


def card_dir(root: Path, card_id: str) -> Path:
    return Path(root) / "scenes" / card_id


# ── The record in kind.json ────────────────────────────────────────────

def _stored(project: Any) -> Tuple[Dict[str, List[str]], List[str]]:
    from src.data import runtime
    data = runtime.load(project) if project is not None else {}
    chapters = data.get(CHAPTER_KEY)
    chapters = {str(k): [str(i) for i in v if isinstance(i, str)]
                for k, v in chapters.items() if isinstance(v, list)} \
        if isinstance(chapters, dict) else {}
    own = data.get(PROJECT_KEY)
    own = [str(i) for i in own if isinstance(i, str)] if isinstance(own, list) else []
    return chapters, own


def _studio(project: Any):
    return getattr(project, "video_studio", None) if project is not None else None


def _studios(project: Any) -> List[Any]:
    """Every Studio of the project (B.2: a card may be in a subproject's
    own Studio while another subproject is open)."""
    if project is None:
        return []
    try:
        from src.models import subproject_studios
        return [st for _scope, st in subproject_studios.every(project)]
    except Exception:                            # not a WriterProject: the one it has
        st = _studio(project)
        return [st] if st is not None else []


def _scene(studios: List[Any], card_id: str) -> Any:
    """The card ``card_id`` in any of ``studios``, or None."""
    for st in studios:
        s = st.get_scene(card_id)
        if s is not None:
            return s
    return None


def _home(project: Any, chapter: Any = None, scope: Optional[str] = None,
          manuscript: bool = False) -> Any:
    """The Studio a new video card goes into (B.2): a part's goes where the
    part's cards are; a manuscript's into its subproject's; the project's
    own into the open one, as before (the writer added it there). None
    where the open one is not there yet."""
    if chapter is None and not manuscript:
        return _studio(project)
    try:
        from src.models import subproject_studios as sps
        if chapter is not None:
            st = sps.studio_for_part(project, getattr(chapter, "id", None))
        else:
            st = sps.of(project, scope)
        return st if st is not None else sps.ensure_shared(project)
    except Exception:                            # not a WriterProject
        return _studio(project)


def _tidy(project: Any, chapters: Dict[str, List[str]], own: List[str]):
    """The record put right: each card under its card's chapter now, cards
    no Studio has left out (B.2: every Studio is looked in, so a note is
    dropped only when no Studio has the card). Without a Studio, kept as
    it is."""
    studios = _studios(project)
    if not studios:
        return chapters, own
    out: Dict[str, List[str]] = {}
    own_out: List[str] = []
    for cid, ids in chapters.items():
        for i in ids:
            s = _scene(studios, i)
            if s is None:
                continue
            key = s.chapter_id or ""
            target = out.setdefault(key, []) if key else own_out
            if i not in target:
                target.append(i)
    for i in own:
        s = _scene(studios, i)
        if s is None:
            continue
        if s.chapter_id:
            lst = out.setdefault(s.chapter_id, [])
            if i not in lst:
                lst.append(i)
        elif i not in own_out:
            own_out.append(i)
    return out, own_out


def _write(project: Any, chapters: Dict[str, List[str]], own: List[str]) -> bool:
    from src.data import runtime

    def change(data):
        if chapters:
            data[CHAPTER_KEY] = chapters
        else:
            data.pop(CHAPTER_KEY, None)
        if own:
            data[PROJECT_KEY] = own
        else:
            data.pop(PROJECT_KEY, None)
    return runtime._update(project, change)     # never written for a newer app's file


def record(project: Any, card_id: str, chapter_id: Optional[str]) -> bool:
    """Note ``card_id`` as ``chapter_id``'s video (None or "": the
    project's own). True when it is in the file."""
    chapters, own = _stored(project)
    chapters, own = _tidy(project, chapters, own)
    if chapter_id:
        lst = chapters.setdefault(chapter_id, [])
        if card_id not in lst:
            lst.append(card_id)
    elif card_id not in own:
        own.append(card_id)
    _write(project, chapters, own)
    c2, o2 = _stored(project)
    return card_id in (c2.get(chapter_id, []) if chapter_id else o2)


def _ms_key(scope: Optional[str]) -> str:
    return "main" if not scope else str(scope)


def _stored_manuscripts(project: Any) -> Dict[str, List[str]]:
    from src.data import runtime
    data = runtime.load(project) if project is not None else {}
    by = data.get(MANUSCRIPT_KEY)
    return {str(k): [str(i) for i in v if isinstance(i, str)]
            for k, v in by.items() if isinstance(v, list)} if isinstance(by, dict) else {}


def record_manuscript(project: Any, card_id: str, scope: Optional[str]) -> bool:
    """Note ``card_id`` as a manuscript's own video (``scope`` None: the
    main manuscript). Entries for cards the Studio no longer has are tidied
    away; a key in a newer app's shape (not an object) is never written
    over. True when it is in the file."""
    from src.data import runtime
    key = _ms_key(scope)
    studios = _studios(project)

    def change(data):
        by = data.get(MANUSCRIPT_KEY)
        if by is not None and not isinstance(by, dict):
            return                               # not ours to overwrite
        by = dict(by or {})
        if studios:
            by = {k: [i for i in v if isinstance(i, str) and _scene(studios, i) is not None]
                  for k, v in by.items() if isinstance(v, list)}
        lst = by.setdefault(key, [])
        if card_id not in lst:
            lst.append(card_id)
        data[MANUSCRIPT_KEY] = {k: v for k, v in by.items() if v}
    runtime._update(project, change)
    return card_id in _stored_manuscripts(project).get(key, [])


def manuscript_cards(project: Any, scope: Optional[str]) -> List[Any]:
    """A manuscript's own video cards in the Studio (a deleted card is not
    among them), in the order they were added."""
    studios = _studios(project)
    if not studios:
        return []
    ids = _stored_manuscripts(project).get(_ms_key(scope), [])
    return [s for s in (_scene(studios, i) for i in ids) if s is not None]


def listed(project: Any) -> List[str]:
    """Every card id the file names as a video."""
    chapters, own = _stored(project)
    out: List[str] = []
    for ids in chapters.values():
        out.extend(i for i in ids if i not in out)
    out.extend(i for i in own if i not in out)
    for ids in _stored_manuscripts(project).values():      # S.1
        out.extend(i for i in ids if i not in out)
    return out


def is_video_card(project: Any, card_id: str) -> bool:
    return card_id in listed(project)


def cards(project: Any, chapter_id: str) -> List[Any]:
    """The chapter's video cards in the Studio, in the order they were
    added (a deleted card is not among them)."""
    studios = _studios(project)
    if not studios or not chapter_id:
        return []
    out = []
    for i in listed(project):
        s = _scene(studios, i)
        if s is not None and (s.chapter_id or "") == chapter_id and s not in out:
            out.append(s)
    return out


def own_cards(project: Any) -> List[Any]:
    """The project's own video cards (no chapter)."""
    studios = _studios(project)
    if not studios:
        return []
    _chapters, own = _stored(project)
    return [s for s in (_scene(studios, i) for i in own) if s is not None and not s.chapter_id]


def marks(project: Any) -> Dict[str, int]:
    """Chapter id → how many video cards it has (for the tree's ▶). Empty
    for a project with no chapter videos, so nothing is drawn."""
    studios = _studios(project)
    if not studios:
        return {}
    ids = listed(project)
    if not ids:
        return {}
    out: Dict[str, int] = {}
    for i in ids:
        s = _scene(studios, i)
        if s is not None and s.chapter_id:
            out[s.chapter_id] = out.get(s.chapter_id, 0) + 1
    return out


def follow_cards(project: Any) -> Optional[bool]:
    """After a chapter move gave a chapter a new id (``chapter_move``),
    put each listed card under its card's chapter now. None when nothing
    needed changing; else whether the file was saved."""
    stored = _stored(project)
    if not stored[0] and not stored[1]:
        return None
    tidy = _tidy(project, *stored)
    if tidy == stored:
        return None
    return _write(project, *tidy)


# ── Files ──────────────────────────────────────────────────────────────

def find_file(path_str: str, root: Optional[Path], card_id: str) -> Optional[Path]:
    """The clip's file: where it was saved, else under the same name in the
    project's own Studio folder for this card (a moved project), else None."""
    if not path_str:
        return None
    p = Path(path_str)
    if p.exists():
        return p
    if root is not None:
        alt = card_dir(root, card_id) / p.name
        if alt.exists():
            return alt
    return None


def missing(scene: Any, root: Optional[Path]) -> List[str]:
    """Names of the card's clip files that cannot be found anywhere."""
    out = []
    for c in getattr(scene, "clips", []) or []:
        if c.file_path and not c.is_placeholder and find_file(c.file_path, root, scene.id) is None:
            out.append(Path(c.file_path).name)
    return out


def relink(scene: Any, root: Optional[Path]) -> List[str]:
    """Point clips whose file is gone from where it was saved at the same
    file in the project's own Studio folder. Returns the names still
    missing. Changes nothing for a file that is where it was saved."""
    gone = []
    for c in getattr(scene, "clips", []) or []:
        if not c.file_path or c.is_placeholder or Path(c.file_path).exists():
            continue
        found = find_file(c.file_path, root, scene.id)
        if found is None:
            gone.append(Path(c.file_path).name)
        else:
            c.file_path = str(found)
    return gone


def card_note(project: Any, scene: Any, root: Optional[Path]) -> str:
    """What the card says about its video: "⚠ file missing" for a video
    card whose file cannot be found, else nothing."""
    if project is None or scene is None or not is_video_card(project, scene.id):
        return ""
    return MISSING_NOTE if missing(scene, root) else ""


def size_and_space(src: Path, root: Path) -> Tuple[int, Optional[int]]:
    """(the file's size, the free space where it would be copied; None
    when that cannot be told)."""
    size = Path(src).stat().st_size
    probe = Path(root)
    while not probe.exists() and probe.parent != probe:
        probe = probe.parent
    try:
        free = shutil.disk_usage(probe).free
    except OSError:
        free = None
    return size, free


def nice_size(n: int) -> str:
    for unit in ("bytes", "KB", "MB", "GB", "TB"):
        if n < 1024 or unit == "TB":
            return f"{n:.0f} {unit}" if unit == "bytes" else f"{n:.1f} {unit}"
        n /= 1024.0
    return str(n)


def copy_in(src: Path, dest_dir: Path, already: int = 0) -> Path:
    """Copy ``src`` into ``dest_dir`` as ``upload_NNN_<date><ext>`` (the
    Studio's names). A name already taken is never written over."""
    dest_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    n = already + 1
    while True:
        dest = dest_dir / f"upload_{n:03d}_{stamp}{src.suffix.lower()}"
        if not dest.exists():
            break
        n += 1
    shutil.copy2(src, dest)
    return dest


def _probe(path: Path) -> float:
    """The video's length in seconds (0 when it cannot be told). Tests
    replace it: it runs ffprobe."""
    try:
        from src.video_studio.tts.base import probe_audio_duration_seconds
        return float(probe_audio_duration_seconds(path) or 0.0)
    except Exception:
        return 0.0


def check_file(src: Path) -> None:
    src = Path(src)
    if not src.exists():
        raise VideoError(f"{src.name} is not there any more.")
    if not src.is_file() or src.stat().st_size == 0:
        raise VideoError(f"{src.name} is empty.")
    if src.suffix.lower() not in VIDEO_EXTS:
        raise VideoError(f"{src.name} is not a video the Studio can use "
                         f"({', '.join(e[1:] for e in VIDEO_EXTS)}).")


def add_video(project: Any, src: Path, chapter: Any = None, *, root: Optional[Path] = None,
              name: str = "", description: str = "", in_main: bool = False,
              manuscript: bool = False, scope: Optional[str] = None) -> Tuple[Any, bool]:
    """Make a Studio card for ``chapter`` (None: the project's own) with a
    copy of ``src`` as its clip. With ``manuscript`` (S.1) the card is the
    manuscript ``scope``'s own video (None: the main one; no chapter).
    Returns (the card, whether kind.json records it). Raises
    ``VideoError`` with nothing changed."""
    from src.video_studio.models import Scene, VideoClip, VideoStudio
    src = Path(src)
    check_file(src)
    root = root or studio_root(project)
    if root is None:
        raise VideoError("Save the project first, so the video can be kept beside it.")
    studio = _home(project, chapter, scope, manuscript and chapter is None)
    if studio is None:
        studio = VideoStudio()
        project.video_studio = studio
    cid = getattr(chapter, "id", None) if chapter is not None else None
    scene = Scene(name=name or src.stem, description=description, chapter_id=cid or None,
                  mode="video")
    if chapter is not None and in_main:
        scene.chapter_number = getattr(chapter, "number", None)
    try:
        dest = copy_in(src, card_dir(root, scene.id))
    except OSError as e:
        raise VideoError(f"{src.name} could not be copied into the project: {e}") from e
    scene.add_clip(VideoClip(file_path=str(dest), sidecar_path="", backend="upload",
                             prompt_at_generation=f"Uploaded by writer: {src.name}",
                             duration_seconds=_probe(dest), is_placeholder=False,
                             clip_type="video"))
    studio.add_scene(scene)
    if manuscript and chapter is None:
        return scene, record_manuscript(project, scene.id, scope)
    return scene, record(project, scene.id, cid)


# ── The chapter deck (the deck editor's way in) ────────────────────────

def chapter_scenes(project: Any, chapter_id: str) -> List[Any]:
    """The chapter's cards in the Studio's deck order (hops, then the
    grid), as the Studio's own chapter export takes them."""
    from src.video_studio.deck_export import collect_chapter_scenes
    try:                                         # B.2: the part's own Studio
        from src.models import subproject_studios
        studio = subproject_studios.studio_for_part(project, chapter_id)
    except Exception:
        studio = _studio(project)
    return collect_chapter_scenes(studio, chapter_id)


def add_missing_segments(deck: Any, scenes: List[Any]) -> int:
    """Append a segment for each of the chapter's cards the deck does not
    hold yet (a video added after the deck was made). Returns how many."""
    from src.video_studio.models import ChapterDeckSegment
    have = {s.scene_id for s in deck.segments if s.scene_id}
    n = 0
    for scene in scenes:
        if scene.id in have:
            continue
        first = not deck.segments
        deck.segments.append(ChapterDeckSegment(
            scene_id=scene.id, label=scene.name or f"Scene {len(deck.segments) + 1}",
            transition_in="cut" if first else deck.transition_default,
            transition_seconds=0.0 if first else deck.transition_seconds_default,
            order=len(deck.segments)))
        n += 1
    return n


def segment_file(segment: Any, scenes: List[Any], root: Optional[Path]) -> Optional[Path]:
    """As the deck editor resolves a segment, also looking in the
    project's own Studio folder."""
    if segment.custom_path:
        p = Path(segment.custom_path)
        return p if p.exists() else None
    for scene in scenes:
        if scene.id == segment.scene_id:
            clip = scene.favorite_clip()
            return find_file(clip.file_path, root, scene.id) if clip and clip.file_path else None
    return None


def segment_seconds(segment: Any, scenes: List[Any]) -> float:
    """As the deck editor times a segment."""
    if segment.duration_override > 0:
        return float(segment.duration_override)
    for scene in scenes:
        if scene.id == segment.scene_id:
            clip = scene.favorite_clip()
            if clip:
                return max(1.0, float(clip.duration_seconds or 4.0))
    return 4.0


def _hidden(output: Path, what: str, suffix: str) -> Path:
    return output.parent / f".{output.stem}.{what}-{uuid.uuid4().hex[:8]}{suffix}"


def render_deck(deck: Any, scenes: List[Any], output: Path, root: Optional[Path] = None, *,
                stitch: Optional[Callable] = None, mix: Optional[Callable] = None,
                mux: Optional[Callable] = None, keep_sound: bool = False,
                sound: Optional[Callable] = None,
                has_audio: Optional[Callable] = None) -> Tuple[bool, str, List[str]]:
    """Render the deck to ``output`` (MP4): its segments in order with their
    transitions, and its voice-over over everything. Returns (worked, what
    to tell the writer, segments left out). ``output`` is replaced only when
    the render worked (the save box has asked first).

    ``keep_sound`` (S.1; the deck editor's tick "Keep each video's own
    sound", on to start): the videos' own sound is kept, lowered under the
    voice-over (``stitcher.UNDER_VOICE``) or as it is with none. Without
    it, or when no video has sound, the same calls as before make the file."""
    from src.video_studio import stitcher
    stitch = stitch or stitcher.stitch_with_transitions
    mix = mix or stitcher.mix_voiceover_segments
    mux = mux or stitcher.mux_audio
    sound = sound or stitcher.own_sound_track
    output = Path(output)
    paths, durations, transitions, skipped = [], [], [], []
    for seg in deck.segments:
        f = segment_file(seg, scenes, root)
        if f is None:
            skipped.append(seg.label or seg.scene_id or "segment")
            continue
        paths.append(f)
        durations.append(segment_seconds(seg, scenes))
        first = not transitions
        transitions.append(("cut", 0.0) if first else
                           (seg.transition_in or "cut", float(seg.transition_seconds or 0.0)))
    if not paths:
        return False, "None of the segments has a file to render.", skipped
    output.parent.mkdir(parents=True, exist_ok=True)
    temps: List[Path] = []
    kept_sound = False
    try:
        pictures = _hidden(output, "pictures", ".mp4")
        temps.append(pictures)
        r = stitch(list(paths), pictures, list(durations), list(transitions),
                   width=int(getattr(deck, "output_width", 1280) or 1280),
                   height=int(getattr(deck, "output_height", 720) or 720),
                   fps=int(getattr(deck, "output_fps", 30) or 30))
        if not r.success or not pictures.exists():
            return False, (r.error or "The pictures could not be rendered."), skipped
        final = pictures
        voices = [v for v in (deck.voiceovers or []) if getattr(v, "audio_path", "")
                  and not getattr(v, "muted", False)]
        total = sum(durations) - sum(s for k, s in transitions[1:] if k != "cut" and s > 0)
        audio: Optional[Path] = None
        if voices:
            track = _hidden(output, "voice", ".wav")
            temps.append(track)
            m = mix(voices, max(1.0, total), output_path=track)
            if not m.success:
                return False, (m.error or "The voice-over could not be mixed."), skipped
            audio = Path(m.output_path)
        if keep_sound:                           # S.1: each video's own sound
            own = _hidden(output, "sound", ".wav")
            temps.append(own)
            o = sound(list(paths), list(durations), list(transitions), own,
                      level=stitcher.UNDER_VOICE if audio is not None else 1.0,
                      voice_path=audio, has_audio=has_audio)
            if o.success and own.exists():
                audio, kept_sound = own, True
            elif o.error:
                return False, o.error, skipped
        if audio is not None:
            muxed = _hidden(output, "with-voice", ".mp4")
            temps.append(muxed)
            x = mux(pictures, audio, muxed, mode="trim",
                    video_duration=max(1.0, total), audio_duration=max(1.0, total))
            if not x.success or not muxed.exists():
                return False, (x.error or "The voice-over could not be added."), skipped
            final = muxed
        os.replace(final, output)
        temps = [t for t in temps if t != final]
    finally:
        for t in temps:
            try:
                t.unlink(missing_ok=True)
            except OSError:
                pass
    videos = any(Path(p).suffix.lower() in VIDEO_EXTS for p in paths)
    msg = f"Saved {output.name} ({len(paths)} segment{'s' if len(paths) != 1 else ''})."
    if videos and kept_sound:
        msg += (" Each video's own sound is in it, under the voice-over." if voices else
                " Each video's own sound is in it.")
    elif videos:
        msg += (" The videos' own sound is not in it (the Studio's stitcher keeps the "
                "pictures); the voice-over is.")
    return True, msg, skipped
