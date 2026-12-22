"""The app's two themes (piece N.1): **Light**, today's app exactly, and
**Nocturne**, the dark look in ``docs/design/DESIGN.md``.

Every colour, the interface font, the corner radii and the spacing live in
two tables with the same keys, ``LIGHT`` and ``NOCTURNE``. A screen names a
token; it never writes a colour value. ``styles.COLORS`` and the kit's
tables in ``ui_kit`` are filled from the active table, so with Light every
one of them holds the value it held before N.1, character for character
(``tests/test_theme_tokens.py`` keeps the old values and checks).

**Chosen once, at start.** ``active_name()`` reads ``WRITINGAID_THEME``
(for the harness and the tests), else the app setting ``appearance/theme``
in ``QSettings("WritingAid", "Appearance")``. Missing, empty or unreadable
means Light until N.13 (the writer's answer to question b). A change made
in View ▸ Theme takes effect the next time the app opens; nothing restyles
a running window. The theme is an app setting and is never written into a
project.

**Tokens are stored opaque.** DESIGN.md gives tints and washes as a colour
at 10–18%. ``QColor`` cannot read ``rgba(…)``, and painted widgets use
these too, so each is stored as the colour it makes on the surface it
usually sits on: chips and tints on a card (#1e293b), washes and the diff
colours on the page (#0f172a).

**The older names keep their meaning, not their value.** The 48 keys of
``styles.COLORS`` are kept, none renamed or removed. In Nocturne each takes
the value that does the same job on a dark surface:

============== ========== ========== ==========================================
Key            Light      Nocturne   DESIGN.md token, or why
============== ========== ========== ==========================================
primary        #6366f1    #8b5cf6    primary (a line: underline, focus, border)
primary_dark   #4f46e5    #6d28d9    primary-fill-hover
primary_light  #818cf8    #a78bfa    primary-text (lighter accent)
accent         #ec4899    #f472b6    flag-style-sheet's pink (readable on dark)
accent_light   #f9a8d4    #f9a8d4    unused; a light pink reads on dark
bg_primary     #1e1e1e    #0f172a    panel (was "a dark surface"; unused)
bg_secondary   #2a2a2a    #1e293b    card (unused)
bg_tertiary    #353535    #334155    elevated (unused)
bg_light       #f5f5f5    #090d16    canvas (the window)
text_primary   #e5e5e5    #f8fafc    text (light text; unused)
text_secondary #a3a3a3    #94a3b8    text-soft
text_muted     #737373    #8a98ab    muted but still read (5.0 : 1 on a card; N.4)
text_dark      #1a1a1a    #f8fafc    text (ordinary text)
success        #10b981    #10b981    success
warning        #f59e0b    #f59e0b    warning
error          #ef4444    #f43f5e    error
info           #3b82f6    #38bdf8    info
surface        #ffffff    #1e293b    card (the fill of a card)
surface_muted  #f3f4f6    #0f172a    panel (one step down from a card)
surface_hover  #e5e7eb    #334155    elevated
border         #e5e7eb    #334155    border
border_strong  #d1d5db    #475569    border-strong
ink            #1f2937    #cbd5e1    text-body
ink_soft       #4b5563    #94a3b8    text-soft
ink_faint      #6b7280    #94a3b8    text-soft (hints sit on cards; 5.7 : 1)
primary_tint   #eef2ff    #2b2f51    primary-tint, on a card
primary_ink    #312e81    #c4b5fd    words on primary-tint (7.9 : 1)
primary_border #c7d2fe    #8b5cf6    primary
surface_soft   #f9fafb    #0f172a    panel
paper_warm     #fffdf7    #181c29    page, warmed a little (the planner box)
ink_disabled   #9ca3af    #8a98ab    screens use it for words (5.0 : 1 on a card;
                                     N.4); a disabled control uses text-disabled
success_ink    #059669    #34d399    success-text
success_tint   #ecfdf5    #1c3a43    success-tint, on a card
warning_ink    #b45309    #fbbf24    warning-text
warning_tint   #fffbeb    #383735    warning-tint, on a card
warning_border #fde68a    #b45309    a warning card's edge
error_ink      #dc2626    #fb7185    error-text
error_tint     #fef2f2    #332b3e    error-tint, on a card
error_border   #fecaca    #9f1239    an error card's edge
info_ink       #0369a1    #7dd3fc    info, as words
info_tint      #f0f9ff    #213b52    info-tint, on a card
info_border    #bfdbfe    #0369a1    an info card's edge
violet         #8b5cf6    #a78bfa    primary-text
violet_ink     #6d28d9    #c4b5fd    words on a violet tint
violet_tint    #ede9fe    #2e3552    a violet tint, on a card
accent_ink     #be185d    #f9a8d4    pink words
console_bg     #111827    #090d16    canvas (a run log's dark box)
success_border #6ee7b7    #047857    a success card's edge
============== ========== ========== ==========================================

Keys added by N.1 (hyphenated, as DESIGN.md names them) cover the jobs the
older names could not: ``canvas``, ``panel``, ``card``, ``elevated``,
``border-subtle``, ``border-field``, ``text``, ``text-body``, ``text-soft``,
``text-faint``, ``text-disabled``, ``primary-fill`` (a fill under white
words), ``primary-text`` (violet words), the flag, kind, wash, stage,
score, chart and tint colours, and the slots of the app-wide style sheet
that held a colour written by hand (``tooltip``, ``field``, ``pane`` …).
Their Light values are the values today's code uses for that job, written
exactly as it wrote them ("white" stays "white").
"""

