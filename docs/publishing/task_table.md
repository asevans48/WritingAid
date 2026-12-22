# Every task's request (pieces X.1 and X.14)

Written by `scripts/task_table.py` from the sweep (`tests/test_every_task_fits.py`) on the invented big project. Do not edit by hand: run the script.

* **Instructions, short / full**: words in the request that are not the project's own text (its chapters, chat, reports, digests), at a million-token context, as a Small model and as a Large one. Lists the app builds from the project's notes (characters, places) count as instructions here.
* **Reply asked**: the most tokens the task asks for in one request; **lowest given**: the least it was given in any case (the model's longest reply and the guard lower it).
* **Fails**: how many of the eighteen size cases (six contexts by three longest replies, at the matching tier) fail a check; `fits_baseline.json` says which and why.

* **The standard** (X.14, `tests/fits/standard.py`; right_context.md's standard for prompts, read from what is sent at a million-token context): **Bank**, its instructions come from the prompt bank; **House rules**, every request carries them once (`none`, `some` or `twice` otherwise); **Kind**, sent for a Podcast it says no word a Novel would use (✗ and the words, listed below, otherwise); **Ends**, its last request ends with the task's own words (its format), not the project's text.

| Task | Area | Model setting | Instructions, short / full | Reply asked | Lowest given | Searches | Fails (of 18) | Bank | House rules | Kind | Ends |
|---|---|---|---|---|---|---|---|---|---|---|---|
| canon: fill an element | chat | model_for_characters / model_for_worldbuilding | 181 / 230 | 700 | 512 |  | 0 | yes | once | yes | instructions |
| chapter planner: chat | chat | model_for_plot (task_model.chosen('plot')) | 2,805 / 2,862 | 4,000 | 367 |  | 0 | yes | once | yes | instructions |
| character arc | chat | model_for_characters | 327 / 404 | 500 | 500 |  | 0 | yes | once | yes | instructions |
| character interview | chat | model_for_characters | 303 / 544 | 250 | 250 |  | 0 | yes | once | yes | instructions |
| chat: chapter_focus | chat | model_for_plot | 4,535 / 7,166 | 2,000 | 300 | yes | 0 | yes | once | yes | instructions |
| chat: general | chat | model_for_general | 5,516 / 10,221 | 2,000 | 300 | yes | 0 | yes | once | yes | instructions |
| chat: plot | chat | model_for_plot | 7,747 / 11,973 | 2,000 | 300 | yes | 0 | yes | once | yes | instructions |
| chat: search tools | chat | model_for_general | 5,442 / 10,124 | 2,000 | 300 | yes | 0 | yes | once | yes | instructions |
| chat: worldbuilding | chat | model_for_general | 5,786 / 7,949 | 2,000 | 300 | yes | 0 | yes | once | yes | instructions |
| chat: writer | chat | model_for_rephrase (Write mode) | 1,264 / 1,668 | 3,301 | 300 | yes | 0 | yes | once | yes | instructions |
| chats: compact | chat | model_for_general | 2,169 / 2,218 | 500 | 500 |  | 0 | yes | once | yes | instructions |
| personality snapshot | chat | model_for_characters | 280 / 358 | 1,500 | 512 |  | 0 | yes | once | yes | instructions |
| plot tab: discuss | chat | model_for_plot | 3,313 / 4,726 | 1,500 | 300 |  | 0 | yes | once | yes | instructions |
| research brief | chat | model_for_research | 1,264 / 1,668 | 1,375 | 512 | yes | 0 | yes | once | yes | instructions |
| search summary (older index) | chat | the index's own model | 1,643 / 1,700 | 500 | 441 | yes | 0 | yes | once | yes | instructions |
| story memory: decisions | chat | the chat's model | 183 / 232 | 160 | 160 |  | 0 | yes | once | yes | instructions |
| world check | chat | model_for_worldbuilding | 287 / 336 | 612 | 512 |  | 0 | yes | once | yes | instructions |
| world: character profile | chat | model_for_characters | 387 / 436 | 500 | 500 |  | 0 | yes | once | yes | instructions |
| world: strengthen a field | chat | model_for_worldbuilding (field_synthesizer.get_llm_client) | 323 / 372 | 200 | 200 | yes | 0 | yes | once | yes | instructions |
| analyze: character_check | critique | model_for_critique | 3,925 / 4,079 | 2,048 | 512 |  | 0 | yes | once | yes | instructions |
| analyze: claims | critique | model_for_critique | 365 / 615 | 400 | 400 |  | 0 | yes | none | yes | instructions |
| analyze: hints | critique | model_for_critique | 635 / 789 | 2,048 | 512 |  | 0 | yes | once | yes | instructions |
| analyze: hook | critique | model_for_critique | 375 / 501 | 200 | 200 |  | 0 | yes | once | yes | instructions |
| analyze: plot_plan | critique | model_for_critique | 3,525 / 3,679 | 2,048 | 512 |  | 0 | yes | once | yes | instructions |
| analyze: promises | critique | model_for_critique | 3,163 / 3,241 | 2,000 | 512 |  | 0 | yes | once | yes | instructions |
| analyze: prose_fit | critique | model_for_critique | 604 / 758 | 2,048 | 512 |  | 0 | yes | once | yes | instructions |
| article package: headlines | critique | model_for_writing (word_suggest.get_llm, the standfirst's) | 228 / 277 | 220 | 220 |  | 0 | yes | once | yes | instructions |
| article package: pitch | critique | model_for_writing (word_suggest.get_llm, the standfirst's) | 250 / 299 | 260 | 260 |  | 0 | yes | once | yes | instructions |
| chapter digest | critique | model_for_critique | 309 / 358 | 1,800 | 512 |  | 0 | yes | once | yes | instructions |
| companion: fix options | critique | the companion's model (model_for_writing) | 664 / 875 | 700 | 512 |  | 0 | yes | once | ✗ chapter, fiction | instructions |
| companion: judge notes | critique | the companion's model (model_for_critique) | 1,602 / 1,663 | 240 | 240 |  | 0 | yes | once | yes | instructions |
| companion: reader pass | critique | the companion's model (model_for_critique) | 211 / 260 | 700 | 512 |  | 0 | yes | once | ✗ chapter, novel | instructions |
| companion: three fixes | critique | the companion's model (model_for_critique) | 890 / 939 | 160 | 160 |  | 0 | yes | once | ✗ chapter | instructions |
| critique: canon | critique | model_for_critique | 1,226 / 1,380 | 1,965 | 512 |  | 0 | yes | once | yes | instructions |
| critique: character | critique | model_for_critique | 571 / 2,586 | 1,926 | 300 |  | 0 | yes | once | yes | instructions |
| critique: dialog | critique | model_for_critique | 1,969 / 2,123 | 1,720 | 512 |  | 0 | yes | once | yes | instructions |
| critique: grammar | critique | model_for_critique | 1,144 / 1,298 | 1,720 | 512 |  | 0 | yes | once | yes | instructions |
| critique: overall summary | critique | model_for_critique | 5,308 / 5,386 | 900 | 512 |  | 0 | yes | once | yes | instructions |
| critique: pacing | critique | model_for_critique | 1,349 / 1,806 | 1,720 | 512 |  | 0 | yes | once | yes | instructions |
| critique: plot | critique | model_for_critique | 1,267 / 1,421 | 1,965 | 512 |  | 0 | yes | once | yes | instructions |
| critique: style | critique | model_for_critique | 1,269 / 1,726 | 1,720 | 512 |  | 0 | yes | once | yes | instructions |
| critique: tension | critique | model_for_critique | 1,288 / 1,745 | 1,720 | 512 |  | 0 | yes | once | yes | instructions |
| critique: voice | critique | model_for_critique | 1,303 / 1,760 | 1,720 | 512 |  | 0 | yes | once | yes | instructions |
| critique: worldbuilding | critique | model_for_critique | 443 / 2,462 | 1,600 | 400 |  | 0 | yes | once | yes | instructions |
| cross-manuscript continuity | critique | model_for_critique | 281 / 330 | 500 | 450 |  | 0 | yes | once | yes | instructions |
| editorial letter | critique | model_for_critique | 1,901 / 2,352 | 1,100 | 512 |  | 0 | yes | once | yes | instructions |
| emotional arc | critique | model_for_characters | 5,189 / 12,733 | 700 | 512 |  | 0 | yes | once | yes | instructions |
| flag judge: grammar | critique | model_for_writing (word_suggest.get_llm) | 507 / 556 | 456 | 404 |  | 0 | yes | once | yes | instructions |
| flag judge: spelling | critique | model_for_writing (word_suggest.get_llm) | 508 / 557 | 456 | 404 |  | 0 | yes | once | yes | instructions |
| flag judge: style | critique | model_for_writing (word_suggest.get_llm) | 569 / 618 | 456 | 404 |  | 0 | yes | once | yes | instructions |
| loose threads | critique | model_for_critique (the book check) | 1,869 / 1,918 | 1,392 | 500 |  | 0 | yes | once | yes | instructions |
| open promises | critique | model_for_writing (submission_package.generate) | 172 / 225 | 500 | 458 |  | 0 | yes | once | yes | instructions |
| opening hook | critique | model_for_critique (the book check) | 97 / 146 | 160 | 160 |  | 0 | yes | once | yes | instructions |
| overly descriptive: chapter | critique | model_for_critique | 424 / 504 | 1,767 | 512 |  | 0 | yes | once | yes | instructions |
| overly descriptive: expand | critique | model_for_writing | 528 / 927 | 700 | 512 |  | 0 | yes | once | yes | instructions |
| overly descriptive: passage | critique | model_for_critique | 1,039 / 1,438 | 1,400 | 512 |  | 0 | yes | once | yes | instructions |
| paper package: abstract | critique | model_for_writing (word_suggest.get_llm, the standfirst's) | 174 / 174 | 440 | 440 |  | 0 | yes | none | yes | instructions |
| passage critique | critique | model_for_critique | 3,738 / 4,841 | 3,987 | 512 |  | 0 | yes | once | yes | instructions |
| promise check | critique | model_for_critique | 3,166 / 3,244 | 2,000 | 512 |  | 0 | yes | once | yes | instructions |
| proofread | critique | model_for_proofread | 254 / 303 | 700 | 512 |  | 0 | yes | once | yes | instructions |
| reader's eye | critique | model_for_critique | 243 / 320 | 800 | 512 |  | 0 | yes | once | yes | instructions |
| readiness judge | critique | model_for_critique (the book check's model) | 709 / 1,711 | 1,000 | 280 |  | 0 | yes | once | yes | instructions |
| relationships | critique | model_for_characters | 373 / 404 | 600 | 512 |  | 0 | yes | once | yes | instructions |
| repetition judge | critique | model_for_writing (word_suggest.get_llm) | 1,093 / 1,142 | 660 | 210 |  | 0 | yes | once | yes | instructions |
| scene tension | critique | model_for_critique | 1,734 / 12,281 | 440 | 440 |  | 0 | yes | once | yes | instructions |
| series recap | critique | model_for_writing | 1,196 / 3,247 | 900 | 512 |  | 0 | yes | once | yes | instructions |
| story check | critique | model_for_critique | 988 / 1,563 | 1,100 | 512 |  | 0 | yes | once | yes | instructions |
| story so far | critique | model_for_writing | 132 / 210 | 400 | 400 |  | 0 | yes | once | yes | instructions |
| submission package: blurb | critique | model_for_writing | 456 / 645 | 400 | 400 |  | 0 | yes | once | ✗ novel | instructions |
| submission package: query | critique | model_for_writing | 546 / 735 | 600 | 512 |  | 0 | yes | once | ✗ book, novel | instructions |
| submission package: synopsis | critique | model_for_writing | 1,086 / 2,742 | 900 | 512 |  | 0 | yes | once | ✗ novel | instructions |
| tests tab: character test | critique | model_for_characters | 249 / 405 | 250 | 250 |  | 0 | yes | once | yes | instructions |
| tests tab: cold | critique | model_for_characters (the Tests tab's model) | 774 / 804 | 700 | 512 |  | 0 | yes | once | yes | instructions |
| tests tab: emotion | critique | model_for_characters (the Tests tab's model) | 905 / 1,384 | 700 | 512 |  | 0 | yes | none | yes | instructions |
| tests tab: engage | critique | model_for_characters (the Tests tab's model) | 769 / 774 | 700 | 512 |  | 0 | yes | once | yes | instructions |
| tests tab: facts | critique | model_for_characters (the Tests tab's model) | 906 / 1,171 | 700 | 512 |  | 0 | yes | once | yes | instructions |
| tests tab: hook | critique | model_for_characters (the Tests tab's model) | 746 / 759 | 700 | 512 |  | 0 | yes | none | yes | instructions |
| tests tab: knows | critique | model_for_characters (the Tests tab's model) | 932 / 1,289 | 700 | 512 |  | 0 | yes | none | yes | instructions |
| tests tab: narration | critique | model_for_characters (the Tests tab's model) | 1,069 / 1,950 | 700 | 512 |  | 0 | yes | once | yes | instructions |
| tests tab: objections | critique | model_for_characters (the Tests tab's model) | 180 / 229 | 700 | 512 |  | 0 | yes | once | yes | instructions |
| tests tab: pace | critique | model_for_characters (the Tests tab's model) | 792 / 792 | 700 | 512 |  | 0 | yes | once | yes | instructions |
| tests tab: personality | critique | model_for_characters (the Tests tab's model) | 931 / 1,365 | 700 | 512 |  | 0 | yes | once | yes | instructions |
| tests tab: pov | critique | model_for_characters (the Tests tab's model) | 797 / 812 | 700 | 512 |  | 0 | yes | once | yes | instructions |
| tests tab: senses | critique | model_for_characters (the Tests tab's model) | 216 / 216 | 700 | 512 |  | 0 | yes | once | yes | instructions |
| tests tab: setups | critique | model_for_characters (the Tests tab's model) | 805 / 805 | 700 | 512 |  | 0 | yes | none | yes | instructions |
| tests tab: tone | critique | model_for_characters (the Tests tab's model) | 777 / 791 | 700 | 512 |  | 0 | yes | once | yes | instructions |
| tests tab: voice | critique | model_for_characters (the Tests tab's model) | 189 / 231 | 700 | 512 |  | 0 | yes | once | yes | instructions |
| tests tab: wants | critique | model_for_characters (the Tests tab's model) | 892 / 1,356 | 700 | 512 |  | 0 | yes | none | yes | instructions |
| tests tab: who | critique | model_for_characters (the Tests tab's model) | 190 / 221 | 700 | 512 |  | 0 | yes | once | yes | instructions |
| voice naming | critique | the voice model (voice_naming.model_if_ready) | 264 / 520 | 80 | 80 |  | 0 | yes | once | yes | instructions |
| voice reading | critique | model_for_critique (voice_profile) | 146 / 195 | 546 | 512 |  | 0 | yes | once | yes | instructions |
| adaptation | drafting | model_for_writing (adaptation.get_llm) | 391 / 577 | 3,000 | 300 |  | 0 | yes | once | yes | instructions |
| audio export: format for speech | drafting | the default model (Settings ▸ AI), when “Format text for speech” is ticked | 83 / 132 | 4,963 | 180 |  | 0 | yes | once | yes | instructions |
| beat questions | drafting | model_for_writing | 155 / 212 | 300 | 300 |  | 0 | yes | once | yes | instructions |
| beat reshape | drafting | model_for_writing | 197 / 197 | 600 | 512 |  | 0 | yes | none | yes | instructions |
| beat seams | drafting | model_for_writing | 162 / 226 | 400 | 400 |  | 0 | yes | once | yes | instructions |
| beat talk | drafting | model_for_writing | 1,087 / 1,144 | 771 | 512 |  | 0 | yes | once | yes | instructions |
| draft: beat | drafting | model_for_writing (the chat's Write mode) | 1,449 / 1,577 | 1,600 | 512 |  | 0 | yes | once | yes | instructions |
| draft: ideas for the chapter | drafting | model_for_writing | 1,732 / 1,676 | 1,200 | 463 |  | 0 | yes | once | yes | instructions |
| draft: ideas for the story | drafting | model_for_writing | 280 / 402 | 700 | 512 |  | 0 | yes | once | yes | instructions |
| draft: interview | drafting | model_for_writing | 1,285 / 1,483 | 900 | 512 |  | 0 | yes | once | yes | instructions |
| draft: mend | drafting | model_for_writing | 129 / 214 | 1,600 | 512 |  | 0 | yes | once | yes | instructions |
| draft: outline | drafting | model_for_writing | 1,989 / 1,926 | 2,400 | 221 |  | 0 | yes | once | yes | instructions |
| draft: sharpen | drafting | model_for_writing | 116 / 180 | 256 | 256 |  | 0 | yes | once | yes | instructions |
| draft: way (write again) | drafting | model_for_writing | 218 / 355 | 120 | 120 |  | 0 | yes | once | yes | instructions |
| older long-form writer: plan | drafting | model_for_writing (LongFormWriterWorker) | 1,507 / 1,919 | 2,000 | 512 |  | 0 | yes | once | yes | instructions |
| older long-form writer: write | drafting | model_for_writing (LongFormWriterWorker) | 541 / 981 | 848 | 400 | yes | 0 | yes | once | yes | instructions |
| passage pick | drafting | the chat's model | 88 / 137 | 160 | 160 |  | 0 | yes | once | yes | instructions |
| passage: rephrase | drafting | model_for_writing | 494 / 648 | 2,209 | 512 |  | 0 | yes | once | yes | instructions |
| passage: revise | drafting | model_for_writing | 1,186 / 1,928 | 716 | 420 |  | 0 | yes | once | yes | instructions |
| passage: suggest | drafting | model_for_writing | 3,664 / 4,703 | 2,692 | 512 |  | 0 | yes | once | yes | instructions |
| plan from what was told | drafting | model_for_writing | 461 / 611 | 2,400 | 512 |  | 0 | yes | once | yes | instructions |
| read aloud: prepare for speech | drafting | the default model (Settings ▸ AI), when “improve read-aloud” is on | 103 / 152 | 8,117 | 351 |  | 0 | yes | once | yes | instructions |
| rephrase window | drafting | model_for_rephrase | 962 / 1,026 | 2,541 | 512 |  | 0 | yes | once | yes | instructions |
| rephrase window: who speaks | drafting | model_for_rephrase | 278 / 327 | 600 | 200 |  | 0 | yes | once | yes | instructions |
| rephrase: chat turn | drafting | model_for_writing | 1,847 / 1,911 | 1,500 | 512 |  | 0 | yes | once | yes | instructions |
| revise: chapter | drafting | model_for_writing | 1,177 / 1,919 | 796 | 500 |  | 0 | yes | once | yes | instructions |
| revise: notes from a report | drafting | model_for_writing | 165 / 266 | 2,200 | 386 |  | 0 | yes | once | yes | instructions |
| revise: talk | drafting | model_for_writing | 180 / 301 | 300 | 300 |  | 0 | yes | once | yes | instructions |
| scene moment | drafting | model_for_writing | 138 / 216 | 180 | 180 |  | 0 | yes | once | yes | instructions |
| word suggestions | drafting | model_for_writing (word_suggest.get_llm) | 195 / 244 | 160 | 160 |  | 0 | yes | once | yes | instructions |
| word suggestions: world words | drafting | model_for_rephrase (the World Word window's model) | 1,384 / 1,433 | 1,500 | 512 |  | 0 | yes | once | yes | instructions |
| summary export: plot | packages | the Export Summary window's model | 374 / 423 | 400 | 400 |  | 0 | yes | once | yes | instructions |
| studio: a card's actions | studio | the Studio's model (the window's llm provider) | 1,499 / 2,626 | 1,800 | 512 | yes | 0 | yes | once | yes | instructions |
| studio: action summary | studio | the Studio's model (the window's llm provider) | 84 / 133 | 300 | 300 |  | 0 | yes | once | yes | instructions |
| studio: card chat | studio | the Studio's model (the window's llm provider) | 5,740 / 5,847 | 1,500 | 512 |  | 0 | yes | once | yes | instructions |
| studio: enrich an action | studio | the Studio's model (the window's llm provider) | 1,551 / 1,600 | 900 | 512 | yes | 0 | yes | once | yes | instructions |
| studio: export tip | studio | the Studio's model (the window's llm provider) | 82 / 139 | 300 | 300 |  | 0 | yes | once | yes | instructions |
| studio: fill from a chapter | studio | the Studio's model (the window's llm provider) | 2,205 / 3,318 | 3,103 | 340 | yes | 0 | yes | once | yes | instructions |
| studio: fill from the plan | studio | the Studio's model (the window's llm provider) | 2,526 / 3,639 | 5,126 | 438 | yes | 0 | yes | once | yes | instructions |
| studio: find the passage | studio | the Studio's model (the window's llm provider) | 231 / 280 | 800 | 512 |  | 0 | yes | once | yes | instructions |
| studio: refine the prompt (image) | studio | the Studio's model (the window's llm provider) | 641 / 690 | 600 | 512 |  | 0 | yes | once | yes | instructions |
| studio: refine the prompt (video) | studio | the Studio's model (the window's llm provider) | 658 / 707 | 600 | 512 |  | 0 | yes | once | yes | instructions |
| studio: rewrite a card | studio | the Studio's model (the window's llm provider) | 4,871 / 5,998 | 600 | 512 | yes | 0 | yes | once | yes | instructions |
| studio: slide assistant | studio | the Studio's model (the window's llm provider) | 1,719 / 1,826 | 1,200 | 512 |  | 0 | yes | once | yes | instructions |

135 tasks; 0 fail in at least one size case. At X.14's unseen model (6,000 tokens, a longest reply of 1,000, Frontier) 0 fail.

**The standard:** 121 of 135 tasks meet all four; 135 are in the bank; 127 carry the house rules once on every request; 129 say no Novel's word to a Podcast; 135 end with their own words.

## Tasks that do not meet the standard, and why

- **analyze: claims**: in the bank, but no house rules are attached to it.
- **beat reshape**: in the bank; its house rules were measured and put back in X.12 (with them it read a wish as a change to the beat).
- **companion: fix options**: to a Podcast it still says chapter, fiction (“You are an experienced fiction editor. You judge a passage against the author's own story ”).
- **companion: reader pass**: to a Podcast it still says chapter, novel (“You are an attentive first reader of a novel in progress — not an editor. You report hones”).
- **companion: three fixes**: to a Podcast it still says chapter (“These are the open issues in a chapter:”).
- **paper package: abstract**: in the bank, but no house rules are attached to it.
- **submission package: blurb**: to a Podcast it still says novel (“THE BOOK: The Lantern Coast, a literary fiction novel of about 75,000 words, by A. Sweep.”).
- **submission package: query**: to a Podcast it still says book, novel (“THE BOOK: The Lantern Coast, a literary fiction novel of about 75,000 words, by A. Sweep.”).
- **submission package: synopsis**: to a Podcast it still says novel (“THE BOOK: The Lantern Coast, a literary fiction novel of about 75,000 words, by A. Sweep.”).
- **tests tab: emotion**: in the bank, but no house rules are attached to it.
- **tests tab: hook**: in the bank, but no house rules are attached to it.
- **tests tab: knows**: in the bank, but no house rules are attached to it.
- **tests tab: setups**: in the bank, but no house rules are attached to it.
- **tests tab: wants**: in the bank, but no house rules are attached to it.
