# Engine notes

What we know about how Wizardry: Dimguil (SLPS-02691 Rev 1) works, beyond Remisse's
notes in `findings.md`. This file is the front door. It summarizes the game's rules and
keeps the notes the translation itself depends on (text printing, file loading, glyph
pools). The detail is in the chapters in `docs/re/`, listed in `docs/re/README.md`,
and the layout of the code and the tools are in `code-map.md`.

Addresses are RAM unless a module or file is named. Overlays share the window at
0x800a1000, so an overlay address only means something with its module named. Every
finding in the chapters is marked confirmed (by code read, RAM read or an emulator
test, named each time) or inferred; the summaries below link to them rather than
repeating the marks, and say "inferred" where a summary rests on an inference.

The rules were read from the original disc's code (`rips/clean/dimguil`) with Ghidra,
on 2026-10-10 and 11; the earlier notes below came from translating the game.

## How the game is put together

- **Modules.** The executable (MAIN) stays resident. Seven overlays take turns at
  0x800a1000: MAZE (the maze and its camp; also loaded at boot), BATTLE, MCARD (every
  NPC talk, the maze's START menu, and the memory card), JOUKA (the castle town and
  the Training Grounds), HAZURE (the Edge of Town), and the card game's CMAIN and
  CMENU. `load_file` (0x80012d18) loads them from file table 0 (indexes 172-178); the
  card game's two are loaded by name. Sizes, coverage and patch sites: `code-map.md`.
- **Main loop.** `main` (0x800114d8) loops forever. A request in `game_mode`
  (0x8007967e) makes it load an overlay (1 and 4 MAZE, 2 BATTLE, 3 JOUKA, 5 HAZURE,
  6 the card game, 7 and 9 MCARD, 8 the catalog or Compendium) and set `game_state`
  (0x80079a13), which picks the routine it calls each frame. With MAZE loaded that's
  `maze_frame` (0x800a31d8); with BATTLE, `battle_main` (0x800a2cd8); a talk is state
  0x35, which calls the handler picked by `talk_party` (0x80079797).
- **Underlays.** A smaller overlay leaves the previous one's tail in RAM, and two rely
  on it: BATTLE calls seven of MAZE's routines at 0x800ee5f4-0x800ef0cc (so a patch to
  MAZE above 0x800db028 changes battles too), and HAZURE calls JOUKA's 0x800d9130.
