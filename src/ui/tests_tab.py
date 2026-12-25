"""Write ▸ **Tests**, the ribbon's fifth tab (piece C.1; README decision 21).

Asked for by the writer (28 Nov 2026): "a tab in the write module called
Tests where we can highlight a section and determine a character's
emotional state and personality". Write's inner tabs go from 4 to 5, as
agreed; nothing is added to the other tabs::

    🎭 Emotion  🧠 Personality  🗣 Voice ▾  🎬 Scene ▾  👁 Reader ▾  🎤 Interview ▾    Model: Cydonia 24B  ⇄ Change…

* **🎭 Emotion** and **🧠 Personality** read the highlighted words, or the
  paragraph at the cursor (the card says which).
* **🗣 Voice ▾**: *Lines out of voice* (each carded character who speaks
  there), *Test an emotion* ▸ a character ▸ an emotion from the list, or
  *A situation…* the writer types, *Who said it?* (C.4: the highlight,
  or the scene at the cursor, with the speaker tags hidden), *Whose
  narration?* (C.12: can a reader tell whose chapter it is from the telling
  alone; greyed, with what it needs, until two narrators have planned
  chapters) and *Say it aloud* (C.13: the checks for the ear, no model; in a true story, where
  the other Voice tests are hidden, the button **🗣 Say it aloud** itself).
* **🎬 Scene ▾** (C.5; what is on the page): *Tone* first (C.8: the
  passage's mood beside the chapter plan's Tone; the characters' feelings
  stay Emotion's), then *Whose head?* (each
  paragraph's point of view and its slips, on the highlight or the scene at
  the cursor) and *Wants and subtext* (C.7: on the highlight or the exchange
  at the cursor, ``exchange_of``). Below a line "this chapter",
  *Who knows what* (C.9) reads the whole chapter (``knows_of``) and *Check
  against the facts* (C.14) reads the highlight or the scene at the cursor
  against the chapters before it (``facts_check``). In a true story, where the character
  tests are hidden, **📄 Passage ▾** holds the tests that read the page, not a
  person (Tone, Senses).
* **👁 Reader ▾** (C.15; how it lands on a reader): *Cold read* (C.6, moved
  here from Scene ▾: what a first reader understands from the page alone),
  *Hook and opening* (C.15: on the highlight, or the open chapter's
  opening, ``hook_of``) and *Pacing and tension* (C.16: on the highlight or
  the scene at the cursor; "Pacing" in an article) and *Reader engagement* (C.17:
  where a reader is held, drifts or would skim). Shown in a true story too, after 📄 Passage ▾: it
  reads the page, not a person.
* **🎤 Interview ▾** (C.2): each character, those here first; the interview
  opens in the AI Assistant (``interview_chat``).
* **Model:** the model the tests use, by its short name (the full name in
  the tooltip; the name elides first in a narrow row, Change… stays).
  **Change…** lists the models already downloaded and the task servers for
  this session; "Use for Character tasks" saves the choice to the
  Character setting (``model_for_character``), never anything else.
  Changing it lets go of the on-device model first (M.1).

👁 Reader ▾ is after Scene ▾ (``AFTER_VOICE``: Scene ▾ is after Voice ▾); C.16
to C.18 add to its menu. In a true story (F.9) the character buttons are hidden
and a line says why.

**The tier is found once, when a button is pressed** (T2): with no model
the plain result appears at once; with one, the test runs in the background
(rule 7), one at a time, with Cancel, and waits for the on-device model if
a script holds it (M.1; the wait is not counted in the time limit). A model
that fails, does not answer within 3 minutes (1 for a line) or answers
nonsense gives the plain result with one sentence why (T3). Results go to
the Companion side panel (``tests_cards``). Nothing here changes the text.
"""

from __future__ import annotations

import weakref
from typing import Any, Dict, List, Optional

from PyQt6.QtCore import QEvent, QObject, Qt, QTimer
from PyQt6.QtWidgets import QInputDialog, QLabel, QMenu, QSizePolicy, QToolButton

from src.ai import character_prompts as cp
from src.ai import character_tests as ct
from src.ui import read_once_ui, tests_cards
from src.ui.layout_words import WRITERS_WORDS
from src.ui.ui_kit import ElidedLabel, plain, text_style

TAB = "Tests"
EMOTION = "🎭 Emotion"
PERSONALITY = "🧠 Personality"
VOICE = "🗣 Voice ▾"
INTERVIEW = "🎤 Interview ▾"
SCENE = "🎬 Scene ▾"                               # C.5
CHARACTER = "🎭 Character ▾"                       # C.5: Emotion and Personality, when narrow
INTERVIEW_ENTRY = "🎤 Interview"                   # G.19: 🎤 Interview ▾ inside 🎭 Character ▾
CHANGE = "⇄ Change…"            # D.13b: an icon and its words
LINES_OUT = "Lines out of voice"
TEST_AN_EMOTION = "Test an emotion"
WHO_SAID = "Who said it?"                         # C.4
WHOSE_HEAD = "Whose head?"                        # C.5
COLD_READ = "Cold read"                           # C.6
WANTS_SUBTEXT = "Wants and subtext"               # C.7
TONE = "Tone"                                     # C.8
SENSES = "Senses"                                 # C.11: after Tone (tests_tab.md)
THIS_CHAPTER = "this chapter"                     # C.9: Scene ▾'s line (tests_tab.md)
WHO_KNOWS = "Who knows what"                      # C.9
FACTS_CHECK = "Check against the facts"           # C.14: after Who knows what
WHOSE_NARRATION = "Whose narration?"              # C.12: before Say it aloud
SAY_ALOUD = "Say it aloud"                        # C.13: last in 🗣 Voice ▾
SAY_ALOUD_BUTTON = "🗣 Say it aloud"               # C.13: the button, where Voice ▾ is hidden
PASSAGE = "📄 Passage ▾"                           # C.6: a true story's page tests
READER = "👁 Reader ▾"                             # C.15: how it lands on a reader
HOOK_OPENING = "Hook and opening"                 # C.15: after Cold read (tests_tab.md)
PACING_TENSION = "Pacing and tension"             # C.16: after Hook and opening
PACING = "Pacing"                                 # C.16: an article's (no tension reading)
READER_ENGAGEMENT = "Reader engagement"           # C.17: after Pacing and tension
SETUPS_PAYOFFS = "Setups and payoffs"             # C.18: after Reader engagement
A_SITUATION = "A situation…"
USE_FOR_CHARACTER = "Use for Character tasks"
FROM_SETTINGS = "As in Settings"
GET_A_MODEL = "Get a model…"
# Where C.4 to C.18 put 🎬 Scene ▾ and 👁 Reader ▾: after Voice ▾ (tests_tab.md).
AFTER_VOICE = "voice"
# The tests that read the highlight or the scene at the cursor, with the
# chapter's live text in the request (C.4, C.5, C.6).
SCENE_KINDS = (ct.WHO, ct.POV, ct.COLD, ct.TONE, ct.KNOWS,    # C.9 reads the whole chapter
               ct.ALOUD, ct.SENSES, ct.FACTS, ct.NARRATION,
               ct.HOOK,                                      # C.15 reads the opening (hook_of)
               ct.PACE, ct.ENGAGE,                           # C.16, C.17
               ct.SETUPS)                                    # C.18

