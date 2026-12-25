"""Everything drawn can be seen (LF.8b).

The writer, 23 December: "stick to the color scheme but make sure everything
is visible". The scheme has pale colours a screen used for words, and darker
ones of the same hue. Here a part asks for a colour it can be read in, and
gets one **the theme already has**, never a new one:

* ``read(colour, *on)``: ``colour`` itself where it reads on every surface
  named, else the next one of its hue in the theme that does. In Nocturne
  nearly every colour reads already, so it comes back as it was.
* ``word_ink(colour)``: the same for any other screen (LF.14 in Light, LF.20 in Nocturne).
* ``EDGE``: the edge of a field that has nothing else to show where it is.
* ``FILL`` and ``FILL_OVER``: the coloured fill under white words.
* ``GREY_OUT``: words on a button that cannot be used yet.
* ``OFF``: the fill and the words of a coloured one that cannot be, in Light (LF.28).
* ``tick(px)``: a tick box whose tick shows.
* ``form_tick()``: a form's tick box whose edge shows, off or on (LF.33).

The figures are DESIGN.md's and the brief's: 4.5 to 1 for words, 3 to 1 for a
mark or for a thing that cannot be used yet. The harness measures them on
Write's screens (``scripts/harness_seen.py``).
"""

from __future__ import annotations

from typing import Dict, Tuple

from src.ui import theme
from src.ui.styles import T, _UI

WORDS, MARK = 4.5, 3.0

# Each hue from its palest to its strongest, by the theme's own names.
_LIGHT: Tuple[Tuple[str, ...], ...] = (
    ("border", "border_strong", "text_secondary", "ink_disabled", "text-grey-888", "ink_faint", "ink_soft", "ink"),
    ("primary_light", "primary", "accent-ink", "primary_ink"),
    ("violet", "chart-violet", "violet_ink"),
    ("ok-fill-faint", "chart-light-green", "success", "success_ink", "heading-good", "tint-green-text"),
    ("remove-fill-disabled", "remove-fill-faint", "error", "error_ink", "error-text-strong"),
    ("info", "info-fill-hover", "info-fill-press"),
    ("chart-orange", "kind-overclaim", "tint-orange-text"),
    ("warning", "caution-text", "warning_ink", "paper-ink"),
    # The rest of the kinds' and stages' hues (LF.14).
    ("stage-proof", "accent_ink", "tint-pink-text"),
    ("kind-passive", "kind-overclaim", "tint-orange-text"),
    ("kind-intensifier", "warning_ink", "paper-ink"),
    ("flag-grammar", "heading-good", "tint-green-text"),
    ("chart-teal", "kind-echo", "kind-house-style"),
    ("kind-repeated-start", "info_ink"),
    ("words-red", "error-text-strong"),
    ("words-orange", "warning_ink", "paper-ink"),
    ("words-gray", "ink_faint", "ink_soft"),
    ("ok-text", "heading-good", "tint-green-text"),
)
_NOCTURNE: Tuple[Tuple[str, ...], ...] = (
    ("border", "border_strong", "text-disabled", "text-faint", "ink_disabled", "ink_faint", "ink", "text"),
    ("primary", "primary-text", "violet_ink"),
    ("chart-light-green", "tint-green-text"),
    ("success", "success_ink", "tint-green-text"),
    ("error", "error_ink", "timeline-missing-name"),
    ("info", "info_ink"),
    ("chart-orange", "tint-orange-text"),
    ("warning", "warning_ink"),
)
# Nocturne's fills under white words, each hue from its brightest to its deepest
# (LF.20): there a bright step is for words, and a deeper one goes under them.
_NOCTURNE_FILLS: Tuple[Tuple[str, ...], ...] = (
    ("ink_disabled", "text-faint", "text-disabled", "border_strong"),
    ("violet_ink", "primary-text", "primary", "primary-fill", "primary-fill-hover"),
    ("success_ink", "success", "ok-fill", "ok-fill-hover"),
    ("error_ink", "error", "error-fill"),
    ("info_ink", "info", "info-fill", "info-fill-hover"),
    ("warning_ink", "warning", "warn-fill"),
)
LADDERS = _NOCTURNE if theme.is_nocturne() else _LIGHT