- **Fixed calls.** The executable calls overlay routines at fixed addresses, valid only
  while the right overlay is loaded (0x800c76f0, for one, falls in the middle of
  Balbo's talk handler in MCARD).
- **Randomness.** `rand_upto(n)` (0x8001cb18, 0..n inclusive) keeps its state at
  0x80079558 and 0x8007955c; `$gp` is 0x80079538. BATTLE doesn't use it: it rolls
  with two small LCGs in the executable (D-battle.md, "Randomness"). The town calls `rand_upto(2)` every frame, so
  waiting a different number of frames before the same button presses changes the next
  roll: that's how the emulator tests checked both sides of a threshold without
  writing to RAM. Battle rolls don't follow frame timing: `rand_below` keeps its LCG
  state at 0x80079a34 (`battle_rng_state`, x * 0x41c64e6d + 0x3039), and a fight
  started from a save state plays out the same whatever frames are waited first, so
  the harness's old "seed" (a few frames of waiting) gave the same fight every time.
  Writing a seeded value to 0x80079a34 after loading the state gives a real spread of
  fights from one state. The harness benches do this
  (`rips/agents/chapters/ag16/fight_rng.py`). On the 17 Were Centipedes at Area B
  (26,8,14) it showed 30 different fights: 6 wipes under the current rules, 9 when
  running at round 1. It's a write of data, for testing only.
- **Records.** Twenty characters at 0x8007d708 (0xd0 bytes each), twenty party records
  at 0x8008f8c8 (54 bytes), the party you walk with mirrored at 0x8007e810, 382 item
  records at 0x80052bf2 in the executable, and monster records loaded per battle at
  0x8008a918. Every field is in `docs/re/G-records.md` and `scripts/re/types.h`.
- **Story state.** `progress_bits` (0x8007986c) gets bit k the first time the party
  enters area tier k (bit 1 the Grounds, bit 2 the Shrine, and so on), so it grows 2, 6,
  0xe ... 0x7fe; many talks and shops pick their lines and stock by it. `npc_stage`
  (0x80079618) holds each NPC party's story stage, `npc_flags` (0x80079754) which
  meetings and scenes have happened, `story_flags` (0x80079b44) and `oneshot_flags`
  (0x80079b28) the rest. Each character remembers which NPCs it has met (`met_bits`,
  roster +0xc6), and the save keeps it.

## The game's rules

The formulas players care most about are collected in `docs/re/README.md`, "Rules at a
glance". By subsystem:

### The maze (A-maze.md)

- **Steps.** After each step, in order: a wandering token on your square starts a
  fight or a talk; poison (1 in 4 per step, its strength off HP) and regeneration
  (1 in 4) run, and the party's spell timers count down; a party with nobody standing
  is wiped (`wipe_check`, so poison or a pit wipes a party exactly as a battle does);
  then the square's event runs, and the tokens move.
- **Encounters.** There's no per-step encounter roll. Fights come from fight squares
  (each a single percentage chance per visit to the floor), from up to 16 wandering
  tokens per floor that you meet by sharing a square (you can hear them within one
  square), and from fixed fights set by events.
- **NPC parties.** On most floors exactly one token is an NPC party, picked at random
  from the parties the story allows there. A party's random meetings only start after
  its fixed first meeting, and on the Grounds and in the Shrine no party wanders at all
  while any fixed meeting there is pending. The full table of who can be met where:
  A-maze.md §8.
- **Events.** Each floor has a 24 x 24 map of event records (teleports, chutes, lifts,
  fight squares, signs, doors, pillars...); stepping on a square runs `square_arrive`,
  Investigate runs `square_examine`. Hidden doors are found by a search roll on each
  step. A-maze.md §9-10.
- **Heal spots.** Event 0x3f is a wall switch ("There's a switch on the wall. Will you
  press it?", EVENTMES 167) that heals. `square_examine` (0x800bb790) case 0x3f needs
  the party facing the record's p1, then sets prompt 0xe. On Yes, `maze_prompt_result`
  (0x800befcc, prompt 0xe at 0x800bf5e8) gives every member whose status has none of
  0x380 (dead, ashes, lost) full HP, status 0, poison 0 and +0x79 0. Spell points
  aren't touched and the dead stay dead. There's no cost and no flag, so it works every
  time. Three squares: Area B B4 E5 N18 facing west, Area E B3 E12 N4 facing north,
  Dragon B1 E10 N13 facing west. **[code]**, checked in the emulator on B4 (2026-10-15).
  - The same switch text has other effects on other event types: 0x40 poisons the party
    (prompt 0xf, poison +50; one sits on B4 at E5 N5 facing south), 0x42 toggles
    `maze_event_flags` bit p2 (prompt 0x10), and 0x6c refills spell points (prompt 0x1f,
    which calls a MAZE copy of the spell point recalc, 0x800be8e0). Event 0x50 (Area D's
    seeping pillars, EVENTMES 210/211) refills spell points with no prompt. A-maze.md
    "Heal spots" has the squares.
  - Ghidra's case labels in `maze_prompt_result` are wrong in places: it shows prompt 1
    sharing the heal and 0x11 sharing the spell refill. The jump table at 0x800a1918
    sends 1 to the pillar fight (0x800bf018) and 0x11 to a fixed toggle of bit 0x200000.
- **Area B's west rooms.** B4 and B5 (areas 24 and 23) each have a west part, x 4-9 in
  game coordinates (not B4's south-west corner: Chris walked to the heal switch at
  (5, 5) without leaving B4), joined to each other by the stairs at (8, 10) but not to
  the rest of either floor. The only way in is B3's stairs at (5, 13) down to B4
  (4, 13), and B3's west side is reached through B2 and B1. So five of B4 and B5's fight squares (B4
  (5, 9), (5, 15), (8, 12); B5 (7, 8), (7, 15)) are a walk through B3, B2 and B1 from
  the others. Found from the fan site's map data with the harness's planner
  (2026-10-15); Chris's own B4/B5 trip from the same state never went there.
- **Area C's moving floors.** `square_arrive` (0x800ba48c) runs event 0x45 (about 540
  squares over areas 28-31) by turning the party to face the record's p1 and moving it
  a square that way, and again on each square it lands on, stairs and chutes included,
  until a square without one. Event 0x44, the nine turning tiles (p1 0-8), does the
  same with the facing `table[p1 * 3 + panel[p1]]`, the table at 0x800ef240 (in MAZE.BIN)
  and the panel's settings at 0x80087a30 (one byte a tile, 0-2). Neither runs while
  story_flags bit 10 or bit 27 is set (bit 27 is B4's floor switch, below). Followed this
  way, door C's ride with the walkthrough's settings ends at C-B2 E16 N13 and door B's at
  E10 N10, as the walkthrough says. **[code]**; the squares are from the site's map
  files.
  - The panel (event 0x4e at C-B1 E10 N6, facing west, prompt 0x15) runs as game_state
    0x10 (frame handler 0x800c8640): 0x80079790 is the switch under the cursor (Right and
    Left, 0-8 round), 0x80079791 the picture row (Down and Up, 0-2 round); Circle sets
    the switch to the row, Cross or Start leaves.
  - The B4 switch (event 0x47 at E8 N12, facing east, prompt 0x11) toggles story_flags
    bit 21, so a second press undoes it; the silver stone's device (0x46 at E9 N12,
    facing west) needs bit 21 and the Tablet, and sets the Tablet's stone bit 7. Event
    0x48 is a second switch the same way, toggling bit 22 (prompt 0x12).
  - The B4 room past the snake door (EVENTMES 184 on the door at E9 N2): its 28 type 0x4a
    squares hurt the party on arrival unless story_flags bit 22 is set, and that's the
    0x48 switch, at E5 N12 facing east, past the Guardians (0x65 at E5 N11, p1 17:
    EVENTMES 283, encounter 0x24, and the win sets bit 17). The switch that stops the
    moving floors is event 0x5c at B4 E2 N20, facing west: EVENTMES 197, and its Yes
    (prompt 0x1b) toggles bit 27, the bit `square_arrive` checks before 0x44 and 0x45.
    Before Area D, door C's ride reaches the snake door with switches 7-9 on the panel at
    rows 2, 0, 0 (the walkthrough's mountain, mountain, moon); followed over the site's
    maps no other setting of the three gets there. **[code]**, chapter 13 (2026-10-15).
  - The Greater Golem's door (0x4d, C-B2 E11 N10, facing north) starts its fight after
    EVENTMES 181; the win sets story_flags bit 11 (fight reward 0x800c0748, type 10,
    EVENTMES 182). The floor load (0x800a8f1c) locks the door's two squares while bits
    10 and 11 are both clear.
  - The lift between B2 and B4 at E21 N8 (type 0x4b on both floors) works on Investigate
    facing west, with no flag and no prompt: FUN_800ce108 sets scene 0x80079878 to 0x1d
    (run by FUN_800c8038, countdown 0xca) to area 0x1c + 2 from B4 (area 28), else + 0,
    so each end goes to the other.
  - The wreck at B4 E21 N6 has type 0x49 records on three sides (E21 N5, E20 N6, E21 N7,
    p1 0, 1, 2: the facing each wants, so towards the wreck). Before mimicry mode ends
    (story bit 10) it prints EVENTMES 185 only. After, with no member carrying item 0x13a
    (the Demon's Statue; party_lacks_item 0x800b73e0 looks for the id with bit 0x4000),
    EVENTMES 186 and prompt 0x13: Yes prints 187 and gives 0x13a (0x800cbb0c: the first
    free pack slot in party order, flagged 0x4000, else game_state 3, the drop picker);
    No prints 188 and the statue stays for another visit. **[code]**, chapter 15
    (2026-10-15). The drop picker comes straight from the prompt's Yes, with no box:
    SISETU 92 and 303 ("Your pack is full. Who will drop it?") two frames after game_state
    turns 3, the member chosen with the camp's cursor (0x800796cc column, 0x800796cd
    row, starting on the first member), then SISETU 90 for their list. A cross backs
    out and the item stays where it was. **[emu]** (c15v1a-c, 2026-10-15)
- **The glyph pad's words.** END on the pad (0x800b989c) checks the typed word against
  seven: at Area X's pedestal words 0-4 (STAFF, LABORATORY, WAREHOUSE, ENERGY, COCKPIT)
  each need a stone in the Tablet (0x800b7248: 4, 6, 0, 7, 3) and set story_flags bits 4,
  5, 6, 7 and 20 (0x800ba32c, EVENTMES 136-140); word 5, DIMGUIL, counts only at Area D's
  altar (area 32) and word 6 only in area 21 (EVENTMES 109). Anything else gets EVENTMES
  126, or 204 at the altar. **[code]**, chapter 14 (2026-10-15). COCKPIT is word 4
  (0x800ef3a4 + 40, read in c16_end's RAM as 02 0e 02 0a 0f 08 13), needs the gold stone
  (Tablet bit 3) and sets story bit 20, which unseals Area X's middle door east of E12
  N13 (record 0x2d) and so the lift to Area E. **[code]**, **[emu]** chapter 17
  (c17v1-v2, 2026-10-16: one try each).
- **Area A's altar and the gold stone.** The altar is record type 0x5e at B2 E6 N5 (area
  21, game (6, 18)), a square only the post-mimicry map reaches, through the hidden door
  east of E4 N5 (type 3, p1 31). `square_examine` takes it facing north only. With the
  Tablet and no stone 3 in it (0x800b7248 reads the Tablet's item_state bits: 0 when the
  bit is set, -1 when not, -2 without a Tablet) it prints EVENTMES 108 and the dispatcher's
  case 0x1d opens the glyph pad (0x800b957c); otherwise EVENTMES 103 alone. On the pad,
  word 6 (0x800ef3a4 + 60: GAME) counts only in area 21: EVENTMES 109, then 110 (case
  0x26), then case 0x27 starts fight type 0x13 with reward type 0xd. Any other word gets
  EVENTMES 104. The win runs FUN_800b7310(3), setting the gold stone (bit 3, the eighth),
  and EVENTMES 111. **[code]**, chapter 16 (2026-10-15).
  The fight is five Crystal Men in one group, not one. They nullify many spells, cast
  Mogato and Labadi, and their eye beams and hand rays reach the back row. Like Mother's
  fight it starts with FIXED (0x80079bde) at 0, so nothing in battle RAM marks it as a
  story fight. **[emu]** (c16v1a-b, 2026-10-15: a level 17-21 party killed none of them
  in 12 rounds and wiped).
- **Area D (areas 32-34).**
  - The altar (0x2c in area 32, B3 E11 N19, facing south) works only while story bits 10
    and 23 are clear: EVENTMES 199 and a yes/no (prompt 0x16); with the Tablet, EVENTMES
    203 and 201 and the pad. DIMGUIL brings EVENTMES 205 and Mother's fight (dispatcher
    0x800c1070 case 0x1c, fight 0xd); the win is reward type 0xb, story bit 23. With bit
    23 set (or during the wall's scene, 0x80079878 = 0x1b) and bit 10 clear, the floor
    load clears every wall of (11, 5), the altar's south side, the only way on.
  - The fifth Guardians are 0x65 with p1 18 at B3 E10 N9: EVENTMES 284, and the win sets
    story bit 18.
  - Locked doors (type 2: p1 the bit in 0x800795fc that unlocks it, p2 the lock's
    difficulty, p3 the side) open the locked-door menu on Investigate (game_state 8,
    0x800ae1c8): a member from the party picker, then Pick the lock, Calnova or leave
    (cursor 0x8007b716). The pick succeeds 70% of the time when (level x 5, +25 for a
    Thief or Ninja, +10 for classes 7-8, + the sixth stat) / 10 reaches p2, else 15%,
    less 0x8007e838, which each failure raises by 10 (to 50 at most) and each step
    lowers by 1. Calnova needs the
    seventh-level alchemist spell known and a point, and works 95% of the time unless
    spells are sealed. The roll reads the character at roster index 0x80079791, which
    the menu's first step sets to 1, not the member picked (0x800798d1, used only for the
    status check): probably a bug, not yet checked in the emulator. B2's two locked
    doors by the ladder (E13 N12 south, p1 6; E12 N13 west, p1 5) both have p2 8.
  - Spell sealing: any step onto a square whose square_flags bit 31 is set puts
    nomagic_steps at 232, and each step takes one off (maze_step_hp 0x800c5570), so it's
    about 232 steps, not the 1000 the fan FAQ gives. Area D has 54, 32 and 49 such
    squares on B3, B2 and B1: the rooms around the seeping pillars.
  - The small door (0x51 at B1 E10 N12, facing north) needs bit 10 clear and the Gold
    Gauntlets in the party: EVENTMES 222, then (dispatcher case 0x1f) the one able member
    goes, or the party picker asks who (game_state 0x11; cursor x 0x8007b6f0 = -99, 1 or
    101 for the column, y 0x8007b6f2 = 0x48 front row or 0x62 back). Prompt 0x18 checks
    that member wears all four gold pieces (0x800b7508: items 0x13d-0x140 with the
    equipped bit). If so: story bit 10, the MONS003.STR movie, EVENTMES 224 and 237;
    if not, EVENTMES 225 or 226 and they're ashes (status 0x100, HP 0, a death counted).
    After the pick, the prompt's outcome waits about 1,200 frames with the maze calm and
    the prompt still pending (0x80079907 = 0x18) before EVENTMES 224. **[emu]**
  - Mimicry mode's end (bit 10) swaps the maps of areas 18-34 for second files; the
    harness reads the site's data/maps/dim/mimicry/ from then on.
  - The floor load's wall and lock changes (0x800a8f1c) run from the map load
    (0x800a9268) only when 0x80079878 is 0 or 0x1b, so not when the party arrives by a
    lift (17), and again after every camp (MAIN 0x80019428 through maze_exit_code 0xfc).
    Back down Area D's lift after Mother, the altar's south wall at (11, 5) is still up
    until the party camps or fights; a camp brings it down. **[emu]** (c14v3, 2026-10-15)
  - B1 E11 N10 (0x68) starts a one-time scene (talk 0x1a, maze_event_flags bit 7) while
    no member has char_flags bit 0.
  **[code]**, chapter 14 (2026-10-15).
- **Area E (areas 36-38, B4 to B2).**
  - The control room is fixed meeting 0x19 (fixed_meet_table 0x8005e6ac), party 3 at B4
    E12 N12 (12, 11), placed while npc_flags (0x80079754) bit 2 is clear. Its talk (25,
    MCARD 0x800d97e4, NPC_MES4 45-54) sets bit 2 itself before the fight starts, so bit 2
    alone doesn't prove a win: a lost fight leaves it set. The fight is encounter 0xf
    (encounter_source 4) and can't be run from. **[code]**, chapter 17; **[emu]**
    c17v2a-c (2026-10-16).
  - EVENTMES 285 (a Guardians line, "Would you not rule every wish, every fate?") isn't
    on any map record: no square's event points at it, unlike 284, the fifth Guardians in
    Area D. Either it's reached from code or it's unused. **[data]**, chapter 17
    (2026-10-16), not yet followed in the code.
  - Type-2 parties: npc_tokens_per_area (0x8005e654) has 4 type-2 tokens on areas 36, 38
    and 39 and none on 37 (B3). The worst one met is rated 540 a round (Man in Robe,
    Ogre Sorcerer, Ogre Daimyo and two more, single monsters of levels 13-15), the next
    455 (Kel, Blaze, Brain Shaker and three more). Against a level 17-21 party of ~950 HP
    the harness ran at a 58-63% flee chance and got away 22 times in 39 tries.
    **[emu]** (c17v1-v2, 2026-10-16).

### Wipes and bodies (A-maze.md §4-6, D-battle.md, fallen-parties.md)

- **A wipe** deletes anyone Lost, halves every member's gold, and rolls one member's
  items for destruction six times over (2 in 3 per roll for rare items, the Tablet of
  the Sun among them; 1 in 4 for the rest). That's a bug: the loop should go over each
  member (bugs.md 3.1). Chris decided to keep it (decisions.md item 8); it's on the
  hardcore-mode list in ROADMAP.md. Outside the Training Maze
  the bodies stay on the square where they fell; in it they go straight to town, but
  still lose items and gold.
- **Bodies don't decay.** Nothing takes items, gold or status from a party left in the
  maze, however long it lies there: every routine that writes characters or the party
  table was read, and two emulator runs (40 inn nights; a trip back into the maze to the
  bodies' square) logged no such write. fallen-parties.md has the full table.
- **Getting them back.** Look for Companions (the maze's START menu) picks up bodies
  on your exact square for free, items and gold included; one square off it says
  "There are faint traces, but no one was found." Or an NPC party carries them home for
  a fee (below). Either way they reach town still dead, and the Temple raises them.

### NPC talks (C-talk.md, C-talk-lines.md)

- **Handlers.** Every talk runs in MCARD. `talk_party` picks one of 28 handlers: 0-4
  are the parties met at random (Guy, Balbo, Fontana, Cresson's scholars, Zaril), 6-28
  one-off scenes. Each builds its scripts on its own stack every frame and runs them
  through `talk_script_run` (0x800b8ccc), a small interpreter of 13 opcodes (say,
  bar, show and hide a portrait, cure, gold, close...). `scripts/re/talkscripts.py`
  dumps them, and `C-talk-lines.md` says when each NPC_MES string plays.
- **Where the scripts come from.** "Built on the stack" is mostly a copy: Zaril's chat
  table (handler 4, sp+0x3d8, 14 blocks of 200 bytes) is plain halfword data in MCARD at
  0x800a8988, copied in every frame, so a block's topic and replies are changed by
  editing operands there (asm/bugfix_zaril_chat_topics.asm). The 'face' op (3: slot,
  expression, position) before each 'say' sets the portrait's expression; Fritillaria
  has four (smile, grin, scowl, pained), Zaril three that barely differ, Gaura one.
- **A Talk press.** Introductions first, while no member has met the leader. After
  that, half the time a service is tried, in order: healing (when someone is hurt or
  has a status), a sale (when someone has an empty pack slot), a rescue (when another
  of your parties lies wiped in the maze), each on its own 50% roll. Otherwise a chat
  topic.
- **Healing** is free, from two healers per party chosen 50/50, and what they can cure
  grows with their party's story stage; most roll a 20% "out of magic" first. An NPC's
  Kadorto never fails: no roll, no fee, no VIT loss, no aging, and it works on ashes.
  Checked in the emulator on 2026-10-14 (rips/agents/chapters/cleo/): Cleo raised a dead
  Dax to full HP, age and stats unchanged. The offer came on the 18th Talk of one meeting
  and the 11th of another; picked a frame earlier, the first one was her 20% "no healing
  magic", which is rolled after the pick. The
  pick's cursor is 0x800796cc (column) and 0x800796cd (row), party slot = row × 3 +
  column. Cresson's party's Underground B3 meeting is at RAM (8, 17) (fixed_meet_table
  0x8005e6ac, id 0x16); its token is spent once met, until the party next arrives on B3,
  and the talk starts some frames after the step onto the square.
- **Sales** are sets of three items at one price (5 to 20,000 G), chosen by
  `progress_bits`; some of the items are cursed.
- **The rescue.** Guy's, Balbo's and Fontana's parties offer it; Cresson's and Zaril's
  never do. A party counts if every member is paralyzed or worse. On yes, one such party
  goes back to town, still dead, and the NPC party takes a fee from each member: Guy all
  the gold; Balbo every item (all ten slots, equipped and cursed ones too); Fontana half
  the gold and the items in the first, third, fifth, seventh and ninth slots (0, 2, 4, 6,
  8 counting from 0). The gate (`progress_bits` & 0x1e) is open from the first trip
  into the Grounds. All three fees were confirmed in natural play
  (`re/rescue-test.md`), which also found that a rescued party stayed on offer and paid
  again: the Yes left its record in the party table, and the scan only checks status.
  Fixed (bugs.md 1.13, `asm/bugfix_rescue_repeat.asm`): the Yes frees the record the way
  Look for Companions does, in a routine shared by the three handlers over two unused
  MCARD routines (0x800ab1cc). The town only clears such records in its full cleanup,
  after a wipe, a load or "Go On with Another Party" (JOUKA 0x800a2348); a plain return
  home just copies the current party back into its slot.
- **Bugs and cut content.** C found a dozen. The clear bugs are fixed (bugs.md group
  1). Of the cut-looking ones, Zaril's healing (9135ef5), Guy's and Fontana's
  re-introductions (7498b1c), Cresson's greeting (7166f5d) and Fontana's chat about
  Zaril's new party (7c99607) are reopened, and the identify service and Balbo's party's
  "heard that already" stay unused (decisions.md).
- Earlier notes, now in C-talk.md: the 2026-10-06 trace had the interpreter at
  0x800b8ccc right but read two opcodes' arguments wrong (opcode 0 takes two and sets
  met bits only during introductions; opcode 6 takes one). The 2026-10-10 body-recovery
  trace, from a RAM dump taken during a talk with Guy (`rips/probe/ram_talk94.bin`),
  stands, except that the offer is the third service roll, not a coin flip of its own.
  Forcing an NPC party through the battle loader (`nptshow.py`'s trick) starts a fight,
  not a talk; the first meeting with Guy at the Shrine door is a fixed meeting like
  the others (A-maze.md §8).

### The camp (B-camp.md)

- **Spells.** 26 spells work in camp. Dumapic and Malor fail in areas 9-17, Loktofeit
  there too, and a 232-step no-magic countdown set by some squares makes every camp
  spell fail; each failure still spends the point. A heal with nothing to heal says
  "What?" and spends it. Camp Kadorto works on rand(0..80) < VIT × 4, takes 0-1 VIT and
  adds 1-52 weeks of age; below 4 VIT the dead turn to ashes and the ashes are Lost.
  Loktofeit empties every pack slot of every member.
- **Items.** Effects are hard-coded by item id. A Bishop identifies with
  (level - item level + 1) × 20%, held to 5-75%; a miss may make the Bishop afraid and
  put a cursed item on them. Equipping an item of the wrong alignment curses it.
- **Heal ranges** in camp: Dios 2-8, Diomas 3-6, Madial 10-50 per member.

### Battle (D-battle.md)

- **Initiative.** Every fighter gets a tick 0-10 each round; lower acts first. The
  party's is rand(10) adjusted by agility; monsters' is 2-9, so a fast character often
  beats every monster.
- **To hit.** A swing hits on rand(20) >= T, where T depends on the target's AC, the
  attacker's to-hit and the target group (party: base 20-23 by group, capped at 19, at
  least 1); 5% to 95% a swing. Damage is the weapon's dice, up to nearly double against
  a target that's confused, poisoned or worse (or from hiding), and doubled by a
  slaying weapon that matches the monster's class.
- **Spells.** Most battle spells are one call to a dice routine (Halito 2d4). Magic
  resistance is a per-school percentage, and every spell has at least a 1% chance of
  being resisted. The Alchemist's damage spells
  are three-round clouds. Battle heals: Dios 2-8, Dial 2-16, Dialma 3-24, Diomas 3-6,
  Madial 17-68 per member.
- **Psionic confusion** (docs/re/psionic.md). Sios, Lios, Masios and Lasios roll the
  Psionic resistance twice (damage, then confusion) and then a save of 100 - p (p 65 or
  60, halved for a resister); no immunity and no level term. A confused monster stays
  confused for the rest of the fight and spends 72% of its actions on a random group (with
  one group, itself); the other 28% it acts normally, breath included. Against the golems
  a cast lands about 5% (Fire Golem) and 8% (Shadow Golem) of the time.
- **Surprise and fleeing.** 19% the party surprises the monsters, else 15.4% the
  monsters surprise the party. The party flees on 80 (+5 × the level ratio when
  stronger) minus 2 × the area's danger level; fixed battles can't be fled.
- **After.** Experience is split among members below status 0x20; chest gold the same.
  Chests are trapped by the area's danger level, and traps are picked from the chest's
  mask.
- **Choosing the target group** (`group_pick` 0x800cf0dc, from `party_commands`
  0x800cbec8; checked in the emulator 2026-10-13, rips/re/work/grouppick/). One picker
  serves every command aimed at monsters. The menu state `battle_menu_screen`
  (0x800796e0) is 0x11 for Fight, 0x34 for a spell, 0x54 for an item, 0x41 Dispel,
  0x71 Ambush and 0x91 Breath. On circle the pick goes to `pick_result` (0x800da802) and
  then into the member's combatant record, +0xb at 0x8008e23b + member × 0xe, with +0xa
  the action (-1 Fight, -4 Dispel, -9 Breath, or the spell id). Group numbers are
  `battle_groups` indices, kept contiguous from 1. The picker has two forms:
  - Random encounters use a list in the group window at the top. The cursor is
    0x80079b95 (group - 1), set to 0 every time the pick opens. Up and down wrap over
    0..max; left and right do nothing. For Fight, max is min(weapon reach,
    groups standing) - 1 (0x800da7fc), so a short weapon only offers groups 1-2. For
    spells and items it's groups standing (0x800798b8) - 1.
  - Fixed battles (`battle_fixed` 0x80079bde = 1: the chapter guardians and other set
    fights) use the 3x2 grid of name boxes, top row the front. The cursor is column
    0x800da800 (0-2) and row 0x800da801. Grid cell p = column + 3 × row + 1 shows
    layout entry 0x80079c28[p] (0xff is the grey "Empty" box), and group g is entry
    0x80079c50[g]. Each command opens on the top row, on the middle box if it holds a
    group, else the left, else the right. Left and right wrap within the row and skip
    empty boxes. Up and down flip the row, then look for a group starting from the same
    column, going left for up and right for down; if the row has none, the cursor stays
    put. Fight only reaches the bottom row when the weapon reaches more groups than the
    front row holds (`short_reach_groups` 0x8007989d < `cmd_reach` 0x800da7fb), and its
    confirm is limited to the top row otherwise. Spells, items, Dispel, Ambush and
    Breath can always pick either row.
  - A group spell or item in a fixed battle (spell flag 0x40; also Breath from a
    member above level 8, read in the code but not tried) picks a whole row: the frame spans the row, and +0xb gets 1 for the top row or 2
    for the bottom one. `spell_group_range` then sweeps groups 1..front count or the
    back row's groups. So Mahalito at the Guardians' Arch Mage hits the Arch Priest
    too: in a fixed battle a group spell can't single out one group.
  - With one group standing (and a last index of 0) the pick takes group 1 at once.
    Fight never shows 0x11; a spell shows 0x34 for one frame before moving on.
  - The cursor isn't remembered between members or rounds. The one exception is
    cancelling a fixed-battle spell pick back to the spell list: the grid keeps its
    place.
  - A confused member's command list skips the reach check, so its Fight pick uses the
    previous member's reach (left in 0x800da7fb), and can offer fewer groups than
    the weapon would.
  - In random encounters, `groups_reorder` can shuffle the groups at the start of every
    round, so a target has to be found again each round by monster id (`battle_groups`
    +2) and identified flag. Index numbers from an earlier round won't do.
- Battle sound (bugs.md 1.15). Spell sounds, the encounter music and the item and
  chest-trap tunes all play on one libsnd sequence slot, gp+0x2c0, out of the file they
  came in with: a spell's animation file (MAGICnn.BIN, table 1, 0x1bb + animation) and
  the music into 0x801a0400, the tunes into 0x801b4400. MAIN 0x8001c494 stops and closes
  the old sequence and opens the new one, but only after the new file has loaded, so
  until 2026-10-13 a sound still playing read the next file's bytes as its events; a
  tempo of 0 there is a divide by zero (MAIN 0x80029c08, `break 7`), which the kernel
  doesn't handle, and the game froze. `asm/bugfix_spell_sound_reload.asm` stops it
  before each of the three loads (0x800a421c, 0x800a54d8, 0x800a5534), from a routine
  in the dead FUN_800c3188. A second SsSeqStop on a stopped or closed slot is harmless.
- Bacortu in fixed battles (bugs.md 1.16). Bacortu carries the one-group flag 0x40, so in
  a fixed battle its pick stores a row (1 or 2, see the picker above), but `spell_bacortu`
  (0x800c9e2c) skipped `spell_group_range` and used the row as a group number: until
  2026-10-17 the party's cast sealed group 1 or group 2 whatever was aimed at.
  `asm/bugfix_bacortu_rows.asm` points `spell_handlers[14]` (0x800d83c4) at a routine in
  the dead FUN_800c3188 (0x800c31a4) that, in a fixed battle with the party or its summons
  casting at a monster row, runs `spell_group_range` and the original handler for each
  group in the row, as `spell_madalto` does; everything else calls the original handler
  once. Each group gets the caster's level; there's still no resistance check. Unlike
  Madalto's checks it also tests the caster, since a monster's Banoka-bounced spell
  targets its own group, a group number and not a row. That case, for the spells that do
  go through `spell_group_range` (Madalto, Montino, Morlis and the rest), still treats the
  group number as a row in a fixed battle; it's left as it was.

### Treasure after a fight: chest, loose loot or gold

Read 2026-10-15 from BATTLE (`battle_main` 0x800a2cd8, `chest_open` 0x800c5ed0,
`chest_present` 0x800cb9e4, `chest_loot` 0x800c7fd0, `fixed_battle_setup` 0x800b4eb8) and
checked against the harness logs (`scripts/trebox.py`, `scripts/chesttally.py`;
docs/re/H-chests.md has the counts and the other games). D-battle.md's "Chests and traps" says a chest follows every won random battle;
that misses the encounter-source test below, so wandering fights never get one.

- **Who gets anything.** The chest phase (`battle_phase` 'B', `chest_open` state 5) only
  runs when the party didn't flee, `0x80079b51 & 0xc0` is clear, the fight is a maze
  encounter (`encounter_id` 0xffff or 0xfffe) or an NPC party (`encounter_source` 4), and
  the area isn't the Training Maze (FUN_800c9600). Story and guardian fights with their own
  ids never reach it, so they pay nothing; `chest_present` also refuses ids 0x91-0xab and
  the Training Maze. **[code]**
- **Which reward record.** Each monster record has a 1-based reward number at +0x83
  (+0x82 is copied to 0x800da74d and never read). `fixed_battle_setup` copies group 1's
  +0x83 to 0x800da74c (0x800b57ec: `lbu a0,0x153(monster_records)`), or the party
  leader's in a party layout (0x800b58b0), and `chest_present` stores it minus 1 in the
  byte 0x80079954 (no symbol yet). The records are DATA03/TRE_BOX.BIN (table 1 index 0x1b8,
  loaded to 0x801c5400): 30 of 0x5c bytes. Every monster in the maze encounter tables has
  1-30; the 29 with 0 are event monsters (145-173). The MPT parties use 1-25 (the Diamond
  Knights 0), the NPC parties 1-25. **[code]** (`scripts/trebox.py`)
- **Chest or not.** A chest (the 3D box, FUN_800152fc, and the trap menu) only when
  `encounter_source` is 2, a fight square, and the index is under 30. Otherwise
  `chest_open` jumps straight to state 0x50 and `chest_loot` pays with no chest:
  - a wandering token (source 0, id 0xffff, the moving red magic circles): gold only.
    `chest_loot` gives items only when the source is 2 or 4 or the id is 0xfffe.
  - a type-2 token (source 0, id 0xfffe: the MPT parties of goblins, orcs, ogres and the
    like) or an NPC party fight (source 4): gold and items, loose.
  So a won fight-square fight always brings a chest, a won magic-circle fight always
  pays gold and never an item, and a party fight pays gold and sometimes items. **[code]**
  The harness agrees: 217 of 217 fights on a fight square had a chest, none of 584
  monster fights off one, none of 431 party fights, none of 425 story fights. **[emu]**
- **Leave** on the chest menu ends the battle with nothing, gold included. A trap that
  goes off still pays the loot afterwards, unless it wiped the party. After an Alarm
  fight is won, `chest_open` sees 0x80079784 = 1, clears it, and pays the original
  chest's loot with no chest. **[code]**
- **What a record pays** (`chest_loot`, FUN_800c8388). Gold = (c d s + b at +0x50..+0x52)
  × the u32 at +0x54 × (dice at +0x58..+0x5a), split among members below status 0x20;
  every record's minimum is above 0, so every paying fight gives gold. Items, if +0 is 1
  (it is in all 30): three slots k, each paying on `rand_below(85)` <= the u32 at +8 + 4k,
  so a slot printed as N% pays (N+1)/85 (20 → 25%, 80 → 95%). A slot's item is
  +0x14 + 4k (base) + step × +0x20 + 4k + `rand_below(+0x38 + 4k)`, where step starts at 0
  and goes up while `rand_below(90)` <= +0x44 + 4k, to at most +0x2c + 4k. The item goes
  to a random standing member with a free slot, and is lost if nobody has room. **[code]**
  The gold ranges match emonoya's table exactly; its slot and step percentages are the raw
  record values, so the real odds are a little higher.
- The shape is Wizardry I's (TREWARD: chest flag, trap bits, up to N entries of chance,
  gold dice, item range), and the split is the same idea: Wizardry I pays a monster's
  wandering table (nearly all gold only) away from its fixed-fight squares and its room
  table (nearly all chests) on them. **[inf]** for the lineage.

### The town (E-town.md)

- **Temple.** The fee (level × 100 paralysis, × 200 stone, × 250 dead, × 500 ashes) is
  paid before the roll. Paralysis and stone always cure. The dead come back with
  1 HP on rand(0..99) < 60 + 2 × VIT, else turn to ashes; ashes come back with full HP
  on < 68 + 2 × VIT, else the character is Lost and deleted. Ashes are easier to raise
  than the dead.
- **Inn.** Rooms cost 0, 10, 50, 200, 500 or 10,000 G a week for +0, 1, 3, 7, 10 HP or
  full; each paid week ages the character a week (the Stables a day), and one level-up
  is tried per stay.
- **Boltac's** pays half the price for anything sold; uncursing destroys the item;
  selling out nothing earns a free Book of Movement, more than once.
- **Tavern recruits** come from pools gated by alignment, wipes and progress, matching
  a June 2000 fan tally.

### After the ending (postgame.md)

- **No new game+.** `king_ending` (JOUKA 0x800a52cc) titles every party member (roster
  +0xc5 bit 0), gives the first member 1,000,000 Gp, disbands the party, sets a
  game-cleared byte (0x8008c4da) that nothing reads, rolls the credits and goes to the
  Save screen, then town. Nothing carries into a new game. **[code]**, end state **[emu]**
  on the Japanese disc.
- **The title** turns on Otaka (1 in 7,778 per random-event placement), a hidden sound
  test at the tavern's card table (SELECT, with recruit 10 in the party and Music on),
  recruit 8, the Fortune Teller's "The End", an MP refill at the King's, Guy's party's
  title lines and a status emblem. It turns off the Fire Golem altar, the coffin and the
  mysterious man's scenes for that party. **[code]**
- **The real post-game** (the Priestess's Door on Training Maze B8, then the Dragon's
  Cave, story_flags bit 31) needs the RING OF MEDIUM's stats on a level 5, age 18
  female Elf Priest, not the ending. **[code]**

### The Edge of Town, the Training Grounds and the save (F-edge-save.md)

- **Creation.** Bonus points are 7-10 (about 95%), 17-20 (4.5%) or 27-30 (0.2%). The
  class list follows the stats and the alignment table. Accepting a character that rolled
  under 10 points offers "Retrain?": Yes trains them three years, to level 4 and three
  years older (emulator-checked 2026-10-12; first written as "declining" and "a year").
- **Class change** resets each stat to the higher of the race base and the new class's
  minimum, adds three years and unequips everything not cursed.
- **The save** is one file of two blocks: a header and a 0x2400-byte image whose layout
  is fully mapped (`scripts/re/savefile.py` decodes it). Nothing in saving, loading or
  resuming touches characters left in the maze.
- **Creation costs nothing.** A new character starts with 100 gold (`training_create`
  0x800af5d8 sets `new_char.gold = 100`); a Fighter also brings a Long Sword and Leather
  Armor, worn. Going to the Training Grounds empties the party: everyone waits in the
  tavern (emulator, 2026-10-14, the harness mule).
- **Out of the party, a character keeps everything.** The tavern's Remove Member
  (`tavern_remove_member` JOUKA 0x800aa0a4, state 0x19) writes only the party record
  (0x8007e812 slot = 0xff, then the parties table); it never touches the roster
  (0x8007d708, 0xd0 a record, pack words at +0x20). A spare character can hold items.
- **Give at the Edge of Town** (Prepare > Inspect > Items > Give, `edge_give_item`
  HAZURE 0x800b3c6c) shows both packs side by side and moves items either way; it won't
  open for a character with an empty pack. Its regeneration bookkeeping reads the wrong
  pack slot: after a give it takes the given item's regen from slot `0x80079c60` (the
  Inspect menu's cursor, 1 here) instead of the list row `0x80079c6b`, and a swap reads
  slot `0x80079c65` (the Items menu's cursor, 2). The code was copied from the camp's
  Give, where `0x80079c60` is the list row. Only items with a regen value (Item +0x21)
  are affected; not yet seen in play.
- **Equip at the Edge of Town** (Prepare > Inspect > Items > Equip, `equip_menu` HAZURE
  0x800afa9c) runs the camp's equip prompts on the same fields: slot `0x80079b7a`,
  prompt `0x80079562`, state `0x8007956c` (5, 10, then 15 at each slot's prompt, 20, and
  110 then 0 at the end), candidates at `0x800905e0`. Only the cursor differs: the
  Edge's list row `0x80079c6b` instead of camp's `0x80079c60` (0 for none, k for
  candidate k - 1, in both). The Edge's own state `0x800796e1`
  stays at 45 throughout. Cross backs out one screen a press: the Give lists, "to
  whom?", Items, the member's menu, then "Inspect whom?" (45 -> 35 -> 25), so one visit
  can serve several members (emulator, 2026-10-15, the harness backups).

### Records (G-records.md)

- The character record's fields (status bits, age, stats, the pack's flag bits:
  sub hand, main hand, equipped, identified, cursed), the item table (restrictions,
  curse, break chance, price, stock, AC, to-hit, damage, swings, slaying, battle spell),
  monster records, race and class tables, the seven EXP tables, HP dice, spell points
  and learning, level-up stat rolls and death of old age.

### Bugs, descriptions and open decisions

- `docs/re/bugs.md`: every bug found, in three groups. Group 1 (seventeen clear bugs,
  four of them found by the harness runs, one by the rescue test and one by the lock test) is fixed in `asm/bugfix_*.asm`.
- `docs/re/description-check.md`: item, spell, Compendium and help text checked against
  the records and the code (18 spell ranges in the original are wrong).
- `docs/re/decisions.md`: the open questions and Chris's decision on each (all decided).
- Bacortu in fixed battles (2026-10-17, harness ch17 report 5): the party's cast seals
  group 1 or 2, the row number the pick stores, not the group aimed at; and it has no
  resistance check. D-battle.md "Healing and buffs"; on `docs/waiting-on-chris.md`.

## Notes the translation depends on

These came from fitting the English into the game. They're the reason for most of the
patches in `asm/`.

### Loading files

- The executable holds four tables of file locations (MSF + sector count); a loader call
  takes (destination, index, table). `scripts/gametext.py --files` lists them, and
  `scripts/relocate.py` moves files that outgrow their sectors and patches the tables.
- A file may only grow as far as its load buffer allows. Limits checked so far, all in
  `relocate.py`'s `MAX_SECTORS`:

| File | Loads to | Limit | What follows |
|---|---|---|---|
| SISETU.OBJ | 0x801d8c00 | 14 sectors | live data at 0x801e0200 |
| I_NAME_E.OBJ / I_NAME_J.OBJ | 0x801d1000 | 12 sectors | FIGHTMSG.OBJ, resident at 0x801d7000 |
| FIGHTMSG.OBJ | 0x801d7000 | 3 sectors (unchanged) | SISETU.OBJ at 0x801d8c00 |
| NPC_MES1-5.OBJ | 0x801a0400 | 32 sectors | shared staging area (wall textures, portraits) |

- NPC_MES files load when a party is met, after the portrait TIM has gone to VRAM through
  the same buffer. The portrait uploader (0x8001d93c) is called again mid-conversation
  with 0x801a0400, finds no TIM magic there and does nothing, in the original too.
- EVENTMES.BIN (table 2 index 26) is 27,623 bytes in 14 sectors, so it can grow 1,049
  bytes in place (`extendByBytes` 1049) without moving. The event review pushed it 326
  over on 2026-10-03, and until 2026-10-04 the encoder silently dropped every event
  translation (build.sh only printed the ERROR). build.sh now stops on an encoder
  ERROR. Checked: the game's loader reads the whole grown file, tail included.
- String offsets in the text files are 16-bit, so no text file can pass 64 KB.
- Save states hold loaded files. After a build that changes text, or moves a file, old
  states show stale text or read the wrong sectors; regenerate them (`mkstates.py`).
  - A state from before a build that moved files reads the NPC files from the old
    sectors and shows blank boxes. Copying the four file tables (0x80051760-0x80052700)
    from the built SLPS_026.91 into RAM after loading fixes that.
  - FIGHTMSG.OBJ is loaded once at boot and stays resident, so a state made on an older
    build keeps that build's battle text for as long as it runs, and with newer code
    around it prints garbage ("Mars looses at Flap Insect wi / th / 0088ththerer...",
    seen 2026-10-11 in a test state descended from an old one). The same goes for an
    emulator save state carried across a patch update in play: continue from the
    memory card instead.

### CD reads: the DsPacket race ("You've met someone!" lock)

- Every disc read goes through the CD library's DsRead (0x80038300; libds, identical
  bytes on the Japanese disc). `load_file` (0x80012d18) calls it and spins on DsReadSync
  (0x800386b0); `load_file_alt` (0x80012f5c, the encounter path 0x80020e10) queues an
  async read instead: 0x80079bc2 = 1, and the pump 0x800130a4 calls DsSync (0x80036bf8)
  then DsRead and sets 2, then 3 once DsReadSync reports 0. Its pending read is in
  0x80079748 (MSF), 0x800795ec (index), 0x8007986b (table), 0x80079824 (destination).
  The next load first loops on the pump until 3.
- DsRead has DsPacket (0x80036888) put four commands in the library's 8-slot queue (ring
  at 0x80098628, 0x18 bytes a slot, count 0x800986f0). Each slot is written in order: id
  (0x80036b08), command, parameter bytes (memcpy 0x800380cc), parameter pointer
  (0x80036b38), then the count. The second of the four is Setmode, whose parameter is
  the mode byte.
