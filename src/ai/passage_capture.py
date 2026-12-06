"""Work on a passage kept as training data (A.46, 5 Dec; no model).

The rules of A.26 and A.36 (``draft_capture``, ``revise_capture``): only
while data collection is on, only on this computer, in the ratings store
the Training window exports from; every row "neutral" until the writer
rates it; private terms redacted from the request and the answer before
a row is stored; a project that keeps its ratings to itself is not lent
to another (``voice_examples.lent_filter`` reads ``project_path``).

* :func:`shown`, when versions are shown under the reply: each version a
  check dropped, kind ``failed``, under its request.
* :func:`picked`, when the writer answers: the version used, kind
  ``used`` (accepted), and each other shown, ``not_used``.
* :func:`keep_request`, when a change is made in the open draft: its
  request kept in the session (``Session.capture``), so
  ``revise_capture.settle`` writes its row when it is accepted, put back
  or rewritten (the writer's rewrite as ``draft_revision``, their voice).

A rephrasing is kept as ``rephrase``, a revision as ``long_form``. The
notes carry ``passage=1`` and ``kind``, ``work``, ``chapter``, ``label``,
``model``, ``tier`` and ``version``.
"""

from __future__ import annotations

from typing import Any, List, Optional

from src.ai.draft_capture import _db, _genre, _redact, _s, enabled

SOURCE = {"rephrase": "rephrase", "revise": "long_form", "suggest": "rephrase"}


def source_for(kind: str) -> str:
    return SOURCE.get(kind, "long_form")


def _notes(**kv: Any) -> str:
    out = ["passage=1"]
    for k, v in kv.items():
        if v is None or v == "":
            continue
        out.append(f"{k}={_s(v)}")
    return " ".join(out)


def _log(project: Any, db: Any, request: str, text: str, kind: str, *, work: str,
         chapter: Any, label: str, model: str, tier: str, version: int,
         accepted: bool) -> bool:
    if not _s(request) or not _s(text):
        return False
    return bool(db.log(_redact(project, request), _redact(project, text),
                       source_type=source_for(work), genre=_genre(project),
                       project_path=getattr(project, "project_path", "") or "",
                       accepted=accepted, rating="neutral",
                       notes=_notes(kind=kind, work=work, chapter=getattr(chapter, "id", ""),
                                    label=label.replace(" ", "_"), model=model, tier=tier,
                                    version=version)))


def shown(project: Any, chapter: Any, result: Any, *, label: str = "", model: str = "",
          tier: str = "", db: Any = None, force: bool = False) -> int:
    """The versions the checks dropped, as ``failed`` rows (0 with
    collection off)."""
    if not (force or enabled()) or result is None or getattr(result, "refused", ""):
        return 0
    db = _db(db)
    n = 0
    for i, v in enumerate(getattr(result, "dropped", None) or [], 1):
        if _log(project, db, v.request or result.request, v.text, "failed", work=result.kind,
                chapter=chapter, label=label, model=model, tier=tier, version=i,
                accepted=False):
            n += 1
    return n


def picked(project: Any, chapter: Any, result: Any, used: Optional[int], *, label: str = "",
           model: str = "", tier: str = "", db: Any = None, force: bool = False) -> int:
    """The writer's answer: version ``used`` (None: none of them) ``used``,
    every other shown ``not_used``. Once per result."""
    if not (force or enabled()) or result is None or getattr(result, "_picked", False):
        return 0
    result._picked = True
    db = _db(db)
    n = 0
    for i, v in enumerate(getattr(result, "versions", None) or []):
        kind = "used" if i == used else "not_used"
        if _log(project, db, v.request or result.request, v.text, kind, work=result.kind,
                chapter=chapter, label=label, model=model, tier=tier, version=i + 1,
                accepted=i == used):
            n += 1
    return n


def keep_request(session: Any, change_ids: List[str], request: str, project: Any, *,
                 work: str = "revise", model: str = "", tier: str = "",
                 force: bool = False) -> int:
    """Each change's request kept in its session for ``revise_capture.settle``
    (nothing with collection off, so the file holds no request then)."""
    if not (force or enabled()) or session is None or not _s(request):
        return 0
    keep = dict(getattr(session, "capture", None) or {})
    req = _redact(project, request)
    for cid in change_ids:
        keep[cid] = {"request": req, "model": model, "tier": tier, "notes": 1,
                     "source": source_for(work)}
    session.capture = keep
    return len(change_ids)
