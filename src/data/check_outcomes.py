"""Checks earn their place (piece 4.3): how often each check's fixes are taken.

Counted per check, per project, in the project's readiness file under a new
top-level key (only added; an older app ignores it, a file without it means
zeros)::

    "outcomes": {
      "filler": {"accepted": 12, "skipped": 3, "not_a_problem": 9,
                 "intended": 1,
                 "restored": {"accepted": 2, "rejected": 18}},   # Bring it back
      "style:transition": {...}
    }

* **accepted**: the next-fix card's Accept, and "Fix all N like this" (N).
* **skipped**: Skip on the card. Skip is for the session only, so it is
  counted but never read as a rejection.
* **not_a_problem** / **intended**: every "leave it" goes through
  ``intentional.store`` (the one writer of a dismissal), which counts it
  here when the pattern was not already dismissed. The card's Not a
  problem for a style flag (a session ignore, not stored) is counted by the
  card. Both count as a rejection.

A check is **toned down** when, since it was last brought back, the writer
has answered at least ``MIN_ANSWERS`` of its fixes and accepted fewer than
``TONE_BELOW`` of them. Toned down means lower in the next-fix queue and
drawn fainter in the Critique, with the reason. It is never hidden and never
switched off: switching off is only ever offered, and the writer confirms it.
**Bring it back** stores the counts as they are now under ``"restored"``;
the check is judged again on the answers after that. The counts themselves
are never cleared.

**M.2 (28 Nov 2026): per kind of manuscript, per model.** The counts
above are a Novel's (a store from before reads exactly as it did). A
script's (Video series, Podcast) and an article's (Editorial series,
Journalism) are kept beside them, in the same entry, only once one is
answered, with the date of the last answer::

    "filler": {"accepted": 12, ..., "last": "2026-11-28",
               "kinds": {"script": {"accepted": 3, "not_a_problem": 1,
                                    "last": "2026-11-28"}}}

The kind is the flag's manuscript's (``project_kind.kind_of``, G.1). A
model's note is counted under a check named for the note and the model
(``model:hook|<model name>``), a report's measure under ``hook:<flag>``;
for those, accepted is "right" and not a problem "not right". A check on
trial (``answer_scores``) keeps ``"trial"`` in its kind's entry. Counts
only: no text. An older app keeps every key it does not know (it changes
the entry in place). A Novel's toning is as 4.3 built it (under two in
five accepted); a script's and an article's at under four in five
(decision 3), with the figure stated.

Works whether or not training-data collection is on. No Qt.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Optional, Set, Tuple

KEY = "outcomes"
ACCEPTED, SKIPPED = "accepted", "skipped"
NOT_A_PROBLEM, INTENDED = "not_a_problem", "intended"
COUNTS = (ACCEPTED, SKIPPED, NOT_A_PROBLEM, INTENDED)
RESTORED = "restored"
LAST, KINDS, TRIAL = "last", "kinds", "trial"        # M.2

NOVEL, SCRIPT, ARTICLE = "novel", "script", "article"
FAMILY = {"video_series": SCRIPT, "podcast": SCRIPT,
          "editorial_series": ARTICLE, "journalism": ARTICLE,
          "academic": ARTICLE}              # Z.11: scored with the articles
FOUR_IN_FIVE = 0.8          # decision 3: the quality target
# Checks counted here that are not readiness checks or style kinds (M.2):
# never toned down; a report decides from their figure.
SCORED_ONLY = ("model:", "hook:", "across:")     # across: G.12's notes

MIN_ANSWERS = 20            # no check is judged on fewer answers than this
TONE_BELOW = 0.4            # accepted share under this: "mostly rejected"

# The style kinds a readiness check reports (``readiness_checks/line.py``,
# ``copyedit.py``); any other kind reaches the queue as "style:<kind>".
KIND_CHECK = {"echo": "echoes", "intensifier": "filler", "wordy": "filler",
              "passive": "passive", "adverb": "adverbs", "cliche": "cliches",
              "sticky_sentence": "sticky", "preference": "style_sheet"}
# Decision 3: spelling and overused words stay on; never offered to switch off.
STAYS_ON = frozenset({"spelling_grammar", "repetition"})


# ── Which check ──────────────────────────────────────────────────────

def check_for_kind(kind: str) -> str:
    """The check a style kind is counted under."""
    return KIND_CHECK.get(kind, f"style:{kind}")


def kinds_of(check: str) -> Set[str]:
    """The ✓ Checks ▾ style kinds that make up ``check`` (empty for a check
    with no switch of its own)."""
    if check.startswith("style:"):
        return {check[6:]}
    return {k for k, c in KIND_CHECK.items() if c == check}


def check_for_key(key: str, label: str = "") -> str:
    """The check a dismissal's pattern key belongs to, when the caller did
    not say: the editor's own flags by their key, otherwise by the label."""
    head = (key or "").split(":", 1)[0]
    if head in ("spelling", "grammar"):
        return "spelling_grammar"
    if head == "repetition":
        return "repetition"
    try:
        from src.utils.style_checks import KINDS
        if head in KINDS:
            return check_for_kind(head)
    except Exception:
        pass
    if label:
        try:
            from src.ai import readiness as rd
            rd._load_checks()
            for name, spec in rd.REGISTRY.items():
                if spec.label == label:
                    return name
        except Exception:
            pass
    return head