- The commands are sent from interrupts. libds's VSync callback sends Getstat, and when
  the drive answers (INT3, handled in the same exception if it comes before the VSync
  handler returns) the dispatcher sends the packet's next slot (0x80037358 → CD_cw
  0x800350cc). It issues the slot under its cursor (0x800986ec) if the slot's id is
  non-zero (0x800360dc, 0x80036efc); the count only has to be above 0.
- The stall: the VSync lands while DsPacket is between the Setmode slot's id and its
  parameter pointer (instructions 270-318 after DsRead's entry, 48 instructions), and
  the VSync handler runs long enough for the Getstat answer to arrive inside it. The
  dispatcher sends Setmode with a null parameter, CD_cw refuses it ("no param", returns
  -2 at 0x80035118), and the packet goes no further. DsReadSync keeps reporting the
  whole file (33 sectors for M_DT005) and the main loop spins in `load_file_alt`; the
  screen holds, the music plays on (the sound driver runs in the VSync handler), and no
  input is taken. After about 1,200 frames the library times the read out, DsReadSync
  returns -1, and MAIN's load pump (0x800130a4) issues DsRead again (retry count
  0x800798c9; three tries, then a blocking `load_file`). So it's a 20-second freeze, not
  a lock: from `rips/harness/t3/metlock/v1_r6b/f3066.state` with no input the read
  finishes at frame 1,263, and at frame 63 with the fix laid over MAIN. (Corrected
  2026-10-13: this note first said nothing retries. The harness had given up 350 frames
  into the stall.)
