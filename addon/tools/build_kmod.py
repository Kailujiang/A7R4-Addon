#!/usr/bin/env python3
"""Build & verify the A7R4 v1.20 Pure-RAM LUT kernel module (a7r4_fl4.ko) with ziglang."""
import argparse, hashlib, struct, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KMOD = ROOT / "kmod"
OUT = ROOT / "build"
OBJ = OUT / "kmod_obj"
KO = OUT / "a7r4_fl4.ko"
import os as _os
FW = Path(_os.environ.get("A7R4_FW_LIB", "/home/user/.doubao/agent_mode/workspace/a7r4_fw/out/a7r4_fw/firmware.tar_unpacked/0700_part_image/dev/nflasha3_unpacked/av-cam.bin"))
AVCAM_BASE = 0x635c6000
EXPECTED_VERMAGIC = "vermagic=3.0.27_nl-rt106+ SMP preempt mod_unload ARMv7 "
ALLOWED_RELOCS = {"R_ARM_ABS32", "R_ARM_CALL", "R_ARM_JUMP24", "R_ARM_V4BX"}
ALLOWED_UND = {"kallsyms_lookup_name", "printk", "stop_machine", "on_each_cpu"}

CFLAGS_C = ["--target=arm-freestanding-eabi", "-mcpu=arm926ej_s", "-marm", "-mfloat-abi=soft",
            "-Os", "-ffreestanding", "-fno-builtin", "-fno-pic", "-fno-pie",
            "-fno-stack-protector", "-fno-unwind-tables", "-fno-asynchronous-unwind-tables",
            "-fno-exceptions", "-fvisibility=hidden", "-Wall", "-Wno-unused-parameter",
            f"-I{KMOD}"]
CFLAGS_S = ["--target=arm-freestanding-eabi", "-marm"]

def run(cmd):
    return subprocess.run(cmd, check=True, capture_output=True, text=True).stdout

def zig(*args):
    run([sys.executable, "-m", "ziglang", *args])

def null_sections(ko: Path, names=(".ARM.exidx", ".rel.ARM.exidx")):
    raw = bytearray(ko.read_bytes())
    shoff = struct.unpack_from("<I", raw, 32)[0]
    shentsize = struct.unpack_from("<H", raw, 46)[0]
    shnum = struct.unpack_from("<H", raw, 48)[0]
    shstrndx = struct.unpack_from("<H", raw, 50)[0]
    stroff = struct.unpack_from("<I", raw, shoff + shstrndx * shentsize + 16)[0]
    hit = 0
    for i in range(shnum):
        b = shoff + i * shentsize
        nm = struct.unpack_from("<I", raw, b)[0]
        end = raw.index(b"\0", stroff + nm)
        name = raw[stroff + nm:end].decode()
        if name in names:
            # sh_name=0, sh_type=SHT_NULL, sh_flags=0, sh_size=0, sh_link=0, sh_info=0, sh_addralign=0
            struct.pack_into("<IIIIIIIIII", raw, b,
                             0, 0, 0, 0, 0, 0, 0, 0, 0, 0)
            hit += 1
    ko.write_bytes(bytes(raw))
    return hit

def verify(ko: Path):
    rels = run(["readelf", "-rW", str(ko)])
    types = set()
    for l in rels.splitlines():
        p = l.split()
        if len(p) >= 3 and len(p[0]) == 8 and p[2].startswith("R_ARM_"):
            types.add(p[2])
    bad = types - ALLOWED_RELOCS
    assert not bad, f"unsupported relocs: {bad}"
    syms = run(["readelf", "-sW", str(ko)])
    und = set()
    has_mod = has_init = False
    for l in syms.splitlines():
        p = l.split()
        if len(p) < 8:
            continue
        if p[6] == "UND" and p[7]:
            und.add(p[7])
        if p[7] == "__this_module":
            has_mod = True
        if p[7] == "init_module" and p[4] == "GLOBAL":
            has_init = True
    bad_und = und - ALLOWED_UND
    assert not bad_und, f"unexpected undefined syms: {bad_und}"
    assert has_mod and has_init, "__this_module / init_module missing"
    secs = run(["readelf", "-SW", str(ko)])
    sz = None
    for l in secs.splitlines():
        if " .gnu.linkonce.this_module " in l:
            sz = int(l.split(" .gnu.linkonce.this_module ", 1)[1].split()[3], 16)
    assert sz == 0x13C, f"this_module size {sz}"
    assert EXPECTED_VERMAGIC in run(["readelf", "-p", ".modinfo", str(ko)]), "vermagic mismatch"
    data = ko.read_bytes()
    print(f"[+] {ko} ({len(data)} bytes, sha256={hashlib.sha256(data).hexdigest()})")
    print(f"    relocs={sorted(types)} und={sorted(und)}")

def verify_firmware():
    fw = FW.read_bytes()
    checks = [
        (0x63dd710e, "29f549f82846214600f006f9", "COORD"),
        (0x63dda724, "38b50c46054650b101f19901", "GRID"),
        (0x63e068cc, "21464ff4c072c7f8240407f51f70", "PGAMMA"),
        (0x63e130f4, "10f6cab8", "GAMMA_SITE"),
        (0x640ac000, "00" * 12, "GAMMA_CAVE"),
    ]
    for va, hexs, name in checks:
        off = va - AVCAM_BASE
        got = fw[off:off + len(bytes.fromhex(hexs))].hex()
        assert got == hexs, f"{name} fingerprint mismatch at {va:#x}: {got}"
    print("[+] all 5 A7R4 v1.20 av-cam.bin fingerprints verified")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--probe', type=int, default=0)
    args = ap.parse_args()
    cflags = list(CFLAGS_C)
    if args.probe:
        cflags.append(f'-DA7R4_KMOD_PROBE={args.probe}')
    OBJ.mkdir(parents=True, exist_ok=True)
    objs = []
    for src in ("a7r4_fl4.c", "a7r4_fl4_stub.c"):
        o = OBJ / (Path(src).stem + ".o")
        zig("cc", *cflags, "-c", str(KMOD / src), "-o", str(o)); objs.append(o)
    o = OBJ / "meta_fl4.o"
    zig("cc", *CFLAGS_S, "-c", str(KMOD / "meta_fl4.S"), "-o", str(o)); objs.append(o)
    zig("ld.lld", "-r", "-o", str(KO), *[str(x) for x in objs])
    n = null_sections(KO)
    print(f"[*] nulled {n} exidx section headers")
    verify(KO)
    verify_firmware()

if __name__ == "__main__":
    main()