# The window under Write and its panel. Light's is the platform's own grey,
# which no token names; this one is a shade darker, so what reads here does there.
WINDOW = "panel" if theme.is_nocturne() else "surface_hover"

# The grey the other screens' windows are, for ``word_ink`` (LF.14): the platform
# draws it, a little lighter than this, the next darker the theme names.
GROUND = "elevated"

_made: Dict[tuple, str] = {}


def _value(name: str) -> str:
    return str(T[name]) if name in T else theme.FIXED.get(name, name)


def read(colour: str, *on: str, least: float = WORDS) -> str:
    """``colour`` (a token or a value), or the next of its hue that is
    ``least`` to 1 on every surface of ``on`` (tokens or values; a card when
    none is named). A colour of no hue known here comes back as it is."""
    key = (colour, on, least)
    if key not in _made:
        value = _value(colour)
        behind = [_value(s) for s in on or ("card",)]
        ladders = _NOCTURNE_FILLS if theme.is_nocturne() and "on-primary" in on else LADDERS
        steps = next(([_value(n) for n in hue[i:]] for hue in ladders for i, n in enumerate(hue)
                      if _value(n) == value), [value])
        _made[key] = next((s for s in steps if min(theme.contrast(s, b) for b in behind) >= least),
                          steps[-1])
    return _made[key]


def word_ink(colour: str, *on: str, least: float = WORDS) -> str:
    """The colour for words on a screen other than Write (LF.14, LF.20):
    ``colour``, or the next of its hue that reads on a card and on the window
    alike (or on what ``on`` names; ``"on-primary"`` when it is the fill under
    white words). In Nocturne a card is the lightest of the two, so what reads
    there reads on the window."""
    usual = ("card",) if theme.is_nocturne() else ("card", GROUND)
    return read(colour, *(on or usual), least=least)


def swatch(colour: str) -> str:
    """The rule for a button filled with a colour the writer chose: its words
    in the page's black or in white, whichever reads better on it (LF.14)."""
    words = max((theme.paper("page-text"), theme.paper("on-primary")), key=lambda c: theme.contrast(c, colour))
    return f"background-color: {colour}; color: {words};"


def disc(colour: str) -> Tuple[str, str]:
    """(fill, words) for a number on a round mark of ``colour``: in Light the
    darker one of its hue under white, in Nocturne the bright one under dark."""
    if theme.is_nocturne():
        return colour, T["canvas"] if theme.contrast(colour, T["canvas"]) > WORDS else T["on-primary"]
    return read(colour, "on-primary"), str(T["on-primary"])


EDGE = str(T["border-field"]) if theme.is_nocturne() else read("border", "card", "surface_soft", least=MARK)
FILL, FILL_OVER = (("primary-fill", "primary-fill-hover") if theme.is_nocturne()
                   else ("primary-fill-hover", "primary_ink"))
GREY_OUT = read("text-disabled", "surface_muted", least=MARK)

# A coloured button that cannot be pressed yet, in Light (LF.28; LF.24 (a)): the
# scheme's grey under grey words, as Nocturne's has, not a paler violet. Empty in
# Nocturne, whose rules say it. ``styles.LIGHT_SEEN`` has it for a dialog's default.
OFF = "" if theme.is_nocturne() else f"background: {T['border_strong']}; color: {read('ink_disabled', 'border_strong', least=MARK)};"

