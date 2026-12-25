"""Modern stylesheet for Writer Platform.

Every colour here comes from the active theme (``src/ui/theme.py``, piece
N.1). With the Light theme ``COLORS`` and ``MODERN_STYLE`` are exactly what
they were before N.1; with Nocturne they are DESIGN.md's dark look.
"""
from src.ui import theme as _theme
from src.ui import fonts as _fonts   # N.2: families and the two size sets
from src.ui import icons as _icons   # N.12: emoji drawn as line icons, both themes

# The active theme's tokens, and the palette under the names screens have
# always used (none renamed or removed; each keeps its meaning in Nocturne).
T = _theme.active()

# The interface font: the platform's own in Light (avoids Qt font-alias
# warnings on macOS and Windows), Inter in Nocturne (N.2).
SYSTEM_FONT = T['font-ui']
COLORS = {key: T[key] for key in _theme.LEGACY_KEYS}

# The type scale (src/ui/fonts.py): a role's size, and in Nocturne its family
# where it differs from the body's. In Light every one is today's text.
_px, _fam = _fonts.px, _fonts.css_family

# Modern stylesheet
MODERN_STYLE = f"""
/* Global styles - explicit font-size prevents Qt warning about point size <= 0 */
QWidget {{
    font-family: {_icons.family_list(_fonts.family('body'))};
    font-size: {_px('body')}px;
    color: {COLORS['text_dark']};
}}

/* Explicit font sizes for interactive elements to prevent font inheritance issues */
QToolButton, QToolBar QToolButton {{
    font-size: {_px('button')}px;
}}

QAction {{
    font-size: {_px('button')}px;
}}

QToolTip {{
    font-size: {_px('hint')}px;
    background-color: {T['tooltip']};
    color: {T['tooltip-text']};
    border: 1px solid {T['tooltip-border']};
    padding: 4px 8px;
    border-radius: 4px;
}}

/* Main window */
QMainWindow {{
    background-color: {COLORS['bg_light']};
}}

/* Tab widget - modern, minimal */
QTabWidget::pane {{
    border: none;
    background-color: {T['pane']};
    border-radius: 8px;
}}

QTabBar::tab {{
    background-color: transparent;
    color: {COLORS['text_secondary']};
    padding: 12px 24px;
    margin-right: 4px;
    border: none;
    border-bottom: 3px solid transparent;
    font-weight: 500;
    font-size: {_px('tab')}px;
}}

QTabBar::tab:selected {{
    color: {T['tab-selected-text']};
    border-bottom: 3px solid {COLORS['primary']};
}}

QTabBar::tab:hover {{
    color: {T['hover-text']};
    background-color: {T['tab-hover-wash']};
}}

/* Buttons - modern, rounded */
QPushButton {{
    /* Plain by default (D.8, the writer's choice): white, a thin border.
       The padding is 1 px less than before so the border keeps every
       button's size. A screen's main action sets its own colour
       (ui_kit.primary_button); a dialog's default button (OK, Save) is
       coloured below. */
    background-color: {COLORS['surface']};
    color: {COLORS['ink']};
    border: 1px solid {COLORS['border_strong']};
    border-radius: 6px;
    padding: 7px 15px;
    font-weight: 500;
    font-size: {_px('button')}px;
    min-height: 28px;
}}

QPushButton:hover {{
    background-color: {COLORS['surface_hover']};
}}

QPushButton:pressed, QPushButton:checked {{
    background-color: {COLORS['primary_tint']};
    color: {COLORS['primary_ink']};
    border-color: {COLORS['primary_border']};
}}

QPushButton:default {{
    background-color: {T['primary-fill']};
    color: {T['on-primary']};
    border: 1px solid {T['primary-fill']};
}}

QPushButton:default:hover {{
    background-color: {T['primary-fill-hover']};
}}

QPushButton:disabled {{
    background-color: {COLORS['surface']};
    color: {COLORS['text_muted']};
    border-color: {COLORS['border']};
}}

/* Secondary button style */
QPushButton[secondary="true"] {{
    background-color: transparent;
    color: {T['primary-text']};
    border: 1px solid {COLORS['primary']};
}}

QPushButton[secondary="true"]:hover {{
    background-color: {T['hover-wash']};
}}

/* Text input fields - clean, minimal */
QLineEdit, QTextEdit, QPlainTextEdit {{
    background-color: {T['field']};
    border: 1px solid {T['border-field']};
    border-radius: 6px;
    padding: 8px 12px;
    color: {COLORS['text_dark']};
    selection-background-color: {T['selection']};
}}

QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus {{
    border: 2px solid {COLORS['primary']};
    outline: none;
}}

/* List widgets - clean cards */
QListWidget {{
    background-color: {T['list']};
    border: 1px solid {COLORS['border']};
    border-radius: 8px;
    outline: none;
    padding: 4px;
}}

QListWidget::item {{
    background-color: transparent;
    border-radius: 6px;
    padding: 10px 12px;
    margin: 2px 0;
    color: {COLORS['text_dark']};
}}

QListWidget::item:selected {{
    background-color: {T['primary-fill']};
    color: {T['on-primary']};
}}

QListWidget::item:hover {{
    background-color: {T['hover-wash']};
}}

/* Group boxes - subtle cards */
QGroupBox {{
    background-color: {T['card']};
    border: 1px solid {COLORS['border']};
    border-radius: 8px;
    margin-top: 12px;
    padding: 16px;
    font-weight: 600;
    color: {COLORS['text_dark']};
}}

QGroupBox::title {{
    subcontrol-origin: margin;
    subcontrol-position: top left;
    padding: 0 8px;
    background-color: {T['card']};
    color: {T['primary-text']};
    font-size: {_px('group-title')}px;{_fam('group-title')}
}}

/* Scrollbars - minimal, modern */
QScrollBar:vertical {{
    background-color: transparent;
    width: 12px;
    margin: 0;
}}

QScrollBar::handle:vertical {{
    background-color: {COLORS['text_muted']};
    border-radius: 6px;
    min-height: 30px;
    margin: 2px;
}}

QScrollBar::handle:vertical:hover {{
    background-color: {COLORS['text_secondary']};
}}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0;
}}

QScrollBar:horizontal {{
    background-color: transparent;
    height: 12px;
    margin: 0;
}}

QScrollBar::handle:horizontal {{
    background-color: {COLORS['text_muted']};
    border-radius: 6px;
    min-width: 30px;
    margin: 2px;
}}

QScrollBar::handle:horizontal:hover {{
    background-color: {COLORS['text_secondary']};
}}

QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{
    width: 0;
}}

/* Combo boxes - modern dropdown */
QComboBox {{
    background-color: {T['field']};
    border: 1px solid {T['border-field']};
    border-radius: 6px;
    padding: 6px 12px;
    min-height: 28px;
    color: {COLORS['text_dark']};
}}

QComboBox:hover {{
    border-color: {T['hover-border']};
}}

QComboBox::drop-down {{
    border: none;
    width: 20px;
}}

QComboBox::down-arrow {{
    image: none;
    border-left: 4px solid transparent;
    border-right: 4px solid transparent;
    border-top: 6px solid {COLORS['text_secondary']};
    margin-right: 6px;
}}

QComboBox QAbstractItemView {{
    background-color: {T['card']};
    border: 1px solid {COLORS['border']};
    border-radius: 6px;
    selection-background-color: {T['primary-fill']};
    selection-color: {T['on-primary']};
    outline: none;
    padding: 4px;
}}

/* Spin boxes */
QSpinBox {{
    background-color: {T['field']};
    border: 1px solid {T['border-field']};
    border-radius: 6px;
    padding: 4px 8px;
    min-height: 28px;
}}

/* Menu bar - clean and minimal */
QMenuBar {{
    background-color: {T['panel']};
    border-bottom: 1px solid {T['border-subtle']};
    padding: 4px;
}}

QMenuBar::item {{
    background-color: transparent;
    padding: 8px 12px;
    border-radius: 4px;
}}

QMenuBar::item:selected {{
    background-color: {T['hover-wash']};
    color: {T['primary-text']};
}}

QMenu {{
    background-color: {T['card']};
    border: 1px solid {COLORS['border']};
    border-radius: 8px;
    padding: 4px;
}}

QMenu::item {{
    padding: 8px 24px 8px 12px;
    border-radius: 4px;
}}

QMenu::item:selected {{
    background-color: {T['primary-fill']};
    color: {T['on-primary']};
}}

/* Status bar */
QStatusBar {{
    background-color: {T['panel']};
    border-top: 1px solid {T['border-subtle']};
    color: {COLORS['text_secondary']};
    padding: 4px 8px;
}}

/* Toolbar - minimal */
QToolBar {{
    background-color: {T['panel']};
    border: none;
    border-bottom: 1px solid {T['border-subtle']};
    spacing: 8px;
    padding: 8px;
}}

QToolBar::separator {{
    background-color: {T['border-subtle']};
    width: 1px;
    margin: 4px 8px;
}}

/* Labels - hierarchy */
QLabel {{
    color: {COLORS['text_dark']};
}}

QLabel[heading="true"] {{
    font-size: {_px('screen-title')}px;{_fam('screen-title')}
    font-weight: 700;
    color: {COLORS['text_dark']};
}}

QLabel[subheading="true"] {{
    font-size: {_px('subheading')}px;{_fam('subheading')}
    font-weight: 600;
    color: {COLORS['text_dark']};
}}

QLabel[muted="true"] {{
    color: {COLORS['text_secondary']};
    font-size: {_px('hint')}px;
}}

/* Splitter - invisible */
QSplitter::handle {{
    background-color: transparent;
    width: 1px;
}}

QSplitter::handle:hover {{
    background-color: {T['splitter-hover']};
}}

/* Chat widget - special styling */
#chatWidget {{
    background-color: {T['panel']};
    border-left: 1px solid {T['border-subtle']};
}}

/* Cards for content sections */
.card {{
    background-color: {T['card']};
    border: 1px solid {COLORS['border']};
    border-radius: 8px;
    padding: 16px;
}}

.card:hover {{
    border-color: {T['hover-border']};
    box-shadow: 0 2px 8px rgba(0, 0, 0, 0.05);
}}
"""

