# Articles, op-eds and papers (phase Z): the design

Written 17 December 2026, from the writer's request the same day. No
code was changed in writing it. Every phase Z brief (`pieces/299-…` to
`pieces/317-…`) builds to this file; a session reads it whole before its
piece.

**Phase Z is built in the new frame.** It starts after phase E's
preview is in (E.8 ticked), on the branch that holds phase E, or on the
main line once that branch has been merged. See *Where it is built*
below before anything else.

## What the writer asked for

17 December 2026:

> "we need to work in is academic writing and journalism as well.
> journalism is fairly ripe for AI as it is formulaic but could also
> include op-eds. These should be worked into the tool with the new
> look and feel phases"

Read as four things:

1. **Journalism, deeper.** The kind is there already. What is
   formulaic about it (a news story's shape, a headline, a pitch) is
   where a model can do the most, so that is where the phase puts a
   model to work, with a hard rule that it never makes up a fact or a
   quote.
2. **Op-eds.** An opinion piece is not a news story: it argues, in the
   first person, and it still needs its facts sourced. It gets its own
   form.
3. **Academic writing,** a sixth kind: papers, essays and theses, with
   references, citations and a reference list.
4. **In the new look and feel.** No new tab, screen or row of the list.
   Each thing goes in the place the new frame already has for it: the
   list, the line of tools, the panel, the Preview.

## What is there today (read on 17 December)

Two read-only passes over the code, one for each half. Nothing was run.

**Journalism and Editorial series** share almost everything. Both are
"always a true story", which turns on:

- **Sources** (Revise ▸ Attributions ▸ Sources): name, kind, who or
  what, date, how to reach it, on the record, notes. How to reach it
  and the notes are private, and so is the name of a source who is off
  the record. Nothing puts the sources file into a prompt.
- **Links** from words in the text to a source (right-click ▸ 🔗
  Source ▸).
- **Unsourced claims:** a dotted underline under a figure, a date, a
  quote, an allegation with no source linked. No model. The app never
  says a claim is true.
- **The quote ledger and the fact-check sheet, right of reply,
  corrections,** People and the Timeline by date.
- **The Article package** (standfirst, byline, date, pull quotes,
  headline variants) and **Export Article** (Markdown, HTML, Word).
- **Lede & Kicker,** as measures, in the Critique.

What a working journalist would look for and not find:

| Missing | What is there instead |
|---|---|
| A shape for the piece: news story, feature, op-ed | One "article" form for everything. Plot still draws Freytag's pyramid |
| A length for this piece | One range for every article in the project |
| A draft from the reporting | ✍ Write a draft works on an article and is told to write "plain paragraphs that report what the material holds", but nothing checks the draft against what the writer gave it |
| Op-ed, opinion | Nothing. The word is nowhere in the code or the plan |
| Headlines suggested | Headline variants are typed by the writer; only the standfirst is drafted |
| A pitch to an editor | Nothing |
| An interview's transcript | Transcripts can be brought in for a Podcast or a Video series only |
| House style (AP, Chicago) | Left out of F.8 on purpose |

**Academic writing** has nothing of its own. What it could stand on:

| Could be used as it is | Would be new |
|---|---|
| The kind tables: a sixth kind appears in every chooser by itself | A source's details as a reference (authors, year, title, journal, pages, DOI) |
| Sources linked to words in the text | Citation marks in a style, and a reference list |
| The claims check ("studies show", "according to") | A paper's export: title, authors, abstract, references |
| Headings H1 to H4, carried into Word, HTML and Markdown | An abstract, keywords |
| Export Article's code (headings, quotes, lists, a Sources list) | A form for each section of a paper |
| Passive voice, hard sentences, readability, LanguageTool | Footnotes, figures, tables, equations (none in the editor: **not in this phase**) |

One thing found that matters to both halves: **a kind the app does not
know is read as a Novel.** So the new kind has to be told to every
table, and an older copy of the app that opens an Academic project will
show it with a Novel's words until it is updated (danger 12).

## The idea that carries both: a form for each part

Today a part has a kind (it is an article, or an episode). The phase
adds one thing under the kind: **the form the part takes.**

| Kind | Forms |
|---|---|
| Journalism | News story · Feature · Explainer · Op-ed |
| Editorial series | Column · Essay · Op-ed |
| Academic writing | Introduction · Literature review · Methods · Results · Discussion · Conclusion · Essay |
| Novel, Video series, Podcast | none; nothing changes |

A form is a row in one table (`src/data/part_forms.py`). It gives five
things, and every later piece reads them from there:

1. **An outline:** the cards the form is made of, each with one line
   saying what goes in it. A news story: Lede, Nut graf, The key quote,
   The details, Background, Kicker. An op-ed: The hook, The position,
   Reason and evidence (three), The other side and your answer, The
   close.
2. **A usual length:** a news story 400 to 800 words, an op-ed 650 to
   800, a feature 1,200 to 3,000. The writer can set their own for a
   part (an editor's limit).
3. **A line for the model:** how this form is written, in place of the
   one "article" line used for everything today.
4. **Its measures:** what can be counted with no model (a lede over 40
   words; "I" in a news story; an op-ed whose outline has no answer to
   the other side).
5. **Its look in the Preview.**

A part with no form chosen is exactly as it is today. A form is stored
only when the writer chooses one.

**A paper is a subproject; its sections are its parts.** So for
Academic writing the box that makes a new subproject offers a starting
set: *Research paper* (Introduction, Methods, Results, Discussion),
*Literature review*, *Essay*, or none. Choosing one makes the empty
parts with their forms set. Nothing else is special about it.

## Never made up

The rule the whole phase is built round, because both kinds are judged
on it.

- **The model writes from the cards.** A draft of an article or a
  section is made from what the writer has put in the part's outline
  cards, and nothing else about the facts. The prompt says so, and says
  to write **TK** (a journalist's own mark for "to come") where a fact
  is missing.
- **The app then checks the draft against the cards, with no model.**
  Every figure, date, name and quotation in the draft that is not in
  the cards is listed under **Not in your reporting**, before the
  writer takes the draft. A quotation must match word for word.
- **A paper's draft cites only what is in its cards.** Any citation in
  the draft that does not match a reference in the list is listed under
  **Not in your references**. A model cannot add to the reference
  list.
- **The check is always shown.** It is not a setting, and it is not a
  model's opinion.
- **Measured before it is on** (Z.5, Z.15), on invented reporting and
  invented references: how many made-up items a draft holds with
  today's wording and with the new one. The figures go in the Outcome
  and the checklist.

## Private stays private

The promise in `sources_store.py` stands: nothing puts the sources file
into a prompt.

- A quote or a reference reaches a model only when the writer puts it
  in a card. **Add a quote ▸** and **Add a reference ▸** on a card copy
  the words and the public name into the card's text, where the writer
  can see exactly what will be sent.
- Add a quote ▸ lists on-the-record sources only. A source who is off
  the record is "Unnamed source" everywhere outside the writer's own
  screens, as today.
- An interview brought in (Z.9) is kept in a file of its own beside
  the project and is private: it is never sent to a model and never
  exported. The writer picks quotes from it.
- A test in each piece plants every private field and searches what is
  sent and what is exported.

## Journalism (Z.4 to Z.10)

- **The reporting (Z.4).** The part's outline cards are the reporting.
  Add a quote ▸ on a card. The check that finds what is not in the
  cards (`src/utils/not_in_reporting.py`), with no model.
- **A draft from the reporting (Z.5).** ✍ Write a draft, as today, now
  told the form, told to use only the cards, and followed by the
  check. Measured first.
- **Each form's measures (Z.6).** In the Critique's Lede & Kicker
  report, which becomes the form's report: the lede's length, who is
  quoted first and whether the quote is attributed, "I" in a news
  story, the length against the form's, an outline card left empty.
- **The op-ed (Z.7).** Tests ▾ ▸ 👁 Reader ▾ gains **A reader who
  disagrees**: a model's three strongest objections, each with whether
  the piece answers it. Shown as the model's notes (decision 3), never
  as flags.
- **Headlines suggested, and a pitch (Z.8).** In the Article package:
  a Suggest button on Headline, and a new document, Pitch, drafted from
  the headline, the standfirst and the nut graf.
- **An interview brought in (Z.9).** On a source's page: Bring in the
  interview…, from the same files a podcast's transcript takes. Quotes
  are picked from it into the ledger as "Checked against the
  recording".
- **House style (Z.10).** A style check with a chooser: AP or Chicago.
  About fifteen mechanical rules each (numbers, dates, titles, the
  serial comma). It is not the stylebook, and says so.

## Academic writing (Z.11 to Z.16)

- **The kind (Z.11, Z.11b).** Its words: a part is a **Section**, a
  subproject is a **Paper**, a source is a **Reference**. A thesis
  writer renames Section to Chapter and Paper to Thesis in the Kind
  row, as any kind's words can be renamed today. It is nonfiction, so
  it gets what Journalism gets (sources, links, claims) and the
  fiction-only checks start off. Passive voice starts off too.
- **References (Z.12).** A source gains optional details: authors,
  year, title, where it appeared, volume, issue, pages, publisher, DOI,
  address. Bring in a `.bib` or `.ris` file (Zotero, EndNote and
  Mendeley write both); write a `.bib` file out.
- **Citations and the reference list (Z.13).** Insert ▾ ▸ Citation…
  puts a mark in the text, "(Shaw, 2025)", linked to its reference by
  the link that exists today. The paper's style is chosen once: APA 7,
  MLA 9, Chicago author-date or IEEE. Marks and the list are written in
  that style when the paper is exported or previewed. In the page they
  always read author and year.
- **The paper's package and its export (Z.14).** Publish ▸ Paper
  package: title, authors, abstract (drafted, as the standfirst is),
  keywords. Export Paper: Word, HTML and Markdown, with the title, the
  abstract, the sections, and the reference list.
- **A section drafted (Z.15).** From its cards, with Add a reference ▸,
  under the rule above. Measured first.
- **Checks for a paper (Z.16).** No model: a mark with no reference; a
  reference never cited; an abstract over its limit or holding a figure
  the paper does not; over-claiming words ("proves", "clearly"). A
  reader who disagrees reads, for a paper, as **A reviewer's
  objections**.

**Not in this phase, said plainly:** footnotes and endnotes (so no
Chicago notes style), figures, tables, equations, LaTeX and PDF export,
reading PDFs, looking a DOI up on the network, a plagiarism check. Each
is in the checklist's section 3 with a recommendation.

## Where each thing goes in the new frame

No new tab, no new screen, no new row of the list. The frame is phase
E's ([simple_layout.md](simple_layout.md)).

| Thing | Where | New on screen |
|---|---|---|
| A part's form | The part's right-click ▸ Form ▸; the row's tooltip; Planner ▸ Events when it is empty | One menu entry |
| A paper's starting set | The box that makes a new subproject, when the kind is Academic writing; a main paper's right-click | One chooser; one menu entry |
| The outline | Planner ▸ Events: a link, "Start from the News story outline" | One link |
| The length | The count on the status line: "412 of 400 to 800 words" | Nothing |
| Add a quote ▸, Add a reference ▸ | A card's own menu in Planner ▸ Events | One entry |
| A draft | Draft ▾ ▸ ✍ Write a draft, as today | Nothing |
| Not in your reporting | The draft's own findings, above Take | One section, only when there is something in it |
| The form's measures | Revise ▸ Critique ▸ Lede & Kicker (named for the form) | Nothing |
| A reader who disagrees | Tests ▾ ▸ 👁 Reader ▾ | One entry, for forms that argue |
| Headlines suggested; Pitch | Publish ▸ 📦 Article package | One button; one document |
| An interview | A source's page ▸ More ▾ | One entry |
| House style | Revise ▸ Prose Profile, the checks row | One chooser |
| References | Revise ▸ Attributions ▸ Sources, reading "References" | A ▸ Details section on a source's page, shut |
| A citation | Insert ▾ ▸ Citation…; right-click ▸ 🔗 Cite ▸ | One entry |
| The paper's style | Revise ▸ Prose Profile, beside Kind | One chooser |
| Paper package; Export Paper | Publish; the Export menu, in Export Article's place | Nothing more than Article has |
| The looks | The panel's Preview ▸ Show as ▾: Article, and **Paper** | One look |

**The list and the line need no work of their own.** Rows take their
words from the tabs, and the line's menus are read from the ribbon's
pages when they open (E.2b, E.3). Z.17 proves it for the new kind.

## What is stored

Nothing is written until the writer uses the thing. A Novel's project
gains nothing, ever.

| What | Where | When |
|---|---|---|
| A part's form | `<project>.kind.json`, `"forms": {part id: form}` | The writer chooses a form |
| A part's own length | the same file, `"part_targets": {part id: [low, high]}` | The writer sets one |
| House style | the same file, `"house_style"` | The writer chooses one |
| The citation style | the same file, `"citation_style"` | The writer chooses one |
| The kind "academic" | where a kind is stored today | The writer picks the kind |
| A reference's details | `<project>.sources.json`, new optional keys on a source | The writer fills one in, or brings a file in |
| An interview, and the quotes picked from it | **a new file,** `<project>.interviews.json`, private | The writer brings one in |
| Pitch, abstract, keywords, authors | where the Article package keeps its documents | The writer opens the document |
| A reader who disagrees | where Reader's eye keeps its readings | The writer runs it |

The interviews file is the one new file beside a project. It is kept
apart from the sources file because that file is read whole each time a
source is looked up, and an interview is long. Z.9 teaches Save As, the
checkpoints, the safety check and "add a project as a subproject" to
carry it, as they carry the sources file.

The sources file already keeps keys it does not know, and keeps a kind
of source it does not know "as it is" (`sources_store._clean`). Z.12
proves an older copy of the app saves a reference without losing its
details.

## The dangers, each with a test in the piece named

1. **A draft states something the writer never reported.** The check
   lists it before the draft is taken; a test drafts with a fake model
   that adds a figure, a name and a quote, and finds all three. (Z.4,
   Z.5)
2. **A quote is changed by a model.** A quotation in a draft that is
   not word for word in the cards is listed as changed, with the
   card's words beside it. (Z.4)
3. **A reference is invented.** A citation in a draft with no
   reference in the list is listed, and cannot be added to the list by
   taking the draft. (Z.15)
4. **Something private reaches a model or an export:** how to reach a
   source, its notes, an off-the-record name, an interview. Each piece
   plants them and searches. (Z.4, Z.8, Z.9, Z.12, Z.14)
5. **A Novel changes.** No form is offered, no prompt differs, no
   count rises, its file is byte for byte the same. (every piece)
6. **A Journalism project from before changes.** With no form chosen
   every prompt and every screen is as it was; the fixture opens, saves
   and reopens unchanged. (Z.1, Z.3)
7. **A prompt grows past a small model's window.** The form's line
   takes the place of the family's line and is no longer; nothing is
   added to `fits_baseline.json`. (Z.3, Z.5, Z.15)
8. **A model's opinion is read as a finding.** Objections are notes,
   named as the model's, and never underline anything. (Z.7, Z.16)
9. **A citation's words are edited and the link is lost.** A mark the
   writer has added a page to still belongs to its reference; a mark
   that no longer matches any is listed, not dropped. (Z.13)
10. **The reference list is wrong in a way nobody sees.** Each style
    is tested against written-out examples for five kinds of source,
    and the cases it does not cover are listed on screen. (Z.13)
11. **The interviews file is left behind** by Save As, a checkpoint or
    bringing a project in. Each is tested. (Z.9)
11b. **A file brought in loses or doubles references.** A `.bib` file
    brought in twice adds nothing the second time; an entry it cannot
    read is listed, not skipped silently. (Z.12)
12. **An older copy of the app opens an Academic project.** It reads
    it as a Novel and must not lose the kind, the forms or the
    references on saving. Tested with the code from before the phase.
    (Z.11, Z.12)
13. **A hard-coded list of kinds leaves the new kind out,** and a
    screen quietly shows a Novel's version. Z.11 searches for every
    such list; the kind sweep walks the new kind. (Z.11, Z.18)
13b. **"Reference" is swapped into another kind's screens,** or into
    a sentence that only happens to hold the word "source". The swap
    is called on a named list of texts and nowhere else; a test
    compares every one for the five other kinds. (Z.11b)
14. **House style flags fiction.** It is off unless chosen, and is not
    offered for a Novel. (Z.10)

## Rules every phase Z piece follows

These are the rules of [README.md](README.md) and
[CLAUDE.md](../../CLAUDE.md), said for this phase.

1. **In the new frame, where the table says.** No new tab, screen or
   row. A piece that needs a place the table does not give stops and
   asks.
2. **A Novel is untouched,** and so is a project of any kind from
   before, until the writer uses the new thing. A test proves each.
3. **It works with no model first.** Forms, outlines, lengths,
   measures, references, citations and exports need none.
4. **Never made up.** A drafted fact, quote or reference that is not
   in the cards is listed before the draft is taken. The app never
   says a claim is true.
5. **The sources file is never put in a prompt.** Only what the writer
   put in a card is sent.
6. **A model's judgement is a note, shown as the model's,** until it
   is scored at four in five (decision 3).
7. **No new model setting.** A draft uses the drafting model; a
   headline and a pitch the model the standfirst uses; a reader the
   Critique's.
8. **A prompt changed is measured before and after**
   ([right_context.md](right_context.md)): nothing added to
   `fits_baseline.json`, the search's score not lowered, the reply
   first.
9. **Invented text only** in every run and test. One request at a
   time, never alongside the tests.
10. **Words come from the tables** (`part_forms`, `project_kind`), and
    follow the kind. None is typed into a screen.
11. **Files over 3,000 lines get call lines only.**
12. **An older copy of the app loses nothing.**
13. **Fits at 1024 × 600 and at 150%.** Counts that rise for
    Journalism, Editorial series or the new kind are written into the
    baseline's block for that kind and named in the Outcome; no count
    rises for a Novel.

## Where it is built

- **After E.8** (the Preview shows the other kinds), because the
  phase's places are the new frame's, and its looks need the Preview.
- **On the branch that holds phase E,** named in
  [simple_layout.md](simple_layout.md) under *The branch*; or on the
  main line if that section says the branch has been merged.
- **Every Z session first** checks E.8 is ticked in the README tracker,
  runs `git branch --show-current` (it reads git and changes nothing),
  and stops if either is wrong.
- **Rounds are headed "Round Z-1", "Round Z-2", …** while the branch is
  open, as E's are headed "Round E-n".
- Some of the phase draws nothing and could be built before phase E
  (Z.1, Z.3, and the stores inside Z.12 and Z.13). It is planned
  after it so that there is one order to follow and nothing is drawn
  twice (section 3, Z (b)).

## The pieces

| | Piece | Size | Needs |
|---|---|---|---|
| **1. The form of a piece** | | | |
| Z.1 | A form for each part: how it is held | S–M | E.8 |
| Z.2 | The form on screen | M | Z.1 |
| Z.3 | Every model is told the form | M | Z.1 |
| **2. Journalism** | | | |
| Z.4 | The reporting, and what is not in it | M | Z.2 |
| Z.5 | An article drafted from the reporting: measured, then on | M; runs models | Z.3, Z.4 |
| Z.6 | Each form's measures | S–M | Z.2 |
| Z.7 | The op-ed: a reader who disagrees | M; fake models | Z.6 |
| Z.8 | Headlines suggested, and a pitch | S–M; fake models | Z.1 |
| Z.9 | An interview brought in | M | Z.4 |
| Z.10 | House style | S–M | nothing |
| **3. Academic writing** | | | |
| Z.11 | The kind: Academic writing | M | Z.3 |
| Z.11b | "Source" reads "Reference", and a paper's starting set | S–M | Z.11 |
| Z.12 | References | M | Z.11b |
| Z.13 | Citations and the reference list | M | Z.12 |
| Z.14 | The paper's package and its export | M; fake models | Z.13 |
| Z.15 | A section drafted from its notes and references: measured, then on | M; runs models | Z.5, Z.13 |
| Z.16 | Checks for a paper | S–M | Z.7, Z.14 |
| **4. In the frame, and done** | | | |
| Z.17 | The looks in the Preview | S–M | Z.14 |
| Z.18 | Sweep for phase Z | M, repeatable | all |

Each part ends with a gate the writer passes before the next starts
([checklist.md](checklist.md), section 2). Part 2 and part 3 do not
depend on each other after Z.5: the writer can ask for Academic
writing first ("Do Z.11") once part 1 and Z.4, Z.5 are in.

## Found while planning, and not in these pieces

Each is in the checklist's section 3 with a recommendation.

- **What the models wrote, written down.** Journals, universities and
  newsrooms ask a writer to say how a model was used. The app could
  keep, for each subproject, a plain record of which drafts were taken
  and write the statement. It would have to start recording before it
  can report.
- **Footnotes,** as Markdown's own marks, written out by the exports.
- **A DOI looked up on the network** to fill a reference in.
- **A route for Publish:** Journalism and Academic writing see no
  route today (agent or self-publishing are a Novel's). "Pitched,
  filed, published" and "submitted, in review, accepted" are the
  series page's statuses with other words.
- **Plot's pyramid** stays for an article and a paper, as "the
  telling's shape". The form's outline is in the Planner.

## As built

Written 21 December 2026 (round 281). The names were read in the code that
day, not copied from the pieces' Outcomes. Z.18 is still `[~]`: its sweep
file is written and not tested.

### The forms

`src/data/part_forms.py` holds the one table (`FORMS`, twelve forms) and what
is kept of a part's form and length (`set_form`, `set_part_target`,
`form_of`, `target_for`). `src/ui/part_form_ui.py` is the Form ▸ menu.

| Form | Usual words | Cards | Offered in |
|---|---|---|---|
| News story | 400 to 800 | 6 | Journalism |
| Feature | 1,200 to 3,000 | 7 | Journalism |
| Explainer | 600 to 1,200 | 5 | Journalism |
| Op-ed | 650 to 800 | 7 | Journalism, Editorial series |
| Column | 600 to 900 | 5 | Editorial series |
| Essay | 1,000 to 3,000 | 7 | Editorial series, Academic writing |
| Introduction | 500 to 1,000 | 5 | Academic writing |
| Literature review | 1,000 to 3,000 | 4 | Academic writing |
| Methods | 500 to 1,500 | 4 | Academic writing |
| Results | 500 to 2,000 | 3 | Academic writing |
| Discussion | 800 to 2,000 | 4 | Academic writing |
| Conclusion | 200 to 500 | 3 | Academic writing |

A paper can start from a set (`SETS`, `src/ui/paper_sets.py`): Research
paper, Literature review or Essay.

### A draft, and what is not in the cards

- **`src/ai/prompt_mends.py`** (`beat_system`, `BEAT_OFF`) adds the form's
  line and the rule "only what is in the cards" to a drafting request. They
  are on for the server and off for a model on this computer, as you
  answered on 21 December. The form's line is never sent without the rule.
- **`src/utils/not_in_reporting.py`** (`missing`) finds the figures, names, dates and
  quotations in a draft that are not in the cards; `src/ai/reporting_check.py`
  and `src/ui/reporting_view.py` show them. `src/ai/references_check.py`
  does the same for a paper's citations. These use no model, always run and
  have no setting.
- **Measured (Z.5),** 24 drafts for each wording, facts made up with today's
  wording, with the form alone, and with the form and the rule:
  the server's fast model 64, 130, 60; its critic model 5, 21, 2; Gemma 4
  13, 20, 5. The rule also has a gap marked "TK" where nothing was reported: 46 of
  48 gaps on the server's two models, 29 on Gemma 4, none before. Gemma 4's
  drafts fell from 334 words to 138, which is why it is off there.
- **Measured (Z.15),** 16 drafts of a paper's section for each wording,
  invented citations before and after: fast 4 and 2, critic 1 and 0, Gemma 4
  none and none (and its drafts fell from 50 words to 30). **One draft in 16
  on the fast model still held invented citations:** the list under the
  draft is what catches them.
- **Into a card:** Add from a source (`src/ui/card_sources.py`; the design
  called it Add a quote ▸) and Add a reference (`src/ui/card_references.py`).

### Journalism's other gains

- **Measures** for each form (`src/utils/form_measures.py`).
- **A reader who disagrees** (`src/ai/objections.py`,
  `src/ui/objections_ui.py`); for a paper, a reviewer's objections. The
  answer is a note. It uses the Tests tab's model, not the Critique's as the
  design said.
- **Headlines suggested, and a pitch** (`src/ai/article_drafts.py`,
  `src/ui/article_drafts_ui.py`). Since Z.19 (round 284) these two carry the
  house rules, measured; a paper's abstract does not (kept off: its answers
  scored lower in most rounds with them, question Z.19 (a)).
- **An interview brought in** (`src/data/interviews.py`,
  `src/ui/interview_ui.py`): one for each source, in
  `<project>.interviews.json`, never sent or exported. The recording is not
  kept. `src/data/side_carry.py` takes the file along on Save As.
- **House style** (`src/utils/house_style.py`, `src/ui/house_style_ui.py`):
  14 rules for AP and 11 for Chicago (the design said about fifteen each);
  off until chosen; not offered in a Novel. It says nothing about the names
  of books and films.

### Academic writing

- **The kind** is in `src/models/project_kind.py` ("academic"). "Source" reads
  "Reference" on its screens through `src/ui/source_words.py`.
- **References** (`src/data/references.py`) are details kept on the source
  itself. `src/data/bib_files.py` reads BibTeX and RIS and writes BibTeX;
  `src/ui/reference_details.py` holds the boxes.
- **Citations** (`src/data/citations.py`, `src/ui/citation_ui.py`) are marks in the text,
  written out in APA 7, MLA 9, Chicago author-date or IEEE by
  `src/data/citation_styles.py`, which lists ten cases it does not cover
  (`NOT_COVERED`). A mark that matches no reference is listed in the export
  and the checks; it is not marked on the page.
- **The package and the export:** `src/ai/paper_package.py`,
  `src/export/paper_export.py` and their boxes `src/ui/paper_package_ui.py`
  and `src/ui/paper_export_ui.py`.
- **Checks:** `src/utils/paper_checks.py`, and "Claims too much"
  (`src/utils/overclaim.py`), on to start for this kind only.
- **The Preview's Paper look** is in `src/export/preview_kinds.py`. It shows
  the open section, not the whole paper.

### Known, and not mended

**An off-the-record reference is written into the `.bib` file.** Write the
references to a file… leaves out how to reach a source and its notes, but does
not look at whether the source is on the record, so its name goes out. It
also puts back whatever extra fields came in with a file, a reference
manager's own notes among them. Read in the code on 21 December, not seen
on a screen: question Z.18 (e). The other exports leave both out.

### Not in it

What *Found while planning* lists: footnotes, a DOI looked up, a statement of
how a model was used, a route for Publish; and, from the design, figures,
tables, equations, LaTeX and PDF, reading PDFs and a plagiarism check. The
server's `coder` model was not measured.

### Tested

The test round of 21 December (round 279), then the full suite (11,275
passed, 122 skipped, none failed). `tests/test_phase_z_sweep.py` was written
after both and has not been run. Each danger's test is in
[Z.18's Outcome](pieces/316-Z.18-sweep-for-phase-z.md).