# Added to a coloured button's own rule (``ui_kit.MAIN_BUTTON``): Light's usual
# violet has white words at 4.47 to 1. In Nocturne only the words of one that
# cannot be pressed yet change: they were 2.2 to 1 on its grey (LF.20).
MAIN = f"QPushButton:disabled {{ color: {read('text-disabled', 'primary-fill-disabled', least=MARK)}; }}" \
    if theme.is_nocturne() else (
    f"QPushButton {{ background: {T[FILL]}; }} QPushButton:hover {{ background: {T[FILL_OVER]}; }}"
    f" QPushButton:disabled {{ {OFF} }}")


# The same for one that removes something (``ui_kit.make_remove``): Light's was
# white on the palest red, 1.4 to 1, while it cannot be used yet (LF.14).
REMOVE = "" if theme.is_nocturne() else (
    f"QPushButton:disabled {{ background: {read('remove-fill-faint', 'on-primary', least=MARK)}; }}")


def grey_out(selector: str = "QPushButton") -> str:
    """Added to a plain button's rule: its words when it cannot be used."""
    return "" if theme.is_nocturne() else f"{selector}:disabled {{ color: {GREY_OUT}; }}"


def placeholder(*on: str) -> str:
    """For a field with a colour of its own: its grey words when it is empty
    (Qt would draw them at half that colour)."""
    return f" placeholder-text-color: {read('text-faint', *(on or ('field',)))};"


def field_edges() -> str:
    """Added to the panel's rule: the edge of the fields in it, which in Light
    sit on the colour they are filled with. What only shows words is left."""
    if theme.is_nocturne():
        return ""
    kinds = ("QLineEdit", "QTextEdit", "QPlainTextEdit", "QComboBox", "QSpinBox")
    return (f" {', '.join(kinds)} {{ border-color: {EDGE}; }}"
            f" {', '.join(k + ':focus' for k in kinds)}, QComboBox:hover {{ border-color: {T['primary']}; }}"
            f" QTextEdit[readOnly=\"true\"], QPlainTextEdit[readOnly=\"true\"] {{ border-color: {T['border']}; }}")


def tick(px: int) -> str:
    """A tick box of ``px``: an edge that shows when it is empty, and a green
    one with its tick when it is not. The green is the scheme's darker one, so
    the white tick reads on it."""
    green = T["chart-light-green"] if theme.is_nocturne() else T["success_ink"]
    fill = T["ok-fill"] if theme.is_nocturne() else T["success_ink"]
    empty = read("ink_disabled", "card", "primary_tint", "success_tint", least=MARK)
    return (f"QCheckBox::indicator {{ width: {px}px; height: {px}px; border-radius: 3px; }}"
            f" QCheckBox::indicator:unchecked {{ border: 2px solid {empty}; background-color: {T['surface']}; }}"
            f" QCheckBox::indicator:checked {{ border: 2px solid {green}; background-color: {fill};"
            f" image: url({_UI}/check.svg); }}")


def form_tick() -> str:
    """A form's tick box, on its own rule, with the look ``styles.LIGHT_SEEN`` gives
    a list's rows (LF.28). In Light the computer draws the others, with an edge at
    1.9 to 1 (LF.28 (a)). Nocturne's sheet draws every one; only the edge of one that
    cannot be used is given here, since the sheet's is the colour of a card."""
    if theme.is_nocturne():
        return f"QCheckBox::indicator:disabled {{ border-color: {T['border-field']}; }}"
    return (f"QCheckBox::indicator {{ width: 16px; height: 16px; border: 1px solid {T['ink_faint']};"
            f" border-radius: 4px; background-color: {T['surface']}; }}"
            f" QCheckBox::indicator:checked {{ background-color: {T[FILL]}; border-color: {T[FILL]};"
            f" image: url({_UI}/check.svg); }}"
            f" QCheckBox::indicator:disabled {{ background-color: {T['surface_muted']}; border-color: {T['text-grey-888']}; }}"
            f" QCheckBox::indicator:checked:disabled {{ background-color: {T['text-grey-888']}; }}"
            f" QCheckBox:disabled {{ color: {GREY_OUT}; }}")
