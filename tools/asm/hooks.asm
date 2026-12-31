; Engine hooks for SLPM_665.85, assembled by tools/insert.py onto a copy already grown by the new segment.
; Addresses and reasons: docs/re/font.md, docs/re/elf.md.
.ps2
.open "hooks.elf", 0x000FF000

; ---- memory: a second ELF segment at SEG..HEAP holds this code and the relocated strings; the heap starts after it
SEG  equ 0x00574000
HEAP equ 0x00594000

.org 0x001002FC
	lui   a0, 0x59
	lui   a1, 0x1A6
	addiu a0, a0, 0x4000        ; heap start = HEAP
	addiu a1, a1, -0x4000       ; heap size, still ending at 0x01FF0000
.org 0x0020F864
	lui   t7, 0x59
.org 0x0020F878
	addiu s1, t7, 0x4000
.org 0x0023C5F0
	lui   t7, 0x59
	addiu t5, t7, 0x4000
.org 0x0023C628
	lui   t7, 0x59
.org 0x0023C630
	addiu t4, t7, 0x4000
.org 0x00417BBC
	.word HEAP                  ; libkernel's own heap pointer

; ---- proportional ASCII: the normal font takes its ASCII glyphs from eng.dat (font 5)
.org 0x00200B68
	bnez  t7, 0x00200C7C
.org 0x00200C1C
	bnez  t7, 0x00200C7C
.org 0x0020166C
	j     squeeze_ctl
	slti  t7, t5, 0x20
.org 0x00201EF0
	j     str_width
	nop
.org 0x00201F7C
	nop                         ; chr_width: always proportional
.org 0x00168124
	addiu a1, zero, 0x7F        ; "@ n" icon: blank it with 10 px pads, a space is narrower now
.org 0x00461998
	.fill 16, 0x7F              ; printf pads numbers with the digit-wide blank, so columns still line up
.org 0x00461B78
	.fill 16, 0x7F

; ---- byte counts used as widths: centred banners and list rows, and the item message window
.org 0x00161884
	jal   str_cells
.org 0x001618D8
	jal   str_cells
.org 0x0016A42C
	jal   str_cells
.org 0x0017D7F8
	jal   str_pairs
.org 0x001789E0
	j     text_size             ; self-sizing windows: system messages, item help, articles
	nop

; ---- equipment comparison: changed numbers are drawn over the text by coloured copies that blank everything else
.org 0x001B2658
	j     pad_like
	nop
.org 0x00471B50
	.byte 0x7F                  ; one blank per replaced digit
.org 0x00471AF3
	.byte 0x7F                  ; "%2d ", "%3d ": the blank after the number counts as a digit there
.org 0x00471B1B
	.byte 0x7F

; ---- "Chapter 28: Title": the save slot draws the four parts at fixed places, the goals screen's ribbon as one line
.org 0x004719B8
	.float 123.0                ; the number, was 76
	.float 133.0                ; the colon after one digit, was 96
	.float 143.0                ; after two, was 116
.org 0x001AE420
	jal   slot_title            ; its middle, 0x004719C4, places the level too
.org 0x001AE394
	jal   slot_number           ; one digit
.org 0x001AE918
	jal   slot_number           ; two
.org 0x001A80A0
	jal   ribbon_width
.org 0x00449BD0                 ; the ribbon's digits, only read at 0x001A7F58: ASCII for the full-width ones
	.word digits, digits+2, digits+4, digits+6, digits+8, digits+10, digits+12, digits+14, digits+16, digits+18

; ---- article popup (dictionary, lore): it cut lines after 48 bytes; its line buffer now holds 80, in a bigger frame
.org 0x0018EA48
	addiu sp, sp, -0x120
.org 0x0018EA5C
	addiu s1, sp, 0xC0
.org 0x0018EA94
	addiu s6, zero, 80
.org 0x0018EBD0
	addiu sp, sp, 0x120
.org 0x0018EBE0
	slti  t7, t5, 80

; ---- yes/no and notice windows: each line is copied, unchecked, to 64 bytes under the saved registers; now 96
.org 0x00178A40
	addiu sp, sp, -0x110
.org 0x00178A98
	addiu s1, sp, 0xB0
.org 0x00178B48
	addiu sp, sp, 0x110

; ---- message window: 159-byte body and 21-byte speaker buffers become 272 and 180 bytes
MSG_SIZE equ 0x9F0
BODY     equ 0x8E0              ; was 0x7F0
SPEAKER  equ 0x7F0              ; was 0x88F
.org 0x001621FC
	addiu a0, zero, MSG_SIZE
