"""Every new text of phase B, in one place (piece B.3; subproject_studios.md,
*The words*), as J.2's are in ``subproject_words``.

A part is named in the open subproject's own words (``project_kind.say``:
"chapter", "episode", "video"); a subproject's name is shown as the writer
gave it. A card is what the Studio's own controls call a scene ("scene
card"). Nothing here is stored.
"""

from __future__ import annotations

from typing import Any, Optional

# ── The quiet line at the top of the Studio (B.3) ──────────────────────

SHARES = "{name} shares {first}'s Studio."
GIVE = "Give it a Studio of its own…"
OWN_EMPTY = "{name}'s Studio. Its cards are its own."

# ── Whose Studio, on the Studio's status line (B.3) ────────────────────

WHOSE_OWN = "{name}'s Studio"
WHOSE_SHARED = "Shared with {first}"

# ── Give it a Studio of its own: the box and the status bar (B.3) ─────

GIVE_TITLE = "A Studio of its own"
GIVE_YES = "Give it its own"
GIVE_GO = ("{name} will have a Studio of its own. {moving} tied to its {parts} {go} with it; "
           "{staying} in {first}'s Studio.")
GIVE_NOTHING = ("{name} will have a Studio of its own, empty to start: no scene card or "
                "deck is tied to its {parts}. {Staying} in {first}'s Studio.")
GIVE_BACK = " The look it had before comes back with it."
GIVE_FILES = " No file is moved, copied or renamed."
GIVE_LINES = (" {lines} between a card that goes and one that stays will no longer be "
              "drawn; each is kept and drawn again if its cards come together.")
GIVEN = "{name} has a Studio of its own."
UNDONE = "{name} shares {first}'s Studio again."

# ── A card's text from any subproject (B.4) ────────────────────────────

ADAPTED_FROM = "Adapted from"                 # a heading in Pull from chapter's list
IN_OTHER = "{name} › {part}"                  # a part named with its subproject
THEIRS = "This text is {name}'s."
OPEN_IN = "Open in {name}"
OPEN_IN_TIP = ("Open in {name}: switches to {name} with this {part} open, to change "
               "its text there.")


def _plural(n: int, one: str, many: str) -> str:
    return f"{n} {one if n == 1 else many}"


def cards_word(n: int) -> str:
    return _plural(n, "scene card", "scene cards")


def decks_word(n: int) -> str:
    return _plural(n, "deck", "decks")


def lines_word(n: int) -> str:
    return _plural(n, "line", "lines")


def say(project: Any, text: str) -> str:
    """``text`` in the open subproject's words ("chapters" as "episodes")."""
    try:
        from src.models import project_kind as pk
        return pk.say(project, text)
    except Exception:                            # noqa: BLE001 — a label never breaks a screen
        return text


def first_name(project: Any) -> str:
    """The first subproject's name (the main manuscript's title)."""
    try:
        from src.ui import subproject_words as sw
        return project.scope_label(None) or sw.say(sw.MAIN, project)
    except Exception:                            # noqa: BLE001
        return ""


def name_of(project: Any, scope: Optional[str]) -> str:
    if scope in (None, "", "main"):
        return first_name(project)
    try:
        return project.scope_label(scope) or ""
    except Exception:                            # noqa: BLE001
        return ""


def moving(cards: int, decks: int) -> str:
    """"3 scene cards and 1 deck" (the decks left out when there are none)."""
    if decks and not cards:
        return decks_word(decks)
    if decks:
        return f"{cards_word(cards)} and {decks_word(decks)}"
    return cards_word(cards)


def go(cards: int, decks: int) -> str:
    return "goes" if cards + decks == 1 else "go"


def staying(cards: int) -> str:
    """"the other 4 scene cards stay" / "no other scene card stays"."""
    if cards == 0:
        return "no other scene card stays"
    return f"the other {cards_word(cards)} {'stays' if cards == 1 else 'stay'}"


def give_text(project: Any, name: str, first: str, cards: int, decks: int, stay: int,
              lines: int, look_back: bool = False) -> str:
    """The box's sentence: what goes, what stays, that no file moves, and
    how many lines will no longer be drawn."""
    parts = say(project, "chapters")
    rest = staying(stay)
    if cards or decks:
        text = GIVE_GO.format(name=name, moving=moving(cards, decks), parts=parts,
                              go=go(cards, decks), staying=rest, first=first)
    else:
        text = GIVE_NOTHING.format(name=name, parts=parts, Staying=rest[:1].upper() + rest[1:],
                                   first=first)
    if look_back:
        text += GIVE_BACK
    text += GIVE_FILES
    if lines:
        text += GIVE_LINES.format(lines=lines_word(lines).capitalize())
    return text