TIPS = {
    "emotion": ("Emotion", "What each character feels in the highlighted words (or the "
                "paragraph at the cursor), and whether it is shown or told. The result opens "
                "in Feedback, under Reports; your text is not changed."),
    "personality": ("Personality", "What the highlighted words (or the paragraph at the "
                    "cursor) show of each character, beside your notes on them."),
    "voice": ("Voice", "Lines out of voice: the lines here that don't sound like their speaker. "
              "Test an emotion: three lines in a character's voice, to hear whether the model "
              "has it. Who said it?: with the speaker tags hidden, can the voices still be "
              "told apart? Whose narration?: with the names removed, can a reader tell whose "
              "chapter it is from the telling alone? Say it aloud: which lines trip the tongue "
              "or run out of breath."),
    "aloud": ("Say it aloud", "Which lines trip the tongue or run out of breath, with the "
              "checks for the ear; no model is needed."),
    "character": ("Character", "Emotion, Personality and Interview, folded into one menu "
                  "because the row is narrow: what each character feels here, what the "
                  "passage shows of them, and an interview with one of them."),
    "scene": ("Scene", "What is on the page. Tone: the mood the highlight (or the scene at "
              "the cursor) puts a reader in, beside your plan's tone. Senses: which of sight, "
              "sound, smell, taste and touch it uses, and which it never does. Whose head?: "
              "whose point "
              "of view each paragraph "
              "of the highlight (or the scene at the cursor) is in, and where it slips. "
              "Wants and subtext: what each speaker in an exchange wants, says and leaves "
              "unsaid. Below the line, Who knows what reads all of it, not the highlight: what each "
              "character knows, doesn't know and assumes. Check against the facts: whether the "
              "highlight (or the scene at the cursor) says anything different from what the "
              "earlier chapters and the character pages established. Your text is not "
              "changed."),
    "passage": ("Passage", "Tests that read the page, not a person. Tone: the mood the "
                "highlight (or the scene at the cursor) puts a reader in. Senses: which of sight, "
                "sound, smell, taste and touch it uses. Your text is not changed."),
    "reader": ("Reader", "How it lands on a reader. Cold read: what a first reader "
               "understands from the highlight (or the scene at the cursor) alone. Hook and "
               "opening: what catches a reader in the highlight (or the opening), what it "
               "promises, and where the reader waits. Pacing and tension: how fast the "
               "highlight (or the scene at the cursor) moves, and where the tension rises and "
               "lets go. Reader engagement: where a reader is held, where they drift and where "
               "they would skim. Setups and payoffs: what it sets up, what it pays off, and "
               "whether the rest comes back to it. Your text is not changed."),
    "interview": ("Interview", "Talk with a character as they are at a chosen point in the "
                  "story, in Chat. The answers are the model's guess, not the "
                  "story."),
    "change": ("Change", "Choose the model for these tests, for this session: the models "
               "already downloaded and the task servers."),
}

_ROWS: "weakref.WeakSet" = weakref.WeakSet()       # every Tests row, to refresh the Model line


def _tip(key: str) -> str:
    name, what = TIPS[key]
    return f"{name}: {what}"


def _button(text: str, key: str) -> QToolButton:
    btn = QToolButton()
    btn.setText(text)
    btn.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)
    plain(btn, 12, "3px 9px")
    btn.setToolTip(_tip(key))
    name, what = TIPS[key]
    btn.setAccessibleName(name)
    btn.setAccessibleDescription(what)
    return btn


