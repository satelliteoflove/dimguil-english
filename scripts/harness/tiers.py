#!/usr/bin/env python3
"""Which suite tier a disc needs, and whether a passing round covers it (Chris,
2026-11-28: the full suite mostly retests the bot, not the change).

    python3 scripts/harness/tiers.py need BUILD_DIR      # prints 'quick' or 'full' and why
    python3 scripts/harness/tiers.py covered BUILD_DIR   # exit 0 if a passing round covers it

Tiers (regress.py --tier):
  quick  every game case (screen, pick, cdrace, friendly, talk), one stuck case of each
         goal kind (rips/harness/regress/quick.json, regress.py --pick-quick), one trial
         per macro, and the power-on party case. About 10 minutes.
  full   everything: the four cold boots (chapter 1 from power-on, about 40 minutes, the
         only cases that run a change to MAIN), all stuck cases, 10 trials per macro.

A disc needs only the quick tier when its code matches the last disc that passed a full
round everywhere except MCARD.BIN (the NPC talk code, which the talk cases run) and text.
Code is the executable and the code overlays; the executable's file tables
(0x80051760-0x80052700) are left out, since they move whenever a text file changes size.
Anything else (MAIN, BATTLE, MAZE, CMAIN, CMENU, JOUKA, HAZURE) needs a full round, and
so does every release (docs/agent-workflow.md).
"""
import glob, hashlib, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
REG = os.path.join(ROOT, 'rips/harness/regress')
ROUNDS = os.path.join(REG, 'rounds.jsonl')
DISCS = os.path.join(ROOT, 'rips/harness/disc')
CODE = ['SLPS_026.91', 'BATTLE.BIN', 'CMAIN.BIN', 'CMENU.BIN', 'HAZURE.BIN', 'JOUKA.BIN',
        'MAZE.BIN', 'MCARD.BIN']
QUICK_OK = {'MCARD.BIN'}
TABLES = (0x80051760 - 0x80010000 + 0x800, 0x80052700 - 0x80010000 + 0x800)


def code_md5s(tree):
    """md5 of each code file under a disc's file tree (its dimguil/ folder)."""
    out = {}
    for f in CODE:
        try:
            b = bytearray(open(os.path.join(tree, f), 'rb').read())
        except OSError:
            out[f] = None
            continue
        if f == 'SLPS_026.91':
            lo, hi = TABLES
            b[lo:hi] = bytes(hi - lo)
        out[f] = hashlib.md5(b).hexdigest()
    return out


def rounds():
    out = []
    try:
        for line in open(ROUNDS):
            try:
                out.append(json.loads(line))
            except ValueError:
                pass
    except OSError:
        pass
    return out


def passed(r):
    return (r.get('valid') and not r.get('aborted') and not r.get('partial')
            and r.get('cases') and r.get('passed') == r.get('cases'))


def tier_of(r):
    return r.get('tier', 'full')        # rounds before tiers were all full rounds


def tree_for_md5(md5):
    """The archived (or installed) disc folder whose BUILD.txt names this bin md5."""
    for b in [os.path.join(DISCS, 'BUILD.txt')] + glob.glob(os.path.join(DISCS, '*', 'BUILD.txt')):
        try:
            if 'md5 %s' % md5 in open(b).read():
                return os.path.join(os.path.dirname(b), 'dimguil')
        except OSError:
            pass
    return None


def last_full():
    """(round, its code md5s) for the latest passing full round, or (None, None)."""
    for r in reversed(rounds()):
        if passed(r) and tier_of(r) == 'full':
            m = r.get('code_md5s')
            if not m:
                t = tree_for_md5(r.get('disc_md5'))
                m = code_md5s(t) if t else None
            if m:
                return r, m
    return None, None


def need(build_dir):
    """('quick' or 'full', reason) for the disc in BUILD_DIR (a build's rips/iso)."""
    r, base = last_full()
    if not r:
        return 'full', 'no passing full round to compare with'
    mine = code_md5s(os.path.join(build_dir, 'dimguil'))
    diff = sorted(f for f in CODE if mine.get(f) != base.get(f))
    other = [f for f in diff if f not in QUICK_OK]
    since = 'the full round of %s (md5 %s)' % (r['date'], r.get('disc_md5'))
    if other:
        return 'full', '%s differ from %s' % (', '.join(other), since)
    return 'quick', ('only %s differs from %s' % (', '.join(diff), since) if diff
                     else 'code matches %s' % since)


def covered(build_dir):
    """A passing round on this bin's md5 of the tier it needs (a full round always does)."""
    md5 = hashlib.md5(open(os.path.join(build_dir, 'dimguil-en.bin'), 'rb').read()).hexdigest()
    want, why = need(build_dir)
    for r in reversed(rounds()):
        if r.get('disc_md5') == md5 and passed(r) and (want == 'quick' or tier_of(r) == 'full'):
            return True, '%s round %s: %d of %d on %s (needs %s: %s)' % (
                tier_of(r), r['date'], r['passed'], r['cases'], md5, want, why)
    return False, 'no passing %s round on md5 %s (%s)' % (want if want == 'full' else 'quick or full', md5, why)


if __name__ == '__main__':
    cmd, build = sys.argv[1], sys.argv[2]
    if cmd == 'need':
        t, why = need(build)
        print(t, '-', why)
    elif cmd == 'covered':
        ok, why = covered(build)
        print(why)
        sys.exit(0 if ok else 1)
    else:
        sys.exit('usage: tiers.py need|covered BUILD_DIR')
