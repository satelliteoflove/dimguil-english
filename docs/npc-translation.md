# NPC dialogue (NPC_MES1-5.OBJ): translation notes

The dungeon NPC parties talk through DATA06/NPC_MES1-5.OBJ. One file is loaded at a
time, when a party is met, to 0x801a0400; `scripts/relocate.py` allows each up to 32
sectors (64 KB, which is also the most the 16-bit string offsets can address).

Translations live in `translations/NPC_MESn.OBJ.json` (JP `source` redacted as usual).
Check them with `scripts/npcfit.py [n]` after `scripts/build.sh` has produced the dumps.

## Layout

- The box is 288 px wide and shows 3 lines. A page break is `\n\r`.
- First line of a string is the speaker, then the speech opens with `"` and has no
  closing quote, matching the rest of the patch. Speech lines after the first on a page
  start with one space, as the Japanese does.
- English runs longer than the Japanese, so add pages where needed. Keep every page at
  3 lines or fewer (the first page's 3 includes the speaker line).
- Menus (`A:武器\nB:防具\nC:その他\nD:やめる`) keep their 4 lines and letters:
  `A:Weapons\nB:Armor\nC:Other\nD:Quit`.
- Quotes inside a line are single quotes ('Item'). The printer treats `"` as the
  Japanese voicing mark and merges it into the glyph before it, so a mid-line `"` can
  come out as a kana; only the `"` that opens a line is safe. npcfit checks this.
- Plain ASCII only. `...` for ・・・ (a long run of ・ can be a longer run of dots);
  no curly quotes or dashes the font doesn't have (`npcfit` reports those).

## Control codes

Keep every control code from the source, the same number of times.

- `{ff12}` a character's name (the player's, or a missing member's). Drop さん/殿/くん
  after it, or turn 殿 into something in the speaker's voice ("Sir {ff12}") when it's
  part of the character.
- `{ff11}0` a number the game fills in (price, percentage).
- `{ff30}2 ... {ff30}0` colours a spell name. Use the game's own English spell names:
  マディ Madi, ディアルコ Dialko, ラツモフィス Latumofis, ディアル Dial,
  ディアルマ Dialma, カドルト Kadorto, ディオス Dios, マディアル Madial.
  Write `{ff30}2Madi{ff30}0` and drop the `]` `[` around it. Spells named in plain
  text (ロクトフェイト Loktofeit and so on) use the same list, `rips/tl/spells.json`.
- `{ff40}` ends a string early; keep it where it is.

## Names and terms

Names follow the reference site's glossary (bartoks-trading-post), which transliterates
the NPC party names the same way everywhere.

The same names go into the party records the game shows in battle (DATA02/NPT00-15.BIN,
written by `scripts/nptnames.py`).

| Japanese | English | Notes |
|---|---|---|
| ガイ / ガイラルディア | Guy / Gaillardia | self-proclaimed hero, party leader |
| アルストロン | Alstron | priest, polite, dry, flirts; asks to be called "Al-chan" (アルちゃん), the one honorific kept, because the cutesy -chan on a tall formal priest is the joke and anime-literate players know it. His battle record (NPT files) says アルストン, the site's "Alston"; the patch uses Alstron there too, as the dialogue does 59 times. The party is named for plants: Gaillardia, Linaria (toadflax), Lychee, and Alstron from Alstroemeria (アルストロメリア), so the dialogue's spelling is the meaningful one and アルストン looks like a shortening |
| リナリア | Linaria | fighter, big, cool, big-sisterly |
| ライチ | Lychee | mage, cutesy teenage witch girl, calls herself "Lychee" |
| フリチラリア | Fritillaria | thief, a small man (likely a Hobbit), cheeky (おいら) |
| リリア / リリアセウス | Lilia / Liliaceus | bard, 17, flirty |
| アルテミシア | Artemisia | cheerful, digs up lost spells |
| セファラ / サファラ | Cephala | bishop, polite and earnest (サファラ appears once; same person) |
| ザリル | Zaril | leader, gruff but decent |
| バルボ | Balbo | dwarf, Evil-aligned Lord, rough-spoken |
| アルバ | Alba | ranger, formal, melancholy |
| ロゼア | Rosea | gentle, healer |
| フォンタナ | Fontana | polite |
| レイラン | Reiran | ninja, sassy |
| ガウラ | Gaura | shy, halting speech (stammers) |
| クレオ | Cleo | scholar |
| クレソン | Cresson | scholar |
| ベルガモット | Bergamot | cranky old man (じゃ/のぅ) |
| 巫女(さん) | the Priestess | |
| 神殿 | the Shrine | 地下神殿 Shrine Vaults |
| 迷宮 | the maze | |
| ガイネス / ガイネス城塞都市 | Ganess / the Fortress City of Ganess | |
| ギルガメッシュの酒場 / 酒場 | Gilgamesh's Tavern / the tavern | |
| カント寺院 / 寺院 | Temple of Cant / the Temple | |
| ボルタック商店 | Boltac's Trading Post | |
| 冒険者の宿 | Adventurer's Inn | |
| 古代文字 | ancient glyphs | |
| 石板 | stone tablet | |
| 属性 / 性格 / 戒律 | alignment | 善 Good, 中立 Neutral, 悪 Evil |
| 勇者 | hero | Guy's self-description |
| 邪教徒 | heretics | |
| 灰 / ロスト | ashes / lost | |

Classes and races use the game's English: Fighter, Mage, Priest, Thief, Alchemist,
Bard, Ranger, Psionic, Bishop, Samurai, Lord, Ninja, Monk, Valkyrie; Human, Elf, Dwarf,
Gnome, Hobbit, Faerie, Lizardman, Dracon, Felpurr, Rawulf, Mook.

Descriptions used before a name is known (大きな剣をかついだ男 and so on) become short
speaker tags: "Man with a greatsword", "Tall man", "Hooded woman", "Green-haired elf".

## Voice

This was written for a Japanese audience in the late 90s, and every NPC is built on a
stock character type of that era, marked by a first-person pronoun, sentence endings
and a verbal tic or two. The English has to carry the type, not just the meaning: a
reader should know who is talking with the speaker line covered. Give each character an
English voice that does the same job as their Japanese one, and keep it the same in
every file. Jokes stay jokes: the Japanese pokes fun at players who name characters
"あ", "アイテム" or "かねもち"; carry those over as names a player might really type
("A", "Mule", "Richguy"; the item-holding character is "Mule" because that is the English players' word for it).

What marks each one in the Japanese, and what that becomes in English:

- **Guy (Gaillardia)**. 俺, 〜さっ, よろしくっ!, 勇者. The self-appointed hero from
  "far across the sea", a hot-blooded shounen lead and a lovable blowhard. Loud,
  upbeat, grandstanding, exclamation marks, calls himself a hero at every chance; laughs
  off his own disasters ("Ha, ha... ow."). Friendly "you guys".
- **Alstron**. 私, ですな / ですねぇ, drawled politeness. The genteel, slightly
  lecherous priest who plays straight man to Guy and needles him with perfect manners
  ("Oh my, oh my", "Quite so", "if you'll pardon my saying"). Fawns over pretty women.
  Once Evil, and says so without embarrassment.
- **Linaria**. あたし, わ / わよ / わね, かしら, あら, ハイハイ, アハハッ! The big woman warrior
  (大柄な女, "big-framed", not tall) of a DQ3 party: the female Soldier in bikini armor.
  Cool and unbothered ("Oh yeah? So?", "Yeah, yeah...", "Not that I care much"), the
  straight man to Guy's hero talk, food-minded ("do you think monsters taste good?"), a
  good cook "though I may not look it", and a teasing older sister to the kids ("Well,
  hey there, boys"). Polite with strangers (1:49, 1:50, 1:117), casual with people she
  knows. Her Japanese is ordinary adult women's speech, with no rough or boyish forms, so
  she isn't a tomboy: no "ya", "'em", "Dunno", "Lemme" or "folks". Plain contractions
  carry her casualness. Short sentences, no drawl, no endearments. Profile:
  `docs/character-linaria.md`.
- **Lychee**. ライチ as "I" (and あたし, 私), あのね, ねぇねぇねぇ, 聞いて聞いて〜,
  すごいっしょ〜, キャハッ, えへ, 〜モン. The cutesy teenage witch girl (魔女っ子) played as
  a ぶりっ子, a girl who acts cute on purpose, not a small child: her tag is
  フードをかぶった女, her portrait is a teenager in a red hood with a star wand, she
  coos over a party of kids as "cute boys", and she's polite with strangers (何かご用ですか?).
  Also the party's soft-hearted airhead. Her name goes only where the Japanese has
  ライチ ("Lychee doesn't know him!"); where she says あたし, "I" ("I summoned a Greater
  Demon!"). Giggles ("Ehe", "Ehehe", "Tee-hee"), doubled openers ("Guess what, guess
  what?", "Listen, listen!"), and stretches only where the Japanese stretches
  ("bye-byeee" for バイバーイ, not for バイバイ). A sing-song sentence ending (なのー) is a
  tilde, not a stretched word: Chris chose "Lychee's a Mage~!" (1:131) and "Hello~!"
  (1:67). No folksy-kid spellings: no "meetcha",
  "y'know", "wanna" or "s'posed". Profile: `docs/character-lychee.md`.
- **Fritillaria**. おいら, あんたたち, 〜だよ, 〜な!, ヤァ!, スッゲー! A small grown man,
  almost certainly a Hobbit (tag 背の低い男, Alstron's 小柄な男性, a stocky portrait), not
  a kid, and touchy about being called little or a brat (5:29, 5:65). Cheeky with
  outsiders and in Zaril's party, whom he follows since Zaril saved him (5:84).
  Nervous, stammering and apologetic in Guy's party's group talk, a party that hits him
  when he fails a trap (1:254). Casual English with "gonna", "wanna" and plain
  contractions. No "ain't", no double negatives and no street-kid spellings
  ("whaddaya", "meetcha", "ya", dropped g's), because his Japanese is casual but
  grammatical (settled with Chris 2026-11-05). "See ya" and "Hiya" stay as set
  phrases. No "when I grow up": 将来 is "someday". Keep to what he says and don't add
  color the Japanese doesn't have ("scouted me special", "in a big hurry", "real
  nice"); "stiff as a board" (5:84) was kept because it only pictures 動けなくて.
  Stammers only where the Japanese stutters. Profile: `docs/character-fritillaria.md`.
- **Lilia (Liliaceus)**. あたし, ハァイ, なぁに?, ふぅん, 〜ねぇ, 〜わよぉ, a katakana ネ.
  A seventeen-year-old elf Bard, the oldest in Fontana's party of kids (3:227). A playful
  flirt who fishes for attention ("Interested in me?", "don't you want to scout me?",
  then "Kidding!"), rates the men she meets, and likes them older and suave (Alba, the
  elf scholar). Catty when it amuses her (the mock keigo of 1:74). Her drawl is in
  stretched vowels: "Hiii!", "Sorryyy!", "sooo", "'kay?", a flat "Hmm". No terms of
  endearment ("darling", "sweetie"): none of her Japanese has them, and the older-woman
  voice they came from was a misreading (docs/translation-notes.md, 2026-11-03).
- **Artemisia**. あたし, 〜のよ / 〜ね, bubbly. Energetic research girl who digs up lost
  spells and gets them wrong; cheerful, quick to exasperation ("Honestly, these two!").
- **Zaril**. オレ, 〜ぜ, 知らんと言ったら知らん. Gruff Dracon Lord, tough guy with a
  soft centre, stubborn. Clipped and plain: "I said I don't know. So I don't."
  (A few reaction lines are stiffly polite and sarcastic in the source; keep those.)
- **Balbo**. 俺様, 〜ねぇ, 知らねぇぞ, 〜っつう. Rough-mouthed dwarf Lord, a swaggering
  tough with a soft streak: he heals, sells, offers to haul your dead to the Temple, and
  catches himself "goin' all soft" (2:35). He's Evil by accident, not by nature (2:203):
  sparing a friendly monster turned him Good for a while (2:92), and killing one turned
  him back (2:93). Coarse English: dropped g's, "ain't", "ya", "don't come cryin' to
  me". His maze reports turn stiff and lordly in the Japanese (君たち, 〜たまえ); there
  the English keeps his words with complete grammar (translation-notes, "The leaders'
  maze-encounter voice").
- **Gaura**. オレ in katakana, stammers, ンー and humming, short comma-broken sentences,
  but mostly grammatical Japanese (only オレ,ガウラ drops its だ). The shy, kind giant, a
  Mook Mage who dreams of being a Samurai. Short, slow, stammering English with "I" and
  the verbs kept: "I-I'm Gaura. N-nice to meet you." Not caveman English: no "Me, Gaura"
  (Chris, 2026-10-20; see `docs/work/gaura-character.html` and review-lessons.md L10).
- **Reiran**. あたし, わよ/わね/かしら, ヤンなっちゃう, ハマっちゃって, なーんか, カスよ,カス.
  A Faerie Ninja, 18 though she looks younger, and touchy about it (2:207). A cheeky
  kunoichi: sharp-tongued, bored, after thrills and easy money, with a playful menace that
  turns mock-polite (2:105). She plays big sister to young parties and teases old ones.
  Her soft side shows when she scolds you to rescue your friend (2:41) and when helping
  the kids turns her Good (3:9). Casual, confident young-woman English: contractions,
  "ugh", "'kay", "ew", stretched words where the Japanese stretches them. "Like" and
  "totally" only where the Japanese has slang to match, not as a habit: her Japanese has
  no verbal tic, none of the late-90s kogal markers (チョー, マジ, じゃん), and its feminine
  endings make her a little older and sharper than a Valley girl (Chris, 2026-11-08).
- **Fontana**. 僕, です/ます, さん on others' names, a stammer when caught off guard
  (こ,こんにちは, ぼ,僕のこと), trailing ・・・. A 13-year-old Samurai from a samurai family
  and leader of a party of kids; real name Kikunoshin, registered as "Fontana" by Zaril,
  and his name is a sore spot he keeps coming back to. Shy and modest ("nothing
  interesting about me", "the sword's about the only thing I'm good at"), eager around
  seasoned adventurers, a little proud ("We won't lose to you!"), easily spooked (Balbo's
  party, the stranger). Level-headed for his age (Rosea's しっかりしてた), and he takes
  leading seriously: in his maze reports and at the altar he uses the leaders' stiffer
  voice (君たち, だ, かい, さらば; settled 2026-10-17). Twice the polite boy slips: he loses
  his temper with Zaril (おれのせいかよ, おい) and does a hard-boiled sigh over his name
  (フッ・・・やっぱりな). English: a polite, earnest kid in full sentences, "please" and
  "sorry", a stammer when flustered, no "sir" or "ma'am" (his Japanese has no titles),
  formal only where he's being proper ("we'll take our leave", "That's out of the
  question"), never an adult's idiom (Chris, 2026-11-28).
- **Cephala**. わたし, です/ます, humble forms (差し上げます, 我がリーダー), ・・・ pauses;
  plain speech only with friends (冷たいね,アルテミシアは) or when flustered (ごめんね). A
  13-year-old elf Bishop, prim and well-mannered, shy and terse with strangers. Under the
  manners she's dry and a little sly: the クックッ chuckle, a kid's blunt verdicts on
  grown-ups, a straight-faced "I'm still just a girl of 13" when she introduces herself,
  keeping score ("You owe me one"). Kind, a bit from above ("you poor things"). Clumsy
  only when an identify goes wrong; not ditzy, since she knows her magic and the Temple's
  odds. Polite, soft-spoken English in full sentences, contractions fine, the deadpan
  left dry rather than explained (Chris, 2026-11-21).
- **Rosea**. わたし, かしら, gentle feminine. The kind healer. Soft, warm, refined,
  worries about others.
- **Alba**. 私 / 俺, terse, ・・・. Ranger with a dark past. Few words, weary, pauses
  ("...Alba."), formal when kind.
- **Cleo**. 私, 〜ですよ, chatty. Elf scholar, a talkative professor who loves his
  subject, pleasant and faintly condescending; the late reveal should land.
- **Cresson**. 私, polite, timid (や,やめて下さい). Nervous scholar, apologetic.
- **Bergamot**. わし, 〜じゃ, 〜のぉ / のぅ, わしゃ. The crotchety old man. Old-codger
  English: "Eh?", "whippersnappers", "I tell ye", grumbling, "back in my day".
- **Man in armor**. 俺, 〜ねぇ, チッ. A rough, short-tempered adventurer.
- **Agan, the mysterious figures**. Grand, archaic, portentous.

## Guy's party and Dragon Quest III

Guy's party reads as a Dragon Quest III party stranded in a Wizardry game. No source
we found says so; the case rests on the facts below. They are kept apart from the
interpretation so either can be checked or overturned on its own.

### What the game says (NPC_MES1 string numbers)

- Guy calls himself a 勇者, "hero", in ten strings (1, 86-88, 115, 124, 128, 202,
  248, 295; 86-88 and 295 are one speech under two speaker tags). Three treat it as
  his class or rank:
  128 クラスは勇者だ ("my class is Hero"), 202 俺はロードでなくて勇者だぜ! ("I'm not a
  Lord, I'm a hero!"), and 1 俺は勇者だからそんな差別はしないつもりだ (he's above the
  alignment rules because he's a hero). His battle record shows him as a Lord (class
  letter L in the enemy panel, DATA02/NPT00.BIN). Wizardry has no Hero class.
- 115: 俺は遥か遠い海の向こうから来た勇者さっ, "I'm the hero from far across the sea."
- 248: 俺は勇者だから、やっぱ炎系や雷系の魔法が得意だなっ, "Being a hero, naturally
  I'm good with fire and lightning spells."
- The first four members are introduced as 僧侶 Priest Alstron (116), 戦士 Fighter
  Linaria (117) and 魔法使い Mage Lychee (118), with Guy the hero. Later additions are
  盗賊 Thief Fritillaria (120) and バード Bard Liliaceus (122). Linaria's portrait wears
  bikini-style armor.
- 238: Alstron tried to become a Bishop, was told his 信仰心 (the Piety stat) was too
  low, and asks この国では例の書物を神殿に持って行けばよいという訳ではないのですかな?,
  "in this country, isn't it enough to take that book to the temple?"

### What the other games do

- Dragon Quest III (Enix, 1988): the protagonist is the 勇者 (Hero). The Sage (賢者),
  which casts both mage and priest spells, is reached by taking the 悟りの書 to the
  ダーマ神殿 and changing class there (or by changing from Goof-off (遊び人) at level 20).
  The 悟りの書 was the "Book of Satori" in Dragon Warrior III (NES) and the Game Boy
  Color version, and "Words of Wisdom" in the 2024 HD-2D remake; the temple was the
  "Temple of Dharma", later "Alltrades Abbey". The female Soldier (戦士) wears Akira
  Toriyama's well-known bikini armor. Sources: https://strategywiki.org/wiki/Dragon_Warrior_III/Player_classes ,
  https://game8.co/games/Dragon-Quest-3/archives/463736 ,
  https://dic.pixiv.net/a/%E5%A5%B3%E6%88%A6%E5%A3%AB(DQ3)
- Wizardry never uses a book for this. The Bishop class change comes from an item's
  special power: ほうおうのローブ in Gaiden III, ほうおうのおまもり (Amulet of Pope) in
  Gaiden IV, and 法皇のローブ (ROBE OF POPE) in Dimguil itself (ITEM.DAT section 1,
  string 231). Source: the item tables in the 得物屋 archive (emonoya.net), which
  bartoks-trading-post mirrors in data/items/g3, g4 and dim.
- Dimguil can bring in characters from Gaiden III and IV (the Book of Movement lists
  "Scripture of the Dark" and "Throb of the Demon's Heart"), so a Wizardry player of
  the time knew those rules.

### Our reading (interpretation, not established)

- Alstron's "that book" and "that temple" are Dragon Quest III's, and 例の ("you know
  the one") assumes the player knows them. This is the firmest part: the mechanic
  matches exactly, and no Wizardry game has it.
- Guy is a Dragon Quest hero who doesn't fit Wizardry's classes: he insists he's a
  Hero, not a Lord, and claims the DQ hero's lightning magic, which a Wizardry Lord
  can't cast. "From far across the sea" would then mean from another game.
- The core party matches DQ3's classic lineup of Hero, Soldier, Priest and Mage, with
  Linaria's armor in the DQ3 Soldier style. Weaker: the Thief matches the class the
  1996 Super Famicom DQ3 added, and the flirty Bard may stand in for the Goof-off,
  whose female form is the bunny girl. Either could be coincidence.

### What that means for the translation

- Keep "hero" as Guy's word for himself everywhere; it's the running gag. Where he
  names it as a class (128, 202), capitalize it: "Hero".
- 238 doesn't name the book. The Japanese says only 例の書物, "that book, you know the
  one", and trusts the player to recognize it. An earlier version named it "Book of
  Satori" (Dragon Warrior III's English name); Chris thought that pushed the reference
  too hard, so it's now "that book to the temple. You know the one." (2026-10-05).
- Don't add Dragon Quest references the Japanese doesn't make.
