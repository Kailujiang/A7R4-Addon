#!/usr/bin/env python3
"""Build A7R4 (ILCE-7RM4 FW1.20) stage-1 addon with ziglang cc; post-fix .dynamic."""
from __future__ import annotations
import argparse, io, shutil, struct, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
BUILD = ROOT / "build"
import os as _os
FW = Path(_os.environ.get("A7R4_FW_LIB", "/home/user/.doubao/agent_mode/workspace/a7r4_fw/out/a7r4_fw/firmware.tar_unpacked/0700_part_image/dev/nflasha7_unpacked/lib"))
COMMON_SRCS = [
    SRC / "core" / "a7r3_sys.c",
    SRC / "core" / "a7r3_input.c",
    SRC / "modules" / "a7r3_shutter_sfx.c",
]
SRCS_BY_STAGE = {
    1: COMMON_SRCS + [SRC / "entries" / "a7r4_stage1.c"],
    2: COMMON_SRCS + [SRC / "modules" / "a7r3_native_tab7.c",
                      SRC / "modules" / "a7r3_frame_mask.c",
                      SRC / "modules" / "a7r3_gesture.c",
                      SRC / "modules" / "a7r3_menu_touch.c",
                      SRC / "modules" / "a7r4_dual_hud.c",
                      SRC / "modules" / "a7r4_pbctx.c",
                      SRC / "modules" / "a7r4_fb.c",
                      SRC / "modules" / "a7r4_pb_focus.c",
                      SRC / "modules" / "a7r4_lut.c",
                      SRC / "modules" / "a7r4_focus_bracket.c",
                      SRC / "modules" / "a7r4_kmod.c",
                      SRC / "entries" / "a7r4_stage2.c"],
}

def strip_relcount(path: Path) -> bool:
    raw = path.read_bytes()
    # locate .dynamic by section headers
    e_shoff = struct.unpack_from("<I", raw, 32)[0]
    e_shentsize = struct.unpack_from("<H", raw, 46)[0]
    e_shnum = struct.unpack_from("<H", raw, 48)[0]
    e_shstrndx = struct.unpack_from("<H", raw, 50)[0]
    stro = struct.unpack_from("<I", raw, e_shoff + e_shstrndx * e_shentsize + 16)[0]
    off = size = None
    for i in range(e_shnum):
        b = e_shoff + i * e_shentsize
        nm = struct.unpack_from("<I", raw, b)[0]
        end = raw.index(b"\0", stro + nm)
        if raw[stro + nm:end] == b".dynamic":
            off, size = struct.unpack_from("<II", raw, b + 16)
            break
    if off is None:
        return False
    n = size // 8
    ent = [raw[off + 8 * i: off + 8 * i + 8] for i in range(n)]
    tags = [struct.unpack_from("<i", e, 0)[0] for e in ent]
    rel = (0x6ffffffa, 0x6ffffff9)
    if not any(t in rel for t in tags):
        return False
    kept = [e for t, e in zip(tags, ent) if t not in rel]
    kept += [b"\0" * 8] * (n - len(kept))
    path.write_bytes(raw[:off] + b"".join(kept) + raw[off + 8 * n:])
    return True

def validate(path: Path) -> int:
    out = subprocess.run(["readelf", "-h", "-d", "-W", str(path)], capture_output=True, text=True).stdout
    errs = []
    if "ELF32" not in out or "ARM" not in out:
        errs.append("not ELF32 ARM")
    if "DYN (Shared object file)" not in out:
        errs.append("not ET_DYN")
    needed = [l.strip() for l in out.splitlines() if "NEEDED" in l]
    print("[*] DT_NEEDED:"); [print("   ", n) for n in needed]
    if not any("libc.so.6" in n for n in needed) or not any("libpthread.so.0" in n for n in needed):
        errs.append("missing libc.so.6 / libpthread.so.0 in DT_NEEDED")
    if "RELCOUNT" in out or "RELACOUNT" in out:
        errs.append("DT_RELCOUNT still present")
    syms = subprocess.run(["readelf", "--dyn-syms", "-W", str(path)], capture_output=True, text=True).stdout
    und = []
    for l in syms.splitlines():
        q = l.split()
        if len(q) >= 8 and q[6] == "UND" and q[0].rstrip(":").isdigit() and q[1] != "0":
            nm = q[-2] if q[-1].startswith("(") else q[-1]
            und.append((q[4], nm.split("@")[0]))
    allowed = set()
    for lib in ("libc-2.11.2.so", "libdl-2.11.2.so", "libpthread-2.11.2.so"):
        o = subprocess.run(["readelf", "--dyn-syms", "-W", str(FW / lib)], capture_output=True, text=True).stdout
        for l in o.splitlines():
            q = l.split()
            if len(q) >= 8 and q[6] != "UND":
                allowed.add(q[-1].split("@")[0])
    print(f"[*] undefined symbols ({len(und)}):")
    for bind, name in und:
        ok = name in allowed or (name == "pthread_create")
        print(f"    {bind:<6} {name:<28} [{'OK' if ok else 'MISSING'}]")
        if not ok:
            errs.append(f"unresolved symbol {name}")
    if errs:
        for e in errs: print("[!]", e, file=sys.stderr)
        return 3
    print("[+] ELF validation passed")
    return 0

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", type=int, default=1, choices=(1, 2))
    ap.add_argument("--out", type=Path, default=None)
    a = ap.parse_args()
    if a.out is None:
        a.out = BUILD / f"addon_a7r4_stage{a.stage}.so"
    SRCS = SRCS_BY_STAGE[a.stage]
    BUILD.mkdir(parents=True, exist_ok=True)
    cc = [sys.executable, "-m", "ziglang", "cc"]
    cmd = [*cc, "--target=arm-linux-gnueabi", "-shared", "-fPIC", "-O2", "-nostdlib", "-ffreestanding",
           "-fno-builtin", "-fno-exceptions", "-fno-unwind-tables", "-fno-asynchronous-unwind-tables",
           "-fvisibility=hidden", f"-I{SRC/'core'}", f"-I{SRC/'modules'}",
           "-Wall", "-Wextra", "-Werror", "-Wno-unused-parameter",
           "-Wl,-z,now", "-Wl,-Bsymbolic",
           f"-L{FW}", "-Wl,--no-as-needed", "-l:libc-2.11.2.so", "-l:libdl-2.11.2.so", "-l:libpthread-2.11.2.so",
           "-o", str(a.out), *[str(s) for s in SRCS]]
    import os
    extra = os.environ.get("A7R4_EXTRA_CFLAGS", "").split()
    if extra:
        cmd = cmd[:4] + extra + cmd[4:]
    print("[*] " + " ".join(cmd))
    r = subprocess.run(cmd)
    if r.returncode != 0:
        return r.returncode
    print(f"[+] Built {a.out} ({a.out.stat().st_size} bytes)")
    if strip_relcount(a.out):
        print("[*] stripped DT_RELCOUNT/DT_RELACOUNT from .dynamic")
    return validate(a.out)

if __name__ == "__main__":
    raise SystemExit(main())