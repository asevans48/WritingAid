"""Every request fits the model it goes to (L.7, rule L9).

The app counts a request against the context of the model it is going to
before sending it, keeps what matters most, shortens the rest in a set
order, and says when the words asked about were not all read. Nothing is
shortened on disk or on screen: only what is sent.

**The budget.** :func:`room` is how many tokens of prompt a model can be
sent: its context, less the reply asked for, less an allowance for
thinking when the model thinks, less a tenth held back. The context
(:func:`context_of`) comes, in order, from:

1. the model's setup on its server (the A server… box): the writer's
   figure, else what the server reported to Test; lowered when the server
   once said a request was too long (:func:`lower`);
2. a model on this computer: what its own ``config.json`` declares (read
   from its folder or the Hugging Face cache, never loading the model);
3. an online model: :data:`ONLINE`, a short table;
4. none known: :data:`CAREFUL`, a careful figure by prompt size.

Only 1 to 3 are *known*. The last guard in ``generate_text`` (:func:`guard`)
acts on a known figure only, so a request that was sent before is never
refused on a guess. :func:`fit`, which a feature calls itself, uses the
careful figure too.

**Counting** (:func:`count`): the on-device model's own tokenizer when it is
already loaded; otherwise :func:`estimate`, from the characters, made to err
high. Counting never loads a model and never asks a server a question.

**Parts** (:class:`Part`), ranked:

1. the instructions and the answer's format: never cut;
2. the words the question is about: cut or split last, and said;
3. what the app knows that bears on them (cards, facts, notes): the most
   relevant kept;
4. the wider story (an earlier chapter, the plan): its outline in its place,
   then left out;
5. earlier turns of a chat: the oldest summarised (or left out).

:func:`fit` keeps a request that fits exactly as it is (rule 11: the same
text, byte for byte) and shrinks one that does not from rank 5 upward.

**A chat** (:func:`compact_chat`): when its earlier turns pass their share
of the room, the oldest are summarised by the chat's own model in one short
request and the last turns kept word for word; the summary is kept in the
chat's ``store`` so it is not made again each turn. With no model to
summarise, the oldest are left out of the request. The screen and the saved
chat keep every turn.

Nothing here adds to a prompt what the caller did not give it: :func:`fit`
only removes, shortens or swaps in the caller's own outline.

No Qt here.
"""

from __future__ import annotations

import hashlib
import math
import re
import threading
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

# ── Figures ──────────────────────────────────────────────────────────

#: When nothing says how much a model can read: a careful figure by its
#: prompt size (L.3). Small enough for the models the app has met at each
#: size; large enough that today's fixed cuts (a 24,000-character outline,
#: 1,200-word proofreading pieces, a 15,000-character chapter) fit as they
#: are. 8.3 may move them from what it measures on the box.
CAREFUL = {"compact": 8192, "standard": 16384, "large": 32768}

#: Online models' context in tokens, by the start of the model's name, the
#: longest match first. Published figures, rounded down; an unknown name of
#: a known provider takes the provider's row ("").
ONLINE: Dict[str, Tuple[Tuple[str, int], ...]] = {
    "claude": (("", 200_000),),
    "chatgpt": (("gpt-4.1", 1_000_000), ("gpt-4o", 128_000), ("gpt-4-turbo", 128_000),
                ("gpt-4-1106", 128_000), ("gpt-4-0125", 128_000), ("gpt-5", 400_000),
                ("o1", 128_000), ("o3", 200_000), ("o4", 200_000), ("gpt-4", 8_192),
                ("gpt-3.5", 16_385), ("", 128_000)),
    "gemini": (("gemini-1.0", 32_000), ("", 1_000_000)),
}

HOLD_BACK = 10            #: a tenth of the context is held back
THINKING = 2048           #: tokens allowed for thinking when the model thinks
MIN_REPLY = 256           #: the reply is never lowered below this to make room
PER_MESSAGE = 8           #: a chat template's own tokens around each message
SPLIT_LEAST = 200         #: words: a piece of the words asked about is never smaller

# ── Counting ─────────────────────────────────────────────────────────

_RUN = re.compile(r"[A-Za-z]+|\d|\s+|[\x21-\x2f\x3a-\x40\x5b-\x60\x7b-\x7e]|[^\x00-\x7f]")
#: The estimate is raised by this much over its own sum (see :func:`estimate`).
MARGIN = 1.2


def estimate(text: str) -> int:
    """Tokens in ``text``, from its characters, made to err high.

    Tokenizers give most English words one token and a long word one more
    for each six letters or so; each mark of punctuation and each digit one
    (Gemma, Qwen and Mistral split numbers into digits); a character outside
    ASCII about one; an emoji two to four. So a run of letters counts one
    and one more per six letters, a digit or a mark one, a line break half,
    an accented letter or other sign outside ASCII one, an emoji three; the
    sum is raised by a fifth (:data:`MARGIN`). Measured on 30 Nov against
    the tokenizers of Gemma 4, Mistral (Cydonia) and Qwen 2.5 and 3.6 on
    fourteen invented texts (prose, dialogue, lists of figures, French,
    Japanese, emoji, long words, addresses, capitals, Markdown): never under
    the true count (the closest, capitals on Mistral, 1.02 times), about 1.3
    times on English prose, at most 1.9 times (French on Mistral)."""
    if not text:
        return 0
    n = 0.0
    for m in _RUN.finditer(text):
        s = m.group(0)
        c = s[0]
        o = ord(c)
        if o < 128 and c.isalpha():
            n += 1 + len(s) // 6
        elif c.isdigit() and o < 128:
            n += 1
        elif c.isspace():
            n += s.count("\n") * 0.5 + (0.5 if len(s) > 1 and "\n" not in s else 0)
        elif o < 128:
            n += 1
        elif o > 0xFFFF:
            n += 3
        else:
            n += 1
    return int(math.ceil(n * MARGIN))


