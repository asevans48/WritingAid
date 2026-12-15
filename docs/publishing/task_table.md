# Every task's request (pieces X.1 and X.14)

Written by `scripts/task_table.py` from the sweep (`tests/test_every_task_fits.py`) on the invented big project. Do not edit by hand: run the script.

* **Instructions, short / full**: words in the request that are not the project's own text (its chapters, chat, reports, digests), at a million-token context, as a Small model and as a Large one. Lists the app builds from the project's notes (characters, places) count as instructions here.
* **Reply asked**: the most tokens the task asks for in one request; **lowest given**: the least it was given in any case (the model's longest reply and the guard lower it).
* **Fails**: how many of the eighteen size cases (six contexts by three longest replies, at the matching tier) fail a check; `fits_baseline.json` says which and why.

* **The standard** (X.14, `tests/fits/standard.py`; right_context.md's standard for prompts, read from what is sent at a million-token context): **Bank**, its instructions come from the prompt bank; **House rules**, every request carries them once (`none`, `some` or `twice` otherwise); **Kind**, sent for a Podcast it says no word a Novel would use (✗ and the words, listed below, otherwise); **Ends**, its last request ends with the task's own words (its format), not the project's text.

| Task | Area | Model setting | Instructions, short / full | Reply asked | Lowest given | Searches | Fails (of 18) | Bank | House rules | Kind | Ends |
|---|---|---|---|---|---|---|---|---|---|---|---|
| canon: fill an element | chat | model_for_characters / model_for_worldbuilding | 152 / 152 | 700 | 512 |  | 0 |  | none | yes | instructions |
| chapter planner: chat | chat | model_for_plot (task_model.chosen('plot')) | 2,768 / 2,768 | 4,000 | 512 |  | 0 |  | none | ✗ chapter | instructions |
| character arc | chat | model_for_characters | 278 / 286 | 500 | 500 |  | 0 |  | none | ✗ book, novel | instructions |
| character interview | chat | model_for_characters | 224 / 376 | 250 | 250 |  | 0 |  | none | yes | instructions |
| chat: chapter_focus | chat | model_for_plot | 4,535 / 7,166 | 2,000 | 300 | yes | 0 | yes | once | ✗ chapter, chapters, fiction, manuscript | instructions |
| chat: general | chat | model_for_general | 5,516 / 10,221 | 2,000 | 300 | yes | 0 | yes | once | ✗ chapter, chapters, fiction, manuscript | instructions |
| chat: plot | chat | model_for_plot | 7,747 / 11,973 | 2,000 | 300 | yes | 0 | yes | once | ✗ book, chapter, chapters, fiction, manuscript | instructions |
| chat: search tools | chat | model_for_general | 5,442 / 10,124 | 2,000 | 300 | yes | 0 | yes | once | ✗ chapter, chapters, fiction, manuscript | instructions |
| chat: worldbuilding | chat | model_for_general | 5,786 / 7,949 | 2,000 | 300 | yes | 0 | yes | once | ✗ chapter, chapters, fiction, manuscript | instructions |
| chat: writer | chat | model_for_rephrase (Write mode) | 1,235 / 1,590 | 3,301 | 300 | yes | 0 | yes | some | ✗ chapter, chapters, fiction, manuscript | instructions |
| chats: compact | chat | model_for_general | 2,140 / 2,140 | 500 | 500 |  | 0 |  | none | yes | instructions |
| personality snapshot | chat | model_for_characters | 220 / 220 | 1,500 | 512 |  | 0 |  | none | ✗ chapter | material |
| plot tab: discuss | chat | model_for_plot | 3,276 / 4,632 | 1,500 | 300 |  | 0 | yes | none | ✗ book, chapter, chapters | instructions |
| research brief | chat | model_for_research | 1,235 / 1,590 | 1,375 | 512 | yes | 0 |  | none | ✗ chapter, chapters, fiction, manuscript | instructions |
| search summary (older index) | chat | the index's own model | 1,606 / 1,606 | 500 | 500 | yes | 0 |  | none | ✗ chapter | instructions |
| story memory: decisions | chat | the chat's model | 154 / 154 | 160 | 160 |  | 0 |  | none | ✗ fiction | instructions |
| world check | chat | model_for_worldbuilding | 258 / 258 | 612 | 512 |  | 0 |  | none | yes | instructions |
| world: character profile | chat | model_for_characters | 358 / 358 | 500 | 500 |  | 0 |  | none | ✗ manuscript | material |
| world: strengthen a field | chat | model_for_worldbuilding (field_synthesizer.get_llm_client) | 295 / 295 | 200 | 200 | yes | 0 |  | none | ✗ manuscript | material |
| analyze: character_check | critique | model_for_critique | 3,865 / 3,941 | 2,048 | 512 |  | 0 |  | none | ✗ chapter, fiction | instructions |
| analyze: claims | critique | model_for_critique | 365 / 615 | 400 | 400 |  | 0 |  | none | yes | instructions |
| analyze: hints | critique | model_for_critique | 575 / 651 | 2,048 | 512 |  | 0 |  | none | ✗ chapter, chapters, fiction | instructions |
| analyze: hook | critique | model_for_critique | 332 / 409 | 200 | 200 |  | 0 |  | none | yes | instructions |
| analyze: plot_plan | critique | model_for_critique | 3,465 / 3,541 | 2,048 | 512 |  | 0 |  | none | ✗ chapter, fiction | instructions |
| analyze: promises | critique | model_for_critique | 3,103 / 3,103 | 2,000 | 512 |  | 0 |  | none | ✗ chapter | instructions |
| analyze: prose_fit | critique | model_for_critique | 544 / 620 | 2,048 | 512 |  | 0 |  | none | ✗ chapter, chapters, fiction | instructions |
| chapter digest | critique | model_for_critique | 280 / 280 | 1,800 | 512 |  | 0 |  | none | yes | instructions |
| companion: fix options | critique | the companion's model (model_for_writing) | 635 / 797 | 700 | 512 |  | 0 |  | none | ✗ chapter, fiction | instructions |
| companion: judge notes | critique | the companion's model (model_for_critique) | 1,561 / 1,561 | 240 | 240 |  | 0 |  | none | yes | instructions |
| companion: reader pass | critique | the companion's model (model_for_critique) | 182 / 182 | 700 | 512 |  | 0 |  | none | ✗ chapter, novel | instructions |
| companion: three fixes | critique | the companion's model (model_for_critique) | 861 / 861 | 160 | 160 |  | 0 |  | none | ✗ chapter | instructions |
| critique: canon | critique | model_for_critique | 1,166 / 1,242 | 1,965 | 512 |  | 0 |  | none | ✗ chapter, fiction | instructions |
| critique: character | critique | model_for_critique | 511 / 2,448 | 1,926 | 300 |  | 0 |  | none | ✗ chapter, fiction | instructions |
| critique: dialog | critique | model_for_critique | 1,909 / 1,985 | 1,720 | 512 |  | 0 |  | none | ✗ chapter, fiction, manuscript | instructions |
| critique: grammar | critique | model_for_critique | 1,084 / 1,160 | 1,720 | 512 |  | 0 |  | none | ✗ chapter, fiction | instructions |
| critique: overall summary | critique | model_for_critique | 5,248 / 5,248 | 900 | 512 |  | 0 |  | none | ✗ chapter, chapters, fiction, manuscript | instructions |
| critique: pacing | critique | model_for_critique | 1,289 / 1,668 | 1,720 | 512 |  | 0 |  | none | ✗ chapter, fiction | instructions |
| critique: plot | critique | model_for_critique | 1,207 / 1,283 | 1,965 | 512 |  | 0 |  | none | ✗ chapter, fiction | instructions |
| critique: style | critique | model_for_critique | 1,209 / 1,588 | 1,720 | 512 |  | 0 |  | none | ✗ chapter, fiction | instructions |
| critique: tension | critique | model_for_critique | 1,228 / 1,607 | 1,720 | 512 |  | 0 |  | none | ✗ chapter, fiction | instructions |
| critique: voice | critique | model_for_critique | 1,243 / 1,622 | 1,720 | 512 |  | 0 |  | none | ✗ chapter, fiction | instructions |
| critique: worldbuilding | critique | model_for_critique | 383 / 2,324 | 1,600 | 400 |  | 0 |  | none | ✗ chapter, fiction | instructions |
| cross-manuscript continuity | critique | model_for_critique | 252 / 252 | 500 | 450 |  | 0 |  | none | ✗ chapter, chapters, manuscript, manuscripts | instructions |
| editorial letter | critique | model_for_critique | 1,841 / 2,214 | 1,100 | 512 |  | 0 |  | none | yes | instructions |
| emotional arc | critique | model_for_characters | 5,160 / 12,704 | 700 | 512 |  | 0 |  | none | ✗ chapter, fiction | instructions |
| flag judge: grammar | critique | model_for_writing (word_suggest.get_llm) | 478 / 478 | 456 | 404 |  | 0 |  | none | yes | instructions |
| flag judge: spelling | critique | model_for_writing (word_suggest.get_llm) | 479 / 479 | 456 | 404 |  | 0 |  | none | yes | instructions |
| flag judge: style | critique | model_for_writing (word_suggest.get_llm) | 540 / 540 | 456 | 404 |  | 0 |  | none | yes | instructions |
| loose threads | critique | model_for_critique (the book check) | 1,840 / 1,840 | 1,392 | 500 |  | 0 |  | none | ✗ chapter, novel | instructions |
| open promises | critique | model_for_writing (submission_package.generate) | 143 / 147 | 500 | 458 |  | 0 |  | none | yes | instructions |
| opening hook | critique | model_for_critique (the book check) | 68 / 68 | 160 | 160 |  | 0 |  | none | yes | instructions |
| overly descriptive: chapter | critique | model_for_critique | 395 / 426 | 1,767 | 512 |  | 0 |  | none | ✗ chapter | instructions |
| overly descriptive: expand | critique | model_for_writing | 478 / 813 | 700 | 512 |  | 0 |  | none | ✗ fiction | instructions |
| overly descriptive: passage | critique | model_for_critique | 989 / 1,324 | 1,400 | 512 |  | 0 |  | none | yes | instructions |
| passage critique | critique | model_for_critique | 3,752 / 4,833 | 3,987 | 512 |  | 0 |  | once | ✗ chapter, manuscript | instructions |
| promise check | critique | model_for_critique | 3,106 / 3,106 | 2,000 | 512 |  | 0 |  | none | ✗ chapter | instructions |
| proofread | critique | model_for_proofread | 225 / 225 | 700 | 512 |  | 0 |  | none | yes | material |
| reader's eye | critique | model_for_critique | 183 / 182 | 800 | 512 |  | 0 |  | none | ✗ chapter | instructions |
| readiness judge | critique | model_for_critique (the book check's model) | 680 / 1,633 | 1,000 | 280 |  | 0 |  | none | ✗ chapter, fiction | instructions |
| relationships | critique | model_for_characters | 344 / 375 | 600 | 512 |  | 0 |  | none | ✗ chapter, fiction | instructions |
| repetition judge | critique | model_for_writing (word_suggest.get_llm) | 1,064 / 1,064 | 660 | 210 |  | 0 |  | none | yes | instructions |
| scene tension | critique | model_for_critique | 1,705 / 12,203 | 440 | 440 |  | 0 |  | none | yes | instructions |
| series recap | critique | model_for_writing | 1,136 / 3,109 | 900 | 512 |  | 0 |  | none | yes | instructions |
| story check | critique | model_for_critique | 959 / 1,485 | 1,100 | 512 |  | 0 |  | none | yes | instructions |
| story so far | critique | model_for_writing | 72 / 72 | 400 | 400 |  | 0 |  | none | ✗ chapter | instructions |
| submission package: blurb | critique | model_for_writing | 427 / 567 | 400 | 400 |  | 0 |  | none | ✗ fiction, novel | instructions |
| submission package: query | critique | model_for_writing | 517 / 657 | 600 | 512 |  | 0 |  | none | ✗ book, fiction, novel | instructions |
| submission package: synopsis | critique | model_for_writing | 1,057 / 2,664 | 900 | 512 |  | 0 |  | none | ✗ fiction, novel | instructions |
| tests tab: character test | critique | model_for_characters | 196 / 294 | 250 | 250 |  | 0 |  | none | ✗ book | instructions |
| tests tab: cold | critique | model_for_characters (the Tests tab's model) | 745 / 775 | 700 | 512 |  | 0 |  | none | yes | instructions |
| tests tab: emotion | critique | model_for_characters (the Tests tab's model) | 905 / 1,384 | 700 | 512 |  | 0 |  | none | ✗ fiction | instructions |
| tests tab: engage | critique | model_for_characters (the Tests tab's model) | 740 / 745 | 700 | 512 |  | 0 |  | none | yes | instructions |
| tests tab: facts | critique | model_for_characters (the Tests tab's model) | 877 / 1,142 | 700 | 512 |  | 0 |  | none | ✗ chapter, chapters | instructions |
| tests tab: hook | critique | model_for_characters (the Tests tab's model) | 746 / 759 | 700 | 512 |  | 0 |  | none | yes | instructions |
| tests tab: knows | critique | model_for_characters (the Tests tab's model) | 932 / 1,289 | 700 | 512 |  | 0 |  | none | ✗ chapter, fiction | instructions |
| tests tab: narration | critique | model_for_characters (the Tests tab's model) | 1,040 / 1,921 | 700 | 512 |  | 0 |  | none | ✗ chapters | instructions |
| tests tab: pace | critique | model_for_characters (the Tests tab's model) | 763 / 763 | 700 | 512 |  | 0 |  | none | ✗ fiction | instructions |
| tests tab: personality | critique | model_for_characters (the Tests tab's model) | 902 / 1,336 | 700 | 512 |  | 0 |  | none | ✗ fiction | instructions |
| tests tab: pov | critique | model_for_characters (the Tests tab's model) | 768 / 783 | 700 | 512 |  | 0 |  | none | ✗ fiction | instructions |
| tests tab: senses | critique | model_for_characters (the Tests tab's model) | 187 / 187 | 700 | 512 |  | 0 |  | none | ✗ fiction | instructions |
| tests tab: setups | critique | model_for_characters (the Tests tab's model) | 805 / 805 | 700 | 512 |  | 0 |  | none | yes | instructions |
| tests tab: tone | critique | model_for_characters (the Tests tab's model) | 748 / 762 | 700 | 512 |  | 0 |  | none | ✗ fiction | instructions |
| tests tab: voice | critique | model_for_characters (the Tests tab's model) | 160 / 202 | 700 | 512 |  | 0 |  | none | ✗ book, fiction | instructions |
| tests tab: wants | critique | model_for_characters (the Tests tab's model) | 892 / 1,356 | 700 | 512 |  | 0 |  | none | ✗ fiction | instructions |
| tests tab: who | critique | model_for_characters (the Tests tab's model) | 161 / 192 | 700 | 512 |  | 0 |  | none | ✗ book | instructions |
| voice naming | critique | the voice model (voice_naming.model_if_ready) | 235 / 491 | 80 | 80 |  | 0 |  | none | yes | instructions |
| voice reading | critique | model_for_critique (voice_profile) | 117 / 117 | 546 | 512 |  | 0 |  | none | yes | instructions |
| adaptation | drafting | model_for_writing (adaptation.get_llm) | 341 / 463 | 3,000 | 300 |  | 0 |  | none | yes | instructions |
| beat questions | drafting | model_for_writing | 155 / 212 | 300 | 300 |  | 0 | yes | once | yes | instructions |
| beat reshape | drafting | model_for_writing | 197 / 197 | 600 | 512 |  | 0 | yes | none | yes | instructions |
| beat seams | drafting | model_for_writing | 162 / 226 | 400 | 400 |  | 0 | yes | once | yes | instructions |
| beat talk | drafting | model_for_writing | 1,087 / 1,144 | 771 | 512 |  | 0 | yes | once | yes | instructions |
| draft: beat | drafting | model_for_writing (the chat's Write mode) | 1,449 / 1,577 | 1,600 | 512 |  | 0 | yes | once | ✗ chapter | instructions |
| draft: ideas for the chapter | drafting | model_for_writing | 1,732 / 1,676 | 1,200 | 463 |  | 0 | yes | once | ✗ chapter, chapters | instructions |
| draft: ideas for the story | drafting | model_for_writing | 280 / 402 | 700 | 512 |  | 0 | yes | once | ✗ chapter | instructions |
| draft: interview | drafting | model_for_writing | 1,285 / 1,483 | 900 | 512 |  | 0 | yes | once | ✗ chapter, chapters | instructions |
| draft: mend | drafting | model_for_writing | 129 / 214 | 1,600 | 512 |  | 0 | yes | once | yes | instructions |
| draft: outline | drafting | model_for_writing | 1,989 / 1,926 | 2,400 | 221 |  | 0 | yes | once | ✗ chapters | instructions |
| draft: sharpen | drafting | model_for_writing | 116 / 180 | 256 | 256 |  | 0 | yes | once | yes | instructions |
| draft: way (write again) | drafting | model_for_writing | 218 / 355 | 120 | 120 |  | 0 | yes | once | yes | instructions |
| older long-form writer: plan | drafting | model_for_writing (LongFormWriterWorker) | 1,507 / 1,919 | 2,000 | 512 |  | 0 | yes | once | ✗ chapter, chapters, fiction, manuscript | instructions |
| older long-form writer: write | drafting | model_for_writing (LongFormWriterWorker) | 541 / 981 | 848 | 400 | yes | 0 | yes | some | ✗ chapter, chapters, fiction, manuscript | instructions |
| passage pick | drafting | the chat's model | 59 / 59 | 160 | 160 |  | 0 |  | none | ✗ chapter | instructions |
| passage: rephrase | drafting | model_for_writing | 494 / 648 | 2,209 | 512 |  | 0 | yes | once | yes | instructions |
| passage: revise | drafting | model_for_writing | 1,186 / 1,928 | 716 | 420 |  | 0 | yes | once | yes | instructions |
| passage: suggest | drafting | model_for_writing | 3,678 / 4,691 | 2,692 | 512 |  | 0 |  | once | ✗ chapter, manuscript | instructions |
| plan from what was told | drafting | model_for_writing | 461 / 611 | 2,400 | 512 |  | 0 | yes | once | ✗ chapter | instructions |
| read aloud: prepare for speech | drafting | the default model (Settings ▸ AI), when “improve read-aloud” is on | 74 / 74 | 8,117 | 351 |  | 0 |  | none | yes | material |
| rephrase window | drafting | model_for_rephrase | 962 / 1,026 | 2,541 | 512 |  | 0 |  | once | yes | instructions |
| rephrase window: who speaks | drafting | model_for_rephrase | 249 / 249 | 600 | 200 |  | 0 |  | none | yes | instructions |
| rephrase: chat turn | drafting | model_for_writing | 1,529 / 1,529 | 1,500 | 512 |  | 0 |  | none | yes | instructions |
| revise: chapter | drafting | model_for_writing | 1,177 / 1,919 | 796 | 500 |  | 0 | yes | once | yes | instructions |
| revise: notes from a report | drafting | model_for_writing | 165 / 266 | 2,200 | 386 |  | 0 | yes | once | yes | instructions |
| revise: talk | drafting | model_for_writing | 180 / 301 | 300 | 300 |  | 0 | yes | once | yes | instructions |
| scene moment | drafting | model_for_writing | 78 / 78 | 180 | 180 |  | 0 |  | none | ✗ fiction | instructions |
| word suggestions | drafting | model_for_writing (word_suggest.get_llm) | 166 / 166 | 160 | 160 |  | 0 |  | none | ✗ chapter | instructions |
| word suggestions: world words | drafting | model_for_rephrase (the World Word window's model) | 1,355 / 1,355 | 1,500 | 512 |  | 0 |  | none | yes | instructions |
| summary export: plot | packages | the Export Summary window's model | 345 / 345 | 400 | 400 |  | 0 |  | none | yes | instructions |

118 tasks; 0 fail in at least one size case. At X.14's unseen model (6,000 tokens, a longest reply of 1,000, Frontier) 0 fail.

**The standard:** 11 of 118 tasks meet all four; 27 are in the bank; 26 carry the house rules once on every request; 45 say no Novel's word to a Podcast; 113 end with their own words.

## Tasks that do not meet the standard, and why

- **adaptation**: its prompt is written in its own module, outside the bank and the house rules (not one of X.12's or X.13's moves).
- **analyze: character_check**: an Analyze report: analysis_prompts.py and editorial_standards, as the Critique tab's reports; not in the bank, no house rules; to a Podcast it still says chapter, fiction (“You are an experienced fiction editor. Answer in Markdown with the sections asked for, and”).
- **analyze: claims**: an Analyze report: analysis_prompts.py and editorial_standards, as the Critique tab's reports; not in the bank, no house rules.
- **analyze: hints**: an Analyze report: analysis_prompts.py and editorial_standards, as the Critique tab's reports; not in the bank, no house rules; to a Podcast it still says chapter, chapters, fiction (“You are an experienced fiction editor. Answer in Markdown with the sections asked for, and”).
- **analyze: hook**: an Analyze report: analysis_prompts.py and editorial_standards, as the Critique tab's reports; not in the bank, no house rules.
- **analyze: plot_plan**: an Analyze report: analysis_prompts.py and editorial_standards, as the Critique tab's reports; not in the bank, no house rules; to a Podcast it still says chapter, fiction (“You are an experienced fiction editor. Answer in Markdown with the sections asked for, and”).
- **analyze: promises**: an Analyze report: analysis_prompts.py and editorial_standards, as the Critique tab's reports; not in the bank, no house rules; to a Podcast it still says chapter (“Your job is to check if chapter content adheres to the author's stated promises and mainta”).
- **analyze: prose_fit**: an Analyze report: analysis_prompts.py and editorial_standards, as the Critique tab's reports; not in the bank, no house rules; to a Podcast it still says chapter, chapters, fiction (“You are an experienced fiction editor. Answer in Markdown with the sections asked for, and”).
- **beat reshape**: in the bank; its house rules were measured and put back in X.12 (with them it read a wish as a change to the beat).
- **canon: fill an element**: its prompt is written in its own module, outside the bank and the house rules (not one of X.12's or X.13's moves).
- **chapter digest**: its prompt is written in its own module, outside the bank and the house rules (not one of X.12's or X.13's moves).
- **chapter planner: chat**: its prompt is written in its own module, outside the bank and the house rules (not one of X.12's or X.13's moves); to a Podcast it still says chapter (“Chapter prose (the actual text — use this as the primary signal for what happens in this c”).
- **character arc**: its prompt is written in its own module, outside the bank and the house rules (not one of X.12's or X.13's moves); to a Podcast it still says book, novel (“You are a developmental editor describing how one character changes across a novel. Answer”).
- **character interview**: its prompt is written in its own module, outside the bank and the house rules (not one of X.12's or X.13's moves).
- **chat: chapter_focus**: to a Podcast it still says chapter, chapters, fiction, manuscript (“=== GENRE PACING TARGETS (Literary Fiction) ===”).
- **chat: general**: to a Podcast it still says chapter, chapters, fiction, manuscript (“=== GENRE PACING TARGETS (Literary Fiction) ===”).
- **chat: plot**: to a Podcast it still says book, chapter, chapters, fiction, manuscript (“=== GENRE PACING TARGETS (Literary Fiction) ===”).
- **chat: search tools**: to a Podcast it still says chapter, chapters, fiction, manuscript (“=== GENRE PACING TARGETS (Literary Fiction) ===”).
- **chat: worldbuilding**: to a Podcast it still says chapter, chapters, fiction, manuscript (“=== GENRE PACING TARGETS (Literary Fiction) ===”).
- **chat: writer**: in the bank with the house rules, but one of its requests (a lookup round or a second step) carries none; to a Podcast it still says chapter, chapters, fiction, manuscript (“You are a research librarian for a fiction writer. The writer is about to draft a scene; y”).
- **chats: compact**: its prompt is written in its own module, outside the bank and the house rules (not one of X.12's or X.13's moves).
- **companion: fix options**: the companion's own prompts (companion.py); not in the bank, no house rules; to a Podcast it still says chapter, fiction (“You are an experienced fiction editor. You judge a passage against the author's own story ”).
- **companion: judge notes**: the companion's own prompts (companion.py); not in the bank, no house rules.
- **companion: reader pass**: the companion's own prompts (companion.py); not in the bank, no house rules; to a Podcast it still says chapter, novel (“You are an attentive first reader of a novel in progress — not an editor. You report hones”).
- **companion: three fixes**: the companion's own prompts (companion.py); not in the bank, no house rules; to a Podcast it still says chapter (“These are the open issues in a chapter:”).
- **critique: canon**: a Critique tab report: its prompt is built in chapter_analysis_agent.py with editorial_standards' HOW TO PUT A FINDING in place of the house rules, and is not in the bank (X.13 gave it the kind's words in its system and format only); to a Podcast it still says chapter, fiction (“Genre: General Fiction”).
- **critique: character**: a Critique tab report: its prompt is built in chapter_analysis_agent.py with editorial_standards' HOW TO PUT A FINDING in place of the house rules, and is not in the bank (X.13 gave it the kind's words in its system and format only); to a Podcast it still says chapter, fiction (“Genre: General Fiction”).
- **critique: dialog**: a Critique tab report: its prompt is built in chapter_analysis_agent.py with editorial_standards' HOW TO PUT A FINDING in place of the house rules, and is not in the bank (X.13 gave it the kind's words in its system and format only); to a Podcast it still says chapter, fiction, manuscript (“Genre: General Fiction”).
- **critique: grammar**: a Critique tab report: its prompt is built in chapter_analysis_agent.py with editorial_standards' HOW TO PUT A FINDING in place of the house rules, and is not in the bank (X.13 gave it the kind's words in its system and format only); to a Podcast it still says chapter, fiction (“Genre: General Fiction”).
- **critique: overall summary**: a Critique tab report: its prompt is built in chapter_analysis_agent.py with editorial_standards' HOW TO PUT A FINDING in place of the house rules, and is not in the bank (X.13 gave it the kind's words in its system and format only); to a Podcast it still says chapter, chapters, fiction, manuscript (“You are a senior developmental editor producing a manuscript-level rollup of per-chapter c”).
- **critique: pacing**: a Critique tab report: its prompt is built in chapter_analysis_agent.py with editorial_standards' HOW TO PUT A FINDING in place of the house rules, and is not in the bank (X.13 gave it the kind's words in its system and format only); to a Podcast it still says chapter, fiction (“Genre: General Fiction — Balanced prose — varied rhythm, mixed dialog and narration.”).
- **critique: plot**: a Critique tab report: its prompt is built in chapter_analysis_agent.py with editorial_standards' HOW TO PUT A FINDING in place of the house rules, and is not in the bank (X.13 gave it the kind's words in its system and format only); to a Podcast it still says chapter, fiction (“Genre: General Fiction”).
- **critique: style**: a Critique tab report: its prompt is built in chapter_analysis_agent.py with editorial_standards' HOW TO PUT A FINDING in place of the house rules, and is not in the bank (X.13 gave it the kind's words in its system and format only); to a Podcast it still says chapter, fiction (“Genre: General Fiction — Balanced prose — varied rhythm, mixed dialog and narration.”).
- **critique: tension**: a Critique tab report: its prompt is built in chapter_analysis_agent.py with editorial_standards' HOW TO PUT A FINDING in place of the house rules, and is not in the bank (X.13 gave it the kind's words in its system and format only); to a Podcast it still says chapter, fiction (“Genre: General Fiction — Balanced prose — varied rhythm, mixed dialog and narration.”).
- **critique: voice**: a Critique tab report: its prompt is built in chapter_analysis_agent.py with editorial_standards' HOW TO PUT A FINDING in place of the house rules, and is not in the bank (X.13 gave it the kind's words in its system and format only); to a Podcast it still says chapter, fiction (“Genre: General Fiction — Balanced prose — varied rhythm, mixed dialog and narration.”).
- **critique: worldbuilding**: a Critique tab report: its prompt is built in chapter_analysis_agent.py with editorial_standards' HOW TO PUT A FINDING in place of the house rules, and is not in the bank (X.13 gave it the kind's words in its system and format only); to a Podcast it still says chapter, fiction (“Genre: General Fiction”).
- **cross-manuscript continuity**: its prompt is written in its own module, outside the bank and the house rules (not one of X.12's or X.13's moves); to a Podcast it still says chapter, chapters, manuscript, manuscripts (“[CONFLICT] Carrick Down — <manuscript A> vs <manuscript B>: <the contradiction, quoting bo”).
- **draft: beat**: to a Podcast it still says chapter (“pays: the debt in chapter 7”).
- **draft: ideas for the chapter**: to a Podcast it still says chapter, chapters (“The chapters before are told in the ? person, past tense.”).
- **draft: ideas for the story**: to a Podcast it still says chapter (“For each, one idea for what could be done about it in or after this chapter. Reply {"ideas”).
- **draft: interview**: to a Podcast it still says chapter, chapters (“The chapters before are told in the ? person, past tense.”).
- **draft: outline**: to a Podcast it still says chapters (“The chapters before are told in the ? person, past tense.”).
- **editorial letter**: its prompt is written in its own module, outside the bank and the house rules (not one of X.12's or X.13's moves).
- **emotional arc**: its prompt is written in its own module, outside the bank and the house rules (not one of X.12's or X.13's moves); to a Podcast it still says chapter, fiction (“You are a careful fiction editor reading a chapter for its emotional arc. You follow what ”).
- **flag judge: grammar**: the judges' prompt (flag_judge.py), measured in X.13; not in the bank, no house rules.
- **flag judge: spelling**: the judges' prompt (flag_judge.py), measured in X.13; not in the bank, no house rules.
- **flag judge: style**: the judges' prompt (flag_judge.py), measured in X.13; not in the bank, no house rules.
- **loose threads**: its prompt is written in its own module, outside the bank and the house rules (not one of X.12's or X.13's moves); to a Podcast it still says chapter, novel (“You are a developmental editor checking a novel's outline for threads left hanging. You an”).
- **older long-form writer: plan**: to a Podcast it still says chapter, chapters, fiction, manuscript (“PROJECT TOOLS — the AUTHORITATIVE story material the author has built (characters, worldbu”).
- **older long-form writer: write**: in the bank with the house rules, but one of its requests (a lookup round or a second step) carries none; to a Podcast it still says chapter, chapters, fiction, manuscript (“PROJECT TOOLS — the AUTHORITATIVE story material the author has built (characters, worldbu”).
- **open promises**: its prompt is written in its own module, outside the bank and the house rules (not one of X.12's or X.13's moves).
- **opening hook**: its prompt is written in its own module, outside the bank and the house rules (not one of X.12's or X.13's moves).
- **overly descriptive: chapter**: overdescription.py's own prompt; not in the bank, no house rules; to a Podcast it still says chapter (“Judge each candidate. Then add up to three other sentences from the chapter that are overl”).
- **overly descriptive: expand**: overdescription.py's own prompt; not in the bank, no house rules; to a Podcast it still says fiction (“You are a fiction line editor who spots statements that tell the reader how something is i”).
- **overly descriptive: passage**: overdescription.py's own prompt; not in the bank, no house rules.
- **passage critique**: its prompt is written in its own module, outside the bank and the house rules (not one of X.12's or X.13's moves); to a Podcast it still says chapter, manuscript (“- When you quote the manuscript, quote it word for word and say which chapter; never parap”).
- **passage pick**: its prompt is written in its own module, outside the bank and the house rules (not one of X.12's or X.13's moves); to a Podcast it still says chapter (“You find the passage a writer means in their chapter. Quote, exactly as written in the cha”).
- **passage: suggest**: its prompt is written in its own module, outside the bank and the house rules (not one of X.12's or X.13's moves); to a Podcast it still says chapter, manuscript (“- When you quote the manuscript, quote it word for word and say which chapter; never parap”).
- **personality snapshot**: its prompt is written in its own module, outside the bank and the house rules (not one of X.12's or X.13's moves); to a Podcast it still says chapter (“You are a literary character analyst. Analyze how a character's personality manifests in t”); its last request ends with the project's own text, not its format.
- **plan from what was told**: to a Podcast it still says chapter (“The writer has told you the plan for Chapter 31. Their words:”).
- **plot tab: discuss**: in the bank, but no house rules are attached to it; to a Podcast it still says book, chapter, chapters (“STORY THEMES (what the book is about underneath its events — every plot suggestion should ”).
- **promise check**: its prompt is written in its own module, outside the bank and the house rules (not one of X.12's or X.13's moves); to a Podcast it still says chapter (“Your job is to check if chapter content adheres to the author's stated promises and mainta”).
- **proofread**: its prompt is written in its own module, outside the bank and the house rules (not one of X.12's or X.13's moves); its last request ends with the project's own text, not its format.
- **read aloud: prepare for speech**: its prompt is written in its own module, outside the bank and the house rules (not one of X.12's or X.13's moves); its last request ends with the project's own text, not its format.
- **reader's eye**: its prompt is written in its own module, outside the bank and the house rules (not one of X.12's or X.13's moves); to a Podcast it still says chapter (“You are an attentive first reader of a work in progress — not an editor. You report honest”).
- **readiness judge**: its prompt is written in its own module, outside the bank and the house rules (not one of X.12's or X.13's moves); to a Podcast it still says chapter, fiction (“You are an experienced fiction editor reviewing an automatic checker's flags in one chapte”).
- **relationships**: its prompt is written in its own module, outside the bank and the house rules (not one of X.12's or X.13's moves); to a Podcast it still says chapter, fiction (“You are a careful fiction editor reading how two characters see each other in one chapter.”).
- **repetition judge**: its prompt is written in its own module, outside the bank and the house rules (not one of X.12's or X.13's moves).
- **rephrase window**: the Rephrase window (rephrasing_agent.py, over 3,000 lines): its own prompts; its chat turn and who-speaks request carry no house rules.
- **rephrase window: who speaks**: the Rephrase window (rephrasing_agent.py, over 3,000 lines): its own prompts; its chat turn and who-speaks request carry no house rules.
- **rephrase: chat turn**: its prompt is written in its own module, outside the bank and the house rules (not one of X.12's or X.13's moves).
- **research brief**: its prompt is written in its own module, outside the bank and the house rules (not one of X.12's or X.13's moves); to a Podcast it still says chapter, chapters, fiction, manuscript (“You are a research librarian for a fiction writer. The writer is about to draft a scene; y”).
- **scene moment**: its prompt is written in its own module, outside the bank and the house rules (not one of X.12's or X.13's moves); to a Podcast it still says fiction (“You summarise fiction for an editor. Be factual and brief; use the characters' names; no a”).
- **scene tension**: its prompt is written in its own module, outside the bank and the house rules (not one of X.12's or X.13's moves).
- **search summary (older index)**: its prompt is written in its own module, outside the bank and the house rules (not one of X.12's or X.13's moves); to a Podcast it still says chapter (“Focus on information that would be helpful while writing a specific scene or chapter.”).
- **series recap**: its prompt is written in its own module, outside the bank and the house rules (not one of X.12's or X.13's moves).
- **story check**: its prompt is written in its own module, outside the bank and the house rules (not one of X.12's or X.13's moves).
- **story memory: decisions**: its prompt is written in its own module, outside the bank and the house rules (not one of X.12's or X.13's moves); to a Podcast it still says fiction (“You keep a fiction writer's story bible. You extract only decisions the writer has clearly”).
- **story so far**: its prompt is written in its own module, outside the bank and the house rules (not one of X.12's or X.13's moves); to a Podcast it still says chapter (“You summarise a writer's chapter for their own notes. You never invent.”).
- **submission package: blurb**: submission_package.py's own prompts, for a finished book; not in the bank, no house rules; to a Podcast it still says fiction, novel (“THE BOOK: The Lantern Coast, a literary fiction novel of about 75,000 words, by A. Sweep.”).
- **submission package: query**: submission_package.py's own prompts, for a finished book; not in the bank, no house rules; to a Podcast it still says book, fiction, novel (“THE BOOK: The Lantern Coast, a literary fiction novel of about 75,000 words, by A. Sweep.”).
- **submission package: synopsis**: submission_package.py's own prompts, for a finished book; not in the bank, no house rules; to a Podcast it still says fiction, novel (“THE BOOK: The Lantern Coast, a literary fiction novel of about 75,000 words, by A. Sweep.”).
- **summary export: plot**: its prompt is written in its own module, outside the bank and the house rules (not one of X.12's or X.13's moves).
- **tests tab: character test**: a Tests tab reading (character_tests._ask): the pattern right_context.md calls right (fitted, the passage first, the format last) with its own rules; not in the bank, no house rules; to a Podcast it still says book (“HOW THEY SPEAK (their own lines from the book, exactly as written):”).
- **tests tab: cold**: a Tests tab reading (character_tests._ask): the pattern right_context.md calls right (fitted, the passage first, the format last) with its own rules; not in the bank, no house rules.
- **tests tab: emotion**: a Tests tab reading (character_tests._ask): the pattern right_context.md calls right (fitted, the passage first, the format last) with its own rules; not in the bank, no house rules; to a Podcast it still says fiction (“You are a careful fiction editor reading for what the characters feel. You report only wha”).
- **tests tab: engage**: a Tests tab reading (character_tests._ask): the pattern right_context.md calls right (fitted, the passage first, the format last) with its own rules; not in the bank, no house rules.
- **tests tab: facts**: a Tests tab reading (character_tests._ask): the pattern right_context.md calls right (fitted, the passage first, the format last) with its own rules; not in the bank, no house rules; to a Podcast it still says chapter, chapters (“THE FACTS SO FAR (numbered; from the chapters before this passage and the character sheets”).
- **tests tab: hook**: a Tests tab reading (character_tests._ask): the pattern right_context.md calls right (fitted, the passage first, the format last) with its own rules; not in the bank, no house rules.
- **tests tab: knows**: a Tests tab reading (character_tests._ask): the pattern right_context.md calls right (fitted, the passage first, the format last) with its own rules; not in the bank, no house rules; to a Podcast it still says chapter, fiction (“You are a careful fiction editor keeping track of what each character knows. You use only ”).
- **tests tab: narration**: a Tests tab reading (character_tests._ask): the pattern right_context.md calls right (fitted, the passage first, the format last) with its own rules; not in the bank, no house rules; to a Podcast it still says chapters (“THE NARRATORS AND HOW THEY TELL IT (narration from their other chapters):”).
- **tests tab: pace**: a Tests tab reading (character_tests._ask): the pattern right_context.md calls right (fitted, the passage first, the format last) with its own rules; not in the bank, no house rules; to a Podcast it still says fiction (“You are a careful fiction editor reading for tension: how much is at stake for the reader ”).
- **tests tab: personality**: a Tests tab reading (character_tests._ask): the pattern right_context.md calls right (fitted, the passage first, the format last) with its own rules; not in the bank, no house rules; to a Podcast it still says fiction (“You are a careful fiction editor reading for character. You say what the passage shows of ”).
- **tests tab: pov**: a Tests tab reading (character_tests._ask): the pattern right_context.md calls right (fitted, the passage first, the format last) with its own rules; not in the bank, no house rules; to a Podcast it still says fiction (“You are a careful fiction editor reading for point of view. For each paragraph you say who”).
- **tests tab: senses**: a Tests tab reading (character_tests._ask): the pattern right_context.md calls right (fitted, the passage first, the format last) with its own rules; not in the bank, no house rules; to a Podcast it still says fiction (“You sort words for a fiction editor. For each numbered phrase, say whether it describes so”).
- **tests tab: setups**: a Tests tab reading (character_tests._ask): the pattern right_context.md calls right (fitted, the passage first, the format last) with its own rules; not in the bank, no house rules.
- **tests tab: tone**: a Tests tab reading (character_tests._ask): the pattern right_context.md calls right (fitted, the passage first, the format last) with its own rules; not in the bank, no house rules; to a Podcast it still says fiction (“You are a careful fiction editor reading for tone: the mood the passage puts a reader in t”).
- **tests tab: voice**: a Tests tab reading (character_tests._ask): the pattern right_context.md calls right (fitted, the passage first, the format last) with its own rules; not in the bank, no house rules; to a Podcast it still says book, fiction (“You are a careful fiction editor listening for a character's voice. You compare lines with”).
- **tests tab: wants**: a Tests tab reading (character_tests._ask): the pattern right_context.md calls right (fitted, the passage first, the format last) with its own rules; not in the bank, no house rules; to a Podcast it still says fiction (“You are a careful fiction editor reading an exchange for what each speaker is after. You s”).
- **tests tab: who**: a Tests tab reading (character_tests._ask): the pattern right_context.md calls right (fitted, the passage first, the format last) with its own rules; not in the bank, no house rules; to a Podcast it still says book (“THE SPEAKERS AND THEIR USUAL LINES (from elsewhere in the book):”).
- **voice naming**: its prompt is written in its own module, outside the bank and the house rules (not one of X.12's or X.13's moves).
- **voice reading**: its prompt is written in its own module, outside the bank and the house rules (not one of X.12's or X.13's moves).
- **word suggestions**: its prompt is written in its own module, outside the bank and the house rules (not one of X.12's or X.13's moves); to a Podcast it still says chapter (“The word “trad” is overused. It appears 8 times in this chapter, so the writer wants varie”).
- **word suggestions: world words**: its prompt is written in its own module, outside the bank and the house rules (not one of X.12's or X.13's moves).
- **world check**: its prompt is written in its own module, outside the bank and the house rules (not one of X.12's or X.13's moves).
- **world: character profile**: the world and character cards' own prompts (field_synthesizer, character_profile); not in the bank, no house rules; to a Podcast it still says manuscript (“You are analyzing the character "Mara Penhallow" from a manuscript.”); its last request ends with the project's own text, not its format.
- **world: strengthen a field**: the world and character cards' own prompts (field_synthesizer, character_profile); not in the bank, no house rules; to a Podcast it still says manuscript (“Describe The Lantern Guild based on the manuscript evidence. Include concrete details: wha”); its last request ends with the project's own text, not its format.
