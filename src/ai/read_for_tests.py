"""Read once, used by all (piece L.5; larger_models.md rule L5).

The large model reads the book once, as a job ("Check the book with the
model…" ▸ **and read it for the Tests tab**), and what it leaves behind is
what every tier works from the next day, with the box off:

* **The job's work** (:func:`run`, no Qt): for each chapter, the Tests-tab
  readings that are about a whole chapter or a scene: Who knows what (the
  whole chapter), Hook and opening (its opening), and for each scene Tone,
  Pacing and tension and Setups and payoffs. They are asked exactly as the
  Tests tab asks them (the same passages, so the same words: a reading made
  here is found when the writer presses the button). A chapter read by
  this model for its words as they are now is skipped (:func:`is_read`);
  a changed one is read again alone.
* **Kept** in C.1's store (``character_tests.KEY`` in the readiness file),
  beside the writer's own readings, each marked ``"book": True`` with its
  model's prompt size (``"size"``, L.4's order: the larger shown first) and
  the hash of the chapter it read (``"chapter_hash"``). The job replaces
  only its own model's earlier book readings of that chapter: a smaller
  model's reading never replaces a larger one's, and the writer's own
  readings are never touched (:func:`keep`).
* **Shown in every tier** (:func:`earlier`): the stored reading of a test
  for the words asked about, current or "from before your changes".

The prompt block the small model is given ("From an earlier reading") is
``character_prompts.earlier_reading`` (built for Who knows what and Check
against the facts; off for both until it measures at least as well:
``character_prompts.EARLIER_FOR``). No Qt.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

from src.ai import character_prompts as cp
from src.ai import character_tests as ct

BOOK = "book"                                   # a reading this job made
#: The readings made for each chapter, in the order they are asked.
CHAPTER_KINDS = (ct.KNOWS, ct.HOOK)
SCENE_KINDS = (ct.TONE, ct.PACE, ct.SETUPS)
KINDS = CHAPTER_KINDS + SCENE_KINDS
#: Book readings kept per chapter (all models together), the oldest first to go.
MAX_BOOK_PER_CHAPTER = 60
NAME = "Read for the tests in Feedback"                 # the job's name (status line, notices)


# ── What a chapter is read for ─────────────────────────────────────────

def passages(project: Any, chapter: Any, text: str) -> List[Tuple[str, cp.Passage]]:
    """(kind, passage) for each reading of a chapter, as the Tests tab would
    take them with nothing highlighted: the whole chapter, its opening, and
    each scene (``emotion_report.scenes_of``, the Tests tab's own split)."""
    title = getattr(chapter, "title", "") or ""
    out: List[Tuple[str, cp.Passage]] = []
    if not (text or "").strip():
        return out
    if ct.offered(project):                       # a true story has no character tests
        from src.ai import who_knows
        whole = who_knows.chapter_passage(project, text, title)
        if whole is not None:
            out.append((ct.KNOWS, whole))
    from src.ai import hook_opening
    opening = hook_opening.opening_of(project, text, title)
    if opening is not None:
        out.append((ct.HOOK, opening))
    from src.ai import emotion_report
    try:
        spans = emotion_report.scenes_of(project, chapter, text) or []
    except Exception:
        spans = []
    pace = ct.uses_model(ct.PACE, project)
    for n, (a, b) in enumerate(spans, 1):
        seg = text[a:b]
        lead = len(seg) - len(seg.lstrip())
        seg = seg.strip()
        if not seg:
            continue
        scene = cp.Passage(seg, a + lead, True, title, scene=n, scenes=len(spans))
        for kind in SCENE_KINDS:
            if kind == ct.PACE and not pace:
                continue
            out.append((kind, scene))
    return out


def chapter_hash(text: str) -> str:
    from src.ai.readiness import text_hash
    return text_hash(text or "")


def book_readings(project: Any, chapter_id: str) -> List[Dict[str, Any]]:
    return [r for r in ct.stored(project, chapter_id) if r.get(BOOK)]


def is_read(project: Any, chapter_id: str, model: str, text: str) -> bool:
    """This model has read the chapter for the Tests tab, as it is now."""
    h = chapter_hash(text)
    return any(r.get("model") == model and r.get("chapter_hash") == h
               for r in book_readings(project, chapter_id))


def _chapters(project: Any, scope: Optional[str]) -> List[Any]:
    from src.ai import readiness as rd
    ms = rd._manuscript(project, scope)
    return list(getattr(ms, "chapters", None) or [])


def _text(chapter: Any, texts: Optional[Dict[str, str]]) -> str:
    got = (texts or {}).get(getattr(chapter, "id", ""))
    return (got if got is not None else (getattr(chapter, "content", "") or "")).replace(
        "\r\n", "\n")


def work(project: Any, scope: Optional[str], texts: Optional[Dict[str, str]] = None,
         model: str = "") -> Tuple[int, int]:
    """(chapters still to read, chapters in the manuscript). Without a model
    name, every chapter with words is counted."""
    chapters = _chapters(project, scope)
    todo = 0
    for ch in chapters:
        text = _text(ch, texts)
        if text.strip() and not (model and is_read(project, ch.id, model, text)):
            todo += 1
    return todo, len(chapters)


# ── Keeping them ──────────────────────────────────────────────────────

def keep(project: Any, chapter_id: str, model: str, results: Sequence[Dict[str, Any]],
         text: str, size: str = "") -> bool:
    """Store one chapter's readings by ``model``: its earlier book readings of
    this chapter go, every other reading stays (the writer's own, and other
    models' book readings: L5, a smaller model never replaces a larger)."""
    if project is None or not chapter_id:
        return False
    h = chapter_hash(text)
    rows = []
    for res in results:
        if res.get("by") != ct.MODEL or res.get("kind") not in KINDS:
            continue
        row = {k: v for k, v in res.items() if k != "figure" and not k.startswith("_")}
        row.update({BOOK: True, "chapter_hash": h, "chapter_id": chapter_id})
        if size:
            row["size"] = size
        rows.append(row)
    try:
        from src.data import readiness_state as rs

        def change(data):
            part = data.get(ct.KEY)
            if not isinstance(part, dict):
                part = data[ct.KEY] = {}
            old = part.get(chapter_id) if isinstance(part.get(chapter_id), list) else []
            old = [r for r in old if isinstance(r, dict)]
            own = [r for r in old if not r.get(BOOK)]
            books = [r for r in old if r.get(BOOK) and r.get("model") != model]
            part[chapter_id] = own + (rows + books)[:MAX_BOOK_PER_CHAPTER]
        return bool(rs.update(project, change))
    except Exception as e:
        print(f"[read for tests] not kept: {e}")
        return False


# ── Reading a chapter ─────────────────────────────────────────────────

def read_chapter(llm: Any, project: Any, chapter: Any, text: str,
                 stop: Callable[[], bool] = lambda: False) -> Optional[List[Dict[str, Any]]]:
    """The chapter's readings by ``llm`` (only the model's: a plain result,
    as for a chapter with no character named, is not kept). None when
    stopped part-way (the chapter is read again whole next time). A reading
    the model got wrong is that reading's alone."""
    from src.ai import book_check_job as bcj
    out: List[Dict[str, Any]] = []
    for kind, passage in passages(project, chapter, text):
        if stop():
            return None
        try:
            res = ct.RUNNERS[kind](llm, project, passage, chapter, text=text)
        except bcj.GoneError:
            return None
        except Exception as e:
            if stop():
                return None
            print(f"[read for tests] {kind} not read: {str(e)[:120]}")
            continue
        if isinstance(res, dict) and res.get("by") == ct.MODEL and not res.get("notice"):
            out.append(res)
    return out


@dataclass
class Report:
    """What the job did (the runner reads ``complete`` and ``chapters``)."""
    scope: Optional[str] = None
    chapters: List[str] = field(default_factory=list)
    read: List[str] = field(default_factory=list)
    skipped: int = 0
    complete: bool = True
    no_model: bool = False
    tier: str = "model"


def run(project: Any, scope: Optional[str], *, make_llm: Callable[[], Any],
        texts: Optional[Dict[str, str]] = None, stop: Callable[[], bool] = lambda: False,
        progress: Optional[Callable[[int, int, str], None]] = None,
        land: Optional[Callable[[str, Dict[str, Any]], bool]] = None,
        held: Any = None, on_model: Optional[Callable[[Any], None]] = None,
        give_way: Optional[float] = None) -> Tuple[Report, Any]:
    """The job, for one manuscript: (its report, the watch). Runs on the
    job's thread; touches no widget. Inside the job's project's "Keep this
    project on my own machines" and as background work, as the book check."""
    from src.ai import book_check_job as bcj
    from src.ai import own_machines, task_server
    from src.models import project_kind as pk
    report = Report(scope=scope)
    with own_machines.for_project(project), task_server.background(), \
            pk.as_manuscript(project, scope):
        try:
            llm = make_llm()
        except Exception as e:
            print(f"[read for tests] model unavailable: {e}")
            llm = None
        w = bcj.watch(llm, held=held, give_way=give_way, stop=stop)
        if on_model is not None:
            on_model(llm)
        chapters = _chapters(project, scope)
        report.chapters = [ch.id for ch in chapters]
        if llm is None:
            report.no_model = True
            return report, w
        halt = lambda: bool(stop() or w.gone)     # noqa: E731
        try:
            from src.ai import model_profile
            model = ct.model_name(llm)
            try:
                size = model_profile.size(llm)
            except Exception:
                size = ""
            total = len(chapters)
            for i, ch in enumerate(chapters):
                if halt():
                    report.complete = False
                    break
                if progress is not None:
                    progress(i, total, getattr(ch, "title", "") or "")
                text = _text(ch, texts)
                if not text.strip() or is_read(project, ch.id, model, text):
                    report.skipped += 1
                    continue
                got = read_chapter(llm, project, ch, text, stop=halt)
                if got is None:
                    report.complete = False
                    break
                if land is not None and not land(ch.id, {"text_hash": chapter_hash(text)}):
                    continue                      # rule 15: changed or another project
                if got:
                    keep(project, ch.id, model, got, text, size)
                report.read.append(ch.id)
            else:
                if progress is not None:
                    progress(total, total, "")
        finally:
            bcj.unwatch(llm)
    return report, w


# ── Shown in every tier ────────────────────────────────────────────────

def _covers(res: Dict[str, Any], start: int, end: int) -> bool:
    a, b = res.get("start", -1), res.get("end", -1)
    if a is None or b is None or a < 0 or b <= a or start < 0 or end <= start:
        return False
    return (a <= start and b >= end) or (start <= a and b <= end and (b - a) * 2 >= end - start)


def _overlaps(res: Dict[str, Any], start: int, end: int) -> bool:
    a, b = res.get("start", -1), res.get("end", -1)
    if a is None or b is None or a < 0 or b <= a:
        return False
    return a < max(end, start + 1) and start < b


def earlier(project: Any, chapter_id: str, kind: str, start: int, end: int,
            text: str) -> Optional[Dict[str, Any]]:
    """The stored model reading of ``kind`` for these words, for a tier that
    cannot ask (no model, or the model did not answer): a current one
    (the larger model's first, then the newer; L.4's order), else the
    nearest one whose words have changed, marked ``_stale``. A copy, with
    ``_earlier``; None when there is none."""
    rows = [r for r in ct.stored(project, chapter_id)
            if r.get("kind") == kind and r.get("by") == ct.MODEL and not r.get("notice")]
    if not rows:
        return None
    from src.ai import second_reading
    now = [r for r in rows if ct.is_current(r, text) and _covers(r, start, end)]
    if now:
        return dict(second_reading.order(now)[0], _earlier=True)
    old = [r for r in rows if not ct.is_current(r, text) and _overlaps(r, start, end)]
    if old:
        return dict(second_reading.order(old)[0], _earlier=True, _stale=True)
    return None


def beside(project: Any, chapter_id: str, res: Dict[str, Any],
           text: str) -> Optional[Dict[str, Any]]:
    """A current stored reading by another model of the same test on the same
    words as ``res`` (so the two share a card, the larger first), or None."""
    from src.ai import second_reading
    key = second_reading.group_key(res)
    if key is None:
        return None
    me = second_reading._bare(str(res.get("model", "")))
    for r in ct.stored(project, chapter_id):
        if (second_reading.group_key(r) == key and ct.is_current(r, text)
                and second_reading._bare(str(r.get("model", ""))) != me):
            return dict(r)
    return None


def when(res: Dict[str, Any]) -> str:
    """"30 Nov" from a reading's date ("" when it has none)."""
    try:
        d = datetime.strptime(str(res.get("date", ""))[:10], "%Y-%m-%d")
        return f"{d.day} {d.strftime('%b')}"
    except ValueError:
        return ""


def headed(res: Dict[str, Any]) -> str:
    """"From an earlier reading · Qwen 3.8, 30 Nov"."""
    who = res.get("short") or res.get("model") or "the model"
    day = when(res)
    return f"From an earlier reading · {who}" + (f", {day}" if day else "")


# ── The block a compact prompt is given (``character_prompts.earlier_reading``) ──

BLOCK_SCENES = 12
BLOCK_FACTS = 12
BLOCK_LINE = 220                                # characters per line, at most


def _entry(project: Any, key: str, chapter_id: str) -> Optional[Dict[str, Any]]:
    """The readiness file's entry for a chapter under ``key`` (any manuscript)."""
    try:
        from src.data import readiness_state as rs
        store = rs.load(project).get(key, {})
    except Exception:
        return None
    if not isinstance(store, dict):
        return None
    for per in store.values():
        entry = per.get(chapter_id) if isinstance(per, dict) else None
        if isinstance(entry, dict):
            return entry
    return None


def larger_reading(project: Any, chapter: Any, text: str) -> Optional[Dict[str, Any]]:
    """The chapter's digest (2.5's outline) when it is current, read the
    whole chapter (no L.7 ``read``) and was made by a model larger than
    compact (its stored ``size``, else the size its name gives); else None."""
    if project is None or chapter is None or not (text or "").strip():
        return None
    from src.ai import chapter_digest, model_profile
    entry = _entry(project, chapter_digest.KEY, getattr(chapter, "id", "") or "")
    if (entry is None or entry.get("v") != chapter_digest.VERSION
            or entry.get("text_hash") != chapter_hash(text) or entry.get("read")
            or not entry.get("scenes")):
        return None
    size = entry.get("size") or model_profile.automatic(str(entry.get("model", "")))[0]
    return entry if size != model_profile.COMPACT else None


def _clip(line: str) -> str:
    line = " ".join(str(line).split())
    return line if len(line) <= BLOCK_LINE else line[:BLOCK_LINE - 1].rstrip() + "…"


def earlier_block(project: Any, chapter: Any, text: str) -> str:
    """The block itself ("" when there is no larger, current reading)."""
    digest = larger_reading(project, chapter, text)
    if digest is None:
        return ""
    return format_block(digest, _facts(project, chapter, text))


def format_block(digest: Dict[str, Any], facts: Sequence[Dict[str, Any]]) -> str:
    """The block's words from a digest and the chapter's facts (the
    measuring script gives them directly)."""
    lines = [f"{cp.EARLIER_HEAD} (a larger model read the whole chapter; what it found, for "
             "the parts cut above):", "Scenes:"]
    for n, s in enumerate((digest.get("scenes") or [])[:BLOCK_SCENES], 1):
        purpose = s.get("purpose") or "changes nothing"
        lines.append(_clip(f"{n}. [{s.get('pov') or '?'}] {s.get('what', '')} → {purpose}"))
    for c in (digest.get("changes") or [])[:6]:
        lines.append(_clip(f"Change: {c.get('who', '')}: {c.get('how', '')}"))
    if facts:
        lines.append("Facts this chapter establishes:")
        lines += [_clip(f"- {f['subject']}: {f['fact']}") for f in facts[:BLOCK_FACTS]]
    return "\n".join(lines)


def _facts(project: Any, chapter: Any, text: str) -> List[Dict[str, Any]]:
    """The style sheet's facts for this chapter, recorded from its words as
    they are now (never one the writer removed)."""
    from src.ai import story_ledger
    from src.ai.story_read import locate
    entry = _entry(project, story_ledger.KEY, getattr(chapter, "id", "") or "")
    if entry is None or entry.get("text_hash") != chapter_hash(text):
        return []
    out = []
    for f in entry.get("facts") or []:
        if (isinstance(f, dict) and f.get("subject") and f.get("fact") and f.get("quote")
                and not f.get("removed") and locate(text, f["quote"]) is not None):
            out.append(f)
    return out