# ── The offer of a video series and its preview (B.6) ─────────────────

OFFER = "These cards can become a video series of their own."
OFFER_MAKE = "Make a video series…"               # the line's link; stays whole when narrow
OFFER_NOT_NOW = "Not now"
OFFER_ENTRY = "Make a video series from these cards…"   # under More ▾ and the Board's "+"
OFFER_ENTRY_TIP = ("Make a video series from these cards: a new Video series subproject with "
                   "a video for each {chapter} that has cards, the cards moved under them. "
                   "You see what will happen first.")
OFFER_NOT_NOW_TIP = ("Not now: hides this line for this project. {entry} stays under More ▾ "
                     "(the Board's “+”).")

SERIES_TITLE = "Make a video series"
SERIES_NAME = "Name"
SERIES_NAME_TIP = "The new subproject's name (you can rename it later too)"
SERIES_NAME_TAKEN = "“{name}” is already used in this project. Pick another name."
SERIES_NAME_EMPTY = "Give the video series a name."
SERIES_LIST_TIP = "Ticked: its cards move to the video series. Untick to leave them where they are."
SERIES_PART = "{part} · {what}"                    # "3. Low Water · 6 cards, 1 deck"
SERIES_LOOSE = "Cards tied to no {chapter} · {n}"
SERIES_YES = "Make the video series"
SERIES_YES_TIP = "Make the video series: what is ticked, as said above. It can be undone."
SERIES_CANCEL_TIP = "Cancel: nothing is made and nothing is changed"

# What stays where it is (``studio_series.NotOffered`` reasons), not tickable.
STAYS_PART_VIDEO = "{videos} added to {their} own {chapters} {stay} where {they} {are}"
STAYS_SUBPROJECT_VIDEO = "{videos} added to a subproject as its own {stay} where {they} {are}"
STAYS_PROJECT_VIDEO = "{videos} added to the project as its own {stay} where {they} {are}"
STAYS_IN_SERIES = "{cards} already in a video series {stay} where {they} {are}"

# The paragraph of what will happen, from the plan.
WILL_NEW = "A new Video series, <i>{name}</i>, with {videos}."
WILL_NEW_NONE = "A new Video series, <i>{name}</i>, with no videos yet."
WILL_NAMED = " Each is named after its {chapter} and marked Adapted from it."
WILL_NAMED_ONE = " It is named after its {chapter} and marked Adapted from it."
WILL_MOVE = " {what} {move} under {their} videos."
WILL_LOOSE = " {cards} tied to no {chapter} {go} into its Studio."
WILL_NOT = (" No script is written. No file is moved or copied. Your {chapters} are not "
            "changed.")
WILL_LINES = " {lines} between cards will not be drawn afterwards; {kept}."
WILL_NOTHING = "Nothing is ticked: tick a {chapter} or the cards tied to none."

MADE = "Made “{name}”: {videos}, {cards}"
OPEN_IT = "Open it"
OPEN_IT_TIP = "Open it: switches to {name}, on its Studio"
NOT_MADE = "Nothing was made: {why} The project is as it was."
UNDO_TITLE = "Undo the video series"
UNDO_UNTIL_SAVE = ("The video series “{name}” stays: the project was saved since it was made, "
                   "and Undo is offered only until the next save.")


def videos_word(n: int) -> str:
    return _plural(n, "video", "videos")


def plain_cards_word(n: int) -> str:
    """"6 cards" (the offer's own word, as the brief writes it)."""
    return _plural(n, "card", "cards")


def part_what(cards: int, decks: int) -> str:
    """"6 cards, 1 deck" (no decks: "6 cards")."""
    text = plain_cards_word(cards)
    return f"{text}, {decks_word(decks)}" if decks else text


def stays(template: str, n: int, chapters: str = "chapters", chapter: str = "chapter") -> str:
    """One sentence of what stays where it is; ``chapters`` and ``chapter``
    are the part word in the open subproject's words (given, so a name is
    never reworded)."""
    one = n == 1
    return template.format(videos=_plural(n, "video", "videos"), cards=plain_cards_word(n),
                           chapters=chapter if one else chapters,
                           their="its" if one else "their", stay="stays" if one else "stay",
                           they="it" if one else "they", are="is" if one else "are")


# ── Bring in… : cards brought in as a copy (B.7) ──────────────────────