from __future__ import annotations

import os
from typing import Dict, Union

# The interface font (N.2 brings the bundled families for Nocturne).
import sys as _sys
SYSTEM_FONT = "Helvetica Neue" if _sys.platform == "darwin" else "Segoe UI"

LIGHT_NAME = "light"
NOCTURNE_NAME = "nocturne"
NAMES = (LIGHT_NAME, NOCTURNE_NAME)
DEFAULT_NAME = NOCTURNE_NAME         # N.13 (2 Dec, the writer's yes): a choice made is kept
ENV = "WRITINGAID_THEME"
SETTINGS_ORG, SETTINGS_APP, SETTINGS_KEY = "WritingAid", "Appearance", "appearance/theme"

Value = Union[str, int]

# ── Light: today's app, value for value ──────────────────────────────────

LIGHT: Dict[str, Value] = {
    # The older names (styles.COLORS), unchanged.
    "primary": "#6366f1", "primary_dark": "#4f46e5", "primary_light": "#818cf8",
    "accent": "#ec4899", "accent_light": "#f9a8d4",
    "bg_primary": "#1e1e1e", "bg_secondary": "#2a2a2a", "bg_tertiary": "#353535",
    "bg_light": "#f5f5f5",
    "text_primary": "#e5e5e5", "text_secondary": "#a3a3a3", "text_muted": "#737373",
    "text_dark": "#1a1a1a",
    "success": "#10b981", "warning": "#f59e0b", "error": "#ef4444", "info": "#3b82f6",
    "surface": "#ffffff", "surface_muted": "#f3f4f6", "surface_hover": "#e5e7eb",
    "border": "#e5e7eb", "border_strong": "#d1d5db",
    "ink": "#1f2937", "ink_soft": "#4b5563", "ink_faint": "#6b7280",
    "primary_tint": "#eef2ff", "primary_ink": "#312e81", "primary_border": "#c7d2fe",
    "surface_soft": "#f9fafb", "paper_warm": "#fffdf7", "ink_disabled": "#9ca3af",
    "success_ink": "#059669", "success_tint": "#ecfdf5",
    "warning_ink": "#b45309", "warning_tint": "#fffbeb", "warning_border": "#fde68a",
    "error_ink": "#dc2626", "error_tint": "#fef2f2", "error_border": "#fecaca",
    "info_ink": "#0369a1", "info_tint": "#f0f9ff",
    "violet": "#8b5cf6", "violet_ink": "#6d28d9", "violet_tint": "#ede9fe",
    "accent_ink": "#be185d",
    "console_bg": "#111827", "success_border": "#6ee7b7", "info_border": "#bfdbfe",

    # DESIGN.md's surfaces, borders and text, at the value today's code uses.
    "canvas": "#f5f5f5", "panel": "white", "card": "white", "elevated": "#e5e7eb",
    "border-subtle": "#e5e7eb", "border-strong": "#d1d5db", "border-field": "#e5e7eb",
    "text": "#1a1a1a", "text-body": "#1f2937", "text-soft": "#6b7280",
    "text-faint": "#9ca3af", "text-disabled": "#9ca3af",
    "primary-fill": "#6366f1", "primary-fill-hover": "#4f46e5",
    "primary-fill-disabled": "#818cf8", "primary-text": "#6366f1",
    "primary-tint": "#eef2ff", "on-primary": "white",
    "success-text": "#059669", "success-tint": "#ecfdf5",
    "warning-text": "#b45309", "warning-tint": "#fffbeb",
    "error-text": "#dc2626", "error-tint": "#fef2f2",
    "info-tint": "#f0f9ff",
    "remove-fill": "#dc2626", "remove-fill-hover": "#ef4444", "remove-fill-disabled": "#fecaca",
    "remove-text": "white", "remove-edge": "none", "main-radius": 5,
    "page": "white", "page-text": "#1a1a1a",
    "diff-added": "#ecfdf5", "diff-removed": "#fef2f2",

    # Slots of the app-wide style sheet (styles.MODERN_STYLE) that held a
    # colour written by hand, as it wrote them.
    "tooltip": "#1a1a1a", "tooltip-text": "white", "tooltip-border": "#333",
    "pane": "white", "field": "white", "list": "white",
    "tab-selected-text": "#6366f1", "hover-text": "#818cf8",
    "tab-hover-wash": "rgba(99, 102, 241, 0.05)", "hover-wash": "rgba(99, 102, 241, 0.1)",
    "hover-border": "#818cf8", "selection": "#818cf8", "splitter-hover": "#818cf8",
    # The tooltip's palette (main_window), and a line found in the text.
    "tooltip-palette": "#1a1a1a", "tooltip-palette-text": "#ffffff",
    "find-highlight": "#fde68a",
    # N.2: the export summary's info edge and "not set up" words; a code box.
    "info-edge": "#bae6fd", "caution-text": "#d97706", "code-bg": "#f8f9fa", "note-text": "#666", "annotation-margin": "#fafafa", "annotation-mark": "#6464ff",
    "note-wash-attribution": "#64e6f4ff", "note-wash-recommendation": "#64fffae6", "note-wash-other": "#64f0f0f0",

    # One colour per kind of problem (ui_kit.FLAG_COLOURS, style_checks.KINDS).
    "flag-spelling": "#dc2626", "flag-grammar": "#16a34a", "flag-overuse": "#2563eb",
    "flag-overused-phrase": "#7c3aed", "flag-style": "#d97706",
    "kind-passive": "#ea580c", "kind-adverb": "#d97706", "kind-intensifier": "#ca8a04",
    "kind-wordy": "#16a34a", "kind-cliche": "#9333ea", "kind-repeated-start": "#0284c7",
    "kind-echo": "#0d9488", "kind-preference": "#be185d",
    "kind-long-sentence": "#dbeafe", "kind-hard-sentence": "#fee2e2",
    "kind-sticky-sentence": "#fef3c7",
    "kind-transition": "#f0f9ff", "kind-pronoun": "#8b5cf6", "kind-alliteration": "#ec4899",
    "kind-acronym": "#4f46e5", "kind-homonym": "#dc2626", "kind-sensory": "#fffbeb",
    "kind-sentence-structure": "#ede9fe", "kind-vague": "#0369a1", "kind-breath": "#c7d2fe",
    "kind-hard-to-say": "#6d28d9", "kind-say-aloud": "#059669", "kind-misheard": "#b45309",
    "kind-lost-thread": "#be185d", "kind-claim": "#dc2626", "kind-house-style": "#0f766e",
    "kind-overclaim": "#c2410c",                                   # Z.16: Claims too much

    # The revision stages and the scorecard's cells.
    "stage-structure": "#6366f1", "stage-scene": "#3b82f6", "stage-line": "#f59e0b",
    "stage-copyedit": "#10b981", "stage-proof": "#ec4899",
    "score-ready": "#10b981", "score-needs-work": "#f59e0b", "score-problem": "#ef4444",
    "score-not-counted": "#9ca3af",

    # Charts and kinds that must stay apart (ui_kit.CHART_COLOURS).
    "chart-teal": "#14b8a6", "chart-orange": "#f97316", "chart-gold": "#ca8a04",
    "chart-violet": "#7c3aed", "chart-zinc": "#71717a", "chart-light-green": "#22c55e",

    # Soft badges (ui_kit.TINTS): a fill, an edge and the words, per hue.
    "tint-blue-fill": "#eff6ff", "tint-blue-edge": "#bfdbfe", "tint-blue-text": "#1e40af",
    "tint-pink-fill": "#fdf2f8", "tint-pink-edge": "#fbcfe8", "tint-pink-text": "#9d174d",
    "tint-green-fill": "#f0fdf4", "tint-green-edge": "#bbf7d0", "tint-green-text": "#14532d",
    "tint-orange-fill": "#fff7ed", "tint-orange-edge": "#fed7aa", "tint-orange-text": "#9a3412",
    "tint-violet-fill": "#f5f3ff", "tint-violet-edge": "#ddd6fe", "tint-violet-text": "#5b21b6",

    # N.4: colours screens wrote by hand (Light: the text they wrote).
    "accent-ink": "#4f46e5", "accent-edge": "#4f46e5", "error-text-strong": "#b91c1c",
    "text-body-strong": "#374151", "text-strong": "#111827", "success-edge-soft": "#a7f3d0",
    "paper": "#fefce8", "paper-wash": "rgba(254, 252, 232, 0.5)",
    "paper-hover": "rgba(254, 243, 199, 0.4)", "paper-track": "#fef3c7",
    "paper-handle": "#fbbf24", "paper-handle-hover": "#f59e0b", "paper-button": "#fef3c7",
    "paper-edge": "#fbbf24", "paper-ink": "#92400e", "paper-button-hover": "#fde68a",
    "paper-edge-hover": "#d97706", "paper-ink-hover": "#78350f", "tooltip-white": "#ffffff",
    # N.7: the Planner's outline box (Light: a warning card's edge, as today)
    "outline-edge": "#fde68a", "outline-edge-focus": "#f59e0b",
    "arc-line": "#e5e7eb", "arc-fill": "#f3f4f6",            # the Chapter Arc (as today)
    "note-text-6": "#666666", "text-grey-555": "#555", "text-grey-333": "#333",
    "text-grey-888": "#888", "text-grey-999": "#999",
    "info-edge-strong": "#93c5fd", "info-fill": "#3b82f6", "info-fill-hover": "#2563eb",
    "mark-spelling": "#fca5a5", "mark-grammar": "#86efac", "mark-overuse": "#bfdbfe",
    "mark-phrase": "#ddd6fe", "mark-spelling-line": "#ff0000",
    "mark-grammar-line": "#00b400", "mark-overuse-line": "#0078ff",
    "mark-phrase-line": "#9400d3", "fix-text": "#1d4ed8", "fix-hover": "#dbeafe",
    "header-grey": "#f0f0f0", "indigo-tint-2": "#e0e7ff", "indigo-ink": "#3730a3",
    "link-ink": "#4338ca",
    "error-words": "#ef4444", "ok-text": "green", "text-grey-444": "#444",
    "badge-text": "#9ca3af",
    "info-fill-press": "#1d4ed8", "remove-fill-press": "#b91c1c",
    "remove-fill-faint": "#fca5a5", "ok-fill": "#10b981", "ok-fill-hover": "#059669",
    "fill-disabled": "#9ca3af", "ok-words": "#10b981", "warn-words": "#f59e0b",
    "remove-edge-soft": "#fca5a5", "remove-text-faint": "#fca5a5",
    "remove-edge-faint": "#fee2e2", "ok-fill-faint": "#86efac",
    "warn-fill": "#f59e0b", "error-fill": "#ef4444", "heading-good": "#2e7d32",
    "heading-bad": "#c62828", "heading-dialogue": "#7c3aed", "heading-flow": "#1d4ed8",
    "info-tint-2": "#e0f2fe", "edge-hover": "#6b7280",
    "note-row-attribution": "#e6f4ff", "note-row-recommendation": "#fffae6",
    "arc-wash-blue": "#1e3b82f6", "arc-wash-green": "#1e10b981",
    "arc-wash-red": "#1eef4444", "arc-wash-amber": "#1ef59e0b",
    "arc-wash-purple": "#1e8b5cf6",
    # D.8, last session: colours written by name (Light: the name, as today).
    "words-red": "red", "words-gray": "gray", "words-orange": "orange",
    "list-amber": "#808000", "list-ok": "#008000", "list-bad": "#800000",
    "list-red": "#ff0000", "list-grey": "#a0a0a4",
    "on-fill-soft": "rgba(255, 255, 255, 0.85)", "on-fill-wash": "rgba(255,255,255,0.15)",
    "on-fill-edge": "rgba(255,255,255,0.3)", "map-mark": "#ffffff",

    # Font, corners and spacing.
    "font-ui": SYSTEM_FONT,
    "radius-sm": 4, "radius-md": 6, "radius-lg": 8, "radius-xl": 8,
    "gap": 6, "panel-margin": 8, "dialog-margin": 12,
}

