# NPC dialogue review: status and remaining work

A second pass over the dungeon NPC dialogue (NPC_MES1-5), for what the lines meant to
the original late-90s Japanese audience rather than their words: jokes and comic
routines, set phrases, drama, hints and tone. Started 2026-09-25 after the first-door
scene was reworked with Chris.

## How it works

1. Five reviewers read each file against the Japanese and proposed changes by scene,
   with the reasoning for each. Lines shared between files were given one English.
2. Each scene is then reviewed with Chris in play order of importance: the scene as the
   player reads it, what the Japanese conveyed, and the proposed English. Chris
   approves or adjusts it.
3. Each approved scene is its own commit (`scripts/npcapply.py`), with the reasoning in
   the commit message. Every line is fit-checked with `scripts/npcfit.py`.
4. Run `scripts/wtquotes.py check` after applying a scene. The website walkthrough quotes
   NPC lines (`docs/walkthrough-npcs.json`, ledger in `docs/walkthrough-quotes.md`); any
   quote that changed is listed with its chapter, to carry over to the site.
5. Run `scripts/pubquotes.py` too. It flags any quote in the README, CHANGELOG or the
   release and announcement outlines that the translation used to have but doesn't any
   more, so a changed line can't linger in public writing.

The reviewers' reports quote the Japanese at length, so they stay out of the repo
(same policy as the redacted `source` fields). They live in `rips/review/` on the
build machine: `NPC_MESn.md` (the reports), `pending.json` (proposed English still to
review, in `npcfit.py --overlay` format), `approved.json` (what has been applied) and
`merged.json` (all proposals after syncing shared lines).

## How a scene is presented (from 2026-10-04)

Chris reads the whole scene first, then judges it. Show it three times, complete, in the
same order of lines: **Literal** (word for word, no help, stiff where the Japanese is
stiff), **Current** (what the patch has now), **Faithful** (true to the original's
intent, readable for English players). Notes come after all three, never inside them.
Research the Japanese and its late-90s context before proposing (dictionaries, role
language, references) and cite sources. A "scene" scattered across the talk menu is
assembled in a sensible reading order, and says so.

The review happens in the browser tool (`scripts/reviewtool/`, see `building.md`): the
three readings plus the Japanese, a Compare view with the differences marked, word
notes, dictionaries, the line drawn in the game's own font, and Apply, which writes the
chosen lines after a fit check. Claude prepares each scene as
`rips/review/scenes/<id>.json` (lines in reading order with their context, the literal
and faithful readings, why each change, word notes with register, confidence and
sources, and scene notes), commits each applied scene from
`rips/review/decisions/<id>.json`, and answers questions asked in the tool by writing
the answer into `rips/review/questions.json`.

Work in progress is saved on the server as you go (`rips/review/drafts/<id>.json`), so a
phone that clears its storage, or a switch between phone and desktop, loses nothing. A
long scene doesn't have to be finished in one sitting, on any kind of page. While
proposals are still open, "Apply what's decided" writes the lines decided so far. On a page
with nothing left to decide (every read-through, or a scene whose proposals are all settled),
"Apply part of the page" does the same. Either way the apply window asks which line you've
read down to, and the no-change lines down to it are recorded as reviewed. The tool never
guesses that from where the page is scrolled, so looking ahead marks nothing. The
decision is recorded with `"partial": true` and the scene stays open for the rest. Claude
commits each partial apply like any other, as "part N" of the scene.

If Claude changes a page's proposals while you have it open, the page notices within
about 20 seconds and reloads with them, keeping your place, edits and notes. A choice
remembers the proposal it was made on, so a choice on a proposal that changed is cleared
and the page names those lines; your own edits stay. While you're typing it waits and
offers a reload instead. An apply sent from a page that's out of date is refused, so
nothing gets written on top of proposals you haven't seen.

Each speaker gets a fixed marker, the same across every scene (the terminal can't color
text). Shape is the home party, color is the person. Unnamed tags use the person's
marker.

| Group | Markers |
|---|---|
| Guy's party | 🔴 Guy, 🟠 Linaria, 🟡 Lychee, 🟢 Fritillaria, 🔵 Alstron, 🟣 Lilia |
| Balbo's party | 🟧 Balbo, 🟦 Alba, 🟪 Rosea, 🟥 Reiran, 🟫 Gaura, 🟨 Artemisia |
| Fontana's party | 💙 Fontana, 💚 Zaril, 💛 Cephala |
| The scholars | 📘 Cleo, 📗 Cresson, 📙 Bergamot |
| Others | 🌑 the shadow (Mysterious figure), 🌘 Mysterious man, 🌟 Agan, 🎮 Otaka, 👑 the King, 🔮 the Priestess, 🗿 the Guardians, 📋 message boards |

