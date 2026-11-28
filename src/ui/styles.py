"""Modern stylesheet for Writer Platform."""
import sys

# Platform-native UI font: avoids Qt font-alias warnings on both macOS and Windows
SYSTEM_FONT = "Helvetica Neue" if sys.platform == "darwin" else "Segoe UI"

# Color palette - inspired by creative writing tools
COLORS = {
    # Primary colors - warm, creative tones
    'primary': '#6366f1',      # Indigo
    'primary_dark': '#4f46e5',
    'primary_light': '#818cf8',

    # Accent colors
    'accent': '#ec4899',       # Pink for creative elements
    'accent_light': '#f9a8d4',

    # Neutrals - comfortable for long writing sessions
    'bg_primary': '#1e1e1e',   # Dark background
    'bg_secondary': '#2a2a2a',
    'bg_tertiary': '#353535',
    'bg_light': '#f5f5f5',     # Light mode background

    # Text colors
    'text_primary': '#e5e5e5',
    'text_secondary': '#a3a3a3',
    'text_muted': '#737373',
    'text_dark': '#1a1a1a',    # For light backgrounds

    # Semantic colors
    'success': '#10b981',
    'warning': '#f59e0b',
    'error': '#ef4444',
    'info': '#3b82f6',

    # Light panels (the app's light theme). These are the values the newer
    # panels set by hand; the shared kit (ui_kit.py) uses them by name.
    'surface': '#ffffff',
    'surface_muted': '#f3f4f6',
    'surface_hover': '#e5e7eb',
    'border': '#e5e7eb',
    'border_strong': '#d1d5db',
    'ink': '#1f2937',          # body text on light panels
    'ink_soft': '#4b5563',
    'ink_faint': '#6b7280',
    'primary_tint': '#eef2ff',
    'primary_ink': '#312e81',
    # One look (D.8): the tints and darker text shades screens set by hand.
    'primary_border': '#c7d2fe',
    'surface_soft': '#f9fafb', 'paper_warm': '#fffdf7', 'ink_disabled': '#9ca3af',
    'success_ink': '#059669', 'success_tint': '#ecfdf5',
    'warning_ink': '#b45309', 'warning_tint': '#fffbeb', 'warning_border': '#fde68a',
    'error_ink': '#dc2626', 'error_tint': '#fef2f2', 'error_border': '#fecaca',
    'info_ink': '#0369a1', 'info_tint': '#f0f9ff',
    'violet': '#8b5cf6', 'violet_ink': '#6d28d9', 'violet_tint': '#ede9fe',
    'accent_ink': '#be185d',
    # D.8 third session: a run log's dark box, and two more borders.
    'console_bg': '#111827', 'success_border': '#6ee7b7', 'info_border': '#bfdbfe',
}