# ── Nocturne: DESIGN.md's front matter under the same keys ───────────────

NOCTURNE: Dict[str, Value] = {
    # The older names, by meaning (the table in this module's docstring).
    "primary": "#8b5cf6", "primary_dark": "#6d28d9", "primary_light": "#a78bfa",
    "accent": "#f472b6", "accent_light": "#f9a8d4",
    "bg_primary": "#0f172a", "bg_secondary": "#1e293b", "bg_tertiary": "#334155",
    "bg_light": "#090d16",
    "text_primary": "#f8fafc", "text_secondary": "#94a3b8", "text_muted": "#8a98ab",
    "text_dark": "#f8fafc",
    "success": "#10b981", "warning": "#f59e0b", "error": "#f43f5e", "info": "#38bdf8",
    "surface": "#1e293b", "surface_muted": "#0f172a", "surface_hover": "#334155",
    "border": "#334155", "border_strong": "#475569",
    "ink": "#cbd5e1", "ink_soft": "#94a3b8", "ink_faint": "#94a3b8",
    "primary_tint": "#2b2f51", "primary_ink": "#c4b5fd", "primary_border": "#8b5cf6",
    "surface_soft": "#0f172a", "paper_warm": "#181c29", "ink_disabled": "#8a98ab",
    "success_ink": "#34d399", "success_tint": "#1c3a43",
    "warning_ink": "#fbbf24", "warning_tint": "#383735", "warning_border": "#b45309",
    "error_ink": "#fb7185", "error_tint": "#332b3e", "error_border": "#9f1239",
    "info_ink": "#7dd3fc", "info_tint": "#213b52",
    "violet": "#a78bfa", "violet_ink": "#c4b5fd", "violet_tint": "#2e3552",
    "accent_ink": "#f9a8d4",
    "console_bg": "#090d16", "success_border": "#047857", "info_border": "#0369a1",

    "canvas": "#090d16", "panel": "#0f172a", "card": "#1e293b", "elevated": "#334155",
    "border-subtle": "#1e293b", "border-strong": "#475569", "border-field": "#64748b",
    "text": "#f8fafc", "text-body": "#cbd5e1", "text-soft": "#94a3b8",
    "text-faint": "#7c8aa0", "text-disabled": "#64748b",
    "primary-fill": "#7c3aed", "primary-fill-hover": "#6d28d9",
    "primary-fill-disabled": "#334155", "primary-text": "#a78bfa",
    "primary-tint": "#2b2f51", "on-primary": "#ffffff",
    "success-text": "#34d399", "success-tint": "#1c3a43",
    "warning-text": "#fbbf24", "warning-tint": "#383735",
    "error-text": "#fb7185", "error-tint": "#332b3e",
    "info-tint": "#213b52",
    "remove-fill": "#332b3e", "remove-fill-hover": "#e11d48", "remove-fill-disabled": "#2a2433",
    "remove-text": "#fb7185", "remove-edge": "1px solid #f43f5e", "main-radius": 6,
    "page": "#0f172a", "page-text": "#f8fafc",
    "diff-added": "#0f343a", "diff-removed": "#381e33",

    "tooltip": "#1e293b", "tooltip-text": "#f8fafc", "tooltip-border": "#475569",
    "pane": "#0f172a", "field": "#0f172a", "list": "#0f172a",
    "tab-selected-text": "#f8fafc", "hover-text": "#f8fafc",
    "tab-hover-wash": "#191d3a", "hover-wash": "#202147",
    "hover-border": "#475569", "selection": "#5b21b6", "splitter-hover": "#8b5cf6",
    "tooltip-palette": "#1e293b", "tooltip-palette-text": "#f8fafc",
    "find-highlight": "#78350f",
    # N.2: the export summary's info edge and "not set up" words; a code box.
    "info-edge": "#0369a1", "caution-text": "#fbbf24", "code-bg": "#0f172a", "note-text": "#94a3b8", "annotation-margin": "#0f172a", "annotation-mark": "#a78bfa",
    "note-wash-attribution": "#4038bdf8", "note-wash-recommendation": "#40fbbf24", "note-wash-other": "#40475569",

    "flag-spelling": "#f43f5e", "flag-grammar": "#10b981", "flag-overuse": "#38bdf8",
    "flag-overused-phrase": "#c084fc", "flag-style": "#fbbf24",
    "kind-passive": "#fb923c", "kind-adverb": "#fbbf24", "kind-intensifier": "#facc15",
    "kind-wordy": "#10b981", "kind-cliche": "#e879f9", "kind-repeated-start": "#22d3ee",
    "kind-echo": "#2dd4bf", "kind-preference": "#f472b6",
    "kind-long-sentence": "#142b43", "kind-hard-sentence": "#2a1c30",
    "kind-sticky-sentence": "#2b2726",
    "kind-transition": "#112e42", "kind-pronoun": "#a78bfa", "kind-alliteration": "#f472b6",
    "kind-acronym": "#818cf8", "kind-homonym": "#fb7185", "kind-sensory": "#262427",
    "kind-sentence-structure": "#202147", "kind-vague": "#7dd3fc", "kind-breath": "#1c244a",
    "kind-hard-to-say": "#c4b5fd", "kind-say-aloud": "#34d399", "kind-misheard": "#fcd34d",
    "kind-lost-thread": "#f9a8d4", "kind-claim": "#fb7185", "kind-house-style": "#5eead4",
    "kind-overclaim": "#fdba74",                                   # Z.16: Claims too much

    "stage-structure": "#8b5cf6", "stage-scene": "#06b6d4", "stage-line": "#f59e0b",
    "stage-copyedit": "#10b981", "stage-proof": "#f43f5e",
    "score-ready": "#10b981", "score-needs-work": "#f59e0b", "score-problem": "#f43f5e",
    "score-not-counted": "#475569",

    "chart-teal": "#2dd4bf", "chart-orange": "#fb923c", "chart-gold": "#facc15",
    "chart-violet": "#a78bfa", "chart-zinc": "#a1a1aa", "chart-light-green": "#4ade80",

    "tint-blue-fill": "#223555", "tint-blue-edge": "#1d4ed8", "tint-blue-text": "#93c5fd",
    "tint-pink-fill": "#3b2d48", "tint-pink-edge": "#be185d", "tint-pink-text": "#f9a8d4",
    "tint-green-fill": "#1f3f40", "tint-green-edge": "#15803d", "tint-green-text": "#86efac",
    "tint-orange-fill": "#3d3336", "tint-orange-edge": "#c2410c", "tint-orange-text": "#fdba74",
    "tint-violet-fill": "#2d3055", "tint-violet-edge": "#6d28d9", "tint-violet-text": "#c4b5fd",

    # N.4: colours screens wrote by hand (Light: the text they wrote).
    "accent-ink": "#a78bfa", "accent-edge": "#8b5cf6", "error-text-strong": "#fb7185",
    "text-body-strong": "#cbd5e1", "text-strong": "#f8fafc", "success-edge-soft": "#047857",
    "paper": "#0f172a", "paper-wash": "#0f172a", "paper-hover": "#1e293b",
    "paper-track": "#1e293b", "paper-handle": "#334155", "paper-handle-hover": "#475569",
    "paper-button": "#1e293b", "paper-edge": "#b45309", "paper-ink": "#fbbf24",
    "paper-button-hover": "#383735", "paper-edge-hover": "#f59e0b",
    "paper-ink-hover": "#fcd34d", "tooltip-white": "#f8fafc",
    # N.7: the Planner's outline box: a field's edge, violet when focused
    "outline-edge": "#334155", "outline-edge-focus": "#8b5cf6",
    "arc-line": "#8b5cf6", "arc-fill": "#2b2f51",            # the Chapter Arc: violet on its tint
    "note-text-6": "#94a3b8", "text-grey-555": "#94a3b8", "text-grey-333": "#e2e8f0",
    "text-grey-888": "#94a3b8", "text-grey-999": "#7c8aa0",
    "info-edge-strong": "#0369a1", "info-fill": "#0369a1", "info-fill-hover": "#075985",
    "mark-spelling": "#412035", "mark-grammar": "#0f3b3d", "mark-overuse": "#183c57",
    "mark-phrase": "#362f58", "mark-spelling-line": "#f43f5e",
    "mark-grammar-line": "#10b981", "mark-overuse-line": "#38bdf8",
    "mark-phrase-line": "#c084fc", "fix-text": "#34d399", "fix-hover": "#334155",
    "header-grey": "#1e293b", "indigo-tint-2": "#2b2f51", "indigo-ink": "#c4b5fd",
    "link-ink": "#a78bfa",
    "error-words": "#fb7185", "ok-text": "#34d399", "text-grey-444": "#94a3b8",
    "badge-text": "#cbd5e1",
    "info-fill-press": "#0c4a6e", "remove-fill-press": "#e11d48",
    "remove-fill-faint": "#2a2433", "ok-fill": "#047857", "ok-fill-hover": "#065f46",
    "fill-disabled": "#334155", "ok-words": "#34d399", "warn-words": "#fbbf24",
    "remove-edge-soft": "#9f1239", "remove-text-faint": "#64748b",
    "remove-edge-faint": "#334155", "ok-fill-faint": "#1c3a43",
    "warn-fill": "#b45309", "error-fill": "#be123c", "heading-good": "#34d399",
    "heading-bad": "#fb7185", "heading-dialogue": "#c4b5fd", "heading-flow": "#7dd3fc",
    "info-tint-2": "#213b52", "edge-hover": "#64748b",
    "note-row-attribution": "#183c57", "note-row-recommendation": "#383735",
    "arc-wash-blue": "#1e3b82f6", "arc-wash-green": "#1e10b981",
    "arc-wash-red": "#1eef4444", "arc-wash-amber": "#1ef59e0b",
    "arc-wash-purple": "#1e8b5cf6",
    "words-red": "#fb7185", "words-gray": "#94a3b8", "words-orange": "#fbbf24",
    "list-amber": "#fbbf24", "list-ok": "#34d399", "list-bad": "#fb7185",
    "list-red": "#f43f5e", "list-grey": "#7c8aa0",
    "on-fill-soft": "rgba(255, 255, 255, 0.85)", "on-fill-wash": "rgba(255,255,255,0.15)",
    "on-fill-edge": "rgba(255,255,255,0.3)", "map-mark": "#ffffff",

    "font-ui": "Inter",                 # bundled; fonts.py falls back if it cannot load
    "radius-sm": 4, "radius-md": 6, "radius-lg": 8, "radius-xl": 12,
    "gap": 6, "panel-margin": 8, "dialog-margin": 12,
}

