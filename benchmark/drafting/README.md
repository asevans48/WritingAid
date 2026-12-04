# The made-up project for drafting (A.12)

Every drafting piece (A.13 to A.26) tests on one project built by
`tests/drafting_project.py` from these texts.

- **The writer:** Robert Louis Stevenson, *Kidnapped* (1886), chapters I to
  VI as the writer's own chapters, and chapter VII held apart as the real
  chapter a draft of chapter 7 can be compared with. First person, past.
- **Not the writer:** Jane Austen, *Emma* (1815), chapters I to VI.
  Third person, past.

Both are public domain, from the Project Gutenberg downloads the app keeps
in `~/.creativeos/corpus_downloads`, with Gutenberg's header and footer
taken out and split at the chapter headings. Each `writer_chN.txt` starts
with the chapter's title line. Nothing here comes from the writer's own
projects.

The project's people, places, plot, subplot, promise and tension are what
these chapters really hold. Chapter 7's plan has four beats. Faults are
switched on one at a time (`build(folder, dead_in_plan=True)` …); see the
module for the list.