.org 0x00162234
	addiu a2, zero, MSG_SIZE
.org 0x00162310
	lb    t7, BODY(t6)
.org 0x00162398
	addiu a0, a0, SPEAKER
.org 0x001623C8
	sb    zero, BODY(t7)
.org 0x00162408
	sb    zero, BODY(t7)
	sb    zero, BODY+1(t7)
.org 0x00162454
	sb    t6, BODY(t7)
.org 0x00162AE4
	addiu s1, a0, BODY
	addiu a1, a0, SPEAKER
.org 0x00162B08
	lb    t7, BODY(s0)
.org 0x00162FD0
	addiu a0, t7, SPEAKER
.org 0x00163118
	addiu a1, a1, SPEAKER
.org 0x00163130
	addiu t4, a0, BODY
.org 0x0016325C
	sb    zero, BODY(t7)
.org 0x0016326C
	sb    zero, SPEAKER(t6)

; ---- message log entries: speaker at 0x0C (36 bytes), body at 0x30 (was 0x21)
LOG_SIZE equ 0x150
LOG_BODY equ 0x30
.org 0x001630EC
	addiu a0, zero, LOG_SIZE
.org 0x00163108
	addiu a2, zero, LOG_SIZE
.org 0x00163134
	addiu t3, s0, LOG_BODY-1
.org 0x0016314C
	addiu t5, t7, LOG_BODY
.org 0x00162CE8
	lb    t7, LOG_BODY(s0)
.org 0x00162CF0
	addiu s1, s0, LOG_BODY

; ---- movies: English captions over the pictures
.org 0x00160E28
	jal   movie_frame

; ---- new code
.headersize SEG - 0x00390000
.org SEG

; int str_width(const char *s): pixels of the widest line, as draw_str and the "@ n" icon drawer advance
str_width:
	move  v0, zero
	move  t0, zero              ; of this line, in 1/32 px
	beqz  a0, @@done
	addiu t5, zero, 32          ; squeeze
@@next:
	lbu   t1, 0(a0)
	beqz  t1, @@done
	addiu a0, a0, 1
	addiu t2, zero, 0x0A
	beq   t1, t2, @@newline
	slti  t2, t1, 0x10
	bnez  t2, @@next
	slti  t2, t1, 0x20
	bnezl t2, @@next
	addiu t5, t1, 1             ; 0x10..0x1F: as squeeze_ctl
	slti  t2, t1, 0x80
	beqz  t2, @@wide
	addiu t2, zero, 0x40
	bne   t1, t2, @@ascii
	lbu   t3, 0(a0)
	addiu t2, zero, 0x20
	bne   t3, t2, @@ascii
	nop
	lbu   t3, 1(a0)
	beqz  t3, @@ascii
	nop
	addiu a0, a0, 2
	b     @@next
	addiu t0, t0, 30 * 32       ; icon
@@ascii:
	lw    t2, -0x28FC(gp)       ; eng_pro.dat
	addu  t2, t2, t1
	lbu   t2, -0x20(t2)
@@add:
	mult  t2, t5
	mflo  t2
	b     @@next
	addu  t0, t0, t2
@@wide:
	addiu t2, t1, -0xA0
	sltiu t2, t2, 0x40
	bnez  t2, @@add
	addiu t2, zero, 10          ; half-width kana
	lbu   t3, 0(a0)
	beqz  t3, @@add
	nop
	addiu a0, a0, 1
	b     @@add
	addiu t2, zero, 20          ; Shift-JIS pair
@@newline:
	slt   t2, v0, t0
	movn  v0, t0, t2
	addiu t5, zero, 32
	b     @@next
	move  t0, zero
@@done:
	slt   t2, v0, t0
	movn  v0, t0, t2
	addiu v0, v0, 31
	jr    ra
	sra   v0, v0, 5

; draw_str's step on a control byte (t5, t7 = below 0x20): 0x10..0x1F squeeze the text that follows to (c + 1) / 32 of
; its width, 0x1F ends that; fit.squeezed puts them around labels wider than their box. The rest draw a blank as before
squeeze_ctl:
	bnez  t7, @@control
	sltiu t6, t5, 0x10
	j     0x00201950
	nop