# Modern stylesheet
MODERN_STYLE = f"""
/* Global styles - explicit font-size prevents Qt warning about point size <= 0 */
QWidget {{
    font-family: '{SYSTEM_FONT}';
    font-size: 13px;
    color: {COLORS['text_dark']};
}}

/* Explicit font sizes for interactive elements to prevent font inheritance issues */
QToolButton, QToolBar QToolButton {{
    font-size: 13px;
}}

QAction {{
    font-size: 13px;
}}

QToolTip {{
    font-size: 12px;
    background-color: #1a1a1a;
    color: white;
    border: 1px solid #333;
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
    background-color: white;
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
    font-size: 14px;
}}

QTabBar::tab:selected {{
    color: {COLORS['primary']};
    border-bottom: 3px solid {COLORS['primary']};
}}

QTabBar::tab:hover {{
    color: {COLORS['primary_light']};
    background-color: rgba(99, 102, 241, 0.05);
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
    font-size: 13px;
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
    background-color: {COLORS['primary']};
    color: white;
    border: 1px solid {COLORS['primary']};
}}

QPushButton:default:hover {{
    background-color: {COLORS['primary_dark']};
}}

QPushButton:disabled {{
    background-color: {COLORS['surface']};
    color: {COLORS['text_muted']};
    border-color: {COLORS['border']};
}}

/* Secondary button style */
QPushButton[secondary="true"] {{
    background-color: transparent;
    color: {COLORS['primary']};
    border: 1px solid {COLORS['primary']};
}}

QPushButton[secondary="true"]:hover {{
    background-color: rgba(99, 102, 241, 0.1);
}}

/* Text input fields - clean, minimal */
QLineEdit, QTextEdit, QPlainTextEdit {{
    background-color: white;
    border: 1px solid #e5e7eb;
    border-radius: 6px;
    padding: 8px 12px;
    color: {COLORS['text_dark']};
    selection-background-color: {COLORS['primary_light']};
}}

QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus {{
    border: 2px solid {COLORS['primary']};
    outline: none;
}}

/* List widgets - clean cards */
QListWidget {{
    background-color: white;
    border: 1px solid #e5e7eb;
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
    background-color: {COLORS['primary']};
    color: white;
}}

QListWidget::item:hover {{
    background-color: rgba(99, 102, 241, 0.1);
}}

/* Group boxes - subtle cards */
QGroupBox {{
    background-color: white;
    border: 1px solid #e5e7eb;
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
    background-color: white;
    color: {COLORS['primary']};
    font-size: 14px;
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
    background-color: white;
    border: 1px solid #e5e7eb;
    border-radius: 6px;
    padding: 6px 12px;
    min-height: 28px;
    color: {COLORS['text_dark']};
}}

QComboBox:hover {{
    border-color: {COLORS['primary_light']};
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
    background-color: white;
    border: 1px solid #e5e7eb;
    border-radius: 6px;
    selection-background-color: {COLORS['primary']};
    selection-color: white;
    outline: none;
    padding: 4px;
}}

/* Spin boxes */
QSpinBox {{
    background-color: white;
    border: 1px solid #e5e7eb;
    border-radius: 6px;
    padding: 4px 8px;
    min-height: 28px;
}}

/* Menu bar - clean and minimal */
QMenuBar {{
    background-color: white;
    border-bottom: 1px solid #e5e7eb;
    padding: 4px;
}}

QMenuBar::item {{
    background-color: transparent;
    padding: 8px 12px;
    border-radius: 4px;
}}

QMenuBar::item:selected {{
    background-color: rgba(99, 102, 241, 0.1);
    color: {COLORS['primary']};
}}

QMenu {{
    background-color: white;
    border: 1px solid #e5e7eb;
    border-radius: 8px;
    padding: 4px;
}}

QMenu::item {{
    padding: 8px 24px 8px 12px;
    border-radius: 4px;
}}

QMenu::item:selected {{
    background-color: {COLORS['primary']};
    color: white;
}}

/* Status bar */
QStatusBar {{
    background-color: white;
    border-top: 1px solid #e5e7eb;
    color: {COLORS['text_secondary']};
    padding: 4px 8px;
}}

/* Toolbar - minimal */
QToolBar {{
    background-color: white;
    border: none;
    border-bottom: 1px solid #e5e7eb;
    spacing: 8px;
    padding: 8px;
}}

QToolBar::separator {{
    background-color: #e5e7eb;
    width: 1px;
    margin: 4px 8px;
}}

/* Labels - hierarchy */
QLabel {{
    color: {COLORS['text_dark']};
}}

QLabel[heading="true"] {{
    font-size: 24px;
    font-weight: 700;
    color: {COLORS['text_dark']};
}}

QLabel[subheading="true"] {{
    font-size: 16px;
    font-weight: 600;
    color: {COLORS['text_dark']};
}}

QLabel[muted="true"] {{
    color: {COLORS['text_secondary']};
    font-size: 12px;
}}

/* Splitter - invisible */
QSplitter::handle {{
    background-color: transparent;
    width: 1px;
}}

QSplitter::handle:hover {{
    background-color: {COLORS['primary_light']};
}}

/* Chat widget - special styling */
#chatWidget {{
    background-color: white;
    border-left: 1px solid #e5e7eb;
}}

/* Cards for content sections */
.card {{
    background-color: white;
    border: 1px solid #e5e7eb;
    border-radius: 8px;
    padding: 16px;
}}

.card:hover {{
    border-color: {COLORS['primary_light']};
    box-shadow: 0 2px 8px rgba(0, 0, 0, 0.05);
}}
"""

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
    """Get the modern stylesheet."""
    return MODERN_STYLE


def get_icon(name: str) -> str:
    """Get icon for a given name."""
    return ICONS.get(name, '')
