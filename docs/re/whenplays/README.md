# The "when it plays" check (2026-11-28)

The review tool's per-line notes ("context") were mostly written from what a line says.
Two turned out wrong (3:55, 3:154), so every line not yet reviewed (377) was checked
against the decompiled code by three agents, one per talk file group. Each file lists,
per line, the old note, a verdict (right, wrong, incomplete, unverified), what actually
plays it, and the evidence. Wrong, incomplete and unverified notes were replaced in the
pending scenes (rips/review/scenes, untracked; the old scenes are kept in
rips/review/work/scenes-before-whenplays). Bugs found on the way: bugs.md 2.11.
