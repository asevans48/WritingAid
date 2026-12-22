"""A conversation about a passage and its rewrites.

Suggestions and Rephrase start as before — a first set of rewrites (and,
for Suggestions, a critique). After that the writer talks: asks why
("why is [2] out of order?"), gives direction ("darker, and keep Tobin
rambling"), or asks for edits ("combine 1 and 3"). Each turn the model
answers briefly and, only when the writer asked for changes, writes new
versions. New versions go through the same quality checks as the first
ones (one retry for serious problems) before the writer sees them.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Callable, List, Optional, Sequence, Tuple

MAX_TURNS = 8               # earlier turns kept in the prompt
MAX_TURN_CHARS = 700
MAX_VERSIONS_SHOWN = 6
MAX_NEW_VERSIONS = 3


@dataclass
class ChatTurn:
    role: str               # "author" | "editor"
    text: str


@dataclass
class ChatResult:
    reply: str
    versions: List[Any] = field(default_factory=list)    # passage_critique.Suggestion


def _clip(text: str, n: int) -> str:
    text = (text or "").strip()
    return text if len(text) <= n else text[:n - 1] + "…"


def build_chat_parts(context: Sequence[Tuple[str, str]], passage: str,
                     versions: Sequence[Tuple[str, str]], turns: Sequence[ChatTurn],
                     message: str, rules: str = "", first: int = 0) -> List[Any]:
    """The turn's request as ranked parts (X.9, B13): the scene and the
    other context may shorten (their openings kept), then the conversation
    (its end kept); the passage, the versions, the message and the
    instructions are never cut. ``first``: versions before it are left out
    (the oldest first), each keeping its number."""
    from src.ai.context_budget import KNOWN, NEVER, WIDER, Part
    parts = [Part(f"context {i}", f"=== {title} ===\n{body.strip()}", WIDER, label=title,
                  keep="start")
             for i, (title, body) in enumerate(context) if body and body.strip()]
    parts.append(Part("passage", f"=== THE AUTHOR'S PASSAGE ===\n{passage.strip()}", NEVER))
    if versions:
        shown = list(versions)[:MAX_VERSIONS_SHOWN]
        kept = [(i, v) for i, v in enumerate(shown, 1) if i > first]
        if kept:
            parts.append(Part(
                "versions",
                "=== VERSIONS ON THE TABLE (the author refers to these by number) ===\n"
                + "\n\n".join(f"[{i}]{f' ({label})' if label else ''} {text.strip()}"
                                for i, (label, text) in kept), NEVER))
    if turns:
        recent = list(turns)[-MAX_TURNS:]
        parts.append(Part("conversation", "=== THE CONVERSATION SO FAR ===\n" + "\n".join(
            f"{'AUTHOR' if t.role == 'author' else 'EDITOR'}: {_clip(t.text, MAX_TURN_CHARS)}"
            for t in recent), KNOWN, label="the conversation so far", keep="end"))
    parts.append(Part("message", f"=== THE AUTHOR NOW SAYS ===\n{message.strip()}", NEVER))
    parts.append(Part("format",
        "Reply as the editor, conversationally, in two to five sentences that answer exactly "
        "what the author said. Refer to versions by their number. If the author asks for a "
        "change, new wording or another option — or a new version is the clearest answer — "
        "add one to three COMPLETE versions of the passage after your reply, each as:\n\n"
        "VERSION 1 (a few words on the approach):\n<the whole rewritten passage>\n"
        "WHY: <one sentence>\n\n"
        "If they only asked a question or wanted your opinion, just answer — no versions. "
        "Build on what the author has said throughout the conversation."
        + (f"\n\n{rules.strip()}" if rules.strip() else ""), NEVER))
    return parts


def build_chat_prompt(context: Sequence[Tuple[str, str]], passage: str,
                      versions: Sequence[Tuple[str, str]], turns: Sequence[ChatTurn],
                      message: str, rules: str = "") -> str:
    from src.ai.request_fit import text_of
    return text_of(build_chat_parts(context, passage, versions, turns, message, rules))


WANT = 1500                 # the reply asked for before X.9


def fitted_prompt(llm: Any, system: str, context: Sequence[Tuple[str, str]], passage: str,
                  versions: Sequence[Tuple[str, str]], turns: Sequence[ChatTurn],
                  message: str, rules: str = "") -> Tuple[str, int]:
    """(the prompt, the reply to ask for), fitted to ``llm`` (X.9). The same
    prompt and 1,500 when it fits; else the context and the conversation
    shorten, then the oldest versions are left out, the newest kept."""
    from src.ai import request_budget as rb
    from src.ai.request_fit import shape
    reply = rb.Reply(words=len((passage or "").split()) + 100, format=40)
    shown = min(len(versions or []), MAX_VERSIONS_SHOWN)
    shaped = None
    for first in range(0, max(1, shown)):
        shaped = shape(llm, "rephrase: chat turn", reply,
                       build_chat_parts(context, passage, versions, turns, message, rules, first),
                       system=system, want=WANT)
        if shaped.fits:
            if first:
                print(f"[chat] versions 1 to {first} left out to fit the model")
            break
    return shaped.prompt, shaped.max_tokens


def parse_chat_reply(raw: str) -> ChatResult:
    """The editor's words, and any versions after them."""
    from src.ai.output_sanitizer import strip_meta_tokens, strip_passage_markers
    from src.ai.passage_critique import _SUGGESTION_RX, parse_critique
    text = strip_meta_tokens(raw or "")
    first = _SUGGESTION_RX.search(text)
    reply = text[:first.start()] if first else text
    reply = re.sub(r"^\s*(?:\*\*)?(?:editor|assistant|reply)(?:\*\*)?\s*:\s*", "", reply.strip(),
                   flags=re.I)
    reply = strip_passage_markers(reply).strip()
    versions = parse_critique(text[first.start():]).suggestions if first else []
    return ChatResult(reply=reply, versions=versions[:MAX_NEW_VERSIONS])


