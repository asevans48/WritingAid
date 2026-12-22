"""The writer's two ticks for phase T (piece T.1b).

Both are in Settings ▸ Data Collection, under the data-collection ticks,
stored the same way (the CreativeOS settings file), and both are **off
until ticked**:

* **Tune the model's settings from my use** (:data:`TUNING`): the whole
  process. Off: nothing is logged, no policy is asked, no setting is
  explored, nothing is learned and no question is shown; every request is
  byte for byte today's. What was logged before stays on disk, unread.
* **Ask me about replies in the chat** (:data:`QUESTIONS`): the feedback
  question under some chat replies. It counts only while the first is on.

:func:`tuning_on` and :func:`questions_on` are the only readers
(``log.ENABLED`` calls :func:`tuning_on`; T.5's controller will too).
:func:`learned_paths` and :func:`forget` are *Delete what was learned…*:
the log and the files learned from it, beside it in the app's own data
folder, and nothing else.

No Qt.
"""

from __future__ import annotations

from pathlib import Path
from typing import List

TUNING = "enable_sampling_tuning"
QUESTIONS = "enable_reply_questions"

TUNING_TICK = "Tune the model's settings from my use"
TUNING_TIP = ("Keep numbers about each chat reply (how sure the model was, how much it "
              "repeated itself, how long it took, and the settings it was written with) in "
              "this computer's own data folder, so the app can learn which settings suit "
              "your writing. No words of a reply and no names are kept. Projects that keep "
              "their ratings to themselves, or are kept on your own machines, are never "
              "noted. Off: nothing is noted or learned, and every request is exactly as "
              "before.")
QUESTIONS_TICK = "Ask me about replies in the chat"
QUESTIONS_TIP = ("Now and then, under a longer chat reply, one quiet line asks how the reply "
                 "was. At most one a day, never early in a session, and never again for a "
                 "week after Not now. Leaving it unanswered counts for nothing. Needs Tune the "
                 "model's settings from my use.")
FORGET = "Delete what was learned about settings…"
FORGET_TEXT = ("Delete the app's numbers about chat replies, your answers to How was this "
               "reply?, and everything learned from them? The model's settings go back to "
               "how they are written for each task. Nothing in your projects is changed.")

#: Files learned from the log, beside it (T.1's baseline; T.3 and T.5's
#: policy files go here too, under these names).
LEARNED_NAMES = ("sampling_baseline.json", "sampling_policy.json", "sampling_policy.npz",
                 "sampling_policy_previous.json", "sampling_policy_previous.npz",
                 "sampling_state.json")                      # T.5: the controller's records
#: T.5: the model the app learns from your answers, one per run, and the
#: one set aside when it went back to shadow (``controller.live_path``).
LEARNED_PATTERNS = ("sampling_policy_*.npz",)


def _config():
    from src.config.creativeos_config import get_creativeos_config
    return get_creativeos_config()


def tuning_on() -> bool:
    """Whether the writer has ticked *Tune the model's settings from my use*."""
    try:
        return bool(_config().get(TUNING, False))
    except Exception:                                        # noqa: BLE001
        return False


def ticked(key: str) -> bool:
    """The tick as stored, whatever the other says (for the Settings box)."""
    try:
        return bool(_config().get(key, False))
    except Exception:                                        # noqa: BLE001
        return False


def questions_on() -> bool:
    """*Ask me about replies in the chat*, and only while tuning is on."""
    if not tuning_on():
        return False
    try:
        return bool(_config().get(QUESTIONS, False))
    except Exception:                                        # noqa: BLE001
        return False


def changed(updates: dict, tuning: bool, questions: bool) -> None:
    """Into a settings save: written only when the writer changed a tick
    (rule 11: an untouched settings file gains no new key)."""
    try:
        cfg = _config()
        if bool(tuning) != bool(cfg.get(TUNING, False)):
            updates[TUNING] = bool(tuning)
        if bool(questions) != bool(cfg.get(QUESTIONS, False)):
            updates[QUESTIONS] = bool(questions)
    except Exception as e:                                   # noqa: BLE001
        print(f"[sampling switches] {type(e).__name__}")


def learned_paths() -> List[Path]:
    """The log and every file learned from it (only those that exist)."""
    from src.ai import asking
    from src.ai.sampling import log
    p = log.log_path()
    out = [p] + [p.with_name(n) for n in LEARNED_NAMES] + [asking.waiting_path()]   # T.1c
    for pattern in LEARNED_PATTERNS:                         # T.5
        try:
            out += sorted(x for x in p.parent.glob(pattern) if x not in out)
        except OSError:
            pass
    return [x for x in out if x.exists()]


def has_learned() -> bool:
    return bool(learned_paths())


def forget() -> bool:
    """Delete the log and the learned files (asked first by the screen).
    True when none is left."""
    from src.ai.sampling import log
    ok = log.forget()
    try:                                                     # T.5: nothing learned kept in memory
        from src.ai.sampling import controller
        controller.forget()
    except Exception:                                        # noqa: BLE001
        pass
    for p in learned_paths():
        if p == log.log_path():
            continue
        try:
            p.unlink()
        except FileNotFoundError:
            pass
        except OSError as e:
            print(f"[sampling switches] could not delete {p.name}: {type(e).__name__}")
            ok = False
    return ok and not learned_paths()