# Question d (N.2): the page keeps the font the writer's text has always had
# where it sets none of its own, the platform font at 13 px, whatever the
# interface's font and size set. Nocturne only: Light's text is above as it was.
if _theme.is_nocturne():
    MODERN_STYLE += (f"\nEnhancedTextEditor {{\n    font-family: '{_theme.SYSTEM_FONT}';\n"
                     f"    font-size: {_fonts.LIGHT_ROLES['body'][0]}px;\n}}\n")

# N.6: the page is a white sheet with rounded corners in both themes (the
# writer, 1 Dec 2026: "i am liking a white page with black text now. can we
# round the pages borders?" and "lights pages should be rounded as well").
# In Light only the corners change (PAGE_CORNERS, the one change to Light
# this pass makes on purpose); in Nocturne the sheet is white with black
# text and its paper edge, on the dark window.
_P = _theme.paper
PAGE_CORNERS = "\nEnhancedTextEditor {\n    border-radius: 12px;\n}\n"
# In Nocturne the sheet is a frame round the margin and the text
# (page_sheet.wrap); the text inside it has no fill or edge of its own.
PAGE_SHEET = (f"\nEnhancedTextEditor {{\n"
              f"    background-color: transparent;\n"
              f"    color: {_P('page-text')};\n"
              f"    border: none;\n"
              f"    border-radius: 0px;\n"
              f"    selection-background-color: {_P('selection')};\n"
              f"    selection-color: {_P('page-text')};\n}}\n"
              f"EnhancedTextEditor:focus {{\n    border: none;\n}}\n")