class _Row:
    """The Tests tab's controls for one chapter editor."""

    def __init__(self, ce: Any, ribbon: Any):
        self.ce = weakref.ref(ce)
        row = ribbon.rows[TAB]
        self.emotion = _button(EMOTION, "emotion")
        self.emotion.clicked.connect(lambda _=False: run(ce, ct.EMOTION))
        self.emotion.setToolTip(_tip("emotion") + f" Without a model, a scan: "
                                f"{cp.scan_figure()}.")
        self.personality = _button(PERSONALITY, "personality")
        self.personality.clicked.connect(lambda _=False: run(ce, ct.PERSONALITY))
        # C.5 (tests_tab.md, *Narrow rows*): where the six buttons do not fit on
        # one line (1024 × 600 with Details open, or 150%), Emotion and
        # Personality fold into one menu; at full width it is hidden.
        self.character = _button(CHARACTER, "character")
        self.character.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        fold_menu = QMenu(self.character)
        act = fold_menu.addAction(EMOTION)
        act.triggered.connect(lambda _=False: run(ce, ct.EMOTION))
        act = fold_menu.addAction(PERSONALITY)
        act.triggered.connect(lambda _=False: run(ce, ct.PERSONALITY))
        # G.19 (C.15 (a), the writer's answer): 🎤 Interview ▾ folds in too, so
        # the narrow row stays one line; the same characters, filled on opening.
        self.fold_interview = fold_menu.addMenu(INTERVIEW_ENTRY)
        self.fold_interview.aboutToShow.connect(
            lambda: self._fill_interview_menu(self.fold_interview))
        self.character.setMenu(fold_menu)
        self.character.hide()
        self.folded = False
        self.voice = _button(VOICE, "voice")
        self.voice.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        menu = QMenu(self.voice)
        self.lines_out = menu.addAction(LINES_OUT)
        self.lines_out.setToolTip("The lines here that don't sound like their speaker.")
        self.lines_out.triggered.connect(lambda _=False: run(ce, ct.VOICE))
        self.test_menu = menu.addMenu(TEST_AN_EMOTION)
        self.test_menu.setProperty(WRITERS_WORDS, True)
        self.test_menu.aboutToShow.connect(lambda: self._fill_test_menu())
        self.who = menu.addAction(WHO_SAID)            # C.4
        self.who.setToolTip(who_tip())
        self.who.triggered.connect(lambda _=False: run(ce, ct.WHO))
        self.narration = menu.addAction(WHOSE_NARRATION)   # C.12: before Say it aloud
        self.narration.triggered.connect(lambda _=False: run(ce, ct.NARRATION))
        menu.setToolTipsVisible(True)                  # C.12: the greyed line says why
        menu.aboutToShow.connect(lambda: self.sync_narration())
        self.aloud = menu.addAction(SAY_ALOUD)         # C.13: last (tests_tab.md)
        self.aloud.setToolTip(aloud_tip())
        self.aloud.triggered.connect(lambda _=False: run(ce, ct.ALOUD))
        self.voice.setMenu(menu)
        # C.13: where the other Voice tests are hidden (a true story), the
        # button is Say it aloud itself (tests_tab.md, *Kinds*).
        self.aloud_button = _button(SAY_ALOUD_BUTTON, "aloud")
        self.aloud_button.clicked.connect(lambda _=False: run(ce, ct.ALOUD))
        self.aloud_button.hide()
        self.scene = _button(SCENE, "scene")          # C.5: after Voice ▾ (tests_tab.md)
        self.scene.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        self.scene_menu = scene_menu = QMenu(self.scene)
        self.tone = scene_menu.addAction(TONE)            # C.8: first (tests_tab.md)
        self.tone.setToolTip(tone_tip())
        self.tone.triggered.connect(lambda _=False: run(ce, ct.TONE))
        self.senses = scene_menu.addAction(SENSES)        # C.11: after Tone (tests_tab.md)
        self.senses.setToolTip(senses_tip())
        self.senses.triggered.connect(lambda _=False: run(ce, ct.SENSES))
        self.whose_head = scene_menu.addAction(WHOSE_HEAD)
        self.whose_head.setToolTip(whose_head_tip())
        self.whose_head.triggered.connect(lambda _=False: run(ce, ct.POV))
        self.wants = scene_menu.addAction(WANTS_SUBTEXT)  # C.7: after Whose head? (tests_tab.md)
        self.wants.setToolTip(wants_tip())
        self.wants.triggered.connect(lambda _=False: run(ce, ct.WANTS))
        scene_menu.addSection(THIS_CHAPTER)               # C.9: the tests that read it all
        self.knows = scene_menu.addAction(WHO_KNOWS)
        self.knows.setToolTip(knows_tip())
        self.knows.triggered.connect(lambda _=False: run(ce, ct.KNOWS))
        self.facts = scene_menu.addAction(FACTS_CHECK)    # C.14: after Who knows what
        self.facts.setToolTip(facts_tip())
        self.facts.triggered.connect(lambda _=False: run(ce, ct.FACTS))
        self.scene.setMenu(scene_menu)
        # C.6: a true story's 🎬 Scene ▾ is 📄 Passage ▾, with the tests that
        # read the page (tests_tab.md, *Kinds*); hidden in every other project.
        self.passage = _button(PASSAGE, "passage")
        self.passage.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        self.passage_menu = QMenu(self.passage)
        self.passage_tone = self.passage_menu.addAction(TONE)     # C.8
        self.passage_tone.setToolTip(tone_tip())
        self.passage_tone.triggered.connect(lambda _=False: run(ce, ct.TONE))
        self.passage_senses = self.passage_menu.addAction(SENSES)  # C.11: after Tone
        self.passage_senses.setToolTip(senses_tip())
        self.passage_senses.triggered.connect(lambda _=False: run(ce, ct.SENSES))
        self.passage.setMenu(self.passage_menu)
        self.passage.hide()
        # C.15: 👁 Reader ▾, how it lands on a reader (tests_tab.md), after Scene ▾ (and
        # after 📄 Passage ▾ in a true story, where it is shown too). Cold read moved
        # here from Scene ▾ and Passage ▾ (the same action).
        self.reader = _button(READER, "reader")
        self.reader.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        self.reader_menu = QMenu(self.reader)
        self.cold_read = self.reader_menu.addAction(COLD_READ)    # C.6
        self.cold_read.setToolTip(cold_tip())
        self.cold_read.triggered.connect(lambda _=False: run(ce, ct.COLD))
        self.passage_cold = self.cold_read            # C.6's name, for a true story
        self.hook = self.reader_menu.addAction(HOOK_OPENING)       # C.15
        self.hook.setToolTip(hook_tip())
        self.hook.triggered.connect(lambda _=False: run(ce, ct.HOOK))
        self.pace = self.reader_menu.addAction(PACING_TENSION)     # C.16: after Hook and opening
        self.pace.setToolTip(pace_tip())
        self.pace.triggered.connect(lambda _=False: run(ce, ct.PACE))
        self.engage = self.reader_menu.addAction(READER_ENGAGEMENT)  # C.17: after Pacing
        self.engage.setToolTip(engage_tip())
        self.engage.triggered.connect(lambda _=False: run(ce, ct.ENGAGE))
        self.setups = self.reader_menu.addAction(SETUPS_PAYOFFS)     # C.18: after engagement
        self.setups.setToolTip(setups_tip())
        self.setups.triggered.connect(lambda _=False: run(ce, ct.SETUPS))
        from src.ui import objections_ui                            # Z.7: forms that argue
        self.objections = objections_ui.add_entry(self.reader_menu, lambda: run(ce, ct.OBJECTIONS))
        self.reader.setMenu(self.reader_menu)
        self.interview = _button(INTERVIEW, "interview")
        self.interview.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        self.interview_menu = QMenu(self.interview)
        self.interview_menu.aboutToShow.connect(lambda: self._fill_interview_menu())
        self.interview.setMenu(self.interview_menu)   # C.2: each character, those here first
        self.hidden_why = QLabel(ct.TRUE_STORY)
        self.hidden_why.setWordWrap(True)
        self.hidden_why.setStyleSheet(text_style("ink_soft", 11))
        # One line where there is room, else it wraps (C.6: 380 → 280, so the
        # Model line keeps its place beside 📄 Passage ▾ at 1024 × 600; C.13:
        # 280 → 190, for 🗣 Say it aloud beside them).
        self.hidden_why.setMinimumWidth(140)
        self.hidden_why.hide()
        self.model = ElidedLabel("", least_chars=8)
        self.model.setObjectName("testsModel")
        self.model.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.model.setStyleSheet(text_style("ink_soft", 11))
        self.model.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.change = _button(CHANGE, "change")
        self.change.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        self.change_menu = QMenu(self.change)
        self.change_menu.aboutToShow.connect(lambda: self._fill_change_menu())
        self.change.setMenu(self.change_menu)
        # 📄 Passage ▾ shows only where the others are hidden (a true story);
        # 👁 Reader ▾ in both, after Scene ▾ (moved after Passage ▾ in a true story).
        for w in (self.character, self.emotion, self.personality, self.voice, self.scene,
                  self.reader, self.interview, self.aloud_button, self.passage):
            row.addWidget(w)
        row.addWidget(self.hidden_why)
        row.addWidget(self.model, 1)               # takes the rest of its line: right-aligned
        row.addWidget(self.change)
        self.task = None                           # the run under way
        self.timer: Optional[QTimer] = None
        self.request: Optional[Dict[str, Any]] = None
        _ROWS.add(self)
        self.flow = row
        page = row.parentWidget()
        if page is not None:                       # a child of the page: it goes with it
            self._fitter = _Fitter(self, page)
        ribbon.tab_shown.connect(lambda name: self.sync() if name == TAB else None)
        self.sync()

    # ── What shows ──────────────────────────────────────────────────

    def sync(self) -> None:
        try:
            ce = self.ce()
            project = getattr(ce, "project", None) if ce is not None else None
            on = ct.offered(project)
            for w in (self.emotion, self.personality, self.voice, self.scene, self.interview):
                w.setVisible(on)
            self.character.setVisible(False)
            self.folded = False
            self.passage.setVisible(not on)            # C.6: the page's tests stay
            self.reader.setVisible(True)               # C.15: it reads the page, every kind
            self._place_reader(self.scene if on else self.passage)
            self.aloud_button.setVisible(not on)       # C.13: Voice ▾'s one test there
            self.hidden_why.setVisible(not on)
            if on:
                self.fit()
            self.whose_head.setToolTip(whose_head_tip(project))
            self.cold_read.setToolTip(cold_tip(project))
            self.tone.setToolTip(tone_tip(project))
            self.knows.setToolTip(knows_tip(project))
            self.facts.setToolTip(facts_tip(project))
            self.sync_narration()
            self.aloud.setToolTip(aloud_tip(project))
            self.aloud_button.setToolTip(aloud_tip(project))
            self.passage_tone.setToolTip(tone_tip(project))
            self.senses.setToolTip(senses_tip(project))
            self.passage_senses.setToolTip(senses_tip(project))
            self.hook.setToolTip(hook_tip(project))
            self.pace.setText(pace_title(project))     # C.16: "Pacing" for an article
            self.pace.setToolTip(pace_tip(project))
            self.engage.setToolTip(engage_tip(project))
            self.setups.setToolTip(setups_tip(project))
            from src.ui import objections_ui                        # Z.7: an argued form only
            objections_ui.sync(self.objections, project, getattr(ce, "chapter", None)
                               if ce is not None else None)
            chosen = ct.choice()
            if chosen is None:
                self.model.setText("Model: none")
                self.model.short_text = "No model"     # G.19: at 150%, not "Model: n…"
                from src.ai import own_machines            # L.6: a kept project says why
                note = own_machines.none_note()
                self.model.setToolTip("Model: none is set up, so each test gives what the app "
                                      "can show without one. Change… to choose one."
                                      + (f" {note}" if note else ""))
            else:
                self.model.setText(f"Model: {chosen.short or chosen.name}")
                self.model.short_text = ""
                where = {"session": "chosen for this session (Change…)",
                         "Character": "your Character task model (Settings)",
                         "General": "your General task model (Settings)",
                         "default": "your default model (Settings)"}.get(chosen.source, "")
                if chosen.source == "home":                # L.6: the online model passed over
                    from src.ai import own_machines
                    where = own_machines.kept_words(getattr(chosen, "instead_of", "")
                                                    or "An online model",
                                                    chosen.short or chosen.name).rstrip(".")
                self.model.setToolTip(f"Model: {chosen.name}" + (f", {where}." if where else "."))
            self.model.setAccessibleName(self.model.text())
        except Exception as e:                     # never break the ribbon
            print(f"[tests] {e}")

    def _place_reader(self, after: Any) -> None:
        """C.15: 👁 Reader ▾ right after ``after`` (Scene ▾, or a true story's
        📄 Passage ▾), so the row reads in the tab's order in both."""
        flow = self.flow
        if flow.indexOf(self.reader) == flow.indexOf(after) + 1:
            return
        item = flow.takeAt(flow.indexOf(self.reader))
        if item is None:
            return
        flow.insertWidget(flow.indexOf(after) + 1, self.reader)
        self.reader.show()

    def sync_narration(self) -> None:
        """C.12: Whose narration? is offered when two narrators have planned
        chapters with enough narration; otherwise greyed, its tooltip saying
        what is needed."""
        try:
            ce = self.ce()
            project = getattr(ce, "project", None) if ce is not None else None
            from src.ai import whose_narration as wn
            why = wn.why_not(project) if project is not None else wn.needs_words(None)
            self.narration.setEnabled(not why)
            self.narration.setToolTip(why or narration_tip(project))
        except RuntimeError:
            pass
        except Exception as e:
            print(f"[tests] {e}")

    def fit(self, width: Optional[int] = None) -> None:
        """Fold Emotion, Personality and Interview into 🎭 Character ▾ when
        the row's buttons, the Model line and Change… do not fit on one line;
        unfold when they do (measured at full width, so it does not flicker)."""
        try:
            if self.voice.isHidden():                # a true story: no character buttons
                return
            page = self.flow.parentWidget()
            if page is None or not page.isVisible():
                return                             # measured once shown and styled
            width = page.width() if width is None else width
            if width <= 0:
                return
            gap = self.flow.spacing()
            parts = [self.emotion, self.personality, self.voice, self.scene, self.reader,
                     self.interview, self.change]
            for w in parts + [self.model]:
                w.ensurePolished()                 # a hint asked before the style is stale
            need = (sum(w.sizeHint().width() for w in parts)
                    + self.model.minimumSizeHint().width() + gap * len(parts))
            fold = need > width
            if fold == self.folded:
                return
            self.folded = fold
            self.emotion.setVisible(not fold)
            self.personality.setVisible(not fold)
            self.interview.setVisible(not fold)    # G.19: inside 🎭 Character ▾ there
            self.character.setVisible(fold)
        except RuntimeError:                       # deleted meanwhile
            pass
        except Exception as e:
            print(f"[tests] {e}")

    def _fill_test_menu(self) -> None:
        try:
            menu = self.test_menu
            menu.clear()
            ce = self.ce()
            project = getattr(ce, "project", None) if ce is not None else None
            people = _people_first(ce, project)
            if not people:
                a = menu.addAction("No characters yet")
                a.setEnabled(False)
                return
            for c in people:
                sub = menu.addMenu(c.name)
                for e in cp.EMOTIONS:
                    if e == "flat":
                        continue
                    act = sub.addAction(e)
                    act.triggered.connect(lambda _=False, ch=c, em=e: run(
                        self.ce(), ct.TEST, character=ch, emotion=em))
                sub.addSeparator()
                act = sub.addAction(A_SITUATION)
                act.triggered.connect(lambda _=False, ch=c: _ask_situation(self.ce(), ch))
        except Exception as e:
            print(f"[tests] {e}")

    def _fill_interview_menu(self, menu: Any = None) -> None:
        """🎤 Interview ▾ (C.2): each character, those in the highlight first;
        the interview opens in the AI Assistant. ``menu``: the folded row's
        🎭 Character ▾ ▸ 🎤 Interview (G.19)."""
        try:
            menu = self.interview_menu if menu is None else menu
            menu.setProperty(WRITERS_WORDS, True)
            menu.clear()
            ce = self.ce()
            project = getattr(ce, "project", None) if ce is not None else None
            people = _people_first(ce, project)
            if not people:
                a = menu.addAction("No characters yet")
                a.setEnabled(False)
                return
            from src.ui import interview_chat
            for c in people:
                act = menu.addAction(c.name)
                act.setToolTip(f"Interview {c.name} in Chat.")
                act.triggered.connect(lambda _=False, ch=c: interview_chat.open_for(
                    self.ce(), ch))
        except Exception as e:
            print(f"[tests] {e}")

    def _fill_change_menu(self) -> None:
        fill_change_menu(self.change_menu, lambda: _open_settings(self.ce()))


