"""Voice profiles written by the Voice profiling model (piece V.6).

For each voice group (V.2) and for the writer's own voice as a whole, the
model writes a short description in words, four lines: diction, rhythm,
imagery, and what to avoid. It reads a few of the group's rated passages
(as V.3 does) and the group's V.1 measures (averages over its passages).

**Stored** in ``voice_profiles.json`` beside the groups file
(``~/.creativeos``; :func:`profiles_path`), not inside it, so undoing a
group change in V.5 never takes an edited description with it. Each entry:
``text``, ``model``, ``made_at``, ``signature`` (the group's sources and
example passages when it was written), ``edited`` / ``edited_at`` when the
writer changed it, ``stale`` when an edited one's samples have changed
since. A missing or damaged file means no profiles (never an error); an
older app never reads it.

**When one is written.** Only when asked (V.5: Voice groups ▾ ▸ Write the
voice profiles) or, with a Voice profiling model set in Settings, in the
background after the groups are named, for a group with none yet or whose
samples (its sources or example passages) have changed. With no Voice
profiling model set nothing is written unless the writer asks, so empty
settings change nothing.

**Never overwritten without asking.** A description the writer edited is
kept as it is: when its group's samples change it is marked ``stale``
and V.5 says so; it is rewritten only when the writer asks and says yes.

**Used** by rewrites in a voice (``rewrite_quality.examples_prompt``): the
passage's group's description (else the writer's own) goes beside V.4's
rated examples, clipped short (:func:`short_for`).
"""

from __future__ import annotations

import json
import os
import re
import threading
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence

YOU = "__you__"                  # the writer's own voice, across every group
FORMAT_VERSION = 1
MAX_PER_RUN = 8
SHORT_CHARS = 360                # the part a rewrite prompt carries
LINE_CHARS = 220
EARLIER_KEPT = 3                 # replaced descriptions kept in the entry
FIELDS = (("DICTION", "Diction"), ("RHYTHM", "Rhythm"), ("IMAGERY", "Imagery"),
          ("AVOID", "Avoid"))

_lock = threading.RLock()


# ── The file ─────────────────────────────────────────────────────────

def profiles_path() -> Path:
    from src.data import voice_groups_store as vgs
    return vgs.groups_path().with_name("voice_profiles.json")


def load() -> Dict[str, Dict[str, Any]]:
    """``{group id or YOU: entry}``; {} when missing or damaged."""
    try:
        data = json.loads(profiles_path().read_text(encoding="utf-8"))
    except Exception:
        return {}
    got = data.get("profiles") if isinstance(data, dict) else None
    if not isinstance(got, dict):
        return {}
    return {k: v for k, v in got.items()
            if isinstance(k, str) and isinstance(v, dict) and isinstance(v.get("text"), str)
            and v["text"].strip()}


def _save(profiles: Dict[str, Dict[str, Any]]) -> bool:
    path = profiles_path()
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_name(path.name + ".tmp")
        tmp.write_text(json.dumps({"format_version": FORMAT_VERSION, "profiles": profiles},
                                  indent=1, sort_keys=True, ensure_ascii=False),
                       encoding="utf-8")
        os.replace(tmp, path)
        return True
    except Exception as e:
        print(f"[voice profiles] not saved: {e}")
        return False


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def get(key: str) -> Optional[Dict[str, Any]]:
    return load().get(key)


def put_back(key: str, entry: Optional[Dict[str, Any]]) -> bool:
    """Undo (V.5): the entry as it was (None: there was none)."""
    with _lock:
        profiles = load()
        if entry is None:
            profiles.pop(key, None)
        else:
            profiles[key] = dict(entry)
        return _save(profiles)


