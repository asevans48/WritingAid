"""Headlines suggested, and a pitch, on screen (piece Z.8): call lines for
the package view (Publish ▸ Publishing ▸ 📦 Article package) and for its
variants part (``title_variants_ui.VariantsPart``).

* **Pitch** is in the package's document list for one part of an article
  kind (never for the whole series), after the article's own documents;
  the list follows the part as Corrections does (G.10).
* **Suggest headlines** is a link in the Headline's "Which to use" lines,
  beside the model's other link. The model's headlines go under the
  writer's own lines (``article_drafts.add_under``); each shows
  "suggested" until the writer uses it or edits it (a mark kept in memory
  only, as the model's other notes on these lines are), and under it what
  it states that the article does not hold.
"""

from __future__ import annotations

import html
from typing import Any, Dict, Set, Tuple

from src.ai import article_drafts as ad
from src.ai import article_package as ap
from src.ai import media_package as mp

SUGGEST = "Suggest headlines"
EMPTY = "The model gave no headlines; the headline is unchanged."


# ── The pitch in the document list ───────────────────────────────────

def offered(view: Any) -> bool:
    """One part of an article kind is shown."""
    project = getattr(view, "project", None)
    scope = getattr(view, "scope", None)
    if project is None or not scope:
        return False
    try:
        if mp.package_kind(project) not in ap.KINDS:
            return False
        from src.data import submission_store as store
        return store.chapter_of(scope) is not None
    except Exception as e:                                  # noqa: BLE001
        print(f"[pitch] {e}")
        return False


def docs(view: Any, base: Tuple[str, ...]) -> Tuple[str, ...]:
    """The package's documents: Pitch at the end, for one part."""
    if offered(view) and ap.PITCH not in base:
        return tuple(base) + (ap.PITCH,)
    return tuple(base)


def sync_picker(view: Any) -> None:
    """The document list follows the part: Pitch added or taken away (no
    signal reaches the store while it changes)."""
    pick = getattr(view, "doc_pick", None)
    if pick is None:
        return
    want = ap.PITCH in view.docs()
    at = pick.findData(ap.PITCH)
    if want == (at >= 0):
        return
    was = view._loading
    view._loading = True
    try:
        if want:
            pick.addItem(ap.LABELS[ap.PITCH], ap.PITCH)
        else:
            pick.removeItem(at)
    finally:
        view._loading = was


# ── Suggest headlines, in the variants part ──────────────────────────

def _marks(part: Any) -> Dict[tuple, Set[str]]:
    got = getattr(part, "suggested", None)
    if got is None:
        got = {}
        part.suggested = got
    return got


def is_suggested(part: Any, var: str) -> bool:
    return var in _marks(part).get(part._key(), set())


def row_extra(part: Any, doc: str, var: str, article: str) -> str:
    """Under a headline's own lines: "suggested by the model" while it is
    one the writer has not used or changed, and what it states that the
    article does not hold (any headline, the writer's too). HTML."""
    if doc != ap.HEADLINE:
        return ""
    bits = []
    if is_suggested(part, var):
        bits.append("suggested by the model")
    missing = ad.not_in_line(var, article)
    if missing:
        bits.append(missing)
    return html.escape(" · ".join(bits), quote=False)


def tail(part: Any, doc: str) -> str:
    """The Suggest link (or "Suggesting…"), for the Headline only."""
    if doc != ap.HEADLINE:
        return ""
    if getattr(part, "suggesting", False):
        return "Suggesting headlines…"
    return f"<a href='suggest'>{SUGGEST}</a>"


def used(part: Any, var: str) -> None:
    """The writer used a suggestion: it is theirs now."""
    _marks(part).get(part._key(), set()).discard(var)


def suggest(part: Any) -> bool:
    """Ask the drafting model for five headlines, in the background; they
    land under the writer's lines. No model: the status line says which
    setting to choose, and nothing changes."""
    v = part.view
    if getattr(part, "suggesting", False) or v.project is None or v.kind != ap.HEADLINE:
        return False
    from src.data import submission_store as store
    from src.ui import submission_package_view as spv
    if not spv.ai_available():
        v._show_status(store.document(v.project, v.scope, v.kind), ad.NO_MODEL)
        return False
    v.flush()
    project, scope, key = v.project, v.scope, part._key()

    def work():
        from src.ai import word_suggest
        return ad.suggest(word_suggest.get_llm(), project, scope)

    def done(result, error):
        part.suggesting = False
        from src.ui.title_variants_ui import sip_gone
        if sip_gone(part):
            return
        landed(part, project, scope, key, result, error)

    part.suggesting = True
    part.refresh()
    from src.ui.background import run_background
    part._suggest_task = run_background(work, done, owner=part, label="headlines")
    return True


def landed(part: Any, project: Any, scope: Any, key: tuple, result: Any, error: Any) -> bool:
    """Put the suggestions under the writer's lines (stored), if the same
    project's Headline is still the one they were asked for."""
    from src.data import submission_store as store
    v = part.view
    if v.project is not project:
        return False
    if error or not result or not result.get("headlines"):
        why = str(error) if error else ""
        if v.scope == scope and v.kind == ap.HEADLINE:
            v._show_status(store.document(project, scope, ap.HEADLINE),
                           ad.NO_MODEL if why == ad.NO_MODEL else
                           (EMPTY if not why or "no headlines" in why else
                            f"The model couldn't answer ({why}); the headline is unchanged."))
        part.refresh()
        return False
    shown = v.scope == scope and v.kind == ap.HEADLINE
    if shown:
        v.flush()                                   # the writer's latest typing first
    from src.data import title_variants as tv
    text = store.text(project, scope, ap.HEADLINE)
    if not text.strip():                            # the template: its title, not its prompt
        text = "\n".join(line for line in
                         ap.TEMPLATES[ap.HEADLINE](mp.part(project, scope)).splitlines()
                         if tv.variants(ap.HEADLINE, line))
    new = ad.add_under(text, result["headlines"])
    if new == text:
        if shown:
            v._show_status(store.document(project, scope, ap.HEADLINE),
                           "The model's headlines are already in the list.")
        return False
    store.set_text(project, scope, ap.HEADLINE, new)
    have = set(tv.variants(ap.HEADLINE, text))
    _marks(part).setdefault(key, set()).update(
        h for h in tv.variants(ap.HEADLINE, new) if h not in have)
    if shown:
        v._load_text()
        v._show_status(store.document(project, scope, ap.HEADLINE),
                       f"{len(set(tv.variants(ap.HEADLINE, new)) - have)} headlines suggested by "
                       f"the model ({result.get('model') or 'model'}), under yours; ✓ Use this "
                       "marks the one the export prints.")
    part.refresh()
    return True
