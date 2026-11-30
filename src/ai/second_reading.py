"""A second reading: the same Tests-tab test on the same words, by another
model (piece L.4; larger_models.md rules L4, L5 and L7).

Asked for on 29 Nov 2026 (README decision 23): "is there anything that can
be done to leverage this and more powerful frontier models online as well
without compromising features using smaller models like gemma 4 locally?"
A larger model is used *beside* a small one, on request, and the writer's
Right · Not right then scores each under its own name (M.2), which is how
the writer learns, test by test, whether the small model is good enough.

This module has no Qt. It answers four questions:

* **Which other models** can be asked (:func:`others`): the ones Change…
  lists (as in Settings, the downloaded ones, each task's server) and the
  online models with a key, without the ones that already read these words.
* **Which readings belong together** (:func:`group`): a model's readings
  of the same test on the same words (kind, chapter, span, fingerprint,
  what it was about), by different models. The larger model's is shown
  first (:func:`order`: by L.3's prompt size, then the newer), the others
  under it.
* **Where they differ** (:func:`compare`): a different value on a fixed
  list (the emotion, the tone, the speaker, whether a trait fits), a
  strength two or more apart, a note only one of them made. The same note
  from both is "two models say" (L7). A reading that did not read all the
  words (L.7's ``read``) is never said to differ by a note it could not
  have made.
* **What a second reading stores beside C.1's shape** (:func:`extras`):
  ``"second": True`` and ``"size"`` (L.3's compact · standard · large),
  only on a reading the writer asked for this way.

Nothing here asks a model, and agreement is never counted as an answer:
Right · Not right on a shared note counts once for each model that made
it (``tests_cards.score``), and nothing at all until the writer answers.
"""

from __future__ import annotations

import re
import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Tuple

from src.ai import character_tests as ct

SECOND = "second"                     # a Choice's source for a second reading
DIFFERS = "differs"
SAME = "same"
ASK_ANOTHER = "Ask another model ▾"
ALSO_READ = "Also read by"
SIZE_RANK = {"compact": 0, "standard": 1, "large": 2}
ONLINE = (("claude", "Claude"), ("chatgpt", "ChatGPT"), ("gemini", "Gemini"))
NUMBERS = {2: "two", 3: "three", 4: "four", 5: "five"}

# A value on a fixed list, compared word for word (case and marks ignored).
VALUES = ("emotion", "tone", "chosen", "head", "fits", "speaker", "narrator")
# Lists of notes under one item (Lines out of voice's lines, a trait's quote).
LISTS = ("out", "traits")
# Kinds whose readings are not compared line by line: a test of an emotion
# writes new lines (nothing to agree on), the ear's checks use no model.
NOT_COMPARED = (ct.TEST, ct.ALOUD)


# ── Which other models ─────────────────────────────────────────────────

@dataclass
class Other:
    """One model the menu offers: its words, how to build it, where it runs."""
    display: str
    choice: Any                       # a ``character_tests.Choice``
    where: str                        # "settings", "device", "server", "online"
    tip: str = ""


_DOWNLOADED: Dict[str, Any] = {"fn": None, "at": 0.0, "got": []}
DOWNLOADED_FOR_S = 30.0               # the model cache is read at most this often


def _downloaded() -> List[Tuple[str, str]]:
    """``character_tests.downloaded_models``, read at most every 30 s (the
    card asks each time it is drawn; reading the model cache walks it)."""
    fn = ct.downloaded_models
    now = time.monotonic()
    if _DOWNLOADED["fn"] is not fn or now - _DOWNLOADED["at"] > DOWNLOADED_FOR_S:
        try:
            got = list(fn() or [])
        except Exception:
            got = []
        _DOWNLOADED.update(fn=fn, at=now, got=got)
    return list(_DOWNLOADED["got"])


def forget() -> None:
    """Read the model cache afresh next time (tests; Settings saved)."""
    _DOWNLOADED.update(fn=None, at=0.0, got=[])


def _bare(name: str) -> str:
    """"critic" from "critic on 10.0.0.50:4000"; trimmed, lower case."""
    name = (name or "").strip()
    if " on " in name:
        name = name.split(" on ", 1)[0]
    return name.lower()


def made(readings: Sequence[Dict[str, Any]]) -> Tuple[set, set]:
    """(names, specs) of the models that made these readings."""
    names, specs = set(), set()
    for r in readings:
        for k in ("model",):
            if r.get(k):
                names.add(_bare(str(r[k])))
        if r.get("_spec"):
            specs.add(str(r["_spec"]))
    return names, specs


