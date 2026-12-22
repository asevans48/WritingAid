"""Title variants and fit to length on screen (piece G.11): call lines for
the package view (Publish ▸ Publishing ▸ 📦 Video / Podcast / Article
package).

Under the package's text box and its buttons, for one part (a video, an episode, an
article), a few lines and links (no button, no new screen):

* **Which to use** (the article's Headline and Standfirst, a video's Title
  options and Thumbnail text, an episode's title): each variant in the
  text box, with ✓ on the one to use (**Use this** marks another), its
  length against the usual limit ("58 of about 60 characters") and **does
  the piece deliver it?** (its main words in the opening, only later, or
  not at all; a number against the text's list: "“seven mistakes”: the
  script lists five"; no model, ``title_variants``). For a title, **Use as
  the title** renames the part through the tree's own rename (with its
  Undo); nothing else changes the title. With a model set up, **Ask the
  model whether it delivers each** adds the model's view per variant,
  marked as the model's, a note, with **Right** · **Not right** (M.2).
* **Fit to length**: when the part is over its target (F.3), "about 27
  min, 2 min over your target of 18–25 min · **Where to cut**", which opens
  the sections in order with their words or minutes, the longest marked,
  and **Tighten in Improve ↗** on each: the part opens in Write and the
  Improve window opens on that section. Nothing is cut for the writer.

A Novel's package never shows any of it (its documents are not media
documents).
"""

from __future__ import annotations

import html
from typing import Any, Dict, Optional, Tuple

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtWidgets import QLabel, QVBoxLayout, QWidget

from src.ai import article_package as ap
from src.ai import media_package as mp
from src.data import fit_length
from src.data import submission_store as store
from src.data import title_variants as tv
from src.ui import article_drafts_ui
from src.ui.ui_kit import PALETTE

TOOL = "Fit to length"
ANOTHER_STANDFIRST = ("[Another standfirst: a sentence or two under the headline. ✓ Use this "
                      "marks the one the export prints]")
FOCUS = ("Tighten this section: the same content in fewer words (the {what} is over its "
         "target length). Cut nothing the reader needs.")


def docs(view: Any, base: Tuple[str, ...]) -> Tuple[str, ...]:
    """The package's documents: an article's Headline first (G.11)."""
    try:
        if base and base[0] == ap.STANDFIRST and mp.package_kind(view.project) in ap.KINDS:
            return (ap.HEADLINE,) + tuple(base)
    except Exception as e:
        print(f"[title variants] {e}")
    return tuple(base)


def _esc(t: str) -> str:
    return html.escape(t or "", quote=False)


def _soft(t: str) -> str:
    return f"<span style='color:{PALETTE['ink_soft']}'>{t}</span>"


def _faint(t: str) -> str:
    return f"<span style='color:{PALETTE['ink_faint']}'>{t}</span>"


def _label() -> QLabel:
    lab = QLabel()
    lab.setTextFormat(Qt.TextFormat.RichText)
    lab.setWordWrap(True)
    lab.setTextInteractionFlags(Qt.TextInteractionFlag.LinksAccessibleByMouse
                                | Qt.TextInteractionFlag.LinksAccessibleByKeyboard)
    lab.setProperty("kind_words_skip", True)         # built with the kind's words already
    return lab