Narration and the party's own thoughts get no marker.

## Done

Guy's party (NPC_MES1) is finished: all 13 flagged scenes, plus the first-door scene.
See the `NPC dialogue:` commits from 2026-09-25/26. Along the way, Lilia's "scout me"
and age lines and her shady-man line were also applied to NPC_MES3, and Guy's party
turned out to be a Dragon Quest III party (see "Guy's party and Dragon Quest III" in
`npc-translation.md`).
On 2026-10-26 Chris asked for the same standard everywhere: Guy's file gets a full
read-through in the review tool like the others. Its 275 unflagged lines are in
read1-01 to read1-12 (`mkread.py 1`), and textstatus.py now counts them as not yet read.

Balbo's party (NPC_MES2): scene 1 (Balbo accidentally turns Good) is done. Scene 2
(Alba's past) was reviewed in the browser tool and applied on 2026-10-05: nine lines
changed, with Chris's edit of Balbo's 231 ("companions", not "comrades"). Chris's note
on it: the characters' relationships to each other shape their lines as much as their
own voices do. Scene 3 (Balbo's progress reports) was applied the same day: 15 strings,
the 'Man in armor' copies included. The stiff register turned out to be shared with
Fontana's maze encounters, so the English keeps Balbo's words but makes him
businesslike (see "The leaders' maze-encounter voice" in `translation-notes.md`; settled
2026-10-17: the shift is a production seam shared by all three leaders, and each keeps
their own voice, a little more formal in business).
Chris's edits: 87 keeps "seems off" and is split over three pages, and 142 is rebroken.
Scene 4 (goodbyes when one of yours is dead) was applied the same night: Alba's 37 is
now a plea, Gaura's 43 a hope, and Artemisia's 44 is "I hope we can see each other
again!" so her fluster in 45 has something to react to. The copies in NPC_MES3 (25)
and NPC_MES5 (11) changed with them; 46 keeps "let's meet again sometime".

## Next up

**NPC_MES2, scene 5: services, the body collection offer and Balbo's sarcastic せいぜい
(123, 143-145).** Prepare it as a scene for the review tool.

## Remaining scenes

Priority as the reviewers ranked it. Numbers are string indices.

NPC_MES2 (Balbo, Rosea, Artemisia, Reiran, Alba, Gaura)
- [x] 2. Alba's past (233, 180 and the thread around them), HIGH, done 2026-10-05
- [x] 3. Balbo's progress reports (81-89, 142, 261-265), HIGH, done 2026-10-05
- [x] 4. Goodbyes when a party member is dead or lost (34-46), MEDIUM, done 2026-10-05
- [x] 5. Services: body collection offer, Balbo's sarcastic せいぜい (123, 143-145; 142 was done in scene 3), MEDIUM, done 2026-10-10
- [x] 6. Rosea's Kadorto warning (130), MEDIUM, done 2026-10-18 (scenes 6-9 together, ecfec4e)
- [x] 7. First meeting, the wolfish man (13, 22), LOW-MEDIUM, done 2026-10-18
- [x] 8. Talk odds and ends (70, 173, 199), LOW, done 2026-10-18
- [x] 9. The switch puzzle (72-81), LOW, done 2026-10-18 (nothing to change)

NPC_MES3 (Fontana, Cephala, Artemisia, Lilia, Zaril, Reiran)
- [ ] 1. Zaril walks out (75-89), HIGH: manzai quarrel that turns on Lilia siding with Zaril
- [ ] 2. Fontana's god-word hint (278), HIGH: 占い師 is the Diviner, as in Guy's line
- [ ] 3. The Sun statue (67-71), HIGH-MEDIUM: "Tablet of the Sun", the item's name
- [ ] 4. First meeting and goodbyes (0-18, 74), MEDIUM: "Little samurai" tag
- [ ] 6. Kikunoshin, the name that won't stick (193-194, 220-221, 229-230, 247-248, 255), MEDIUM
- [ ] 7. Reiran's reunion (9, 11), MEDIUM
- [ ] 8. Introductions, Cephala's "little girl" card (109-123, 236), LOW-MEDIUM
- [ ] 9. Zaril wants to be Evil (231, 249-250), LOW (231 shared with NPC_MES5 86)
- [ ] 10. Fontana's quieter lines (197, 237), LOW
- [ ] 11. The pit trap (90-108), LOW
- [ ] 12. Party-composition quips (33-66), LOW
- [ ] 13. Cephala's healing (132), LOW
- Scene 5 (Lilia wants out, 257-258) is done.

NPC_MES4 (Cleo, Cresson, Bergamot)
- [ ] 1. The reveal in the control room (44-54), HIGH: the story's climax
- [ ] 2. Cresson's epilogue (24-29), HIGH
- [ ] 3. The tea cakes (134-139), HIGH: comic timing
- [ ] 4. Bergamot's "old coot" running gag (72, 124, 148; 62), MEDIUM
- [ ] 5. Cresson's hints (111-113, 116, 119-120, 125, 140, 143), MEDIUM: pay off at the reveal
- [ ] 6. The research scenes and the tablet (22/23, 30-43), MEDIUM
- [ ] 7. Reactions to the player's party (9-21), MEDIUM
- [ ] 8. Introductions and repeat greetings (0-8, 56-63, 152-155), LOW
- [ ] 9. Gossip about the other parties (95-110), LOW
- [ ] 10. Healing and identify (64-83), LOW
- [ ] 11. Cresson's history lecture (150-151), LOW

NPC_MES5 (Zaril, Fritillaria, Gaura)
- [ ] 2. Introductions (26-34, 117, 122/123), HIGH: Zaril's faux-modesty about leading
- [ ] 5. The fight challenge (51-53), HIGH: one-sided argument, punchline timing
- [ ] 7. Zaril wants to turn Evil; Fritillaria's loyalty (63, 84, 86, 89, 90), HIGH:
      Fritillaria's rescue by Zaril, left ambiguous who abandoned him
- [ ] 3. Reputation greetings (13-25, 2/113), MEDIUM (17 shared with NPC_MES1 79)
- [ ] 4. Healing (114, 35-42), MEDIUM
- [ ] 6. Talk: news, reactions, other parties (98-102, 54-76), MEDIUM
- [ ] 8. Farewells (8-12), MEDIUM (11 shared with NPC_MES2 43)
- [ ] 9. The shadow's warning (103-106), MEDIUM
- [ ] 1. First sighting (0-7), LOW (0 shared with NPC_MES3 3)
- [ ] 10. Agan (112), LOW

## Open questions for Chris

- Fontana's nickname キクちゃん: "Kiku" or "Kiki"? And now that Alstron is "Al-chan",
  is "Kiku-chan" the consistent choice? (NPC_MES3 193, 194, 224, 226)
- Lilia calls Guy ガイルディア once (NPC_MES3 186): typo, or her not bothering to
  remember his name?
- Zaril's やあ、同輩 ("comrade", NPC_MES3 38 and NPC_MES5 25) and Cresson's ご同輩
  (NPC_MES4 20): what triggers them? If it's class or age, the English can say so.
- ~~NPC_MES3 82: "Whose side are you on?" or "Don't encourage him!"~~ Settled
  2026-11-28 (voice-fontana-1): "Hey, don't you start on me too." 追い討ち is a second blow,
  and he's the one just told he's unfit to lead (Chris).
- Marguda and Arabik (NPC_MES4 12): a name easter egg. Found 2026-11-28: マルグダ and
  アラビク are Princess Margda and Prince Alavik of Llylgamyn, from Wizardry II: The Knight
  of Diamonds (Margda is the elder sister; Alavik vanished underground with Davalpus and the
  Staff of Gnilda, and Margda rebuilt the kingdom). Bergamot greets a party with members
  of those names as the royal pair, politely (さん, ですが), having heard they'd gone
  missing. Sources: wizardry.wiki.gg "Alavik"; Japanese Wikipedia's character list
  (via Weblio). The English should likely use Sir-Tech's spellings, Margda and Alavik.
- Bergamot's ジジイ: "old coot" or "old geezer"?
- Fritillaria's ザリルさん: plain "Zaril", or "Mister Zaril" in his lines only?

## Other open items

- Unidentified monster names (DATA02/M_DT*.BIN, the disc's own English): "Flap
  Insect(s)" for the Giant Mosquito, Dragon Fly and Faerie Fly, and "Flap Figure(s)"
  for the Camazotz. All four are はばたくかげ ("flapping shadow") in Japanese. Settled
  2026-10-09: both names stay (Gaiden IV uses Flap Figure), and the plurals are fixed;
  see translation-notes.
- The body-recovery fees (docs/re/C-talk.md §5): Guy's
  party takes all the rescued characters' gold, Balbo's takes all their items, and
  Fontana's takes half the gold and every other item. Their offer lines sound
  generous, so check the irony when their scenes come up. Balbo's (NPC_MES2 142-145)
  was done 2026-10-10 ("Finders keepers").
  - Fontana, NPC_MES3 153: あなたたちもお人好しですね is "you're a trusting bunch"
    more than "soft-hearted"; お人好し leans toward "easy mark". And
    悪いようにはしませんから ("we won't do you wrong") is the classic reassurance of
    someone about to. The current "soft-hearted" and "We'll take good care of them"
    lose both. 151's ここだけの話 ("just between us") may be part of the same act.
  - Guy, NPC_MES1 163-165: 我々の好意として ("as our goodwill") in the offer, then
    いただけるところから,いただきますから ("we'll take what we can, from where we
    can") on yes. The current "We'll just help ourselves to our fee" is close; check
    that "as a favor to you" in 163 lands as the setup.

## Voice scenes (from 2026-10-26)

Chris asked for one standard everywhere and for less repeated reading, so every
character now has a voice scene (`scripts/reviewtool/mkvoice.py`, specs in
`rips/agents/voice-*/`): all their lines in all five files, a voice brief, and fixes
proposed from `docs/review-lessons.md`. The topic scenes collapse lines a voice scene
covers. Calls the voice scenes leave to Chris, each noted in its scene:

- Bergamot's dialect: the current English is folksy, part Irish and British ("ye",
  "meself"); 31 proposals make him a plain, grumpy American old man. One call decides
  them all. Also ジジイ: "old geezer" proposed (still open: "old coot").
- Fritillaria in Guy's party talks cowed and polite; the proposals keep that but drop
  the robot-like "I am sorry" for a kid's contractions.
- Fontana's speaker tag, "Young samurai" or "Little samurai" (a voice scene can't
  change a speaker line).
- Zaril's 同輩 (3:38, 5:25), now "comrade": "You're all my age, huh?" proposed, which
  assumes he's a teenager.
- Rosea's ハーフ (2:205): "half-bloods" has a slur's history in American English;
  "people of mixed blood" proposed.
- Cresson's party greetings (4:14-21) keep a grander register than his timid voice.
- Still open from before: Kiku / Kiki / Kiku-chan; Fritillaria's ザリルさん ("Zaril" or
  "Mister Zaril"); the tavern joke names (bugs.md 2.9).

Code questions the agents raised, not yet checked in the code or emulator:

- Zaril's greetings 3:36-38 and 5:20-25 may never play (the greeting function always
  ends by picking 33-35, and its Ninja test can't match).
- 4:12 checks for party members named マルグダ and アラビク, which the English name grid
  can't type; it may need the Latin switch 'A' got (asm/joke_names.asm). 4:17 is listed
  as not found in C-talk-lines.md.
- Artemisia's 2:258-259 ("I love hunting down lost magic") play after "We told them
  everything we knew" in Balbo's file; their copies in Fontana's file play after
  "something personal", where they fit.
- C-talk-lines.md puts Rosea's identify line 2:136 in Balbo's rescue block [4], though
  the identify service was never written (bugs.md 2.1).
- Linaria's voice-sheet entry says "tomboyish", but her endings (わ, わよ, かしら) are
  ordinary feminine ones; Alstron's entry misses the lines where his manners drop (1:58,
  1:63, 1:64, 1:161); Fritillaria's says one confession line is stiff, but all his talk
  lines in Guy's party are. Update the sheet as Chris settles each voice.

More from the moments map (docs/re/moments.json, 2026-10-26; read in the MCARD
decompiles, not yet run; details in rips/agents/moments/STATUS.md):

- May never play: Fontana's 3:109-110 (every path in 0x800d3bd8 overwrites them with
  3:7 or 3:8, the same missing-return slip as Zaril's 3:36-38); Linaria's 1:50 (her
  alignment loop tests Good twice, never Evil, 0x800bd948); 2:8, 2:9, 2:11, 2:19 (never
  stored by greet_balbo; at stage 1 Reiran's slot plays Gaura's 2:20); 4:3 and 4:6
  (Cleo's greeting and Cresson's farewell never store them); 3:50 ("granny": an older
  all-women party gets Lilia's "gramps" line).
- Wrong portrait or speaker: 1:15 plays with Lilia's portrait over a line tagged
  "Artemisia"; Guy's farewell block 53 plays Lychee's 1:44 where Lilia should speak
  (so 1:45 never plays), and block 27 shows Lilia's 1:34 over Fritillaria's portrait.
