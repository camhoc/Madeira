#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""WoW64 SHA/ABI checks and native Linux tests of the patched selection logic.
This does not run Wine, iOS or the game and is not an FPS benchmark.
"""
from pathlib import Path
from hashlib import sha256
from zipfile import ZipFile
from tempfile import TemporaryDirectory
import os, subprocess, sys
sys.path.insert(0, str(Path(__file__).resolve().parent / 'dx-tools'))
import pefile
STOCK = '19577967d15812d106ed92c3bc4e2abf625c517e8962fbbe5ed281719b31d153'
MEMBER = 'Payload/Madeira.app/aarch64-windows/xtajit.dll'

def verify_fex(ipa, control, modified):
    stock = ipa.read(MEMBER)
    if sha256(stock).hexdigest() != STOCK:
        raise ValueError('xtajit.dll source is not the expected version')
    def describe(data):
        pe = pefile.PE(data=data, fast_load=True)
        if pe.FILE_HEADER.Machine != 0xaa64 or not pe.is_dll():
            raise ValueError('Expected an ARM64 DLL')
        pe.parse_data_directories(directories=[0, 1])
        imports = [(d.dll, [(i.name, i.ordinal) for i in d.imports]) for d in pe.DIRECTORY_ENTRY_IMPORT]
        exports = [(s.name, s.ordinal, s.forwarder) for s in pe.DIRECTORY_ENTRY_EXPORT.symbols]
        sections = {s.Name.rstrip(b'\0'):s.get_data() for s in pe.sections if s.Name != b'.buildid'}
        return imports, exports, sections
    base, ref, new = map(describe, (stock, control, modified))
    if ref != base:
        raise ValueError('Control does not reproduce the original code/data')
    if new[:2] != base[:2] or new[2].keys() != base[2].keys():
        raise ValueError('Unexpected import, export or section changes')
    if new[2][b'.text'] == base[2][b'.text']:
        raise ValueError('WoW64 code did not change')
    for marker in (b'[nfsw-fex7]', b'fixed_l1=', b'dynamic_l1=', b'MADEIRA_NFSW_FEX', b'granted_bytes=', b'prev_used_bytes=', b'host_bytes_total='):
        if marker not in new[2][b'.rdata'] or marker in base[2][b'.rdata']:
            raise ValueError('Missing or preexisting Native7 FEX marker: ' + str(marker))
    print('WoW64 control matches stock sections excluding .buildid;', len(new[1]), 'exports and all imports unchanged')
    print('xtajit.dll SHA256', sha256(modified).hexdigest())

def test_logic():
    src = Path('src/FEX')
    core = src / 'FEXCore/Source/Interface/Core'
    if (core / 'nf7_initial.h').read_bytes() != Path('nf7_initial.h').read_bytes():
        raise ValueError('Selection header differs from the built copy')
    module = (src / 'Source/Windows/WOW64/Module.cpp').read_text()
    if not (module.index('ExecutableName = FEX::Windows::BaseName(ExecutablePath)') <
            module.index('CONFIG_APP_CONFIG_NAME, ExecutableName') <
            module.index('CTX = FEXCore::Context::Context::CreateNewContext(HostFeatures)')):
        raise ValueError('Unexpected executable selection order')
    text = (core / 'SharedCodeBufferManager.cpp').read_text()
    # Use the actual manager functions and the stock allocation fallback loop,
    # replacing only host-specific services with test doubles.
    defs = text[text.index('static constexpr size_t INITIAL_CODE_SIZE'):text.index('CodeBuffer::CodeBuffer')]
    fallback = text[text.index('  Ptr = static_cast<uint8_t*>'):text.index('  if (!Ptr) {')]
    manager = text[text.index('fextl::shared_ptr<CodeBuffer> SharedCodeBufferManager::AllocateNew'):text.index('} // namespace FEXCore::CPU')]
    harness = r"""
