"""The words of phase E's layout: one list, one page, one panel
(docs/publishing/simple_layout.md). Every new text of the phase is here, so
none is written twice. A word a kind can change is shown through
``project_kind.say`` by the code that draws it.
"""

from __future__ import annotations

# ── Where things went: said once, when the new frame is first shown ────

#: E.2b's half.
TOLD_TABS = "The tabs are now in the list at the left."
#: E.3's half.
TOLD_TOOLS = "Checks, Read aloud, Insert, Draft and Feedback are above the page."

# ── The list, closed and opened (E.2) ──────────────────────────────────

#: At the list's head, and on the strip it leaves.
LIST_SHUT = "‹ List"
LIST_OPEN = "List ›"
LIST_SHUT_TIP = "List: close the list at the left. List › at the window's left edge opens it again."
LIST_OPEN_TIP = "List: open the list at the left, the way to every part and to the project."

# ── The screens as rows of the list (E.2b) ─────────────────────────────

#: On the project's card: opens and closes the project's own rows.
ROWS_OPEN = "Screens ▾"
ROWS_SHUT = "Screens ▸"
ROWS_TIP = "Screens: show or hide the project's own screens in the list, under its name."
#: A row's tooltip: what it opens, then what can be done.
ROW_TIP = "{name}\n\nClick to show it · right-click to open it in its own window"
ROW_TIP_OUT = ("{name} is in its own window.\n\nClick to bring that window forward · "
               "right-click to bring it back here")
#: After the name of a screen that is out.
ROW_OUT = "in its own window"
#: The rows could not be made: the tabs are drawn for this run.
ROWS_FAILED = ("The list could not show the screens, so their tabs are above the page until the "
               "app is next opened.")

# ── One panel (E.4) ────────────────────────────────────────────────────

#: The side panel's tabs (``panel_tabs.names`` has their order).
PREVIEW = "Preview"
PLANNER = "Planner"
FEEDBACK = "Feedback"
CHAT = "Chat"
#: ◧ Panel's tooltip.
PANEL_TIP = "Show/hide the side panel — Preview, Planner, Feedback and Chat (Ctrl+\\)"
#: At the head of the panel beside another screen.
CHANGE_TIP = ("Change: show another chapter's Planner and Feedback here, "
              "without going to Write")
#: In a screen's own window.
PANEL_ELSEWHERE = "The side panel (Preview · Planner · Feedback · Chat) is in the main window."
#: After a decision the chat suggested for the story memory.
KEEP_IT = "keep it in the chapter's Feedback tab, under Story memory."

# ── The preview's looks (E.6) ──────────────────────────────────────────

LOOK_MANUSCRIPT = "Manuscript page"
LOOK_EBOOK = "E-book"
LOOK_PRINT = "Printed page"
LOOK_MANUSCRIPT_TIP = ("Manuscript page: as Export ▸ Publisher Ready lays it out for an agent. Very "
                       "close: Word makes the last choices of line and page when the file is opened.")
LOOK_EBOOK_TIP = ("E-book: the text and style Export for Kindle writes. A likeness: an e-reader "
                  "chooses the font, its size and the pages.")
LOOK_PRINT_TIP = "Printed page: exactly what File ▸ Print sends to the printer, on Letter paper."

#: E.8: the other kinds' looks, named as their exports are.
LOOK_SCRIPT = "Script"
LOOK_TRANSCRIPT = "Transcript"
LOOK_COLUMNS = "Two columns"
LOOK_PROMPTER = "Teleprompter"
LOOK_ARTICLE = "Article"
LOOK_SCRIPT_TIP = ("Script: as Export ▸ Export Script writes it in Word, with speakers, cues and section "
                   "headings. Very close: Word makes the last choices of line and page.")
LOOK_TRANSCRIPT_TIP = ("Transcript: as Export ▸ Export Transcript writes it in Word: what is said, the cues "
                       "left out. Very close: Word makes the last choices of line and page.")
LOOK_COLUMNS_TIP = ("Two columns: the table Two columns… exports, what is said beside what is shown, with "
                    "the time. A likeness: the export is a page in Word or a browser.")
LOOK_PROMPTER_TIP = ("Teleprompter: the full-screen page the Export box offers as Teleprompter, without its "
                     "[pause] lines. A likeness: on a screen the words are much larger.")
LOOK_ARTICLE_TIP = ("Article: the text Export ▸ Export Article writes, with its headline, standfirst, byline, "
                    "pull quotes and sources. A likeness: the site it goes to chooses the font and the width.")
#: Z.17: a paper's own look.
LOOK_PAPER = "Paper"
LOOK_PAPER_TIP = ("Paper: as Export ▸ Export Paper writes it in Word: the title, authors and abstract before "
                  "the first section, double spaced on Letter paper with one-inch margins, citations in "
                  "your chosen style, and the references after the last section. Very close: Word makes "
                  "the last choices of line and page.")

