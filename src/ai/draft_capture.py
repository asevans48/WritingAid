"""Drafts kept as training data (piece A.26, 4 Dec; no model).

Only while data collection is on (``rephrase_database.is_collection_enabled``),
and only on this computer, in the ratings store the Training window already
exports from. Nothing is rated for the writer: every row is "neutral"
until the writer rates it (:func:`rate`); the checks' figures are kept
beside the rating in the row's notes, never in place of it.

For each beat of a finished draft (:func:`capture`):

* **the accepted beat**: the exact request the model got → what was
  accepted, marked ``how`` (``app``, ``chosen``, ``assembled``, ``edited``,
  ``written``); source ``long_form``;
* **each version not chosen**: the same request → that version, a "not
  this" row (not accepted);
* **each failed try**: the same request → a version the checks rejected,
  a "do not write this" row (not accepted), paired with the kept one in
  ``dpo_pairs`` once the writer rates the kept one well;
* **the writer's revision** (:func:`pick_up`, at save): the same request
  → the beat as the writer left it, one row a beat, updated in place;
  source ``draft_revision``, the only one of these counted as the
  writer's voice. A beat the writer deleted is marked rejected.

Private terms are redacted in the request and the answer before a row is
stored. A model's unedited prose is never counted as the writer's voice:
``long_form`` is outside ``USER_VOICE_SOURCES``.

The notes carry ``draft=1`` and ``key=value`` pairs: ``kind`` (accepted,
not_chosen, failed, revision), ``how``, ``beat``, ``chapter``, ``session``,
``distance``, ``fixes``, ``revisions``, ``model``, ``tier``, ``pov``,
``measured`` and ``revised`` (1 on a writer's revision). The export's two
filters read them (``max_voice_distance``, ``only_revised``).
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Sequence

SOURCE_DRAFT_REVISION = "draft_revision"


def _s(x: Any) -> str:
    return " ".join(str(x or "").split()).strip()


def enabled() -> bool:
    from src.data import rephrase_database as rd
    return rd.is_collection_enabled()


def _db(db: Any = None) -> Any:
    if db is not None:
        return db
    from src.data.rephrase_database import get_rephrase_database
    return get_rephrase_database()


def _notes(**kv: Any) -> str:
    out = ["draft=1"]
    for k, v in kv.items():
        if v is None or v == "":
            continue
        if isinstance(v, float):
            if v != v:
                continue
            v = f"{v:.3f}"
        out.append(f"{k}={_s(v)}")
    return " ".join(out)


def _redact(project: Any, text: str) -> str:
    from src.ai import privacy
    terms = privacy.terms(project) if project is not None else []
    return privacy.redact(text or "", terms) if terms else (text or "")


def _genre(project: Any) -> str:
    pp = getattr(project, "prose_profile", None)
    return _s(getattr(pp, "genre", "") or getattr(project, "genre", ""))


def capture(project: Any, chapter: Any, session: Any, report: Any, *, model: str = "",
            tier: str = "", system_prompt: str = "", db: Any = None, force: bool = False) -> int:
    """Keep the finished draft's rows. Returns how many were kept (0 with
    collection off). The accepted rows' ids are kept in the session, so the
    writer's revision and the rating find them."""
    if not (force or enabled()):
        return 0
    db = _db(db)
    pp = getattr(project, "project_path", "") or ""
    pov = _s(getattr(getattr(chapter, "planning", None), "pov_character", ""))
    genre = _genre(project)
    kept = 0
    ids: Dict[str, Any] = dict((session.running or {}).get("capture") or {})
    drafts = {int(d.get("beat", -1)): d for d in session.drafts or []}
    for done in getattr(report, "done", None) or []:
        rec = drafts.get(done.index, {})
        versions = list(getattr(done, "versions", None) or [])
        requests = rec.get("requests") or [getattr(v, "request", "") for v in versions]
        request = next((r for r in requests if r), "")
        if not request:
            continue
        req = _redact(project, request)
        best = min(versions, key=lambda v: v.rank()) if versions else None
        common = dict(beat=done.index + 1, chapter=getattr(chapter, "id", ""),
                      session=getattr(session, "id", ""), model=model, tier=tier, pov=pov)
        rid = db.log(req, _redact(project, done.text), source_type="long_form",
                     genre=genre, project_path=pp, accepted=True, rating="neutral",
                     system_prompt=system_prompt,
                     notes=_notes(kind="accepted", how=done.how,
                                  distance=getattr(best, "distance", float("nan")),
                                  fixes=len([f for f in done.notes
                                             if getattr(f, "weight", "") == "fix"]),
                                  revisions=getattr(best, "revisions", 0),
                                  measured=int(getattr(best, "distance", float("nan"))
                                               == getattr(best, "distance", 0.0)),
                                  **common))
        if rid:
            kept += 1
            ids[str(done.index)] = {"accepted": rid, "request": req, "text": done.text}
        for v in versions:
            if _s(v.text) and _s(v.text) != _s(done.text):
                if db.log(_redact(project, v.request or request), _redact(project, v.text),
                          source_type="long_form", genre=genre, project_path=pp,
                          accepted=False, rating="neutral", system_prompt=system_prompt,
                          notes=_notes(kind="not_chosen", distance=v.distance, fixes=v.fixes,
                                       **common)):
                    kept += 1
            for failed in v.failed:
                if _s(failed) and _s(failed) != _s(done.text):
                    if db.log(_redact(project, v.request or request), _redact(project, failed),
                              source_type="long_form", genre=genre, project_path=pp,
                              accepted=False, rating="neutral", system_prompt=system_prompt,
                              notes=_notes(kind="failed", **common)):
                        kept += 1
    session.running = dict(session.running or {}, capture=ids)
    return kept


