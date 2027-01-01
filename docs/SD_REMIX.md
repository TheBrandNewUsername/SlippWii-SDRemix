# SD Remix

[SD Remix](https://sdremix.games) is a mod of Melee that balances its characters and adds stages.
SlippWii plays its **Slippi Rollback** build online, against a friend who runs the same build on
Slippi Dolphin. It is the one mod of the game itself that SlippWii takes. (Animelee, which only changes how Melee looks, plays as Melee: see the [README](../README.md).)

SD Remix was played on one Wii against Slippi Dolphin, in builds made from SlippWii 1.8.4, 1.8.6 and 1.9.1 (see *What was tested*); in the ones from 1.10's betas, this one too, not yet. Test build 18 was played online with Animelee (2027-01-01).

## For players

- Both players need the same disc image: SD Remix's "Slippi Rollback" build, made from NTSC 1.02
  Melee with SD Remix's own patch. (Its "Full" build is for offline play and has another game ID:
  SlippWii starts it without online play, as any other game.)
- Put it where your games are and pick it in SlippWii's list. The first start takes longer: the menu
  files are made from this disc, into `slippwii/files-sdremix/`. Melee's own stay in
  `slippwii/files/`, and Melee plays as before.
- **Direct only.** The Online Play menu shows *Direct* and *Exit*. In the other modes Slippi would pair
  you with somebody who has Melee, and the two games part at once; SD Remix has the same rule on a PC.
- One against one, as SD Remix says of its Slippi build.

## What is different for this disc

The loader knows the disc by its title (`SD Remix`, with Melee's `GALE01` revision 2) and tells the
kernel (`NIN_CFG_SW_SDREMIX`). With any other disc none of this runs.

1. **The menu files** (`loader/source/slippwii.c`). SD Remix has its own pictures and text in
   `MnExtAll.usd`, `MnMaAll.usd`, `MnSlMap.usd` and `SdMenu.usd`, at their old sizes. Slippi's patches
   fit them, and Slippi Dolphin applies them and checks nothing. SlippWii compared the result with
   Melee's and refused it. For this disc, it is taken. `SlippiCSS_gui.dat` gets one of SD Remix's
   pictures through its links, which Slippi's own rules allow for (`link.rs`, `LinkStatus::Modified`).
2. **The Online Play menu** (`kernel/Patch.c`, `PatchRemixMenu`). SD Remix's program carries its own copy
   of that menu's code, Slippi 2.2.0's of 2020, with Unranked made to do nothing. The options have
   other numbers since: in today's menu *Party* would be the old "Log-out" (on SlippWii: back to the
   Homebrew Channel, unasked), *Teams* the old "Log-in", and *Exit* could not be reached. It also
   writes a pointer to `0x8131A5A4`, where Slippi 2.2.0's codes were in Dolphin. On a console that is
   somebody else's memory. The branch to it, one instruction at `0x801B1044`, is put back to Melee's.
3. **Direct only**: the menu's options (`tools/ppc/online_menu.s`, `SO_MENU_SHOWN`), and a search in
   another mode, Ranked too, is refused (`so_client_find_match`). The player's rank is not looked up.
   The loader does not put this image through the check that Ranked wants of Melee's (`disc_check_first`:
   Slippi's lists do not know it), and keeps nothing of it in `disc-check.txt`, which holds one image's.
4. **The stage select** (`kernel/slippi_online/so_files.c`, `so_gct_fix_remix_stages`). SD Remix has two
   pages: Alpha is `MnSlMap.usd`, which Slippi patches; Omega, the one it starts with, is `MnSlMop.usd`,
   which Slippi does not know and serves as it is on the disc. Slippi's code for this screen animates two
   pictures that its patch adds, and reads the second through the first without looking. On the Omega
   page there is neither. Slippi Dolphin reads something at address 8 and goes on; a Wii stops. Four
   instructions of `netplay.gct`, in memory, now skip the two when they are not there.

   Putting Slippi's `MnSlMap` patch on `MnSlMop.usd` is not the way. It fits, and looks right at a
   glance, but Slippi's patches copy bytes from anywhere in the file, pictures included, and on this page
   eight of the pointers it makes are bytes of other pictures.

