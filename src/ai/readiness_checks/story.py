"""The story's major issues: character disconnects, plot jumps, continuity.

A model reads each chapter once for all three (``story_read``); every
finding quotes the chapter. Each chapter is read against the book's style
sheet (``story_ledger``): the facts recorded from the chapters before it.
Without a model they are "needs a model": no scan can honestly stand in
for reading the story.
"""

from src.ai.readiness import CheckContext, CheckOutput, Item, check


def _read(ctx: CheckContext):
    """The model's findings for this chapter (one request, shared by the
    three checks); None without a model."""
    if ctx.llm is None:
        return None

    def make():
        from src.ai import story_read
        compact = False
        try:
            from src.ai.chapter_analysis_agent import is_local_llm
            compact = bool(is_local_llm(ctx.llm))
        except Exception:
            pass
        try:
            from src.ai import story_ledger
            from src.ai.readiness import text_hash
            ledger = story_ledger.for_book(ctx.book)
            shown = ledger.shown(ctx.chapter, ctx.text, compact)
            from src.ai import canon_across                  # G.12: [] for one manuscript
            other = canon_across.facts_for(ctx.project, ctx.scope, ctx.chapter, ctx.text,
                                           compact)
            found = story_read.read_chapter(ctx.llm, ctx.project, ctx.chapter, ctx.text,
                                            ctx.book, compact, ledger=shown,
                                            **({"other": other} if other else {}))
            found["_sheet"] = len(shown)
            if other:
                found["_other"] = len(other)
            ledger.record(ctx.chapter, ctx.text, text_hash(ctx.text), found.get("facts", []))
            return found
        except Exception as e:                    # the same failure for all three checks
            return e
    found = ctx._lazy("story_read", make)
    if isinstance(found, Exception):
        raise found
    return found


def _sheet_key(ctx: CheckContext) -> str:
    """Part of the cache key: the earlier facts this chapter is read against."""
    try:
        from src.ai import story_ledger
        return story_ledger.for_book(ctx.book).shown_key(ctx.chapter, ctx.text)
    except Exception:
        return ""


def _output(ctx: CheckContext, kind: str, nothing: str) -> CheckOutput:
    found = _read(ctx)
    if found is None:
        return CheckOutput(message="Needs the model to read the chapter.")
    from src.ai.story_read import as_query
    items, notes = [], []
    for f in found[kind]:
        item = Item(start=f["start"], end=f["end"], text=f["quote"][:200],
                    reason=as_query(kind, f),
                    kind=kind, key=f"{kind}:{f['quote'][:60].lower()}", verdict="problem",
                    paragraph=ctx.paragraph_of(f["start"]))
        if f.get("other"):                       # G.12: against another format: a note
            from src.ai import canon_across
            from src.data import answer_scores
            notes.append(canon_across.as_note(item, f, answer_scores.model_name(ctx.llm)))
        else:
            items.append(item)
    note = ""
    if found.get("_read_words", 0) < found.get("_total_words", 0):
        note = (f" The model read the first {found['_read_words']:,} of "
                f"{found['_total_words']:,} words.")
    if kind == "continuity" and found.get("_sheet"):
        note += f" Read against {found['_sheet']} facts recorded from earlier chapters."
    if kind == "continuity" and found.get("_other"):
        n = found["_other"]
        from src.ai import canon_across                  # G.16: "the earlier books" in a series
        note += (f" Also read against {n} fact{'s' if n != 1 else ''} from "
                 f"{canon_across.against_words(ctx.project, ctx.scope)}"
                 + (f": {len(notes)} noted below, not counted." if notes
                    else ": none told differently."))
    return CheckOutput(items=items, measure=float(len(items)),
                       message=(nothing if not items else "") + note, notes=notes)


@check(name="character_disconnects", stage="scene", label="Character disconnects",
       tier="major", needs_model=True, judge=False, version=2, weight=95, depends=_sheet_key,
       description="A character does, says or knows something that contradicts what the "
                   "specific thing the text or their record established, with no reason "
                   "shown. A model reads the chapter against your character records; each "
                   "finding quotes both passages and asks which you intend.")
def character_disconnects(ctx: CheckContext) -> CheckOutput:
    return _output(ctx, "character", "No character acts against what's been established.")


@check(name="plot_jumps", stage="structure", label="Plot jumps", tier="major",
       needs_model=True, judge=False, version=2, weight=95, depends=_sheet_key,
       description="A break in time, in cause and effect, or in whom we follow, that the "
                   "text gives no way to bridge. A marked scene break, a gap the reader can "
                   "fill, or a change of place alone is not a jump.")
def plot_jumps(ctx: CheckContext) -> CheckOutput:
    return _output(ctx, "jump", "No unbridged jumps.")


def _continuity_key(ctx: CheckContext) -> str:
    """The style sheet, and (F.9) a true story's dated timeline: "" for any
    other project, so a Novel's key is as before."""
    from src.data import people_timeline
    return _sheet_key(ctx) + people_timeline.fingerprint(ctx.project)


@check(name="continuity", stage="scene", label="Continuity", tier="major",
       needs_model=True, judge=False, version=2, weight=95, depends=_continuity_key,
       description="A fact that contradicts an earlier one: an object, an injury, a name, a "
                   "date, the time of day, who is present, who knows what. Read against "
                   "the chapter, the previous chapter's ending, your character records, "
                   "your story decisions, and the style sheet: the facts recorded from "
                   "every earlier chapter.")
def continuity(ctx: CheckContext) -> CheckOutput:
    out = _output(ctx, "continuity", "No contradictions found.")
    return _against_timeline(ctx, out)


def _against_timeline(ctx: CheckContext, out: CheckOutput) -> CheckOutput:
    """F.9: a true story's chapter read against its timeline (no model): a
    date or an order the text tells differently. Nothing for any other
    project, or while the check is below its target."""
    from src.data import people_timeline
    from src.utils import timeline_checks as tc
    events = people_timeline.dated_events(ctx.project)
    if not events or not tc.meets():
        return out
    found = tc.find(ctx.text, events)
    items = [Item(start=c.start, end=c.end, text=c.quote[:200], reason=c.message,
                  kind="continuity", key=f"timeline:{c.quote[:60].lower()}",
                  verdict="problem", paragraph=ctx.paragraph_of(c.start))
             for c in found]
    n = len(events)
    note = (f" Read against your timeline ({n} dated event{'s' if n != 1 else ''}): "
            + (f"{len(items)} told differently." if items else "nothing told differently."))
    message = out.message or ""
    if items and message.startswith("No contradictions found."):
        message = message[len("No contradictions found."):]
    return CheckOutput(items=list(out.items) + items,
                       measure=float(len(out.items) + len(items)),
                       message=(message.strip() + note).strip(), status=out.status,
                       notes=list(out.notes))