def _loaded_tokenizer(llm: Any) -> Any:
    """The on-device model's tokenizer when it is already loaded (never
    loads one)."""
    for attr in ("_mlx_tokenizer", "_hf_tokenizer"):
        tok = getattr(llm, attr, None) if llm is not None else None
        if tok is not None and callable(getattr(tok, "encode", None)):
            return tok
    return None


def count(llm: Any, text: str) -> int:
    """Tokens in ``text`` for this model: its own tokenizer when loaded,
    else :func:`estimate`. Never loads a model, never asks a server."""
    if not text:
        return 0
    tok = _loaded_tokenizer(llm)
    if tok is not None:
        try:
            got = tok.encode(text)
            got = getattr(got, "ids", got)
            return len(got)
        except Exception:
            pass
    return estimate(text)


def count_messages(llm: Any, prompt: str, system: Optional[str] = None,
                   history: Optional[Sequence[Dict[str, Any]]] = None) -> int:
    """Tokens in a whole request: the system prompt, the earlier turns and the
    prompt, each with its template's own few tokens."""
    total = 0
    n = 0
    if system:
        total += count(llm, system)
        n += 1
    for m in history or ():
        total += count(llm, str(m.get("content") or ""))
        n += 1
    total += count(llm, prompt or "")
    n += 1
    return total + PER_MESSAGE * n


# ── The context ──────────────────────────────────────────────────────

def _provider(llm: Any) -> str:
    provider = getattr(llm, "provider", None)
    value = getattr(provider, "value", provider)
    return value.lower() if isinstance(value, str) else ""


def _int(value: Any) -> int:
    try:
        return max(0, int(value or 0))
    except (TypeError, ValueError):
        return 0


def server_context(url: str, name: str) -> Tuple[int, str]:
    """(tokens, where from) for a model on a server, or (0, "")."""
    try:
        from src.ai import server_profiles
        if not url:
            return 0, ""
        setup = server_profiles.model(url, name or "")
        writer = _int(setup.get("context"))
        reported = _int(server_profiles.get(url).get("context"))
        found = _int(setup.get("context_found"))
    except Exception:
        return 0, ""
    best, source = (writer, "your figure") if writer else (reported, "reported by the server")
    if found and (not best or found < best):
        best, source = found, "lowered after the server said a request was too long"
    return best, (source if best else "")


_DECLARED_KEYS = ("max_position_embeddings", "max_sequence_length", "max_seq_len",
                  "seq_length", "n_ctx", "n_positions", "model_max_length")


def declared(config: Any) -> int:
    """The context a model's ``config.json`` declares (its text part's for a
    model that sees images too), or 0."""
    if not isinstance(config, dict):
        return 0
    for part in (config.get("text_config"), config):
        if isinstance(part, dict):
            for key in _DECLARED_KEYS:
                n = _int(part.get(key))
                if 0 < n < 10_000_000:
                    return n
    return 0


def _on_device_context(llm: Any) -> int:
    model_id = getattr(getattr(llm, "hf_config", None), "model_id", "") or \
        getattr(llm, "model", "") or ""
    if not model_id:
        return 0
    if model_id in _declared_seen:
        return _declared_seen[model_id]
    try:
        from src.ai.mlx_utils import _local_config
        n = declared(_local_config(model_id))
    except Exception:
        n = 0
    _declared_seen[model_id] = n
    return n


_declared_seen: Dict[str, int] = {}       # a model's config.json is read once


def online_context(provider: str, name: str) -> int:
    rows = ONLINE.get(provider or "")
    if not rows:
        return 0
    low = (name or "").lower()
    for start, n in sorted(rows, key=lambda r: -len(r[0])):
        if low.startswith(start):
            return n
    return 0


def _limits_context(llm: Any) -> Optional[Tuple[int, str, bool]]:
    """The context set in Settings ▸ Models (the writer's figure, or a
    model on this computer's starting figure), or None."""
    try:
        from src.ai import model_limits
        got = model_limits.for_llm(llm)
    except Exception:
        return None
    n = _int(got.get("context"))
    if not n:
        return None
    if _provider(llm) == "server":           # the server's "too long" still lowers it
        found, source = server_context(getattr(llm, "server_url", "") or "",
                                       getattr(llm, "model", "") or "")
        if found and found < n and source.startswith("lowered"):
            return found, source, True
    return n, ("your figure" if got.get("set") else "the model's starting figure"), True


