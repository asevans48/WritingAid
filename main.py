"""
Writer Platform - Main Application Entry Point
A comprehensive platform for writers to organize books, short stories, and media.
"""

import gc
import sys
import os
from pathlib import Path

# Fix bitsandbytes CUDA version detection on newer CUDA runtimes (13.1+).
# bnb ships DLLs up to cu130; the cu130 binary is forward-compatible so
# we pin bnb to it when no exact match exists for the runtime CUDA version.
if sys.platform == "win32" and not os.environ.get("BNB_CUDA_VERSION"):
    try:
        _bnb_dir = Path(sys.prefix) / "Lib" / "site-packages" / "bitsandbytes"
        if _bnb_dir.exists():
            import torch
            if torch.cuda.is_available():
                _cuda_ver = torch.version.cuda  # e.g. "13.2"
                _cuda_tag = _cuda_ver.replace(".", "")  # "132"
                _dll = _bnb_dir / f"libbitsandbytes_cuda{_cuda_tag}.dll"
                if not _dll.exists():
                    # Find highest available CUDA DLL
                    _available = sorted(
                        _bnb_dir.glob("libbitsandbytes_cuda*.dll"))
                    if _available:
                        _best = _available[-1].stem.replace(
                            "libbitsandbytes_cuda", "")
                        os.environ["BNB_CUDA_VERSION"] = _best
    except Exception:
        pass

# Check Python version and warn if incorrect
def check_python_version():
    """Warn if using wrong Python version."""
    version_info = sys.version_info
    version_str = f"{version_info.major}.{version_info.minor}.{version_info.micro}"

    # Check if free-threaded Python
    is_free_threaded = hasattr(sys, '_is_gil_enabled')

    # Warnings
    if is_free_threaded:
        print("=" * 70)
        print("⚠️  WARNING: Running with FREE-THREADED Python!")
        print("=" * 70)
        print(f"Current Python: {version_str} (free-threaded)")
        print(f"Location: {sys.executable}")
        print()
        print("❌ Local models will NOT work with free-threaded Python!")
        print()
        print("✅ Solution: Run with the virtual environment:")
        print("   ./run.sh")
        print("   OR")
        print("   source venv/bin/activate && python main.py")
        print("=" * 70)
        print()

    if version_info.major == 3 and version_info.minor < 10:
        print("=" * 70)
        print(f"⚠️  WARNING: Python {version_str} is too old!")
        print("=" * 70)
        print(f"Current Python: {version_str}")
        print(f"Location: {sys.executable}")
        print()
        print("❌ MLX and modern transformers require Python 3.10+")
        print()
        print("✅ Solution: Run with the virtual environment:")
        print("   ./run.sh")
        print("=" * 70)
        print()

    # Success message for correct version
    if version_info.major == 3 and 10 <= version_info.minor <= 13 and not is_free_threaded:
        print(f"✓ Using Python {version_str} (correct version)")
        print(f"  Location: {sys.executable}")
        # Check if we're in venv
        in_venv = hasattr(sys, 'prefix') and sys.prefix != sys.base_prefix
        if in_venv:
            print(f"  Running in virtual environment ✓")
        else:
            print(f"  ⚠️  NOT running in virtual environment - this may cause issues!")

check_python_version()

# Check for required packages
def check_required_packages():
    """Check if required packages are installed.

    The two big ones are looked for, not loaded (SP.2): loading them took half
    a second of every start. One that is there but will not load says so where
    it is first used."""
    from importlib.util import find_spec
    missing = []

    try:
        import PyQt6
    except ImportError:
        missing.append("PyQt6")

    for name in ("huggingface_hub", "transformers"):
        if find_spec(name) is None:
            missing.append(name)

    if missing:
        print("=" * 70)
        print("⚠️  WARNING: Missing required packages!")
        print("=" * 70)
        print(f"Python: {sys.executable}")
        print(f"Missing packages: {', '.join(missing)}")
        print()
        print("✅ Solution: Run with the virtual environment:")
        print("   ./run.sh")
        print("   OR")
        print("   source venv/bin/activate && python main.py")
        print("=" * 70)
        print()
        return False
    return True

if not check_required_packages():
    print("Some packages are missing. The app may not work correctly.")
    print()

from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt, QtMsgType, qInstallMessageHandler
from PyQt6.QtGui import QFont, QIcon
from src.ui.main_window import MainWindow
from src.ui.styles import SYSTEM_FONT


def qt_message_handler(mode, context, message):
    """Custom Qt message handler to suppress known harmless warnings."""
    # Suppress the QFont point size warning - it's a cosmetic Qt issue
    # that doesn't affect functionality
    if "QFont::setPointSize: Point size <= 0" in message:
        return  # Silently ignore this warning

    # For all other messages, print them normally
    if mode == QtMsgType.QtDebugMsg:
        print(f"Qt Debug: {message}")
    elif mode == QtMsgType.QtInfoMsg:
        print(f"Qt Info: {message}")
    elif mode == QtMsgType.QtWarningMsg:
        print(f"Qt Warning: {message}")
    elif mode == QtMsgType.QtCriticalMsg:
        print(f"Qt Critical: {message}", file=sys.stderr)
    elif mode == QtMsgType.QtFatalMsg:
        print(f"Qt Fatal: {message}", file=sys.stderr)


