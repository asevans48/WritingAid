"""What a manuscript is called on its title page, and the compilation's
settings (piece F.14).

* **What to call it.** "A Novel by …" on Publisher Ready's title page (and
  on each part page of a compilation) comes from the manuscript's **call**:
  Novel, Novella, Story, Short Story, Collection, or the writer's own word.
  Stored in the manuscript's part of ``<project>.readiness.json``, beside
  its route (F.0 §4): ``{"manuscripts": {"main": {"route": "agent",
  "call": "Short Story"}}}``. Only a call that differs from today's default
  is stored; with none, the title page says what it said before F.14
  ("Novel" for the main manuscript, "Novella" for a novella).
* **The compilation** (the whole project exported as one): the order of the
  manuscripts, the ones left out, its title and its call, under a top-level
  ``"compilation"`` key of the same file. Nothing is stored until a
  compilation is exported.

No Qt. Never raises to the caller: a problem means the defaults.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from src.data import readiness_state as rs

CALLS = ("Novel", "Novella", "Story", "Short Story", "Collection")
KEY = "call"
COMPILATION = "compilation"
# Common length lines (SFWA's: short story, novelette, novella, novel).
SHORT_STORY_UNDER = 7_500
STORY_UNDER = 17_500
NOVELLA_UNDER = 40_000


def _kind(project: Any) -> str:
    try:
        from src.models import project_kind as pk
        return pk.kind_of(project)
    except Exception:
        return "novel"


def article(word: str) -> str:
    return "An" if (word or "").strip()[:1].lower() in ("a", "e", "i", "o", "u") else "A"


def byline(call: str, author: str = "") -> str:
    """ "A Novella by Ann Writer"; "An Anthology"; "A Novel by …" as before."""
    call = (call or "").strip() or "Novel"
    head = f"{article(call)} {call}"
    return f"{head} by {author}" if author else head


def default_call(project: Any, scope: Optional[str]) -> str:
    """Today's word, before F.14: "Novella" for a novella, else "Novel"."""
    try:
        from src.data import publishing_goal as pg
        return "Novella" if pg.publishing_goal(project, scope).kind == "novella" else "Novel"
    except Exception:
        return "Novel"


def stored_call(project: Any, scope: Optional[str]) -> str:
    try:
        entry = rs.load(project)["manuscripts"].get(rs.scope_key(scope), {})
        value = entry.get(KEY) if isinstance(entry, dict) else None
        return value.strip() if isinstance(value, str) else ""
    except Exception:
        return ""


def call_for(project: Any, scope: Optional[str]) -> str:
    """The word on the manuscript's title page."""
    return stored_call(project, scope) or default_call(project, scope)


def set_call(project: Any, scope: Optional[str], call: str) -> bool:
    """Remember the manuscript's call. Today's default (or nothing) removes
    the stored word, so the file is as it was; an unchanged call writes
    nothing."""
    call = (call or "").strip()
    if call == default_call(project, scope):
        call = ""
    if call == stored_call(project, scope):
        return False

    def change(data):
        entry = rs.manuscript_entry(data, scope)
        if call:
            entry[KEY] = call
        else:
            entry.pop(KEY, None)
    try:
        return rs.update(project, change)
    except Exception as e:
        print(f"[export] title page word not remembered: {e}")
        return False


def options(project: Any) -> List[str]:
    """The words offered: a Novel's five, or the kind's own words (a
    season, a series, the show) with Collection."""
    kind = _kind(project)
    if kind == "novel":
        return list(CALLS)
    out: List[str] = []
    try:
        from src.models import project_kind as pk
        for key in ("manuscript", "novella", "book"):
            w = pk.word(project, key, capital=True)
            if w and w not in out:
                out.append(w)
    except Exception:
        pass
    return out + [w for w in ("Collection",) if w not in out]


def suggest(project: Any, words: int) -> str:
    """The usual word for a length ("" for kinds other than Novel)."""
    if _kind(project) != "novel" or words <= 0:
        return ""
    if words < SHORT_STORY_UNDER:
        return "Short Story"
    if words < STORY_UNDER:
        return "Story"
    if words < NOVELLA_UNDER:
        return "Novella"
    return "Novel"


def default_compilation_call(project: Any) -> str:
    if _kind(project) == "novel":
        return "Collection"
    try:
        from src.models import project_kind as pk
        return pk.word(project, "book", capital=True) or "Collection"
    except Exception:
        return "Collection"


def compilation(project: Any, scopes: List[Optional[str]]) -> Dict[str, Any]:
    """The compilation as last exported: ``order`` (every manuscript, the
    remembered order first, new ones after), ``ticked`` (all but the ones
    left out), ``title`` and ``call``."""
    try:
        saved = rs.load(project).get(COMPILATION)
    except Exception:
        saved = None
    saved = saved if isinstance(saved, dict) else {}
    keys = [rs.scope_key(s) for s in scopes]
    by_key = dict(zip(keys, scopes))
    order = [k for k in (saved.get("order") or []) if k in by_key]
    if not order:                                # G.16: the series' reading order, once set
        try:
            from src.data import book_order
            order = [k for k in (rs.scope_key(s) for s in book_order.order(project))
                     if k in by_key]
        except Exception:
            order = []
    order += [k for k in keys if k not in order]
    left = {k for k in (saved.get("left_out") or []) if isinstance(k, str)}
    title = saved.get("title") if isinstance(saved.get("title"), str) else ""
    call = saved.get("call") if isinstance(saved.get("call"), str) else ""
    return {"order": [by_key[k] for k in order],
            "ticked": [by_key[k] for k in order if k not in left],
            "title": title.strip() or (getattr(project, "name", "") or "").strip(),
            "call": call.strip() or default_compilation_call(project)}


def remember_compilation(project: Any, order: List[Optional[str]],
                         ticked: List[Optional[str]], title: str, call: str) -> bool:
    keys = [rs.scope_key(s) for s in order]
    on = {rs.scope_key(s) for s in ticked}
    value = {"order": keys, "left_out": [k for k in keys if k not in on],
             "title": (title or "").strip(), "call": (call or "").strip()}
    try:
        saved = rs.load(project).get(COMPILATION)
        if saved == value:
            return False
        return rs.update(project, lambda data: data.__setitem__(COMPILATION, value))
    except Exception as e:
        print(f"[export] compilation not remembered: {e}")
        return False
