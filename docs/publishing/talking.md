# Phase TK: talk to it, and write by voice

Planned 25 December 2026, by Fable 5.2. **A plan only. Nothing here is
built, and nothing is to be built until the writer says so** (the writer,
25 Dec: "plan this. DO NOT code it.").

The writer asked: "are there ways to make the chats more conversational?
I'd like to add a microphone to the chat to allow users to dictate
commands and questions. is it possible to also allow users to write via
dictation? is there an auto-correct we can use? plan this. DO NOT code
it. USE the device speech to text where possible."

## The short answers

1. **A microphone in Chat.** There is one already: 🎤 beside Send
   (Ctrl+Shift+V). It never wrote what it heard until LF.27 (24 Dec), and
   since LF.31 (25 Dec) it starts the Mac's own Dictation when no speech
   engine is installed. It is a small button with nothing to say what it
   does, where the words go or whether it is listening. The plan makes it
   plain (TK.1, TK.2).
2. **Writing by dictation.** Yes. With the computer's own dictation the
   words go where the cursor is, so they can go in the chapter. Today the
   only way in is Chat's 🎤, which is the wrong place to look for it. The
   plan gives Write its own "Dictate" (TK.3, TK.4).
3. **Auto-correct.** Nothing in the app corrects as you type today; it
   only marks. Three things can do it, and the plan uses them in this
   order: the computer's own correction (on a Mac, the one that corrects
   in Notes; the app can reach it, checked 25 Dec), the dictionaries the
   app already has for its marks, and the project's own names. It is
   careful by design, because it changes your words (TK.5, TK.6).
4. **More conversational chats.** Six things, in the order they help
   most: the reply appears as it is written (TK.7); Chat does what you
   name with no model at all (TK.8); it can read its reply aloud (TK.9);
   speak, hear, speak again without touching the mouse (TK.10); a spoken
   question gets a short spoken-style answer and one question back when
   it is unclear (TK.11); and a change is always asked first, in the
   chat, as it is now.

## What was found (read on 25 Dec; nothing was started or run)

- **Chat's 🎤** is `ChatWidget.mic_button` (`src/ui/chat_widget.py` near
  line 865), in view beside Send. `src/ui/voice_heard.py` takes what was
  heard: words that begin "write" go in the open chapter; all others go
  to Chat and are **sent at once** unless that would lose or replace your
  words, in which case they wait in the box.
- **Speech engines** (`src/services/stt_service.py`): Whisper and
  Moonshine (on the computer, if installed; neither is in this project's
  `venv` or `.venv`), the computer's own (LF.31), Google (online, asked
  about first since LF.31). Auto-detect's order today: Whisper,
  Moonshine, the computer's own, Google.
- **Two kinds of speech to text**, and they allow different things:

  | Kind | Which | What happens | What it cannot do |
  |---|---|---|---|
  | The computer types for you | macOS Dictation; Windows voice typing | Words appear at the cursor as you speak; the computer adds punctuation and takes "new line" | The app is not told what was said or when you stopped, so it cannot send for you or act on a spoken command by itself |
  | The app hears the words | Whisper, Moonshine, Google | The app gets the words after you pause, and can send them, act on them or put them in the chapter | Nothing appears until you pause; a model must be installed, or the words go online |

- **The computer's own, by computer:**

  | Computer | Its own speech to text | How the app reaches it | State |
  |---|---|---|---|
  | Mac | Dictation | Asks macOS to start it (`startDictation:`) | Built in LF.31. **Never tried in the running app** |
  | Mac | Apple's recogniser on the device | Needs the permission wording in the program's bundle; Python, Terminal and VS Code have none, and macOS closes a program that asks without it | Not used. Possible only with a small helper app (TK.14) |
  | Windows | Voice typing (Windows key with H) | The app would press the keys for the writer | Not built; cannot be tried on this Mac (TK.15) |
  | Chromebook, Linux | Usually none the app can reach | | Typing always works; Whisper "tiny" or "base" if the writer installs it |

- **Auto-correct.** The app has `pyspellchecker`, `pyenchant` and
  LanguageTool, used for marks and suggestions
  (`src/utils/spell_checker.py`, `SpellChecker.suggest`), and the book's
  own spelling (`src/utils/spelling_auto.py`: British and older forms). No
  code changes a word by itself. macOS's own correction,
  `NSSpellChecker.correctionForWordRange…`, answers from this project's
  Python (asked on 25 Dec; no permission is needed and nothing leaves the
  computer). macOS Dictation also punctuates and corrects what it types,
  by itself.