class _Fitter(QObject):
    """Refits the row when its page is resized (a child of the page, so it
    goes when the page goes)."""

    def __init__(self, row: "_Row", page: Any):
        super().__init__(page)
        self._row = weakref.ref(row)
        page.installEventFilter(self)

    def eventFilter(self, obj, event) -> bool:                # noqa: N802 (Qt)
        try:
            kind = event.type()
            if kind in (QEvent.Type.Resize, QEvent.Type.FontChange, QEvent.Type.Show):
                row = self._row()
                if row is not None:
                    row.fit(event.size().width() if kind == QEvent.Type.Resize else None)
        except Exception as e:                     # never escape a filter
            print(f"[tests] {e}")
        return False


def fill_change_menu(menu: QMenu, open_settings) -> None:
    """Change…'s menu (the ribbon's, and the interview's, C.2): as in
    Settings, the models already downloaded, the task servers, Use for
    Character tasks and Get a model…."""
    try:
        menu.clear()
        now = ct.session_spec()
        settings = ct._settings_choice()
        a = menu.addAction(f"{FROM_SETTINGS}: {settings.short if settings else 'none'}")
        a.setCheckable(True)
        a.setChecked(not now)
        a.setToolTip(settings.name if settings else "No model is set up in Settings.")
        a.triggered.connect(lambda _=False: change_model(None))
        models = ct.downloaded_models()
        if models:
            menu.addSection("Downloaded")
            for display, spec in models:
                act = menu.addAction(display)
                act.setCheckable(True)
                act.setChecked(now == spec)
                act.triggered.connect(lambda _=False, s=spec: change_model(s))
        servers = ct.task_servers()
        if servers:
            menu.addSection("Task servers")
            for display, spec in servers:
                act = menu.addAction(display)
                act.setCheckable(True)
                act.setChecked(now == spec)
                act.triggered.connect(lambda _=False, s=spec: change_model(s))
        menu.addSeparator()
        use = menu.addAction(USE_FOR_CHARACTER)
        use.setToolTip("Save this session's choice as your Character task model "
                       "(Settings); nothing else changes.")
        use.setEnabled(bool(now))
        use.triggered.connect(lambda _=False: use_for_character())
        get = menu.addAction(GET_A_MODEL)
        get.setToolTip("Open Settings, where Local Models downloads one.")
        get.triggered.connect(lambda _=False: open_settings())
    except Exception as e:
        print(f"[tests] {e}")


