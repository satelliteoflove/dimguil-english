# The "when it plays" check (2026-11-28)

The review tool's per-line notes ("context") were mostly written from what a line says.
Two turned out wrong (3:55, 3:154), so every line not yet reviewed (377) was checked
against the decompiled code by three agents, one per talk file group. Each file lists,
per line, the old note, a verdict (right, wrong, incomplete, unverified), what actually
plays it, and the evidence. Wrong, incomplete and unverified notes were replaced in the
pending scenes (rips/review/scenes, untracked; the old scenes are kept in
rips/review/work/scenes-before-whenplays). Bugs found on the way: bugs.md 2.11.

The review tool prefers these: `server.py`'s `checked_notes()` puts the code's answer in
place of a scene's note when it serves the scene, and `mkvoice.py` and `mkread.py` use it
when they build scenes, so rebuilding from the NPC map can't bring the old notes back.

Second pass (2026-11-28): the 736 lines already reviewed, five agents, in
whenplays-r-1a/1b/2a/2b/345.json: 452 right, 225 incomplete, 59 wrong. Each corrected
note was then read against the committed English; only 1:297 (Fritillaria's "I can't
make sense of any of it", which answers "anybody find anything new?") reads wrong for
its real situation. Bugs found: bugs.md 2.12. Two first-pass entries were corrected
from it (1:55 never plays; 1:15 has a second case).
