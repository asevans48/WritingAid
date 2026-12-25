"""Check the book with the model (piece 2.3): the estimate and the choice.

The scan runs by itself whenever the Critique tab opens. Judging with a
model is the writer's choice, because on a local or home-server model it can
take a long time: "Check the book with the model…" (a link in the
scorecard's note, no new button) shows an estimate first. While it runs,
Check readiness becomes Stop, the grid fills as each chapter finishes, and
each chapter's result is saved as it finishes, so stopping or closing the
app loses nothing and the next run carries on from where it stopped.

An option in the same dialog keeps judging changed chapters in the
background while the writer works (off by default).
"""

from __future__ import annotations

from typing import Optional, Tuple

BACKGROUND_KEY = "critique/judge_in_background"
TESTS_KEY = "critique/read_for_tests"          # L.5: and read it for the Tests tab
TESTS_TICK = "And read it for the tests in Feedback"
TESTS_TIP = ("After the check, the same model reads each chapter for the tests in Feedback (Who "
             "knows what, Hook and opening, and each scene's Tone, Pacing and Setups). "
             "What it finds is kept and shown when you press a test, even with no model "
             "or the server off. Unchanged chapters are not read again.")
READER_KEY = "critique/read_with_reader_eye"   # P.7: and read it with a reader's eye
READER_TICK = "And read it with a reader's eye"
READER_TIP = ("After the check, the same model reads each chapter as a first reader "
              "(Feedback's Reader's eye): where a reader is hooked, where they may put the "
              "book down, and how the chapter leaves them. One request a chapter. It is kept "
              "and shown in the scorecard's Hooks and drop-offs row, the editorial letter and "
              "Feedback, even with no model or the server off. Chapters already read as "
              "they are now are not read again.")
# The story read (which also records the chapter's facts for the style
# sheet), the chapter's outline, proofreading, and about one request per
# stage with findings.
REQUESTS_PER_CHAPTER = 7
REQUESTS_PER_CHAPTER_LOCAL = 13   # a compact model proofreads in smaller pieces (L.3)
SECONDS_LOCAL = (15, 45)          # per request, a rough range
SECONDS_CLOUD = (3, 8)


def ai_available() -> bool:
    try:
        from src.config.ai_config import get_ai_config
        return not get_ai_config().is_ai_disabled()
    except Exception:
        return False


def _minutes(seconds: float) -> str:
    if seconds < 90:
        return "about a minute"
    minutes = round(seconds / 60)
    if minutes < 90:
        return f"about {minutes} minutes"
    return f"about {seconds / 3600:.1f} hours"


# proofread.CHUNK_WORDS_COMPACT and CHUNK_WORDS (a test keeps them equal; not
# imported here, so the box opens without loading the model code)
CHUNK_WORDS_COMPACT, CHUNK_WORDS = 350, 1200
_WHERE = {"device": "on this computer", "server": "on your server", "online": "online"}


def _what_happens(todo: int, size: Optional[str], where: str) -> str:
    """L.3: the requests and time for the model the book check will use, by
    its prompt size (pieces of 350 words for a compact model, 1,200
    otherwise), whichever machine it is on."""
    compact = size == "compact"
    requests = todo * (REQUESTS_PER_CHAPTER_LOCAL if compact else REQUESTS_PER_CHAPTER)
    seconds = SECONDS_CLOUD if where == "online" else SECONDS_LOCAL
    time = _minutes(requests * sum(seconds) / 2)
    where_words = _WHERE.get(where, "")
    pieces = (f"it gets the short prompts, so it proofreads in pieces of "
              f"{CHUNK_WORDS_COMPACT:,} words" if compact
              else f"it proofreads in pieces of {CHUNK_WORDS:,} words")
    return (f"about {requests} requests. That's {time}" + (f" {where_words}" if where_words
                                                             else "") + f": {pieces}.")


def requests_for(todo: int, size: Optional[str]) -> int:
    """The requests a run makes (the figure the estimate gives)."""
    return todo * (REQUESTS_PER_CHAPTER_LOCAL if size == "compact" else REQUESTS_PER_CHAPTER)