def install(ce: Any, ribbon: Any) -> Optional[_Row]:
    """The call line at the end of ``write_ribbon._build``."""
    try:
        if TAB not in ribbon.rows:
            return None
        row = _Row(ce, ribbon)
        ce.tests_row = row
        return row
    except Exception as e:                         # the tab stays empty, never broken
        print(f"[tests] the Tests tab was not filled: {e}")
        return None


def who_tip() -> str:
    """Who said it?'s tooltip: what it reads, and the scan's figure (T6)."""
    return ("Who said it?: with the speaker tags hidden, can the voices still be told apart? "
            "Reads the highlight, or the scene at the cursor. Try it yourself, or let the "
            f"model guess; without a model, a scan: {cp.who_scan_figure()}.")


def narration_tip(project: Any = None) -> str:
    """Whose narration?'s tooltip: the two questions, and the scan's figure
    (T6); the kind's word for the chapter."""
    from src.ai import prompts_narration as pn, whose_narration as wn
    ch, chs = wn.chapter_word(project), wn.chapter_word(project, plural=True)
    return (f"Whose narration?: with the dialogue and the narrators' names removed, can a "
            f"reader tell whose {ch} they are in from the telling alone? Reads the highlight, "
            f"or the scene at the cursor, and eight passages spread through the narrators' "
            f"{chs}, each set beside its {ch}'s planned point of view. Try it yourself, or let "
            f"the model guess; without a model, a scan: {pn.narration_scan_figure()}.")


def whose_head_tip(project: Any = None) -> str:
    """Whose head?'s tooltip: what it reads, and the scan's figure (T6); the
    kind's word for the chapter."""
    from src.ai import whose_head
    chapter = whose_head._chapter_word(project)
    return ("Whose head?: whose point of view each paragraph is in, and where the narration "
            "slips into someone else's thoughts. Reads the highlight, or the scene at the "
            f"cursor, against the point of view in the {chapter}'s plan; without a model, a "
            f"scan: {cp.pov_scan_figure()}.")


def wants_tip() -> str:
    """Wants and subtext's tooltip: what it reads, and what it gives without
    a model (not a scan: it judges nothing)."""
    return ("Wants and subtext: in an exchange, what each speaker wants, what they say, and "
            "what they leave unsaid. Reads the highlight, or the exchange at the cursor. "
            "Without a model, their goals from their notes and what the text shows: their "
            "share of the talk, questions left unanswered, changes of subject, lines that "
            "trail off.")


def tone_tip(project: Any = None) -> str:
    """Tone's tooltip: what it reads, that it is the passage's mood (not
    what the characters feel), and the scan's figure (T6)."""
    from src.ai import passage_tone
    chapter = passage_tone._chapter_word(project)
    return ("Tone: the mood the passage puts a reader in, from its words, rhythm and images, "
            "and where it turns. Reads the highlight, or the scene at the cursor, and sets it "
            f"beside the tone in the {chapter}'s plan; what each character feels is Emotion's. "
            f"Without a model, a scan: {cp.tone_scan_figure()}.")


def senses_tip(project: Any = None) -> str:
    """Senses' tooltip: what it counts, that it is information, what a model
    adds, and the scan's figure (T6)."""
    from src.ai import senses
    whole = senses.manuscript_word(project)
    return ("Senses: which of sight, sound, smell, taste and touch the passage uses, sentence "
            "by sentence in the narration (the dialogue left out), paragraph by paragraph, "
            f"and which it never does; beside the whole {whole} when you ask. Reads the "
            "highlight, or the scene at the cursor. Information, not a flag. A model takes "
            "figures of speech (“a cold stare”) out of the counts. Without a model, a scan: "
            f"{senses.figure()}.")


def knows_tip(project: Any = None) -> str:
    """Who knows what's tooltip: it reads the whole chapter (the kind's
    word), what it gives without a model, and the scan's figure (T6)."""
    from src.ai import prompts_knows, who_knows
    chapter = who_knows.chapter_word(project)
    return (f"Who knows what: in this {chapter}, what each character knows, doesn't know and "
            f"assumes, from the facts of this {chapter} and the ones before it and who was in "
            f"the scene. Reads the whole {chapter}, whatever is highlighted. Without a model, "
            f"your material and a scan: {prompts_knows.knows_scan_figure()}.")


def facts_tip(project: Any = None) -> str:
    """Check against the facts' tooltip: what it reads (the kind's word),
    what it gives without a model, and the scans' figures (T6)."""
    from src.ai import facts_check, prompts_facts as pf
    chapter = facts_check.chapter_word(project)
    return (f"Check against the facts: does the highlight (or the scene at the cursor) say "
            f"anything different from what the earlier {chapter}s and the character pages "
            f"established? The book check's findings are shown when it has read this "
            f"{chapter} as it is now. Without a model, two scans: sentences that touch a fact "
            f"({pf.touch_scan_figure()}), and a colour or a number that differs from a "
            f"character's page ({pf.page_scan_figure()}).")


def aloud_tip(project: Any = None) -> str:
    """Say it aloud's tooltip: what it reads for this kind, that it needs no
    model, and the checks' figures (T6)."""
    from src.ai import say_aloud as sa
    mode = sa.reads(project)
    what = {sa.SPOKEN: "the spoken lines, grouped by speaker (a tick on the card reads the "
                       "narration too, for an audiobook)",
            sa.HEARD: "the words as they are heard, cues and speaker labels left out",
            sa.ALL: "every paragraph"}[mode]
    return ("Say it aloud: which lines trip the tongue or run out of breath, how long each "
            f"takes to say, and the longest without a breath. Reads {what}, in the highlight "
            "or the scene at the cursor, with the checks for the ear whether or not they are "
            "ticked; it adds no mark to the page. No model is needed. On the marked scripts, "
            f"{sa.figure()}.")