# N.3: the shared parts in Nocturne (DESIGN.md, Components, Elevation &
# Depth, Shapes). Later rules win, so these restate only what differs from
# the rules above; Light never reads them. Paddings and border widths are
# kept, so a button, a field and a tab are the size they were.
from pathlib import Path as _Path
_UI = (_Path(__file__).resolve().parent.parent.parent / "assets" / "ui").as_posix()

# The arrow of a picker and of the size box, in a grey that shows on the
# theme's field (LF.8b): Light's was 2.6 to 1, and is now its ``ink_faint``.
ARROW_DOWN, ARROW_UP = (f"{_UI}/arrow-{way}{'' if _theme.is_nocturne() else '-light'}.svg"
                        for way in ("down", "up"))

# A picker's arrow, the same chevron in both themes (LF.1). Light's own rule
# above draws a triangle out of borders, which Qt paints as a grey square, so
# this is added after it: Light's older text is kept as it was.
PICKER_ARROW = f"""QComboBox::down-arrow {{
    image: url({ARROW_DOWN});
    border: none;
    width: 10px;
    height: 10px;
}}
"""

# Light's words and fills that every screen shares, in the scheme's darker grey
# and violet, so that they can be read (LF.8b; the writer, 23 Dec: "stick to the
# color scheme but make sure everything is visible"). Added after Light's older
# text, which is kept as it was: tabs, a field's grey words when it is empty, the
# white words on violet, the status bar.
LIGHT_SEEN = f"""
QLineEdit, QTextEdit, QPlainTextEdit {{
    placeholder-text-color: {COLORS['ink_faint']};
}}
QTabBar::tab {{
    color: {COLORS['ink_soft']};
}}
QTabBar::tab:selected, QTabBar::tab:hover {{
    color: {T['accent-ink']};
}}
QTabBar::tab:disabled {{
    color: {COLORS['ink_faint']};
}}
QGroupBox::title {{
    color: {T['accent-ink']};
}}
QPushButton[secondary="true"] {{
    color: {T['accent-ink']};
}}
QPushButton:default {{
    background-color: {T['primary-fill-hover']};
    border-color: {T['primary-fill-hover']};
}}
QPushButton:default:hover {{
    background-color: {COLORS['primary_ink']};
}}
QListWidget::item:selected, QMenu::item:selected {{
    background-color: {T['primary-fill-hover']};
}}
QComboBox QAbstractItemView {{
    selection-background-color: {T['primary-fill-hover']};
}}
QStatusBar, QLabel[muted="true"] {{
    color: {COLORS['ink_soft']};
}}

/* LF.14, every screen: where a field ends (a white one on a white card), as
   Write's panel has had since LF.8b. What only shows words keeps its pale edge,
   and so does the page. */
QLineEdit, QTextEdit, QPlainTextEdit, QComboBox, QSpinBox {{
    border-color: {T['text-grey-888']};
}}
QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus, QComboBox:hover {{
    border-color: {COLORS['primary']};
}}
QTextEdit[readOnly="true"], QPlainTextEdit[readOnly="true"], EnhancedTextEditor {{
    border-color: {T['border-field']};
}}
EnhancedTextEditor:focus {{
    border-color: {COLORS['primary']};
}}
/* Words chosen in a field. */
QLineEdit, QPlainTextEdit {{
    selection-background-color: {T['primary-fill-hover']};
    selection-color: {T['on-primary']};
}}
/* The chosen row of a tree or a table, as a list's is. */
QTreeView, QTableView {{
    selection-background-color: {T['primary-fill-hover']};
    selection-color: {T['on-primary']};
}}

/* LF.28: the tick box of a row, in every list, tree and table (the writer, 24 Dec:
   "we should keep the theme we chose"). It was left to the computer, whose edge was
   the colour of a list's row. The size is the computer's own, 18 px with its edge,
   so no word moves. On the chosen row the edge is white. */
QListView::indicator, QTreeView::indicator, QTableView::indicator {{
    width: 16px;
    height: 16px;
    border: 1px solid {COLORS['ink_faint']};
    border-radius: 4px;
    background-color: {COLORS['surface']};
}}
QListView::indicator:checked, QTreeView::indicator:checked, QTableView::indicator:checked,
QListView::indicator:indeterminate, QTreeView::indicator:indeterminate, QTableView::indicator:indeterminate {{
    background-color: {T['primary-fill-hover']};
    border-color: {T['primary-fill-hover']};
    image: url({_UI}/check.svg);
}}
QListView::indicator:indeterminate, QTreeView::indicator:indeterminate, QTableView::indicator:indeterminate {{
    image: url({_UI}/partly.svg);
}}
QListView::indicator:disabled, QTreeView::indicator:disabled, QTableView::indicator:disabled {{
    background-color: {COLORS['surface_muted']};
    border-color: {T['text-grey-888']};
}}
QListView::indicator:checked:disabled, QTreeView::indicator:checked:disabled,
QTableView::indicator:checked:disabled, QListView::indicator:indeterminate:disabled,
QTreeView::indicator:indeterminate:disabled, QTableView::indicator:indeterminate:disabled {{
    background-color: {T['text-grey-888']};
}}
QListView::indicator:selected, QTreeView::indicator:selected, QTableView::indicator:selected {{
    border-color: {T['on-primary']};
}}

/* A dialog's coloured button while it cannot be pressed (LF.24 (a)): it kept the
   violet and the white words. ``seen.OFF`` says the same for the others. */
QPushButton:default:disabled {{
    background-color: {COLORS['border_strong']};
    border-color: {COLORS['border_strong']};
    color: {COLORS['ink_faint']};
}}
"""

