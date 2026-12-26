#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Madeira Converter Exception, see LICENSE-MADEIRA.md
"""Exercise the patched DXMT texture method and C callback on a 64-bit host.

Usage: python3 test-texture.py /path/to/patched/dxmt
Requires C11 and C++17 compilers. Mocks D3D9 init, device and resource storage.
"""
import argparse
import os
from pathlib import Path
import shlex
import subprocess
import tempfile


def extract(source, start, end="\n}"):
    at = source.index(start)
    return source[at:source.index(end, at) + len(end)]


C = r'''
#include <stdatomic.h>
#include <assert.h>
#include <string.h>
#include "wire.h"
#include "nf12_wire.h"
typedef int32_t NTSTATUS;
#define D3D9_IN_WINDOW(arg, size) ((arg) != NULL && (size) > 0)
#define STATUS_INVALID_PARAMETER (-1)
_INIT_
static uint64_t wide(const void *p) { uint64_t v; memcpy(&v,p,8); return v; }
static NTSTATUS _d3d9_init(void *arg) {
    ((struct d3d9_init_params *)arg)->native_hash = NF6_API;
    return 0;
}
#define nf6_entry _d3d9_init
_HANDSHAKE_
void *configure(int mode) {
    struct d3d9_init_params init = { NF6_API, mode ? NF12_QUERY : 0, 1, 4, 324, mode == 2 };
    assert(!nf_wow64_entry(&init));
    assert(init.native_hash == (mode == 1 ? NF12_ACK : NF6_API));
    uintptr_t owner = (uintptr_t)&init >> 32;
    assert(owner);
    return (void *)((owner << 32) | 0x10000u);
}
'''