TABLES: Dict[str, Dict[str, Value]] = {LIGHT_NAME: LIGHT, NOCTURNE_NAME: NOCTURNE}

# Colours drawn the same in both themes: the Video Studio's clip timeline,
# dark like a video editor's (the writer's choice, 2 Dec). Kept here so no
# screen writes a colour by hand.
FIXED: Dict[str, str] = {
    "timeline-ground": "#0f172a", "timeline-text-soft": "#94a3b8", "timeline-lane": "#000000",
    "timeline-band": "#1e293b", "timeline-kept": "#3b82f6", "timeline-handle": "#facc15",
    "timeline-playhead": "#ef4444", "timeline-edge": "#334155", "timeline-violet": "#a78bfa",
    "timeline-text-faint": "#64748b", "timeline-text": "#e2e8f0",
    "timeline-missing-fill": "#3f1d1d", "timeline-missing-edge": "#7f1d1d",
    "timeline-missing-name": "#fecaca", "timeline-missing-meta": "#fca5a5",
    "timeline-group-fill": "#1e1b4b", "timeline-group-edge": "#4c1d95",
    "timeline-group-name": "#c4b5fd", "timeline-group-meta": "#a5b4fc",
    "timeline-cyan": "#22d3ee", "timeline-green": "#34d399", "timeline-orange": "#fb923c",
    "timeline-pink": "#f472b6", "timeline-chosen": "#fef3c7", "timeline-sky-pale": "#e0f2fe",
    "timeline-indigo-pale": "#e0e7ff", "timeline-amber": "#d97706", "timeline-indigo": "#6366f1",
    "timeline-slate": "#475569",
    "timeline-shade": "#aa000000", "timeline-wave": "#dcffffff",      # #AARRGGBB
}