def hook_tip(project: Any = None) -> str:
    """Hook and opening's tooltip: what it reads (the kind's words: 300
    words, or 30 seconds), what it gives without a model, and the scan's
    figure (T6)."""
    from src.ai import hook_opening as ho
    chapter = ho.chapter_word(project)
    opening = (f"its first {ho.opening_seconds()} seconds" if ho.spoken(project)
               else f"its first {ho.OPENING_WORDS} words")
    return (f"Hook and opening: what catches {ho.reader(project)} in these lines, what they "
            f"promise, how strongly they pull, and where the reader waits. Reads the "
            f"highlight, or the open {chapter}'s opening ({opening}); when the words run to "
            f"the {chapter}'s end, its ending too. Without a model, the first sentence and a "
            f"scan: {ho.figure(project)}.")


def pace_title(project: Any = None) -> str:
    """C.16: "Pacing and tension", or "Pacing" for an article."""
    from src.ai import passage_pace
    return passage_pace.title(project)


def pace_tip(project: Any = None) -> str:
    """Pacing and tension's tooltip: what it reads, what it gives without a
    model (the measures), and what a model adds (T5)."""
    from src.ai import passage_pace as pp
    from src.ai import senses
    chapter = pp.chapter_word(project)
    whole = senses.manuscript_word(project)
    what = ("sentence and paragraph length, paragraph by paragraph, in seconds at your "
            "speaking pace" if pp.spoken(project) else
            "sentence and paragraph length, paragraph by paragraph, and the share of dialogue")
    said = (f"{pp.title(project)}: how fast the highlight (or the scene at the cursor) moves: "
            f"{what}, beside the open {chapter}'s and the whole {whole}'s (and the genre's, "
            "where its figures are set). Measures, not a judgement.")
    if not pp.reads_tension(project):
        return said + " An article has no tension reading."
    return (said + " Where the tension rises and lets go, paragraph by paragraph, on the "
            "tension curve's scale: a model reads it, or the tension curve's own reading is "
            "shown when it is current and the words are whole scenes.")


def engage_tip(project: Any = None) -> str:
    """Reader engagement's tooltip: what it reads, what it gives without a
    model (the scan's figure, T6), and what a model adds (T5)."""
    from src.ai import prompts_engage as pe
    from src.ai import reader_engagement as re_
    who = re_.audience(project)
    return (f"Reader engagement: where a {who} is held, where they drift and where they would "
            "skim, paragraph by paragraph, in the highlight or the scene at the cursor. A model "
            f"reads it as one {who} would; beside it, the book check's pull for the "
            f"{re_.chapter_word(project)} where one is stored. Without a model, a scan of "
            f"where a {who} may drift: {pe.scan_figure()}. {re_.one_view(project)}")


def setups_tip(project: Any = None) -> str:
    """Setups and payoffs' tooltip: what it reads, what it gives without a
    model (the scan's figure, T6), and what a model adds (T5)."""
    from src.ai import prompts_setups as ps
    from src.ai import setups_payoffs as sp
    word = sp.chapter_word(project)
    words = sp.chapter_word(project, plural=True)
    said = (f"Setups and payoffs: what the highlight (or the scene at the cursor) sets up, what "
            f"it pays off, and whether the rest of the {words} come back to it. A model lists "
            f"the setups (a question, a threat, a promise, a secret, an object) and the earlier "
            f"setups the book check recorded that it pays off; the app then looks in the later "
            f"{words} for each one. Without a model, a scan of the names and things here: only "
            f"here, first in an earlier {word}, or again in a later one ({ps.scan_figure()}).")
    if project is not None and sp.series_kind(project):
        said += " In a series, the promises made here and the earlier ones it returns to."
    return said


def cold_tip(project: Any = None) -> str:
    """Cold read's tooltip: what it reads, that the model is given nothing
    else, Copy for a reader, and the scan's figure (T6)."""
    from src.ai import cold_read
    return cold_read.word(project, (
        "Cold read: what a first reader understands from these words alone: who, where, "
        "when, what happened, what is coming and what is unclear. Reads the highlight, or "
        "the scene at the cursor; a model is given nothing but the words. Copy for a reader "
        "puts them on the clipboard with six questions, to send to a person. Without a "
        f"model, a scan: {cp.cold_scan_figure()}."))


def _people_first(ce: Any, project: Any) -> List[Any]:
    """The project's characters, those in the highlight (or paragraph) first."""
    everyone = ct.characters(project)
    passage = passage_of(ce) if ce is not None else None
    here = ct.in_passage(project, passage.text) if passage is not None else []
    return here + [c for c in everyone if c not in here]


def _ask_situation(ce: Any, character: Any) -> None:
    if ce is None:
        return
    text, ok = QInputDialog.getText(ce, TEST_AN_EMOTION,
                                    f"The situation for {character.name}, in a sentence:")
    if ok and text.strip():
        run(ce, ct.TEST, character=character, situation=text.strip())


def _open_settings(ce: Any) -> None:
    try:
        win = ce.window() if ce is not None else None
        show = getattr(win, "_show_settings", None)
        if show is not None:
            show()
    except Exception as e:
        print(f"[tests] {e}")


def open_change(ce: Any) -> None:
    """A card's Change…: the same menu as Feedback's More reports ▾ has."""
    row = getattr(ce, "tests_row", None)
    if row is None:
        return
    try:
        way = getattr(ce, "feedback_one_way", None)
        if way is not None:                        # LF.6: under More reports ▾
            way.open_menu(row.change.menu())
            return
        from src.ui import write_ribbon
        write_ribbon.show_tab(ce, TAB)
        row.change.showMenu()
    except Exception as e:
        print(f"[tests] {e}")


def change_model(spec: Optional[str]) -> None:
    """Change…: this session's model (None: as in Settings)."""
    if (spec or None) == ct.session_spec():
        return
    ct.let_go_of_other_model()
    ct.set_session(spec)
    for row in list(_ROWS):
        row.sync()


def use_for_character() -> bool:
    ok = ct.use_for_character(ct.session_spec() or "")
    if ok:
        ct.set_session(None)                       # the setting now says the same
        for row in list(_ROWS):
            row.sync()
    return ok


# ── The words a test reads ─────────────────────────────────────────────

def scene_of(ce: Any) -> Optional[cp.Passage]:
    """The highlighted words, or the scene at the cursor (C.4: dialogue
    needs more than one paragraph; the card says which scene)."""
    editor = ce.editor
    if editor.textCursor().hasSelection():
        return passage_of(ce)
    from src.ai import emotion_report
    from src.ai.passage_critique import qt_to_py_index
    text = editor.toPlainText()
    pos = qt_to_py_index(text, editor.textCursor().position())
    scenes = emotion_report.scenes_of(getattr(ce, "project", None), getattr(ce, "chapter", None),
                                      text)
    n, (a, b) = next(((i, s) for i, s in enumerate(scenes, 1) if s[0] <= pos < s[1]),
                     (len(scenes), scenes[-1]))
    seg = text[a:b]
    lead = len(seg) - len(seg.lstrip())
    seg = seg.strip()
    if not seg:
        return None
    title = getattr(getattr(ce, "chapter", None), "title", "") or ""
    return cp.Passage(seg, a + lead, True, title, scene=n, scenes=len(scenes))


