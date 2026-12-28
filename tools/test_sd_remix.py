"""The loader's file making for SD Remix's disc (docs/SD_REMIX.md), on a PC: the real loader code
(Nintendont/loader/source/slippwii.c, vcdiff.c, hsd_links.c) and a release's real files, against a disc
made of SD Remix's own files, taken from its source repository.

Nobody's disc image is needed. What SD Remix does not change (Melee's own files) is stood in for by made-up
files of the right size and shape: for those only the way they are handled is tested, not their pictures.

    git clone https://github.com/underscoreglook/SD-Remix
    python tools/test_sd_remix.py --remix SD-Remix --zip dist/SlippWii-vX.Y.Z.zip [--cc gcc] [-v]
"""
import argparse
import os
import random
import struct
import subprocess
import sys
import tempfile
import zipfile
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import hsd_links  # noqa: E402
import menu_edits  # noqa: E402
import vcdiff  # noqa: E402

LOADER = ROOT / 'Nintendont/loader'
TAG = 'slippi-2.2.0'  # SD Remix 3.3's "Slippi Rollback" build
REMIX_TITLE = b'SSBM: SD Remix Slippi Rollback'
MELEE_TITLE = b'Super Smash Bros Melee'
ACCOUNT = b'{"uid":"dummy-uid","playKey":"dummy-key","connectCode":"TEST#001","displayName":"Test Wii"}'
READY_TEXT = "getting Slippi's online menus ready"


class Fail(Exception):
    pass


def expect(cond, text, out=''):
    if not cond:
        raise Fail(text + ('\n' + out if out else ''))


def remix_file(repo, path):
    r = subprocess.run(['git', '-C', str(repo), 'show', f'{TAG}:{path}'], capture_output=True)
    return r.stdout if r.returncode == 0 else None


def source_size(delta):
    """The size of the disc file a patch is for (its one window's source segment)."""
    r = vcdiff.Reader(delta, 5)
    r.byte()
    return r.varint()


def stand_in_archive(locators):
    """An archive in which each of these links' paths leads somewhere, as in Melee's own file."""
    a = hsd_links.Archive()
    rng = random.Random(1)
    roots, nodes = {}, []

    def new():
        nodes.append({})
        return len(nodes) - 1
    for loc in locators:
        cur = roots.setdefault(loc.root, None)
        if cur is None:
            cur = roots[loc.root] = new()
        for hop in loc.hops:
            if hop not in nodes[cur]:
                nodes[cur][hop] = new()
            cur = nodes[cur][hop]
    at = 0
    for fields in nodes:
        size = (max(fields) + 4 if fields else 0) + 32
        size = (size + 31) & ~31
        data = bytearray(rng.randbytes(size))
        for f in fields:
            data[f:f + 4] = bytes(4)
        a.extents.append(hsd_links.Extent(data, 0, sorted(fields.items()), at))
        at += size
    a.roots = list(roots.items())
    return hsd_links.serialize(a)


def make_disc(repo, release):
    """{name: bytes} of the disc's files the loader reads."""
    z = zipfile.ZipFile(release)
    files, links = {}, {}
    rng = random.Random(2)
    real = set()
    for name in z.namelist():
        if name.endswith('.link'):
            for symbol, _ in hsd_links.parse(z.read(name)).refs:
                if symbol.startswith(hsd_links.LINK_PREFIX):
                    loc = hsd_links.Locator(symbol)
                    links.setdefault(loc.file, []).append(loc)
        elif name.endswith('.diff'):
            files[Path(name).name[:-5]] = source_size(z.read(name))
    for name in set(files) | set(links):
        data = remix_file(repo, f'menus/{name}')
        if data is not None:
            real.add(name)
            if name in files and files[name] != len(data):
                raise SystemExit(f'{name}: SD Remix has {len(data)} bytes, the patch is for {files[name]}')
            files[name] = data
        elif name in links:
            files[name] = stand_in_archive(links[name])
        else:
            files[name] = rng.randbytes(files[name])
    return files, real


