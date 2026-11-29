"""The suite's talk cases (regress.py kind 'talk'): one NPC party's handler, run on the
disc under test's MCARD code and talk text.

RAM-write setup, as in the talk tests under rips/re/work: start in a real talk
(rips/states/npc_talkmode.state), lay the disc's file tables and MCARD.BIN into RAM,
(keeping KEEP's runtime words), switch the talk to the party's handler (talk_party 0-4: Guy, Balbo, Fontana, the
scholars, Zaril) and restart it. 'met' marks every member as introduced to everyone and as
having seen the party before (the named greeting, chat topics and offers), 'stranger' as
neither (the unnamed greeting and the introductions). The party then picks Talk CHATS times and Leaves (play.talk mode
'chat'); the case passes if the talk ends back in a calm maze with lines shown. The
stage flags are the state's own. Test setup only; nothing here is for public shots.
"""
import os, struct
from harness import play, maze
from harness.game import Game, Stuck

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
STATE = os.path.join(ROOT, 'rips/states/npc_talkmode.state')
DISC_DIR = os.path.join(ROOT, 'rips/harness/disc/dimguil')
PARTIES = {0: 'guy', 1: 'balbo', 2: 'fontana', 3: 'scholars', 4: 'zaril'}
TABLES = (0x80051760, 0x80052700)        # the executable's file tables
MCARD = 0x800a1000
PARTY_IDS = 0x8007e812
REC = lambda r: 0x8007d708 + r * 0xd0
TALK_PARTY = 0x80079797
RNG = 0x80079558
# MCARD words the game changes as it runs, kept from the state when the disc's MCARD is
# laid over it: with 0x800ad640 reset to the file's value the talk menu's cursor never
# moves (found by bisecting the bytes that differ, 2026-11-28)
KEEP = [(0x800ad640, 4)]
# talk_flags (+0xc9) bit for each party's selector, "seen before" (C-talk.md: flags 24-28)
SEEN = {0: 0x01, 1: 0x02, 2: 0x04, 3: 0x08, 4: 0x10}


def cases():
    return [dict(id='talk:%s:%s:%d' % (name, who, seed), kind='talk', party=p, who=who, seed=seed)
            for p, name in sorted(PARTIES.items()) for who in ('stranger', 'met')
            for seed in (1,)]


def setup(g, party, who, seed):
    exe = open(os.path.join(DISC_DIR, 'SLPS_026.91'), 'rb').read()
    mc = open(os.path.join(DISC_DIR, 'MCARD.BIN'), 'rb').read()
    g.load(STATE)
    g.step(2 + seed % 7)
    w = g.e.write
    lo, hi = TABLES
    w(lo, exe[lo - 0x80010000 + 0x800: hi - 0x80010000 + 0x800])
    keep = {a: g.e.read(a, n) for a, n in KEEP}
    w(MCARD, mc)
    for a, v in keep.items():
        w(a, v)
    members = [r for r in g.e.read(PARTY_IDS, 6) if r != 0xff]
    for r in members:
        a = REC(r)
        seen = SEEN[party]                                   # the party's seen-before flag
        w(a + 0xc9, bytes([g.u8(a + 0xc9) | seen if who == 'met' else g.u8(a + 0xc9) & ~seen & 0xff]))
        if who == 'met':
            w(a + 0xc6, b'\xff\xff' + bytes([g.u8(a + 0xc8) | 0x0f]))   # met characters 0-19
        else:
            w(a + 0xc6, b'\0\0' + bytes([g.u8(a + 0xc8) & 0xf0]))
    w(TALK_PARTY, bytes([party]))
    w(RNG, struct.pack('<I', 0x1234 + 977 * seed))
    for a in (play.TALK_STATE, 0x800798a4, 0x80079a26, play.TALK_BOX):
        w(a, b'\0\0')                                           # restart the handler
    w(0x80079565, b'\0\0')
    return members


def run(case):
    g = Game(capture=True)
    setup(g, case['party'], case['who'], case['seed'])
    f0, m0 = g.frame, len(g.cap.messages)
    presses = play.talk(g, mode='chat')
    if not maze.calm(g) and not maze.settle(g):
        raise Stuck('talk: not calm after', where=g.where())
    lines = len(g.cap.messages) - m0
    if lines < 2:
        raise Stuck('talk: too few lines', lines=lines)
    return dict(result=True, frames=g.frame - f0, presses=presses, lines=lines,
                chats=play.TALKS[0])
