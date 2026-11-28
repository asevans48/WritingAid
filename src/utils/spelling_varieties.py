"""British and period spellings, accepted when the writer says so.

The spell checker's dictionary is American. Two settings (Settings →
Writing Analysis) widen what it accepts:

* **British spellings** (``spelling_british``): a word is accepted when its
  American form is a known word: colour → color, realise → realize, centre →
  center, travelled → traveled, defence → defense, anaemia → anemia … The
  American twin must exist, so a typo is not let through. Mixing the two in
  one book is still reported by the Consistency check.
* **Older, period spellings** (``spelling_period``): spellings found in
  older novels (connexion, shew, gaol, waggon, to-day's parts, 'tis, o'er …).

Both are off by default, so nothing changes until the writer turns one on.
No Qt. The settings live with the app's other settings (``ai_config``).
"""

from __future__ import annotations

import re
from typing import Callable, Dict, Iterable, List, Optional

KEY_BRITISH = "spelling_british"
KEY_PERIOD = "spelling_period"

_state = {"british": False, "period": False, "version": 0, "loaded": False}


def _read() -> Dict[str, bool]:
    try:
        from src.config.ai_config import get_ai_config
        s = get_ai_config().get_settings()
        return {"british": bool(s.get(KEY_BRITISH, False)), "period": bool(s.get(KEY_PERIOD, False))}
    except Exception:
        return {"british": False, "period": False}


def current() -> Dict[str, bool]:
    """{"british": bool, "period": bool}, read from the settings once."""
    if not _state["loaded"]:
        _state.update(_read(), loaded=True)
    return {"british": _state["british"], "period": _state["period"]}


def version() -> int:
    """Goes up whenever the settings change (spell checkers drop their caches)."""
    current()
    return _state["version"]


def reload() -> bool:
    """Read the settings again (after Settings is saved); True if they changed."""
    new = _read()
    changed = (new["british"], new["period"]) != (_state["british"], _state["period"]) \
        or not _state["loaded"]
    _state.update(new, loaded=True)
    if changed:
        _state["version"] += 1
    return changed


def set_for_session(british: bool, period: bool) -> None:
    """Set without saving (tests, and the benchmark scripts)."""
    _state.update(british=bool(british), period=bool(period), loaded=True)
    _state["version"] += 1


# ── British → American ─────────────────────────────────────────────────

# Words whose American form no rule reaches.
_PAIRS = {
    "grey": "gray", "aeroplane": "airplane", "tyre": "tire", "kerb": "curb", "cheque": "check",
    "plough": "plow", "sceptic": "skeptic", "sceptical": "skeptical", "jewellery": "jewelry",
    "pyjamas": "pajamas", "aluminium": "aluminum", "cosy": "cozy", "draught": "draft",
    "storey": "story", "moustache": "mustache", "manoeuvre": "maneuver", "programme": "program",
    "learnt": "learned", "burnt": "burned", "dreamt": "dreamed", "spelt": "spelled",
    "leapt": "leaped", "knelt": "kneeled", "smelt": "smelled", "spoilt": "spoiled",
    "whilst": "while", "amongst": "among", "towards": "toward", "mum": "mom",
    "omelette": "omelet", "doughnut": "donut", "axe": "ax", "furore": "furor",
    "speciality": "specialty", "judgement": "judgment", "ageing": "aging", "arse": "ass",
    "tonne": "ton", "practise": "practice", "licence": "license", "defence": "defense",
    "offence": "offense", "pretence": "pretense", "enquiry": "inquiry", "enquire": "inquire",
    "gaol": "jail", "carcase": "carcass", "connexion": "connection", "sulphur": "sulfur",
    "catalogue": "catalog", "analogue": "analog", "dialogue": "dialog", "fulfil": "fulfill",
    "skilful": "skillful", "wilful": "willful", "enrol": "enroll", "instalment": "installment",
    "woollen": "woolen", "marvellous": "marvelous", "jeweller": "jeweler",
}

_RULES = [
    # colour, favourite, neighbourhood, honourable …
    (re.compile(r"our(?=(?:s|ed|ing|ite|ites|able|ably|hood|hoods|ly|ful|fully|less|er|ers|"
                r"ist|ists|ism|y)?$)"), "or"),
    # realise, organisation, recognising …
    (re.compile(r"is(?=(?:e|es|ed|ing|er|ers|ation|ations|able)$)"), "iz"),
    (re.compile(r"ys(?=(?:e|es|ed|ing|er|ers)$)"), "yz"),
    # centre, theatre, sombre, calibre (+s, +d)
    (re.compile(r"(?<=[tbcgh])re(?=s?$)"), "er"),
    (re.compile(r"(?<=[tbcgh])red$"), "ered"),
    (re.compile(r"(?<=[tbcgh])ring$"), "ering"),
    # travelled, cancelling, traveller, modelled
    (re.compile(r"ll(?=(?:ed|ing|er|ers|ous)$)"), "l"),
    # defence, offence
    (re.compile(r"ence$"), "ense"),
    # anaemia, paediatric, foetus, oestrogen
    (re.compile(r"ae"), "e"),
    (re.compile(r"oe"), "e"),
    # mould, moult, smoulder
    (re.compile(r"oul(?=[dt])"), "ol"),
    # analogue, catalogue
    (re.compile(r"ogue(?=s?$)"), "og"),
    # skilful, instalment, enrol: British single l
    (re.compile(r"l(?=(?:ful|fully|ment|ments)$)"), "ll"),
]