def context_of(llm: Any) -> Tuple[int, str, bool]:
    """(tokens, where the figure came from, known). Never raises."""
    if llm is None:
        return CAREFUL["standard"], "a careful figure", False
    try:
        forced = _int(getattr(llm, "context_tokens", 0))     # a test's fake, a caller's own
        if forced:
            return forced, "the model's own", True
        provider = _provider(llm)
        name = getattr(llm, "model", "") or ""
        mine = _limits_context(llm)                         # Settings ▸ Models
        if mine:
            return mine
        if provider == "server":
            n, source = server_context(getattr(llm, "server_url", "") or "", name)
            if n:
                return n, source, True
        elif provider in ("mlx_local", "huggingface_local"):
            n = _on_device_context(llm)
            if n:
                return n, "the model's own", True
        else:
            n = online_context(provider, name)
            if n:
                return n, "the published figure", True
        from src.ai import model_profile
        size = model_profile.size(llm)
    except Exception:
        size = "standard"
    return CAREFUL.get(size, CAREFUL["standard"]), "a careful figure", False


_CLOUD_NAMES = {"openai": "chatgpt", "gpt": "chatgpt", "anthropic": "claude",
                "google": "gemini"}


def _spec_context(spec: Dict[str, Any]) -> int:
    try:                                                    # Settings ▸ Models
        from src.ai import model_limits
        key = model_limits.key_of_spec(spec or {})
        n = _int(model_limits.limits(key).get("context")) if key else 0
        if n:
            return n
    except Exception:
        pass
    kind = (spec or {}).get("kind", "")
    if kind == "server":
        return server_context(spec.get("url") or "", spec.get("model") or "")[0]
    if kind == "cloud":
        prov = (spec.get("provider") or "").lower()
        return online_context(_CLOUD_NAMES.get(prov, prov), spec.get("model") or "")
    if kind in ("hf", "mlx", "local"):
        mid = spec.get("model_id") or ""
        if mid not in _declared_seen:
            try:
                from src.ai.mlx_utils import _local_config
                _declared_seen[mid] = declared(_local_config(mid))
            except Exception:
                _declared_seen[mid] = 0
        return _declared_seen[mid]
    return 0


class Known:
    """A stand-in for a model whose context is read from the settings
    without building it (:func:`task_model_room`)."""
    provider = None

    def __init__(self, tokens: int, model: str = ""):
        self.context_tokens = tokens
        self.model = model


def task_context(task: str) -> int:
    """The known context of the model a task will use, read from the
    settings without building or loading it; 0 when not known (a trained
    model, a server never given a figure, AI turned off)."""
    try:
        from src.config.creativeos_config import get_creativeos_config
        spec = (get_creativeos_config().resolve_task_model(task) or {}).get("spec") or {}
        if spec.get("kind"):
            return _spec_context(spec)
        from src.config.ai_config import get_ai_config
        cfg = get_ai_config()
        if cfg.is_ai_disabled():
            return 0
        s = cfg.get_settings()
        local = s.get("local_model_id", "")
        if s.get("prefer_local_model") and s.get("enable_local_models") and local:
            return _spec_context({"kind": "local", "model_id": local})
        prov = (s.get("default_llm") or "claude").lower()
        return online_context(_CLOUD_NAMES.get(prov, prov), "")
    except Exception:
        return 0


def task_model_room(task: str) -> Optional["Known"]:
    """A stand-in carrying the task's known context, or None (not known)."""
    n = task_context(task)
    return Known(n, task) if n else None


def thinks(llm: Any, reply_tokens: int) -> bool:
    """True when the model will think before this reply (a server's model
    that Test saw thinking, with thinking left on for this question)."""
    if _provider(llm) != "server":
        return bool(getattr(llm, "thinks", False)) if llm is not None else False
    try:
        from src.ai import server_profiles, task_server
        setup = server_profiles.model(getattr(llm, "server_url", ""), getattr(llm, "model", ""))
    except Exception:
        return False
    if setup.get("thinks") is not True:
        return False
    return not task_server.thinking_off_for(setup, reply_tokens)


def room(llm: Any, reply_tokens: int = 0, thinking: Optional[bool] = None) -> int:
    """Tokens of prompt this model can be sent with a reply of
    ``reply_tokens``: its context, less the reply, less thinking when on,
    less a tenth held back. Never below zero."""
    ctx, _source, _known = context_of(llm)
    if thinking is None:
        thinking = thinks(llm, reply_tokens)
    left = ctx - _int(reply_tokens) - (THINKING if thinking else 0) - ctx // HOLD_BACK
    cap = _input_cap(llm)                    # the most it is sent (Settings ▸ Models)
    if cap:
        left = min(left, cap)
    return max(0, left)


def _input_cap(llm: Any) -> int:
    try:
        from src.ai import model_limits
        return model_limits.input_cap(llm)
    except Exception:
        return 0


def _output_cap(llm: Any) -> int:
    try:
        from src.ai import model_limits
        return model_limits.output_cap(llm)
    except Exception:
        return 0


# ── Parts and fitting ────────────────────────────────────────────────

NEVER, WORDS, KNOWN, WIDER, TURNS = 1, 2, 3, 4, 5