- **Chat's replies** arrive whole, after the model has finished: nothing
  in `chat_widget.py` or `chat_side.py` shows a reply as it is written.
  Nothing reads a reply aloud. Read aloud for a chapter has an offline
  voice of the computer's own (`TTSEngine.SYSTEM`: `say` on a Mac,
  `pyttsx3` elsewhere) and online ones (Edge).
- **Commands.** `src/ai/chat_actions.py` knows a few by their words with
  no model (critique, outline, stage); the rest are for the model.
  **Find anything** (Ctrl+K, `src/ui/find_anything.py`) already gathers
  every menu entry, tool, screen, panel tab and Settings page that is
  live, with no model and none of the writer's text.
- **Changes are asked in the chat** (`src/ui/chat_confirm.py`): "Make the
  changes · Leave them".

## What is not known, and only the writer can find out

LF.31 (c), still open. A session never starts the app, so nobody has
seen the Mac's Dictation in WritingAid's text boxes. Five things:

1. Do the words arrive in the chapter, and in Chat's box?
2. What does a second click on 🎤 do?
3. Do spoken words take the place of selected words?
4. Does saying "new line" in Chat's box send the message?
5. What does macOS say when Dictation is turned off in System Settings?

Part 1 is planned so that it is right whichever way these go. Part 2
(talking back and forth) is not: it waits for the answers. The steps are
in the checklist, section 1, under LF.31.

## The design

### One rule for where spoken words go

Today Chat's 🎤 can write in the chapter (when the cursor is there, or
when you say "write"), and that is the only way to write by voice. After
this phase:

- **Chat's 🎤 is for talking to Chat.** What you say goes in Chat's box.
- **Write's "Dictate" is for writing.** What you say goes in the chapter,
  where the cursor is.
- Ctrl+Shift+V stays, and does whichever of the two has the keyboard.
  Saying "write …" to Chat stays as a shortcut (rule 11); it is not
  advertised.

### Nothing you say is sent, or changes anything, by itself

- Spoken words wait in Chat's box. You press Enter or click Send. (This
  was recommended as LF.27 (a) and is the default here.)
- In Talk (TK.10) you may tick "Send when I stop speaking". It is off
  until you tick it, and it never sends to an online model unless you
  ticked that as well.
- A change to the project is asked first in the chat, as now. A spoken
  "yes" is taken only for a change that Undo takes back; a delete, a
  merge or anything that replaces text needs a click.