def header(title, game_id=b'GALE01', revision=2):
    h = bytearray(0x440)
    h[:6] = game_id
    h[7] = revision
    h[0x1C:0x20] = bytes.fromhex('C2339F3D')  # (a GameCube disc's word)
    h[0x20:0x20 + len(title)] = title
    return h


def make_image(files, title, out):
    """A small disc image: the header, the file table, the files."""
    names, entries, blobs, at = bytearray(), bytearray(), [], 0x100000
    for name in sorted(files):
        entries += struct.pack('>III', len(names), at, len(files[name]))
        names += name.encode() + b'\0'
        blobs.append((at, files[name]))
        at = (at + len(files[name]) + 31) & ~31
    fst = struct.pack('>III', 1 << 24, 0, len(files) + 1) + entries + names
    h = header(title)
    struct.pack_into('>III', h, 0x420, 0x1E000, 0x80000, len(fst))
    with open(out, 'wb') as f:
        f.write(h)
        f.seek(0x80000)
        f.write(fst)
        for where, data in blobs:
            f.seek(where)
            f.write(data)


def make_folder(files, title, out):
    """The same game extracted."""
    (out / 'sys').mkdir(parents=True)
    (out / 'files').mkdir()
    (out / 'sys/boot.bin').write_bytes(header(title))
    for name, data in files.items():
        (out / 'files' / name).write_bytes(data)