CPP = r'''
#include <atomic>
#include <cassert>
#include <cstddef>
#include <cstdint>
#include <cstdio>
#include <vector>
extern "C" void *configure(int);
_CALLBACK_
namespace dxmt {
_BUDGET_
constexpr size_t MiB = 1024 * 1024, cold = 32 * MiB, hot = 80 * MiB;
constexpr int D3DPOOL_MANAGED = 1;
static bool enabled = true;
static bool smallMirrorRetentionEnabled() { return enabled; }
static bool mirrorIsSoleCopy(int, int format) { return format == 1; }
struct MTLD3D9Texture {
    int m_device = 0, m_format = 0, m_pool = D3DPOOL_MANAGED, drops = 0;
    bool m_userMemory = false;
    void *m_mirrorBacking = nullptr;
    uint32_t m_uploaded_mask = 1, m_all_levels_mask = 3, m_mirror_stale_mask = 3;
    uint32_t m_needs_upload_mask = 3, m_mirror_download_count = 1;
    size_t m_retainedMirrorBytes = 0;
    std::vector<size_t> m_mirrorOffsets;
    void noteLevelUploaded(uint32_t);
    void dropMirror() { ++drops; }
};
_METHOD_
void run() {
    void *own = configure(1);
    void *foreign = reinterpret_cast<void *>(reinterpret_cast<uintptr_t>(own) ^ (uintptr_t(1) << 32));
    constexpr bool native = NATIVE_TEST;
    unsigned cases = 0;
    for (void *ptr : {own, foreign})
    for (unsigned downloads : {0u, 1u, 4u, 5u})
    for (size_t size : {0u, 1u, 21840u, 262144u, 262145u})
    for (auto cap : {cold,hot})
    for (auto used : {size_t(0), cap-size, cap-size+1, cap, cap+1}) {
        MTLD3D9Texture tex;
        tex.m_mirrorBacking = ptr;
        tex.m_mirror_download_count = downloads;
        tex.m_mirrorOffsets = {0,size};
        retainedMirrorBytes.store(used);
        size_t limit = native && ptr == own && downloads ? hot : cold;
        bool keep = size && size <= 262144 && used + size <= limit;
        tex.noteLevelUploaded(1);
        assert(tex.m_uploaded_mask == 3 && tex.m_mirror_stale_mask == 1 && tex.m_needs_upload_mask == 1);
        assert(tex.m_retainedMirrorBytes == (keep ? size : 0));
        assert(tex.drops == (!keep && downloads <= 4));
        if (keep) tex.noteLevelUploaded(1);
        assert(retainedMirrorBytes.load() == used + (keep ? size : 0));
        ++cases;
    }
    for (int gate = 0; gate < 7; ++gate) {
        MTLD3D9Texture tex;
        tex.m_mirrorBacking = own;
        tex.m_mirrorOffsets = {0, 1024};
        retainedMirrorBytes.store(0);
        enabled = gate != 0;
        if (gate == 1) tex.m_pool = 0;
        if (gate == 2) tex.m_userMemory = true;
        if (gate == 3) tex.m_mirrorBacking = nullptr;
        if (gate == 4) tex.m_format = 1;
        if (gate == 5) tex.m_uploaded_mask = 0;
        if (gate == 6) tex.m_mirrorOffsets.clear();
        tex.noteLevelUploaded(1);
        assert(!tex.m_retainedMirrorBytes && !retainedMirrorBytes.load());
        assert(tex.drops == (gate == 0 || gate == 6));
    }
    for (int mode : {0,1,2}) {
        MTLD3D9Texture tex;
        tex.m_mirrorBacking = configure(mode);
        tex.m_mirrorOffsets = {0, 2048};
        retainedMirrorBytes.store(cold);
        tex.noteLevelUploaded(1);
        assert(tex.m_retainedMirrorBytes == (native && mode == 1 ? 2048u : 0u));
    }
    std::printf("PASS %s, %u budget cases, 7 resource gates, 3 initialization modes\n",
                native ? "native" : "legacy", cases);
}
}
int main() { dxmt::run(); }
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dxmt", type=Path)
    src = parser.parse_args().dxmt.resolve() / "src"
    texture = (src / "d3d9/d3d9_texture.cpp").read_text()
    dispatch = (src / "d3d9/unix/nfsw_dispatch.inc").read_text()
    ops = (src / "d3d9shim/d3d9shim_ops.h").read_text()
    c = C.replace("_INIT_", extract(ops, "struct d3d9_init_params {", "\n};"))
    macros = "\n".join(l for l in dispatch.splitlines() if l.startswith("#define NF10_"))
    c = c.replace("_HANDSHAKE_", macros + "\n" + dispatch[dispatch.index("static _Atomic(uintptr_t) nf_texture_window"):])
    cpp = CPP.replace("_CALLBACK_", extract(texture, 'extern "C" int dxmt_nfsw_warm_mirror', ";"))
    cpp = cpp.replace("_BUDGET_", extract(texture, "static constexpr uint32_t kMirrorReadEvictThreshold",
                                         "32u * 1024u * 1024u;"))
    cpp = cpp.replace("_METHOD_", extract(texture, "void\nMTLD3D9Texture::noteLevelUploaded("))
    cc = shlex.split(os.environ.get("CC", "cc"))
    cxx = shlex.split(os.environ.get("CXX", "c++"))
    with tempfile.TemporaryDirectory() as work:
        root = Path(work)
        (root / "callback.c").write_text(c)
        (root / "texture.cpp").write_text(cpp)
        subprocess.run([*cc, "-std=c11", "-I", src / "d3d9shim", "-c", "callback.c"], cwd=root, check=True)
        for flags in ([], ["-DDXMT_IOS=1", "-DDXMT_MADEIRA=1"]):
            subprocess.run([*cxx, "-std=c++17", *flags, f"-DNATIVE_TEST={int(bool(flags))}",
                            "texture.cpp", "callback.o", "-o", "check"], cwd=root, check=True)
            subprocess.run([root / "check"], cwd=root, check=True)


if __name__ == "__main__":
    main()