#include <algorithm>
#include <atomic>
#include <cassert>
#include <cstdint>
#include <cstdlib>
#include <memory>
#include <mutex>
#include <vector>
#include "nf7_initial.h"
#define FEX_IOS_HOST
#define _WIN32
#undef __linux__
#define FEX_CONFIG_OPT(name,opt) auto name = [&](){return exe;}
namespace fextl = std;
namespace LogMan::Msg { template<class... T> void EFmt(const char*, T...) {} }
constexpr size_t MiB = 1024*1024;
static size_t available;
static std::string_view exe;
static std::vector<size_t> requests;
static bool madeira_fex_codebuf_lockfix = true;
static std::atomic<uint64_t> IosCodeBufferGenCounter{0};
namespace FEXCore::Allocator {
  void* VirtualAlloc(size_t n, bool) {
    requests.push_back(n/MiB);
    static uint8_t sentinel;
    return n <= available ? &sentinel : nullptr;
  }
}
""" + defs + r"""
struct CodeBuffer {
  size_t AllocatedSize;
  uint8_t* Ptr;
  size_t TotalAllocationSize() const { return AllocatedSize; }
  size_t AllocatedSpaceUsed() const { return 0; }
  CodeBuffer(size_t Size, bool): AllocatedSize(Size) {
""" + fallback + r"""
#endif
    assert(Ptr);
  }
};
struct SharedCodeBufferManager {
  std::shared_ptr<CodeBuffer> Latest;
  std::mutex LatestMutex;
  bool NameJITBuffers = false;
  std::shared_ptr<CodeBuffer> GetLatest(), StartLargerCodeBuffer(), StartMaximalCodeBuffer(), AllocateNew(size_t);
  void OnCodeBufferAllocated(const std::shared_ptr<CodeBuffer>&) {}
};
""" + manager + r"""
int main() {
  for (auto app: {"nfsw.exe", "NFSW.EXE", "NfsW.Exe", "sbrw.launcher.exe", "", "NFSW.exe.old", "xNFSW.exe", "nfs.exe"}) {
    exe = app;
    for (auto value: {"unset", "", "1", "0", "2", "bad", "01"}) {
      const std::string_view v{value};
      if (v == "unset") unsetenv("MADEIRA_NFSW_FEX");
      else setenv("MADEIRA_NFSW_FEX", value, 1);
      const bool match = exe == "nfsw.exe" || exe == "NFSW.EXE" || exe == "NfsW.Exe";
      const size_t initial = match && (v == "unset" || v.empty() || v == "1") ? 64 : 16;
      for (size_t budget: {128,64,48,32,16,8,1}) {
        SharedCodeBufferManager mgr;
        requests.clear();
        available = budget * MiB;
        auto first = mgr.GetLatest();
        size_t expected = initial;
        std::vector<size_t> path;
        while (expected > budget) {path.push_back(expected); expected /= 2;}
        path.push_back(expected);
        assert(requests == path);
        assert(first->TotalAllocationSize() == expected*MiB);
        assert(first == mgr.GetLatest() && requests == path);
        available = 128*MiB;
        assert(mgr.StartLargerCodeBuffer()->TotalAllocationSize() == 128*MiB);
        assert(mgr.StartMaximalCodeBuffer()->TotalAllocationSize() == 128*MiB);
        path.push_back(128); path.push_back(128);
        assert(requests == path);
      }
    }
  }
}
"""
    with TemporaryDirectory() as td:
        binary = Path(td)/'test'
        subprocess.run(['g++', '-std=c++20', '-Wall', '-Wextra', '-Werror', '-O1', '-no-pie',
                        '-fsanitize=address,undefined', '-x', 'c++', '-I.', '-', '-o', str(binary)],
                       input=harness, text=True, check=True)
        # LeakSanitizer cannot attach inside a restricted container.
        subprocess.run([binary], check=True, env={**os.environ, "ASAN_OPTIONS": "detect_leaks=0", "UBSAN_OPTIONS": "halt_on_error=1"})
    print('Passed 392 selector, reuse, allocation fallback and rotation cases (mock pool, ASan and UBSan)')

if __name__ == '__main__':
    with ZipFile('original.ipa') as ipa:
        verify_fex(ipa, Path('control/xtajit.dll').read_bytes(), Path('modified/xtajit.dll').read_bytes())
    test_logic()
