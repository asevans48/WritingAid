"""Every new text of phase PC (points_of_change.md, *Words*), in one place.

The words that name a part ("chapter", "episode", "article") are never
written here: they come from ``project_kind.word`` inside
``as_manuscript`` for the scope named (``prose_scope.label``). PC.1 starts
this module with the words of Prose Profile's whole; PC.2 adds the rest.
No Qt.
"""

from __future__ import annotations

# Prose Profile: the column beside the open part ("Against your voice").
WHOLE_MANUSCRIPT = "Your whole manuscript"     # a project with one manuscript, as before
THIS_SUBPROJECT = "This subproject"            # a project with subprojects (PC.1)

# What a scope is called when it is not a named thing.
WHOLE_PROJECT = "The whole project"

# A part whose file is there in the project but cannot be read: never
# counted as empty (rule 15).
COULD_NOT_READ = "could not be read"

# The Length row of a whole: the parts' lengths added (no target: a target
# is for one part).
ADDED_UP = "the parts' lengths added"


# PC.2: Measuring ▾, the breadcrumb, the tables, the quiet line.
MEASURING = "Measuring"
MEASURING_TIP = ("What Prose Profile measures: the part open in Write (as before), the "
                 "whole project, a subproject as a whole, or one part. Measured in the "
                 "background, part by part; nothing is saved in your project.")
OPEN_PART = "The part open in Write"
INDENT = "      "                               # a part under its subproject in the list
MEASURING_NOW = "Measuring…"
SO_FAR = "(so far)"
STOP = "Stop"
STOP_TIP = "Stop measuring: the figures so far stay, marked as so far."
BY_SUB = "By subproject"
BY_PART = "By part"
TABLE_TIP = "Click a row to measure it on its own."
CRUMB_TIP = "Click a step to go back up to it."
COL_NAME, COL_KIND, COL_LENGTH = "Name", "Kind", "Length"
COL_SENTENCE, COL_DIALOGUE, COL_READABILITY = "Sentence", "Dialogue", "Readability"
PICK_A_PART = "Pick a part to see its notes (click it under By part, or in Measuring)."
COULD_NOT_READ_PART = "This part could not be read, so it has no notes."
VOICE_AT_PROJECT = ("The whole project is your voice. Pick a subproject or a part to see it "
                    "beside the whole.")
VOICE_NOTE = ("Your own voice is what you have written: a part far from its whole is worth "
              "a look.")


# PC.3: the row under the open subproject, and a part's right-click.
SUB_ROW_TIP = ("Prose Profile of the open subproject as a whole: every part, measured in "
               "the background. The project's own row measures the whole project.")
OF_THIS_PART = "Prose Profile of this {word}"
OF_THIS_PART_TIP = ("Measure this part alone on Prose Profile, whether or not it is open. "
                    "Nothing is switched.")


def stopped(done: int, total: int) -> str:
    """After Stop: what the figures are of."""
    return f"Stopped: the figures are of {done} of {total} parts"


def measured(done: int, total: int) -> str:
    """The quiet line while a whole is measured: "Measured 12 of 40 parts…"."""
    return f"Measured {done} of {total} parts…" if done < total else f"Measured {total} parts"


def unread(n: int) -> str:
    """"1 part could not be read" (left out of the figures, never as empty)."""
    return f"{n} part{'s' if n != 1 else ''} {COULD_NOT_READ}"


# PC.6: a point of change, marked on the two timelines and in a part.
POINT_OF_CHANGE = "A point of change"
POINT_TIP = ("A point of change: a defining event, where the world or the people change. "
             "Mark it here; what changes there is recorded on World ▸ Changes. Unticking "
             "keeps what was recorded, unshown.")
MARK_TIP = "A point of change"
MARK_CHIP = "Point of change"
IN_WHICH = "In which {word}"
NO_PART = "(none)"
IN_WHICH_TIP = "The {word} this event happens in, so it is read in story order there."
SHARED_PLOT = "This event goes in the plot of “{name}”, which this subproject shares."
MARK_HERE = "Mark a point of change here…"
MARK_HERE_TIP = ("Add a plot event in this {word}, through the plot's own event box, and "
                 "mark it as a point of change. Cancel adds nothing.")
MARK_HERE_OTHER = ("The Plot screen shows another subproject's plot: open this subproject "
                   "first.")
PLACE_IT = "Place it…"
PLACE_IT_TIP = ("This world event is not placed in the story yet: open its box and say "
                "where it appears (Appears in).")

# The chooser of points (PC.8, PC.9, PC.11 and PC.12 use it).
START = "The start"
START_TIP = "The world and the people as the World and Characters screens hold them."
NOT_PLACED = "Not placed in the story yet"
TAKEN_OUT = "In an act you have taken out"
NOT_IN_A_SUB = "Not in a subproject yet"
NONE_YET = ("No point of change yet: tick A point of change in a plot event's box, or a "
            "world event's.")
POINTS_UNREAD = ("The points of change could not be read; the file was kept aside and "
                 "nothing was written over it.")
POINTS_NEWER = "The points of change were saved by a newer version of the app: read only."


# PC.7: the world's sections, by their field in the project (a change is
# recorded for an element of one), each as one of them is called.
SECTION_WORDS = {
    "factions": "Faction", "myths": "Myth", "places": "Place",
    "climate_presets": "Climate", "technologies": "Technology", "flora": "Flora",
    "fauna": "Fauna", "stars": "Star", "star_systems": "Star system",
    "cultures": "Culture", "armies": "Army", "economies": "Economy", "maps": "Map",
    "historical_events": "Historical event", "hierarchies": "Power hierarchy",
    "political_systems": "Political system", "government_systems": "Government",
    "justice_systems": "Justice system", "service_systems": "Public service",
    "magic_systems": "Magic system",
}
NOT_YET = "Not yet"
GONE = "Gone"
APPEARS_HERE = "Appears here"
GONE_FROM_HERE = "Gone from here"