def exchange_of(ce: Any) -> Optional[cp.Passage]:
    """C.7: the highlighted words, or the exchange at the cursor (the run of
    dialogue around it, in its scene); the scene when the cursor is not in
    an exchange."""
    scene = scene_of(ce)
    if scene is None or not scene.at_cursor:
        return scene
    from src.ai import wants_subtext
    from src.ai.passage_critique import qt_to_py_index
    text = ce.editor.toPlainText()
    pos = qt_to_py_index(text, ce.editor.textCursor().position())
    got = wants_subtext.exchange_in(text, pos, scene.start, scene.end)
    if got is None:
        return scene
    a, b = got
    return cp.Passage(text[a:b], a, True, scene.title, scene=scene.scene, scenes=scene.scenes,
                      exchange=True)


def hook_of(ce: Any) -> Optional[cp.Passage]:
    """C.15: the highlighted words, or the open chapter's opening (its first
    300 words; a spoken kind's first 30 seconds)."""
    if ce.editor.textCursor().hasSelection():
        got = passage_of(ce)
        if got is not None and not got.at_cursor:
            return got
    from src.ai import hook_opening
    return hook_opening.opening_of(getattr(ce, "project", None), ce.editor.toPlainText(),
                                   getattr(getattr(ce, "chapter", None), "title", "") or "")


def knows_of(ce: Any) -> Optional[cp.Passage]:
    """C.9: the whole chapter, whatever is highlighted (the card says so)."""
    from src.ai import who_knows
    return who_knows.chapter_passage(getattr(ce, "project", None), ce.editor.toPlainText(),
                                     getattr(getattr(ce, "chapter", None), "title", "") or "")


def passage_of(ce: Any) -> Optional[cp.Passage]:
    """The highlighted words, or the paragraph at the cursor; None when
    there is nothing there."""
    from src.ai.passage_critique import qt_to_py_index
    editor = ce.editor
    text = editor.toPlainText()
    cursor = editor.textCursor()
    title = getattr(getattr(ce, "chapter", None), "title", "") or ""
    if cursor.hasSelection():
        a = qt_to_py_index(text, cursor.selectionStart())
        b = qt_to_py_index(text, cursor.selectionEnd())
        seg = text[a:b]
        lead = len(seg) - len(seg.lstrip())
        seg = seg.strip()
        if seg:
            return cp.Passage(seg, a + lead, False, title)
    pos = qt_to_py_index(text, cursor.position())
    start = text.rfind("\n", 0, pos) + 1
    end = text.find("\n", pos)
    end = len(text) if end < 0 else end
    seg = text[start:end]
    lead = len(seg) - len(seg.lstrip())
    seg = seg.strip()
    if not seg:
        return None
    return cp.Passage(seg, start + lead, True, title)


# ── Running a test ─────────────────────────────────────────────────────

def run(ce: Any, kind: str, character: Any = None, emotion: str = "",
        situation: str = "") -> Optional[Dict[str, Any]]:
    """A button was pressed. Returns the plain result when there is no
    model (made at once), else None (the model's arrives later)."""
    try:
        return _run(ce, kind, character, emotion, situation)
    except Exception as e:                         # never escape a slot
        print(f"[tests] {e}")
        return None


def _run(ce: Any, kind: str, character: Any, emotion: str, situation: str):
    if ce is None:
        return None
    project, chapter = getattr(ce, "project", None), getattr(ce, "chapter", None)
    row = getattr(ce, "tests_row", None)
    if not ct.offered(project) and kind not in ct.PASSAGE_KINDS:
        tests_cards.say(ce, ct.TRUE_STORY)
        return None
    passage = None
    if kind != ct.TEST:
        passage = (knows_of(ce) if kind in (ct.KNOWS, ct.OBJECTIONS) else   # Z.7: the whole part
                   hook_of(ce) if kind == ct.HOOK else          # C.15: or the opening
                   exchange_of(ce) if kind == ct.WANTS else
                   scene_of(ce) if kind in SCENE_KINDS else passage_of(ce))
        if passage is None and kind == ct.KNOWS:
            from src.ai import who_knows
            tests_cards.say(ce, f"This {who_knows.chapter_word(project)} has no words to read "
                                "yet.")
            return None
        if passage is None:
            tests_cards.say(ce, "Highlight some words first, or put the cursor in a paragraph.")
            return None
    if row is not None and row.task is not None:
        tests_cards.say(ce, "One test at a time: wait for this one, or Cancel it.")
        return None
    request = {"kind": kind, "character": character, "emotion": emotion,
               "situation": situation, "passage": passage}
    if kind in SCENE_KINDS:                        # C.4 reads the manuscript around it
        request["text"] = ce.editor.toPlainText()
    # T2: once, now, by name only (C.13's checks for the ear need none)
    chosen = ct.choice() if ct.uses_model(kind, project) else None   # C.16: an article's Pacing
    if chosen is None:
        res = _plain(project, chapter, request)
        tests_cards.add(ce, res)
        read_once_ui.with_plain(ce, request)        # L.5: a stored reading, above it
        return res
    if _from_book_check(ce, request):
        return None
    _start(ce, row, chosen, request)
    return None


def _from_book_check(ce: Any, request: Dict[str, Any]) -> bool:
    """C.5: the book check's stored slips, when current for these words, with
    no new call (the model is not even loaded)."""
    kind = request.get("kind")
    if kind not in (ct.POV, ct.FACTS, ct.HOOK, ct.PACE, ct.SETUPS) or request.get("fresh"):
        return False
    if kind == ct.SETUPS:                          # C.18: the chapter digest's setups here
        from src.ai import setups_payoffs
        res = setups_payoffs.from_book_check(ce.project, request["passage"], ce.chapter,
                                             request.get("text", ""))
    elif kind == ct.PACE:                            # C.16: the tension curve's stored reading
        from src.ai import passage_pace
        res = passage_pace.from_curve(ce.project, request["passage"], ce.chapter,
                                      request.get("text", ""))
    elif kind == ct.HOOK:                            # C.15: the Opening pages' hook reading
        from src.ai import hook_opening
        res = hook_opening.from_book_check(ce.project, request["passage"], ce.chapter,
                                           request.get("text", ""))
    elif kind == ct.FACTS:                         # C.14: the book check's Continuity
        from src.ai import facts_check
        res = facts_check.from_book_check(ce.project, request["passage"], ce.chapter,
                                          request.get("text", ""))
    else:
        from src.ai import whose_head
        res = whose_head.from_book_check(ce.project, request["passage"], ce.chapter,
                                         request.get("text", ""))
    if res is None:
        return False
    res["_request"] = request
    if kind == ct.POV:                             # C.14's is the book check's own: kept there
        ct.store(ce.project, res)
    tests_cards.add(ce, res)
    return True


def _about(request: Dict[str, Any]) -> str:
    c = request.get("character")
    if c is None:
        return ""
    if request.get("situation"):
        return f"{c.name}: a situation"
    return f"{c.name}: {cp.emotion_of(request.get('emotion', ''))}"


def _plain(project: Any, chapter: Any, request: Dict[str, Any], notice: str = ""):
    res = ct.plain_for(request["kind"], project, request.get("passage"), chapter,
                       notice=notice, character=request.get("character"),
                       about=_about(request), text=request.get("text", ""))
    res["_request"] = request
    return res


