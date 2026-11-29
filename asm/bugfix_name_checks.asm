; Reopened content: Bergamot's and Cresson's name checks (NPC_MES4 12, 14, 21).
;
; Bergamot greets a party with members named after Princess Margda and Prince Alavik of
; Llylgamyn (Wizardry II: The Knight of Diamonds) as the royal pair, missing and found
; again (4:12). Cresson tells a member named after the god DIMGUIL to change their name
; (4:14), and the same branch holds 4:21. Neither could ever play: each compare loop loads
; the name list's byte signed (lb), so the 0xff terminator loads as -1 against 255 and
; never matches (the fault in docs/re/bugs.md 2.9), and Bergamot's names were in kana,
; which a name typed on the patch's Latin grid can't match. Chris approved restoring both,
; with Sir-Tech's spellings and any capitalization (2026-11-28). docs/re/bugs.md 2.11.
;
; Each loop is: lbu a0, name byte / lb v0, list byte / nop / bne a0, v0, exit. The lb
; becomes a jal to name_fold, with the list load (now lbu) in its delay slot. name_fold
; turns a lowercase letter in a0 (a-z, 0x25-0x3e) into its capital (A-Z, 0x0b-0x24); the
; lists hold capitals, so Margda, MARGDA and margda all match. The terminator (0xff), the
; 0x40 after it and the zeros after that aren't letters and pass unchanged. Both pickers
; save ra in their prologue and reload it in their single epilogue (Bergamot 0x800d8608 /
; 0x800d8c78, Cresson 0x800d8cc8 / 0x800d9014), so the jal is safe; name_fold uses only at.
;
; Lists (copied to the stack at each call): a name as typed on the Latin grid is one code
; per letter (A = 0x0b), then 0xff and 0x40, then zeros (asm/naughty_names.asm).
;   0x800a84a4  MARGDA   was マルグダ, 8 bytes compared (unchanged)
;   0x800a84ae  ALAVIK   was アラビク, 7 bytes compared, now 8
;   0x800a84b8  DIMGUIL  already Latin, 10 bytes compared (unchanged)
;
; Space: name_fold is 7 words in the never-run end of Cresson's chat array, after
; bugfix_cresson_greeting.asm (bugs.md 2.3).
.psx
.open "dirty/dimguil/MCARD.BIN", 0x800a1000

; --- the lists ---
.org 0x800a84a4
    .byte 0x17, 0x0b, 0x1c, 0x11, 0x0e, 0x0b, 0xff, 0x40, 0x00, 0x00   ; MARGDA
.org 0x800a84ae
    .byte 0x0b, 0x16, 0x0b, 0x20, 0x13, 0x15, 0xff, 0x40, 0x00, 0x00   ; ALAVIK

; --- Bergamot, first name (greet_bergamot_line 0x800d85e8) ---
.org 0x800d8858
    jal     name_fold           ; was: lb v0, 0x10(v1)
    lbu     v0, 0x10(v1)        ; was: nop

; --- Bergamot, second name: one byte longer ---
.org 0x800d88d8
    jal     name_fold           ; was: lb v0, 0x1a(v1)
    lbu     v0, 0x1a(v1)        ; was: nop
.org 0x800d88f4
    slti    v0, v0, 8           ; was: slti v0, v0, 7
.org 0x800d8908
    addiu   v1, zero, 8         ; was: addiu v1, zero, 7

; --- Cresson, DIMGUIL (greet_cresson_line 0x800d8c98) ---
.org 0x800d8d64
    jal     name_fold           ; was: lb v0, 0x10(v1)
    lbu     v0, 0x10(v1)        ; was: nop

; --- Cresson's DIMGUIL branch: the mixed-party arm ---
; The branch's 1-in-5 pick (from 0x800d8e64) has 2.4's boys/girls choice without its
; mixed-party case: s0 clear 4:18, s1 clear 4:19, and with both set (a mixed party, since
; bugfix_cresson_greeting.asm) it jumped to the end without storing talk_str_a, so a
; stale line played (Cleo's 4:0 in the test). It now goes to the main chain's s1 test,
; which, s1 being set, goes on to t6's test and 4:20 "my good fellows", with v1 set up as
; that path needs. Chris approved, 2026-11-28.
.org 0x800d8ef8
    bnez    v0, 0x800d8fa4      ; was: bnez v0, 0x800d9014 (delay slot lui v0 unchanged)

.org 0x800a82a8
.area 0x800a82c4 - .
name_fold:                      ; a0 = a name byte; a lowercase letter becomes its capital
    addiu   at, a0, -0x25
    sltiu   at, at, 0x1a        ; 1 if a0 is 0x25-0x3e
    beqz    at, @@done
    addiu   at, a0, -0x1a       ; (delay slot) the capital
    move    a0, at
@@done:
    jr      ra
    nop
.endarea

.close