def check_for_error(error: Any) -> str:
    """The check an editor flag (``WritingError``) is counted under."""
    from src.ai import intentional
    return check_for_key(intentional.flag_key(error))


def family(kind: Optional[str]) -> str:
    """The kind a check is scored for: a Novel, a script or an article."""
    if kind in (NOVEL, SCRIPT, ARTICLE):
        return kind
    return FAMILY.get(kind or "", NOVEL)


_OPEN = object()          # "the open manuscript" (None means the main one, as in G.1)


def kind_now(project: Any, manuscript: Any = _OPEN) -> str:
    """The scored kind of the open manuscript, or of ``manuscript`` (G.1's
    meaning: None is the main manuscript, an id a novella)."""
    try:
        from src.models import project_kind as pk
        return family(pk.kind_of(project) if manuscript is _OPEN
                      else pk.kind_of(project, manuscript))
    except Exception:
        return NOVEL


def _today() -> str:
    import time
    return time.strftime("%Y-%m-%d")


# ── Reading (cached on the file's stamp) ─────────────────────────────

_cache: Dict[str, Tuple[Any, Dict[str, Dict[str, Any]]]] = {}


def _clean(entry: Any) -> Dict[str, Any]:
    out: Dict[str, Any] = {}
    entry = entry if isinstance(entry, dict) else {}
    for k in COUNTS:
        try:
            out[k] = max(0, int(entry.get(k, 0) or 0))
        except (TypeError, ValueError):
            out[k] = 0
    r = entry.get(RESTORED)
    if isinstance(r, dict):
        out[RESTORED] = {k: _int(r.get(k)) for k in ("accepted", "rejected")}
    if isinstance(entry.get(LAST), str):
        out[LAST] = entry[LAST][:10]
    if isinstance(entry.get(TRIAL), dict):
        out[TRIAL] = dict(entry[TRIAL])
    by = entry.get(KINDS)
    if isinstance(by, dict):
        out[KINDS] = {str(k): _clean(v) for k, v in by.items()
                      if k in (SCRIPT, ARTICLE) and isinstance(v, dict)}
    return out


def _int(v: Any) -> int:
    try:
        return max(0, int(v or 0))
    except (TypeError, ValueError):
        return 0


def counts(project: Any) -> Dict[str, Dict[str, Any]]:
    """Every check's counts in this project ({} until one is answered)."""
    if project is None:
        return {}
    try:
        from src.data import readiness_state as rs
        path = rs.read_path(project)
        try:
            st = path.stat()
            stamp = (st.st_mtime_ns, st.st_size)
        except OSError:
            return {}
        hit = _cache.get(str(path))
        if hit is not None and hit[0] == stamp:
            return hit[1]
        raw = rs.view(project).get(KEY)
        data = ({str(k): _clean(v) for k, v in raw.items() if is_check(str(k))}
                if isinstance(raw, dict) else {})
        if len(_cache) > 50:
            _cache.clear()
        _cache[str(path)] = (stamp, data)
        return data
    except Exception:
        return {}