def _start(ce: Any, row: Any, chosen: ct.Choice, request: Dict[str, Any]) -> None:
    from src.ui.background import run_background
    project, chapter = ce.project, ce.chapter
    kind = request["kind"]
    passage = request.get("passage")
    card = {"kind": kind, "model": chosen.name, "short": chosen.short,
            "what": passage.what() if passage else "",
            "title": getattr(chapter, "title", "") or "", "about": _about(request),
            "waiting": False}
    if kind == ct.OBJECTIONS:                       # Z.16: "A reviewer's objections" for a paper
        from src.ai import objections; card["test_title"] = objections.title(project)
    limit = ct.LINE_LIMIT_S if kind == ct.TEST else ct.READING_LIMIT_S
    state = {"elapsed": 0, "over": False}
    second = request.get("second")                  # L.4: Ask another model ▾
    if second:
        card.update(beside=second.get("beside", ""), on_device=second.get("on_device", False))

    def work(task):
        llm = ct.build_llm(chosen)
        if llm is None:
            raise _Unbuilt()
        if task.stopping:
            return None
        from src.ai import task_model
        if second:
            from src.ai import second_reading
            second_reading.plain_errors(llm)
            got = ask(task, llm)
            if isinstance(got, dict):
                got.update(second_reading.extras(llm))
            return task_model.say_stood_in(llm, got)
        return task_model.say_stood_in(llm, ask(task, llm))      # L4: a stand-in says so

    def ask(task, llm):
        if kind == ct.TEST:
            return ct.model_test(llm, project, request["character"], chapter,
                                 request.get("emotion", ""), request.get("situation", ""))
        if kind == ct.VOICE:
            return ct.model_voice(llm, project, passage, chapter, task=task)
        if kind in (ct.WHO, ct.COLD, ct.TONE, ct.KNOWS, ct.FACTS, ct.NARRATION, ct.HOOK,
                    ct.PACE, ct.ENGAGE, ct.SETUPS, ct.OBJECTIONS):
            return ct.RUNNERS[kind](llm, project, passage, chapter,
                                    text=request.get("text", ""))
        return ct.RUNNERS[kind](llm, project, passage, chapter)

    def done(res, error):
        _finish(ce, row)
        if not tests_cards._alive(ce) or getattr(ce.chapter, "id", None) != \
                getattr(chapter, "id", None):
            return                                  # rule 15: not the chapter it was made for
        if second:                                  # L.4: the first card stays as it was
            from src.ui import second_reading_ui
            second_reading_ui.landed(ce, chosen, request, res, error,
                                     unbuilt=error == _Unbuilt.MESSAGE)
            return
        if error or res is None:
            unbuilt = error == _Unbuilt.MESSAGE
            res = _plain(project, chapter, request,
                         notice=ct.why_failed(chosen.name, _Error(error), unbuilt=unbuilt))
            tests_cards.add(ce, res)
            read_once_ui.with_plain(ce, request)    # L.5: a stored reading, above it
            return
        res["_request"] = request
        res["_spec"] = chosen.spec                    # L.4: not offered again beside it
        ct.store(project, res)
        read_once_ui.beside(ce, res)                  # L.5: another model's, on one card
        tests_cards.add(ce, res)

    def tick():
        try:
            if row is None or row.task is None:
                return
            from src.ai import device_lock
            waiting = device_lock.waiting()
            if waiting != card["waiting"]:
                card["waiting"] = waiting
                tests_cards.running(ce, card, show=False)
            if waiting:
                return                              # M.1's wait is not counted (T3)
            state["elapsed"] += 1
            if state["elapsed"] >= limit and not state["over"]:
                state["over"] = True
                task = row.task
                if task is not None:
                    task.stop()
                _finish(ce, row)
                if second:                          # L.4: one sentence on the first card
                    from src.ui import second_reading_ui
                    second_reading_ui.failed(ce, request, second_reading_ui.why(
                        chosen.name, timed_out=True))
                    return
                res = _plain(project, chapter, request,
                             notice=ct.why_failed(chosen.name, timed_out=True))
                tests_cards.add(ce, res)
                read_once_ui.with_plain(ce, request)   # L.5
        except Exception as e:
            print(f"[tests] {e}")

    tests_cards.running(ce, card)
    timer = QTimer(ce)
    timer.setInterval(1000)
    timer.timeout.connect(tick)
    if row is not None:
        row.timer = timer
        row.request = request
    task = run_background(work, done, owner=ce, label="tests")
    if row is not None:
        row.task = task                             # its answer arrives as an event, later
    timer.start()


class _Unbuilt(Exception):
    MESSAGE = "__no_model_built__"

    def __init__(self):
        super().__init__(self.MESSAGE)


class _Error(Exception):
    """The worker's error message, carried to ``why_failed`` (an unreadable
    answer keeps its own words)."""

    def __new__(cls, message: str):
        if message and message.startswith(cp.UNREADABLE):
            return cp.Unreadable()
        return super().__new__(cls, message)


def _finish(ce: Any, row: Any) -> None:
    if row is not None:
        if row.timer is not None:
            try:
                row.timer.stop()
                row.timer.deleteLater()
            except RuntimeError:
                pass
        row.timer = None
        row.task = None
    if tests_cards._alive(ce):
        tests_cards.running(ce, None, show=False)


def cancel(ce: Any) -> None:
    """Cancel: the run is let go (its answer, if it comes, is dropped)."""
    row = getattr(ce, "tests_row", None)
    if row is None or row.task is None:
        return
    try:
        row.task.stop()
        from src.ai import device_lock
        if device_lock.waiting():
            device_lock.cancel_waits()
    except Exception as e:
        print(f"[tests] {e}")
    _finish(ce, row)
    tests_cards.say(ce, "Cancelled.")


def retry(ce: Any, res: Dict[str, Any]) -> None:
    """A card's Try again: the same test of the same words."""
    request = res.get("_request") or read_once_ui.request_for(ce, res)   # L.5: Read again
    if not request:
        tests_cards.say(ce, "Highlight the words again and press the test's button.")
        return
    _rerun(ce, request)


def _rerun(ce: Any, request: Dict[str, Any]) -> None:
    row = getattr(ce, "tests_row", None)
    if row is not None and row.task is not None:
        tests_cards.say(ce, "One test at a time: wait for this one, or Cancel it.")
        return
    if request.get("kind") in SCENE_KINDS:
        request = dict(request, text=ce.editor.toPlainText())
    if request.get("kind") == ct.KNOWS and knows_of(ce) is not None:
        request["passage"] = knows_of(ce)          # C.9: the chapter as it is now
    if request.get("kind") == ct.HOOK and getattr(request.get("passage"), "at_cursor", False):
        now = hook_of(ce)                          # C.15: the opening as it is now
        if now is not None and now.at_cursor:
            request["passage"] = now
    chosen = ct.choice() if ct.uses_model(request.get("kind"), ce.project) else None
    if chosen is None:
        tests_cards.add(ce, _plain(ce.project, ce.chapter, request))
        read_once_ui.with_plain(ce, request)        # L.5
        return
    if _from_book_check(ce, request):
        return
    _start(ce, row, chosen, request)
