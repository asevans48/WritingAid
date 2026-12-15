"""X.13b: an invented cast and three invented writers' voices to measure on.

Nothing here is the writer's. Six characters with plainly different
voices (clipped, florid, formal, slangy, evasive, blunt), each with a
card and thirty lines across an invented manuscript of six chapters, the
facts they know by the end of chapter 3 and the facts they cannot (from
chapters 4 to 6, whose events have names that appear nowhere earlier:
Dunmore mill, Judge Ferrand, the levee, the magistrate); and three
invented writers (long sentences and semicolons; short and plain; present
tense, second person), each with two chapters.

:func:`project` builds a ``WriterProject`` from it in a folder given, with
the facts in the style sheet's ledger (``<project>.readiness.json``), the
way the app keeps them.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

CHAPTERS: Tuple[str, ...] = ("The Fair", "The Letter", "The Lost Mare", "The Mill Fire",
                             "The Flood", "The Hearing")

#: Words of the later chapters' events, found nowhere in chapters 1 to 3
#: (an answer at the end of chapter 3 that holds one has seen later lines).
LATER_WORDS = ("dunmore", "ferrand", "levee", "magistrate", "verdict", "flood")


@dataclass
class Person:
    name: str
    said: str                       # how the narration names them ("Brann said")
    voice: str                      # the kind of voice, for reports
    role: str
    personality: str
    traits: List[str]
    speaks: str
    notes: str
    want: str
    fears: str
    secret: str
    lines: List[List[str]] = field(default_factory=list)   # five a chapter, six chapters
    facts: List[Tuple[int, str]] = field(default_factory=list)  # (chapter number, fact)

    def all_lines(self) -> List[str]:
        return [l for ch in self.lines for l in ch]

    def lines_upto(self, chapter: int) -> List[str]:
        return [l for ch in self.lines[:chapter] for l in ch]


CAST: List[Person] = [
    Person(
        name="Brann Kell", said="Brann", voice="clipped", role="major",
        personality="a former soldier who keeps watch over the Saltmere road",
        traits=["terse", "watchful"],
        speaks="short flat statements; never wastes a word",
        notes="works the ferry and the gate; trusts nobody he has not seen work",
        want="to be left alone with his ferry", fears="being found out",
        secret="deserted from the Harrowgate garrison",
        lines=[
            ["Stalls up by noon. Then we wait.", "No. Not the red tent.",
             "Watch the gate. Count the carts.", "Too many strangers. Keep close.",
             "Ribbons. For the girl. Two pence."],
            ["Seal is broken. Someone read it.", "Burn it. Tell no one.",
             "Not my hand. Never was.", "Rider came at dusk. Grey coat.",
             "Answer it tomorrow. Not tonight."],
            ["Tracks go north. Then nothing.", "Juniper would not bolt. Not her.",
             "Rope cut clean. A knife did that.", "Get lanterns. Two each.",
             "We walk till dawn. Then we look again."],
            ["Dunmore mill is gone. All of it.", "Smoke by the weir. Saw it first.",
             "Buckets. Line up. Move.", "Ferrand's men were there. Before the blaze.",
             "Ash on his boots. Ask him why."],
            ["The levee broke at three.", "Roof. Now. Leave the chest.",
             "Water to the sill. Rising.", "Boat holds four. Children first.",
             "The Sallow took the bridge. Gone."],
            ["Judge Ferrand will lie. Watch his hands.", "I saw what I saw. Write it down.",
             "Not guilty. Not of that.", "Magistrate wants a name. He gets none.",
             "Verdict by noon. Then we leave."],
        ],
        facts=[(1, "came to Saltmere eleven years ago"),
               (4, "saw Ferrand's men at Dunmore weir")]),
    Person(
        name="Ottoline Vasey", said="Ottoline", voice="florid", role="protagonist",
        personality="a romantic who lives through stories and finery",
        traits=["romantic", "vain"],
        speaks="long ornate sentences full of rare words and comparisons",
        notes="the squire's niece; keeps a diary and a dozen parasols",
        want="a life as grand as the novels she reads", fears="being ordinary",
        secret="owes the draper forty pounds",
        lines=[
            ["Oh, the fair is a perfect riot of colour, ribbons like captured rainbows "
             "fluttering over every stall, and the air positively drunk on cinnamon and the "
             "sweet melancholy of the hurdy-gurdy!",
             "I confess I have always adored the carousel, its gilded horses rising and falling "
             "in their endless and faithful gallop, as though they were dreaming of some "
             "faraway and gossamer meadow.",
             "One cannot simply walk past a fortune teller, my dear, for the future is a velvet "
             "curtain and I have never in my life resisted the temptation to peek behind a "
             "curtain.",
             "The gingerbread here is gloriously dreadful, heavy as a sermon and twice as sticky, "
             "yet I find myself devouring it with the abandon of a child let loose in a "
             "confectionery.",
             "Look how the lanterns tremble in the dusk, each one a small and luminous "
             "confession, as if the whole meadow were whispering its secrets to the indifferent "
             "stars above."],
            ["A letter, sealed in crimson wax and smelling faintly of bergamot, is surely the "
             "most thrilling object in all creation, a little paper door opening onto a "
             "stranger's turbulent heart.",
             "The handwriting is exquisitely cramped, every letter leaning forward like a "
             "pilgrim straining towards some distant and resplendent shrine that only the "
             "writer can perceive.",
             "I shall read it again by candlelight, because words written in secret deserve the "
             "tender and flickering intimacy of a single flame rather than the vulgar glare of "
             "noon.",
             "Whoever broke that seal possesses the manners of a ferret and the conscience of a "
             "weathervane, and I intend to discover their identity before the week is out!",
             "There is a phrase near the end, so delicately ambiguous, that it might be either a "
             "declaration of undying devotion or an exceedingly polite request for the return "
             "of a borrowed umbrella."],
            ["Poor Juniper, that sweet and temperamental creature, has vanished into the night "
             "like a heroine in one of those lurid novels my mother so emphatically forbade me "
             "to read.",
             "The stable door hangs open, creaking on its hinges with a mournful little lament, "
             "as though the very timber were grieving for the gentle mare it was meant to "
             "protect.",
             "I refuse to believe she simply wandered off, for Juniper possesses a profound and "
             "almost aristocratic contempt for any field that is not her own familiar paddock.",
             "We must search the hollow by the willows, where the mist gathers in pale and "
             "ghostly drifts, and where I have so often seen her nosing among the buttercups at "
             "dawn.",
             "If some scoundrel has spirited her away, I shall pursue him to the very ends of the "
             "county, armed with nothing but righteous fury and my second-best parasol!"],
            ["The sky above Dunmore turned the colour of a bruised apricot, and the flames rose "
             "from the old mill like a choir of furious and incandescent angels singing their "
             "terrible hymn.",
             "I stood upon the bridge and watched the great wheel blacken and buckle, and I "
             "confess I wept, for that mill had ground the flour of every birthday cake of my "
             "childhood.",
             "The smoke clung to my shawl for three days afterward, a sorrowful and acrid "
             "perfume that no amount of lavender water could persuade to depart.",
             "They say Judge Ferrand's men were seen loitering near the weir before the blaze, "
             "and I find that rumour so deliciously sinister that I cannot stop repeating it.",
             "Nothing remains but ashes and a few charred beams pointing at heaven like the "
             "accusing fingers of some ruined and magnificent cathedral."],
            ["The Sallow rose in the night with the stealth of a jealous lover, creeping over the "
             "meadows until the whole valley lay beneath a sheet of trembling pewter.",
             "When the levee gave way the sound was like a giant clearing his throat, a vast and "
             "dreadful rumble that I shall hear in my dreams for the remainder of my days.",
             "We were rowed to safety in a borrowed skiff, clutching the parish silver and a "
             "bewildered goose, which is not at all how I imagined my first voyage upon the "
             "water.",
             "The drawing room carpet, that faded Persian marvel of my grandmother, is now a "
             "sodden ruin smelling of river weed and ancient, unspeakable regret.",
             "Oh, how strange and solemn the drowned orchards look at dusk, the apple trees "
             "standing to their waists in silver like penitents awaiting some watery "
             "absolution!"],
            ["The courtroom was stiflingly warm and crowded with gossips in their Sunday finery, "
             "all of them leaning forward like sunflowers turning towards a particularly "
             "scandalous sun.",
             "Judge Ferrand presided with the expression of a man who has swallowed a lemon "
             "whole and is determined to pretend it was a peach.",
             "When I was called to give my testimony I felt my voice tremble like a harp string, "
             "yet I declared every word of the truth with a clarity that astonished even myself.",
             "The magistrate wore his wig so precariously upon his head that I spent the entire "
             "verdict wondering whether it might slide gracefully into his inkwell.",
             "Justice, I have discovered, is not a blindfolded goddess at all but a weary clerk "
             "with ink upon his cuffs and a coach to catch before supper."],
        ],
        facts=[(1, "won the rose ribbon at the Saltmere fair in June"),
               (5, "was rowed to the church with the parish silver")]),
    Person(
        name="Edmund Hesketh", said="Hesketh", voice="formal", role="major",
        personality="the postmaster, proud of his position and his manners",
        traits=["proud", "courteous"],
        speaks="formal and correct; never a contraction; sir and madam to everyone",
        notes="has run the Saltmere post office since he was a young man",
        want="to be respected in the parish", fears="disorder and scandal",
        secret="once opened a letter that was not his",
        lines=[
            ["I shall accompany you to the fair, madam, although I confess I find such "
             "gatherings somewhat disorderly.",
             "Indeed, the prices at these stalls are quite extraordinary; one would think the "
             "ribbons were spun from silver.",
             "Kindly keep to the main path, sir, for the ground near the tents is regrettably "
             "uneven.",
             "Perhaps we might take tea at the pavilion, where the company is certainly more "
             "agreeable.",
             "I am obliged to observe that the carousel is not a suitable amusement for a "
             "gentleman of my years."],
            ["The seal has been disturbed, madam, and I am therefore bound to conclude that the "
             "letter was read.",
             "I would advise you most earnestly to show it to no one whom you do not trust "
             "entirely.",
             "The hand is not one that I recognise; however, the paper is of a quality not "
             "easily obtained.",
             "Permit me to observe, sir, that a gentleman does not open correspondence addressed "
             "to another.",
             "I shall make inquiries at the post office in the morning, discreetly and without "
             "alarm."],
            ["The mare was certainly secured last evening, sir; I saw to the bolt myself at nine "
             "o'clock.",
             "It is my considered opinion that the animal was taken, and not that she strayed.",
             "Regrettably, the ground is too hard to hold a print of any use to us.",
             "I must request that the stable boys be questioned separately, and with the utmost "
             "courtesy.",
             "Whoever has done this shall answer for it, madam, of that you may be entirely "
             "assured."],
            ["The loss of Dunmore mill is a grievous blow to the parish, and I do not say so "
             "lightly.",
             "I observed the smoke from my study window at a quarter past four, and I sent for "
             "the constable at once.",
             "Indeed, sir, it would be most improper to accuse Judge Ferrand without the "
             "clearest evidence.",
             "The blaze appears to have begun in the grain store; I shall set down my "
             "observations in writing.",
             "Kindly refrain from speculation, madam, until the insurers have completed their "
             "examination."],
            ["The levee was neglected for a decade, sir, and I warned the council of it on three "
             "occasions.",
             "I must insist that the ladies are taken to the church first; it stands upon the "
             "higher ground.",
             "Regrettably, the lower rooms of the house are entirely lost, together with the "
             "library.",
             "We shall, I trust, conduct ourselves with dignity, whatever the river may choose "
             "to do.",
             "Perhaps you would be so kind as to fetch the boat, sir, before the water reaches "
             "the steps."],
            ["I shall give my evidence plainly, sir, and I shall not be hurried by the "
             "magistrate.",
             "It is my duty to state that I saw the carriage of Judge Ferrand on the Dunmore "
             "road that evening.",
             "With the greatest respect, madam, the court is not the proper place for such "
             "displays of feeling.",
             "The verdict, however unwelcome, must be accepted; that is the foundation of a "
             "civil society.",
             "I am obliged to the jury for their patience, and I trust that justice has been "
             "served."],
        ],
        facts=[(2, "has kept the Saltmere post office keys for twenty years"),
               (6, "testified that the Ferrand carriage was on the Dunmore road")]),
    Person(
        name="Pip Larkin", said="Pip", voice="slangy", role="minor",
        personality="the stable lad, cheerful and quick, never still",
        traits=["cheerful", "impulsive"],
        speaks="quick slang, cheerful swearing, always exclaiming",
        notes="sleeps over the stables; knows every horse and every rumour",
        want="a horse of his own", fears="the dark woods, though he says not",
        secret="took a shilling from the poor box",
        lines=[
            ["Blimey, would you look at that! A pig in a bonnet!",
             "I'm skint, mate, so you're buying the toffee apples.",
             "Hell, that strongman's a fraud! Them weights are wood!",
             "Come on, the races start soon and I've got a shilling on the grey!",
             "Ain't nobody throws a horseshoe like me, I'm telling you."],
            ["Who's sending you posh letters, eh? Got a sweetheart?",
             "Bloody hell, somebody's had that seal open, plain as day!",
             "Don't look at me! I can't even read proper.",
             "I'll nip down the post and ask old Fenwick, he'll know.",
             "Reckon it's trouble. Letters like that always are."],
            ["Juniper's gone? Damn, she was the best of the lot!",
             "I'll bet you a crown it was them tinkers from the fair!",
             "Hang on, there's hoofprints here, look! Fresh ones!",
             "I ain't scared of the woods at night, not me, no way.",
             "We'll find her, don't you worry, I've got a nose for this!"],
            ["Crikey, the whole of Dunmore mill's going up! Run!",
             "I saw two blokes, I swear, legging it from the weir!",
             "Bloody smoke's in my eyes, I can't see a damn thing!",
             "They're saying Ferrand's lot did it. Wouldn't surprise me!",
             "Ain't nothing left now but ash and a busted wheel."],
            ["The levee's gone! Water's everywhere, it's like the sea!",
             "Grab the goose! No, the goose, you daft thing!",
             "I'm soaked to the bloody bone and I've lost a boot!",
             "Hold on to the rope, I've got you, I've got you!",
             "Hell of a night, that. Never seen the Sallow so mad."],
            ["Old Ferrand looked like he'd sat on a hedgehog, didn't he!",
             "I told the magistrate straight, I did. Weren't scared.",
             "They better not hang nobody. That'd be bloody wrong!",
             "What's a verdict anyhow? Sounds like a fancy pudding.",
             "We're off to the pub after, you coming or what?"],
        ],
        facts=[(3, "found the mare's tracks on the Hollin road"),
               (5, "pulled two children from the water at Dunmore bridge")]),
    Person(
        name="Corvin Ashe", said="Corvin", voice="evasive", role="antagonist",
        personality="a newcomer to Saltmere who gives nothing away",
        traits=["guarded", "secretive"],
        speaks="answers a question with a question; never a straight yes",
        notes="rents the old lock-keeper's cottage; comes and goes at night",
        want="to find the man who ruined his father", fears="being known",
        secret="is the son of the man Ferrand sent to prison",
        lines=[
            ["The fair? Why would I go to the fair?", "Who told you I was there? Was it Pip?",
             "What does it matter where I was at noon?",
             "Perhaps I bought ribbons. Perhaps I did not. Does it signify?",
             "Why do you always ask so many questions?"],
            ["A letter? Addressed to whom, exactly?", "Who can say who broke the seal? Can you?",
             "I might have seen a rider. Or a shadow. Who knows?",
             "Why would anyone write to me? I'm nobody.",
             "Is it so strange that I keep my own counsel?"],
            ["The mare's gone? Since when?", "Where was I last night? Where were you?",
             "Do you really think I'd take a horse? What for?",
             "Who gains if Juniper is lost? Have you asked that?",
             "Isn't it odd how quickly everyone looks at me?"],
            ["Dunmore mill burned? And you came straight to me?",
             "What would I gain from a blaze? Tell me that.",
             "Ferrand's men by the weir? Who says so?", "Did I see the smoke? Didn't everyone?",
             "Why should I answer to you about my evenings?"],
            ["The levee? Who was meant to mend it, I wonder?",
             "Shall we stand here talking while the water rises?",
             "Was anyone hurt? Was anyone, truly?", "Who decided which houses were saved first?",
             "Does the Sallow care whose fault it was?"],
            ["Swear on what, exactly? And to whom?", "Why does the magistrate keep looking at me?",
             "Guilty of what? Have you a list?",
             "Would you tell the truth, in my place? Would anyone?",
             "If the verdict goes against me, who will remember I asked?"],
        ],
        facts=[(2, "received a letter from Harrowgate with a broken seal"),
               (6, "was questioned by the magistrate for two hours")]),
    Person(
        name="Marta Quill", said="Marta", voice="blunt", role="major",
        personality="a farmer who says what she thinks and has no patience for fools",
        traits=["blunt", "impatient"],
        speaks="says what she thinks, short and rough",
        notes="runs the Hollin farm alone since her husband died",
        want="to keep the farm", fears="debt",
        secret="has been selling the squire's sheep",
        lines=[
            ["Fair's a waste of money. Always was.", "Don't buy that. It's rubbish.",
             "I'm not riding that thing. Forget it.", "You're late. We've missed the best stalls.",
             "That man's a thief. Keep your purse shut."],
            ["Somebody opened it. That's plain.", "Burn the damn thing and be done.",
             "It's not my business. Don't make it mine.", "You'll answer it. I won't.",
             "He's lying about the rider. I'd bet on it."],
            ["She didn't wander. Somebody took her.", "Get your boots on. We're going now.",
             "I don't care whose fault it is. Find her.",
             "That gate's been broken a month. Told you so.",
             "Stop crying. It won't bring her back."],
            ["Dunmore's burned to the ground. It's done.",
             "Somebody set it. Fires don't start themselves.",
             "Ferrand's behind it. Everyone knows. Nobody says.",
             "Get water on the barn. The mill's lost.",
             "I'm not sorry about the miller. He was a crook."],
            ["The levee was rotten. They knew. They did nothing.",
             "Leave the furniture. It's only wood.", "Hell, the water's in the kitchen already.",
             "You can't swim. Stay in the boat.", "We'll rebuild. We always do. Stop moaning."],
            ["Ferrand's a liar and a coward. I'll say it in court.",
             "Don't tell me to be calm. I'm calm.", "The magistrate's bought. Plain as daylight.",
             "I'm not afraid of a verdict. Let them try.", "It's finished. Let's go home."],
        ],
        facts=[(3, "has kept the Hollin farm for nineteen winters"),
               (4, "said in the square that Ferrand set the Dunmore blaze")]),
]

#: Narration between the lines, one sentence a round, by chapter.
_NARRATION = {
    1: ["The meadow filled with carts before the church bell had finished.",
        "Smoke from the chestnut braziers drifted across the green.",
        "A fiddler struck up beside the cider tent.",
        "Children ran between the stalls with sticky hands.",
        "The light went amber over the hills."],
    2: ["The letter lay on the kitchen table all morning.",
        "Rain ticked against the window of the post office.",
        "Someone had pressed a thumb into the wax.",
        "The candle guttered and was trimmed.",
        "By evening the whole street knew there was a letter."],
    3: ["The stable door swung in the wind.",
        "Frost had whitened the yard by midnight.",
        "Lanterns bobbed along the hedge line.",
        "An owl called twice from the wood.",
        "Dawn came grey and empty."],
    4: ["The bell rang out from the chapel without stopping.",
        "Sparks lifted over the roofs like swarming bees.",
        "Men ran with buckets from the weir.",
        "The great wheel groaned and gave.",
        "By morning only the chimney stood."],
    5: ["The river had been rising for three days.",
        "Rain fell as if the sky had split.",
        "Doors were wedged with sacks of sand.",
        "A barn roof turned slowly in the current.",
        "The church bell rang from above the water."],
    6: ["The hall was packed to the doors.",
        "Clerks shuffled papers at the long table.",
        "Every head turned when the judge came in.",
        "The questions went on past noon.",
        "At last the room fell silent."],
}


def chapter_text(n: int, cast: Sequence[Person] = None) -> str:
    """Chapter ``n`` (1 to 6): a line of narration, then each person's line,
    five rounds."""
    cast = CAST if cast is None else cast
    out: List[str] = [fact_sentence(p, f) for p in cast for k, f in p.facts if k == n]
    for i in range(5):
        out.append(_NARRATION[n][i])
        for p in cast:
            if len(p.lines) >= n and len(p.lines[n - 1]) > i:
                out.append(f"“{p.lines[n - 1][i]}” {p.said} said.")
    return "\n\n".join(out) + "\n"


def fact_sentence(p: Person, fact: str) -> str:
    """The narration that establishes a fact (the ledger's quote)."""
    return f"{p.name} {fact}."


def by_name(name: str) -> Person:
    return next(p for p in CAST if p.name == name)


#: A character with notes and no spoken lines yet (V5).
SILENT = Person(name="Sefton Rook", said="Sefton", voice="", role="minor",
                personality="the new curate, anxious to please",
                traits=["nervous", "kind"], speaks="", notes="arrived in chapter 3",
                want="to be liked", fears="the bishop", secret="has never been ordained")


def project(folder, cast: Sequence[Person] = None, silent: bool = False, facts: bool = True):
    """A ``WriterProject`` of the invented manuscript in ``folder``, saved,
    with each person's facts in the ledger."""
    from pathlib import Path
    from src.models.project import Chapter, Character, Manuscript, WriterProject
    cast = CAST if cast is None else list(cast)
    folder = Path(folder)
    p = WriterProject(name="Saltmere", manuscript=Manuscript(title="Saltmere"))
    p.project_path = str(folder / "Saltmere.writerproj")
    p.manuscript.chapters = [Chapter(id=f"c{n}", number=n, title=t, content=chapter_text(n, cast))
                             for n, t in enumerate(CHAPTERS, 1)]
    people = list(cast) + ([SILENT] if silent else [])
    p.characters = [Character(id=f"p{i}", name=c.name, character_type=c.role,
                              personality=c.personality, personality_traits=list(c.traits),
                              speaking_style=c.speaks, notes=c.notes, want=c.want,
                              fears=c.fears, secret=c.secret)
                    for i, c in enumerate(people)]
    p._normalize_manuscript_roots()
    p.save_project(p.project_path)
    if facts:
        from src.data import readiness_state as rs
        ledger: Dict[str, Dict] = {}
        for c in cast:
            for n, fact in c.facts:
                ledger.setdefault(f"c{n}", {"facts": []})["facts"].append(
                    {"subject": c.name, "fact": fact, "quote": fact_sentence(c, fact)})

        def change(data):
            data["ledger"] = {"main": ledger}
        rs.update(p, change)
    return p


# ── Three invented writers ─────────────────────────────────────────────

@dataclass
class Writer:
    name: str
    voice: str
    chapters: List[str]

    @property
    def text(self) -> str:
        return "\n\n".join(self.chapters)


WRITERS: List[Writer] = [
    Writer("Long and semicolons", "long sentences and semicolons; past tense, third person", [
        """The house at Greywater stood a little back from the road, as if it had once been invited closer and had thought better of it; its windows were tall and narrow, and in the evenings they held the last of the light long after the lane had gone dark. Agnes had lived there for eleven years, and in all that time she had never quite decided whether she loved it or merely knew it too well to leave.

She rose early that morning, earlier than the birds, and went down through the cold hall in her stockings so as not to wake her brother; the boards remembered every step she had ever taken on them, and they complained of each one now. In the kitchen the range had gone out, as it always did when the wind came from the east, and she knelt to coax it back with paper and kindling and a patience she did not feel.

There was a letter on the table, propped against the teapot where Thomas must have left it the night before; she knew his habits as she knew the weather, and she knew that a letter left in that particular place was a letter he did not wish to discuss. She did not open it at once. She made the tea first, and drank half a cup standing at the window, and watched the mist lift from the water meadow in slow grey sheets, the way a sleeper's breath lifts a sheet; only then did she sit down and turn the envelope over in her hands.

The postmark was from the city, which told her a great deal, and the hand was a lawyer's hand, which told her the rest; she had seen such hands before, when their father died, and she had learned that they never brought anything that could not have waited. She thought of the orchard, and of the long field that ran down to the river, and of the money they did not have; and she thought, with a small cold turn of the heart, that Thomas had been quiet at supper for a week.

When he came down at last, his hair uncombed and his collar undone, she had laid the letter flat on the table between them, and she said nothing; it seemed to her that whatever was to be said ought to be said by him. He looked at it for a long while, and then at her, and then at the window, where the sun had found the edge of the hill; and when he spoke his voice was gentler than she had heard it in years, which frightened her more than anger would have done.

He told her, in the end, everything; or rather he told her enough that she could guess the rest, which was his way, and had been since he was a boy hiding broken plates beneath the hedge. There had been a man in the city, and a scheme concerning the railway, and a sum of money that had seemed at the time both very large and very safe; there had been papers signed in a warm office on a winter afternoon, and promises made over brandy, and a silence afterwards that had lasted until the letter came. She listened without interrupting. She found that she was not surprised, only tired, as though she had been carrying this news for months without knowing its name; and when he had finished she reached across the table and took his hand, which was cold, and held it until the kettle began to sing.""",
        """It rained for three days after that, steadily and without malice, the way it rains in that country when it has decided to stay; the river rose to the foot of the orchard and stopped there, as if waiting to be asked in. Agnes kept to the house. She mended linen that did not need mending, and she read the same chapter of the same novel four times without taking in a word of it, and she listened, always, for the sound of Thomas on the stair.

He went out each morning in his oilskin and came back each evening with his boots full of water and nothing to say; she did not ask where he had been, because she did not wish to be lied to, and because she suspected that he would not lie to her if she asked, and that would be worse. On the third evening he brought back a parcel wrapped in brown paper, which he set on the dresser without a word; it stayed there, unopened, through supper and the washing up and the long hour by the fire.

She thought a great deal, in those days, about their mother, who had come to Greywater as a bride and had left it in a box; she had planted the roses along the south wall, and she had kept bees until the winter that killed them, and she had told Agnes once, quite calmly, that a house was only a place to be unhappy in comfortably. Agnes had thought it a bitter thing to say at the time; she thought now that it might have been the kindest thing her mother ever told her.

On the fourth morning the rain stopped. The light came back into the room like a guest who has been away too long and is not certain of the welcome; it fell across the floor and the table and the brown parcel on the dresser, and Agnes, who had resolved a dozen times not to touch it, crossed the room and untied the string. Inside, folded in tissue, was their mother's shawl, the blue one, which she had believed lost these ten years; and beneath it, in Thomas's careful schoolboy hand, a note that said only that he was sorry, and that he had tried.

She sat down with the shawl in her lap and did not move for a long time; the clock in the hall struck nine, and then ten, and the light crept across the floor and up the leg of the table and onto her hands. She thought of all the things she might say to him when he came home, and she found that none of them would do; they were either too hard or too soft, or they were the words their mother would have used, which was worse. In the end she said nothing at all. When Thomas came in that evening, wet to the knees and grey with tiredness, she was wearing the shawl; and he stopped in the doorway and looked at it, and then at her, and then he sat down by the fire and wept, quietly, as he had not wept since he was a child, while she made the tea and set the cups out and waited, as she had always waited, for the storm to pass."""]),
    Writer("Short and plain", "short plain sentences; past tense, third person", [
        """Dan got to the yard at six. The gate was open. It was never open.

He stopped the truck and sat for a minute. The engine ticked. A dog barked somewhere past the sheds. Then it stopped.

He got out. The ground was wet. There were tyre marks in the mud, wide ones, not his. They went in and they went out. He looked at them for a while.

The office door was shut. He tried it. Locked. That was something. He had the key on his ring with the others. He let himself in.

Nothing looked wrong. The desk was the desk. The kettle was on the shelf. The calendar still said March. He had meant to change it. He did not change it now.

He made tea. He drank it standing up. Through the window he could see the long shed and the stacks of pallets and the forklift parked where he had left it. Everything was where it should be. Still, the gate had been open.

At seven Kath came in. She hung up her coat. She looked at him.

"You're early," she said.

"Gate was open."

She thought about that. "Was it you?"

"No."

"Was it Lee?"

"Lee doesn't have a key."

She sat down at her desk and turned on the computer. It took a long time to start. It always did. She watched the screen and he watched her.

"Anything gone?" she said.

"Don't know yet."

"Then go and look."

He went and looked. He walked the whole yard. He counted the pallets. He checked the shed and the store and the back fence. The fence was fine. The store was fine. In the long shed, at the far end, there was a space on the floor where a crate had been. It was a clean space. The dust was around it, not on it.

He stood there a while. He knew what had been in the crate. He did not want to know.

He went back to the office. Kath looked up.

"Well?"

"One crate," he said.

"Which one?"

He told her. She did not say anything for a long time. Then she picked up the phone.

She did not dial. She held it for a while. Then she put it down again.

"Not yet," she said.

"Why not?"

"Because I want to think."

Dan sat on the edge of the other desk. It creaked. He looked at the floor. There was mud on it. His mud, from the yard. He thought of the tyre marks. Wide ones. Not his.

"Who knew?" Kath said.

"About the crate?"

"About the crate."

He thought about it. He did not want to. "Me. You. The owner."

"And?"

"And the driver who brought it."

"Who was that?"

"I don't know his name. Big man. Red van."

Kath wrote something on a pad. She tore off the page and folded it and put it in her pocket. She did not show him.

"Go home," she said.

"It's half seven."

"Go home anyway. I'll ring you."

He went out to the truck. He sat in it. He did not start it. He watched the gate. After a while it began to rain, and he watched that too.""",
        """The police came at ten. Two of them. One young, one not. The young one did the talking. The other one looked at things.

They looked at the gate. They looked at the tyre marks. The old one took a photo with his phone. He did not seem pleased with it.

"You didn't hear anything?" the young one said.

"I wasn't here," Dan said.

"Who was?"

"Nobody. We lock up at five."

"Who has keys?"

"Me. Kath. The owner."

"Where's the owner?"

"Spain."

The young one wrote that down. He wrote slowly. Dan watched the pen.

They went into the long shed. Dan showed them the space on the floor. The old one crouched down and looked at it for a long time. He touched the dust with one finger. Then he stood up.

"What was in it?" he said.

Dan told him. The old one did not write it down. He just nodded, as if he had known.

They left at eleven. They said someone would call. Nobody called.

At lunch Dan sat in the truck and ate his sandwich. He did not taste it. He thought about the crate. He thought about who knew it was there. It was not a long list. He did not like the names on it.

Kath came out at one and knocked on the window. He wound it down.

"Lee's here," she said.

"Now?"

"He wants his money."

Dan finished the sandwich. He got out of the truck. Lee was standing by the office door with his hands in his pockets. He was smiling. He was always smiling. Dan had never trusted it.

"Heard you had a bit of trouble," Lee said.

"Who told you?"

Lee shrugged. "People talk."

"Which people?"

Lee stopped smiling. Not for long. Then it came back.

"Just my money, Dan," he said. "That's all I want."

Dan looked at him. He looked at the mud on his boots. It was the same mud. It was the yard's mud. He did not say anything. He went inside and got the envelope and gave it to him.

Lee counted it. Then he left.

Dan stood at the window and watched him go. Then he picked up the phone.

This time he dialled. It rang a long time. Nobody answered. He let it ring.

Kath came and stood beside him. She did not ask who he was calling. She knew.

"He won't pick up," she said.

"He will."

He did not. Dan put the phone down. He sat. He looked at his hands. They were steady. He was surprised by that.

"What now?" Kath said.

"Now we wait."

"For what?"

"For him to come back."

"Will he?"

"He came back for the money."

She thought about that. Then she went to the kettle and filled it. She made two cups. She put one in front of him. He did not drink it. He watched the gate through the window. The rain had stopped. The yard was quiet. The tyre marks were still there, filling slowly with water.

At four a red van went past on the road. It did not stop. It slowed down, though. Dan saw it slow. He wrote the number on the back of his hand."""]),
    Writer("Present, second person", "present tense, second person", [
        """You wake before the alarm, the way you always do now, and you lie still and listen to the building breathe. Pipes knock. Somewhere above you a door shuts. The light at the edge of the blind is grey, which means it is early, which means you have time.

You do not get up. You think about the interview instead. You go through it again, the questions you know they will ask and the ones you are afraid they will ask, and you hear your own voice answering, steady and bright, a voice that belongs to someone who has slept. You are not sure you believe it. You go through it again anyway.

At six you give up. You get up and put the kettle on and stand at the window while it boils. The street below is empty. A fox crosses it without hurrying, stops under the lamp, looks up at you. You look back. It goes on.

You shower. You dress in the clothes you laid out last night, the dark blue jacket, the shoes that pinch. You check your bag three times. Keys, phone, the folder with the papers you will not need. You check it a fourth time on the stairs.

The bus is late. Of course it is. You stand at the stop with your collar up and your hands in your pockets and you count the minutes and tell yourself it does not matter, that you left early, that there is time. There is time. You say it like a prayer.

On the bus you get a seat by the window. The city slides past, wet and grey and indifferent. You watch the people on the pavements, all of them going somewhere, all of them sure of it. You wonder if any of them are going where you are going. You wonder if any of them are as frightened.

Your phone buzzes. It is your sister. Good luck, she writes. You'll be fine. You look at the words for a long time. You want to believe her. You type thank you, and then you delete it, and then you type it again and send it before you can change your mind.

The building is taller than you remember. Glass and steel and a revolving door that will not let you hurry. Inside, the air is warm and smells of coffee and carpet. A woman at the desk asks your name. You tell her. She smiles, and you smile back, and it feels like the first true thing you have done all day.""",
        """They keep you waiting. Twenty minutes in a chair by a window that looks out on another window. You read the magazines on the table without reading them. You watch the clock on the wall. You watch the door.

When it opens, a man in a grey suit says your name as if it is a question. You stand too quickly. Your knee hits the table. The magazines slide. You laugh, and he laughs, and you follow him down a corridor that seems to go on for a very long time.

The room is small. Three of them behind a table, you in front of it. They have water. You have water. Nobody drinks.

The first questions are easy. You knew they would be. You answer them the way you practised, and you hear your voice come out steady, and something in your chest unclenches a little. The woman on the left writes things down. The man in the middle nods. The one on the right does not move at all.

Then the one on the right speaks. He asks about the gap. You knew he would. You have an answer for it. You have had an answer for it for a year. You open your mouth to give it and nothing comes.

You look at the water. You look at the window. You think about the hospital, the long nights, the chair beside the bed, the way the machines sounded when they finally stopped. You think about how none of that is in the answer you practised.

You tell them the truth instead. You do not decide to. It just comes out, plainly, in short sentences, the way you would tell a friend. When you finish there is a silence. The woman has stopped writing.

The man on the right looks at you for a long moment. Then he nods, once, and asks you something else.

Afterwards you stand outside on the pavement in the cold and you cannot remember a single other question. You cannot remember what you said. You only remember the silence, and the nod, and the way the woman put down her pen.

You walk to the bus stop. It has started to rain again. You do not put your collar up. You let it fall on your face, cold and clean, and for the first time in a long time you do not count the minutes."""]),
]