def fixed_qcolor(token: str):
    """A ``QColor`` for a colour drawn the same in both themes (``FIXED``)."""
    from PyQt6.QtGui import QColor
    return QColor(FIXED[token])

# The 48 keys styles.COLORS has always had, in their old order: everything
# in LIGHT before the first DESIGN.md token.
LEGACY_KEYS = tuple(list(LIGHT)[:list(LIGHT).index("canvas")])


# ── Which theme ──────────────────────────────────────────────────────────

def _stored_choice() -> str:
    """The writer's choice from View ▸ Theme, or "" if there is none or it
    cannot be read. Never raises."""
    try:
        from PyQt6.QtCore import QSettings
        value = QSettings(SETTINGS_ORG, SETTINGS_APP).value(SETTINGS_KEY, "")
    except Exception:
        return ""
    return value if isinstance(value, str) else ""


def choice() -> str:
    """The theme the app should open in: ``WRITINGAID_THEME``, else the
    stored setting, else Nocturne (N.13). Anything unknown or unreadable
    means the default; a stored choice is always kept."""
    forced = (os.environ.get(ENV) or "").strip().lower()
    if forced in NAMES:
        return forced
    stored = _stored_choice().strip().lower()
    return stored if stored in NAMES else DEFAULT_NAME


_active_name = None