5. **Its moves' speeds** (`kernel/Patch.c`, `PatchRemixSpeeds`; since SlippWii 1.10). SD Remix plays many moves faster or slower than
   Melee: at each step of an action its program (`0x8000399C`, from `0x80073338`) looks the character, the frame and the action up
   in a table of 145 entries. It takes the player and the action from `0x60` bytes after the fighter's object, because the game's
   heap puts the fighter's data right behind it. SlippWii 1.10's rollback engine keeps the game's small objects together in an
   online match (`tools/rollback/group_objects.s`), so there it is other data, and the Wii's moves would have other speeds than the
   opponent's: a desync in the first seconds of every game. Three instructions now read the same three numbers through the
   data's own address, which that code has in `r30`. Slippi's own L-cancel flash had the same fault (`tools/ppc/lcancel_color.s`).

Nothing the two games compute is changed: 1 and 3 are menus and pictures, 2 is one instruction of the
main menu's set-up, 4 is what is drawn while a stage is picked, and 5 reads what the opponent's game reads.

## Stage Expansion

A Gecko code by UnclePunch that some players have in Slippi Dolphin. It changes the game: at a match's
start it writes about a thousand numbers into the stage's file in memory, and it takes out some of the
stages' own code (moving parts, hazards). It is for Princess Peach's Castle, Onett, Mute City, Rainbow Cruise,
Jungle Japes, Great Bay, Yoshi's Island, Green Greens, Fourside, Mushroom Kingdom I and II, and Flat Zone. With
one player's game changed and the other's not, those stages desync from the first frames, two PCs as well as a
PC and a Wii.

*Slippi Settings > Stage Expansion* (`NIN_SWF_STAGE_EXP`) adds it, for SD Remix only. Both players need the
same: on, or off. The code is `kernel/gecko/g_stage_expansion.bin`, 8760 bytes: what is in Dolphin's list, byte for
byte, and behind it a fix for Rainbow Cruise (below). The kernel's own data has no room for it, so the loader writes it to
`/slippwii/codes-sdremix.gct` (`write_codes`; no online play if it can't) and the kernel puts it behind
Slippi's codes (`so_files_init`).

**Rainbow Cruise.** The code takes out the function that sets up the stage's movement (`803E4E70`, was `801FF924`), but the game
goes on asking for what that function set (`801FFADC`): whether to move the stage at all, and two joints to work out where to.
The game does not clear that memory, so the answers are whatever was left there. With zeros, a Wii stops at address
00000000 (seen, 2026-12-25). Where the first answer comes out as "do not move", the stage stays as the file has it, which is where the code's
author placed everything. The fix makes that the only answer: `801FFADC` returns at once, and `80201918`, which tells the game how
far the stage moved, gives 0, 0, 0 (six lines, 48 bytes). The opponent needs the same version for this stage, or luck; the
others are as in the code without it.

- **Room.** Slippi's codes and this one are more than 64 KB, so the kernel's buffer is 88 KB now (72 until SlippWii 1.10, whose own online codes are in it too; SlippWii's own is 80). The rollback engine
  looks for the codes' end over the same length (`codeset_bounds`, `tools/rollback/rollback.c`): the two change together. The game's
  memory starts after them. The rollback engine needs the audio heap to end below `0x8071B000`
  (`add_audio_excludes`): with a full buffer it ends at `0x806F2D20`.
- **Other codes.** None of its 24 places is one that Slippi's codes or SlippWii's change. One is a branch of SD
  Remix's (`0x801FCFE8`, Mushroom Kingdom II): that makes a call only sometimes, this code never.
- **SD Remix's Omega stages** (`GoXx.dat`) go by the same stage numbers, so it writes into them too. They have
  the layout of Melee's files, and most of its numbers in them already (Fourside: 183 of 235). Where it
  writes over a pointer, it writes null or another place in the file, never a number.
- **Replays.** Slippi gives the size of a replay's code list in 16 bits, which is too few with this one. A replay
  of such a game may not play back right, also one recorded on a PC.

## Why the rest needs nothing

Checked against the program of SD Remix's build (its repository, tag `slippi-2.2.0`), its code compared
word by word with Melee 1.02's (from the decompilation's assembly, which has 99.8% of it; the data
sections were not compared):

- **SlippWii's codes in the game.** 2661 words of the program differ from Melee's, in 165 places. None is
  a word that one of the 26 codes of `g_online_boot.bin` replaces, nor one of the settings' codes
  (`g_opt_*.bin`, widescreen).
- **The codes' region** (Melee's tournament mode, `0x801910E0`-`0x8019AF4C`, which is wiped at the start).
  SD Remix keeps nothing there. Its code is in the exception handlers' unused parts
  (`0x800032C8`-`0x80005194`), the unused screenshot code, and the debug menu.