def set_text(key: str, text: str) -> bool:
    """The writer's own words for a profile (kept from then on)."""
    text = (text or "").strip()
    with _lock:
        profiles = load()
        old = profiles.get(key) or {}
        if not text:
            if key not in profiles:
                return True
            profiles.pop(key)                 # emptied by the writer: no profile
            return _save(profiles)
        if old.get("text", "").strip() == text:
            return True
        entry = dict(old, text=text, edited=True, edited_at=_now(), stale=False)
        if old.get("text"):
            entry["earlier"] = ((old.get("earlier") or []) + [old["text"]])[-EARLIER_KEPT:]
        entry.setdefault("model", "")
        entry.setdefault("made_at", "")
        if "signature" not in entry:
            entry["signature"] = _current_signature(key)
        profiles[key] = entry
        return _save(profiles)


def _current_signature(key: str) -> str:
    try:
        from src.data import voice_groups_store as vgs
        return signature(vgs.load_state(), key)
    except Exception:
        return ""


# ── What a profile depends on ────────────────────────────────────────

def signature(state: Dict[str, Any], key: str) -> str:
    """The group's sources and example passages (the writer's voice: every
    group's). A profile is redone when this changes."""
    groups = state.get("groups") or {}
    if key == YOU:
        return "||".join(f"{gid}:{signature(state, gid)}" for gid in sorted(groups))
    g = groups.get(key) or {}
    seeds = g.get("seed_passages") or []
    return "|".join(sorted(g.get("sources") or [])) + f"#{len(seeds)}"


def numbers(srcs, state: Dict[str, Any], key: str, compact: bool = False) -> str:
    """The group's V.1 measures, averaged over its passages, in words."""
    import numpy as np
    from src.ai import voice_fingerprint as vf
    groups = state.get("groups") or {}
    gids = sorted(groups) if key == YOU else [key]
    mats = [srcs[k].matrix() for gid in gids for k in (groups.get(gid) or {}).get("sources") or []
            if k in srcs and srcs[k].passages]
    mats = [m for m in mats if getattr(m, "size", 0)]
    if not mats:
        return ""
    mean = np.vstack(mats).mean(axis=0)
    keep = (("sentence_len_mean", "sentence_len_spread", "short_sentences_pct",
             "long_sentences_pct", "word_len_mean", "first_person_pct", "past_tense_pct",
             "dialogue_pct") if compact else vf.MEASURES)
    parts = []
    for name in keep:
        if name not in vf.MEASURES:
            continue
        v = float(mean[vf.MEASURES.index(name)])
        label = vf.LABELS.get(name, name)
        if name.endswith("_pct"):
            shown = f"{v:.0f}%"
        elif name.endswith("per_100_words"):
            shown = f"{v:.1f} per 100 words"
        elif name.endswith("per_100_sentences"):
            shown = f"{v:.1f} per 100 sentences"
        elif name == "word_len_mean":
            shown = f"{v:.1f} letters"
        elif name.startswith("sentence_len"):
            shown = f"{v:.1f} words"
        else:
            shown = f"{v:.1f}"
        parts.append(f"{label} {shown}")
    return "; ".join(parts)


# ── The prompt and the reply ─────────────────────────────────────────

def prompt(samples: Sequence[str], measures: str = "", words: str = "",
           compact: bool = False, whole: bool = False) -> str:
    from src.ai.voice_naming import _clip
    n, size = (3, 350) if compact else (5, 600)
    parts = ["Passages by one writer" + (", from all their voices:" if whole else
                                         ", written in one voice:")]
    for i, s in enumerate(list(samples)[:n], 1):
        parts.append(f"{i}. {_clip(s, size)}")
    if measures:
        parts.append(f"Measured over their rated passages: {measures}.")
    if words:
        parts.append(f"In plain words: {words}.")
    parts.append("Describe this voice for someone who will rewrite passages in it: how it is "
                 "written, never what happens. One short line each:\n"
                 "DICTION: word choice and register\n"
                 "RHYTHM: sentence length and movement\n"
                 "IMAGERY: figures, senses, what the prose notices\n"
                 "AVOID: what would break this voice\n"
                 "Answer with exactly those four lines.")
    return "\n\n".join(parts)