def active_name() -> str:
    """The theme chosen when this process first asked; it does not change
    while the app runs."""
    global _active_name
    if _active_name is None:
        _active_name = choice()
    return _active_name


def is_nocturne() -> bool:
    return active_name() == NOCTURNE_NAME


def active() -> Dict[str, Value]:
    return TABLES[active_name()]


def color(token: str) -> str:
    """The active theme's value for a colour token."""
    return str(active()[token])


def qcolor(token: str):
    """A ``QColor`` for a colour token (painted widgets)."""
    from PyQt6.QtGui import QColor
    return QColor(color(token))


def tint(colour: str, share: float = 0.12, over: str = "card") -> str:
    """``colour`` at ``share`` over the surface token ``over``, as one solid
    colour (DESIGN.md: a chip's fill is its colour at 12%). Any colour Qt
    can read; returns ``colour`` itself if either cannot be read."""
    try:
        from PyQt6.QtGui import QColor
        a, b = QColor(colour), QColor(color(over))
        if not (a.isValid() and b.isValid()):
            return colour
        mix = [round(x * share + y * (1 - share)) for x, y in
               ((a.red(), b.red()), (a.green(), b.green()), (a.blue(), b.blue()))]
        return "#%02x%02x%02x" % tuple(mix)
    except Exception:
        return colour


