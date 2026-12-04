"""Before anything goes online (piece L.6, rule L6).

Text from a project goes to an online model only when the writer chose
that model for that task, and never for a project kept on the writer's own
machines. This module is the one place that says what counts as online,
whether the open project is kept at home, and what is used instead.

* **Where a model runs** (:func:`where`, :func:`spec_where`): ``"device"``
  (a model on this computer), ``"home"`` (a server whose address is this
  computer or a private network address: 10.x, 172.16 to 31.x, 192.168.x,
  169.254.x, an IPv6 private or link address, ``localhost``, a ``.local``
  name or a bare host name) or ``"online"`` (Claude, ChatGPT, Gemini,
  Hugging Face's own servers, and a server at any other address). A stand-in
  with no provider at all (a test's fake) is ``""``: not online.
* **Keep this project on my own machines** (:func:`kept`, :func:`set_kept`):
  a tick stored in the project's own side file ``<project>.private.json``
  (``{"own_machines": true}``), written only when ticked and removed when
  unticked (other keys, from a newer app, are kept). A project without the
  file behaves as before, byte for byte. An unreadable file counts as kept
  (the safe side) and is left as it is.
* **What is used instead** (:func:`home_model`): General chat / lookup's
  model when it is on this computer or the home network, else AI Settings'
  local model when local models are on; else nothing, and the feature gives
  its plain result (rule 1).
* **A server's stand-in is never an online model** (the writer's answer to
  section 3 (d), 29 Nov), ticked or not: ``task_server`` asks
  :func:`stand_in` for it.
* **The last guard** (:func:`before_sending`): every ``LLMClient`` and every
  task server asks it before a request leaves, so a client built before the
  tick (or by a place that builds its own) still sends nothing online for a
  kept project.

The writer is told once each time something would have gone online and did
not (``task_server``'s status-bar notifier). No Qt here.
"""

from __future__ import annotations

import ipaddress
import json
import socket
import threading
from pathlib import Path
from typing import Any, Dict, Optional, Tuple
from urllib.parse import urlsplit

SIDE = "private"                       # <project>.private.json
KEY = "own_machines"
TICK = "Keep this project on my own machines"
TIP = ("Never send this project's words to an online model (Claude, ChatGPT, Gemini, or a "
       "server outside your home network), whatever a task is set to. A model on this "
       "computer or a server on your home network is used instead; with none, each feature "
       "gives what it can without a model.")

DEVICE, HOME, ONLINE = "device", "home", "online"
_ON_DEVICE = {"mlx_local", "huggingface_local"}
_ONLINE = {"claude", "chatgpt", "gemini", "huggingface"}
_NAMES = {"claude": "Claude", "chatgpt": "ChatGPT", "openai": "ChatGPT", "gemini": "Gemini",
          "huggingface": "Hugging Face"}
_PRIVATE_V4 = tuple(ipaddress.ip_network(n) for n in
                    ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "169.254.0.0/16",
                     "127.0.0.0/8"))


# ── What counts as my own machines ───────────────────────────────────

def _this_computer() -> set:
    names = {"localhost"}
    try:
        names.add(socket.gethostname().lower().rstrip("."))
    except Exception:
        pass
    return names


def is_home_address(url: str) -> bool:
    """True for this computer or a private network address (see the notes);
    False for any other address, and for no address."""
    url = (url or "").strip()
    if not url:
        return False
    try:
        host = urlsplit(url if "://" in url else f"http://{url}").hostname or ""
    except Exception:
        return False
    host = host.lower().rstrip(".")
    if not host:
        return False
    if host in _this_computer() or host.endswith((".local", ".localhost")):
        return True
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        return "." not in host                  # a bare host name: the home network
    if ip.version == 4:
        return any(ip in net for net in _PRIVATE_V4)
    return bool(ip.is_loopback or ip.is_link_local or ip in ipaddress.ip_network("fc00::/7"))


def _provider(llm: Any) -> str:
    p = getattr(llm, "provider", None)
    value = getattr(p, "value", p)
    return value.lower() if isinstance(value, str) else ""


def where(llm: Any) -> str:
    """"device", "home", "online", or "" (no model, or a stand-in with no
    provider: never counted as online)."""
    if llm is None:
        return ""
    p = _provider(llm)
    if p in _ON_DEVICE:
        return DEVICE
    if p == "server":
        return HOME if is_home_address(getattr(llm, "server_url", "") or "") else ONLINE
    if p in _ONLINE:
        return ONLINE
    return ""


def is_online(llm: Any) -> bool:
    return where(llm) == ONLINE


def _host(url: str) -> str:
    try:
        return urlsplit(url if "://" in url else f"http://{url}").hostname or url
    except Exception:
        return url