def rate(session: Any, rating: str, beat: Optional[int] = None, db: Any = None) -> int:
    """The writer's rating ("Excellent · Good · Poor · Bad"), for the whole
    draft or one beat. Returns the rows rated."""
    db = _db(db)
    ids = (session.running or {}).get("capture") or {}
    n = 0
    for k, v in ids.items():
        if beat is not None and int(k) != beat:
            continue
        if db.update_rating(int(v["accepted"]), rating.lower()):
            n += 1
    return n


# ── The writer's revision, picked up at save ───────────────────────────

def _paras(text: str) -> List[str]:
    return [p.strip() for p in re.split(r"\n\s*\n", text or "") if p.strip()]


def _region(chapter_text: str, beat_text: str) -> str:
    """The run of the chapter's paragraphs that best matches the beat."""
    from src.ai.beat_choice import changed_share
    paras = _paras(chapter_text)
    beat = _paras(beat_text)
    if not paras or not beat:
        return ""
    # Anchor on the paragraph nearest the beat's first and last.
    def nearest(p: str) -> tuple:
        scores = [(changed_share(p, q), i) for i, q in enumerate(paras)]
        return min(scores)
    s1, i = nearest(beat[0])
    s2, j = nearest(beat[-1])
    if s1 > 0.75 and s2 > 0.75:
        return ""
    if j < i:
        i, j = (i, i) if s1 <= s2 else (j, j)
    return "\n\n".join(paras[i:j + 1])


def pick_up(project: Any, *, db: Any = None, force: bool = False) -> int:
    """At save: each drafted beat whose text the writer has changed gets
    its revision row, written or updated in place (one a beat); a beat
    deleted is marked rejected. Returns the rows written or changed.
    Never raises: a save must not fail for this."""
    try:
        if not (force or enabled()):
            return 0
        return _pick_up(project, db)
    except Exception as e:                                  # noqa: BLE001
        print(f"[draft capture] revisions not picked up: {e}")
        return 0


def _pick_up(project: Any, db: Any) -> int:
    from src.ai import draft_session
    path = getattr(project, "project_path", "") or ""
    if not path or draft_session.path_for(path) is None or not draft_session.path_for(path).exists():
        return 0
    db = _db(db)
    store = draft_session.Sessions(path)
    if store.unreadable:
        return 0
    chapters = {c.id: c for c in _chapters(project)}
    n = 0
    changed_store = False
    for s in store.sessions:
        ids = (s.running or {}).get("capture") or {}
        ch = chapters.get(s.chapter_id)
        if not ids or ch is None:
            continue
        text = ch.content or ""
        for k, v in ids.items():
            drafted = v.get("text", "")
            if not drafted:
                continue
            if _s(drafted) in _s(text):
                continue                                    # unchanged
            now = _region(text, drafted)
            if not now:
                if not v.get("deleted"):
                    _mark(db, v["accepted"], "deleted=1", accepted=False)
                    v["deleted"] = True
                    n += 1
                    changed_store = True
                continue
            if _s(now) == _s(v.get("revision_text", "")):
                continue
            out = _redact(project, now)
            if v.get("revision"):
                _update(db, v["revision"], out)
            else:
                v["revision"] = db.log(v["request"], out, source_type=SOURCE_DRAFT_REVISION,
                                       genre=_genre(project), project_path=path, accepted=True,
                                       rating="neutral",
                                       notes=_notes(kind="revision", revised=1, beat=int(k) + 1,
                                                    chapter=s.chapter_id, session=s.id))
            v["revision_text"] = now
            n += 1
            changed_store = True
    if changed_store:
        store.save()
    return n


def _chapters(project: Any) -> List[Any]:
    from src.data.drafted_text import _chapters as chs
    return chs(project)


def _update(db: Any, row_id: int, output: str) -> None:
    with db._conn() as c:
        c.execute("UPDATE rephrases SET output_text = ? WHERE id = ?", (output, int(row_id)))


def _mark(db: Any, row_id: int, extra: str, *, accepted: Optional[bool] = None) -> None:
    with db._conn() as c:
        if accepted is None:
            c.execute("UPDATE rephrases SET notes = notes || ' ' || ? WHERE id = ?",
                      (extra, int(row_id)))
        else:
            c.execute("UPDATE rephrases SET notes = notes || ' ' || ?, accepted = ? WHERE id = ?",
                      (extra, 1 if accepted else 0, int(row_id)))


# ── What has been kept ────────────────────────────────────────────────

def counts(project: Any, db: Any = None) -> Dict[str, int]:
    db = _db(db)
    pp = getattr(project, "project_path", "") or ""
    out: Dict[str, int] = {}
    with db._conn() as c:
        rows = c.execute("SELECT notes FROM rephrases WHERE project_path = ? AND notes LIKE "
                         "'draft=1%'", (pp,)).fetchall()
    for (notes,) in rows:
        m = re.search(r"\bkind=(\w+)", notes or "")
        if m:
            out[m.group(1)] = out.get(m.group(1), 0) + 1
    return out


def counts_words(project: Any, db: Any = None) -> str:
    c = counts(project, db)
    if not c:
        return "I have kept nothing from your drafts" + ("" if enabled() else
                                                        " (data collection is off).")
    said = {"accepted": ("beat as accepted", "beats as accepted"),
            "not_chosen": ("version not chosen", "versions not chosen"),
            "failed": ("try the checks rejected", "tries the checks rejected"),
            "revision": ("revision of yours", "revisions of yours")}
    return "Kept from your drafts, on this computer: " + ", ".join(
        f"{n} {said.get(k, (k, k))[0 if n == 1 else 1]}" for k, n in c.items()) + "."


RATING_LINKS = ("Excellent", "Good", "Poor", "Bad")