def _is_made(name: str, spec: str, names: set, specs: set) -> bool:
    return bool(spec and spec in specs) or _bare(name) in names


def others(readings: Sequence[Dict[str, Any]]) -> List[Other]:
    """The models that could give a second reading of these readings' words,
    without the ones that made them. Nothing is built or loaded, and nothing
    is asked of a server (T2)."""
    names, specs = made(readings)
    out: List[Other] = []
    seen_specs, seen_names = set(), set()

    def add(display: str, choice: Any, where: str, tip: str = "") -> None:
        spec, name = choice.spec or "", choice.name or ""
        if not name or _is_made(name, spec, names, specs):
            return
        if (spec and spec in seen_specs) or _bare(name) in seen_names:
            return
        if spec:
            seen_specs.add(spec)
        seen_names.add(_bare(name))
        out.append(Other(display, choice, where, tip))

    settings = None
    try:
        settings = ct._settings_choice()
    except Exception:
        settings = None
    if settings is not None and settings.name:
        add(f"As in Settings: {settings.short}", ct.Choice(settings.name, settings.spec, SECOND),
            "settings", settings.name)
    for display, spec in _downloaded():
        add(display, ct.Choice(ct._spec_name(spec) or display, spec, SECOND), "device",
            "On this computer: it is loaded once the model before it is let go "
            "(one at a time).")
    from src.ai import own_machines
    home_only = own_machines.kept()          # L.6: Keep this project on my own machines
    for display, spec in ct.task_servers():
        if own_machines.spec_where(spec)[0] == own_machines.ONLINE:
            if home_only:
                continue
            add(f"{display} (online)", ct.Choice(ct._spec_name(spec) or display, spec, SECOND),
                "online", "A server outside your home network: these words are sent to it, this once, "
                "because you chose it.")
            continue
        add(display, ct.Choice(ct._spec_name(spec) or display, spec, SECOND), "server",
            "Your server: these words go to it, and nowhere else.")
    for provider, word in (() if home_only else ONLINE):
        try:
            name = ct._cloud_model(provider)
        except Exception:
            name = ""
        if name:
            add(f"{ct.short_name(name) or name} (online)",
                ct.Choice(name, f"cloud:{provider}", SECOND), "online",
                f"Online ({word}): these words are sent to it, this once, because you "
                "chose it.")
    return out


def on_device(spec: str) -> bool:
    """A spec for a model that runs on this computer (M.1's lock applies)."""
    try:
        from src.ai import model_profile
        return model_profile.size_of_spec(spec or "")[1] == "device"
    except Exception:
        return False


# ── Which readings belong together, and which is first ─────────────────

def group_key(res: Dict[str, Any]) -> Optional[Tuple]:
    """The test and the words a model's reading read; None for anything that
    is not a model's reading (a scan, your notes, a failed model's card)."""
    if not isinstance(res, dict) or res.get("by") != ct.MODEL or res.get("notice"):
        return None
    return tuple(str(res.get(k, "")) for k in ("kind", "chapter_id", "start", "end",
                                               "fingerprint", "about"))


def size_of(res: Dict[str, Any]) -> str:
    """L.3's size of the model that made a reading: stored with a second
    reading; else from the prompt it was given (``compact``); else
    standard."""
    size = res.get("size")
    if size in SIZE_RANK:
        return size
    if res.get("compact") is True:
        return "compact"
    return "standard"