def parse(reply: Any) -> Optional[str]:
    """The four lines as stored ("Diction: …" one per line), or None when
    fewer than two are readable."""
    from src.ai.voice_naming import _clean_line, _strip
    text = _strip(reply)
    if not text or text.startswith("Error generating text:"):
        return None
    out = []
    for tag, label in FIELDS:
        m = re.search(rf"^\W*{tag}\W*\s*[:：\-–—]\s*(.+)$", text, re.I | re.M)
        if not m:
            continue
        body = _clean_line(m.group(1))
        if not body or not re.search(r"[A-Za-z]", body):
            continue
        if len(body) > LINE_CHARS:
            body = body[:LINE_CHARS - 1].rstrip() + "…"
        body = body[:1].upper() + body[1:]
        if not body.endswith((".", "!", "?", "…")):
            body += "."
        out.append(f"{label}: {body}")
    return "\n".join(out) if len(out) >= 2 else None


def short_for(key: Optional[str]) -> str:
    """The description a rewrite prompt carries for this group (else the
    writer's own), on one line and short; "" when there is none."""
    try:
        profiles = load()
    except Exception:
        return ""
    entry = (profiles.get(key) if key else None) or profiles.get(YOU)
    if not entry:
        return ""
    text = " ".join(" ".join(entry.get("text", "").split("\n")).split())
    if len(text) > SHORT_CHARS:
        text = text[:SHORT_CHARS - 1].rstrip() + "…"
    return text


# ── The samples ──────────────────────────────────────────────────────

def _samples(db, state, srcs, key: str, compact: bool) -> List[str]:
    from src.ai import voice_naming as vn
    groups = state.get("groups") or {}
    if key != YOU:
        return vn.samples_for(db, state, key, srcs, 3 if compact else 5)
    out: List[str] = []
    per = 1 if compact or len(groups) > 3 else 2
    for gid in sorted(groups, key=lambda g: -int((groups[g] or {}).get("ratings") or 0)):
        out.extend(vn.samples_for(db, state, gid, srcs, per))
    return out[:3 if compact else 5]


# ── Writing them ─────────────────────────────────────────────────────

def model(asked: bool = False):
    """The Voice profiling model; without one set, today's writing model
    (only when the writer asked: nothing is written in the background
    without a Voice profiling model)."""
    from src.ai import voice_llm, voice_naming
    if voice_llm.configured():
        return voice_llm.for_background(
            (lambda: _writing_model(asked)), allow_load=asked)
    if not asked:
        return None
    return _writing_model(asked)


def _writing_model(asked: bool):
    from src.ai import voice_naming
    got = voice_naming._writing_model_if_ready()
    if got is None and asked:
        try:
            from src.ai import word_suggest
            got = word_suggest.get_llm()
        except Exception:
            got = None
    return got