- Traced (`rips/harness/t3/metlock/`): the t4v1 lock replays exactly from its goal state
  (`replay.py`, `inrep.py`). The meeting read M_DT005 (table 1 index 49, LBA 2109) starts
  301 instructions before the VSync; one frame later (532 before) it's fine. In the
  stall a single exception runs from instruction 248,395 to 280,083: Getstat sent at
  257,625, Setmode with a null parameter at 279,839, the parameter pointer stored by the
  main thread at 280,170. If the handler returns first (a lead of 277 in the shift
  sweep, a 14,000-instruction exception) the read goes through.
- Not our patch: the library is byte-identical, the files read (M_DT003-006) sit at the
  same LBAs with the same sizes on both discs (our relocations only touch table 2), and
  the read is one the original makes. Our text code does change how many instructions a
  frame takes, so it moves which reads land in the window; the harness can't finish
  Japanese battles, so the rate on the Japanese disc wasn't measured.
- Not the emulator either, though its timing matters. Beetle answers a command after
  12,315-15,315 cycles (`cdc.c`, `PendingCommandCounter`); psx-spx gives 19,000-201,000
  (average 50,401) on hardware, so the answer comes inside a long VSync handler less often
  there. None of Beetle's CD options touch that delay (`cd_fastload` only scales the
  sector rate, `cd_access_method` is host I/O), and RetroArch's Beetle HW defaults
  (interpreter, sync, 2x) run the same timing as the harness.
- How often: two locks in about 60 hours of harness play (41 chapter 1 runs; of 121
  stuck states, only those two are in this condition), both at the tiger approach. Timed
  over four chapter 1 runs: 10,337 reads, 21 starting within 2,000 instructions of a
  VSync, none in the window. At the t4v1 meeting, 1 of 100 input shifts locks.
- Fix (applied, `asm/bugfix_dspacket_race.asm`; docs/re/bugs.md 1.12 says why): DsPacket
  writes each slot's id last, so the dispatcher can't take a slot that isn't finished.
  14 words in both copies of the fill loop, same instruction count. Tested in RAM: the
  t4v1 repro (same VSync point, lead 301) and all 100 shifts read normally; two chapter 1
  runs make the same reads in the same frames (one frame off in one); the suite passes
  187 of 187 on a patched test copy of the disc. Freed slots always read id 0 (the packet
  pop clears them, 0x80035d10; so do the queue resets), and the dispatcher issues a slot
  only when its id is non-zero (0x800360dc, 0x80036efc), so a slot whose id is written
  last can't go out half-written.

### The VWF block and libds's play list (the post-ending freeze)

- After the ending (credits, START, the automatic save) the game froze on the town logo
  over six "Empty" boxes. The CPU sat in the kernel's unresolved-exception loop (0x5d0);
  the kernel's TCB (0xa000e29c) had EPC 0x800a2004, cause 0x28 (Reserved Instruction),
  ra 0x80060f9c. Every chapter 18 run hit it. Ours, not the game's.