BRING_IN = "Bring in…"                     # the Studio's one new tool
BRING_IN_TIP = ("Bring in…: copy scene cards from another subproject's Studio into this one. "
                "Their cards stay as they are.")
BRING_TITLE = "Bring in scene cards"
BRING_FROM = "From"
BRING_FROM_TIP = "The other subprojects whose Studio has scene cards"
BRING_ALL = "All"
BRING_LIST_TIP = "Ticked: a copy of the card is made in this Studio."
BRING_LOOSE = "Tied to no {chapter}"
BRING_CARD = "{name} · {length}"
BRING_UNDER = "Put them under"
BRING_UNDER_TIP = "Which of this subproject's {chapters} the copies are tied to"
BRING_NO_PART = "No {chapter}"
BRING_SHARED = "Copies are yours to change. Their files are shared with {name} until you change one."
BRING_NONE = "No other subproject has scene cards yet."
BRING_COPY = "Copy"
BRING_COPY_TIP = ("Copy: new cards in this Studio, yours to change. {name}'s cards stay as they "
                  "are. It can be undone until you save.")
BRING_CANCEL_TIP = "Cancel: nothing is copied and nothing is changed"
NOT_COPIED = "Nothing was copied: {why}"

COPIED = "Copied {cards} from {name}"       # the status bar, with Undo
COPIED_FROM = "Copied from {name}"          # the end of a copy's tooltip
COPIES_UNDONE = "The {cards} copied from {name} were taken away. No file was deleted."


# ── Bring in… : cards linked (B.8) ────────────────────────────────────

LINKED_HEAD = "From {name}"                 # the strip's group, and a linked card's chip
LINKED_TIP = ("From {name}: read-only here, it follows {name}'s changes. Right-click: Open in "
              "{name}, Copy it here, Remove the link.")
LINKED_NOTE = "From {name} · read-only here. It follows {name}'s changes."   # the inspector
LINKED_PANEL_TITLE = "Linked cards"         # the Board's side panel
LINKED_PANEL = "From {name} · {cards}"      # "From The Storm · 6 cards"
LINKED_PANEL_TIP = "Click to choose one of {name}'s linked cards (shown in the Studio view)."
COPY_HERE = "Copy it here"
COPY_HERE_TIP = "Copy it here: a copy of this card in this Studio, yours to change."
REMOVE_LINK = "Remove the link"
REMOVE_LINK_TIP = "Remove the link: no card and no file is deleted; they stay {name}'s."
REMOVE_TITLE = "Remove the link"
REMOVE_ALL = ("This removes the whole link to {name}'s cards: the {cards} linked now, and new "
              "ones as {name} makes them. No card and no file is deleted; they stay {name}'s.")
REMOVE_ONE = ("This removes the link to “{card}” only. No card and no file is deleted; it "
              "stays {name}'s.")
REMOVE_GONE = ("This removes the link to the {cards} {name} no longer has. No card and no file "
               "is deleted.")
REMOVE_DROPPED = ("This removes the link to {name}'s cards, which are no longer in its Studio. "
                  "No card and no file is deleted.")
REMOVED = "The link to {name}'s cards was removed. No card or file was deleted."
GONE_LINE = "{cards} no longer in {name}"            # "1 linked card is no longer in The Storm"
GONE_DROPPED = "Cards linked from {name} are no longer in its Studio"

LINK_CHOICE = "Link"
LINK_CHOICE_TIP = "They stay {name}'s and follow its changes"
COPY_CHOICE = "Copy"
COPY_CHOICE_TIP = "Yours to change"
LINK_ALL_NEW = "All of its cards, and new ones as they are made"
LINK_LINE = ("Linked cards stay {name}'s: read-only here, they follow its changes and can be "
             "used in this subproject's videos.")
BRING_LINK = "Link"
BRING_LINK_TIP = ("Link: {name}'s cards shown in this Studio, read-only, following its "
                  "changes. Nothing is copied. It can be undone until you save.")
NOT_LINKED = "Nothing was linked: {why}"
LINKED = "Linked {cards} from {name}"                # the status bar, with Undo
LINKED_ALL = "Linked all of {name}'s cards"
LINKS_UNDONE = "The link to {name}'s cards was taken away. No card or file was deleted."

DECK_ADD = "＋ Card…"                                 # the deck editor, where a link exists
DECK_ADD_TIP = ("Add a scene card as a segment: one of this Studio's, or one linked from "
                "another subproject.")
DECK_OWN = "This Studio's"


def gone_words(n: int) -> str:
    """"1 linked card is" / "2 linked cards are"."""
    return f"{n} linked card is" if n == 1 else f"{n} linked cards are"
