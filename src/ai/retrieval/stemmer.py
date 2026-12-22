"""The search's English word-stemmer, without the library around it (SP.10, 6).

The scoring (``rank``) reduces each word to its stem with NLTK's Snowball
stemmer. Importing it as ``nltk.stem.snowball`` loads the whole of ``nltk``,
which brings ``scipy``, ``sklearn`` and ``pandas``: 700 ms and 168 MB on the
first search of a run, for a stemmer that is four small files of plain Python.

:func:`alone` reads those four files from the installed package by path, under
their own names, and nothing else of it. What they ask for from ``nltk`` is
answered from the four only, by an ``__import__`` of their own: nothing is put
into ``sys.modules``, so whoever really imports ``nltk`` (the thesaurus, the
rephrasing) gets the real one, whole, at any moment and on any thread. Nothing
of the library is copied into this project.

:func:`load` is what the scoring uses: the four files; if anything about that
fails (another version of ``nltk`` with its files elsewhere), the import as it
always was; None when there is no ``nltk`` (``rank`` then strips suffixes). The
stems are the same either way: it is the same code.
"""

from __future__ import annotations

import builtins
import sys
import types
from importlib.machinery import SourceFileLoader
from importlib.util import find_spec
from pathlib import Path
from typing import Any, Callable, Dict, Optional

Stem = Callable[[str], str]

FILES = ("api", "util", "porter", "snowball")         # in the order they need each other
_tried = False
_alone: Optional[Stem] = None


def _checked(stemmer: Any) -> Stem:
    if stemmer.stem("rules") != "rule" or stemmer.stem("ruling") != "rule":
        raise ValueError("not the English stemmer")
    return stemmer.stem


def _read(folder: Path) -> Stem:
    ours: Dict[str, types.ModuleType] = {}

    def module(name: str) -> types.ModuleType:
        made = ours[name] = types.ModuleType(name)
        made.__dict__["__builtins__"] = {**vars(builtins), "__import__": bring}
        above, _, last = name.rpartition(".")
        if above:
            setattr(ours[above], last, made)
        return made

    def bring(name: str, globals: Any = None, locals: Any = None, fromlist: Any = (),
              level: int = 0) -> Any:
        if level or name.split(".")[0] != "nltk":
            return builtins.__import__(name, globals, locals, fromlist, level)
        if name not in ours:
            raise ImportError(f"{name} is not one of the stemmer's files")
        return ours[name] if fromlist else ours["nltk"]

    module("nltk")
    module("nltk.stem")
    module("nltk.corpus").__dict__["stopwords"] = None    # read only when stop words are to be left
    for file in FILES:
        name = f"nltk.stem.{file}"
        path = str(folder / "stem" / f"{file}.py")
        code = SourceFileLoader(name, path).get_code(name)    # its compiled copy, when there is one
        made = module(name)
        made.__file__ = path
        exec(code, made.__dict__)                         # noqa: S102 (the installed package's own)
    return _checked(ours["nltk.stem.snowball"].SnowballStemmer("english"))


def alone() -> Optional[Stem]:
    """The stemmer from its four files, or None when that is not possible."""
    global _tried, _alone
    if not _tried:
        try:
            loaded = sys.modules.get("nltk.stem.snowball")
            if loaded is not None and hasattr(loaded, "SnowballStemmer"):
                _alone = _checked(loaded.SnowballStemmer("english"))   # the whole library is there already
            else:
                spec = find_spec("nltk")                  # finds it; loads nothing
                folders = list(getattr(spec, "submodule_search_locations", None) or [])
                _alone = _read(Path(folders[0])) if folders else None
        except Exception as e:                            # noqa: BLE001
            print(f"[search] the stemmer by itself: {type(e).__name__}: {e}")
            _alone = None
        _tried = True
    return _alone


def load() -> Optional[Stem]:
    found = alone()
    if found is not None:
        return found
    try:
        from nltk.stem.snowball import SnowballStemmer
        return _checked(SnowballStemmer("english"))
    except Exception:                                     # noqa: BLE001
        return None