@@control:
	bnez  t6, @@blank
	lui   t7, 0x54
	addiu t5, t5, 1
	mtc1  t5, f0
	lui   t6, 0x3D00            ; 1/32
	mtc1  t6, f1
	cvt.s.w f0, f0
	lwc1  f2, 4(s3)             ; the style's scale
	mul.s f0, f0, f1
	lwc1  f1, -0x4110(t7)       ; the screen's
	mul.s f0, f0, f2
	lwc1  f2, 0x20(s2)          ; glyph scale
	mul.s f0, f0, f1
	mul.s f2, f2, f0
	div.s f2, f2, f23
	mov.s f23, f0               ; advance scale
	j     0x0020165C            ; next character
	swc1  f2, 0x20(s2)
@@blank:
	j     0x00201674
	nop

; int slot_title(const char *s): str_width less 24, which centres the title 12 px further right
slot_title:
	addiu sp, sp, -0x10
	sd    ra, 0(sp)
	jal   str_width
	nop
	ld    ra, 0(sp)
	addiu v0, v0, -24
	jr    ra
	addiu sp, sp, 0x10

; void slot_number(layer, position, scale, colour, int n): draw_number (0x00184428) for n < 100 in proportional digits
slot_number:
	addiu sp, sp, -0x20
	sd    ra, 0(sp)
	addiu t4, zero, 10
	divu  zero, t0, t4
	mflo  t5
	mfhi  t6
	addiu t7, sp, 0x10
	beqz  t5, @@ones
	addiu t6, t6, 0x30
	addiu t5, t5, 0x30
	sb    t5, 0(t7)
	addiu t7, t7, 1
@@ones:
	sb    t6, 0(t7)
	sb    zero, 1(t7)
	daddu t3, a2, zero          ; draw_text takes them the other way round; scale x, y is 64 bits, `move` keeps 32
	daddu a2, a3, zero
	daddu a3, t3, zero
	addiu t0, sp, 0x10
	jal   0x00167F28
	move  t1, zero
	ld    ra, 0(sp)
	jr    ra
	addiu sp, sp, 0x20
digits:
	.byte "0",0,"1",0,"2",0,"3",0,"4",0,"5",0,"6",0,"7",0,"8",0,"9",0

; int ribbon_width(char *s): str_width, after squeezing a line wider than the ribbon by a control byte put before it
; (the 48-byte buffer holds "Chapter 28: ", 31 bytes of title and this)
RIBBON equ 316                  ; px between the ornaments
ribbon_width:
	addiu sp, sp, -0x20
	sd    ra, 0(sp)
	jal   str_width
	sd    a0, 8(sp)
	slti  t1, v0, RIBBON + 1
	bnez  t1, @@done
	addiu t0, zero, RIBBON * 32
	divu  zero, t0, v0
	mflo  t0
	ld    t2, 8(sp)
	addiu t0, t0, -1
@@shift:                        ; nops: the EE can leave a short loop early
	lbu   t1, 0(t2)
	sb    t0, 0(t2)
	addiu t2, t2, 1
	move  t0, t1
	nop
	nop
	bnez  t1, @@shift
	nop
	sb    zero, 0(t2)
	jal   str_width
	ld    a0, 8(sp)
@@done:
	ld    ra, 0(sp)
	jr    ra
	addiu sp, sp, 0x20

; stand-ins for strlen where the code turns bytes into pixels at 10 a byte (half a kanji)
str_cells:                      ; width / 10, rounded
	b     cells_by_a1
	addiu a1, zero, 10
str_pairs:                      ; 2 * (width / 20, rounded up)
	addiu a1, zero, 20
cells_by_a1:
	addiu sp, sp, -0x10
	sd    ra, 0(sp)
	jal   str_width             ; leaves a1 alone
	nop
	ld    ra, 0(sp)
	addiu t0, zero, 20
	beq   a1, t0, @@up
	addiu t1, zero, 5
	addu  v0, v0, t1
	divu  zero, v0, a1
	mflo  v0
	jr    ra
	addiu sp, sp, 0x10
@@up:
	addiu v0, v0, 19
	divu  zero, v0, a1
	mflo  v0
	addu  v0, v0, v0
	jr    ra
	addiu sp, sp, 0x10

; void text_size(const char *s, int *cells, int *lines): the widest line in 10 px cells, rounded up
text_size:
	addiu sp, sp, -0x10
	sd    ra, 0(sp)
	move  t4, a0
	jal   str_width             ; leaves a1, a2 and t4 alone
	nop
	ld    ra, 0(sp)
	addiu v0, v0, 9
	addiu t1, zero, 10
	divu  zero, v0, t1
	mflo  v0
	sw    v0, 0(a1)
	addiu t0, zero, 1
	addiu t2, zero, 0x0A
