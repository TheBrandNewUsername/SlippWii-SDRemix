"""Draws SlippWii's own loader background and Homebrew Channel icon (plain
text, no Slippi or Nintendo logos: SlippWii is unofficial).

    python tools/make_branding.py

Writes Nintendont/loader/data/background.png (640x480, the loader's
background, built into boot.dol), background_night.png beside it (the same
on black, for Night Mode; `--night` makes only this one, from the first,
and needs no font) and release/apps/SlippWii/icon.png
(128x48, the Homebrew Channel icon). Needs Pillow and Windows' Bahnschrift
font.
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
FONT = 'C:/Windows/Fonts/bahnschrift.ttf'
GRAY = (221, 221, 221, 255)       # Slippi Nintendont's background gray
INK = (255, 255, 255, 255)
GREEN = (33, 186, 69, 255)        # Slippi-like green, for the "Wii"


def font(size, weight='Bold'):
    f = ImageFont.truetype(FONT, size)
    try:
        f.set_variation_by_name(weight)
    except (OSError, ValueError):
        pass
    return f


def background():
    im = Image.new('RGBA', (640, 480), GRAY)
    d = ImageDraw.Draw(im)
    big, small = font(30), font(15, 'SemiBold')
    # bottom right, where Slippi Nintendont has its logo
    right = 568
    w1 = d.textlength('SLIPP', font=big)
    w2 = d.textlength('WII', font=big)
    x = right - w1 - w2
    d.text((x, 376), 'SLIPP', font=big, fill=INK)
    d.text((x + w1, 376), 'WII', font=big, fill=GREEN)
    for i, line in enumerate(('unofficial', 'Slippi Online')):
        d.text((right - d.textlength(line, font=small), 414 + i * 17), line, font=small, fill=INK)
    out = ROOT / 'Nintendont/loader/data/background.png'
    im.save(out)
    return out


def background_night():
    """The same letters on black. They are dimmer there, as a long game name in the list can cross them:
    its text is white then, and has to stay readable."""
    day = Image.open(ROOT / 'Nintendont/loader/data/background.png').convert('RGBA')
    night = Image.new('RGBA', day.size, (0, 0, 0, 255))
    for y in range(day.height):
        for x in range(day.width):
            r, g, b, _ = day.getpixel((x, y))
            if r < GRAY[0]:     # green on gray: how much of it, from the red
                part, ink = (GRAY[0] - r) / (GRAY[0] - GREEN[0]), (20, 112, 42)
            else:               # white on gray
                part, ink = (r - GRAY[0]) / (INK[0] - GRAY[0]), (88, 88, 88)
            if part:
                night.putpixel((x, y), tuple(round(c * part) for c in ink) + (255,))
    out = ROOT / 'Nintendont/loader/data/background_night.png'
    night.save(out, optimize=True)
    return out


def icon():
    im = Image.new('RGBA', (128, 48), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, 127, 47), radius=8, fill=(16, 16, 16, 255))
    big = font(26)
    w1 = d.textlength('Slipp', font=big)
    w2 = d.textlength('Wii', font=big)
    x = (128 - w1 - w2) / 2
    d.text((x, 4), 'Slipp', font=big, fill=INK)
    d.text((x + w1, 4), 'Wii', font=big, fill=GREEN)
    small = font(10, 'SemiBold')
    line = 'unofficial Slippi Online'
    d.text(((128 - d.textlength(line, font=small)) / 2, 33), line, font=small, fill=(170, 170, 170, 255))
    out = ROOT / 'release/apps/SlippWii/icon.png'
    out.parent.mkdir(parents=True, exist_ok=True)
    im.save(out)
    return out


if __name__ == '__main__':
    if sys.argv[1:] == ['--night']:
        print(f'wrote {background_night()}')
    else:
        for path in (background(), background_night(), icon()):
            print(f'wrote {path}')