def order(readings: Sequence[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Larger model first (L5), then the newer; otherwise as they came."""
    indexed = list(enumerate(readings))
    indexed.sort(key=lambda p: (-SIZE_RANK[size_of(p[1])], _neg_date(p[1]), p[0]))
    return [r for _i, r in indexed]


def _neg_date(res: Dict[str, Any]) -> Tuple:
    digits = re.sub(r"\D", "", str(res.get("date", "")))
    return tuple(-int(ch) for ch in digits.ljust(12, "0")[:12])


def group(results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """The results to draw as cards, newest first, each group of readings
    of the same words as one: its first reading (``order``) carries the
    others in ``_also``; each other is marked ``_under`` its first. The
    comparison's marks (``_marks``) and shared notes (``_twins``) are put
    on each reading. Nothing is removed from ``results``."""
    for r in results:
        for k in ("_also", "_under", "_marks", "_twins"):
            r.pop(k, None)
    buckets: Dict[Tuple, List[Dict[str, Any]]] = {}
    for r in results:
        k = group_key(r)
        if k is not None:
            buckets.setdefault(k, []).append(r)
    for members in buckets.values():
        if len({_bare(str(m.get("model", ""))) for m in members}) < 2:
            continue
        ranked = order(members)
        first, rest = ranked[0], ranked[1:]
        first["_also"] = rest
        for r in rest:
            r["_under"] = first.get("_id", True)
        _mark(first, rest)
    top: List[Dict[str, Any]] = []
    for r in results:
        if r.get("_under"):
            continue
        top.append(r)
    # a group shows where its newest reading is
    out: List[Dict[str, Any]] = []
    placed = set()
    for r in results:
        head = r
        if r.get("_under"):
            head = next((t for t in top if r in (t.get("_also") or [])), r)
        if id(head) not in placed:
            placed.add(id(head))
            out.append(head)
    return out


# ── Where they differ ──────────────────────────────────────────────────

@dataclass
class Note:
    """One thing a reading said that the other can be held against."""
    finder: str                       # words that find its line on the card
    starts: bool                      # the line starts with ``finder``
    values: Dict[str, str] = field(default_factory=dict)
    strength: Optional[float] = None
    note: Optional[str] = None        # its Right · Not right key on the card
    said: str = ""                    # how it reads in another's mark


def _norm(text: Any) -> str:
    return " ".join(re.sub(r"[^\w\s']", " ", str(text or "").lower()).split())


def _num(v: Any) -> Optional[float]:
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v)
    if isinstance(v, str) and re.fullmatch(r"\s*\d+(?:\.\d+)?\s*", v):
        return float(v)
    return None


def _quote(text: Any) -> str:
    return (str(text or "")).strip().strip('"“”„«»').strip()


def _ident(item: Dict[str, Any]) -> Optional[Tuple[Tuple, str, bool, str]]:
    """(identity, finder, line starts with it, the field it came from)."""
    name = item.get("name")
    if isinstance(name, str) and name.strip():
        return ("name", _norm(name)), name.strip(), True, "name"
    para = _num(item.get("para"))
    if para is not None:
        return ("para", int(para)), f"¶{int(para)}", True, "para"
    for f in ("line", "quote"):
        q = _quote(item.get(f))
        if q:
            return (f, _norm(q)[:60]), q[:40], False, f
    return None


def notes(res: Dict[str, Any]) -> Dict[Tuple, Note]:
    """What a reading said, by identity: the passage's tone, each item (a
    character, a paragraph, a line) and the notes listed under an item."""
    if res.get("kind") in NOT_COMPARED:
        return {}
    out: Dict[Tuple, Note] = {}
    tone = res.get("tone")
    if isinstance(tone, str) and tone.strip():
        strength = _num(res.get("strength"))
        out[("tone",)] = Note(tone.strip(), False, {"tone": _norm(tone)}, strength, None,
                              _said(res, {"tone": tone.strip()}, strength))
    for i, item in enumerate(res.get("items") or []):
        if not isinstance(item, dict):
            continue
        got = _ident(item)
        if got is None:
            continue
        ident, finder, starts, came = got
        subs: List[Tuple[Tuple, str, Optional[str]]] = []
        for f in LISTS:
            lst = item.get(f)
            if isinstance(lst, dict):
                lst = [lst]
            if not isinstance(lst, list):
                continue
            for j, o in enumerate(lst):
                if not isinstance(o, dict):
                    continue
                q = _quote(o.get("line") or o.get("quote"))
                if q:
                    key = f"{i}.{j}" if (f == "out" and res.get("kind") == ct.VOICE) else (
                        str(i) if f == "out" else None)
                    subs.append((ident + (f, _norm(q)[:60]), q[:40], key))
        values = {f: _norm(item[f]) for f in VALUES
                  if f != came and isinstance(item.get(f), str) and item[f].strip()}
        shown = {f: str(item[f]).strip() for f in VALUES
                 if f != came and isinstance(item.get(f), str) and item[f].strip()}
        strength = _num(item.get("strength"))
        if values or strength is not None or not subs:
            out[ident] = Note(finder, starts, values, strength, str(i),
                              _said(res, shown, strength))
        for sid, sfinder, skey in subs:
            out[sid] = Note(sfinder, False, {}, None, skey, "")
    return out


def _said(res: Dict[str, Any], shown: Dict[str, str], strength: Optional[float]) -> str:
    words = " ".join(v for v in shown.values() if v)
    if strength is not None:
        s = int(strength) if float(strength).is_integer() else strength
        words += f" {s}/5" if res.get("kind") == ct.EMOTION else f" (strength {s})"
    return words.strip()


def _differs(a: Note, b: Note) -> bool:
    for f, v in a.values.items():
        w = b.values.get(f)
        if v and w and v != w:
            return True
    if a.strength is not None and b.strength is not None and abs(a.strength - b.strength) >= 2:
        return True
    return False


@dataclass
class Mark:
    """How one note of a reading stands beside the others' readings."""
    state: str                        # DIFFERS or SAME
    words: str                        # "differs: Gemma 4 says anger 2/5", "two models say"


def short(res: Dict[str, Any]) -> str:
    return res.get("short") or ct.short_name(str(res.get("model", ""))) or "the other model"


def _partial(res: Dict[str, Any]) -> bool:
    return bool(res.get("read"))


def compare(a: Dict[str, Any], b: Dict[str, Any]):
    """(marks for a, marks for b, shared notes [(a's key, b's key)]), each
    marks a dict identity → :class:`Mark`."""
    na, nb = notes(a), notes(b)
    ma: Dict[Tuple, Mark] = {}
    mb: Dict[Tuple, Mark] = {}
    twins: List[Tuple[str, str]] = []
    partial = _partial(a) or _partial(b)      # L.7: one may not have read every word
    for ident in set(na) | set(nb):
        x, y = na.get(ident), nb.get(ident)
        if x is not None and y is not None:
            if _differs(x, y):
                ma[ident] = Mark(DIFFERS, f"differs: {short(b)} says {y.said}".rstrip()
                                 if y.said else "differs")
                mb[ident] = Mark(DIFFERS, f"differs: {short(a)} says {x.said}".rstrip()
                                 if x.said else "differs")
            else:
                ma[ident] = mb[ident] = Mark(SAME, "two models say")
                if x.note is not None and y.note is not None:
                    twins.append((x.note, y.note))
        elif not partial:
            if x is not None:
                ma[ident] = Mark(DIFFERS, f"differs: {short(b)} did not note this")
            else:
                mb[ident] = Mark(DIFFERS, f"differs: {short(a)} did not note this")
    return ma, mb, twins


def _mark(first: Dict[str, Any], rest: List[Dict[str, Any]]) -> None:
    """Put each reading's marks (``_marks``: [(Note, Mark)]) and shared
    notes (``_twins``: note → [(other reading, its note)]) on it."""
    first_notes = notes(first)
    combined: Dict[Tuple, List[Mark]] = {}
    first.setdefault("_twins", {})
    for other in rest:
        ma, mb, twins = compare(first, other)
        other_notes = notes(other)
        other["_marks"] = [(other_notes[i], m) for i, m in mb.items() if i in other_notes]
        other["_twins"] = {}
        for x, y in twins:
            first["_twins"].setdefault(x, []).append((other, y))
            other["_twins"].setdefault(y, []).append((first, x))
        for ident, m in ma.items():
            combined.setdefault(ident, []).append(m)
    marks = []
    for ident, ms in combined.items():
        if ident not in first_notes:
            continue
        differs = [m for m in ms if m.state == DIFFERS]
        if differs:
            marks.append((first_notes[ident], differs[0]))
        else:
            n = len(ms) + 1
            marks.append((first_notes[ident], Mark(SAME, f"{NUMBERS.get(n, n)} models say")))
    first["_marks"] = marks


# ── What a second reading stores ───────────────────────────────────────

def extras(llm: Any) -> Dict[str, Any]:
    """Stored with a second reading only: it was asked for this way, and
    its model's prompt size (L.3), which decides which is shown first."""
    try:
        from src.ai import model_profile
        size = model_profile.size(llm)
    except Exception:
        size = "standard"
    return {"second": True, "size": size}


ERROR_LEAD = "Error generating text:"


def plain_errors(llm: Any) -> Any:
    """A client that answers a failure with "Error generating text: …" (a
    server with no stand-in, L.7's "too long") raises it instead, so the
    second reading fails with that sentence and not as an unreadable
    answer. The client stays itself (``isinstance`` and its size still
    read it)."""
    gen = getattr(llm, "generate_text", None)
    if gen is None:
        return llm

    def generate_text(*args, **kwargs):
        reply = gen(*args, **kwargs)
        if isinstance(reply, str) and reply.startswith(ERROR_LEAD):
            raise RuntimeError(reply[len(ERROR_LEAD):].strip() or "no answer")
        return reply
    try:
        llm.generate_text = generate_text
    except Exception:
        pass
    return llm