def field_words(name: str) -> str:
    """A field of an element as its form would call it: "Controlling faction"."""
    return (name or "").replace("_", " ").strip().capitalize()


# PC.8: World ▸ Changes (the section Over the story).
CHANGES_ROW = "Changes"
OVER_THE_STORY = "Over the story"
CHANGES_TIP = ("What changes in the world at each point of change. Your World entries are "
               "the world at the start; nothing here is written into them.")
RECORD = "Record a change…"
RECORD_TIP = ("Record what changes for one world element at one point of change: a note, "
              "the fields that change from then on, and whether it appears or is gone.")
EMPTY = ("A point of change is a defining event you mark on the plot's Timeline or the "
         "world's: tick A point of change in its box, then record here what changes.")
GO_PLOT = "Go to the plot's Timeline"
GO_WORLD = "Go to the world's timeline"
AT_START = ("The start is the world as the World screen holds it; nothing is recorded "
            "there. Choose a point.")
NOTHING_HERE = "Nothing recorded at this point yet."
CHANGE = "Change…"
REMOVE = "Remove…"
SHOW_ELEMENT = "Show the element"
WAS = "{value} (was: {before})"
EMPTY_VALUE = "(empty)"
CHANGE_KIND = "change"
BOX_TITLE = "Record a change"
BOX_POINT = "At"
BOX_ELEMENT = "Element"
BOX_FILTER = "Filter the elements…"
BOX_NOTE = "What changes"
BOX_NOTE_HINT = "The bridge is gone; the ferry is the only way across."
BOX_FIELDS = "Fields that change from this point on"
BOX_NOW = "As of this point: {value}"
BOX_UNCHANGED = "(unchanged)"
BOX_YES, BOX_NO = "Yes", "No"
BOX_PICK_ELEMENT = "Choose an element to see its fields."
BOX_PICK_POINT = "Choose a point of change (not The start)."

# PC.9: As of ▾ on an element's detail.
AS_OF = "As of"
AS_OF_TIP = ("See this element as it is at a point of change: The start is your World entry; "
             "a point adds the changes recorded up to it. Editing still edits your entry.")
CHANGED_AT = "Changed at {point}: {what}"
EDIT_AT_START = ("You are changing the element as it is at the start. Changes at points are "
                 "on World ▸ Changes.")


# PC.11: variations on Visuals (a picture's right-click, Show ▾, the box).
VARIATIONS = "Variations"
GENERATE_VARIATION = "Generate a variation…"
GENERATE_VARIATION_TIP = ("A new picture made from this one's prompt and what changes, with its "
                          "seed where the backend takes one, so it stays close.")
FROM_FILE = "From a file…"
FROM_FILE_TIP = ("Bring in a picture you have as a variation of this one: it is copied into a "
                 "folder beside the project, and your file is left where it is.")
SHOWS = "Shows"
SHOWS_TIP = "What this picture shows: the project, a character, a world element."
SHOWS_PROJECT = "The project"
SHOWS_WORLD = "World"
AT_A_POINT = "At a point"
AT_A_POINT_TIP = "The point of change this picture shows it at (The start: before every point)."
NOTES = "Notes…"
NOTES_TITLE = "Notes on this picture"
NOTES_LABEL = "Your notes on this picture (kept with it, never sent to a model):"
SHOW = "Show"
SHOW_TIP = "All pictures, or the pictures grouped by what they show."
SHOW_ALL = "All pictures"
SHOW_BY = "By what they show"
NOT_ATTACHED = "Not attached to anything"
BOX_VARIATION = "A variation"
BOX_FROM_FILE = "A picture from a file"
BOX_MADE_FROM = "Made from"
BOX_NO_PROMPT = "(this picture has no prompt)"
BOX_WHAT = "What changes"
BOX_WHAT_HINT = "burned, the roof fallen in"
BOX_AT = "At"
BOX_NOTES = "Notes"
BOX_GENERATE = "Generate"
BOX_FILE = "From a file…"
BOX_CHOOSE_FILE = "Choose a picture"
BOX_SAVE_FIRST = "Save the project first: a picture from a file is copied into a folder beside it."
BOX_NOT_COPIED = "The picture could not be copied, so nothing was added."
BOX_NEED_WHAT = "Say what changes, so the new picture differs from this one."
VARIATION_OF = "a variation of {name}"
FROM_GONE = "made from a picture no longer here"
AT_POINT = "at {point}"
SHOWS_WHO = "shows {who}"
DELETE_ASK = "Delete this image?\n\nThis will remove the file from disk."
DELETE_ASK_SHARED = "Delete this image?\n\nIts file is used by another picture, so the file stays."
DELETE_VARIATIONS = "\n\nIts {n} variation(s) stay, as pictures of their own."
IMPORTED_KIND = "From a file"


# PC.12: the strip Over the story (a character's page, a world element's detail).
STRIP_TIP = ("The pictures of this, and what changes, at each point of change in story order. "
             "Attach a picture on Visuals (right-click ▸ Shows, At a point).")
STRIP_PICTURE_TIP = "Open this picture on Visuals."
STRIP_POINT_TIP = "World ▸ Changes at this point."
STRIP_NO_PICTURE = "no picture"
STRIP_ARC = "Arc: {state}"
