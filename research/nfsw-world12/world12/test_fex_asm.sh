#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Compare the FEX native C++ emitter and the independent llvm-mingw assembler.
# The registers and state offset mirror a return probe captured in the device log.
# No ARM code is executed here.
set -euo pipefail
export W="$PWD"
cd "$W/src/FEX"
td=$(mktemp -d); trap 'rm -rf "$td"' EXIT
g++ -std=c++23 -O2 -Wno-attributes -IFEXCore/include -IFEXHeaderUtils -ICodeEmitter -IExternal/fmt/include -Ibuild-wow64/include -Ibuild-wow64/FEXCore -x c++ - -o "$td/emit" <<'CPP'
#include <CodeEmitter/Emitter.h>
#include <cstdio>
#include <cassert>
int main() {
 using namespace ARMEmitter;
 alignas(16) uint32_t code[16]{};
 Emitter e(reinterpret_cast<uint8_t*>(code),sizeof code);
 e.ldp<IndexType::OFFSET>(XReg::x2,XReg::x1,XReg::x28,160);
 e.and_(Size::i64Bit,Reg::r1,Reg::r1,Reg::r20,ShiftType::LSL,5);
 e.add(XReg::x2,XReg::x2,XReg::x1);
 e.ldr(XReg::x2,XReg::x28,160);
 e.ubfiz(Size::i64Bit,Reg::r1,Reg::r20,5,16);
 e.add(XReg::x2,XReg::x2,XReg::x1);
 assert(code[0]==0xa94a0782 && code[1]==0x8a141421 && code[2]==0x8b010042);
 for(int i=0;i<6;i++) printf("%08x\n",code[i]);
 assert(code[3]==0xf9405382 && code[4]==0xd37b3e81 && code[5]==0x8b010042);
 constexpr uint64_t setmask = (131072U/2 - 1U) * 32U;
 const uint32_t lsb = 64U - ((code[4] >> 16) & 63U);
 const uint32_t width = (code[4] >> 10 & 63U) + 1U;
 assert(lsb==5 && width==16);
 for(uint64_t hi : {0ULL, 1ULL, 0x7fffULL, 0xffffULL, 0xffffffffffffULL}) {
   for(uint64_t lo = 0; lo < 65536U; ++lo) {
     uint64_t rip = (hi<<16) | lo;
     uint64_t stock = (rip << 5) & setmask;
     uint64_t modified = (rip & ((1ULL << width) - 1ULL)) << lsb;
     assert(stock == modified);
   }
 }
}
CPP
"$td/emit" > "$td/generated"
"$W/llvm/bin/aarch64-w64-mingw32-clang" -x assembler -c - -o "$td/reference.o" <<'ASM'
.text
ldp x2,x1,[x28,#160]
and x1,x1,x20,lsl #5
add x2,x2,x1
ldr x2,[x28,#160]
ubfiz x1,x20,#5,#16
add x2,x2,x1
ASM
"$W/llvm/bin/llvm-objdump" -d "$td/reference.o" | awk '$1 ~ /^[a-f0-9]+:$/ { print $2 }' > "$td/reference"
cmp "$td/reference" "$td/generated"
echo 'Verified 327680 offsets and independently assembled both probe sequences'