@dataclass
class Outcome:
    check: str
    accepted: int = 0
    skipped: int = 0
    not_a_problem: int = 0
    intended: int = 0
    since_accepted: int = 0      # since it was last brought back
    since_rejected: int = 0
    kind: str = NOVEL            # M.2: which kind's counts these are
    last: str = ""               # the date of the last answer

    @property
    def right(self) -> int:
        return self.accepted

    @property
    def share(self) -> float:
        return self.accepted / self.answers if self.answers else 0.0

    @property
    def rejected(self) -> int:
        return self.not_a_problem + self.intended

    @property
    def answers(self) -> int:
        return self.accepted + self.rejected

    @property
    def below(self) -> float:
        """The share under which it is toned down: 4.3's for a Novel (your
        answer to 4.3), four in five for a script or an article (M.2)."""
        return TONE_BELOW if self.kind == NOVEL else FOUR_IN_FIVE

    @property
    def toned_down(self) -> bool:
        judged = self.since_accepted + self.since_rejected
        return judged >= MIN_ANSWERS and self.since_accepted < self.below * judged

    def rate_line(self) -> str:
        """For a tooltip: how often its fixes are taken here."""
        if not self.answers and not self.skipped:
            return "No fixes answered yet in this project."
        line = (f"Fixes accepted here: {self.accepted} of {self.answers} "
                f"({round(100 * self.accepted / self.answers)}%)" if self.answers
                else "No fixes accepted or turned down yet")
        extra = []
        if self.rejected:
            extra.append(f"{self.rejected} not a problem or intended")
        if self.skipped:
            extra.append(f"{self.skipped} skipped")
        return line + (f"; {', '.join(extra)}." if extra else ".")

    def toned_line(self) -> str:
        """Why it is toned down."""
        judged = self.since_accepted + self.since_rejected
        if self.kind != NOVEL:                       # M.2: with the figure
            return (f"Toned down here: right {self.since_accepted} of its last "
                    f"{judged} fixes, below four in five. It's lower in the next-fix list "
                    "and fainter here; it still runs.")
        return (f"Toned down for this book: you turned down {self.since_rejected} of its "
                f"last {judged} fixes. It's lower in the next-fix list and fainter here; "
                "it still runs.")


def _entry_for_kind(entry: Dict[str, Any], kind: str) -> Dict[str, Any]:
    if kind == NOVEL:
        return entry
    return (entry.get(KINDS) or {}).get(kind) or _clean({})


def outcome(project: Any, check: str, kind: Optional[str] = None) -> Outcome:
    """A check's counts for one kind (the open manuscript's by default)."""
    kind = kind_now(project) if kind is None else family(kind)
    entry = _entry_for_kind(counts(project).get(check) or _clean({}), kind)
    o = Outcome(check, *(entry[k] for k in COUNTS))
    o.kind, o.last = kind, entry.get(LAST, "")
    r = entry.get(RESTORED) or {"accepted": 0, "rejected": 0}
    o.since_accepted = max(0, o.accepted - r["accepted"])
    o.since_rejected = max(0, o.rejected - r["rejected"])
    return o


def trial_of(project: Any, check: str, kind: Optional[str] = None) -> Dict[str, Any]:
    """A check's trial (M.2) for one kind: {} when it has none."""
    kind = kind_now(project) if kind is None else family(kind)
    entry = _entry_for_kind(counts(project).get(check) or _clean({}), kind)
    return dict(entry.get(TRIAL) or {})


def toned_down(project: Any, kind: Optional[str] = None) -> Set[str]:
    """The checks toned down in this project (for the open manuscript's
    kind by default)."""
    kind = kind_now(project) if kind is None else family(kind)
    return {c for c in counts(project) if not c.startswith(SCORED_ONLY)
            and outcome(project, c, kind).toned_down}


# ── Writing ──────────────────────────────────────────────────────────