@dataclass
class Part:
    """One named part of a request.

    ``rank`` is 1 to 5 (above). ``items`` (rank 3) are the part's entries,
    most relevant first, each a line of ``text``; ``outline`` (rank 4) is the
    shorter text to send in its place; ``turns`` (rank 5) a chat's earlier
    turns. ``label`` is how the card names it ("the character cards")."""
    name: str
    text: str = ""
    rank: int = NEVER
    label: str = ""
    items: Optional[List[str]] = None
    joiner: str = "\n"
    outline: Optional[str] = None
    turns: Optional[List[Dict[str, Any]]] = None
    head: str = ""                    # kept before the items (a heading line)
    #: X.3: which end of ``text`` to keep when it must be shortened:
    #: ``"start"``, ``"end"`` (the chapter before: how it ends) or
    #: ``"ends"`` (both, as the words asked about are kept today). ""
    #: is today's behaviour: the words asked about keep both ends; any
    #: other part is replaced by its outline or left out whole.
    keep: str = ""


@dataclass
class Fitted:
    """What :func:`fit` sends. ``text`` is the parts joined; ``changed`` is
    False when nothing was touched (then ``text`` is the original, byte for
    byte). ``read`` says how the words asked about were read ("" when
    whole); ``left_out`` names the parts shortened or left out; ``pieces``
    holds the words asked about in pieces when they were split."""
    parts: List[Part]
    text: str
    changed: bool = False
    fits: bool = True
    read: str = ""
    left_out: List[str] = field(default_factory=list)
    pieces: List[str] = field(default_factory=list)
    tokens: int = 0
    room: int = 0

    def get(self, name: str) -> str:
        for p in self.parts:
            if p.name == name:
                return p.text
        return ""

    def sent_line(self) -> str:
        """"What was sent ▸" in words: the parts left out or shortened."""
        if not self.left_out:
            return ""
        return "Left out to fit the model: " + "; ".join(self.left_out) + "."


def _join(parts: Sequence[Part], joiner: str) -> str:
    return joiner.join(p.text for p in parts if p.text)


def _words(text: str) -> int:
    return len((text or "").split())


def _items_text(p: Part, items: Sequence[str]) -> str:
    if not items:
        return ""
    body = p.joiner.join(items)
    return f"{p.head}{body}" if p.head else body


def ends(text: str, keep_tokens: int, llm: Any = None) -> Tuple[str, str]:
    """(the opening and the close of ``text`` within ``keep_tokens``, the
    words that say so). Three quarters from the opening, a quarter from the
    close, cut at paragraph or word boundaries, with a line marking the gap.
    The text as it was, and "", when the whole fits."""
    if count(llm, text) <= keep_tokens:
        return text, ""
    words = text.split(" ")
    total = _words(text)
    # words per token, from this text; a little under to be safe
    per = max(0.1, total / max(1, count(llm, text)))
    budget = max(20, int(keep_tokens * per * 0.95) - 12)
    first_n, last_n = (budget * 3) // 4, budget // 4
    head = " ".join(words[:first_n])
    tail = " ".join(words[-last_n:]) if last_n else ""
    cut = head.rfind("\n\n")
    if cut > len(head) // 2:
        head = head[:cut]
    nl = tail.find("\n\n")
    if 0 <= nl < len(tail) // 2:
        tail = tail[nl + 2:]
    kept_first, kept_last = _words(head), _words(tail)
    gap = total - kept_first - kept_last
    marker = f"\n\n[… {gap:,} words left out here to fit the model …]\n\n"
    said = (f"read the first {kept_first:,} and last {kept_last:,} of {total:,} words")
    return head.rstrip() + marker + tail.lstrip(), said


KEEP_LEAST = 40           #: tokens: a part shortened to less than this is left out


def _sentence_runs(text: str) -> List[str]:
    from src.ai import found_cut
    return found_cut.sentences(text)


def keep_within(text: str, keep_tokens: int, llm: Any = None, keep: str = "start"
                ) -> Tuple[str, str]:
    """(``text`` within ``keep_tokens``, keeping ``keep``'s end in whole
    sentences, the words that say so). ``"ends"`` is :func:`ends`. The
    text as it was, and "", when the whole fits; ("", "left out") when
    not even one sentence fits."""
    if count(llm, text) <= keep_tokens:
        return text, ""
    if keep == "ends":
        return ends(text, keep_tokens, llm)
    runs = _sentence_runs(text)
    if keep == "end":
        runs = runs[::-1]
    total = _words(text)
    marker_cost = 16                         # the line marking the gap
    budget = max(0, keep_tokens - marker_cost)
    kept: List[str] = []
    used = 0
    for r in runs:                           # summed, then checked once as a whole
        n = count(llm, r)
        if used + n > budget:
            break
        kept.append(r)
        used += n
    if keep == "end":
        kept = kept[::-1]
    body = "".join(kept).strip()
    while kept and count(llm, body) > budget:
        kept = kept[1:] if keep == "end" else kept[:-1]
        body = "".join(kept).strip()
    if not body:
        return "", "left out"
    n = _words(body)
    gap = f"[… {total - n:,} words left out here to fit the model …]"
    if keep == "end":
        return gap + "\n\n" + body, f"read the last {n:,} of {total:,} words"
    return body + "\n\n" + gap, f"read the first {n:,} of {total:,} words"