def send_line(project, scope, texts, todo: int, total: int,
              sized: Tuple[Optional[str], str], model: Tuple[str, str]
              ) -> Tuple[str, Tuple[Optional[str], str]]:
    """L.6: (the box's line, the size and place it will really run at).
    For an online model: "This sends all 31 chapters (about 92,000 words) to
    Claude, in about 217 requests." For a project kept on the writer's own
    machines: which model is used instead, or that none is. Else no line.
    ``model``: (where, name) of the model the run will use, unbuilt."""
    from src.ai import own_machines as om
    where, name = model or ("", "")
    if todo == 0 or where != om.ONLINE:
        return "", sized
    if om.kept(project):
        home, spec = om.home_name()
        try:
            from src.ai import character_tests, model_profile
            short = character_tests.short_name(home) if home else ""
            if spec:
                sized = model_profile.size_of_spec(spec)
        except Exception:
            short = home
        return om.kept_words(name, short), (sized if home else (None, ""))
    try:
        from src.ai import readiness as rd
        words = rd.model_work_words(project, scope, texts)
    except Exception as e:
        print(f"[book check] words not counted: {e}")
        return "", sized
    return om.book_line(name, todo, total, words, requests_for(todo, sized[0])), sized


def estimate(todo: int, total: int, size: Optional[str] = None, where: str = "",
             line: str = "") -> str:
    """One plain paragraph: what will be judged and roughly how long.
    ``size`` (L.3): the prompt size of the model that will judge
    (``model_profile.book_size``); without it, both figures as before.
    ``line`` (L.6): what an online model is sent, said under it."""
    if todo == 0:
        return (f"All {total} chapters were judged by the model since they last changed; "
                "nothing new to judge.")
    requests = todo * REQUESTS_PER_CHAPTER
    cloud = _minutes(requests * sum(SECONDS_CLOUD) / 2)
    local = _minutes(todo * REQUESTS_PER_CHAPTER_LOCAL * sum(SECONDS_LOCAL) / 2)
    which = (f"{todo} of {total} chapters" if todo < total else f"all {total} chapters")
    how = (_what_happens(todo, size, where) if size else
           f"about {requests} requests. That's {cloud} with a cloud model, or {local} on a "
           "local or home-server model, which proofreads in smaller pieces.")
    return (f"The model will judge {which} (the others haven't changed since it last did): "
            f"{how}" + (f"\n\n{line}" if line else "") + "\n\nThe model "
            "reads each chapter for character disconnects, plot jumps and continuity against "
            "the facts of the chapters before it, outlines its scenes, proofreads it, and "
            "judges what the scan found.\n\nIt runs in the background, so you can keep "
            "writing. Stop keeps every chapter already judged, and the next run carries on "
            "from there.")


def background_on() -> bool:
    try:
        from src.ui.ui_kit import _settings
        return str(_settings().value(BACKGROUND_KEY, "false")).lower() == "true"
    except Exception:
        return False


def set_background(on: bool) -> None:
    try:
        from src.ui.ui_kit import _settings
        _settings().setValue(BACKGROUND_KEY, "true" if on else "false")
    except Exception:
        pass


def tests_on() -> bool:
    """L.5: the writer's last choice of "And read it for the Tests tab"."""
    try:
        from src.ui.ui_kit import _settings
        return str(_settings().value(TESTS_KEY, "false")).lower() == "true"
    except Exception:
        return False


def set_tests(on: bool) -> None:
    try:
        from src.ui.ui_kit import _settings
        if on or _settings().contains(TESTS_KEY):    # nothing written until it is ticked
            _settings().setValue(TESTS_KEY, "true" if on else "false")
    except Exception:
        pass


def reader_on() -> bool:
    """P.7: the writer's last choice of "And read it with a reader's eye"."""
    try:
        from src.ui.ui_kit import _settings
        return str(_settings().value(READER_KEY, "false")).lower() == "true"
    except Exception:
        return False


def set_reader(on: bool) -> None:
    try:
        from src.ui.ui_kit import _settings
        if on or _settings().contains(READER_KEY):   # nothing written until it is ticked
            _settings().setValue(READER_KEY, "true" if on else "false")
    except Exception:
        pass


