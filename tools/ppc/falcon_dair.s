# Captain Falcon's down air: his body's hitbox (the third, the one that sends at 290 degrees) with the bat's sound.
# ftAction_8007121C (it makes a hitbox from a move's script), at 800714D0: r0 = the hit sound's kind, r30 = the hitbox, r31 = the fighter
	lwz	3, 4(31)
	cmplwi	3, 2			# Captain Falcon
	bne	1f
	lwz	3, 0x10(31)
	cmplwi	3, 0x45			# down air
	bne	1f
	addi	3, 31, 0xb84		# his third hitbox (0x914 + 2 * 0x138)
	cmplw	3, 30
	bne	1f
	li	0, 5			# 2, a kick, becomes 5, the bat
1:	stw	0, 0x3c(30)		# (Melee's own instruction)
	nop