NOCTURNE_PARTS = f"""
/* Plain button: no fill, a thin edge; hover lifts it a step. */
QPushButton {{
    background-color: transparent;
    color: {T['text']};
    border: 1px solid {T['border']};
}}
QPushButton:hover {{
    background-color: {T['card']};
    border-color: {T['border-strong']};
}}
QPushButton:pressed, QPushButton:checked {{
    background-color: {T['primary-tint']};
    color: {T['text']};
    border-color: {T['primary']};
}}
QPushButton:disabled {{
    background-color: transparent;
    color: {T['text-disabled']};
    border-color: {T['border-subtle']};
}}
QPushButton:default {{
    background-color: {T['primary-fill']};
    color: {T['on-primary']};
    border: 1px solid {T['primary-fill']};
}}
QPushButton:default:hover {{
    background-color: {T['primary-fill-hover']};
    border-color: {T['primary-fill-hover']};
}}
QPushButton:default:disabled {{
    background-color: {T['primary-fill-disabled']};
    color: {T['text-disabled']};
    border-color: {T['primary-fill-disabled']};
}}
QToolButton {{
    background-color: transparent;
    color: {T['text']};
    border: 1px solid transparent;
    border-radius: 6px;
}}
QToolButton:hover {{
    background-color: {T['card']};
    border-color: {T['border']};
}}
QToolButton:pressed, QToolButton:checked {{
    background-color: {T['primary-tint']};
    border-color: {T['primary']};
}}

/* Fields: a panel fill and an edge you can find; focus is a 1 px accent line. */
QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus,
QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus {{
    border: 1px solid {T['primary']};
}}
QDoubleSpinBox, QDateEdit, QTimeEdit, QDateTimeEdit {{
    background-color: {T['field']};
    border: 1px solid {T['border-field']};
    border-radius: 6px;
    color: {T['text']};
}}
QSpinBox {{
    color: {T['text']};
}}
QComboBox:hover {{
    border-color: {T['border-strong']};
}}
{PICKER_ARROW}QComboBox QAbstractItemView {{
    background-color: {T['card']};
    border: 1px solid {T['border-strong']};
    border-radius: 8px;
    color: {T['text']};
    selection-background-color: {T['elevated']};
    selection-color: {T['text']};
}}

/* Tick boxes and radio buttons. */
QCheckBox, QRadioButton {{
    color: {T['text']};
    spacing: 8px;
}}
QCheckBox::indicator, QRadioButton::indicator {{
    width: 14px;
    height: 14px;
    border: 1px solid {T['border-field']};
    background-color: {T['panel']};
}}
QCheckBox::indicator {{ border-radius: 4px; }}
QRadioButton::indicator {{ border-radius: 8px; }}
QCheckBox::indicator:hover, QRadioButton::indicator:hover {{
    border-color: {T['primary']};
}}
QCheckBox::indicator:checked {{
    background-color: {T['primary-fill']};
    border-color: {T['primary-fill']};
    image: url({_UI}/check.svg);
}}
QRadioButton::indicator:checked {{
    background-color: {T['primary-fill']};
    border-color: {T['primary-fill']};
    image: url({_UI}/radio-dot.svg);
}}
QCheckBox::indicator:disabled, QRadioButton::indicator:disabled {{
    border-color: {T['border-subtle']};
    background-color: {T['canvas']};
}}
QCheckBox:disabled, QRadioButton:disabled {{
    color: {T['text-disabled']};
}}

/* Tab bars sit on the surface under them: no strip of their own. macOS
   draws a grey base under a tab bar (most of all a document-mode one, as
   the main window's two lines of tabs, decision 37) unless
   the bar is told not to; drawBase off and no fill or edge here. */
QTabBar {{
    qproperty-drawBase: 0;
    background-color: transparent;
    border: none;
}}
QTabWidget::tab-bar {{
    background-color: transparent;
}}

/* Tabs: words over a 2 px accent line (the bottom padding takes the third
   pixel, so a tab is the height it was). */
QTabBar::tab {{
    border-bottom: 2px solid transparent;
    padding-bottom: 13px;
}}
QTabBar::tab:selected {{
    color: {T['text']};
    border-bottom: 2px solid {T['primary']};
}}
QTabWidget::pane {{
    background-color: {T['panel']};
}}

/* Lists, trees and tables. */
QListView, QTreeView, QTableView {{
    background-color: {T['panel']};
    alternate-background-color: {T['card']};
    border: 1px solid {T['border']};
    border-radius: 8px;
    color: {T['text']};
    outline: none;
    selection-background-color: {T['primary-fill']};
    selection-color: {T['on-primary']};
}}
QTreeView::item:hover, QListView::item:hover, QTableView::item:hover {{
    background-color: {T['card']};
}}
QTreeView::item:selected, QListView::item:selected, QTableView::item:selected {{
    background-color: {T['primary-fill']};
    color: {T['on-primary']};
}}
QListWidget::item:hover {{
    background-color: {T['card']};
}}
QHeaderView::section {{
    background-color: {T['card']};
    color: {T['text-soft']};
    border: none;
    border-bottom: 1px solid {T['border']};
    border-right: 1px solid {T['border-subtle']};
    padding: 4px 8px;
}}
QTableCornerButton::section {{
    background-color: {T['card']};
    border: none;
}}

/* Group boxes: a card. */
QGroupBox {{
    background-color: {T['card']};
    border: 1px solid {T['border']};
}}
/* N.9: a card's title sits inside it, in the text colour at the
   subheading size, as every mock draws it (it sat on the edge in violet). */
QGroupBox {{
    margin-top: 0;
    padding: 38px 16px 14px 16px;
}}
QGroupBox::title {{
    subcontrol-origin: padding;
    subcontrol-position: top left;
    left: 16px;
    top: 12px;
    padding: 0;
    background-color: transparent;
    color: {T['text']};
    font-size: {_px('subheading')}px;{_fam('subheading')}
    font-weight: 600;
}}

/* Tooltips float like the mocks' cards (the writer, 1 Dec: "lets use the
   floating cards"): the card, the stronger edge, 8 px corners. */
QToolTip {{
    background-color: {T['tooltip']};
    color: {T['tooltip-text']};
    border: 1px solid {T['tooltip-border']};
    border-radius: {T['radius-lg']}px;
    padding: 6px 10px;
    font-size: {_px('hint')}px;
}}

/* Things that float: menus at level 3 (card, a stronger edge). */
QMenu {{
    background-color: {T['card']};
    border: 1px solid {T['border-strong']};
    color: {T['text']};
}}
QMenu::item:selected {{
    background-color: {T['elevated']};
    color: {T['text']};
}}
QMenu::item:disabled {{
    color: {T['text-disabled']};
}}
QMenu::separator {{
    height: 1px;
    background-color: {T['border']};
    margin: 4px 8px;
}}
QMenuBar::item:selected {{
    background-color: {T['card']};
    color: {T['text']};
}}

/* Scroll bars: thin handles on the panel (the bar keeps its width). */
QScrollBar:vertical, QScrollBar:horizontal {{
    background-color: transparent;
}}
QScrollBar::handle:vertical, QScrollBar::handle:horizontal {{
    background-color: {T['elevated']};
    margin: 3px;
}}
QScrollBar::handle:vertical:hover, QScrollBar::handle:horizontal:hover {{
    background-color: {T['border-strong']};
}}
QScrollBar::add-page, QScrollBar::sub-page {{
    background: transparent;
}}

/* Splitters and progress bars. */
QSplitter::handle:hover {{
    background-color: {T['primary']};
}}
QProgressBar {{
    background-color: {T['elevated']};
    border: none;
    border-radius: 4px;
    color: {T['text']};
    text-align: center;
}}
QProgressBar::chunk {{
    background-color: {T['success']};
    border-radius: 4px;
}}

/* Dialogs and the window behind everything. */
QDialog {{
    background-color: {T['canvas']};
}}
"""