def contrast(a: str, b: str) -> float:
    """The contrast ratio of two colours (WCAG), 1 to 21."""
    from PyQt6.QtGui import QColor

    def lum(c: str) -> float:
        q = QColor(c)
        def ch(v: int) -> float:
            v = v / 255
            return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
        return 0.2126 * ch(q.red()) + 0.7152 * ch(q.green()) + 0.0722 * ch(q.blue())
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def readable(colour: str, behind: str, least: float = 4.5) -> str:
    """``colour`` itself if words in it read on ``behind`` at ``least`` : 1,
    else the same hue lightened (on a dark surface) or darkened (on a light
    one) just enough. Never raises."""
    try:
        from PyQt6.QtGui import QColor
        if contrast(colour, behind) >= least:
            return colour
        base, back = QColor(colour), QColor(behind)
        toward = 255 if back.lightness() < 128 else 0
        for step in range(1, 11):
            share = step / 10
            mix = [round(v + (toward - v) * share) for v in (base.red(), base.green(), base.blue())]
            out = "#%02x%02x%02x" % tuple(mix)
            if contrast(out, behind) >= least:
                return out
        return "#%02x%02x%02x" % ((toward,) * 3)
    except Exception:
        return colour


def paper(token: str) -> str:
    """A colour for something drawn **on the page**. The page is a white
    sheet in both themes (the writer, 1 Dec 2026: "i am liking a white page
    with black text"), so its flags, washes, highlights and margin keep
    their paper colours, Light's, whatever the theme."""
    return str(LIGHT[token])