# The rules a book's own spelling may use without the writer's setting
# (P.5, ``spelling_auto``): not ae/oe, which turn too many typos into words
# (raed → red).
_SAFE_RULES = [r for r in _RULES if r[0].pattern not in ("ae", "oe")]


def american_forms(word_lower: str, safe: bool = False) -> List[str]:
    """American spellings ``word_lower`` could be the British form of.
    ``safe``: only the rules a book's own spelling may use (P.5)."""
    out: List[str] = []
    base = word_lower
    if base in _PAIRS:
        out.append(_PAIRS[base])
    for plural in ("s", "es", "d", "ed"):
        if base.endswith(plural) and base[:-len(plural)] in _PAIRS:
            out.append(_PAIRS[base[:-len(plural)]] + plural)
    for rx, repl in (_SAFE_RULES if safe else _RULES):
        new = rx.sub(repl, base)
        if new != base and new not in out:
            out.append(new)
    return out


def british_form(word_lower: str, is_known: Callable[[str], bool]) -> bool:
    """An unknown word that is the British form of a known American word
    (``safe`` rules only), whole or as the first part of a compound
    (parlourmaid: parlour → parlor, + maid). ``is_known``: the base
    dictionary."""
    if not word_lower.isalpha():
        return False
    if len(word_lower) < 5:                           # grey, tyre: only the listed pairs
        return word_lower in _PAIRS and is_known(_PAIRS[word_lower])
    if any(is_known(a) for a in american_forms(word_lower, safe=True)):
        return True
    for i in range(4, len(word_lower) - 2):
        left, right = word_lower[:i], word_lower[i:]
        if (is_known(right) and not is_known(left)
                and any(is_known(a) for a in american_forms(left, safe=True))):
            return True
    return False


# ── Older verb forms: bloweth, goeth, sitteth (P.5) ────────────────────

def archaic_bases(word_lower: str) -> List[str]:
    """The verbs an -eth form could come from (goeth → go, maketh → make,
    sitteth → sit, crieth → cry)."""
    if not word_lower.endswith("eth") or len(word_lower) < 5 or not word_lower.isalpha():
        return []
    stem = word_lower[:-3]
    out = [stem, stem + "e"]
    if len(stem) >= 3 and stem[-1] == stem[-2]:
        out.append(stem[:-1])
    if stem.endswith("i"):
        out.append(stem[:-1] + "y")
    return [b for b in out if len(b) >= 2]


def archaic_form(word_lower: str, is_known: Callable[[str], bool],
                 near_common: Optional[Callable[[str], bool]] = None) -> bool:
    """An -eth form of a known verb, and not one letter from a common word
    (beneth is beneath misspelt, not "ben" + eth)."""
    if not any(is_known(b) for b in archaic_bases(word_lower)):
        return False
    return not (near_common is not None and near_common(word_lower))


# ── Period spellings ───────────────────────────────────────────────────

PERIOD_WORDS = frozenset("""
connexion connexions shew shewed shewn shewing shews gaol gaoler gaols waggon waggons
despatch despatched despatches despatching gipsy gipsies clew clews phantasy develope
chuse chuses chusing staid ancle ancles alarum alarums hallo halloa holloa hullo
tis twas twere twill twould oer eer neer een whate'er where'er
thou thee thy thine thyself hast hath doth dost didst wilt shalt art wert canst wouldst
shouldst couldst mayst ye yon yonder hither thither whither whence thence hence
betwixt amongst whilst ere anon aught naught nought forsooth prithee methinks methought
perchance mayhap verily wherefore whereat whereupon heretofore
tho thro altho bye goodbye good-bye
cocoanut cocoanuts negro mediaeval encyclopaedia aesthetic diarrhoea
surprize surprized expence expences shewd controul compleat compleatly
dreamt learnt burnt spelt wont
""".split())


def accepts(word_lower: str, is_known: Callable[[str], bool],
            near_common: Optional[Callable[[str], bool]] = None) -> bool:
    """True when an unknown word is fine under the writer's settings.
    ``is_known`` tests a word against the base dictionary; ``near_common``
    (optional) says whether a common word is one letter away."""
    s = current()
    if s["period"] and word_lower.replace("'", "") in PERIOD_WORDS or \
            (s["period"] and word_lower in PERIOD_WORDS):
        return True
    if s["period"] and archaic_form(word_lower, is_known, near_common):
        return True                                   # bloweth, goeth (P.5)
    if s["british"]:
        return any(is_known(form) for form in american_forms(word_lower))
    return False


def describe() -> str:
    s = current()
    on = [name for key, name in (("british", "British"), ("period", "period")) if s[key]]
    return " and ".join(on) + " spellings accepted" if on else "American spellings only"
