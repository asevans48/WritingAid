"""The reader's eye across the book (P.7): one row of marks on the scorecard.

Each chapter's cell shows where a model reader was hooked (▲) and where it
may put the book down (▼), from the Reader's eye reading kept for the
chapter's words as they are now (``reader_eye``). The row never asks a
model itself: the reading is made by "Check the book with the model…" ▸
And read it with a reader's eye, or by the Companion's Reader's eye, and
shown in every tier once kept. One reader's view: information only, never
in the readiness figure; without a reading the cell says it needs a model.

Not the Reader's pull row (8.2's ``reader_pull``, a 1-to-5 score from the
chapter's outline): this row is the places, and how the chapter leaves a
reader.
"""

from src.ai import reader_eye
from src.ai.readiness import CheckContext, CheckOutput, Item, Status, check


def _store(ctx: CheckContext):
    """The kept readings, read once per run."""
    return ctx.book.lazy("reader_eye", lambda: reader_eye._all(ctx.project))


def _depends(ctx: CheckContext) -> str:
    return reader_eye.fingerprint(ctx.project, ctx.chapter.id, ctx.text, _store(ctx))


NEEDS = ("Needs a model: tick “And read it with a reader's eye” in “Check the book with the "
         "model…”, or choose As a reader ▸ Read as a reader in Feedback's More reports ▾.")


def _item(ctx: CheckContext, x: dict, kind: str, reason: str) -> Item:
    start, end = int(x.get("start", -1)), int(x.get("end", -1))
    placed = 0 <= start < end
    quote = str(x.get("quote", "") or "")
    return Item(start=start if placed else 0, end=end if placed else 0, text=quote[:200],
                reason=reason, kind=kind,
                key=f"{kind}:{(quote or str(x.get('why', '')))[:60].lower()}",
                paragraph=ctx.paragraph_of(start) if placed else -1)


@check(name="reader_eye", stage="structure", label="Hooks and drop-offs", counts=False,
       judge=False, version=1, weight=0, display="marks", depends=_depends,
       description="Where a reader is hooked (▲) and where they may put the book down (▼), "
                   "with how the chapter leaves them, as one model reader read it (the "
                   "Reader's eye of Feedback, kept for each chapter). Information only: one "
                   "reader's view, never a prediction of where real readers stop, and "
                   "never counted.")
def reader_eye_row(ctx: CheckContext) -> CheckOutput:
    r = reader_eye.current(ctx.project, ctx.chapter.id, ctx.text, _store(ctx))
    if r is None:
        return CheckOutput(status=Status.NEEDS_MODEL, message=NEEDS)
    items = []
    for x in r.get("hooks") or []:
        if isinstance(x, dict):
            items.append(_item(ctx, x, reader_eye.HOOK,
                               f"A reader is hooked here: {x.get('why', '')}".rstrip(": ")))
    for x in r.get("dips") or []:
        if isinstance(x, dict):
            items.append(_item(ctx, x, reader_eye.DIP,
                               f"A reader may put the book down here: {x.get('why', '')}"
                               .rstrip(": ")))
    hooks = sum(1 for i in items if i.kind == reader_eye.HOOK)
    dips = len(items) - hooks
    day = reader_eye.when(r)
    whose = f"{reader_eye.who(r)}" + (f", {day}" if day else "")
    effect = str(r.get("overall", "") or "").strip()
    message = (f"{hooks} hook{'s' if hooks != 1 else ''}, {dips} drop-off"
               f"{'s' if dips != 1 else ''}."
               + (f" How it leaves a reader: {effect}" if effect else "")
               + f" (One model reader's view: {whose}"
               + (f"; it {r['read']}" if r.get("read") else "") + ".)")
    return CheckOutput(items=items, status=Status.INFO, measure=float(hooks), message=message)