def expected(release, files):
    """What Slippi's rules make of this disc's files, by the Python tools, with SlippWii's own menu changes;
    a modded disc's asset is taken as it is, as Dolphin takes it (link.rs, LinkStatus::Modified)."""
    z = zipfile.ZipFile(release)
    out, changed = {}, []
    real_sha = hsd_links.asset_sha

    def any_sha(src, extent, cut):
        return AnySha(real_sha(src, extent, cut))

    class AnySha(str):
        def __ne__(self, other):
            return False
        __hash__ = str.__hash__
    hsd_links.asset_sha = any_sha
    try:
        for line in z.read('slippwii/patches/manifest.txt').decode().splitlines():
            if not line or line.startswith('#'):
                continue
            kind, path, size, crc = line.split()
            name = Path(path).name
            if kind == 'copy':
                data = z.read(f'slippwii/{path}')
            elif kind == 'patch':
                data = vcdiff.decode(files[name], z.read(f'slippwii/patches/{name}.diff'))
                expect(len(data) == int(size), f'{name}: {len(data)} bytes, not {size}')
            else:
                data = hsd_links.resolve_file(z.read(f'slippwii/patches/{name}.link'), files.get)[0]
            if zlib.crc32(data) != int(crc, 16):
                changed.append(name)
            data = bytearray(data)
            for edit, offset, length, old_crc, _, _, new in menu_edits.edits():
                if edit == name and zlib.crc32(data[offset:offset + length]) == old_crc:
                    data[offset:offset + length] = new
            out[name] = bytes(data)
    finally:
        hsd_links.asset_sha = real_sha
    return out, changed


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('--remix', required=True, help="a clone of SD Remix's repository")
    ap.add_argument('--zip', required=True, help="a SlippWii release's zip")
    ap.add_argument('--cc', default='gcc')
    ap.add_argument('-v', action='store_true', help='print every screen')
    args = ap.parse_args()
    files, real = make_disc(args.remix, args.zip)
    want, changed = expected(args.zip, files)
    print(f"SD Remix's own files used: {', '.join(sorted(real))}")
    failures = 0
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        exe, host = tmp / 'slippwii_host', LOADER / 'tests/host'
        subprocess.run([*args.cc.split(), '-Wall', '-Werror', '-O1', '-fsanitize=address,undefined',
                        '-fno-sanitize-recover=undefined', '-I', str(host / 'include'), '-I', str(host),
                        '-I', str(LOADER / 'include'), '-I', str(LOADER / 'source'), str(host / 'loader_stubs.c'),
                        *(str(LOADER / 'source' / f) for f in ('slippwii.c', 'accounts.c', 'storage.c', 'vcdiff.c', 'hsd_links.c', 'disc_check.c', 'md5.c', 'sha1.c')),
                        '-o', str(exe)], check=True)

        def card(name):
            root = tmp / name
            root.mkdir()
            zipfile.ZipFile(args.zip).extractall(root)
            (root / 'slippwii/user.json').write_bytes(ACCOUNT)
            (root / 'games').mkdir()
            return root

        def run(game, sd, usb=None, dev='sd', answers='', codes=0):
            # (SW_TEST: the check of Melee's disc image runs unattended; SD Remix's is not to run at all)
            env = dict(os.environ, SW_SD=str(sd), SW_GAME_DEV=dev, SW_ANSWERS=answers, SW_TEST='1', ASAN_OPTIONS='detect_leaks=0')
            if usb:
                env['SW_USB'] = str(usb)
            if codes:
                env['SW_CODES'] = str(codes)
            r = subprocess.run([str(exe), game, '0'], env=env, capture_output=True, text=True)
            if args.v:
                print(r.stdout)
            expect('Sanitizer' not in r.stderr and 'runtime error' not in r.stderr, 'a memory error', r.stderr)
            return r.returncode, r.stdout

        def check(root):
            for name, data in want.items():
                f = root / 'slippwii/files-sdremix' / name
                expect(f.exists(), f'{name} was not made')
                expect(f.read_bytes() == data, f'{name} is not what the reference tools make of the same disc')

        def case(title, fn):
            nonlocal failures
            try:
                fn()
                print(f'ok   {title}')
            except Fail as e:
                print(f'FAIL {title}: {e}')
                failures += 1

        def image():
            sd = card('image')
            make_image(files, REMIX_TITLE, sd / 'games/sdr.iso')
            before = {p.name: p.read_bytes() for p in (sd / 'slippwii/files').iterdir()}
            code, out = run('/games/sdr.iso', sd)
            expect(code == 0 and READY_TEXT in out and 'network=1' in out, 'online was not made ready', out)
            expect('sdremix=1' in out, 'the kernel is not told', out)
            expect('Checking your Melee disc image' not in out and 'Unknown ISO' not in out and
                   not (sd / 'slippwii/disc-check.txt').exists(), "SD Remix's image was checked as Melee's", out)
            check(sd)
            expect({p.name: p.read_bytes() for p in (sd / 'slippwii/files').iterdir()} == before, "Melee's own folder was touched")
            expect(not (sd / 'slippwii/ready.txt').exists(), "Melee's files were marked ready")
            code, out = run('/games/sdr.iso', sd)
            expect(code == 0 and READY_TEXT not in out and 'network=1' in out, 'the second start did the work again', out)
            (sd / 'slippwii/files-sdremix/MnSlMap.usd').unlink()
            code, out = run('/games/sdr.iso', sd)
            expect(READY_TEXT in out, 'a deleted file was not made again', out)
            check(sd)
        case("a disc image: every file as the reference tools make it, in a folder of its own; the second start skips", image)

        def own_codes():
            gecko = ROOT / 'Nintendont/kernel/gecko'
            stages, hud, go = ((gecko / f'g_{n}.bin').read_bytes() for n in ('stage_expansion', 'hud_transparency', 'small_ready_go'))
            sd, drive = card('codes'), tmp / 'codesusb'
            (drive / 'games').mkdir(parents=True)
            make_image(files, REMIX_TITLE, sd / 'games/sdr.iso')
            make_image(files, REMIX_TITLE, drive / 'games/sdr.iso')
            on_sd, on_usb = sd / 'slippwii/codes-sdremix.gct', drive / 'slippwii/codes-sdremix.gct'
            run('/games/sdr.iso', sd)
            expect(not on_sd.exists(), 'codes were written with every setting off')
            for bits in (1, 2, 4, 6, 7, 3, 5):
                want = b''.join(c for k, c in enumerate((stages, hud, go)) if bits >> k & 1)
                _, out = run('/games/sdr.iso', sd, codes=bits)
                expect('network=1' in out and on_sd.read_bytes() == want, f'not the codes of settings {bits}', out)
            on_sd.write_bytes(want[:-8] + b'damaged!')
            run('/games/sdr.iso', sd, codes=5)
            expect(on_sd.read_bytes() == want, 'a damaged file was kept')
            run('/games/sdr.iso', sd, usb=drive, dev='usb', codes=1)
            expect(on_usb.read_bytes() == stages, "not on the game's drive")
            on_sd.unlink()
            on_sd.mkdir()  # (it cannot be written)
            _, out = run('/games/sdr.iso', sd, answers='A', codes=1)
            expect('Stage Expansion' in out and 'network=0' in out, 'online play without the codes', out)
            melee = card('codesmelee')
            make_image(files, MELEE_TITLE, melee / 'games/melee.iso')
            run('/games/melee.iso', melee, answers='A', codes=7)
            expect(not (melee / 'slippwii/codes-sdremix.gct').exists(), 'written for Melee')
        case("SD Remix's own codes: those that are on, on the game's drive, for SD Remix only", own_codes)

        def folder():
            sd = card('folder')
            make_folder(files, REMIX_TITLE, sd / 'games/GALE01')
            code, out = run('/games/GALE01/', sd)
            expect(code == 0 and 'network=1' in out, 'failed', out)
            check(sd)
        case('an extracted game', folder)

        def usb():
            sd, drive = card('usbsd'), tmp / 'usbdrive'
            (drive / 'games').mkdir(parents=True)
            make_image(files, REMIX_TITLE, drive / 'games/sdr.iso')
            code, out = run('/games/sdr.iso', sd, usb=drive, dev='usb')
            expect(code == 0 and 'network=1' in out, 'failed', out)
            check(drive)
        case('the game on a USB drive: the files are put there', usb)

        def other_build():
            sd = card('build')
            make_image(files, REMIX_TITLE, sd / 'games/sdr.iso')
            run('/games/sdr.iso', sd)
            make_image(files, b'SSBM: SD Remix 3.2.1: Slippi Rollback', sd / 'games/sdr.iso')
            code, out = run('/games/sdr.iso', sd)
            expect(code == 0 and READY_TEXT in out, "another build of SD Remix got the last one's files", out)
        case('another build of SD Remix: its files are made again', other_build)

        def changed_menus_as_melee():
            sd = card('asmelee')
            make_image(files, MELEE_TITLE, sd / 'games/melee.iso')
            code, out = run('/games/melee.iso', sd, answers='A')
            expect('could not make' in out and 'unmodified NTSC 1.02' in out and 'network=0' in out,
                   'a changed disc that says it is Melee was taken', out)
            expect('sdremix=0' in out, 'the kernel is told SD Remix', out)
            expect(not (sd / 'slippwii/files-sdremix').exists(), "SD Remix's folder was made for it")
            record = (sd / 'slippwii/disc-check.txt').read_bytes()
            make_image(files, REMIX_TITLE, sd / 'games/sdr.iso')
            run('/games/sdr.iso', sd)
            expect((sd / 'slippwii/disc-check.txt').read_bytes() == record, "SD Remix's start changed what is kept of Melee's image")
        case('the same files under Melee\'s own title: refused, as before', changed_menus_as_melee)

        def shipped_damaged():
            sd = card('damaged')
            make_image(files, REMIX_TITLE, sd / 'games/sdr.iso')
            f = sd / 'slippwii/files/SlippiCSS.dat'
            f.write_bytes(f.read_bytes()[:-10] + bytes(10))
            code, out = run('/games/sdr.iso', sd, answers='A')
            expect('SlippiCSS.dat' in out and 'damaged' in out and 'network=0' in out, 'not noticed', out)
        case("a file SlippWii ships damaged: still noticed", shipped_damaged)

        def wrong_size():
            sd = card('size')
            short = dict(files, **{'SdMenu.usd': files['SdMenu.usd'][:-64]})
            make_image(short, REMIX_TITLE, sd / 'games/sdr.iso')
            code, out = run('/games/sdr.iso', sd, answers='A')
            expect('SdMenu.usd' in out and 'Slippi Rollback' in out and 'network=0' in out, 'not explained', out)
        case("a disc the patches do not fit: explained, no online play", wrong_size)

    print(f"Files that differ from Melee's (as they should): {', '.join(changed)}")
    print('PASS' if not failures else f'{failures} FAILED')
    return 1 if failures else 0


if __name__ == '__main__':
    sys.exit(main())
