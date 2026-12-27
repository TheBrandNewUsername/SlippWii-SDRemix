# SlippWii: "Warm Screen": less green and blue in every finished frame, for late nights.
#
# HSD_VICopyEFB2XFBPtr (0x80375F74, NTSC 1.02) copies the finished picture to the buffer the TV shows,
# in every scene, and nothing draws after it: so first, a rectangle over all of it whose colour the
# picture is multiplied by. Pictures only: nothing the match computes is read or changed.
#
# The steps are HSD_EraseRect's (0x80374AA0), the game's own full-screen rectangle, with another blend
# mode, and with a projection, viewport and scissor of its own (each camera sets them anew). As it does,
# the state caches are emptied at the end, so the game sets again what it needs.
#
#   The rectangle is at the near plane, where a stage's fog has not begun: the fog stays as it is set.
#   The projection is HSD_identityMtx: of an orthographic one, GX reads the six numbers that a 3x4
#   identity has at the same places.
#
# Gecko C2 at 0x80375F74 (mflr r0), the function's entry: r3-r5 are its arguments, r6-r12, r0 and f0-f13
# are free. It can run in the retrace interrupt, as the function can.
#
# The colour is the second word of the code (the first of the C2's body is a branch over it): the kernel
# puts it there (Patch.c, SlippWiiOptionalCodes; NIN_WARM_* in CommonConfig.h).

	.set	GX, 0x80330000
	.set	IDENTITY, 0xFE			# in place of a first argument: HSD_identityMtx

# a call: where, up to seven arguments below 256, and 1 if another follows
	.macro	gx where, a=0, b=0, c=0, d=0, e=0, f=0, g=0, more=1
	.hword	(\where - GX) >> 2
	.byte	\a, \b, \c, \d, \e, \f, \g, \more
	.endm

	b	begin
colour:	.long	0xFFFFFFFF			# RGBA
begin:
	stwu	r1, -0x50(r1)
	mflr	r0
	stw	r0, 0x54(r1)
	stmw	r28, 0x40(r1)
	stw	r3, 0x10(r1)
	stw	r4, 0x14(r1)
	stw	r5, 0x18(r1)
	bl	1f
data:	.float	0, 640, 480, 1, -0.9990234375	# (the last: z, just behind the near plane)
calls:	gx	0x8033CB78, 0			# GXSetNumTexGens
	gx	0x80340790, 1			# GXSetNumTevStages
	gx	0x803405F0, 0, 0xFF, 0xFF, 4	# GXSetTevOrder(TEVSTAGE0, no texture, COLOR0A0)
	gx	0x8033FDC4, 0, 4		# GXSetTevOp(TEVSTAGE0, PASSCLR)
	gx	0x8033D350, 0			# GXSetCullMode(NONE)
	gx	0x8034051C, 7, 0, 1, 7, 0	# GXSetAlphaCompare(ALWAYS, 0, OR, ALWAYS, 0)
	gx	0x80340E38, 1			# GXSetZCompLoc
	gx	0x80340DC0, 0, 7, 0		# GXSetZMode(off, ALWAYS, no update)
	gx	0x80340C3C, 1, 0, 2, 3		# GXSetBlendMode(BLEND, ZERO, SRCCLR): picture x colour
	gx	0x80340D40, 1			# GXSetColorUpdate
	gx	0x80340D80, 0			# GXSetAlphaUpdate
	gx	0x8033E55C, 1			# GXSetNumChans
	gx	0x8033E5A8, 4, 0, 0, 1, 0, 0, 2	# GXSetChanCtrl(COLOR0A0, unlit, the vertex's colour)
	gx	0x8033C3C8			# GXClearVtxDesc
	gx	0x8033C414, 0, 9, 1, 4, 0	# GXSetVtxAttrFmt(VTXFMT0, POS, XYZ, F32, 0)
	gx	0x8033C414, 0, 11, 1, 5, 0	# GXSetVtxAttrFmt(VTXFMT0, CLR0, RGBA, RGBA8, 0)
	gx	0x8033BF00, 9, 1		# GXSetVtxDesc(POS, DIRECT)
	gx	0x8033BF00, 11, 1		# GXSetVtxDesc(CLR0, DIRECT)
	gx	0x80341494, IDENTITY, 0		# GXLoadPosMtxImm(.., PNMTX0)
	gx	0x80341510, 0			# GXSetCurrentMtx(PNMTX0)
	gx	0x803412BC, IDENTITY, 1		# GXSetProjection(.., ORTHOGRAPHIC)
	gx	0x803416EC			# GXSetViewport(0, 0, 640, 480, 0, 1)
	gx	0x8033D0DC, 0x80, 0, 4, more=0	# GXBegin(QUADS, VTXFMT0, 4)
	.balign	4
1:
	mflr	r31				# data
	addi	r29, r31, calls - data
	lis	r30, GX@h
	li	r3, 0
	li	r4, 0
	li	r5, 640
	li	r6, 480
	addis	r12, r30, 1
	addi	r12, r12, 0x175C		# GXSetScissor (0x8034175C)
	mtctr	r12
	bctrl
2:
	lhz	r12, 0(r29)
	slwi	r12, r12, 2
	add	r12, r12, r30
	mtctr	r12
	lbz	r3, 2(r29)
	lbz	r4, 3(r29)
	lbz	r5, 4(r29)
	lbz	r6, 5(r29)
	lbz	r7, 6(r29)
	lbz	r8, 7(r29)
	lbz	r9, 8(r29)
	cmpwi	r3, IDENTITY
	bne	3f
	lis	r3, 0x8040
	addi	r3, r3, 0x6DF0			# HSD_identityMtx
3:	lfs	f1, 0(r31)			# (GXSetViewport's; the others have no numbers)
	lfs	f2, 0(r31)
	lfs	f3, 4(r31)
	lfs	f4, 8(r31)
	lfs	f5, 0(r31)
	lfs	f6, 12(r31)
	bctrl
	lbz	r28, 9(r29)
	addi	r29, r29, 10
	cmpwi	r28, 0
	bne	2b

	lis	r4, 0xCC01			# the graphics FIFO: 0xCC008000
	lis	r5, 0x3F80			# 1.0
	lis	r6, 0xBF80			# -1.0
	lwz	r7, 16(r31)
	lwz	r8, colour - data(r31)
	.macro	corner x, y
	stw	\x, -0x8000(r4)
	stw	\y, -0x8000(r4)
	stw	r7, -0x8000(r4)
	stw	r8, -0x8000(r4)
	.endm
	corner	r6, r5
	corner	r5, r5
	corner	r5, r6
	corner	r6, r6

	li	r3, -1				# HSD_STATE_ALL
	addis	r12, r30, 3
	addi	r12, r12, 0x1FC4		# HSD_StateInvalidate (0x80361FC4)
	mtctr	r12
	bctrl

	lwz	r0, 0x54(r1)
	lwz	r3, 0x10(r1)
	lwz	r4, 0x14(r1)
	lwz	r5, 0x18(r1)
	lmw	r28, 0x40(r1)
	addi	r1, r1, 0x50
	mtlr	r0
	mflr	r0				# the replaced instruction