def paper_qcolor(token: str):
    from PyQt6.QtGui import QColor
    return QColor(paper(token))


def store_choice(name: str) -> bool:
    """Remember ``name`` for the next start. Writes the one setting and
    nothing else. True if it was written."""
    if name not in NAMES:
        return False
    try:
        from PyQt6.QtCore import QSettings
        settings = QSettings(SETTINGS_ORG, SETTINGS_APP)
        settings.setValue(SETTINGS_KEY, name)
        settings.sync()
        return True
    except Exception:
        return False


# ── Widgets with no style sheet of their own ─────────────────────────────

def apply_palette(app) -> None:
    """In Nocturne, give the application a dark palette so the widgets the
    style sheet does not reach (tables, trees, tick boxes, text browsers)
    are dark too. In Light nothing changes. Never raises."""
    if app is None or not is_nocturne():
        return
    try:
        from PyQt6.QtGui import QColor, QPalette
        t = NOCTURNE
        pal = QPalette(app.palette())
        roles = {
            QPalette.ColorRole.Window: t["canvas"],
            QPalette.ColorRole.WindowText: t["text"],
            QPalette.ColorRole.Base: t["panel"],
            QPalette.ColorRole.AlternateBase: t["card"],
            QPalette.ColorRole.Text: t["text"],
            QPalette.ColorRole.Button: t["card"],
            QPalette.ColorRole.ButtonText: t["text"],
            QPalette.ColorRole.BrightText: t["on-primary"],
            QPalette.ColorRole.Highlight: t["selection"],
            QPalette.ColorRole.HighlightedText: t["text"],
            QPalette.ColorRole.ToolTipBase: t["tooltip-palette"],
            QPalette.ColorRole.ToolTipText: t["tooltip-palette-text"],
            QPalette.ColorRole.PlaceholderText: t["text-faint"],
            QPalette.ColorRole.Link: t["primary-text"],
            QPalette.ColorRole.LinkVisited: t["primary-text"],
            QPalette.ColorRole.Light: t["elevated"],
            QPalette.ColorRole.Midlight: t["border"],
            QPalette.ColorRole.Mid: t["border-strong"],
            QPalette.ColorRole.Dark: t["canvas"],
            QPalette.ColorRole.Shadow: "#000000",
        }
        for role, value in roles.items():
            pal.setColor(QPalette.ColorGroup.All, role, QColor(str(value)))
        for role in (QPalette.ColorRole.WindowText, QPalette.ColorRole.Text,
                     QPalette.ColorRole.ButtonText):
            pal.setColor(QPalette.ColorGroup.Disabled, role, QColor(str(t["text-disabled"])))
        app.setPalette(pal)
    except Exception:
        pass


def chose() -> bool:
    """The writer has chosen a theme in View ▸ Theme (a stored choice)."""
    return _stored_choice().strip().lower() in NAMES

