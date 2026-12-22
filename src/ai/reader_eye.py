"""Reader's eye for the whole book (piece P.7).

The Companion's Reader's eye (``companion.reader_prompt``) read one chapter
when asked and forgot it. Here the same reading is kept, per chapter, and
read across a manuscript:

* **One reading a chapter** (:func:`read_chapter`): where a reader is
  hooked, where their attention dips (where they may put the book down),
  what they are wondering, the emotional beats, and one sentence on how the
  chapter leaves them (its emotional effect). Every quote must be found in
  the chapter, or it is kept without a place. A large model reads the whole
  chapter (8.3's ``chapter_words``), fitted through L.7's ``shrink_size``;
  a compact or standard model gets the Companion's cut, as before.
* **Kept** in the readiness file under ``"reader"``, per manuscript and
  chapter, with the hash of the words read (:func:`keep`). One reading per
  model; a smaller model's never replaces a larger one's, and the larger is
  shown first (rule L5, L.4's order).
* **Read once, used by all**: the Companion shows a current reading instead
  of asking again (Read again asks); the scorecard's row "Hooks and
  drop-offs" (``readiness_checks/reader.py``) and a section of the
  editorial letter (:func:`letter_section`) are drawn from what is kept,
  in every tier, with no request of their own.
* **The job** (:func:`run`): "Check the book with the model…" ▸ **And read
  it with a reader's eye** reads each chapter that has no current reading
  by a model at least as large, as a job like L.5's read for the Tests tab.

A model's reading is one reader's view: shown as the model's, information
only, never counted in the readiness figure (decision 3). No Qt.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional, Tuple

KEY = "reader"
VERSION = 1
NAME = "Reader's eye"                        # the job's name (status line, notices)
HOOK, DIP = "reader_hook", "reader_dip"      # the scorecard items' kinds
#: Readings kept per chapter (every model together), the oldest first to go.
MAX_PER_CHAPTER = 4
#: The Companion's cuts, in characters (its first and last halves).
COMPACT_CHARS, STANDARD_CHARS = 14000, 40000
#: Tokens for the answer: the Companion's 700, and a hundred for the hooks.
REPLY = 800


# ── Reading a chapter ─────────────────────────────────────────────────

def _cut(text: str, chars: int) -> str:
    """The Companion's cut: the whole text, or its first and last halves."""
    if len(text) <= chars:
        return text
    return text[:chars // 2] + "\n[…]\n" + text[-(chars // 2):]


def _compact(llm: Any) -> bool:
    try:
        from src.ai.chapter_analysis_agent import is_local_llm
        return bool(is_local_llm(llm))
    except Exception:
        return False


def _system(project: Any, llm: Any = None) -> str:
    """S.17: from the bank (``reading.reader``), the app's words in the kind's
    (``kind_readings``), the house rules once (``rules_readings``); with both
    off, as before."""
    from src.ai import reading_kind as rk
    from src.ai.companion import READER_SYSTEM
    return rk.system("reading.reader", READER_SYSTEM, llm, project, rk.LETTER,
                     lambda t: rk.words(project, _work(project, t)))


def _work(project: Any, text: str) -> str:
    try:
        from src.models import project_kind as pk
        if project is not None and pk.kind_of(project) != pk.NOVEL:
            return text.replace("of a novel in progress", "of a work in progress")
    except Exception:
        pass
    return text


#: Where the reader's own instructions start in ``companion.reader_prompt``
#: (after the chapter's text): only these change, in the kind's words.
_ASKED = "\n\nRead it as a reader would and answer in exactly these sections:"


def _prompt(project: Any, text: str, title: str, memory: str) -> str:
    from src.ai import companion, reading_kind as rk
    prompt = companion.reader_prompt(text, title, memory)
    if not rk.kinds(project):
        return prompt
    head, mark, ask = prompt.rpartition(_ASKED)
    return head + rk.slots(project, mark + ask) if mark else prompt


def text_hash(text: str) -> str:
    from src.ai.readiness import text_hash as th
    return th((text or "").replace("\r\n", "\n"))


def _place(text: str, quote: str) -> Dict[str, Any]:
    from src.ai.story_read import locate
    where = locate(text, quote) if quote else None
    if where is None:
        return {"quote": "", "start": -1, "end": -1}
    return {"quote": text[where[0]:where[1]], "start": where[0], "end": where[1]}


def read_chapter(llm: Any, project: Any, chapter: Any, text: str) -> Dict[str, Any]:
    """The chapter's reading by ``llm``, ready to keep. Raises when the model
    fails or its answer can't be read."""
    from src.ai import companion, context_budget, model_profile
    text = (text or "").replace("\r\n", "\n")
    compact = _compact(llm)
    if compact:
        start = COMPACT_CHARS
    elif model_profile.is_large(llm):           # 8.3: the whole chapter, up to 12,000 words
        start = max(STANDARD_CHARS, model_profile.WHOLE_CHAPTER * 7)
    else:
        start = STANDARD_CHARS
    memory = ""
    try:
        from src.ai.story_memory import prompt_block
        memory = prompt_block(project, text, limit=5, chapter=chapter)   # Z.3: its form
    except Exception:
        pass
    title = getattr(chapter, "title", "") or ""
    system = _system(project, llm)
    prompt, cap = context_budget.shrink_size(      # L.7: fewer only when it would not fit
        llm, lambda n: _prompt(project, _cut(text, n), title, memory), system,
        start, REPLY, least=3000, actual=len(text))
    from src.ai import check_room                 # X.10: what was read, said on every path
    read = ""
    if cap < len(text):
        words = len(text.split())
        half = len(text[:cap // 2].split())
        read = f"read the first {half:,} and last {half:,} of {words:,} words"
    asked = check_room.ask(llm, prompt, system, REPLY, temperature=0.4)
    reply = asked.text
    if asked.cut and "\n" in reply.strip():       # a cut last line is not a whole one
        reply = reply.strip().rsplit("\n", 1)[0]
    report = companion.parse_reader(reply)
    if not (report.hooks or report.dips or report.beats or report.overall):
        raise RuntimeError(check_room.with_line(
            "the model's reading couldn't be read", check_room.read_line(read),
            asked.line or check_room.reply_line(llm, REPLY, prompt, system)))
    entry: Dict[str, Any] = {
        "hooks": [dict(_place(text, q), why=w[:200]) for q, w in report.hooks if w or q],
        "dips": [dict(_place(text, q), why=w[:200]) for q, w in report.dips if w or q],
        "beats": [dict(_place(text, q), why=w[:200]) for q, w in report.beats if w or q],
        "questions": [q[:200] for q in report.questions],
        "overall": report.overall[:400],
        "model": _model_name(llm),
        "date": datetime.now().isoformat(timespec="seconds"),
        "text_hash": text_hash(text), "v": VERSION}
    try:
        entry["size"] = model_profile.size(llm)
    except Exception:
        pass
    if read:                                     # rule L9: said when not all was read
        entry["read"] = read
    if asked.line:
        entry["cut"] = asked.line
    return entry


def _model_name(llm: Any) -> str:
    try:
        from src.ai import character_tests as ct
        return ct.model_name(llm)
    except Exception:
        return str(getattr(llm, "model", "") or "the model")


# ── Keeping them ──────────────────────────────────────────────────────

def _scope_of(project: Any, chapter_id: str) -> Optional[str]:
    try:
        scope, _ = project.find_chapter_with_scope(chapter_id)
        return scope
    except Exception:
        return None


def _all(project: Any) -> Dict[str, Any]:
    try:
        from src.data import readiness_state as rs
        store = rs.part(project, KEY)
    except Exception:
        return {}
    return store if isinstance(store, dict) else {}


def readings(project: Any, chapter_id: str, store: Optional[Dict[str, Any]] = None
             ) -> List[Dict[str, Any]]:
    """Every kept reading of a chapter (any manuscript), as stored."""
    store = _all(project) if store is None else store
    for per in store.values():
        rows = per.get(chapter_id) if isinstance(per, dict) else None
        if isinstance(rows, list):
            return [r for r in rows if isinstance(r, dict)]
    return []


def is_current(entry: Dict[str, Any], text: str) -> bool:
    return entry.get("v") == VERSION and entry.get("text_hash") == text_hash(text)


def _order(rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    from src.ai import second_reading
    return second_reading.order(rows)


def current(project: Any, chapter_id: str, text: str,
            store: Optional[Dict[str, Any]] = None) -> Optional[Dict[str, Any]]:
    """The reading to show for these words: the larger model's, then the
    newer (L5). None when no reading is of the words as they are now."""
    now = [r for r in readings(project, chapter_id, store) if is_current(r, text)]
    return _order(now)[0] if now else None


def _rank(size: str) -> int:
    from src.ai.second_reading import SIZE_RANK
    return SIZE_RANK.get(size or "standard", 1)


def is_read(project: Any, chapter_id: str, text: str, size: str = "standard",
            store: Optional[Dict[str, Any]] = None) -> bool:
    """A current reading by a model at least as large as ``size`` is kept
    (so a smaller model does not read the chapter again: L5)."""
    return any(is_current(r, text) and _rank(r.get("size", "standard")) >= _rank(size)
               for r in readings(project, chapter_id, store))


def keep(project: Any, chapter_id: str, entry: Dict[str, Any],
         scope: Any = "_find") -> bool:
    """Store a chapter's reading: the same model's earlier one goes; every
    other model's stays (current ones first), at most ``MAX_PER_CHAPTER``."""
    if project is None or not chapter_id or not isinstance(entry, dict):
        return False
    if scope == "_find":
        scope = _scope_of(project, chapter_id)
    try:
        from src.data import readiness_state as rs

        def change(data):                         # every other key is kept
            store = data.get(KEY)
            if not isinstance(store, dict):
                store = data[KEY] = {}
            per = store.get(rs.scope_key(scope))
            if not isinstance(per, dict):
                per = store[rs.scope_key(scope)] = {}
            old = [r for r in (per.get(chapter_id) or []) if isinstance(r, dict)] \
                if isinstance(per.get(chapter_id), list) else []
            others = [r for r in old if r.get("model") != entry.get("model")]
            fresh = [r for r in others if r.get("text_hash") == entry.get("text_hash")]
            stale = [r for r in others if r.get("text_hash") != entry.get("text_hash")]
            per[chapter_id] = ([entry] + fresh + stale)[:MAX_PER_CHAPTER]
        return bool(rs.update(project, change))
    except Exception as e:
        print(f"[reader's eye] not kept: {e}")
        return False


def fingerprint(project: Any, chapter_id: str, text: str,
                store: Optional[Dict[str, Any]] = None) -> str:
    """What the scorecard's cell depends on: the reading it would show."""
    r = current(project, chapter_id, text, store)
    if r is None:
        return ""
    return hashlib.sha1(f"{r.get('model')}|{r.get('date')}|{r.get('text_hash')}".encode()
                        ).hexdigest()[:12]


# ── Words for the screens ─────────────────────────────────────────────

def when(entry: Dict[str, Any]) -> str:
    """"30 Nov" from a reading's date ("" when it has none)."""
    try:
        d = datetime.fromisoformat(str(entry.get("date", ""))[:19])
        return f"{d.day} {d.strftime('%b')}"
    except ValueError:
        return ""


def who(entry: Dict[str, Any]) -> str:
    try:
        from src.ai import character_tests as ct
        return ct.short_name(str(entry.get("model", ""))) or "the model"
    except Exception:
        return str(entry.get("model", "")) or "the model"


def headed(entry: Dict[str, Any]) -> str:
    """"From an earlier reading · critic, 30 Nov"."""
    day = when(entry)
    return f"From an earlier reading · {who(entry)}" + (f", {day}" if day else "")


def to_report(entry: Dict[str, Any], earlier: bool = False):
    """The Companion's ``ReaderReport`` for a kept reading."""
    from src.ai.companion import ReaderReport
    pairs = lambda key: [(x.get("quote", ""), x.get("why", ""))     # noqa: E731
                         for x in entry.get(key) or [] if isinstance(x, dict)]
    source = headed(entry) if earlier else ""
    if entry.get("read"):
        source = (source + " · " if source else "") + entry["read"]
    return ReaderReport(dips=pairs("dips"), questions=list(entry.get("questions") or []),
                        beats=pairs("beats"), overall=str(entry.get("overall", "")),
                        hooks=pairs("hooks"), source=source)


def marks(hooks: int, dips: int) -> str:
    """The scorecard cell: "▲2 ▼1"."""
    return f"▲{hooks} ▼{dips}"


def counts(result: Any) -> Tuple[int, int]:
    """(hooks, drop-offs) in a scorecard result's items."""
    items = list(getattr(result, "items", None) or [])
    return (sum(1 for i in items if getattr(i, "kind", "") == HOOK),
            sum(1 for i in items if getattr(i, "kind", "") == DIP))


# ── The editorial letter's section ────────────────────────────────────

def letter_section(project: Any, book: Any) -> List[Dict[str, Any]]:
    """For each chapter with a current reading, in order: how it leaves a
    reader, where they are hooked and where they may stop (the first of
    each), and whose reading it is. [] when no chapter has one."""
    store = _all(project)
    out = []
    for ch in getattr(book, "chapters", None) or []:
        r = current(project, ch.id, book.texts.get(ch.id, ""), store)
        if r is None:
            continue
        hooks = [h for h in r.get("hooks") or [] if isinstance(h, dict)]
        dips = [d for d in r.get("dips") or [] if isinstance(d, dict)]
        out.append({"chapter": ch.id, "effect": str(r.get("overall", ""))[:300],
                    "hooks": len(hooks), "dips": len(dips),
                    "hook": (hooks[0].get("why", "") if hooks else "")[:200],
                    "dip": (dips[0].get("why", "") if dips else "")[:200],
                    "model": who(r)})
    return out


# ── The job ───────────────────────────────────────────────────────────

def _chapters(project: Any, scope: Optional[str]) -> List[Any]:
    from src.ai import readiness as rd
    ms = rd._manuscript(project, scope)
    return list(getattr(ms, "chapters", None) or [])


def _text(chapter: Any, texts: Optional[Dict[str, str]]) -> str:
    got = (texts or {}).get(getattr(chapter, "id", ""))
    return (got if got is not None else (getattr(chapter, "content", "") or "")).replace(
        "\r\n", "\n")


def work(project: Any, scope: Optional[str], texts: Optional[Dict[str, str]] = None,
         size: str = "") -> Tuple[int, int]:
    """(chapters still to read, chapters in the manuscript). Without a size,
    every chapter with words and no current reading is counted."""
    chapters = _chapters(project, scope)
    store = _all(project)
    todo = 0
    for ch in chapters:
        text = _text(ch, texts)
        if not text.strip():
            continue
        if size:
            if not is_read(project, ch.id, text, size, store):
                todo += 1
        elif current(project, ch.id, text, store) is None:
            todo += 1
    return todo, len(chapters)


@dataclass
class Report:
    """What the job did (the runner reads ``complete`` and ``chapters``)."""
    scope: Optional[str] = None
    chapters: List[str] = field(default_factory=list)
    read: List[str] = field(default_factory=list)
    skipped: int = 0
    failed: int = 0
    complete: bool = True
    no_model: bool = False
    tier: str = "model"


def run(project: Any, scope: Optional[str], *, make_llm: Callable[[], Any],
        texts: Optional[Dict[str, str]] = None, stop: Callable[[], bool] = lambda: False,
        progress: Optional[Callable[[int, int, str], None]] = None,
        land: Optional[Callable[[str, Dict[str, Any]], bool]] = None,
        held: Any = None, on_model: Optional[Callable[[Any], None]] = None,
        give_way: Optional[float] = None) -> Tuple[Report, Any]:
    """The job, for one manuscript: (its report, the watch). The same shape
    as ``read_for_tests.run``: on the job's thread, inside the job's
    project's "Keep this project on my own machines", as background work."""
    from src.ai import book_check_job as bcj
    from src.ai import own_machines, task_server
    from src.models import project_kind as pk
    report = Report(scope=scope)
    with own_machines.for_project(project), task_server.background(), \
            pk.as_manuscript(project, scope):
        try:
            llm = make_llm()
        except Exception as e:
            print(f"[reader's eye] model unavailable: {e}")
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
            try:
                size = model_profile.size(llm)
            except Exception:
                size = "standard"
            total = len(chapters)
            for i, ch in enumerate(chapters):
                if halt():
                    report.complete = False
                    break
                if progress is not None:
                    progress(i, total, getattr(ch, "title", "") or "")
                text = _text(ch, texts)
                if not text.strip() or is_read(project, ch.id, text, size):
                    report.skipped += 1
                    continue
                try:
                    entry = read_chapter(llm, project, ch, text)
                except bcj.GoneError:
                    report.complete = False
                    break
                except Exception as e:
                    if halt():
                        report.complete = False
                        break
                    print(f"[reader's eye] {getattr(ch, 'title', '')}: {str(e)[:120]}")
                    report.failed += 1            # that chapter's alone; read next time
                    continue
                if land is not None and not land(ch.id, {"text_hash": text_hash(text)}):
                    continue                      # rule 15: changed, or another project
                keep(project, ch.id, entry, scope)
                report.read.append(ch.id)
            else:
                if progress is not None:
                    progress(total, total, "")
        finally:
            bcj.unwatch(llm)
    return report, w