# ── The Preview tab (E.7) ──────────────────────────────────────────────

SHOW_AS = "Show as:"
EXPORT_LINK = "Export…"
PRINT_LINK = "Print…"
EXPORT_LINK_TIP = "Export: open the export this page is a picture of, as from the Export menu."
PRINT_LINK_TIP = "Print: print this chapter, as from File ▸ Print Current Chapter."
COLUMNS_LINK_TIP = "Export: open Two columns, which has the Export… button for this table."
PAGE_OF = "page {page} of {pages}"
PAGE_OF_ABOUT = "page {page} of about {pages}"
#: With no part open.
PREVIEW_EMPTY = "Open a chapter to see it here"
PREVIEW_FAILED = ("The page could not be drawn. Your text is not affected, and the export works as "
                  "before.")

# ── Fewer standing words (E.9) ─────────────────────────────────────────

LIST_HINT = "Right-click chapter for more options"
STATUS_SHOW = "Show the reading figures"
STATUS_HIDE = "Hide the reading figures"
STATUS_ALL = "{n} in all{more}"
STATUS_CHOSEN = "{n} {words} selected"
SET_TARGET = "Set a daily target…"

# ── Find anything (E.10) ───────────────────────────────────────────────

#: A menu whose entries are the writer's own words (characters, drafts,
#: cues): Find anything lists the menu, never what is in it.
WRITERS_WORDS = "writersWords"
FIND = "Find anything…"
FIND_TIP = ("Find anything: type part of a name, and see every menu entry, tool, screen and Settings "
            "page with those words, and where it is. Choosing one runs it.")
FIND_TYPE = "Type part of a name: export, grammar, plot…"
FIND_FIRST = "Menus, tools, screens, the side panel and Settings. It does not search your text."
FIND_NONE = "Nothing has all of those words. It does not search your text: that is Edit ▸ Find."
FIND_OFF = "Not available now."
FIND_ON = "On now."
FIND_GONE = "“{name}” is no longer there. Open Find anything again."
FIND_GO = "Go to {name}"
FIND_SHOW = "Show {name}"
FIND_LIST = "List"
FIND_PANEL = "Side panel"
FIND_SETTINGS = "Settings"

# ── The chat's More ▾ (E.5) ────────────────────────────────────────────

CHAT_MORE_TIP = ("More: a new chat, delete, compact, how much room is used, keep a decision or an arc "
                 "event, see what is sent, and how tall the box is.")
#: What a button says, and what its entry does where one word is not enough
#: in a menu. Any other words (Compacting…) are the button's own.
CHAT_MORE = {"New": "New chat", "👁 Preview": "👁 Preview what is sent",
             "+": "Taller", "−": "Shorter"}
PROMPT_HEIGHT = "Prompt height"
#: LF.8: how much of the model's room the chat takes; the head's warning.
CHAT_ROOM = "Room used: {figures}"
CHAT_ROOM_TIP = ("Room used: how much of this chat the model can hold at once (its last request and "
                 "reply), out of all it can (Settings ▸ Models). Near three quarters the chat is "
                 "compacted by itself.")
CHAT_NEARLY_FULL = "Nearly full: {figures}"
CHAT_NEARLY_FULL_SHORT = "Nearly full"
#: A menu's line that is a figure to read: Find anything leaves it out.
A_FIGURE = "aFigure"
#: The chooser of what Chat helps with (it was "Mode:"), and each choice's
#: older name, at the head of its tooltip.
HELP_WITH = "Help with:"
WAS = "Was “{name}”"

# ── One line of tools (E.3) ────────────────────────────────────────────

#: The line's own two (LF.6), and what its Feedback button says.
CHECKS = "Checks"
DRAFTING_MARK, HIDDEN, OFF = " · ✍ drafting", "hidden", "off"        # on Checks, after its name
READ_ALOUD = "Read aloud"
#: The text file for a text-to-speech program (LF.8c: it said "Export audio file…").
SPEECH_SCRIPT = "Export text for a speech program…"
SPEECH_SELECTION = "Export text for a speech program from the selection…"
SPEECH_TITLE = "Export text for a speech program"
SPEECH_WHAT = ("This makes a text file that a text-to-speech program can read aloud, with a voice "
               "for the narrator and one for each speaker. It does not make sound: for that, use "
               "Export Audio Book in the File menu.")
FEEDBACK_TIP = "Feedback: what to fix next, and every report."
#: Over the drafts to choose from, in Draft ▾ ▸ Manuscript ▸.
EDITING = "Editing:"
#: Where the line is too narrow: the menus and Feedback, then the font and the rest.
MORE = "More"
MORE_TIP = "More: the tools that do not fit on the line at this width."
#: A chooser with no name of its own.
CHOOSE = "Choose"
#: The line could not be drawn: the tab names are, for this run.
TOOLS_FAILED = ("The one line of tools could not be drawn, so Home, Review, Insert, Draft and "
                "Tests are tabs until the app is next opened.")