def name_of(llm: Any) -> str:
    """"Claude", "Gemini", "the server at 203.0.113.9", or the model's short
    name for a model on this computer or the home network."""
    p = _provider(llm)
    if p in _NAMES:
        return _NAMES[p]
    if p == "server" and is_online(llm):
        return f"the server at {_host(getattr(llm, 'server_url', '') or '')}"
    try:
        from src.ai import task_model
        return task_model.short(llm)
    except Exception:
        return getattr(llm, "model", "") or "the model"


def _app_server_url() -> str:
    try:
        from src.ai import model_server
        return model_server.settings().get("url", "") or ""
    except Exception:
        return ""


def spec_where(spec: Any) -> Tuple[str, str]:
    """(where, name) for a task's model setting, without building it: ("",
    "") for no model."""
    try:
        if isinstance(spec, str):
            from src.config.creativeos_config import parse_task_model_spec
            spec = parse_task_model_spec(spec)
        spec = spec or {}
        kind = spec.get("kind", "")
    except Exception:
        return "", ""
    if kind in ("trained", "hf", "mlx", "local"):
        return DEVICE, spec.get("name") or spec.get("model_id") or ""
    if kind == "cloud":
        provider = (spec.get("provider") or "").lower()
        if provider == "server":                  # the app-wide server (AI Settings)
            url = _app_server_url()
            return (HOME, _host(url)) if is_home_address(url) else \
                (ONLINE, f"the server at {_host(url)}")
        return ONLINE, _NAMES.get(provider, provider or "an online model")
    if kind == "server":
        url = spec.get("url") or ""
        if is_home_address(url):
            return HOME, spec.get("model") or _host(url)
        return ONLINE, f"the server at {_host(url)}"
    return "", ""


def default_where() -> Tuple[str, str]:
    """(where, name) of the default model, as ``task_llm.build_default_llm``
    picks it, without building it."""
    try:
        from src.config.ai_config import get_ai_config
        cfg = get_ai_config()
        if cfg.is_ai_disabled():
            return "", ""
        s = cfg.get_settings()
    except Exception:
        return "", ""
    local = s.get("local_model_id", "")
    if s.get("prefer_local_model") and s.get("enable_local_models") and local:
        return DEVICE, local
    return spec_where(f"cloud:{s.get('default_llm', 'claude') or 'claude'}")


# ── Keep this project on my own machines ─────────────────────────────

def side_path(project: Any) -> Path:
    from src.data import state_files
    return state_files.own_path(project, SIDE, SIDE)


def _read(path: Path) -> Optional[Dict[str, Any]]:
    """The side file's contents; {} when missing; None when unreadable."""
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else None
    except Exception:
        return None


def load(project: Any) -> Dict[str, Any]:
    """The side file as stored ({} when missing or unreadable; read only)."""
    return _read(side_path(project)) or {}


_tls = threading.local()


class for_project:
    """``with own_machines.for_project(project): …`` makes ``kept()`` read
    *this* project's tick on this thread (8.1b: a background job carries its
    own project's tick, not the one open at the moment it sends)."""

    def __init__(self, project: Any):
        self.project = project

    def __enter__(self):
        self._was = getattr(_tls, "project", None)
        _tls.project = self.project
        return self

    def __exit__(self, *exc):
        _tls.project = self._was
        return False


def kept(project: Any = None) -> bool:
    """The project (by default the one open in the main window, or the job's
    own inside :class:`for_project`) is kept on the writer's own machines.
    No project, or no side file: False."""
    if project is None:
        project = getattr(_tls, "project", None)
    if project is None:
        try:
            from src.models import project_kind
            project = project_kind.current()
        except Exception:
            project = None
    if project is None:
        return False
    try:
        path = side_path(project)
    except Exception:
        return False
    data = _read(path)
    if data is None:
        print(f"[own machines] {path.name} could not be read: kept on your machines")
        return True
    return data.get(KEY) is True


def set_kept(project: Any, on: bool) -> bool:
    """Tick or untick. Ticked writes ``{"own_machines": true}`` into the side
    file (keeping any other key); unticked takes the key out and removes the
    file when nothing else is in it. Models kept between uses are dropped, so
    the next request follows the tick. False if it could not be saved."""
    if project is None:
        return False
    from src.data import safe_store
    path = side_path(project)
    data = _read(path)
    if data is None:
        if not on:
            print(f"[own machines] {path.name} could not be read: left as it is")
            return False
        data = {}                                  # safe_store sets the old one aside
    ok = True
    if on:
        data[KEY] = True
        ok = safe_store.save(path, data, indent=1)
    else:
        data.pop(KEY, None)
        try:
            if data:
                ok = safe_store.save(path, data, indent=1)
            elif path.exists():
                path.unlink()
        except OSError as e:
            print(f"[own machines] not changed: {e}")
            ok = False
    _forget_models()
    return bool(ok)