def show_corrections_in_editor(widget) -> None:
    """After a model run: the open chapter's underlines take in the
    corrections the model just found (they are ordinary grammar flags)."""
    try:
        ce = widget.window().manuscript_editor.current_chapter_editor
        if ce is not None:
            ce.editor.writing_highlighter.rehighlight()
    except Exception:
        pass                      # no editor open (or the Critique is in its own window)


def make_box(parent, todo: int, total: int,
             sized: Tuple[Optional[str], str] = (None, ""), line: str = ""):
    """(box, the background tick, the Start button), not yet shown."""
    from PyQt6.QtWidgets import QCheckBox, QMessageBox
    box = QMessageBox(parent)
    box.setWindowTitle("Check the book with the model")
    box.setText(estimate(todo, total, *sized, line=line))
    keep = QCheckBox("Also judge changed chapters in the background while I write")
    keep.setChecked(background_on())
    box.setCheckBox(keep)
    box._keep = keep                    # held with the box (a drawn box keeps its tick)
    tests = QCheckBox(TESTS_TICK)       # L.5: one more tick in the same box
    tests.setToolTip(TESTS_TIP)
    tests.setChecked(tests_on())
    reader = QCheckBox(READER_TICK)     # P.7: and one more under it
    reader.setToolTip(READER_TIP)
    reader.setChecked(reader_on())
    _under(box, keep, tests)
    _under(box, tests, reader)
    box._tests = tests
    box._reader = reader
    start = box.addButton("Start" if todo else "Check anyway", QMessageBox.ButtonRole.AcceptRole)
    box.addButton(QMessageBox.StandardButton.Cancel)
    return box, keep, start


def _under(box, above, tick) -> None:
    """Put ``tick`` in the box's grid on the row under ``above``, moving the
    rows below it (the buttons) down one."""
    try:
        grid = box.layout()
        row, col, _rs, span = grid.getItemPosition(grid.indexOf(above))
        below = []
        for i in range(grid.count()):
            r, c, rs_, cs = grid.getItemPosition(i)
            if r > row:
                below.append((grid.itemAt(i).widget(), r, c, rs_, cs))
        for w, *_x in below:
            if w is not None:
                grid.removeWidget(w)
        for w, r, c, rs_, cs in below:
            if w is not None:
                grid.addWidget(w, r + 1, c, rs_, cs)
        grid.addWidget(tick, row + 1, col, 1, span)
    except Exception as e:
        print(f"[book check] {e}")


def confirm(parent, todo: int, total: int,
            sized: Tuple[Optional[str], str] = (None, ""), line: str = "") -> Tuple[bool, bool]:
    """(start, keep judging in the background) from the writer. ``sized``:
    (prompt size, where) of the model that will judge (L.3); ``line``: what
    an online model is sent (L.6)."""
    box, keep, start = make_box(parent, todo, total, sized, line)
    box.exec()
    started = box.clickedButton() is start
    if started:
        set_tests(box._tests.isChecked())    # L.5: read by the scorecard (``tests_on``)
        set_reader(box._reader.isChecked())  # P.7: (``reader_on``)
    return started, keep.isChecked()


# ── The editorial letter on an online model (L.6) ───────────────────

LETTER_WORDS = 4000        # its outline is cut at 24,000 characters (editorial_letter)


def letter_line(project, name: str, chapters: int) -> str:
    from src.models import project_kind as pk
    return pk.say(project, f"This sends an outline of the book's {chapters} chapters (at most "
                           f"about {LETTER_WORDS:,} words, not the chapters themselves) and what "
                           f"the checks found to {name}, in one request.")


def make_letter_box(parent, line: str):
    from PyQt6.QtWidgets import QMessageBox
    box = QMessageBox(parent)
    box.setWindowTitle("Write the editorial letter")
    box.setText(line)
    send = box.addButton("Write it", QMessageBox.ButtonRole.AcceptRole)
    box.addButton(QMessageBox.StandardButton.Cancel)
    return box, send


def confirm_letter(parent, line: str) -> bool:
    """Asked once before the letter goes to an online model."""
    box, send = make_letter_box(parent, line)
    box.exec()
    return box.clickedButton() is send