- **Slippi's own codes** replace 26 of SD Remix's changed words, the same on a PC.
- **Savestates.** The engine saves what Slippi Dolphin saves, less the I/O drivers' data. What
  SD Remix's code writes at fixed addresses is either in both or in neither: nothing of it is in the parts
  only SlippWii leaves out.

## HUD Transparency and Smaller "Ready, GO!"

Two more of UnclePunch's codes, each a setting on the same page, for SD Remix only. They change what this console
draws and nothing the match computes, so the opponent does not need them. They go the same way as Stage Expansion:
the codes that are on are one after the other in `/slippwii/codes-sdremix.gct`.

- **HUD Transparency** (v1.1, hook `802F6690`; `NIN_SWF_HUD_FADE`, `g_hud_transparency.bin`) reads the camera
  of the damage display every frame. SD Remix's program takes that camera away in one place (`802F3A64`, called at the end of a
  single-player match, `8016D6E4`) while the code still runs. Dolphin reads address `00000040` and goes on; a
  Wii stops. Twelve words were added: with no camera (`804A0FD8`), or something else in its place, the code does nothing
  in that frame.
- **Smaller "Ready, GO!"** (hook `802F71E0`; `NIN_SWF_SMALL_GO`, `g_small_ready_go.bin`) is as in Dolphin's list.

With all three and every other option on, the codeset is 83816 bytes of the 90112 there is room for. No address is
changed by two codes where one is one of these. Slippi has hooks beside the first one (`802F666C`, `802F6694`), and so has
SlippWii (`802F6698`), not on it.

## What was tested

`python tools/test_sd_remix.py --remix SD-Remix --zip SlippWii-vX.Y.Z.zip`: the loader's real code, on
a PC, with SD Remix's own menu files and stand-ins for those it does not change: a disc image, an
extracted game, a game on USB, a second start, another build of the mod, a damaged file, a disc that
does not fit, and the same files under Melee's title (refused, as before). The results are compared with
`tools/vcdiff.py` and `tools/hsd_links.py`. Once (2026-12-22), all 12 files the loader made were also
compared with what Slippi's own code makes of the same disc (Slippi Dolphin's open-vcdiff, and
slippi-rust-extensions' `slippi-hsd`): the same bytes, SlippWii's own menu labels aside.

`PatchRemixMenu` was run on SD Remix's program: it changes that one instruction, and nothing in Melee's.

**On a Wii** (2026-12-23, `1.8.5-sdremix.1`, Direct against Slippi Dolphin, ping 41-42 ms): three games of
11414, 9409 and 1830 frames at 59.94 fps. 19266 frames' checksums compared with the other side's, none
differed. After each game it stopped at the stage select: number 4 above.

That was then run on a PC with memory that stops at a wrong address, as a Wii's does: Slippi's code for the
screen, with the models of SD Remix's two pages. It stopped at the same instruction with the same address,
and with the change it runs on both pages, the pointer on Pokemon Stadium or not. In the same way:
SD Remix's own code for a stage picked online (`8016E750`, `80186EC8`), for each of the numbers it can send
(`0x32`-`0x50` Alpha, `0x62`-`0x80` Omega).

