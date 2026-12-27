"""Builds the optional codes that are SlippWii's own, from tools/ppc: Nintendont/kernel/gecko/g_opt_*.bin,
one Gecko C2 each (kernel/Patch.c, SlippWiiOptionalCodes). The .bin files are committed.

    python tools/build_opt_codes.py [--check]
"""
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

import pic_code

ROOT = Path(__file__).resolve().parents[1]
CODES = {  # the .bin: the source, the address of the instruction it replaces
    'g_opt_falcondair.bin': ('falcon_dair.s', 0x800714D0),
    'g_opt_warm.bin': ('warm_screen.s', 0x80375F74),
}


def build(source, address):
    with tempfile.TemporaryDirectory() as tmp:
        obj, raw = Path(tmp) / 'a.o', Path(tmp) / 'a.bin'
        subprocess.run([pic_code.tool('as'), '-mregnames', '-mgekko', '--fatal-warnings', '-o', obj,
                        ROOT / 'tools/ppc' / source], check=True)
        subprocess.run([pic_code.tool('objcopy'), '-O', 'binary', '-j', '.text', obj, raw], check=True)
        body = raw.read_bytes()
    if body[-4:] == struct.pack('>I', 0x60000000) and len(body) % 8 == 0:
        body = body[:-4]  # (a nop that only made room for the way back)
    if len(body) % 8 == 0:
        body += struct.pack('>I', 0x60000000)
    body += bytes(4)  # the code handler's branch back
    return struct.pack('>II', 0xC2000000 | (address & 0x01FFFFFF), len(body) // 8) + body


def main():
    bad = 0
    for name, (source, address) in CODES.items():
        out, code = ROOT / 'Nintendont/kernel/gecko' / name, build(source, address)
        if '--check' in sys.argv:
            same = out.exists() and out.read_bytes() == code
            bad += not same
            print(f"{name}: {'as committed' if same else 'NOT what the source makes'}")
        else:
            out.write_bytes(code)
            print(f'{name}: {len(code)} bytes')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