def _entry(data: Dict[str, Any], check: str, kind: str = NOVEL) -> Optional[Dict[str, Any]]:
    """The entry to change: a Novel's is the check's own (as 4.3 kept it);
    another kind's is under ``"kinds"``. None when a key there is in a
    shape this version does not know (never written over)."""
    table = data.get(KEY)
    if not isinstance(table, dict):
        table = data[KEY] = {}
    entry = table.get(check)
    if not isinstance(entry, dict):
        entry = table[check] = {}
    if kind == NOVEL:
        return entry
    by = entry.setdefault(KINDS, {})
    if not isinstance(by, dict):
        return None
    sub = by.setdefault(kind, {})
    return sub if isinstance(sub, dict) else None


def count_into(data: Dict[str, Any], check: str, what: str, n: int = 1,
               kind: Optional[str] = None) -> None:
    """Add to a count inside a readiness file being changed (for
    ``intentional.store``, so the dismissal and its count are one save).
    ``kind``: the scored kind (M.2; a Novel's when not given)."""
    if not is_check(check) or what not in COUNTS or not n:
        return
    entry = _entry(data, check, family(kind))
    if entry is None:
        return
    entry[what] = max(0, _int(entry.get(what)) + n)
    if n > 0:
        entry[LAST] = _today()


def is_check(check: str) -> bool:
    """A real check's key. A list sent to the next-fix card names its
    entries after where they came from, not a check: "scorecard" (the
    scorecard's findings), "given:N" (the model's three) and "reader" (a
    reader's suggestion, G.17); answers to those are not counted (G.19).
    What was counted under them before stays stored, unread."""
    check = str(check or "")
    return bool(check) and check not in ("reader", "scorecard") \
        and not check.startswith("given:")


def record(project: Any, check: str, what: str, n: int = 1,
           kind: Optional[str] = None) -> bool:
    """Count ``n`` answers of kind ``what`` for ``check`` (negative to take
    back a misclick that was undone), for the open manuscript's kind unless
    ``kind`` is given. Never raises."""
    if project is None or not is_check(check) or what not in COUNTS or not n:
        return False
    kind = kind_now(project) if kind is None else family(kind)
    try:
        from src.data import readiness_state as rs
        return bool(rs.update(project, lambda data: count_into(data, check, what, n, kind)))
    except Exception as e:                       # noqa: BLE001
        print(f"[check_outcomes] could not count: {e}")
        return False


def set_trial(project: Any, check: str, trial: Dict[str, Any],
              kind: Optional[str] = None) -> bool:
    """Store a check's trial for one kind (M.2; only when the writer acts)."""
    if project is None or not check:
        return False
    kind = kind_now(project) if kind is None else family(kind)

    def change(data):
        entry = _entry(data, check, kind)
        if entry is not None:
            entry[TRIAL] = dict(trial)
    try:
        from src.data import readiness_state as rs
        return bool(rs.update(project, change))
    except Exception as e:                       # noqa: BLE001
        print(f"[check_outcomes] could not store the trial: {e}")
        return False


def bring_back(project: Any, check: str, kind: Optional[str] = None) -> bool:
    """Clear the toning (not the counts): judge it again from now on."""
    if project is None or not check:
        return False
    kind = kind_now(project) if kind is None else family(kind)
    o = outcome(project, check, kind)

    def change(data):
        entry = _entry(data, check, kind)
        if entry is not None:
            entry[RESTORED] = {"accepted": o.accepted, "rejected": o.rejected}
    try:
        from src.data import readiness_state as rs
        return bool(rs.update(project, change))
    except Exception as e:                       # noqa: BLE001
        print(f"[check_outcomes] could not bring it back: {e}")
        return False


def label_of(check: str) -> str:
    """A check's name as the writer sees it."""
    if check.startswith("style:"):
        from src.utils.style_checks import KINDS
        kind = check[6:]
        return KINDS[kind][0] if kind in KINDS else kind
    try:
        from src.ai import readiness as rd
        rd._load_checks()
        spec = rd.REGISTRY.get(check)
        return spec.label if spec else check
    except Exception:
        return check


def can_switch_off(check: str, ticked: Optional[Set[str]] = None) -> Set[str]:
    """The ✓ Checks ▾ style kinds that would switch ``check`` off (those
    still ticked); empty for spelling and overused words, which stay on."""
    if check in STAYS_ON:
        return set()
    kinds = kinds_of(check)
    return kinds & ticked if ticked is not None else kinds