def make_profiles(db=None, llm=None, *, asked: bool = False,
                  only: Optional[Sequence[str]] = None, overwrite_edited: bool = False,
                  wait: Optional[float] = None) -> Dict[str, Any]:
    """Write the profiles that are due (or, ``asked``, those in ``only`` /
    all). Returns ``{made, stale, failed, busy, model}``. Never raises;
    the ratings database is only read."""
    from src.ai import voice_naming as vn
    from src.data import voice_groups_store as vgs
    done: Dict[str, Any] = {"made": [], "stale": [], "failed": [], "busy": False,
                            "model": True}
    try:
        db = vgs._db(db)
        state = vgs.load_state()
        groups = state.get("groups") or {}
        if not groups:
            return done
        keys = [g for g in sorted(groups, key=lambda g: -int((groups[g] or {}).get("ratings") or 0))]
        keys.append(YOU)
        if only is not None:
            keys = [k for k in keys if k in set(only)]
        profiles = load()
        due = []
        for key in keys:
            sig = signature(state, key)
            entry = profiles.get(key)
            if entry and entry.get("edited") and not overwrite_edited:
                if entry.get("signature") != sig and not entry.get("stale"):
                    done["stale"].append(key)
                continue
            if entry and entry.get("signature") == sig and not asked:
                continue
            due.append((key, sig))
        if done["stale"]:
            def mark(p):
                for k in done["stale"]:
                    if k in p:
                        p[k] = dict(p[k], stale=True)
                return p
            _commit(mark)
        if not due:
            return done
        llm = llm if llm is not None else model(asked)
        if llm is None:
            done["model"] = False
            return done
        compact = vn._is_local(llm)
        srcs = vn._sources(db, state)
        for key, sig in due[:MAX_PER_RUN + 1]:
            texts = _samples(db, state, srcs, key, compact)
            if not texts:
                continue
            g = groups.get(key) or {}
            ask_text = prompt(texts, numbers(srcs, state, key, compact),
                              "" if key == YOU else (g.get("description") or ""),
                              compact, whole=key == YOU)
            try:
                reply = vn.ask(llm, ask_text, max_tokens=200 if compact else 260,
                               wait=vn.BUSY_WAIT if wait is None else wait)
            except vn.Busy:
                done["busy"] = True
                return done
            except Exception as e:
                print(f"[voice profiles] {key}: no reply ({e})")
                done["failed"].append(key)
                continue
            text = parse(reply)
            if not text:
                done["failed"].append(key)
                continue
            entry = {"text": text, "model": _model_name(llm), "made_at": _now(),
                     "signature": sig, "edited": False}

            def put(p, key=key, entry=entry):
                old = p.get(key) or {}
                if old.get("edited") and not overwrite_edited:
                    return None                # the writer edited it meanwhile
                if old.get("text"):            # nothing lost: the last few are kept
                    entry = dict(entry, earlier=((old.get("earlier") or [])
                                                 + [old["text"]])[-EARLIER_KEPT:])
                p[key] = entry
                return p
            if _commit(put):
                done["made"].append(key)
            else:
                done["failed"].append(key)
    except Exception as e:
        print(f"[voice profiles] stopped: {e}")
    return done


def _model_name(llm) -> str:
    from src.ai.task_server import TaskServerClient
    if isinstance(llm, TaskServerClient) and llm.last_used == "fallback":
        fb = llm.fallback_llm()
        return getattr(fb, "model", "") or "the default model"
    from src.ai import voice_llm
    return voice_llm.model_name(llm)


def _commit(change: Callable[[Dict[str, Any]], Optional[Dict[str, Any]]]) -> bool:
    with _lock:
        got = change(load())
        if got is None:
            return False
        return _save(got)


# ── In the background ────────────────────────────────────────────────

_job: Dict[str, Any] = {"thread": None}


def start(db=None, on_done: Optional[Callable[[Dict[str, Any]], None]] = None, *,
          only: Optional[Sequence[str]] = None, overwrite_edited: bool = False,
          llm=None) -> Optional[threading.Thread]:
    """The writer asked: write profiles on a daemon thread (one run at a
    time). ``on_done(result)`` is called from that thread."""
    t = _job.get("thread")
    if t is not None and t.is_alive():
        return t

    def run():
        from src.data import voice_groups_store as vgs
        nonlocal db
        got: Dict[str, Any] = {}
        try:
            db = vgs._db(db)
            got = make_profiles(db, llm, asked=True, only=only,
                                overwrite_edited=overwrite_edited)
        except Exception as e:
            print(f"[voice profiles] stopped: {e}")
        finally:
            try:
                c = getattr(getattr(db, "_local", None), "conn", None)
                if c is not None:
                    c.close()
                    db._local.conn = None
            except Exception:
                pass
        if on_done is not None:
            try:
                on_done(got)
            except Exception as e:
                print(f"[voice profiles] {e}")

    t = threading.Thread(target=run, name="voice-profiles", daemon=True)
    _job["thread"] = t
    _job["at"] = time.monotonic()
    t.start()
    return t