class VariantsPart(QWidget):
    """The lines under the package's text box."""

    REFRESH_MS = 600

    def __init__(self, view: Any):
        super().__init__(view)
        self.view = view
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(4)
        self.variants = _label()
        self.variants.linkActivated.connect(self._link)
        lay.addWidget(self.variants)
        self.fit = _label()
        self.fit.linkActivated.connect(self._link)
        lay.addWidget(self.fit)
        self.cut_open = False
        self.busy = False
        self._task = None
        # The model's view, in memory only: {(project id, scope, doc): {"model", "answers"}}
        self.model_said: Dict[tuple, Dict[str, Any]] = {}
        self.said: Dict[tuple, str] = {}               # what the writer answered
        self._shown_variants: list = []
        self._shown_sections: list = []
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(self.REFRESH_MS)
        self._timer.timeout.connect(self.refresh)
        view.editor.textChanged.connect(self._typed)
        self.setVisible(False)

    # ── What is shown ───────────────────────────────────────────────

    def _typed(self) -> None:
        if not getattr(self.view, "_loading", False) and self.isVisible():
            self._timer.start()

    def _key(self) -> tuple:
        v = self.view
        return (id(v.project), v.scope, v.kind)

    def refresh(self) -> None:
        try:
            self._refresh()
        except Exception as e:                    # a line never breaks the package
            print(f"[title variants] {e}")
            self._fit_editor(False)
            self.setVisible(False)

    def _refresh(self) -> None:
        v = self.view
        self._timer.stop()
        project = v.project
        on = project is not None and mp.is_media(v.kind) and bool(v.scope)
        if not on:
            self._fit_editor(False)
            self.setVisible(False)
            return
        from src.models import project_kind as pk
        p = mp.part(project, v.scope)
        with pk.as_manuscript(project, p.ms_scope):
            words = self._variants_html(p) if tv.is_variant_doc(v.kind) else ""
            fit = self._fit_html(p)
        self.variants.setText(words)
        self.variants.setVisible(bool(words))
        self.fit.setText(fit)
        self.fit.setVisible(bool(fit))
        self.setVisible(bool(words or fit))
        self._fit_editor(bool(words))

    def _fit_editor(self, short: bool) -> None:
        """Variants are a few short lines: the text box keeps to its smallest
        height so the lines under it are in view (back to growing after)."""
        ed = self.view.editor
        ed.setMaximumHeight(ed.minimumHeight() if short else 16777215)

    def _variants_html(self, p: Any) -> str:
        v = self.view
        doc, project = v.kind, v.project
        text = v.editor.toPlainText()
        entry = store.document(project, v.scope, doc)
        vs = tv.variants(doc, text, entry)
        self._shown_variants = list(vs)
        what = mp._what(p)
        src = mp.made_from(project)
        exported = doc in (ap.HEADLINE, ap.STANDFIRST)
        if not vs:
            return _faint(f"Write a {mp.label(doc).lower()} above: "
                          + ("one a paragraph." if doc == ap.STANDFIRST else "one a line."))
        use = tv.chosen_index(doc, text, entry)
        from src.data import runtime
        timed = runtime.timed(project)
        heard = mp.spoken(p) if timed else p.text
        said = self.model_said.get(self._key()) or {}
        answers = said.get("answers") or {}
        model = said.get("model") or ""
        title = p.title if p.title and p.title != "[Title]" else ""
        rows = [f"<b>Which to use</b> "
                + _soft("(✓ is the one " + ("the export prints" if exported else "you mean to use")
                        + f"; {_esc(tv.LIMITS[doc][3])})")]
        for i, var in enumerate(vs):
            head = f"{'✓ ' if i == use else ''}<b>{i + 1}.</b> {_esc(var)}"
            links = [] if i == use else [f"<a href='use:{i}'>Use this</a>"]
            if doc in tv.TITLES and not p.whole and var != title:
                links.append(f"<a href='title:{i}'>Use as the title</a>")
            if links:
                head += " · " + " · ".join(links)
            facts = [tv.length_line(doc, var)]
            if p.text.strip():
                line = tv.deliver(project, var, p.text, heard=heard, timed=timed,
                                  made_from=src).line(src)
                if line:
                    facts.append(line)
            row = head + "<br>" + _soft(_esc(" · ".join(facts)))
            extra = article_drafts_ui.row_extra(self, doc, var, p.text)     # Z.8
            if extra:
                row += "<br>" + _soft(extra)
            got = answers.get(var)
            if got:
                row += "<br>" + self._model_line(i, var, got, model)
            rows.append(row)
        tail = []
        if doc == ap.STANDFIRST:
            tail.append("<a href='more'>＋ Another standfirst</a>")
        elif len(vs) < 2:
            tail.append(_faint("Type another on a new line to compare them."))
        if p.text.strip():
            from src.ui import submission_package_view as spv
            if self.busy:
                tail.append(_faint("Asking the model…"))
            elif spv.ai_available():
                tail.append(f"<a href='ask'>Ask the model whether the {_esc(what)} delivers "
                            f"each</a>")
        suggest = article_drafts_ui.tail(self, doc) if p.text.strip() else ""    # Z.8
        if suggest:
            tail.append(suggest if "href" in suggest else _faint(suggest))
        if tail:
            rows.append(" · ".join(tail))
        return "<br><br>".join(rows[:1]) + "<br>" + "<br><br>".join(rows[1:])

    def _model_line(self, i: int, var: str, got: Tuple[str, str], model: str) -> str:
        from src.data import answer_scores
        verdict, why = got
        words = {"yes": "yes", "partly": "partly", "no": "no"}.get(verdict, verdict)
        issue = verdict != "yes" and answer_scores.model_is_issue(self.view.project, tv.NOTE,
                                                                 model)
        line = (f"{'⚠ ' if issue else ''}The model ({_esc(model)})"
                + ("" if issue else ", a note") + f": {words}" + (f" — {_esc(why)}" if why else ""))
        if verdict != "yes":
            key = (self._key(), var)
            if key in self.said:
                line += _faint(f" · you said {'right' if self.said[key] == 'right' else 'not right'}")
            else:
                line += (f" · <a href='score:{i}:right'>Right</a> · "
                         f"<a href='score:{i}:wrong'>Not right</a>")
        return _soft(line)

    def _fit_html(self, p: Any) -> str:
        if p.whole or p.chapter is None:
            return ""
        project = self.view.project
        text = self._live_text(p)
        over = fit_length.over(project, text)
        if not over:
            self._shown_sections = []
            return ""
        what = mp._what(p)
        rows = [f"<b>Length</b>: {_esc(over)} for each {_esc(what)}. "
                + (f"<a href='cut'>Where to cut ▴</a>" if self.cut_open
                   else f"<a href='cut'>Where to cut ▾</a>")]
        if self.cut_open:
            secs = fit_length.sections(project, text)
            self._shown_sections = [(s.number, s.title) for s in secs]
            for s in secs:
                line = f"{s.number}. {_esc(s.title)} — {_esc(s.size(project))}"
                if s.longest:
                    line += (f" · <b>longest</b>" + (f" ({s.times:.1f} × the others)"
                                                     if s.times >= fit_length.LONG else ""))
                line += f" · <a href='tighten:{s.number - 1}'>Tighten in Improve ↗</a>"
                rows.append(line)
            rows.append(_faint(f"Nothing is cut for you: Tighten opens the {_esc(what)} in "
                               "Write and the Improve window on that section; you accept "
                               "each change."))
        return "<br>".join(rows)

    def _live_text(self, p: Any) -> str:
        """The part's text, as typed in Write when it is open there."""
        try:
            from src.ui.analysis_menu import main_window_of
            mw = main_window_of(self.view)
            ce = getattr(getattr(mw, "manuscript_editor", None), "current_chapter_editor", None)
            if ce is not None and getattr(getattr(ce, "chapter", None), "id", None) == p.chapter.id:
                return ce.editor.toPlainText()
        except Exception:
            pass
        return p.text

    # ── The links ───────────────────────────────────────────────────

    def _link(self, url: str) -> None:
        try:
            kind, _, arg = url.partition(":")
            if kind == "use":
                self.use(int(arg))
            elif kind == "title":
                self.use_as_title(int(arg))
            elif kind == "more":
                self.another()
            elif kind == "ask":
                self.ask_model()
            elif kind == "suggest":                                         # Z.8
                article_drafts_ui.suggest(self)
            elif kind == "score":
                i, said = arg.split(":")
                self.score(int(i), said)
            elif kind == "cut":
                self.cut_open = not self.cut_open
                self.refresh()
            elif kind == "tighten":
                tighten(self, int(arg))
        except Exception as e:                    # an exception escaping a Qt slot aborts
            print(f"[title variants] {url}: {e}")

    def use(self, index: int) -> bool:
        """Mark the ``index``-th variant as the one to use (stored)."""
        v = self.view
        if v.project is None:
            return False
        v._timer.stop()
        text = v.editor.toPlainText()
        vs = tv.variants(v.kind, text)
        if 0 <= index < len(vs):
            article_drafts_ui.used(self, vs[index])                         # Z.8
        ok = store.set_use(v.project, v.scope, v.kind, tv.use_value(v.kind, text, index),
                           text=text if text != store.text(v.project, v.scope, v.kind) else None)
        self.refresh()
        v._show_status(store.document(v.project, v.scope, v.kind))
        return ok

    def another(self) -> bool:
        """＋ Another standfirst: variants on (the one shown stays the one to
        use), a new paragraph to fill in, its prompt chosen."""
        v = self.view
        if v.project is None or v.kind != ap.STANDFIRST:
            return False
        v._timer.stop()
        text = v.editor.toPlainText()
        entry = store.document(v.project, v.scope, v.kind)
        use = entry.get("use") if isinstance(entry.get("use"), dict) else \
            tv.use_value(v.kind, text, 0)
        new = text.rstrip() + ("\n\n" if text.strip() else "") + ANOTHER_STANDFIRST
        store.set_use(v.project, v.scope, v.kind, use, text=new)
        v._load_text()
        from PyQt6.QtGui import QTextCursor
        at = v.editor.toPlainText().rfind(ANOTHER_STANDFIRST)
        if at >= 0:
            cur = QTextCursor(v.editor.document())
            cur.setPosition(at)
            cur.setPosition(at + len(ANOTHER_STANDFIRST), QTextCursor.MoveMode.KeepAnchor)
            v.editor.setTextCursor(cur)
            v.editor.setFocus()
        self.refresh()
        return True

    def use_as_title(self, index: int, main_window: Any = None) -> bool:
        """Rename the part to the variant, through the tree's rename (its
        Undo is the status bar's)."""
        from src.ui import notify
        v = self.view
        if not 0 <= index < len(self._shown_variants) or v.project is None:
            return False
        p = mp.part(v.project, v.scope)
        if p.chapter is None:
            return False
        new = " ".join(ap.strip_prompts(self._shown_variants[index]).split())
        if main_window is None:
            from src.ui.analysis_menu import main_window_of
            main_window = main_window_of(v)
        tree = getattr(getattr(main_window, "manuscript_editor", None), "manuscript_tree", None)
        if tree is None or not new:
            notify.notice(v, "Use as the title", "The title could not be changed here: rename "
                          "it in Write's list instead.")
            return False
        v.flush()
        ok = tree.rename_chapter(p.ms_scope, p.chapter.id, new)
        if ok:
            v._sync_kind(keep_part=True)
            v.show_document(v.kind)
        return ok

    # ── The model's view ────────────────────────────────────────────

    def ask_model(self) -> bool:
        v = self.view
        if self.busy or v.project is None or not self._shown_variants:
            return False
        project, scope, doc = v.project, v.scope, v.kind
        key = self._key()
        variants = list(self._shown_variants)
        p = mp.part(project, scope)
        from src.data import runtime
        from src.models import project_kind as pk
        with pk.as_manuscript(project, p.ms_scope):
            heard = mp.spoken(p) if runtime.timed(project) else p.text
            what = mp._what(p)

        def work():
            return ask(variants, heard, what)

        def done(result, error):
            self.busy = False
            if sip_gone(self):
                return
            if error or not result:
                v._show_status(store.document(v.project, v.scope, v.kind) if v.project else {},
                               f"The model couldn't answer ({error or 'no reply'}); the scan "
                               "is unchanged.")
            else:
                self.model_said[key] = {"model": result["model"], "answers": {
                    variants[i]: a for i, a in result["answers"].items() if i < len(variants)}}
            if self._key() == key:
                self.refresh()

        self.busy = True
        self.refresh()
        from src.ui.background import run_background
        self._task = run_background(work, done, owner=self, label="title variants")
        return True

    def score(self, index: int, said: str) -> bool:
        """Right · Not right on the model's note (M.2)."""
        from src.data import answer_scores
        from src.data import check_outcomes as co
        v = self.view
        if not 0 <= index < len(self._shown_variants) or v.project is None:
            return False
        var = self._shown_variants[index]
        key = (self._key(), var)
        model = (self.model_said.get(self._key()) or {}).get("model") or ""
        if key in self.said or not model:
            return False
        p = mp.part(v.project, v.scope)
        ok = co.record(v.project, answer_scores.model_check(tv.NOTE, model),
                       co.ACCEPTED if said == "right" else co.NOT_A_PROBLEM,
                       kind=co.kind_now(v.project, p.ms_scope))
        if ok:
            self.said[key] = said
            self.refresh()
        return ok