- MAIN 0x800393f0 is libds DsPlay (between DsSearchFile's object and
  DsStartReadySystem). Its state runs 0x80060dfc-0x80061137 (the next variable,
  0x80061138, is DSREADY's): +0x10 (0x80060e0c) is the TOC buffer DsGetToc (0x80038180)
  fills, 4 bytes per entry, entry 0 plus one per track (4 entries on this disc, to
  0x80060e1b); +0x1a0 (0x80060f9c) is the play list, the caller's track list copied in,
  up to 99 tracks and a 0 (to 0x80061128). Read in the code; a write watch over the
  whole state saw only these.
- Remisse's vwf.asm put VWF_LUT and the HAZURE, JOUKA, MAZE and MCARD centering wrappers
  at 0x80060e97-0x80060fe7, all inside that state: the table over TOC entries 34-54, the
  wrappers over play-list entries 0-19. The range is zeros on the disc, and nothing
  touches it until king_ending (JOUKA 0x800a52cc) calls DsPlay(1, {3, 0}, 0) for the
  credits' CD track (0x800a5ae0; FUN_800a5cb4's call at 0x800a5e7c stops it). The play
  list's 3 and 0 land on centering_JOUKA_wrapper + 0x10 (its `lw ra` and
  `j 0x800dbe58`). The next centered town line (town_print, JOUKA 0x800dbd7c, the first
  after the save) runs into the MAZE wrapper, jumps to MAZE's 0x800a1fa8, which is JOUKA
  data, and dies at 0x800a2004. The save itself was already written.
- Only the wrappers were hit. The table would take a disc with 34 or more tracks.
- Moved to 0x800159b8-0x80015bf3 (`asm/vwf_lut.inc`): FUN_800159b8 and FUN_80015ad8, two
  sprite-slot setups (the 0x8007b4d0 records, with and without flag 0x1000000) that
  nothing calls. Checked in every module (MAIN and all seven overlays): no jal, j or
  branch into the range, no pointer word, no lui/addiu pair that makes an address in it
  (`rips/agents/vwffix/tools/refscan.py`, `deadcode.py`), and Ghidra lists no caller. The
  block needs 0x149 bytes from 0x800159bb; the rest (to 0x80015bf3) stays dead code.
- Watched over a run of every chapter (1-18, one run each from the previous chapter's
  end state, chapter 1 from power-on; 5.7 million frames, about 26 hours of play, with
  chapter 17 cut off after 90 minutes of training): with exec coverage and read
  and write watches on 0x800159b8-0x80015bf3, nothing ran there, read it or wrote it
  except the BIOS loading the executable at boot, and RAM matched the disc at every
  check (578 checks; summary in `rips/agents/vwffix/runs/sweep/summary.txt`). The
  kernel's exception handler reads the word at EPC when an interrupt lands in patched
  code (pc 0xccc); that's the only other reader, and it reads code, not data.
- The table's address keeps the old one's alignment (0x800159bb, 3 mod 4), and a pad
  byte follows it, so the table, the pad and the four wrappers are the same 0x149 bytes
  as before. get_VWF_spacing_in_a0 compares the code with CHARSET_SIZE loaded by `lui`
  (0xd10000), so it has no real bound; a code past 0xd7 reads the bytes after the table,
  and those are unchanged. (No English text encodes past 0xd7; the sweep's only read
  past the digraphs' end was 0xd7 itself.)
- vwf.asm's other MAIN area, 0x80073a40-0x80073c74, is PushMatrix's stack (0x800739f8,
  20 entries of 0x20, depth at 0x800739f4): entries 2-19. Static worst case, following
  every jal from each PushMatrix caller (MAIN 0x80016524, GsSetLightMatrix 0x8003de88,
  four in CMAIN): depth 1. The sweep saw depth 1 at most (0x800739f4 never above 0x20)
  and no game write past entry 0. catalog_vwf.asm's 0x80073c78-0x80073cf4 is the stack's
  overflow and underflow printf strings, only printed on an error.
- Checked on the built disc (md5 edeb302b3ac31790c9c4116b6a8e1b7e), no RAM written: a
  Save and Suspend card from chapter 18's the_man state, then power-on, Load Data and
  Resume Adventure on each disc, and chapter 18's goals from there. Same frames on both
  up to the save. After it the old disc froze on the logo (EPC 0x800a2004, ra
  0x80060f9c); the new one reached the town bar, and the tavern and inn showed their
  centered lines. 179 per-string shots (battle, talks, town, events) and 22 boot-to-maze
  shots came out pixel-identical on the two discs.
- What the original does after the ending (checked 2026-10-17 on the Japanese disc,
  from power-on with a Save and Suspend card made at the Grounds' entrance with the
  ring, then Load Data, Resume Adventure, triangle into town; the same input on the
  fixed disc and on the old one). After START the Save screen (MCARD, game_state 0x32)
  saves by itself (with a save already on the card it asks "Overwrite it?", No
  selected). Then the town logo over six "Empty" boxes: that's the game's own screen,
  the party disbanded (town_state 1; circle was pressed there on every disc, as the
  harness does). Then the town bar
  (town_state 5) with the cursor on the tavern and no party, and the town works. The
  standing members are titled (roster +0xc5 bit 0), the first one has the 1,000,000,
  the dead aren't titled, and everyone is in town (area 0xff). The fixed disc ends in the
  same states in the same order, with the same roster (names, levels, status, gold,
  titles, location), 45 frames later
  (27,615 against 27,570 from power-on). The old disc froze on the logo. On the Japanese
  disc DsPlay writes the same 3 and 0 at 0x80060f9c: it's the library's, there too.
- A save state made before this fix keeps the old MAIN, while the overlays reload from
  the disc and jump to the new address: such a state crashes at its first centered line.
  Test it from power-on or a state made on a fixed disc.
- Review follow-ups (2026-10-17, Chris approved): the width lookup now stops at the
  table's end (codes 0xd8-0xff get 12 px; before, they read the wrappers as widths), and
  BATTLE's FUN_800d3100, the chest screen's centered title strip, centers on the measured
  pixel width in t9 instead of glyphs x 8 (helper at 0x800c3300). Writeup-notes "The
  vwf.asm review".

### Text printer

- One printer (reader at 0x8001e0c0) draws dialogue, battle and event text. Codes below
  0xd8 are English glyphs and digraphs, priced by the VWF table at 0x800159bb
  (0x80060e97 before the post-ending freeze fix; `asm/vwf_lut.inc`).
- Glyphs 0xb6 and 0xb7 are `"` and the digraph `w ` in the English font, but the
  Japanese voicing marks (゛ ゜) to the printers, which drew the glyph before them in its
  voiced form and swallowed the mark. The maze's event box (0x8001ff04) did it after any
  glyph ("how hard" printed "ズhard"); the other printers ask a helper that each overlay
  carries (MAZE, MCARD, JOUKA, CMENU, HAZURE, BATTLE), which did it after kana-like codes
  (`y "` printed as ブ). `asm/voicing_marks.asm` turns all of it off, so a `"` inside a
  line is safe now; `npcfit.py` still flags it, which does no harm.
- Two more printers merge inline without the helper, and were missed at first: BATTLE's
  (0x800d19a4, the battle box and menus; test at 0x800d1a68) and MAZE's text_draw
  (0x800a201c; 0x800a20e0). FIGHTMSG 33 "tries to blow away" printed "b  away": "lo" +
  "w " drew a blank voiced cell. Every inline test is the same three instructions,
  `addiu v0, code, 0x4a / andi v0, v0, 0xff / sltiu v0, v0, 2` (code - 0xb6 < 2). The
  printers only merge with the 12 px font on (0x8007977a bit 0).
- The line measures skip the marks as well, since a merged mark takes no room. A line
  with `"` or `w ` was measured short and printed right of center by half the glyph's
  advance: 2 px per `"`, 6 px per `w `. The measures, all with the same test: the event
  box's first line (0x8001fb4c, test at 0x8001fc98) and later lines (event_box_print,
  0x800201f0), the battle box and BATTLE's single centered lines (both MAIN 0x80022024,
  test at 0x800220cc), each of these only for the 12 px font; text_at in MAZE
  (0x800a1f7c), MCARD (0x800ad618), JOUKA (0x800dbe2c) and HAZURE (0x800bca4c), always.
  The battle expander's wrap column for an inserted name (text_expand, 0x8001e2d0)
  skipped them too, while the name's length counted them, and MCARD's typewriter
  (0x800b3de0, test at 0x800b3ec8) revealed a mark for free with the glyph before.
- A count and the sprites it stands for must change together. The battle box fades its
  text in line by line: FUN_800d202c stores the measure's glyph count for each line at
  0x8008d340 + 8 x layer, and FUN_800d23f4 fades that many sprites, line by line, and
  calls the box done when the faded count equals the layer's sprites in use (0x80079938).
  If a line draws more sprites than its count, the extra ones never fade in and the box
  never finishes. That hung the first version of the fix (2212979), which patched the
  measure in MAIN: a save state keeps MAIN's code from the build it was made on, while
  BATTLE.BIN reloads from the disc at every fight, so a state made on an older build ran
  new BATTLE (no merge) with old MAIN (skip marks). "Ocelotl tries to blow away / Mercury
  with a body slam." drew 42 sprites against counts of 20 + 21, the period never faded
  in, and the box waited for good (phase 46). The measure in MAIN is left as it was;
  BATTLE passes it font 0 at both calls (0x800d21a0, 0x800d3114), since its only use of
  that argument is "skip marks in the 12 px font". Merge and count now sit in the same
  file in every pair: event box (MAIN), text_at and text_draw (each overlay), battle
  (BATTLE.BIN), and no mix of old and new files can disagree.
- Every mark test in the eight code files (clean disc), and what's done with it:
  - MAIN: 0x8001e2c8 expander wrap column, 0x8001fc90 and 0x800201e8 event box
    measures, 0x8001ffe0 event box merge: patched. 0x800220c4 battle measure: left,
    BATTLE passes font 0. (The expander's test, with its font check, was later removed
    whole by word_wrap.asm, which keeps its digraph table there.)
  - BATTLE: 0x800d1a60 merge: patched. The helper (0x800d3510) returns 0.
  - MAZE: 0x800a1f74 text_at measure, 0x800a20d8 text_draw merge: patched.
  - MCARD: 0x800ad610 measure, 0x800b3ec0 typewriter: patched; 0x800ad7ac asks the
    helper. JOUKA: 0x800dbe24 measure: patched; 0x800dbf8c asks the helper. HAZURE:
    0x800bca44 measure: patched; 0x800bcbac asks the helper. CMENU: 0x800be15c asks the
    helper. CMAIN: none.
  - Name entry (JOUKA 0x800b86f0-0x800b8b98, HAZURE 0x800aeca0-0x800af164) and CMENU's
    name store (0x800a8a4c) handle the ゛ ゜ keys of the kana grids, which really are
    marks; the Latin grid (0x8005e120 + 132) has neither code. Left alone.
  - The name expanders (MAIN 0x8001e5ac, 0x8001e814, 0x8001f0d8; JOUKA 0x800e2468,
    0x800e903c; CMENU 0x800a59c0; CMAIN 0x800a4fd8) turn a stored voiced kana (0xf7 xx)
    into base + mark, and glyph_prepare (0x8001f558) draws a voiced cell only when a
    merge hands it a mark. Only names typed on the kana grids reach them, and those
    don't show as kana anyway: single-byte codes draw English glyphs.
  Found by scanning for the `addiu 0x4a` test and every compare against 0xb6-0xb8. Any
  count the original keeps of sprites to come has to skip marks to be right in
  Japanese, so the scan finds them all. Of the readers of the layer counts, only
  FUN_800d23f4 compares them with a count taken from the text. No English text encodes
  to 0xd8 or above, or to a two-byte code.
- Town text (JOUKA) goes through text_at (0x800dbd7c: x, y, a2, SISETU string, a 5th
  argument on the stack). With the flag at 0x80079772 set, it ignores x and centers the
  line: start = 168 - (W + 12) / 2 for a line W px wide, and clears the flag. The 12 is
  apparently the terminator: the measure skips its 0xff but prices the 0x40 as "th"
  (12 px). It's the same for every line, so centered lines agree with each other, about
  6 px left of 168 (checked: "Not enough gold." 83 px starts at 121, "Which room?" 66 px
  at 129). 0x800dba48 (y, a1, string, a4) sets the flag and
  calls it; that's how the message row (y 0xa6) prints. Many lines are placed at fixed
  x instead, sized for the Japanese, and most of those are columns meant to be left
  aligned. Two weren't: the Inn's "Not enough gold." (SISETU 57), printed at x 0x70
  (お金がたりません, 96 px, 112 to 208) from 0x800c6cd8 and 0x800c7054, so the 83 px
  English line sat 9 px left of the row's center; both now call 0x800dba48
  (`asm/inn_gold_message.asm`). And the Temple's chant, four words drawn one at a time
  at fixed x (`asm/temple_layout.asm`, ours since 4b09b08), which sat 10 px left; its
  positions now center the finished line with a 4 px space between words, and have to be
  redone if a word changes. The Inn's "To the next level, you need N more exp." under
  100 exp is one line at fixed x 28 and 124 (0x800c7c30), left aligned like the
  original; at 100 or more it's two centered lines (2026-10-13).
