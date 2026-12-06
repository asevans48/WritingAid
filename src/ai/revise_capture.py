"""A revision kept as training data (piece A.36, 4 Dec; no model).

As A.26 keeps drafts (``draft_capture``): only while data collection is
on, only on this computer, in the ratings store the Training window
exports from; every row "neutral" until the writer rates it; private
terms redacted from the request and the answer before a row is stored.

* :func:`capture`, when a revision lands (``revise_engine.land``): for
  each changed passage, the versions not chosen ("not this", kind
  ``not_chosen``) and those the checks rejected (kind ``failed``), each
  under the exact request the model got. The request of each change is
  kept in the session (``Session.capture``) for :func:`settle`.
* :func:`settle`, when a change is accepted, put back or rewritten: the
  request → the model's words, kind ``revision_change``, ``how`` =
  ``accepted`` (accepted), ``put_back`` (not accepted) or ``rewritten``
  (not accepted as the model wrote it); for a rewrite, the request → the
  writer's words, source ``draft_revision``, one row per change updated
  in place (the only one counted as the writer's voice). A put-back
  change and a rewritten one feed ``draft_habits.record``.

The notes carry ``revision=1`` and ``kind``, ``how``, ``chapter``,
``session``, ``change``, ``model``, ``tier``, ``notes`` (how many notes
the passage answered) and ``fixes``.
"""

from __future__ import annotations

from typing import Any, Dict, Optional

from src.ai.draft_capture import SOURCE_DRAFT_REVISION, _db, _genre, _redact, _s, enabled


def _notes(**kv: Any) -> str:
    out = ["revision=1"]
    for k, v in kv.items():
        if v is None or v == "":
            continue
        if isinstance(v, float):
            if v != v:
                continue
            v = f"{v:.3f}"
        out.append(f"{k}={_s(v)}")
    return " ".join(out)


def _k(s: str) -> str:
    return " ".join((s or "").split()).lower()


def _done_for(change: Any, report: Any) -> Any:
    for d in getattr(report, "changed", None) or []:
        if _k(change.new) and _k(change.new) in _k(d.new):
            return d
    return None


def capture(project: Any, chapter: Any, session: Any, report: Any, *, model: str = "",
            tier: str = "", db: Any = None, force: bool = False) -> int:
    """The landed revision's rows (0 with collection off). Each change's
    request is kept in the session for :func:`settle`."""
    if not (force or enabled()) or session is None:
        return 0
    db = _db(db)
    pp = getattr(project, "project_path", "") or ""
    genre = _genre(project)
    kept = 0
    keep: Dict[str, Any] = dict(getattr(session, "capture", None) or {})
    seen = set()
    for c in session.change_list():
        d = _done_for(c, report)
        chosen = getattr(d, "chosen", None) if d is not None else None
        request = getattr(chosen, "request", "") or ""
        if not request:
            continue
        req = _redact(project, request)
        keep[c.id] = {"request": req, "model": model, "tier": tier,
                      "notes": len(getattr(d.passage, "notes", []) or [])}
        if id(d) in seen:
            continue
        seen.add(id(d))
        common = dict(chapter=getattr(chapter, "id", ""), session=getattr(session, "id", ""),
                      model=model, tier=tier)
        for v in d.versions:
            if v is chosen or not _s(v.text) or _s(v.text) == _s(d.new):
                continue
            kind = "failed" if v.fixes or v.cannot else "not_chosen"
            if db.log(_redact(project, v.request or request), _redact(project, v.text),
                      source_type="long_form", genre=genre, project_path=pp, accepted=False,
                      rating="neutral", notes=_notes(kind=kind, fixes=len(v.fixes), **common)):
                kept += 1
    session.capture = keep
    return kept


def settle(project: Any, session: Any, change: Any, how: Optional[str] = None, *,
           db: Any = None, force: bool = False) -> int:
    """One change decided (``how``: accepted, put_back or rewritten; by
    default read from its state): its row, and the writer's for a
    rewrite. Returns the rows written or updated."""
    if session is None or change is None:
        return 0
    how = how or {"accepted": "accepted", "put_back": "put_back",
                  "rewritten": "rewritten"}.get(getattr(change, "state", ""))
    if how not in ("accepted", "put_back", "rewritten"):
        return 0
    info = dict((getattr(session, "capture", None) or {}).get(change.id) or {})
    if how in ("put_back", "rewritten") and info.get("habit") != how:
        _habits(project, session, change, how)              # once per answer
        info["habit"] = how
        session.capture = dict(session.capture or {}, **{change.id: info})
    if not (force or enabled()) or not info.get("request"):
        return 0
    db = _db(db)
    pp = getattr(project, "project_path", "") or ""
    common = dict(chapter=getattr(session, "chapter_id", ""), session=getattr(session, "id", ""),
                  change=change.id, model=info.get("model", ""), tier=info.get("tier", ""),
                  notes=info.get("notes", 0))
    n = 0
    if info.get("decided") != how:
        rid = info.get("row")
        if rid:
            _drop(db, rid)
        model_words = change.new                   # the model's words (a rewrite keeps them)
        info["row"] = db.log(info["request"], _redact(project, model_words),
                             source_type=info.get("source") or "long_form",   # A.46: rephrase
                             genre=_genre(project), project_path=pp,
                             accepted=(how == "accepted"), rating="neutral",
                             notes=_notes(kind="revision_change", how=how, **common))
        info["decided"] = how
        n += 1
    if how == "rewritten":
        words = _redact(project, change.anchor)
        if info.get("revision"):
            if info.get("revision_text") != words:
                from src.ai.draft_capture import _update
                _update(db, info["revision"], words)
                n += 1
        else:
            info["revision"] = db.log(info["request"], words, source_type=SOURCE_DRAFT_REVISION,
                                      genre=_genre(project), project_path=pp, accepted=True,
                                      rating="neutral",
                                      notes=_notes(kind="revision", revised=1, **common))
            n += 1
        info["revision_text"] = words
    session.capture = dict(session.capture or {}, **{change.id: info})
    return n


def _drop(db: Any, row_id: int) -> None:
    """A change decided again (Undo, then another answer): the old row goes."""
    with db._conn() as c:
        c.execute("DELETE FROM rephrases WHERE id = ?", (int(row_id),))


def _habits(project: Any, session: Any, change: Any, how: str) -> None:
    """A put-back or rewritten change teaches the writer's habits."""
    if how not in ("put_back", "rewritten") or project is None:
        return
    try:
        from src.ai import draft_habits
        writer = change.old if how == "put_back" else change.anchor
        draft_habits.record(project, getattr(session, "chapter_id", ""), "revision",
                            change.new, writer)
    except Exception as e:                                  # noqa: BLE001
        print(f"[revise capture] habits: {e}")


def rate(session: Any, rating: str, db: Any = None) -> int:
    """The writer's rating for the revision's decided changes."""
    db = _db(db)
    n = 0
    for info in (getattr(session, "capture", None) or {}).values():
        if info.get("row") and db.update_rating(int(info["row"]), rating.lower()):
            n += 1
    return n


def counts(session: Any) -> Dict[str, int]:
    out: Dict[str, int] = {}
    for info in (getattr(session, "capture", None) or {}).values():
        k = info.get("decided") or "open"
        out[k] = out.get(k, 0) + 1
    return out