# What Nocturne's own words and marks need to be seen (LF.20), after its parts, as
# ``LIGHT_SEEN`` is after Light's: words that cannot be used yet, on the grey of a
# coloured button and on a tinted card (they were 2.2 to 2.8 to 1); and the tick
# boxes of a list's rows, whose edge was the colour of the row. The box is the
# size it was (18 px with its edge).
NOCTURNE_SEEN = f"""
QPushButton:default:disabled, QCheckBox:disabled, QRadioButton:disabled {{
    color: {T['ink_disabled']};
}}
QListView::indicator, QTreeView::indicator, QTableView::indicator {{
    width: 16px;
    height: 16px;
    border: 1px solid {T['border-field']};
    border-radius: 4px;
    background-color: {T['panel']};
}}
QListView::indicator:checked, QTreeView::indicator:checked, QTableView::indicator:checked {{
    background-color: {T['primary-fill']};
    border-color: {T['primary-fill']};
    image: url({_UI}/check.svg);
}}
"""

MODERN_STYLE += NOCTURNE_PARTS + NOCTURNE_SEEN if _theme.is_nocturne() else LIGHT_SEEN + PICKER_ARROW

# The page comes last, so its rules win over the general ones (N.6).
MODERN_STYLE += PAGE_SHEET if _theme.is_nocturne() else PAGE_CORNERS

# Icon mappings for modern UI
ICONS = {
    'worldbuilding': '🌍',
    'characters': '👥',
    'story': '📖',
    'manuscript': '✍️',
    'images': '🎨',
    'grader': '📊',
    'agents': '📧',
    'save': '💾',
    'export': '📤',
    'import': '📥',
    'ai': '✨',
    'chat': '💬',
    'settings': '⚙️',
}


def get_modern_style():
    """Get the modern stylesheet. In Nocturne a bundled family that did not
    load is replaced by the system font (N.2)."""
    if not _theme.is_nocturne():
        return MODERN_STYLE
    style = MODERN_STYLE
    for name in _fonts.failed():
        style = style.replace(f"'{name}'", f"'{_theme.SYSTEM_FONT}'")
    return style


def get_icon(name: str) -> str:
    """Get icon for a given name."""
    return ICONS.get(name, '')
