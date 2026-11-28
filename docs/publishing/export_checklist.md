# Export checklist (piece 9.2)

What an exported manuscript must be, for each publishing route. Every line
with a test name is checked on a real exported file by
`tests/test_export_import.py`. Lines marked **by hand** need a person (or a
validator that is not installed) to check.

**Sources.** *Shunn sample*: William Shunn's sample novel manuscript
(https://www.shunn.net/format/novel/, the PDF linked there), which shows the
format but does not list rules. *Common standard*: widely used manuscript
conventions that the sample does not show and that could not be confirmed
from Shunn's pages in this session. An agent's or publisher's own
guidelines always override.

## Agent submission: standard manuscript format (Export ▸ Export Publisher Ready, .docx)

| # | Line | Source | Test |
|---|---|---|---|
| A1 | Title page: author's name at the top left | Shunn sample | `test_title_page` |
| A2 | Title page: title centered about halfway down, "A Novel by …" (or "A Novella by …") under it | Shunn sample | `test_title_page`, `test_novella_kind_on_the_title_page` |
| A3 | Title page: "about N words" near the bottom, rounded (nearest 1,000 from 10,000 words, nearest 100 below) | Shunn sample shows "about 80,000 words"; the rounding rule is common standard | `test_word_count_is_rounded` |
| A4 | Title page has no header and no page number | Shunn sample | `test_title_page` |
| A5 | Every text page: header at the right, "Surname / Title / N" | Shunn sample | `test_running_header_numbered_from_one` |
| A6 | Page numbers start at 1 on the first page of text | Shunn (stated on his novel page) | `test_running_header_numbered_from_one` |
| A7 | Times New Roman, 12 point | Common standard (Shunn's sample uses Courier; both are widely accepted) | `test_body_font_spacing_indent` |
| A8 | Double-spaced, no extra space between paragraphs | Shunn sample | `test_body_font_spacing_indent` |
| A9 | First line of each paragraph indented half an inch | Shunn sample (indent); half an inch is common standard | `test_body_font_spacing_indent` |
| A10 | Left-aligned, not justified | Shunn sample | `test_body_font_spacing_indent` |
| A11 | 1-inch margins | Common standard | `test_margins_one_inch_on_every_section` |
| A12 | Each chapter starts on a new page | Shunn (stated) | `test_each_chapter_starts_on_a_new_page_with_a_plain_centered_heading` |
| A13 | Chapter heading about a third of the way down, centered, in the body font: "Chapter N", then the title on its own line | Shunn sample | same test |
| A14 | Scene breaks: a centered "#" | Common standard (background.md); not shown in the sample | `test_scene_break_is_a_centered_hash` |
| A15 | Italics and bold come out as italics and bold, never as asterisks | Common standard (the sample underlines instead, the older convention) | `test_italics_are_italics_not_asterisks` |
| A16 | Curly quotes and dashes are kept as written | — | `test_italics_are_italics_not_asterisks` |
| A17 | Contact details (address, phone, email) under the name on the title page | Shunn sample | **Not possible yet**: the app holds no contact details. Add them by hand, or see the open question in 9.2's Outcome |
| A18 | The file opens in Word and Pages and looks right | — | **By hand** |

## Self-publishing: EPUB (Export ▸ Export for Kindle / Barnes & Noble)

| # | Line | Test |
|---|---|---|
| E1 | Title, author and language in the book's metadata | `test_epub_metadata_toc_and_a_stable_identifier` |
| E2 | An identifier that stays the same for the same title and author (so a store sees an update, not a new book) | same test |
| E3 | A table of contents with every chapter, by title | same test |
| E4 | Each chapter's file is well-formed XHTML: "&" and "<" in the prose are escaped | `test_epub_chapters_are_valid_xhtml_with_real_italics` |
| E5 | Italics and bold as `<em>` and `<strong>`, never asterisks | same test |
| E6 | Scene breaks as a centered "* * *" | same test |
| E7 | The file passes EPUBCheck and the store's previewer (Kindle Previewer, B&N's upload check) | **By hand**: neither tool is installed |
| E8 | Cover, front matter (copyright page) | **Not built**: not part of the export today |

## Other formats (Export as Word Document; the document formats)

| # | Line | Test |
|---|---|---|
| O1 | Word: italics and bold as runs, no asterisks | `test_word_rtf_text_keep_formatting_without_asterisks` |
| O2 | Plain text: the Markdown markers removed | same test |
| O3 | RTF: italics and bold as RTF codes | same test |

## Import from Word (Write ▸ Draft ▾ ▸ Import from Word)

| # | Line | Test |
|---|---|---|
| I1 | Italics, bold and headings survive the import *and the save* (they become the editor's Markdown) | `test_import_keeps_italics_bold_and_headings` |
| I2 | A chapter exported in standard format and imported again keeps every paragraph of prose | `test_round_trip_through_standard_format_keeps_the_prose` |
| I3 | Importing into a chapter with text asks first, and Cancel is the default | `test_import_asks_before_replacing_text_and_defaults_to_cancel` |
| I4 | The import is one undo step: Ctrl+Z puts the old text back | `test_importing_into_a_chapter_is_one_undo_step` |
| I5 | Font names, sizes and colours from Word are not kept (the editor's text has no place for them) | — (stated, by design) |

## The Export menu

| # | Line | Test |
|---|---|---|
| M1 | The route's format comes first: Publisher Ready for agent submission, Kindle for self-publishing | `test_the_route_s_format_comes_first` |

## A compilation, or one novella on its own (piece F.14)

Checked by `tests/test_compilation_export.py`.

| # | Line | Test |
|---|---|---|
| C1 | A project from before F.14 exports exactly as before: no box without novellas; with novellas the box starts on the open manuscript, and Export… writes the same file | `test_the_default_export_is_as_before`, `test_the_export_menu_writes_what_it_wrote_before`, `test_a_document_export_of_the_open_manuscript_is_unchanged_with_novellas` |
| C2 | One novella on its own: its own title, its word on the title page ("A Novella by …", "A Short Story by …", "An Anthology by …"), its own word count, only its chapters | `test_one_novella_on_its_own_with_each_word` |
| C3 | Compilation, Publisher Ready: one title page ("A Collection by …", the total words), one contents page, then each part's own page (title, "A Novella", about N words) and its chapters, numbered within the part; the running header names the compilation | `test_a_compilation_in_a_changed_order_publisher_ready` |
| C4 | Compilation, EPUB: one table of contents, each part a section holding its chapters; a page per part | `test_a_compilation_as_an_epub_has_one_table_of_contents` |
| C5 | Compilation, Word, RTF, plain text, ODT, ODS: the parts in the writer's order, each with its word, one contents list | `test_a_compilation_in_every_document_format` |
| C6 | No chapter is changed by an export; the project file saves as before | `test_a_compilation_in_a_changed_order_publisher_ready`, `test_an_old_project_round_trips_with_an_export` |
| C7 | A compilation opens and looks right in Word, Pages and a Kindle previewer | **By hand** |

## The Article: Editorial series and Journalism (Export ▸ Export Article, piece F.12)

For these two kinds Export Article takes Publisher Ready's place (the same
entry). One part, the whole series, or (with more than one series) another
series or a compilation, in Markdown, HTML or Word.

| # | What | How it is checked |
|---|---|---|
| R1 | The headline is the part's title, once; then the standfirst; then the byline and date | `test_one_part_in_markdown`, `test_one_part_in_html`, `test_one_part_in_word` |
| R2 | The text's headings are subheads one level under the headline; links (Markdown and bare web addresses), quotations (`>` lines), lists, italics and bold are kept, never asterisks | same tests |
| R3 | A source with a web address is a link on its words; every source the text uses is listed at the end, in order of use, with only its public details (an off-the-record name withheld; never how to reach it, the notes, or the people and timeline notes) | `test_private_details_never_reach_the_article`, `test_the_export_code_never_reads_the_sources_list_itself` |
| R4 | The writer's pull quotes after the paragraph that holds them; what is still a [bracketed] prompt is left out | `test_pull_quotes_go_after_their_paragraph_and_prompts_are_left_out` |
| R5 | No manuscript formatting: no title page, no double spacing, no running header, no page breaks | `test_one_part_in_word` |
| R6 | A whole series (one byline at the top) and a compilation (each series, then its parts) | `test_a_whole_series_in_each_format`, `test_a_compilation_has_each_series` |
| R7 | A Novel's Export menu and files are as before (Publisher Ready, the same call) | `test_the_article_takes_publisher_readys_place`, `test_the_main_windows_publisher_ready_writes_the_article`, `test_a_novel_from_before_exports_and_saves_as_before` |
| R8 | The HTML pastes into a newsletter editor and the Word file opens in Word and Pages and looks right | **By hand** |
