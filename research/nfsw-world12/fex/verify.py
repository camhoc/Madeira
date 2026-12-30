#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Run from the FEX build directory with the original 225 ZIP and optional World 12 IPA."""
from hashlib import sha256
from pathlib import Path
from subprocess import run
from sys import argv
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import pefile

WORLD = Path(__file__).resolve().parents[1] / "world12"
MEMBER = "Payload/Madeira.app/aarch64-windows/xtajit.dll"
STOCK = "19577967d15812d106ed92c3bc4e2abf625c517e8962fbbe5ed281719b31d153"
RELEASE = "0ac8973809df5f1cb4226b4c8ccef8d3b1c690fe3937821c7568dae81cb043cb"
NORMALIZED = "6b926d402c19a7b04ad0da49b71d51eab0579bfdd1ae0ed5e9c28ddc84677a5f"


def check(ok, message):
    if not ok:
        raise ValueError(message)


def verify_patches(archive):
    expected = WORLD / "changes-fex"
    names = {p.relative_to(expected) for p in expected.rglob("*") if p.is_file()}
    check(len(names) == 11, "Expected 11 source files in changes-fex")
    with TemporaryDirectory() as work, ZipFile(archive) as source:
        for name in names:
            key = "Madeira 0.2.225 source/Madeira/FEX/" + name.as_posix()
            if key in source.NameToInfo:
                dest = Path(work) / name
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(source.read(key))
        for layer in (7, 11, 12):
            patch = WORLD / f"fex{layer}.patch"
            run(["git", "apply", "--check", patch], cwd=work, check=True)
            run(["git", "apply", patch], cwd=work, check=True)
        check(names == {p.relative_to(work) for p in Path(work).rglob("*") if p.is_file()}, "Patch file list changed")
        for name in names:
            check((Path(work) / name).read_bytes() == (expected / name).read_bytes()
                  == (Path("src/FEX") / name).read_bytes(), f"Source mismatch in {name}")
    print("PASS fex7.patch then fex11.patch then fex12.patch match all 11 changes-fex and rebuilt files")


def from_ipa(path, reference):
    with ZipFile(path) as ipa:
        check(ipa.namelist().count(MEMBER) == 1, "Expected one WoW64 module")
        data = ipa.read(MEMBER)
    check(sha256(data).hexdigest() == reference, "Unrecognized WoW64 module")
    return data


def normalize(data):
    pe = pefile.PE(data=data, fast_load=True)
    check(pe.FILE_HEADER.Machine == 0xAA64 and pe.is_dll(), "Expected an AArch64 DLL")
    pe.parse_data_directories(directories=[0, 1, 6])
    check(len(pe.DIRECTORY_ENTRY_DEBUG) == 1, "Unexpected debug directory")
    image = bytearray(data)
    for header in (pe.FILE_HEADER, pe.DIRECTORY_ENTRY_DEBUG[0].struct):
        offset = header.get_field_absolute_offset("TimeDateStamp")
        image[offset:offset + 4] = bytes(4)
    imports = [(d.dll, s.name, s.ordinal) for d in pe.DIRECTORY_ENTRY_IMPORT for s in d.imports]
    exports = [(s.name, s.ordinal, s.forwarder) for s in pe.DIRECTORY_ENTRY_EXPORT.symbols]
    return image, imports, exports


if __name__ == "__main__":
    if len(argv) not in (2, 3):
        raise SystemExit("Usage: python3 verify.py source.zip [Madeira-World-12.ipa]")
    verify_patches(argv[1])
    stock = normalize(from_ipa("original.ipa", STOCK))
    control = normalize(Path("control/xtajit.dll").read_bytes())
    rebuilt = normalize(Path("modified/xtajit.dll").read_bytes())
    check(control == stock, "Control differs from 225 OG")
    check(rebuilt[1:] == stock[1:], "Changed imports or exports")
    check(sha256(rebuilt[0]).hexdigest() == NORMALIZED, "Unexpected normalized World 12 hash")
    print("PASS control reproduces the 225 OG DLL after clearing two timestamps")
    print("PASS identical import and export lists", len(stock[1]), "imports and", len(stock[2]), "exports")
    print("PASS normalized World 12 SHA256", NORMALIZED)
    if len(argv) == 3:
        check(normalize(from_ipa(argv[2], RELEASE)) == rebuilt, "World 12 IPA DLL differs")
        print("PASS rebuilt World 12 DLL matches the packaged DLL after clearing two timestamps")