def chat_turn(llm: Any, *, system: str, context: Sequence[Tuple[str, str]], passage: str,
              versions: Sequence[Tuple[str, str]], turns: Sequence[ChatTurn], message: str,
              check: Optional[Callable[[List[Any]], List[Any]]] = None,
              rules: str = "", job: str = "", project: Any = None) -> ChatResult:
    """One exchange. ``check(versions)`` returns a ``RewriteCheck`` per
    version (and may tidy them in place); versions with serious problems
    get one retry, and each keeps its notes. ``job``: the bank's name for
    ``system`` (S.21: read from the bank, with the rules for a rewrite once,
    while ``rules_rewording`` is on; none, or the switch off: as given)."""
    from src.ai import rewording_kind
    system = rewording_kind.chat_system(job, system, llm, project)
    prompt, tokens = fitted_prompt(llm, system, context, passage, versions, turns, message,
                                   rules)
    result = parse_chat_reply(llm.generate_text(prompt, system, max_tokens=tokens,
                                                temperature=0.7))
    if not result.versions or check is None:
        if not result.reply and not result.versions:
            result.reply = "(The model didn't reply — try rephrasing your message.)"
        return result
    checks = check(result.versions)
    failed = [(v, c) for v, c in zip(result.versions, checks) if not c.ok]
    if failed:
        problems = "\n".join(f"- Your version {result.versions.index(v) + 1} "
                             f"{'; '.join(c.serious)}" for v, c in failed)
        retry = (prompt + "\n\nSOME OF YOUR VERSIONS WERE REJECTED:\n" + problems
                 + f"\nWrite {len(failed)} replacement version(s) that fix this, in the same "
                   "format (VERSION n (approach): … WHY: …), with no other text.")
        try:
            fresh = parse_chat_reply(llm.generate_text(retry, system, max_tokens=1200,
                                                       temperature=0.7)).versions
            fresh_checks = check(fresh) if fresh else []
            spare = sorted(zip(fresh, fresh_checks), key=lambda vc: vc[1].rank())
            for i, c in enumerate(checks):
                if not c.ok and spare and spare[0][1].rank() < c.rank():
                    result.versions[i], checks[i] = spare.pop(0)
        except Exception as e:
            print(f"[chat] retry failed: {e}")
    for v, c in zip(result.versions, checks):
        v.notes, v.voice_fit = c.notes, c.voice_fit
    from src.ai.rewrite_quality import best_first
    result.versions = [result.versions[i] for i in best_first(result.versions, checks)]
    if not result.reply:
        result.reply = f"Here {'is a new version' if len(result.versions) == 1 else 'are new versions'}."
    return result