_CRASH_LOG = None


def _record_crashes() -> None:
    """On a hard crash, write the Python stack to ~/.creativeos/crash.log
    (macOS's own report shows only Qt's side), so the cause can be found."""
    global _CRASH_LOG
    try:
        import faulthandler
        import time
        folder = Path.home() / ".creativeos"
        folder.mkdir(parents=True, exist_ok=True)
        _CRASH_LOG = open(folder / "crash.log", "a", encoding="utf-8")
        _CRASH_LOG.write(f"\n--- started {time.strftime('%Y-%m-%d %H:%M:%S')} ---\n")
        _CRASH_LOG.flush()
        faulthandler.enable(file=_CRASH_LOG, all_threads=True)
    except Exception as e:
        print(f"[crash log] not set up: {e}")


def _fingerprint_ratings_later() -> None:
    """Voice fingerprints for ratings saved before V.1: on a background
    thread, half a minute after start-up, so opening the app is not slowed."""
    try:
        from PyQt6.QtCore import QTimer
        from src.data import voice_fingerprint_store as vfs
        QTimer.singleShot(30000, vfs.start_background_backfill)
    except Exception as e:
        print(f"[voice fingerprint] not started: {e}")


def _group_voices_later() -> None:
    """Voice groups (V.2): checked on a background thread after the
    fingerprints above, so opening the app is not slowed."""
    try:
        from PyQt6.QtCore import QTimer
        from src.data import voice_groups_store as vgs
        QTimer.singleShot(35000, vgs.start_background_check)
    except Exception as e:
        print(f"[voice groups] not started: {e}")


def main():
    """Initialize and run CreativeOS — the launcher shell that hosts the
    Writing Tool today and additional creative/business tools in future.

    Pass ``--writer`` to skip the launcher and open the Writing Tool
    directly (useful for shortcuts, file associations, and tests).
    """
    _record_crashes()

    # Install custom message handler to suppress known Qt warnings
    qInstallMessageHandler(qt_message_handler)

    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )

    from src.ui import icons as ui_icons
    ui_icons.prepare()          # N.12: emoji take the icon font (both themes)
    from src.utils import fair_turns
    fair_turns.begin()          # SP.10: work in the background gives the window its turn sooner
    app = QApplication(sys.argv)
    app.setApplicationName("CreativeOS")
    app.setOrganizationName("CreativeOS")

    icon_path = Path(__file__).parent / "assets" / "icon.ico"
    if icon_path.exists():
        app.setWindowIcon(QIcon(str(icon_path)))

    default_font = QFont(SYSTEM_FONT, 10)
    if default_font.pointSize() <= 0:
        default_font.setPointSize(10)
    app.setFont(default_font)

    ui_icons.load()

    # N.4: in Nocturne the first window (the launcher) is dark too; Light
    # starts exactly as before (its style sheet arrives with the Writing Tool).
    from src.ui import theme as ui_theme
    if ui_theme.is_nocturne():
        from src.ui import fonts as ui_fonts
        from src.ui.styles import get_modern_style
        ui_fonts.apply(app)
        app.setStyleSheet(get_modern_style())
        ui_theme.apply_palette(app)

    # Startup modules live for the whole session; keeping them out of every
    # collection shortens the GC pauses during typing and chapter switches.
    gc.collect()
    gc.freeze()
    _fingerprint_ratings_later()
    _group_voices_later()

    # Direct-launch the Writing Tool with --writer (legacy entry point)
    from src.ui.window_start import show_windowed   # on a Mac: windowed, the screen's size (2 Dec)
    if "--writer" in sys.argv:
        main_window = MainWindow()
        show_windowed(main_window)
        sys.exit(app.exec())
        return

    # Default: show the CreativeOS launcher shell
    from src.ui.creative_os_launcher import CreativeOSLauncher
    launcher = CreativeOSLauncher()

    # Keep references to opened tool windows so they aren't GC'd
    open_tools: dict[str, object] = {}

    def open_tool(tool_id: str):
        from src.ui import leaving
        if tool_id in open_tools and leaving.still_there(open_tools[tool_id]):
            return
        if tool_id == "writing":
            window = MainWindow()
            show_windowed(window, launcher)
            open_tools[tool_id] = window
        elif tool_id == "training":
            # Dataset Curation (decision 38) keeps the tool id "training",
            # so a saved launcher layout still opens it.
            from src.ui.dataset_curation_window import DatasetCurationWindow
            window = DatasetCurationWindow()
            show_windowed(window, launcher)
            open_tools[tool_id] = window
        elif tool_id == "model_hub":
            # Local Models Hub — single OS-level surface for browsing,
            # loading, testing, and deleting every registered model.
            # Shares the process-wide LRU cache with the Writing Tool
            # agent suite.
            from src.ui.model_hub_window import ModelHubWindow
            window = ModelHubWindow()
            show_windowed(window, launcher)
            open_tools[tool_id] = window
        else:
            # Future tools land here. The launcher already blocks selection
            # of unavailable tools, so we shouldn't reach this in practice.
            print(f"[CreativeOS] No launcher registered for '{tool_id}'")

    launcher.tool_selected.connect(open_tool)
    launcher.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()