/* SPDX-License-Identifier: GPL-3.0-or-later
 * Validate before dispatch. One shadow per negotiated 32-bit device.
 * Volatile loop used only for generation rollover, avoiding an external
 * bzero dependency in this small standalone receiver. */
#include "nf12_wire.h"
typedef uint32_t nf12_v __attribute__((vector_size(16)));
#define NF12_FORCE static inline __attribute__((always_inline))
#ifndef __clang__
/* GCC host differential tests. Clang lowers the builtin for ARM64. */
static inline unsigned nf12_any(nf12_v d) { return d[0]|d[1]|d[2]|d[3]; }
#else
#define nf12_any __builtin_reduce_max
#endif
NF12_FORCE nf12_v nf12_read(const void *src) {
    nf12_v v;
    __builtin_memcpy(&v,src,16);
    return v;
}
NF12_FORCE int nf12_filter(struct nf12_shadow *s, unsigned char *b, unsigned op, uint32_t idx, uint32_t n)
{
    uint32_t gen=word(b+20), ok=0;
    __builtin_memcpy(b+20,&ok,4);
    if (gen<s->last) {
        for (unsigned j=0;j<2;j++) {
            volatile uint32_t *p=s->bank[j].epoch;
            for (unsigned i=0;i<256;i++) p[i]=0;
        }
    }
    s->last=gen;
    struct nf12_bank *k=&s->bank[op==132];
    unsigned char *dst=(unsigned char*)&k->data[idx][0];
    const unsigned char *src=b+24;
    uint32_t *st=k->epoch+idx;
    s->checks++;
    s->vectors+=n;
    /* Overwrite only the local comparison cache. Accumulate any changed
       bit across the whole span in NEON, reducing to one branch at the end.
       A failed setter permanently stops batching for this device. */
    const nf12_v gen4={gen,gen,gen,gen};
    nf12_v d={0,0,0,0};
    for (;n>=4;n-=4,st+=4,src+=64,dst+=64) {
        d|=nf12_read(st)^gen4;
        __builtin_memcpy(st,&gen4,16);
        for (unsigned j=0;j<4;j++) {
            nf12_v v=nf12_read(src+16*j);
            d|=nf12_read(dst+16*j)^v;
            __builtin_memcpy(dst+16*j,&v,16);
        }
    }
    for (;n;n--,st++,src+=16,dst+=16) {
        nf12_v v=nf12_read(src);
        d[0]|=(*st^gen);
        *st=gen;
        d|=nf12_read(dst)^v;
        __builtin_memcpy(dst,&v,16);
    }
    if (nf12_any(d)) return 0;
    ++s->hits;
    return 1;
}
#undef NF12_FORCE
