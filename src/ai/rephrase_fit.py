"""The Rephrase window's requests, fitted to the model (piece X.9, B7).

Before X.9 the window asked 800 tokens for all its options whatever the
passage's length; its on-device path did not pass the last guard
(``context_budget.guard``), and the PyTorch path cut the prompt at 2,048
tokens whatever the model.

Here:

- the reply is ``Reply(words = the passage's words x the options asked
  for)`` through ``request_budget.plan``; a request that fits with the old
  800 is asked for with 800 or the need, whichever is more;
- when even the model's whole reply is not enough for every option, the
  options are asked for one a request, each reply headed with its own
  OPTION line, and joined in order for the window's reader;
- on device the request passes the guard like every other (a stand-in
  carries the model's name and its loaded tokenizer), and the PyTorch
  path's cut is the model's own room (:func:`input_room`).

S.7 (20 Dec): the prompt too. It comes in parts (``rephrase_prompt``); on a
model with no room for all of them the least important are given up, so the
window answers on 4,096 tokens, and it says what was left out.

No Qt here.
"""

from __future__ import annotations

from typing import Any, Callable, List, Optional, Sequence

from src.ai import context_budget as cb
from src.ai import request_budget as rb

TASK = "rephrase window"
WANT = 800                   # the reply asked for before X.9
EXPLAIN = 40                 # one option's heading and explanation line
OLD_CUT = 2048               # the PyTorch path's cut before X.9


class OnDevice:
    """The on-device model as the budget and the guard read a model: its
    name and, once loaded, its tokenizer. Never loads anything."""

    def __init__(self, agent: Any) -> None:
        mlx = False
        try:
            from src.ai.rephrasing_agent import _MLX_AVAILABLE, can_use_mlx
            mlx = bool(_MLX_AVAILABLE and can_use_mlx())
        except Exception:
            pass
        self.provider = "mlx_local" if mlx else "huggingface_local"
        self.model = getattr(agent, "local_model_id", "") or ""
        tok = getattr(agent, "_local_tokenizer", None)
        self._hf_tokenizer = tok if tok is not None and callable(getattr(tok, "encode", None)) \
            else None
        self._mlx_tokenizer = None
        self.context_tokens = int(getattr(agent, "context_tokens", 0) or 0)   # a test's own
        self.output_tokens = int(getattr(agent, "output_tokens", 0) or 0)     # a test's own


def model_of(agent: Any) -> Any:
    """The model the agent's requests go to: its client, or the on-device
    stand-in."""
    if getattr(agent, "use_local_model", False):
        return OnDevice(agent)
    return getattr(agent, "llm", None)


def reply_for(words: int, options: int) -> rb.Reply:
    n = max(1, int(options or 1))
    return rb.Reply(words=max(1, int(words or 0)) * n, format=EXPLAIN * n)