def _shorten(p: "Part", keep_tokens: int, llm: Any) -> Tuple[str, str]:
    """``p``'s text within ``keep_tokens`` by its ``keep``, its ``head`` (a
    heading line it starts with) kept whole."""
    head = p.head if p.head and p.text.startswith(p.head) else ""
    short, said = keep_within(p.text[len(head):], keep_tokens - count(llm, head), llm,
                              p.keep or "start")
    return (head + short if short else ""), said


def pieces(text: str, piece_tokens: int, llm: Any = None) -> List[str]:
    """``text`` in pieces of at most ``piece_tokens`` each, at paragraph
    boundaries where it can (sentences, then words, inside a long one)."""
    if count(llm, text) <= piece_tokens:
        return [text]
    paras = [p for p in re.split(r"(\n\s*\n)", text)]
    out: List[str] = []
    cur = ""
    for chunk in paras:
        if not chunk:
            continue
        trial = cur + chunk
        if cur and count(llm, trial) > piece_tokens and chunk.strip():
            out.append(cur.strip("\n"))
            cur = chunk if chunk.strip() else ""
        else:
            cur = trial
        while count(llm, cur) > piece_tokens:              # one paragraph too long
            words = cur.split(" ")
            per = max(0.1, len(words) / max(1, count(llm, cur)))
            n = max(SPLIT_LEAST // 4, int(piece_tokens * per * 0.95))
            out.append(" ".join(words[:n]))
            cur = " ".join(words[n:])
    if cur.strip():
        out.append(cur.strip("\n"))
    return [p for p in out if p.strip()]


def fit(parts: Sequence[Part], room_tokens: int, llm: Any = None, *, joiner: str = "\n\n",
        split: bool = False, summarise: Optional[Callable[[str], str]] = None,
        store: Optional[Dict[str, Any]] = None, extra_tokens: int = 0) -> Fitted:
    """Keep ``parts`` within ``room_tokens`` (less ``extra_tokens`` the
    caller sends besides, such as a system prompt counted apart).

    A request that fits comes back untouched: ``text`` is the parts joined,
    byte for byte. Otherwise parts shrink from rank 5 up: a chat's oldest
    turns summarised (``summarise``) or left out; an earlier chapter's text
    replaced by its ``outline``, then left out; facts and cards kept most
    relevant first. Rank 1 is never touched. Rank 2 last: with ``split`` it is
    read in pieces (``pieces``; the caller asks once per piece and joins the
    answers), otherwise its opening and close are kept; ``read`` says which.
    """
    parts = [Part(**vars(p)) for p in parts]
    limit = max(0, int(room_tokens) - int(extra_tokens))

    def total() -> int:
        return count(llm, _join(parts, joiner)) + PER_MESSAGE

    original = _join(parts, joiner)
    used = total()
    out = Fitted(parts=parts, text=original, tokens=used, room=limit)
    if used <= limit:
        return out
    out.changed = True

    def note(p: Part, what: str) -> None:
        words = f"{p.label or p.name} ({what})" if what else (p.label or p.name)
        if words not in out.left_out:
            out.left_out.append(words)

    # rank 5: a chat's earlier turns
    for p in [q for q in parts if q.rank == TURNS]:
        if total() <= limit:
            break
        turns = list(p.turns or [])
        if turns:
            others = total() - count(llm, p.text)
            sent, how = compact_chat(turns, max(0, limit - others), llm, summarise=summarise,
                                     store=store)
            p.turns = sent
            p.text = "\n".join(f"{t.get('role', '')}: {t.get('content', '')}" for t in sent)
            note(p, how)
        if total() > limit and p.text:
            p.text, p.turns = "", []
            note(p, "left out")
    # rank 4: the wider story: its outline, then nothing
    for p in sorted([q for q in parts if q.rank == WIDER], key=lambda q: -count(llm, q.text)):
        if total() <= limit:
            break
        if p.outline is not None and p.outline != p.text and \
                count(llm, p.outline) < count(llm, p.text):
            p.text = p.outline
            note(p, "its outline sent in place of the text")
        if total() > limit and p.keep and p.text:            # X.3: its own end kept
            left = limit - (total() - count(llm, p.text))
            if left >= KEEP_LEAST:
                short, _said = _shorten(p, left, llm)
                if short:
                    p.text = short
                    note(p, _KEPT_WORDS.get(p.keep, "shortened"))
        if total() > limit:
            p.text = ""
            note(p, "left out")
    # rank 3: what the app knows, the most relevant kept
    for p in [q for q in parts if q.rank == KNOWN][::-1]:
        if total() <= limit:
            break
        items = list(p.items or [])
        if items:
            kept = list(items)
            while kept and total() > limit:
                kept.pop()
                p.text = _items_text(p, kept)
            if len(kept) < len(items):
                note(p, f"{len(kept)} of {len(items)} kept, the most relevant")
        elif p.text:
            left = limit - (total() - count(llm, p.text))
            short = _shorten(p, left, llm)[0] \
                if p.keep and left >= KEEP_LEAST else ""          # X.3: its own end kept
            p.text = short
            note(p, _KEPT_WORDS.get(p.keep, "shortened") if short else "left out")
    # rank 2: the words asked about, last
    for p in [q for q in parts if q.rank == WORDS]:
        if total() <= limit:
            break
        rest = total() - count(llm, p.text)
        keep = max(0, limit - rest)
        if split and keep >= SPLIT_LEAST // 2:
            out.pieces = pieces(p.text, keep, llm)
            if len(out.pieces) > 1:
                out.read = f"read in {len(out.pieces)} pieces"
                p.text = out.pieces[0]
                continue
        if keep > 40:
            if p.keep in ("start", "end"):                     # X.3
                p.text, out.read = _shorten(p, keep, llm)
            else:
                p.text, out.read = ends(p.text, keep, llm)
    # X.11: two words parts (the section asked about and its chapter), each
    # too big for one alone to make room: share what is left between them,
    # by size. Only reached where the request would otherwise not fit.
    words = [q for q in parts if q.rank == WORDS]
    if len(words) > 1 and total() > limit:
        sizes = [count(llm, q.text) for q in words]
        others = total() - sum(sizes)
        room_w = max(0, limit - others - 8 * len(words))
        for q, n in zip(words, sizes):
            keep = room_w * n // max(1, sum(sizes))
            if keep > 40 and n > keep:
                if q.keep in ("start", "end"):
                    q.text, out.read = _shorten(q, keep, llm)
                else:
                    q.text, out.read = ends(q.text, keep, llm)
    out.text = _join(parts, joiner)
    out.tokens = total()
    out.fits = out.tokens <= limit
    return out


_KEPT_WORDS = {"start": "its opening kept", "end": "its end kept",
               "ends": "its opening and close kept"}


# ── A chat ───────────────────────────────────────────────────────────

SUMMARY_LEAD = "[Earlier in this conversation, summarised]"
SUMMARISED_LINE = "Earlier messages are summarised for the model."
KEEP_SHARE = 0.6          #: of the chat's room, kept for the last turns word for word


def _fingerprint(turns: Sequence[Dict[str, Any]]) -> str:
    h = hashlib.sha1()
    for t in turns:
        h.update(str(t.get("role", "")).encode("utf-8"))
        h.update(b"\x00")
        h.update(str(t.get("content", "")).encode("utf-8"))
        h.update(b"\x01")
    return h.hexdigest()[:16]


def summary_prompt(folded: Sequence[Dict[str, Any]], prior: str = "", limit_tokens: int = 0,
                   llm: Any = None) -> str:
    """The one short request that summarises the oldest turns: what was
    asked, what was decided, names and facts given."""
    lines = []
    if prior:
        lines.append(f"SUMMARY SO FAR: {prior}")
    for t in folded:
        who = "Writer" if t.get("role") == "user" else (
            "Assistant" if t.get("role") == "assistant" else "Note")
        lines.append(f"{who}: {t.get('content', '')}")
    block = "\n".join(lines)
    if limit_tokens and count(llm, block) > limit_tokens:
        # the newest of the old turns matter most to what follows
        keep = int(len(block) * limit_tokens / max(1, count(llm, block)) * 0.95)
        block = "…" + block[-keep:]
    return ("Summarise this earlier part of a conversation between a writer and an "
            "assistant, for the assistant to carry on from. Say what was asked, what was "
            "decided, and the names and facts given. Five sentences at most.\n\n" + block)


def compact_chat(turns: Sequence[Dict[str, Any]], room_tokens: int, llm: Any = None, *,
                 summarise: Optional[Callable[[str], str]] = None,
                 store: Optional[Dict[str, Any]] = None) -> Tuple[List[Dict[str, Any]], str]:
    """(the turns to send, how they were shortened: "" when untouched).

    Turns that fit in ``room_tokens`` come back as they are (the same list
    items). Otherwise the last turns are kept word for word (about
    :data:`KEEP_SHARE` of the room, starting at a writer's turn), and the
    oldest are summarised by ``summarise(prompt) -> str`` into the first
    kept turn; the summary is kept in ``store`` (``upto``, ``fp``, ``text``)
    and reused while the same turns are folded. With no ``summarise`` (or an
    empty answer) the oldest turns are left out. ``turns`` is never
    changed."""
    turns = list(turns or [])

    def size(ts) -> int:
        return sum(count(llm, str(t.get("content") or "")) + PER_MESSAGE for t in ts)

    if size(turns) <= room_tokens or not turns:
        return turns, ""
    keep_room = int(room_tokens * KEEP_SHARE)
    start = len(turns)
    used = 0
    while start > 0:
        n = count(llm, str(turns[start - 1].get("content") or "")) + PER_MESSAGE
        if used + n > keep_room and start < len(turns):
            break
        used += n
        start -= 1
    while start < len(turns) and turns[start].get("role") != "user":
        start += 1                          # begin at a writer's turn
    if start >= len(turns):                 # the last turn alone: keep it
        start = len(turns) - 1
    folded, kept = turns[:start], [dict(t) for t in turns[start:]]
    summary = ""
    if summarise is not None and folded:
        summary = _summary(folded, room_tokens - used, llm, summarise, store)
    if summary:
        lead = f"{SUMMARY_LEAD}\n{summary}"
        if kept[0].get("role") == "user":
            with_summary = [dict(kept[0], content=f"{lead}\n\n{kept[0].get('content', '')}")] \
                + kept[1:]
        else:                               # the summary as the writer's turn before it
            with_summary = [{"role": "user", "content": lead}] + kept
        if size(with_summary) <= room_tokens:
            return with_summary, f"the {len(folded)} earliest messages summarised"
    # no summary (or it did not fit): the oldest left out
    while len(kept) > 1 and size(kept) > room_tokens:
        kept.pop(0)
        while len(kept) > 1 and kept[0].get("role") != "user":
            kept.pop(0)
    dropped = len(turns) - len(kept)
    return kept, f"the {dropped} earliest messages left out"


def _summary(folded, room_left, llm, summarise, store) -> str:
    store = store if store is not None else {}
    fp = _fingerprint(folded)
    if store.get("fp") == fp and store.get("upto") == len(folded) and store.get("text"):
        return store["text"]
    prior, new = "", folded
    upto = int(store.get("upto") or 0)
    if store.get("text") and 0 < upto < len(folded) and \
            store.get("fp_upto") == _fingerprint(folded[:upto]):
        prior, new = store["text"], folded[upto:]
    try:
        got = summarise(summary_prompt(new, prior, max(200, room_left // 2), llm)) or ""
    except Exception:
        got = ""
    got = got.strip()
    if not got or got.startswith("Error generating text"):
        return ""
    store.update({"fp": fp, "upto": len(folded), "fp_upto": fp, "text": got})
    return got


# ── The last guard (generate_text) ───────────────────────────────────

@dataclass
class Guarded:
    """What the last guard lets through: the same request (``changed``
    False), a shortened one, or none (``refused`` holds a plain sentence)."""
    prompt: str
    system: Optional[str]
    history: List[Dict[str, Any]]
    max_tokens: int
    changed: bool = False
    refused: str = ""
    how: str = ""


def too_long_words(name: str, tokens: int, can: int) -> str:
    return (f"This request is too long for {name or 'the model'}: about {tokens:,} tokens, "
            f"and it can be sent about {can:,}. Ask about less of the text, or give the "
            "task a model with more room in Settings ▸ Task Routing.")


def guard(llm: Any, prompt: str, system: Optional[str], history: Optional[List[Dict[str, Any]]],
          max_tokens: int) -> Guarded:
    """Check a finished request against the model's known context.

    Nothing changes when the context is not known (a guess never refuses a
    request sent before) or the request fits. Too long: the earlier turns
    (the part every caller marks by passing them as history) are shortened,
    the oldest first; then the reply is lowered to what is left, not below
    :data:`MIN_REPLY`; then the request is refused with a plain sentence
    (never sent to be cut unseen)."""
    history = list(history or [])
    same = Guarded(prompt, system, history, int(max_tokens or 0))
    try:
        cap = _output_cap(llm)               # the longest reply (Settings ▸ Models)
        if cap and int(max_tokens or 0) > cap:
            max_tokens = cap
            same = Guarded(prompt, system, history, cap, changed=True,
                           how=f"the reply held to {cap:,} tokens (the model's limit)")
        ctx, _source, known = context_of(llm)
        if not known:
            return same
        reply = int(max_tokens or 0)
        thinking = thinks(llm, reply)
        limit = room(llm, reply, thinking)
        used = count_messages(llm, prompt, system, history)
        if used <= limit:
            return same
        out = Guarded(prompt, system, history, reply, changed=True)
        if history:
            rest = used - count_messages(llm, "", None, history) + PER_MESSAGE
            sent, how = compact_chat(history, max(0, limit - rest), llm)
            out.history, out.how = sent, how
            used = count_messages(llm, prompt, system, sent)
            if used <= limit:
                return out
        in_cap = _input_cap(llm)
        if in_cap and used > in_cap:         # a shorter reply would not make the input fit
            out.refused = too_long_words(getattr(llm, "model", "") or "", used, in_cap)
            return out
        left = ctx - used - (THINKING if thinking else 0) - ctx // HOLD_BACK
        if left >= min(reply, MIN_REPLY):
            out.max_tokens = left
            out.how = (out.how + "; " if out.how else "") + f"the reply held to {left:,} tokens"
            return out
        name = getattr(llm, "model", "") or ""
        out.refused = too_long_words(name, used, max(0, ctx - ctx // HOLD_BACK
                                                     - min(reply, MIN_REPLY)))
        return out
    except Exception:
        return same


# ── A server's "too long" ────────────────────────────────────────────

_TOO_LONG = re.compile(r"context|too long|exceed|maximum.{0,20}length|n_ctx|token limit",
                       re.I)
_NCTX = re.compile(r"(?:n_ctx|context(?: size| length| window)?|maximum context length)"
                   r"[^0-9]{0,40}?(\d{3,7})", re.I)


def is_too_long(error: Any) -> bool:
    """True when a server's refusal (a 400) says the request was too long."""
    if getattr(error, "kind", "") != "bad":
        return False
    words = f"{error} {getattr(error, 'body', '') or ''}"
    return bool(_TOO_LONG.search(words)) and bool(re.search(
        r"context|too long|exceed|length", words, re.I))


def figure_in(error: Any) -> int:
    """The context size a "too long" refusal names, or 0."""
    words = f"{getattr(error, 'body', '') or ''} {error}"
    m = re.search(r'"n_ctx"\s*:\s*(\d+)', words)
    if m:
        return _int(m.group(1))
    m = _NCTX.search(words)
    return _int(m.group(1)) if m else 0


def lower(llm: Any, tokens: int) -> int:
    """Correct a server model's context downward (kept in its setup, said in
    the A server… box). Returns the figure now used."""
    url = getattr(llm, "server_url", "") or ""
    name = getattr(llm, "model", "") or ""
    tokens = _int(tokens)
    if not url or not tokens:
        return 0
    try:
        from src.ai import server_profiles
        server_profiles.learn_model(url, name, context_found=tokens)
    except Exception:
        return 0
    return tokens


# ── What the card says ──────────────────────────────────────────────

_last = threading.local()


def note_read(read: str = "", left_out: Sequence[str] = ()) -> None:
    """Remember, for this thread, how the request just sent was fitted, for
    the result being made from its answer (:func:`take_note`)."""
    _last.note = {"read": read or "", "left_out": list(left_out or [])}


def take_note() -> Dict[str, Any]:
    """How the last request on this thread was fitted ({} when it fitted),
    forgotten once taken."""
    got = getattr(_last, "note", None) or {}
    _last.note = None
    return got if (got.get("read") or got.get("left_out")) else {}


# ── Numbered paragraphs (the Tests tab's readings) ───────────────────

#: "[1] …" and (X.3, finding B12) "[scene 1] …"
_NUMBERED = re.compile(r"^\[(?:scene )?(\d+)\] ", re.M)


def _numbered_run(text: str) -> Tuple[int, int]:
    """(start, end) of the longest run of consecutive "[n] …" lines in
    ``text``; (0, 0) when there is none."""
    best, best_len = (0, 0), 0
    run_start, run_len, pos, last_end = 0, 0, 0, 0
    for line in text.split("\n"):
        numbered = bool(_NUMBERED.match(line))
        if numbered or (run_len and line.strip()):     # a paragraph's own line breaks
            if run_len == 0:
                run_start = pos
            run_len += 1 if numbered else 0
            last_end = pos + len(line)
            if run_len > best_len:
                best, best_len = (run_start, last_end), run_len
            elif best[0] == run_start and run_len == best_len:
                best = (run_start, last_end)
        else:
            run_len = 0
        pos += len(line) + 1
    return best


def fit_numbered(llm: Any, system: str, user: str, max_tokens: int) -> Tuple[str, str]:
    """(the user prompt to send, how the passage was read: "" when whole).

    For a request that does not fit the model's context, the longest run of
    numbered paragraphs ("[1] …", or "[scene 1] …") in ``user`` is kept by
    its opening and close, the paragraphs keeping their numbers so the
    answer maps back, with one line saying how many were left out.
    Everything else in the prompt (the instructions, the format) is
    untouched. A request that fits is sent as it was. A context that is not
    known is sized by the careful figure (X.3; before, nothing was done)."""
    limit = room(llm, max_tokens)
    used = count_messages(llm, user, system, None)
    if used <= limit:
        return user, ""
    a, b = _numbered_run(user)
    if b <= a:
        return user, ""
    block = user[a:b]
    paras = [p.rstrip("\n") for p in re.split(r"(?m)^(?=\[(?:scene )?\d+\] )", block)
             if p.strip()]
    keep = max(0, count(llm, block) - (used - limit))
    head_budget, tail_budget = (keep * 3) // 4, keep // 4
    head, tail = [], []
    spent = 0
    for p in paras:
        n = count(llm, p) + 1
        if spent + n > head_budget:
            break
        head.append(p)
        spent += n
    spent = 0
    for p in reversed(paras[len(head):]):
        n = count(llm, p) + 1
        if spent + n > tail_budget:
            break
        tail.insert(0, p)
        spent += n
    left = len(paras) - len(head) - len(tail)
    if left <= 0 or not head:
        return user, ""
    total_words = _words(block)
    first_w, last_w = _words("\n".join(head)), _words("\n".join(tail))
    gap = f"[… {left} paragraphs left out here to fit the model …]"
    shorter = "\n".join(head + [gap] + tail)
    said = (f"read the first {first_w:,} and last {last_w:,} of {total_words:,} words"
            if tail else f"read the first {first_w:,} of {total_words:,} words")
    return user[:a] + shorter + user[b:], said


# ── A part with a size of its own (the letter's outline) ─────────────

def shrink_size(llm: Any, build: Callable[[int], str], system: Optional[str], start: int,
                reply_tokens: int, least: int = 500,
                actual: Optional[int] = None) -> Tuple[str, int]:
    """(prompt, size): ``build(start)`` when it fits the model's context,
    else built again at a smaller size (characters, words, items: whatever
    ``build`` takes) until it fits or reaches ``least``. ``actual`` is the
    part's whole size, when smaller than ``start`` (the shrinking starts
    from what is really there). A context that is not known is sized by
    the careful figure (X.3; before, nothing was done)."""
    prompt = build(start)
    limit = room(llm, reply_tokens)
    size = min(start, actual) if actual else start
    for _ in range(8):
        used = count_messages(llm, prompt, system, None)
        if used <= limit or size <= least:
            break
        size = max(least, int(size * limit / used * 0.95))
        prompt = build(size)
    return prompt, size