- The maze's message bar (y 0xa2, printed with FUN_8001d368) centers on x 160; in the
  emulator's shots the game's x shows 14 px further right, and the bar spans 14-334
  there. "{name} can't act." (SISETU 525), from the locked-door menu (MAZE FUN_800ae1c8,
  state 2) when the picked member has status & 0x3e0, was placed by fixed-width
  arithmetic: the name loop (0x800ae3f8-0x800ae47c) sets s2 to the index of the 0x40 in
  the name's 0xff 0x40 terminator (name length + 1), and x = (320 - 12 × (s2 + 10)) / 2
  (0x800ae480-0x800ae498), the Japanese line in 12 px glyphs. The English sat 48-63 px
  left. `asm/cant_act_centering.asm` makes it x = 136 - 5 × s2 / 2, for name letters of
  about 5 px (VWF_LUT + 1: lowercase 4-8, mostly 5-6; capitals 7-10) and " can't act."
  at 49 px; mixed-case names of 1-8 letters land within 2.5 px of 160 (measured: -1.8 to
  +0.8 for Jo, Lu, Kai, Earth, Mercury). The first replaced word is the loop branch's
  delay slot and still writes only v1, which the loop reloads (2026-10-17).
- The NPC talk runs with MCARD.BIN at 0x800a1000, not MAZE.BIN.
- The dungeon NPC box is 288 px by 3 lines, pages split by `\n\r`.
- Class tests that mask the wrong bits (2026-10-19). The greetings test a member's class
  with `andi 0x80` (the female bit) and compare the result to a class number, which can
  never match. Reiran's young-Ninja greeting (2:64 / 3:66, "Is that a Thieves Dagger?")
  can never show: the Ninja-under-20 test (class 0xc, age 10-19; new characters start at
  15-20 by `training_create`, age = 15 + rand_upto(5), so 15-19 in play) is at MCARD 0x800cdb14 and
  its name copy at 0x800cde74 (Balbo's variant 0x800cda60), and 0x800d3718 / 0x800d3a78
  (Fontana's variant 0x800d3664); `andi 0x7f` at all four opens it. The mask hid a second
  bug: the name copy is only on one of each picker's two paths. With `story_flags` bit
  28 set (only the card game's code sets it, CMAIN 0x800ab574 / CMENU 0x800b7ee8), the
  line is a 50% pick and the name is copied into 0x80089ac0 for {ff12}. With it clear,
  the usual case, the line is picked every time Reiran speaks and nothing is copied, so
  {ff12} showed whatever the buffer last held: the last party member (the status panel,
  0x800ad89c, draws each name through it) or, at Fontana's, the first member (copied by
  0x800d3bd8, the helper for the greeting's other line). So bit 28 decides the odds,
  not whether the line shows. That path now jumps into the other path's "set the line,
  copy the name" code (0x800cdf74 → 0x800cddf0, 0x800d3b78 → 0x800d39f4). Both fixes:
  `asm/bugfix_reiran_ninja_greeting.asm`, bugs.md 1.17. Zaril's Ninja count (0x800d40d0
  in 0x800d3fd4) has the same slip, but that function ends by overwriting talk_str_a
  with a random 33-35 anyway, so 36-38 also need the missing returns. Guy's party
  (0x800bec78 in 0x800be88c) tests for a Thief the same way, but a correct `& 0x7f` loop
  after it sets the same flag for the opposite case (no Thief), so that one is harmless
  and fixing it alone would break the flag.
- The "too embarrassing to say" greetings are a dirty-name filter (2026-10-19). Guy's
  party's picker (MCARD 0x800be88c) compares each member's name with twelve entries at
  0x800a1eb0 (10 bytes each, game encoding, hiragana and katakana pairs): ちんこ, ちんぽ,
  まんこ, きんたま and the slurs かたておち and きちがい. A match picks Lychee's 1:72 ("too
  embarrassing to say... {name}, eek!"). It never fires, in the original either: the
  loop loads the name with `lbu` and the list with `lb` (0x800becf8 / 0x800becfc), so
  any list byte from 0x80 up, the 0xff terminator in every entry included, compares as
  -1 against 255. Checked in the emulator: a member named ちんこ never got 1:72 on the
  original code; with `lbu` at 0x800becfc (RAM only) "Dick" and "RETARD" got it on 12
  of 12 of Lychee's turns. The line also copies no name, so {ff12} shows whatever the
  buffer last held (the last member). The list is now English (`asm/naughty_names.asm`,
  DICK/Dick, COCK/Cock, CUNT/Cunt, SHIT/Shit, RETARD/Retard, BALLS/Balls in the Japanese
  words' slots, as typed on the Latin grid: one code per letter, A-Z 0x0b-0x24, a-z
  0x25-0x3e, then 0xff 0x40; lengths count the terminator). Lychee's check is fixed
  (`asm/bugfix_lychee_name_filter.asm`, bugs.md 2.9): `lbu` at 0x800becfc; the load
  delay slot after it stores the member's record offset (t2) at sp+0x16, a spare pair in
  local_a8, and a match leaves the member loop (0x800bed4c → 0x800bed88), so it keeps the
  matching member's. Where 1:72 is picked (0x800bf048, 0x800bf108) the name is copied to
  0x80089ac0 by an 11-word routine over the unreferenced save-rename at 0x800ab384. The
  'Mule' load (0x800bebc8) is unchanged. Only one {ff12} buffer: Guy's 1:114 in the same
  greeting shows the same name, as Alstron's copied lines already could.
- The scholars' name checks (2026-11-28, bugs.md 2.11). Bergamot (greet_bergamot_line
  0x800d85e8) greets members named after Wizardry II's Princess Margda and Prince Alavik
  (4:12) and Cresson (greet_cresson_line 0x800d8c98) a member named after the god
  DIMGUIL (4:14, and 4:21 in the same branch). The lists are at 0x800a84a4 (マルグダ, 8
  bytes compared), 0x800a84ae (アラビク, 7) and 0x800a84b8 (DIMGUIL already in Latin, 10),
  copied to the stack each call; both pickers compare the party's own members. Neither
  could match: `lb` list loads (0x800d8858, 0x800d88d8, 0x800d8d64), and kana names the
  Latin grid can't type. Now `asm/bugfix_name_checks.asm`: each load is a `jal
  name_fold` (0x800a82a8, 7 words) with an `lbu` in the delay slot; name_fold makes a
  lowercase name byte (0x25-0x3e) its capital, so any capitalization matches. Lists hold
  MARGDA and ALAVIK; Alavik's loop is 8 bytes. Both pickers save ra in the prologue, so
  the jal is safe. Tested in the emulator. The DIMGUIL branch's 1-in-5 pick (0x800d8e64)
  has a boys/girls arm without the mixed-party case, which since bugs.md 2.4 leaves
  talk_str_a unstored for a mixed party (0x800d8ef8); that branch now goes to the main
  chain's s1 test (0x800d8fa4) and on to 4:20 (bugs.md 2.11).
- The tavern joke names use the same kind of compare (bugs.md 2.9). Lychee's 1:68
  'Mule' (8 bytes at 0x800a1ea8, アイテムもち), Lilia's 1:75 / 3:48 'Richguy' (6 bytes at
  0x800a1f34 and 0x800a694c, かねもち) and Alba's 2:50 'Appraiser' (6 bytes at
  0x800a4f50, かんてい) all load the list signed, so none can match. They're meant for a
  character at the tavern, in no party (`rescue_candidates`, 0x8008d300), but compare
  `roster[k]` for k below the candidate count, so the first few roster characters
  instead. Alba's loop counts 6 bytes and then tests for 8, so hers can't match even
  unsigned. Alstron's 1:60 'A' (あ, plus 100 G) is three byte tests in his picker
  (0x800bdc08) and works: name[0] == 0x40, name[1] == 0xff, name[2] == name[0]. It now
  tests 0x0b, 0xff, 0x40 for 'A' (`asm/joke_names.asm`).
- Rosea's picker (0x800cd600) was built the same way but the name check was never
  written (fixed, bugs.md 1.18; the old behavior below). Machine code: a3 = someone knows Loktofeit (+0x5a bit 1) or carries item 0x11e
  (Ruby Slippers); t1 = a lost character; t2 = a man aged 16-25 (age-16 < 10, +0x0b bit 7
  clear). Without a3: t1 gives 2:55 (lost, with the name), else the test at 0x800cd9ec
  compares a0 with s0, both always 1 (a0 is loaded with 1 in the delay slot at
  0x800cd7a4), so 2:56 (the embarrassing name) always plays. 2:57 for a young man
  (0x800cda08) and the plain 2:52 "Good day" / 2:53 "Hello" coin flip (0x800cda20) are
  unreachable; Ghidra drops them as dead blocks. 2:56 also never copies a name, so
  {ff12} shows whatever the name buffer last held. With a3, t1 and t2 together the
  greeting is a 1-in-4 pick of 54-57, which is the only way 57 shows; a3 alone gives 54.
  The fix (`asm/bugfix_rosea_greeting.asm`) writes the check, comparing unsigned, with
  Guy's list, and copies the matching member's name for 2:56. In the 54-57 pick, 56
  without a rude name gives 54. Space: the random pick's lost-character case had its own
  52-word copy of the no-a3 path's "copy the lost name, 2:55" code; it jumps there now,
  and the new code fills the 50 freed words (0x800cd7f4-0x800cd8bb).
- The battle box wraps at 24 glyph codes per line. Messages are expanded by 0x8001dfc0
  into 0x8008b400; only the battle call (BATTLE.BIN 0x800d1e20) turns wrapping on. The
  original moves an inserted name that won't fit to the next line, but breaks plain text
  wherever it hits 24, mid-word included, and where that lands depends on the name
  lengths ("Jupiter sweeps Cuautori wi / th LANCE."). `asm/word_wrap.asm` adds a
  lookahead at each space (and each digraph ending in one), so words move whole.
  `fightfit.py` simulates it over every combination of name lengths.
  When a word filled the line exactly, the plain space after it started the next line
  ("Mercury peppers Xicalli with / BLOW GUN.", 2 px right of center; 19 strings could do
  it, found by the play harness, 2026-10-12). An automatic break now skips a plain space
  that follows it (advancing the source pointer); explicit {ff21} breaks are untouched.
  The break before a name went in after the space before the name, which stayed at the
  end of the line, half a space left of center ("Xicalli whips Venus with / vines.";
  16 FIGHTMSG strings could do it). All three automatic breaks now go through one
  routine, `write_break`, which puts the {ff21} over a plain space just before it (every
  caller has a nonzero column, so that byte is on the current line). The room came from
  sharing it: the three inline copies of the {ff21} sequence became one, returning
  through t7, which the original function never uses (2026-10-13).
  A digraph that ends in a space ("s ", "A ", ", " and nine more: 0x8b-0x92, 0xad, 0xae,
  0xb2, 0xb7) is one glyph code with the space drawn into it, so a break after it still
  left that space at the end of the line ("Giant Ant calls for help! A / monster
  appears.", 2 px left of center). The lookahead breaks after such a digraph, and the
  name path breaks after one when a name follows a word like "plays ". `write_break`
  now also rewrites the byte before the break through a 45-byte table at 0x8001e2b0,
  indexed by code - 0x8b: each digraph ending in a space becomes its letter (0x8d "s "
  -> 0x37 "s", 0xb2 "A " -> 0x0b "A"), every other code in 0x8b-0xb7 maps to itself.
  It's one code for one code, so the expander's column, the battle box's per-line glyph
  count and the sprites drawn don't change; the line's measured width loses the space,
  and the measure (MAIN 0x80022024) and BATTLE's drawing read the same buffer. The fix is
  all in MAIN, so no mix of MAIN and overlay builds can disagree about it. Room: the
  name path's check (0x8001e164-0x8001e194) lost two nops and a second lui, so
  `write_break` moved to 0x8001e198 and grew to 22 instructions; the table took the
  name copy's 12 px font and voicing-mark test (0x8001e2b0-0x8001e2df), which
  voicing_marks.asm had made always say no, leaving "count any one-byte glyph below
  0xf8" in three instructions at 0x8001e2a4. 24 FIGHTMSG strings can break after such a
  digraph (`fightfit.py --digraphs`); no event or NPC text can, since only the battle
  call wraps and no explicit line break in them follows one. FIGHTMSG strings without
  `"compress": true` (0, 103, 113, 214, 255, 264-285, 287) are encoded with no digraphs.
  A full line with an explicit {ff21} next in the source got the automatic break and then
  the explicit one, so an empty line sat between ("Earth dispels Noisy Tempter." / "" /
  "(4 destroyed)", FIGHTMSG 106 with a 5-letter character and a 13-letter monster; 188
  "{ff13} nullifies\nthe spell." with a 16-letter one). `break_at` now reads the next two
  source bytes and, if they're {ff21}, goes back to 0x8001e410 with no break; the explicit
  break then sets the column to 0 (0x8001e160). Only "line full" can get there with
  {ff21} next: at a space, the lookahead measures an empty word. {ff40} needed nothing:
  when a message ends at column 0, the function's tail (0x8001e418) backs the buffer up
  over the last {ff21} and writes the {ff40} there. The name paths can't break before an
  {ff21} either: the break before a name tests that name, and the break inside one only
  fires past the line. Room: @check (0x8001e3fc) tests both conditions with one branch
  (slt, slt, sltu) and loads the source pointer for `break_at` in that branch's delay
  slot (nothing at 0x8001e410 reads t3, so it's harmless when not taken), which freed the
  `lw` `break_at` began with; s3 = 0xff and s2 = 0x21 let a bne and a beq test the two
  bytes with no constants. 0x8001e2fc-0x8001e350 is now full. `fightfit.py` models the
  rule and reports a blank line (two breaks in a row); 106 and 188 were the only strings
  that could leave one (2026-10-15).

### The tilde (code 0xc3)

The large font's code 0xc3 is the Japanese wave dash 〜, 11 px wide in the VWF table
(font sheet graphics/SYSCG_000001_04b_01c.png, x 72, y 188). On 2026-11-06 we tried a
narrow English tilde for sing-song endings: 5 px in two rows, then 6-8 px in three
(mock-ups in rips/review/tilde/). None read as well as the wide wave, so Chris kept the
original. Before any change, every way the code reaches the screen was checked, and the
results hold for any later change to the glyph:

- Text files: of the 15 in sections.json, eight strings ship a tilde, all on purpose: the
  two dreamland doors (EVENTMES 190, 192), Otaka (EVENTMES 311, 312, 315) and Lychee
  (NPC_MES1 67, 131, 227). The Japanese uses 〜 in 37 more strings (spell damage ranges in
  STATUS, Gaura's オ~), and none of their English has one. No string ships untranslated.
- Hard-coded text: a scan of every other file on the disc for a 0xc3 with Japanese on both
  sides found none in the executables or overlays (MAIN, CMAIN, BATTLE, MAZE, MCARD,
  JOUKA, HAZURE, CMENU); the hits were all graphics, map data and movies. In a two-byte
  kanji code (f7-ff xx), c3 is a second byte and isn't the glyph.
- Our asm: no string uses the code (the card game's strings are ASCII, another font).
- Names: none of the three name-entry grids (MAIN 0x8005e120) has it, so a name can't.
- Code: five instructions in the original load 0xc3, and none is a glyph. MAZE
  FUN_800a5d50 passes it as FUN_800a8948's first argument, which that function never
  reads; MAZE square_examine calls event_show(0xc3), EVENTMES string 195; MCARD
  talk_chat_builder sets message 0xc3 in a chat script; JOUKA training_create prints
  SISETU string 0xc3 + n through town_print.
- The small font has its own tilde in another cell, untouched.

A narrower glyph would only shorten lines, so no fit could break; centered lines (the
dreamland doors) would move by the difference.

### Text buffer

- Dialogue, event and castle strings are expanded whole (every page) by 0x8001dfc0 into
  a buffer at 0x8008b400 before printing. Nothing bounds it, and 16 bytes of live data
  sit at 0x8008b640, so a string that expands past byte 576 has that stretch overwritten:
  measured with filler strings, 557 bytes print whole, and at 625 bytes page 9 shows a
  run of zeros and loses the rest of the line. This is the "random cutoff" in long
  narrator lines in Remisse's notes. Our longest are SISETU 326 (445 bytes), EVENTMES 234
  (424) and NPC_MES4 151 (378). `textbuf.py` holds every string to 544 bytes, leaving
  room for inserted names, and the build stops if one is over.

### Pillar guardians: the box and the dust race

- Answering Yes to "Will you touch it?" at one of the four Grounds pillars runs the
  summon at MAZE 0x800afb34 (only caller: `maze_prompt_result`, 0x800bef20). It opens
  the event box ("The pillar begins to shake ... attacks.", EVENTMES), locks walking
  input (0x800796ab = 1; `maze_walk` zeroes the pad words while it's set, 0x800a9790),
  sets walk sub-state 0x80079878 = 3 and a countdown 0x80079790 = 99.
- Sub-state 3 runs 0x800cc9fc each logic frame (every other frame): count down, animate
  the dust (0x800afc2c: up to 32 particles, spawned with the BIOS `rand()` while the
  count is 2 or more; returns how many are alive), hold the count at 1 while any are
  alive, then sub-state 0 and **0x80079bf1 = 2** (0x800cca4c), the request to start the
  guardian's fight. `maze_frame` picks that up through 0x800c5ca8 / 0x800c5f78, which
  clears the request and the input lock and starts the battle.
- The box closes itself when its text has finished typing (printer 0x80079992 reaches
  0x64; no press needed, and presses don't speed it up). `maze_frame` sees that at the
  top of the frame (0x8001fb4c(6, N, 1) returns 1) and clears the box flag 0x80079838
  **and 0x80079bf1** (0x800a3234, in the delay slot, so on every box close).
- So the two finish independently. If the box closes first, or on the same logic
  frame (the box check runs before `maze_walk`), the cleared byte doesn't matter and
  the fight starts. If the dust ends first, its fight request is wiped one or more
  logic frames later when the box closes. Nothing else ever clears 0x800796ab: the
  game keeps running, the box text stays drawn, and no button does anything. Only a
  reset gets out.
- **Original code, exposed by the English.** MAZE.BIN and the box code in MAIN
  (0x8001fb4c, 0x800224xx) are byte-identical to the Japanese Rev 1 disc. The dust takes
  the same time on both discs; the Japanese text finishes 78-94 frames ahead of it
  (200 RNG seeds at the bird, never negative). The English text is three times as long
  and finishes 84 frames later, which puts it at -6 to +10 frames: 6 of 200 seeds hang,
  about 3% per pillar event (`rips/harness/t3/freeze/race_dist_seeded.jsonl`). The
  message speed setting doesn't change the event box's speed.
- **Fix (applied, `asm/bugfix_pillar_race.asm`; docs/re/bugs.md 1.11):** the dust step
  also waits for the box. Two `nop`s in MAZE.BIN at 0x800cc9fc (s0 = 0x80080000 there):
  - 0x800cca20 `nop` → `lbu a0, -0x67c8(s0)` (the box flag, 0x80079838)
  - 0x800cca28 `nop` → `or v0, v0, a0` (busy = particles alive or box open)

  The count then holds at 1 until the box has closed, and the request is set after the
  clear. No extra space needed. Checked on the built disc: 0 of 200 seeds hang at the
  bird, and at the snake (matched states, old disc against new) 11 of 200 hung before
  and none after. Seeds that worked before start their fight on the same frame; the
  ones that hung now start it 4 frames after the box closes, the earliest the others do.
- MAZE.BIN is read from the disc on entering the maze, after the START menu and after a
  battle. A save state taken in the maze on an older build runs the older code until one
  of those happens.

### Glyph sprite layers

- Each glyph is drawn as a sprite from a pool ("layer"). A screen sets up four layers
  when it opens (0x800db3d0 in JOUKA calls 0x8001f150 per layer; 720 sprites in all;
  table at 0x8008b390: start, size). 0x8001f840 refuses a glyph once its layer is full,
  so text simply stops: there's no error and no wrap.
- Boltac's Trade screens put the shop name and the one-line caption in layer 1, sized 28.
  "Boltac's Trading Post" takes 14, so captions showed only 14 glyph codes ("Choose an
  item to un", "Which weapon i"); the Japanese name is 7. `asm/shop_caption_layer.asm`
  makes it 58, taking 30 from layer 0 (270 -> 240; its peak over every Trade flow is
  130). Measured peaks after the change: layer 1 at most 43.
- The maze's event box opens through 0x80021af0 (x, y, rows, columns), which sizes
  layer 1 at rows x columns, 3 x 24 = 72: one sprite per Japanese character. English
  ran out (48 event strings were cut, e.g. ".........Sure enough, the" at the Shrine
  door). Measured in the real box: spaces count, a line that scrolls off gives its
  sprites back, a new page frees them all. `asm/event_window_pool.asm` doubles the size
  to 144 (the maze reserves 400 for that layer first); `evfit.py` checks any 3 lines in
  a row on a page against it. Test rig: `rips/states/shrine_door.state`, search
  (triangle) at the Shrine door, EVENTMES loaded at 0x801a0400; the expander won't read
  past the original section, so test text goes over an existing string.
- The event box centers each line, counting its spaces. The Japanese pads lines with
  spaces on both sides (often to a common width, so a quote's continuation lines
  indent); padding kept on one side only pushes an English line off center. A page
  break ({ff20}) without {ff26} before it doesn't wait: the page clears at once.
  `scripts/evsweep.py` prints every event string through this box and saves each page.
- The NPC talk box drew a 181-glyph test page whole; `npcfit.py` holds pages to that.
- The town status screen (tavern and Boltac's Inspect, JOUKA 0x800cbec0; the Training
  Grounds' Inspect is another screen and never runs 0x800cbddc) sizes the layers 346,
  70, 190, 114. With START's help on, layer 1 holds the five bold command
  labels (50 glyphs: that font has no digraphs) and the help line, which got the other
  20: "Spells can only be read here, not ca" (2026-10-07, in the play-through).
  `asm/status_text_pool.asm` moves 20 from layer 0 (item list and spell grid: 164 with
  six items, a full eight with two-line names still drew whole) to layer 1, so the help
  line gets 40. The bar shows x = 18-332 with lines centered on 168, so a help line can
  be about 300 px (roughly 35 glyph codes); past that it spills off both ends.
- Most town screens ask 0x800db3d0 for 186, 154, 186, 114: 640 of the 720, leaving 80
  unused, and layer 1 (facility name, menus, the help bar, the tavern's speech boxes)
  ran out first. The Inn's room list is seven lines padded with spaces to line up the
  prices, and every space is a sprite, so with the room help on the bar layer 1 was full
  at 154 and the help lost its end ("Restores all HP for 10000G a"). Nothing in town
  allocates a layer outside 0x800db3d0 (every 0x8001f150 call logged over a crawl of the
  town came from it), so the spare sprites are free to use. The Inn makes no call of
  its own: it keeps the town map's layers (the call at 0x800a34bc, sizes set from
  0x800a3488), as do the King's Chambers and Edge of Town. `asm/town_text_pool.asm`
  has the town map ask for 172 instead of 154: the room list without its help line is
  133 sprites and the bar shows about 39 glyphs. Nothing else on those screens comes
  near 154 (the King's fullest page with its title and caption is 129, packed), and
  every other screen keeps what it asked for. Two earlier versions rewrote the setup
  routine to hand layer 1 all 80 spares (234), then 18 on every screen with room;
  both gave sprites to screens that never use them.
- `scripts/cutsweep.py STATE KEYS` reports lines cut short while KEYS play; a line
  refused at its first glyph is static text being redrawn into a layer it already
  filled (name entry and character creation do it every frame), which is harmless.
- Glyph sprites record their cell: 12 px cells (from v = 0x50, 21 to a row) are the
  regular font, which has the letter pairs; 8 px cells (21 to a row) are the bold font
  of the menu labels and names, which has other glyphs in the pair cells (the status
  screen's "Sort Items", packed, drew as "S∂/I3ms"); 6 px cells are the small font.
  So a string may be packed only if it's only ever drawn in the 12 px font.
- `scripts/castlecrawl.py` walks the town's menus from a save state (every button on
  every screen, breadth first, a screen being the set of live glyph sprites) and logs
  what each screen shows, read back from the sprite pool, since the game only redraws
  glyphs that change. `scripts/castlereport.py` matches each line to its string and
  flags cut-offs, unpacked text in the 12 px font, pair codes in the other fonts and
  lines near the screen edge.
- Boltac's catalog and the Monster Compendium bypass the pool: their glyph-list renderer
  (`asm/catalog_vwf.asm`) fills one GsSPRITE per glyph and sorts it, every frame. The
  Compendium's struct is at 0x800ecaf0 (sorted at 0x800ea120), the catalog's at
  0x800ec998 (sorted at 0x800e335c); x, y at +4, +6 from the screen centre, width at +8
  (12 or 8), tpage at +0xc (0x0f the font, 0x1f kanji), u, v at +0xe, +0xf. Both draw
  14 px right of the struct's x. The crawler watches writes to the struct and logs it
  at each sort; those lines are layer 4 in its output.
- Layers are allocated first-fit from the 720-sprite pool (0x8001f150: size, layer;
  0x8001f428 frees one, or all with -1; 0x8001d164 frees and reallocates one). The table
  at 0x8008b390 is 6 bytes per layer (start, size, 0); glyphs in use per layer are at
  0x80079938, the running total at 0x80079c38. In the maze, layer 0 is 192 at the start
  of the pool and layer 1 follows it at 192.
- The training maze's sign (SISETU 492, shown when you search at it) resizes layer 0 to
  172 at 0x800bef6c in MAZE.BIN, one more than the Japanese text's 171 glyphs. 192 is the
  most it can get without moving layer 1. `asm/training_sign_pool.asm` sets 177, exactly
  what the English takes; `signfit.py` checks it after every build. Test rig:
  `rips/states/training_sign_front.state`, triangle.

### Spell bar

- Inspect Character > Cast Spell shows the highlighted spell's description (STATUS.OBJ
  420-503) in a one-line bar. It prints the first 30 glyph codes and drops the rest; the
  cut is by codes (digraphs count once), not pixels. Remisse's "about 40 characters" is
  this limit. Every current description fits (Wish is exactly 30); `spellfit.py` checks.
- Writing a test string into RAM while a description is on screen and then moving the
  cursor can show only the tail of the text. That's an artifact of editing RAM under a
  drawn string; normal cursor movement, fast or slow, draws correctly.

### Item catalog

- The catalog draws the item's picture, then the description below it, and clips the
  text at about y=220 with no scrolling. ITEM.DAT has 252 pictures at 152x108 (text
  starts at y=129, 7 lines of 13 px) and 55 at 152x152 for polearms, long staves,
  robes, cloaks and full armor (text starts 39 px lower, 4 lines). The Japanese under
  tall pictures never runs past 4 lines. `itemfit.py` checks every description against
  the right limit; found by Chris on the Emerald Robes, 2026-10-04.
- The pictures are stored normal-sized first, then tall, each set in item order, with
  picture 0 a "file not found" placeholder. Description k is item k up to 24 and item
  k+1 from 25 on: entry 24 holds two strings, the Battle Axe's, then after its {ff40} terminator the
  Nunchaka's (item 25). The game shows each on its own.
- Only JOUKA.BIN (the castle-town overlay, loaded at 0x800a1000) reads these pictures:
  the shop catalog and its detail screen. The card game has its own copies
  (CB/DAT/ITEM_S.DAT and ITEM_L.DAT, the same 252 + 55 split).
- 0x800de244: the item's picture entry has bit 0x8000 for tall; tall pictures load from
  sector 0x8dc + 12n, normal ones from 9n, through 0x800e3dcc. The a2 passed there
  (0x4c/0x36) is only the upload strip size. The upload takes width and height from
  the TIM header, so a shorter TIM displays cleanly.
- 0x800deb1c (JOUKA.BIN 0x3db1c): the description's y is a fixed base plus tall × 39,
  built as ((s3 << 2) + s3) << 3 − s3. `subu v0,zero,s3; andi v0,v0,N; nop; nop` sets
  the tall offset to N. The parchment ends at y=227; text starts at y=129 + offset, in
  13 px lines.
- Tested 2026-10-04 (emulator, six items): offset 26 with the pictures cut to 139 rows
  shows a full 5th line under tall pictures, no overlap, normal items unchanged.
- Chosen 2026-10-04: offset 30 (`asm/catalog_tall_text.asm`) and pictures cut to 143
  rows (`scripts/itempics.py`, run by build.sh): 16 trimmed, 11 moved up, 28 shrunk
  (1-9%). Each picture is a copy of the panel's parchment with the item on it, so only
  the item is moved or scaled and it goes back onto the bare parchment
  (`graphics/item_panel_bg.png`); scaling the whole picture misaligned the texture.
- **The catalog's name list reads its names one after another** (2026-10-16, the
  namefix work). ITEM.DAT section 5 (0x5c234a, after a u16 block size 0x1979) is 349
  u32 offsets, then the names. JOUKA 0x800e1d20 walks the file's blocks by their u16
  sizes, copies the block (0x80024c40), takes only the first offset, and reads the names
  in turn up to each {ff40} (0x800e4570). The other offsets aren't used there. So the
  names must stay in order with nothing between them. Pointing a repeated name (KATANA,
  STAFF...) at an earlier copy dropped a string from the run, and the last read ran off
  the list into section 6: the catalog went black and the CPU sat in the exception
  handler. A byte left after a shortened name is read as the start of the next one:
  the IRON GLOVES fix left a 00 after it, and the Hats list showed "0FEATHERED CAP"
  (glyph 00 draws as 0) until `namefixes.py` repacked the list.
  `rips/agents/namefix/` in the namefix worktree has the coverage diff and the variants
  tried.

### Battle text and monster files

- Monster data sits in DATA02/M_DTnnn.BIN at 0x10280 (in RAM, 0xd0-byte records from
  0x8008a918). Each of up to three attacks has a u16 noun at +0xac/+0xb6/+0xc0 and a verb
  byte two bytes later.
- BATTLE.BIN adds 427 to the noun; if the result is 2000 or more it subtracts 2000 and
  sets a flag. The result indexes I_NAME_E.OBJ, whose strings 427-938 were never
  localised in the English-mode file: 428-557 mirror the item list, 558+ are natural
  attacks (claws, fangs, stinger). The verb indexes FIGHTMSG.OBJ.
- An attack whose noun is 0x100 or more is an ability, not a blow: `monster_attack_roll`
  (0x800aaed0) casts the spell in its +6 byte the way an item is used, with the verb byte
  as the message ("tries to lull a strange dance", FIGHTMSG 214 through
  `battle_message_build`'s mode 5). Because it goes through the item path, silence
  doesn't stop it. The Nightmare's and the Merry Puppet's attack 2 is [19, 1, 46, ...]:
  the dance is Katino. `monster_melee` (0x800aaa04) picks attack 1 on rand(100) > 68 when
  it's usable, else attack 0, so a fighting Nightmare dances about a third of the time
  on top of its 45% Katino column. (Agent 9, 2026-10-14, from the n1v1 chapter 8 fight:
  92 Katino casts and dances in 19 rounds.)
- In a battle, the current group's monster record is at 0x801b0680 (in
  rips/states/battle_wriggle.state).
- **Which template an attack prints** is fixed by its noun (code read 2026-10-15).
  `monster_attack_roll` (BATTLE 0x800aaed0) adds 427 (0x800aafe8), takes 2000 off a noun
  of 2000 or more and flags it (0x800ab084), and sends a noun of 683 or more to
  `cast_spell` as an innate ability with the attack's +6 byte as the spell (0x800ab0d0).
  `cast_spell` (0x800abcc0) sets message code 5 for a monster's ability, the action code
  is now a spell, so `battle_run_actions` (0x800a8548) returns 3 and
  `battle_message_build` (0x800b4194) prints FIGHTMSG 214 "{ff13} {ff15} {ff14}." with
  no target. Any other noun is a melee hit: return 2, and 108 or 109 (109 when the 2000
  flag was set) "{ff13} {ff15} {ff18} with {ff14}.". {ff15} is FIGHTMSG[0x80079a14] and
  {ff14} I_NAME_E[0x80079a9a] (MAIN 0x8001ebf4); both are copied from the attack's verb
  byte and noun. So one attack never prints both. Attack 2 runs when its raw noun is
  0xff or more or it has swings, attack 3 only with swings (`monster_melee` 0x800aaa04);
  no attack 3 on the disc is an ability.
- The party's lines (98/99) get verbs 1-20 only: 2s+1 or 2s+2 for the weapon's subtype
  s (0-8; only weapons carry the hand bits), 19/20 bare-handed (0x800a963c), through a
  20-byte table at 0x800a12f8. Instruments use 60, 62, 63 and 64 as whole sentences and
  other items 212 (`cast_spell`). Breath messages are +0xca - 50, i.e. 78-97.
- FIGHTMSG 65-71 (未使用, 65 without a terminator in the original), 61 and 74 are
  never printed: no record's verb byte, no party verb, and no constant in the code
  reaches them. The English uses 61, 65-71 and 74 for the abilities' targetless verbs
  (the verbfix work, 2026-10-15); `scripts/re/attackverbs.py` lists every attack, its verb
  and its template, and writes the verb patches (`binary/*.verbs.json`).
- **Who an ability hits** (code read 2026-10-15). The ability's spell (attack +6) runs
  through `cast_spell` with the target `monster_attack_roll` picked from the spell's flags
  (`spell_flags_table` 0x800d5874). The party is group 0 with a front row (members 0-2)
  and a back row (3-5). 0x40 (one group) hits a row: the target byte is 0 (front) or, when
  0x80079c32 and 0x800799e4 are both set (inferred: both rows standing), rand(2), and the
  handlers (`spell_damage_group` 0x800b0930, `spell_lios` 0x800af924,
  `status_spell_targets` 0x800b1524) take members 0-2, or 3-5 when it's set. 0x20 (one
  enemy) hits one member (`monster_target_random`). Neither bit hits the whole party:
  Tiltowait, Katiqurea and Galtomas hit both rows and group 7, Matokani all six. On the
  disc: rows for Katino, Melito, Lahalito, Ladalto, Maliqua, Barenes, Lios, Lorks, Masios
  and Bakadi abilities (most of them); one member for Badi and Labadi (Mictlan, Armor
  Zombie, Chamiabac, Demon Liche); the whole party for Tiltowait, Katiqurea, Matokani and
  Galtomas (Greater Golem, Demon Lord, Venus Man Trap, Goblin Canon, Rosea, Gauntlet
  Zombie, Mother). Seen in a fight: a Ghost's shriek (Lios) hit Venus, Dax and Uranus, and
  the next one Earth, Mercury and Eve.
- **Monster names lose their line break in messages** (code read 2026-10-15,
  rips/agents/namebreaks). The party records (MPT, NPT) store two-word names with {ff21}
  for the two-line enemy grid. MAIN 0x8001ebf4, which copies a name into a message for
  {ff13}/{ff18}, keeps the break only when 0x80079a9c has 0x400 (set only by the grid,
  BATTLE 0x800cdbb8) and otherwise skips both bytes (0x8001efb0-0x8001efd8), so
  "Arch{ff21}Ninja" printed "ArchNinja". A space before the break fixes the message and
  leaves the grid as it was (`namefixes.py`, 2026-10-16). The name length that picks
  FIGHTMSG 150 "{ff13} takes N damage." or 151 (the same with a break after the name) is
  counted by BATTLE 0x800b4cf0 from the singular slot, skipping the break and counting
  the space; 10 or more takes 151 (0x800b4450, 0x800b4964, 0x800b12b8). The space moved
  Arch Ninja, Rage Beast, Orc Knight and Orc Healer to 151, which reads fine ("Orc
  Knight / takes 14 damage."). Spell damage printed 151 for a short name too ("Kobold /
  takes 7 damage." after Halito and Badios), so some path picks 151 without measuring;
  not traced.
- `battleshow.py` renders any template/verb/noun combination in the real battle box, with
  `--monster NAME` to try other name lengths.
- NPC parties fight as monsters. The encounter loader (0x80021268) loads the enemy file
  as table 1 index id+0x2c; NPC parties use id 379+n, which is DATA02/NPTnn.BIN. Their
  member records sit at the end of the file in the monster layout, with katakana in the
  English name slots too. `nptnames.py` writes the patches in `binary/`, and `nptshow.py`
  forces a fight with any party to check the enemy panel.

### Card battle

See `scripts/cardref.py`'s header for the CMENU.BIN tables (passwords, Lv 1 templates,
EXP scale, Option bonuses, unit records) and `docs/cheats.md` for the card stock in RAM.

### Settings

- The Configuration settings are bytes at 0x80096378: Item, Monster and Spell Names and
  Status (0 = Japanese, 1 = English), Sound Output (1 stereo, 2 mono), Music, Effects,
  Sound Effects (1 = on), then message speed at +8. A save holds 12 bytes from here
  (MCARD.BIN copies them in at 0x800aae88 and 0x800acbb4).
- Three settings screens change them: Edge of Town (HAZURE.BIN, toggles at 0x800ac5a8),
  the maze's camp (MAZE.BIN, 0x800d9cb8) and a card battle's SELECT screen (CMAIN.BIN
  0x800aa904, through a spinner at 0x800adafc given min, max and steps on the stack).
  A card battle packs the eight bytes into the bits of 0x8008a260 (+1 is the speed)
  when the screen closes and unpacks them when it opens.
- The language switches are zeroed in system init, New Game (english_defaults.asm) and
  a reset in MCARD.BIN (0x800ad250). `asm/english_only.asm` keeps them on English
  everywhere above.
- Byte 9 is a card game flag (CMAIN writes it at 0x800b33b8 and 0x800b33e8). Bytes 10
  and 11 are unused: no code file reads or writes them except the save copies, which
  pack all 12 bytes into the save image (at +0x1eb5) in MAZE 0x800e5f34, JOUKA
  0x800dab10, HAZURE 0x800bc008 and MCARD 0x800aa518 and 0x800b26cc. MAIN's startup
  (0x80032200) zeroes 0x800795b8-0x800a0baf, so they're 0 at power-on. A 1 written to
  byte 10 survived Suspend Game and Load Data from a cold boot (emulator, 2026-10-13).
- The Edge of Town and camp screens are the same code (HAZURE 0x800abbd4, MAZE
  0x800d9304). The names come from a table of ten (x, y, string) halfwords (HAZURE
  0x800a10a8, MAZE 0x800a1cbc: STATUS.OBJ 61-69 and 75), drawn once on layer 0 when the
  screen opens. The options are drawn row by row in straight-line code on layer 1 at each
  cursor move, the unchosen one dimmed by 7 in 0x80079760. The cursor byte (HAZURE
  0x80079c5c, MAZE 0x80079c5a) runs 0-8, 8 being Done; screen row 6 (Sound Effects) is
  byte 7 and row 7 (Effects) byte 6.
- STATUS.OBJ 70-74 and 76-80 are Configuration labels the final game doesn't draw: Help
  Messages, Message Speed, Autosave, View (視点) and Status Bar display, and option
  strings including (常時表示／セレクトボタンで表示) and (1 2 3 4 5 止まる). No code that
  draws them was found. `docs/re/cursor-frame.md` ("Corner brackets: the full spec") has
  the details and a sketch that adds a row using byte 10.
