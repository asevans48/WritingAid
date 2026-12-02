"""Line icons in place of emoji, in both themes (piece N.12).

The writer, 1 Dec 2026: "the icons should carry across both styles" and
"icons should be sooner". The mocks draw their icons from Material Symbols
Outlined (Google, Apache 2.0); the app's buttons and headings carry emoji
in their words ("✨ Improve", "🗑 Delete").

**No text changes.** ``assets/icons/WritingAidIcons.ttf`` is a small font,
built by ``scripts/build_icon_font.py``, whose only characters are the
emoji in ``MAP``, each drawn as its Material glyph (regular weight,
outlined, sized and centred for the text beside it). The style sheet lists
it second after every text family (``family_list``), so a widget's words
come from the text font and its emoji from this one. Every ``text()``,
every test that reads a label, every saved file and every export stays as
it was.

* Qt 6.9 and later send emoji to the system's colour emoji font before
  looking at the family list; ``prepare()`` turns that off
  (``QT_DISABLE_EMOJI_SEGMENTER``) before the ``QApplication`` exists, so
  ordinary font fallback applies, as in earlier Qt.
* The page is not given the family: emoji the writer typed in a chapter
  stay in colour, as they always were.
* Typographic signs the text font draws well stay text: arrows, the
  small triangles (▸ ▾ ▶), ✓ ✕ ✗, ● ○ ■, ★ ☆, ☐ ☑, ⌘ ⇧.
* The coloured circles (🔴 🟡 🟢 ⚪) stay in colour: their colour is what
  they say.
* If the font cannot be loaded, the emoji show as before.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Dict

FAMILY = "WritingAid Icons"
FILE = Path(__file__).resolve().parent.parent.parent / "assets" / "icons" / "WritingAidIcons.ttf"
SEGMENTER_ENV = "QT_DISABLE_EMOJI_SEGMENTER"

# emoji (by code point) → Material Symbols name. The variation selectors
# (U+FE0E, U+FE0F) and the joiner (U+200D) are empty, zero-width glyphs,
# so "🗑️" stays one icon.
MAP: Dict[int, str] = {
    0x2728: "auto_awesome",      # ✨ Improve, Companion
    0x26A0: "warning",           # ⚠
    0x1F4DD: "edit_note",        # 📝
    0x1F5D1: "delete",           # 🗑
    0x1F3AC: "movie",            # 🎬
    0x2795: "add",               # ➕
    0x2796: "remove",            # ➖
    0x1F3A4: "mic",              # 🎤
    0x1F399: "mic_external_on",  # 🎙
    0x1F4A1: "lightbulb",        # 💡
    0x1F4D6: "menu_book",        # 📖
    0x270F: "edit",              # ✏
    0x270E: "edit",              # ✎
    0x2705: "check_circle",      # ✅
    0x274C: "cancel",            # ❌
    0x2716: "close",             # ✖
    0x1F5D9: "close",            # 🗙
    0x1F916: "smart_toy",        # 🤖
    0x1F517: "link",             # 🔗
    0x1F50D: "search",           # 🔍
    0x1F50E: "search",           # 🔎
    0x2B50: "star",              # ⭐
    0x1F31F: "star",             # 🌟
    0x23F8: "pause",             # ⏸
    0x23F9: "stop",              # ⏹
    0x23F1: "timer",             # ⏱
    0x23F3: "hourglass_top",     # ⏳
    0x23F0: "alarm",             # ⏰
    0x23CF: "eject",             # ⏏
    0x23EA: "fast_rewind",       # ⏪
    0x23E9: "fast_forward",      # ⏩
    0x23EE: "skip_previous",     # ⏮
    0x23ED: "skip_next",         # ⏭
    0x23CE: "keyboard_return",   # ⏎
    0x1F4E5: "download",         # 📥
    0x1F4E4: "upload",           # 📤
    0x1F4CC: "push_pin",         # 📌
    0x1F4CD: "location_on",      # 📍
    0x1F4BE: "save",             # 💾
    0x1F441: "visibility",       # 👁
    0x1F440: "visibility",       # 👀
    0x1F4C4: "description",      # 📄
    0x1F4E6: "inventory_2",      # 📦
    0x1F3AD: "theater_comedy",   # 🎭
    0x1F3A8: "palette",          # 🎨
    0x1F4AC: "chat_bubble",      # 💬
    0x1F3AF: "target",           # 🎯
    0x1F50A: "volume_up",        # 🔊
    0x1F508: "volume_mute",      # 🔈
    0x1F507: "volume_off",       # 🔇
    0x1F4CA: "bar_chart",        # 📊
    0x1F4C8: "trending_up",      # 📈
    0x270D: "draw",              # ✍
    0x1F4CB: "content_paste",    # 📋
    0x1F44D: "thumb_up",         # 👍
    0x1F44E: "thumb_down",       # 👎
    0x1F4DA: "library_books",    # 📚
    0x1F4D8: "book",             # 📘
    0x1F4D1: "bookmarks",        # 📑
    0x1F4DC: "history_edu",      # 📜
    0x1F9E0: "psychology",       # 🧠
    0x1F5E3: "record_voice_over",  # 🗣
    0x1F5BC: "image",            # 🖼
    0x1F5A5: "desktop_windows",  # 🖥
    0x1F39E: "theaters",         # 🎞
    0x1F3A5: "videocam",         # 🎥
    0x1F512: "lock",             # 🔒
    0x1F511: "key",              # 🔑
    0x2B07: "arrow_downward",    # ⬇
    0x2B06: "arrow_upward",      # ⬆
    0x1F4C1: "folder",           # 📁
    0x1F4C2: "folder_open",      # 📂
    0x1F5C2: "folder_copy",      # 🗂
    0x1F52C: "biotech",          # 🔬
    0x1F9EA: "science",          # 🧪
    0x1F9F9: "cleaning_services",  # 🧹
    0x2699: "settings",          # ⚙
    0x1F39A: "tune",             # 🎚
    0x1F504: "sync",             # 🔄
    0x1F500: "shuffle",          # 🔀
    0x1F501: "repeat",           # 🔁
    0x1F442: "hearing",          # 👂
    0x1F3A7: "headphones",       # 🎧
    0x1F6AB: "block",            # 🚫
    0x1F6D1: "do_not_disturb_on",  # 🛑
    0x1F464: "person",           # 👤
    0x1F465: "group",            # 👥
    0x1F91D: "handshake",        # 🤝
    0x1F9D0: "rate_review",      # 🧐 Critique
    0x1F917: "sentiment_satisfied",  # 🤗
    0x1F4B0: "payments",         # 💰
    0x1F4B8: "payments",         # 💸
    0x1F4BC: "work",             # 💼
    0x2694: "swords",            # ⚔
    0x1F5FA: "map",              # 🗺
    0x1F9ED: "explore",          # 🧭
    0x1F30D: "public",           # 🌍
    0x1F310: "language",         # 🌐
    0x1F33F: "eco",              # 🌿
    0x1F981: "pets",             # 🦁
    0x1F54A: "flutter_dash",     # 🕊
    0x1F9E9: "extension",        # 🧩
    0x2601: "cloud",             # ☁
    0x1F324: "partly_cloudy_day",  # 🌤
    0x1F32C: "air",              # 🌬
    0x1F311: "dark_mode",        # 🌑
    0x1F305: "wb_twilight",      # 🌅
    0x1F307: "location_city",    # 🌇
    0x1F3DB: "account_balance",  # 🏛
    0x1F3E0: "home",             # 🏠
    0x1F3D8: "holiday_village",  # 🏘
    0x1FA79: "healing",          # 🩹
    0x1F48A: "medication",       # 💊
    0x26A1: "bolt",              # ⚡
    0x1F525: "local_fire_department",  # 🔥
    0x1F3B5: "music_note",       # 🎵
    0x1F3BC: "queue_music",      # 🎼
    0x1F5DC: "compress",         # 🗜
    0x2702: "content_cut",       # ✂
    0x1F396: "military_tech",    # 🎖
    0x1F3C6: "trophy",           # 🏆
    0x1F4E7: "mail",             # 📧
    0x1F527: "build",            # 🔧
    0x1F6E0: "handyman",         # 🛠
    0x2696: "balance",           # ⚖
    0x1F4C5: "calendar_today",   # 📅
    0x267B: "recycling",         # ♻
    0x1F6E1: "shield",           # 🛡
    0x1F4D0: "straighten",       # 📐
    0x1F393: "school",           # 🎓
    0x1F680: "rocket_launch",    # 🚀
    0x1F6B0: "water_drop",       # 🚰
    0x1F37D: "restaurant",       # 🍽
    0x2620: "skull",             # ☠
    0x1F520: "match_case",       # 🔠
    0x260E: "call",              # ☎
}
QUIET = (0xFE0E, 0xFE0F, 0x200D)

_loaded = None


def prepare() -> None:
    """Before the ``QApplication`` exists: let the family list, not Qt's
    emoji segmenter, choose the font for an emoji."""
    os.environ.setdefault(SEGMENTER_ENV, "1")


def load() -> bool:
    """Register the icon font with Qt, once; whether it is there. Needs the
    ``QApplication``; never raises."""
    global _loaded
    if _loaded is not None:
        return _loaded
    try:
        from PyQt6.QtGui import QFontDatabase, QGuiApplication
        if QGuiApplication.instance() is None:
            return False
        fid = QFontDatabase.addApplicationFont(str(FILE)) if FILE.is_file() else -1
        _loaded = fid >= 0 and FAMILY in QFontDatabase.applicationFontFamilies(fid)
    except Exception:
        _loaded = False
    if not _loaded:
        try:
            from src.ai.book_check_job import log_crash
            log_crash("icons: the icon font did not load; emoji show as before")
        except Exception:
            pass
    return bool(_loaded)


def family_list(first: str) -> str:
    """A style sheet's family list: ``first``, then the icons."""
    return f"'{first}', '{FAMILY}'"