def _forget_models() -> None:
    try:
        from src.ai import task_model
        task_model.forget()
    except Exception as e:
        print(f"[own machines] {e}")


_LAST: list = [None]


def opened(project: Any) -> None:
    """A project opened: models kept between uses were built for the last
    project's tick, so they are dropped when the tick differs."""
    now = kept(project)
    if _LAST[0] is not None and _LAST[0] != now:
        _forget_models()
    _LAST[0] = now


# ── What is used instead ─────────────────────────────────────────────

def _local_settings() -> Tuple[str, Dict[str, Any]]:
    try:
        from src.config.ai_config import get_ai_config
        cfg = get_ai_config()
        if cfg.is_ai_disabled():
            return "", {}
        s = cfg.get_settings()
    except Exception:
        return "", {}
    local = s.get("local_model_id", "") or ""
    return (local if s.get("enable_local_models") and local else ""), s


def _general_spec() -> str:
    try:
        from src.config.creativeos_config import get_creativeos_config
        spec = (get_creativeos_config().get("model_for_general", "") or "").strip()
    except Exception:
        return ""
    return spec if spec and spec_where(spec)[0] in (DEVICE, HOME) else ""


def home_name() -> Tuple[str, str]:
    """(name, spec) of the model :func:`home_model` would build, without
    building it; ("", "") for none."""
    spec = _general_spec()
    if spec:
        try:
            from src.ai import character_tests
            return character_tests._spec_name(spec) or spec, spec
        except Exception:
            return spec, spec
    local, _s = _local_settings()
    return (local, f"local:{local}") if local else ("", "")


def _local_model() -> Any:
    local, _s = _local_settings()
    if not local:
        return None
    from src.ai import task_llm
    return task_llm._build_local_llm(local)


def same_server(a: Any, b: Any) -> bool:
    """A.4: two clients for the same model on the same server."""
    if a is None or b is None:
        return False
    url_a = (getattr(a, "server_url", "") or "")
    url_b = (getattr(b, "server_url", "") or "")
    return bool(url_a) and isinstance(url_a, str) and isinstance(url_b, str) and \
        url_a.rstrip("/") == url_b.rstrip("/") and \
        (getattr(a, "model", "") or "") == (getattr(b, "model", "") or "")


def home_model(exclude: Any = None) -> Any:
    """A model on this computer or the home network, or None: General chat /
    lookup's when it is one, else AI Settings' local model when local models
    are on. ``exclude``: a server that has just failed is never the answer
    (A.4: it would stand in for itself)."""
    spec = _general_spec()
    if spec:
        try:
            from src.ai import task_llm
            llm = task_llm.build_llm_from_spec(spec, fallback=_local_model, task="general")
            if llm is not None and not is_online(llm) and not same_server(llm, exclude):
                return llm
        except Exception as e:
            print(f"[own machines] General's model not built: {e}")
    try:
        llm = _local_model()
    except Exception as e:
        print(f"[own machines] the local model not built: {e}")
        return None
    return None if is_online(llm) else llm


def _say(message: str) -> None:
    """Once per sentence a session, in the status bar (``task_server``'s
    notifier, installed by the main window), and on the console."""
    try:
        from src.ai import task_server
        task_server._notice(f"own-machines:{message}", message)
    except Exception:
        print(f"[own machines] {message}")


def kept_words(online: str, home: str = "") -> str:
    """"Claude is set for this task; this project stays on your machines, so
    Gemma 4 is used." (or, with nothing at home, that nothing is sent)."""
    if home:
        return f"{online} is set for this task; this project stays on your machines, so " \
               f"{home} is used."
    return (f"{online} is set for this task; this project stays on your machines, and no "
            "model on this computer or your home network is set up, so nothing is sent "
            "and you get what the app shows without a model.")


class _Kind:
    def __init__(self, value: str):
        self.value = value