- Dictated words never replace a selection and never land in another
  chapter or version than the one that was open (LF.27's guards stay).

### The computer's own first

"USE the device speech to text where possible." Under Auto-detect the
computer's own comes first, where the computer has one. A writer who
wants Whisper chooses it in Settings ▸ Voice & Audio. Google stays last
and asked about. The same for the voice that reads a reply (the
computer's own, never an online one) and for correcting (the computer's
own correction first).

### Auto-correct that can be trusted with a book

A novel is full of words a dictionary does not know: names, dialect,
invented places, older spellings. So:

- **Off until you turn it on** (rule 11: a default does not flip under a
  writer), one switch: "Correct plain slips as I type", in Settings ▸
  Writing Analysis beside the spelling choices.
- **Only plain slips, only when there is one answer:** letters swapped
  ("teh"), a missing apostrophe ("dont"), two capitals ("THe"), a space
  before a comma. The computer's own correction is asked first; the
  app's dictionary after it, under a stricter rule.
- **Never touched:** a word the project knows (characters, places,
  World's entries, the words you told the checker to keep), a word with a
  capital in the middle of a sentence, a British or older form the book
  accepts, a word you have put back once.
- **Seen and undone:** a corrected word is marked for a few seconds; one
  Ctrl+Z puts back exactly what you typed; a word put back is not
  corrected again in that project.
- **Never slows typing** (phase SP's rule): the work is done after the
  space, counted in the speed samples, and skipped while the computer is
  typing for you.
- **Names heard right** (TK.6): speech engines mishear names. A dictated
  word that is close to one of the project's own names is marked, with
  the name offered. It is offered, never swapped by itself.

### What makes a chat feel like talk

1. **The reply as it is written** (TK.7). Waiting in silence for a whole
   reply is what feels least like talk. Where the chosen model can send
   its reply bit by bit, Chat shows it so, with a Stop. Where it cannot,
   the reply arrives whole as now.
2. **Chat does what you name, with no model** (TK.8). Say or type "next
   chapter", "read this aloud", "open Characters", "put back deleted":
   Chat looks in the same list Find anything uses and either does it
   (going somewhere, opening something) or offers it as a link (anything
   that changes something). Misheard words get "Did you mean …?" with
   links. This works on a small machine with no model.
3. **The reply read aloud** (TK.9), if you tick it: the computer's own
   voice, sentence by sentence as the reply arrives. Any key, a click on
   🎤 or Esc stops it. Never while Read aloud is reading a chapter.
4. **Talk** (TK.10): speak, hear the reply, and the microphone listens
   again by itself, until you stop it. Depends on the trial above.
5. **Answers that sound like talk** (TK.11): for a spoken question, a
   short answer first, in plain words, with an offer to say more; and one
   question back when the request is unclear, in place of a guess. A long
   result (a critique) stays on the screen, with one spoken line saying
   it is there.

## The dangers

1. **Words lost or replaced.** Speech is misheard and arrives late.
   LF.27's guards stay; auto-correct has Undo and a mark; nothing is sent
   or changed by itself.
2. **Words leaving the computer.** Google is asked about (LF.31, LF.33).
   A reply is never read by an online voice. The Mac decides whether its
   Dictation stays on the machine (System Settings ▸ Keyboard ▸
   Dictation); the app says so and cannot change it. Private details
   never reach a model: unchanged.
3. **The app closed by macOS.** Never ask for the speech permission from
   the app (LF.31). TK.14's helper app is the only place that may, and it
   is a separate program, so the writer's words are not in it.
4. **A thread's timer never rings; a window that has gone** (CLAUDE.md,
   *PyQt traps*): everything heard, streamed or spoken crosses with
   `main_turn.in_turn` and looks for its window first.
5. **Two things at once on a small machine:** one model at a time, one
   voice at a time, and a speech model never beside a writing model
   unless the machine has room (rule 16).
6. **Typing slowed.** Auto-correct and the listening line are counted in
   `scripts/speed_samples.py`.
7. **A session cannot try any of it with a voice.** Every test uses
   stand-ins. The writer is the first to hear it, each time.

## The pieces

Sizes: S small, M middle, L large. Built in this order, each by an Opus
session from its brief. Tested once at the end (TK.13), with the picker.

**Part 1. Does not wait for the trial**

| Piece | What | Size |
|---|---|---|
| TK.1 | The computer's own first under Auto-detect; 🎤 says which is listening | S |
| TK.2 | Chat's 🎤 made plain: what it does, that it is listening, words always wait in the box | S–M |
| TK.3 | Dictate in the chapter: its own way in on Write; goes on until you stop it | M |
| TK.4 | Dictated words tidied, not changed: spoken punctuation, capitals and spaces, for the engines that do not do it | S |
| TK.5 | Correct plain slips as I type: one switch, the computer's own correction first | M |
| TK.6 | Names heard right: a dictated word close to one of the project's names is marked, the name offered | S–M |
| TK.7 | A reply as it is written, with a Stop | M–L |
| TK.8 | Chat does what you name, with no model | M |
| TK.9 | Chat reads its reply aloud, if you tick it | S–M |

**A break:** the writer tries LF.31's five things and answers the
questions below.

**Part 2. After the trial**

| Piece | What | Size |
|---|---|---|
| TK.10 | Talk: speak, hear, speak again | M |
| TK.11 | Answers that sound like talk; one question back when unclear (prompts, measured) | S–M |
| TK.12 | A first-time walk for voice: one home, plain words, everything seen in both themes | S |
| TK.13 | The test round, and a copy to write with | M |

**Later, only if wanted**

| Piece | What | Size |
|---|---|---|
| TK.14 | The Mac's own recogniser heard by the app, through a small helper app with the permission wording. Needs the writer at the keyboard for macOS's questions | M–L |
| TK.15 | Windows voice typing started for the writer. Needs a Windows machine | S |

## Rules every TK piece follows

The README's sixteen, CLAUDE.md's *Never* and *PyQt traps*, and:

1. **Built first, tested at the end** (TK.13), with the picker, as pass 5.
2. **No session starts dictation, opens a microphone, plays a sound,
   asks for a permission or runs a real model for a test.** Stand-ins.
3. **Works with no model and with no microphone.** Every way in that
   needs one says so in plain words when it is missing, and typing does
   the same thing.
4. **The computer's own first**, for hearing, for speaking and for
   correcting.
5. **Nothing said is sent, and nothing is changed, by itself**, unless
   the writer ticked the box that says so.
6. **One home:** Chat's 🎤 talks to Chat; Write's Dictate writes. No
   third way in.
7. **Everything drawn can be seen** in both themes (pass 5's figures).
8. **Call lines only** in the files over 3,000 lines
   (`main_window.py`, `manuscript_editor.py`, `settings_dialog.py`,
   `enhanced_text_editor.py`).
9. **New data is written only when the writer uses the new thing**
   (rule 11): a project from before opens, looks and saves unchanged.
10. **Counts** (rule 13): the new things on screen are listed in question
    (g); none is added without the writer's yes.

## Questions for the writer

Each has a recommendation. They are in the checklist, section 3, as
TK (a) to (m).