def reply_tokens(llm: Any, prompt: str, system: str, words: int, options: int) -> rb.Budget:
    """The plan for one request asking for ``options`` versions of a
    passage of ``words``; ``reply_tokens`` is what to ask for (the old 800
    when that is more and fits)."""
    budget = rb.plan(llm, TASK, reply_for(words, options))
    try:
        if WANT > budget.reply_tokens:
            held = min(WANT, rb.output_limit(llm) or WANT, max(1, budget.context // 2))
            if held > budget.reply_tokens and \
                    cb.count_messages(llm, prompt, system, None) <= cb.room(llm, held):
                budget.reply_tokens, budget.enough = held, True
    except Exception:
        pass
    return budget


def one_option(prompt: str, i: int, n: int, style: Any) -> str:
    name = getattr(style, "value", style) or ""
    return (prompt + f"\n\nTHIS REPLY: write only OPTION {i + 1} ({name}) of the {n}, "
            "in the format above, and nothing else.\n")


def ask(agent: Any, prompt: str, styles: Sequence[Any], text: str, temperature: float,
        system: str = "") -> str:
    """The window's request (and its retries), sent as :mod:`this module
    <src.ai.rephrase_fit>` says. ``text`` is the passage rephrased.
    Raises as the agent's own calls did (no model; on device, a request the
    guard will not send)."""
    llm = model_of(agent)
    system = system or getattr(agent, "REPHRASE_SYSTEM", "") or ""
    words = len((text or "").split())
    styles = list(styles or [None])
    send = _sender(agent, llm, system)
    budget = reply_tokens(llm, prompt, system, words, len(styles))
    if budget.enough or len(styles) == 1:
        whole, fits = fit_prompt(agent, llm, prompt, system, budget.reply_tokens)
        if fits or len(styles) == 1:
            return send(whole, budget.reply_tokens, temperature)
    print(f"[rephrase] {len(styles)} options do not fit one reply on this model; "
          "asking one option a request")
    got: List[str] = []
    first_error = ""
    for i, style in enumerate(styles):
        p = one_option(prompt, i, len(styles), style)
        one = reply_tokens(llm, p, system, words, 1)
        p, _fits = fit_prompt(agent, llm, p, system, one.reply_tokens)
        try:
            out = send(p, one.reply_tokens, temperature) or ""
        except Exception as e:                              # noqa: BLE001
            if not got and i == len(styles) - 1:
                raise
            first_error = first_error or str(e)
            continue
        if out.startswith("Error generating text"):
            first_error = first_error or out
            continue
        got.append(out.strip())
    if not got:
        return first_error or ""
    return "\n\n".join(got)


def fit_prompt(agent: Any, llm: Any, prompt: str, system: str, reply: int):
    """(``prompt`` within the model's room for a reply of ``reply``, does it
    fit). S.7: the parts that matter least are given up first
    (``rephrase_prompt.fitted``), and named in ``agent.left_out`` for the
    window. A request that fits, and any on a model whose context is not
    known (the guard never refuses on a guess), is sent as it is."""
    try:
        if not cb.context_of(llm)[2]:
            return prompt, True
        room = cb.room(llm, reply)
        if cb.count_messages(llm, prompt, system, None) <= room:
            return prompt, True
        from src.ai import rephrase_prompt
        rest = cb.count_messages(llm, "", system, None)
        got, left = rephrase_prompt.fitted(llm, prompt, room - rest)
        if left:
            print(f"[rephrase] left out to fit the model: {'; '.join(left)}")
            agent.left_out = list(dict.fromkeys([*(getattr(agent, "left_out", None) or []),
                                                 *left]))
        return got, cb.count_messages(llm, got, system, None) <= room
    except Exception as e:                                  # noqa: BLE001
        print(f"[rephrase] not fitted: {e}")
        return prompt, True


def left_out_line(agent: Any) -> str:
    """"Left out to fit the model: …" for the window ("" when nothing)."""
    left = getattr(agent, "left_out", None) or []
    return f"Left out to fit the model: {'; '.join(left)}." if left else ""


def _sender(agent: Any, llm: Any, system: str) -> Callable[[str, int, float], str]:
    if getattr(agent, "use_local_model", False):
        def local(p: str, tokens: int, temperature: float) -> str:
            fitted = cb.guard(llm, p, system, None, tokens)
            if fitted.refused:
                raise RuntimeError(fitted.refused)
            return agent._generate_local(p, max_tokens=fitted.max_tokens)
        return local
    if llm is None:
        raise ValueError("No LLM client configured. Enable local model or provide LLM client.")

    def online(p: str, tokens: int, temperature: float) -> str:
        return llm.generate_text(p, system, max_tokens=tokens, temperature=temperature)
    return online


def input_room(agent: Any, reply_tokens: int = WANT) -> int:
    """Prompt tokens the PyTorch path may keep: the on-device model's own
    room for a reply of ``reply_tokens``; the old 2,048 when its context is
    not known."""
    try:
        llm = OnDevice(agent)
        _ctx, _source, known = cb.context_of(llm)
        if not known:
            return OLD_CUT
        return max(OLD_CUT // 4, cb.room(llm, reply_tokens))
    except Exception:
        return OLD_CUT


# ── X.12 (P11): what was found, under headings of its own ───────────────

#: A block of material the window adds to the writer's scene line.
THESAURUS_HEAD = "=== THESAURUS (word options to draw on, not instructions) ==="
WORLD_HEAD = "=== WORLDBUILDING REFERENCE (from your world; not part of the passage) ==="
_MARK = "\n\n=== "


def scene_and_found(scene: str, thesaurus: str = "", world: str = "") -> str:
    """The window's scene text with the thesaurus entry and the found world
    context. With the mend ``rephrase_heads`` on, each under a heading that
    says what it is (:func:`scene_line` keeps them out of "Scene:"); else
    joined to the scene as before X.12."""
    from src.ai import prompt_mends as pm
    if not pm.on("rephrase_heads"):
        out = scene
        if thesaurus:
            out = f"{out}\n{thesaurus}" if out else thesaurus
        if world:
            out = (f"{out}\nWORLDBUILDING CONTEXT:\n{world}" if out
                   else f"WORLDBUILDING CONTEXT:\n{world}")
        return out
    out = (scene or "").strip()
    for head, text in ((THESAURUS_HEAD, thesaurus), (WORLD_HEAD, world)):
        if (text or "").strip():
            out += f"{_MARK}{head[4:]}\n{text.strip()}"
    return out


def scene_line(scene: str) -> str:
    """The prompt's scene lines: "Scene: …" for the writer's own words, and
    the found blocks under their own headings after it."""
    from src.ai import prompt_mends as pm
    if not pm.on("rephrase_heads") or _MARK not in "\n\n" + (scene or ""):
        return f"Scene: {scene}"
    text = "\n\n" + scene
    own, _, rest = text.partition(_MARK)
    own = own.strip()
    found = "=== " + rest
    return f"Scene: {own}\n{found}" if own else found