class HomeModel:
    """The model at home, standing for an online one in a kept project. It
    is built on the first request, not when a window asks for a model (a
    model on this computer takes a while to load). Until then it is read
    from the settings: its name, and (on this computer) the compact prompts
    and the on-device lock that model gets (L.3, M.1)."""

    def __init__(self, name: str, spec: str, instead_of: str):
        self.model, self.spec, self.instead_of = name, spec, instead_of
        try:
            from src.config.creativeos_config import parse_task_model_spec
            parsed = parse_task_model_spec(spec)
        except Exception:
            parsed = {}
        if parsed.get("kind") == "server":
            value = "server"
            self.server_url = parsed.get("url") or ""
            self.model = parsed.get("model") or name
        else:
            value = "mlx_local" if "mlx" in (spec or "").lower() else "huggingface_local"
        # Where it runs, as ``provider.value`` reads (L.3's size, M.1's lock,
        # and the places that print a client's provider).
        self.provider = _Kind(value)
        self._llm: Any = None
        self._built = False

    def llm(self) -> Any:
        if not self._built:
            self._built = True
            self._llm = home_model()
        return self._llm

    def generate_text(self, prompt: str, system_prompt: Optional[str] = None, **kw) -> str:
        llm = self.llm()
        if llm is None:
            _say(kept_words(self.instead_of))
            return (f"Error generating text: This project stays on your machines, so nothing "
                    f"was sent to {self.instead_of} (online), and the model on this computer "
                    "could not be loaded.")
        _say(kept_words(self.instead_of, name_of(llm)))
        return llm.generate_text(prompt, system_prompt, **kw)


def instead(online: str) -> Any:
    """For a kept project: the model to use in place of the online one
    (``online``: its name), built on first use; None, said once, when there
    is none."""
    name, spec = home_name()
    if not name:
        _say(kept_words(online))
        return None
    return HomeModel(name, spec, online)


def stand_in(fallback: Any, lead: str = "", exclude: Any = None) -> Tuple[Any, str]:
    """A server's stand-in, never online (section 3 (d)) and never the
    server that failed (``exclude``, A.4): (the model to use, the online
    model's name when one was passed over, else "")."""
    if fallback is not None and not is_online(fallback) and not same_server(fallback, exclude):
        return fallback, ""
    if fallback is None:
        return None, ""
    return home_model(exclude), (name_of(fallback) if is_online(fallback) else "")


def before_sending(llm: Any) -> Any:
    """The last guard, asked by every client before a request leaves: None to
    send as usual; else a model on the writer's machines to ask instead, or
    the plain "Error generating text: …" to return. Only an online model for
    a kept project is stopped."""
    if not is_online(llm) or not kept():
        return None
    home = getattr(llm, "_own_machines_home", None)
    if home is None:
        home = home_model()
        try:
            llm._own_machines_home = home
        except Exception:
            pass
    online = name_of(llm)
    if home is not None:
        _say(kept_words(online, name_of(home)))
        return home
    _say(kept_words(online))
    return (f"Error generating text: This project stays on your machines, so nothing was "
            f"sent to {online} (online), and no model on this computer or your home network "
            "is set up.")


# ── The Tests tab's Model line, and what a choice would send ─────────

def keep_choice(choice: Any) -> Any:
    """A Tests-tab choice (``character_tests.Choice``) as it will run for the
    open project: an online one for a kept project becomes the model at
    home (``source`` "home", ``instead_of`` the online name), or None (the
    plain tier) when there is none. Anything else unchanged."""
    if choice is None or not kept():
        return choice
    spec = getattr(choice, "spec", "") or ""
    w, online = spec_where(spec) if spec else default_where()
    if w != ONLINE:
        return choice
    name, home_spec = home_name()
    if not name:
        return None
    from src.ai import character_tests as ct
    out = ct.Choice(name, home_spec, "home")
    out.instead_of = online
    return out


def none_note() -> str:
    """The Model line's tooltip addition when a kept project has no model at
    home ("" otherwise)."""
    return ("This project stays on your machines, and no model on this computer or your "
            "home network is set up.") if kept() else ""


def round_words(n: int) -> str:
    """92,000 for 91,734; 4,100 for 4,089; 640 for 640."""
    if n >= 10000:
        n = int(round(n, -3))
    elif n >= 1000:
        n = int(round(n, -2))
    return f"{n:,}"


def book_line(name: str, todo: int, total: int, words: int, requests: int) -> str:
    """The whole-book run's line for an online model: "This sends all 31
    chapters (about 92,000 words) to Claude, in about 190 requests." The
    chapter word follows the project's kind (``project_kind.say``)."""
    which = f"all {total} chapters" if todo >= total else f"{todo} of {total} chapters"
    line = (f"This sends {which} (about {round_words(words)} words) to {name}, in about "
            f"{requests} requests.")
    try:
        from src.models import project_kind
        return project_kind.say(project_kind.current(), line)
    except Exception:
        return line


def book_model(spec_override: str = "") -> Tuple[str, str]:
    """(where, name) of the model a whole-book run will use (Book check &
    long reads, else the Critique's chain, else the default), unbuilt."""
    try:
        from src.ai import model_profile
        spec = model_profile.book_spec(spec_override)
    except Exception:
        spec = None
    return spec_where(spec) if spec else default_where()