**Stage Expansion, on a PC:** the kernel's built code made the codeset from a release's files. That was put into
SD Remix's program as Slippi's boot code does it, and its hook at `8016E800` run for every stage number, with
memory that stops at a wrong address: on the eight Omega files it is for, and on blank ones. It wrote what its
list says and nothing else. The rest of it (nops, and two short pieces that call Melee's own functions) was read, not run.

**The other two, on a PC,** in SD Remix's program in the same way: HUD Transparency for 60 frames with a fighter in
front of player 1's numbers (they fade, player 2's do not, the same values as the code from Dolphin's list), without fighters, without a HUD, and with
its camera gone in three ways (the original stops there, this one goes on). Smaller "Ready, GO!": two models'
sizes change, nothing else. The objects it met were made for the test, not a real match's.

**The Rainbow Cruise fix, on a PC:** the game's own set-up of the stage (`801FF168`) and 900 frames of what it does each frame, with memory that stops
at a wrong address and stand-ins for the stage's file, the collision and the animations. The code without the fix stops at the instruction and address of
the Wii's crash when the left-over memory is zeros; with five other kinds of left-over memory it runs, and never moves the stage. With the fix, all
six give the same joints to the byte as those runs. The stage's real file was not there. The first fix (`1.8.5-sdremix.5`)
moved the stage to where the blast zones' numbers seemed to want it: far too high, seen in Dolphin (2026-12-26).

**On a Wii, later builds** (2026-12-23 to 26, still from 1.8.4, all Direct against Slippi Dolphin). Games on SD Remix's
stages of both pages, frames' checksums compared with the other side's:

| Build | Games | Frames compared | Differed |
|---|---|---|---|
| `.2` | 22 | 192170 | none |
| `.4` | 18 | 178346 | none |
| `.6` | 20 | 169592 | none |

In `.2`, three more games differed from frame 28: the opponent had Stage Expansion on and the Wii did not. In `.4` and `.6`
both had it, with the other two codes. One game in `.4` crashed as Rainbow Cruise loaded: see above. In `.6`, with the fix on both sides:
Rainbow Cruise three times (44081 frames), and Mushroom Kingdom II, Jungle Japes, Fourside, Green Greens, Onett and Mute City's
Omega version in full.

**On SlippWii 1.8.6:** the PC tests, with its new boot code (`0x801A4DA0`), too, and played on a
Wii (2026-12-27, `1.8.6+sdremix.12`): the player's word that it works, without a log, so without numbers.
Not measured against `main`: slow frames, rollbacks and the input delay (docs/TESTING.md).

**On SlippWii 1.9.0:** the PC tests again. Its two new places in the game (`0x803455DC`, and `0x803A5B24` in Slippi's codes, for
Ranked's stage strikes) are not among SD Remix's changes or these codes'. With every option on, the codeset is 70928 bytes. Not
yet played on a Wii.

**On SlippWii 1.9.1:** the PC tests again. Its new place in the game (`0x80016C44`, in Slippi's codes, for Ranked's rank icons) is
not among SD Remix's changes or these codes' either. With every option on, the codeset was 71080 bytes. Played on a Wii
(2026-12-30, `1.9.1+sdremix.16`, a disc with other pictures and the same program): 6 games, 72920 frames' checksums compared, none differed.

**On SlippWii 1.10.0-beta.3:** the PC tests again. The beta's new places in the game (11), and the 139 addresses its code names, are not
among SD Remix's changes, nor these codes'. All of SD Remix's changed words were gone through for the fault of number 5 above, and these
codes: it is in that one place. SD Remix's speed code was run 6000 times with characters, frames and actions from its table and others:
with the fighter's data behind its object, the changed code does what it did, 6000 of 6000; with the data elsewhere, too, where the
unchanged code was wrong each time a move had a speed of its own (2324). The delay on the stage select screens uses the D-pad, SD Remix's
pages L and R. Not yet played on a Wii.

**On SlippWii 1.10.0-beta.4:** the PC tests again. Its codes are 2.4 KB more, and SD Remix's with this fork's no longer fitted in 80 KB: the
online codes come last, so they would have been left out, the rollback engine's hooks with them. What the beta replaces in the game, its animation tracks' reader, sine
and cosine (`tools/fast_anim`, `tools/fast_trig`) and the sound driver's order, SD Remix does not change. The author's own two comparisons were run
on SD Remix's program: 400000 random tracks and the 5272 different ones in SD Remix's own files, 27 million values, and 80 million sines and
cosines: all the same to the bit. Not yet played on a Wii.
