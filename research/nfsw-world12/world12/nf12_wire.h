/* SPDX-License-Identifier: GPL-3.0-or-later
 * Per-device, in-window extension at a fixed offset from the same
 * synchronous packet. Never use a guest-supplied pointer as scratch. */
#ifndef NF12_WIRE_H
#define NF12_WIRE_H
#include <stdint.h>
#include <stddef.h>
#define NF12_QUERY 0x43514e4644423031ull
#define NF12_ACK   0x43414e4644423031ull
#define NF12_STAMP 0x43434e4644423031ull
#define NF12_MARK  0x40000000u
#define NF12_AT 16640u
struct nf12_bank {
    uint32_t epoch[256];
    uint32_t data[256][4];
};
struct nf12_shadow {
    uint64_t magic, device;
    uint32_t checks,hits,vectors,last;
    struct nf12_bank bank[2];
};
_Static_assert(sizeof(struct nf12_shadow)==10272,"ARM12 state");
_Static_assert(offsetof(struct nf12_shadow,bank)==32,"ARM12 banks");
#endif