def sip_gone(widget: Any) -> bool:
    try:
        from PyQt6 import sip
        return sip.isdeleted(widget)
    except Exception:
        return False


def ask(variants: list, heard: str, what: str) -> Dict[str, Any]:
    """Worker-thread work: the critique model's view of each variant (the
    model the writer chose for critiques, rule 2). Only the part's own text
    and the variants are sent."""
    from src.ai import submission_package as sp
    from src.ai import task_llm
    from src.data import answer_scores
    llm = task_llm.build_critique_llm()
    if llm is None:
        raise RuntimeError("no model is set up")
    prompt = tv.model_prompt(what, variants, heard, sp._is_local(llm))
    reply = sp.generate(llm, prompt, tv.MAX_TOKENS, system=tv.SYSTEM)
    answers = tv.parse_model(reply, len(variants))
    if not answers:
        raise RuntimeError("the model's reply could not be read")
    return {"model": answer_scores.model_name(llm) or str(getattr(llm, "model", "") or "model"),
            "answers": answers}


def tighten(part: VariantsPart, index: int, main_window: Any = None) -> bool:
    """Open the part in Write and the Improve window on the ``index``-th
    section shown. Nothing changes unless the writer accepts a version."""
    from src.ui import notify
    v = part.view
    if not 0 <= index < len(part._shown_sections) or v.project is None:
        return False
    number, title = part._shown_sections[index]
    p = mp.part(v.project, v.scope)
    what = mp._what(p)
    if p.chapter is None:
        return False
    if main_window is None:
        from src.ui.analysis_menu import main_window_of
        main_window = main_window_of(v)
    me = getattr(main_window, "manuscript_editor", None)
    if me is None:
        notify.notice(v, TOOL, f"Open the {what} in Write first: Improve works there.")
        return False
    try:
        from src.ui import screen_groups
        screen_groups.show(main_window, me)
    except Exception:
        pass
    me.open_chapter(p.chapter.id)
    from PyQt6.QtWidgets import QApplication
    QApplication.processEvents()
    ce = getattr(me, "current_chapter_editor", None)
    if ce is None or getattr(getattr(ce, "chapter", None), "id", None) != p.chapter.id:
        notify.notice(v, TOOL, f"The {what} could not be opened in Write.")
        return False
    doc = ce.editor.toPlainText()
    from src.models import project_kind as pk
    with pk.as_manuscript(v.project, p.ms_scope):
        sec = fit_length.find(v.project, doc, number, title)
    if sec is None:
        notify.notice(v, TOOL, f"The {what} has changed since the sections were shown: have a "
                               "look at Where to cut again.")
        part.refresh()
        return False
    from src.ui import improve
    return bool(improve.open(ce, "suggestions", doc, sec.start, sec.end,
                             focus=FOCUS.format(what=what)))


# ── Call lines for the package view ──────────────────────────────────────

def attach(view: Any, layout: QVBoxLayout) -> VariantsPart:
    """The lines, under the view's text box and its buttons (hidden until
    they apply)."""
    part = VariantsPart(view)
    layout.addWidget(part)                    # under the buttons: they stay by the text box
    return part


def refresh(view: Any) -> None:
    part = getattr(view, "variants_part", None)
    if part is not None:
        part.refresh()
