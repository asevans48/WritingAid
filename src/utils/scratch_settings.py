"""Keep settings out of the writer's real preferences in tests and scripts.

On macOS a ``QSettings("WritingAid", "…")`` is a plist in the real
``~/Library/Preferences`` whatever HOME says. ``tests/conftest.py`` sent
every QSettings to a scratch folder of INI files, but only in the pytest
process: a test that builds windows in a child process (``python -c …``),
and the screen harness and measuring scripts, still wrote the writer's own
``com.writingaid.WritingAid.plist`` (found 12 Dec: ``project_title/last``
rewritten during every full run).

``apply(folder)`` does the redirect in this process. ``ENV`` names the
folder for child processes: ``src/__init__.py`` calls ``from_env()``, so any
process that imports ``src`` with ``WRITINGAID_SCRATCH_SETTINGS`` set is
redirected too. The app never sets it, so the app is unchanged.
"""

from __future__ import annotations

import os
import tempfile

ENV = "WRITINGAID_SCRATCH_SETTINGS"


def apply(folder: str) -> None:
    """Send every QSettings made in this process to INI files in ``folder``."""
    from PyQt6 import QtCore

    real = QtCore.QSettings
    if getattr(real, "_writingaid_scratch", False):
        return
    os.makedirs(folder, exist_ok=True)
    real.setPath(real.Format.IniFormat, real.Scope.UserScope, folder)
    real.setPath(real.Format.IniFormat, real.Scope.SystemScope, folder)
    real.setDefaultFormat(real.Format.IniFormat)
    Format, Scope = real.Format, real.Scope

    class ScratchSettings(real):
        _writingaid_scratch = True

        def __init__(self, *args, **kwargs):
            if (len(args) >= 1 and isinstance(args[0], str)
                    and not (len(args) >= 2 and isinstance(args[1], Format))):
                # (organization, application=…, parent=…)
                org = args[0]
                app = args[1] if len(args) >= 2 and isinstance(args[1], str) \
                    else kwargs.pop("application", "")
                rest = [a for a in args[2:] if not isinstance(a, str)] if len(args) > 2 else []
                if len(args) == 2 and not isinstance(args[1], str):
                    rest = [args[1]]
                super().__init__(Format.IniFormat, Scope.UserScope, org, app, *rest, **kwargs)
            elif len(args) >= 1 and isinstance(args[0], Scope):
                # (scope, organization, application=…, parent=…)
                super().__init__(Format.IniFormat, *args, **kwargs)
            elif len(args) >= 1 and isinstance(args[0], Format) and args[0] == Format.NativeFormat:
                super().__init__(Format.IniFormat, *args[1:], **kwargs)
            else:
                super().__init__(*args, **kwargs)   # a file name, or the default (INI)

    QtCore.QSettings = ScratchSettings


def from_env() -> None:
    """Redirect when ``WRITINGAID_SCRATCH_SETTINGS`` names a folder.

    Qt is not imported here: a process that never loads Qt (the plain
    checkers, ``test_no_qt_and_any_thread``) must stay free of it. If
    ``PyQt6.QtCore`` is already loaded the redirect is applied now;
    otherwise it is applied the moment something imports it."""
    folder = os.environ.get(ENV, "")
    if not folder:
        return
    import sys
    if "PyQt6.QtCore" in sys.modules:
        apply(folder)
        return
    if any(isinstance(f, _WhenQtLoads) for f in sys.meta_path):
        return
    sys.meta_path.insert(0, _WhenQtLoads(folder))


class _WhenQtLoads:
    """A meta-path finder that applies the redirect right after
    ``PyQt6.QtCore`` is loaded, then takes itself away."""

    def __init__(self, folder: str):
        self.folder = folder

    def find_spec(self, name, path=None, target=None):
        if name != "PyQt6.QtCore":
            return None
        import importlib.machinery
        import sys
        sys.meta_path.remove(self)
        spec = importlib.machinery.PathFinder.find_spec(name, path)
        if spec is None or spec.loader is None:
            return spec
        loader, folder = spec.loader, self.folder

        class _Loader:
            def create_module(self, spec):
                return loader.create_module(spec)

            def exec_module(self, module):
                loader.exec_module(module)
                sys.modules[spec.name] = module
                apply(folder)

        spec.loader = _Loader()
        return spec


def for_script() -> str:
    """For a script that builds windows: a scratch folder, set in the
    environment (so its children follow) and applied here. Returns it."""
    folder = os.environ.get(ENV) or tempfile.mkdtemp(prefix="writingaid-qsettings-")
    os.environ[ENV] = folder
    apply(folder)
    return folder