@@next:
	lbu   t1, 0(t4)
	nop
	beqz  t1, @@done
	nop
	addiu t4, t4, 1
	bne   t1, t2, @@next
	nop
	b     @@next
	addiu t0, t0, 1
@@done:
	sw    t0, 0(a2)
	jr    ra
	addiu sp, sp, 0x10

; void pad_like(char *dst, const char *s): append blanks exactly as wide as s
pad_like:
	addiu sp, sp, -0x10
	sd    ra, 0(sp)
	sd    s0, 8(sp)
	move  s0, a0
	jal   str_width
	move  a0, a1
	addiu s0, s0, -1
@@end:                          ; nop delay slots: the EE can leave a loop this short early
	addiu s0, s0, 1
	lb    t0, 0(s0)
	bnez  t0, @@end
	nop
	addiu t1, zero, 0x7F        ; 10 px blank
@@tens:
	slti  t2, v0, 10
	bnez  t2, @@ones
	addiu t3, zero, 0x7E        ; 1 px blank
	sb    t1, 0(s0)
	addiu s0, s0, 1
	addiu v0, v0, -10
	b     @@tens
	nop
@@ones:
	blez  v0, @@stop
	nop
	sb    t3, 0(s0)
	addiu s0, s0, 1
	addiu v0, v0, -1
	b     @@ones
	nop
@@stop:
	sb    zero, 0(s0)
	ld    ra, 0(sp)
	ld    s0, 8(sp)
	jr    ra
	addiu sp, sp, 0x10

; draws one picture of a movie, then the captions of that picture (tools/movies.py): the arguments of draw_movie
; (layer a0, position a1, scale a2, colour a3, 0, 0, 0)
CAPTIONS   equ 0x0058C000       ; rows of 32: u16 movie, first, last, style; u32 colour, text; f32 x, y, z, 1
STAFF_ROLL equ 0x7302           ; 's' << 8 | 2
.align 16
caption_styles:                 ; the game's normal one (0x003AB030), and the same larger for the subtitles
	.byte 0, 1, 0, 1
	.float 1.0, 1.0
	.word 0
	.byte 0, 1, 0, 1
	.float 1.3, 1.3
	.word 0
movie_frame:
	addiu sp, sp, -0x30
	sd    ra, 0(sp)
	sd    s0, 8(sp)
	sd    s1, 0x10(sp)
	sd    s2, 0x18(sp)
	sd    s3, 0x20(sp)
	move  s0, a0
	lui   t4, 0x47
	lb    s1, -0x0C30(t4)       ; 0x46F3D0 movie letter
	lw    t5, -0x0C24(t4)       ; 0x46F3DC movie number
	sll   s1, s1, 8
	or    s1, s1, t5
	addiu t4, zero, STAFF_ROLL
	bne   s1, t4, @@draw
	nop
	lui   t4, 0x3F38            ; 0.71875: 460 x 322, a black band of 126 lines below for the English
	sw    t4, 0(a2)
	sw    t4, 4(a2)
	lui   t4, 0x42B4            ; 90.0
	sw    t4, 0(a1)
@@draw:
	jal   0x00222C88            ; draw_movie
	nop
	lui   t4, 0x3E
	lw    s2, 0x50F0(t4)        ; pictures shown so far
	lui   s3, hi(CAPTIONS)
	addiu s3, s3, lo(CAPTIONS)
@@row:
	lhu   t4, 0(s3)
	beqz  t4, @@done
	nop
	bne   t4, s1, @@next
	lhu   t5, 2(s3)
	lhu   t6, 4(s3)
	slt   t5, s2, t5
	bnez  t5, @@next
	slt   t6, t6, s2
	bnez  t6, @@next
	move  a0, s0
	addiu a1, s3, 0x10
	addiu a2, s3, 8
	lhu   t4, 6(s3)
	sll   t4, t4, 4
	lui   a3, hi(caption_styles)
	addiu a3, a3, lo(caption_styles)
	addu  a3, a3, t4
	lw    t0, -0x290C(gp)       ; what draw_fmt passes
	jal   0x00201A68            ; draw_styled(layer, position, colour, style, .., text)
	lw    t1, 0x0C(s3)
@@next:
	b     @@row
	addiu s3, s3, 0x20
@@done:
	ld    ra, 0(sp)
	ld    s0, 8(sp)
	ld    s1, 0x10(sp)
	ld    s2, 0x18(sp)
	ld    s3, 0x20(sp)
	jr    ra
	addiu sp, sp, 0x30

code_end:
.close
