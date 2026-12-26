/* SPDX-License-Identifier: GPL-3.0-or-later
 * NFS World / Madeira Nightly 225. Keep the CPU copy of selected, small
 * managed textures across re-use. Charge live guest wrappers in 16 KiB
 * units. The host can independently retain copies without this hint. */
#ifndef NF_MIRROR_H
#define NF_MIRROR_H
#include <stdint.h>
#define NF5_BUDGET (112u*1024u*1024u)
#define NF5_MAX (192u*1024u)
struct nf5_tex {
    uint32_t mask, written, writing, charge, held;
};
struct nf5_stats {
    uint32_t enabled, frames, created, closing, guarded, first, limited, busy, failures;
    uint32_t again, tracked, tracked_slow;
};
extern volatile LONG nf5_total;

static inline void nf5_release(struct nf5_tex *t)
{
    if (t->held) {
        InterlockedExchangeAdd(&nf5_total,-(LONG)t->held);
        t->held=0;
    }
}

static inline int nf5_reserve(struct nf5_tex *t)
{
    LONG old;
    if (t->held) return 1;
    if (!t->charge || t->charge>NF5_MAX) return 0;
    do {
        old=InterlockedCompareExchange(&nf5_total,0,0);
        if ((uint32_t)old>NF5_BUDGET-t->charge) return 0;
    } while (InterlockedCompareExchange(&nf5_total,old+(LONG)t->charge,old)!=old);
    t->held=t->charge;
    return 1;
}

/* Source: MTLD3D9Device::CreateTexture and buildLevelsAndMirror. Limit
 * dimensions before the products; every accepted row is 4-byte aligned.
 * 0 means the full chain. No autogen, special usages or shared storage. */
static inline void nf5_init(struct nf5_tex *t,struct nf5_stats *s,
        uint32_t w,uint32_t h,uint32_t levels,uint32_t usage,uint32_t fmt,uint32_t pool)
{
    uint32_t hi, cap=0, bytes=0, block=0, i;
    if (!s || !s->enabled || t->mask || usage || pool!=D3DPOOL_MANAGED ||
        !w || !h || w>2048 || h>2048 || levels==1) return;
    if (fmt==D3DFMT_DXT1) block=8;
    else if (fmt==D3DFMT_DXT3 || fmt==D3DFMT_DXT5) block=16;
    else if (fmt!=D3DFMT_A8R8G8B8 && fmt!=D3DFMT_X8R8G8B8) return;
    for (hi=w>h?w:h;hi;hi>>=1) ++cap;
    if (!levels) levels=cap;
    if (levels<2 || levels>cap) return;
    for (i=0;i<levels;i++) {
        bytes+=block? ((w+3)/4)*((h+3)/4)*block : w*h*4;
        if (bytes>NF5_MAX) return;
        if (w>1) w>>=1;
        if (h>1) h>>=1;
    }
    t->mask=(1u<<levels)-1;
    t->charge=(bytes+16383u)&~16383u;
    ++s->created;
}
static inline uint32_t nf5_bit(const struct nf5_tex *t,unsigned level)
{
    return level<12 ? (1u<<level)&t->mask : 0;
}
static inline void nf5_locked(struct nf5_tex *t,struct nf5_stats *s,
        unsigned level,unsigned flags,int full,int slow)
{
    uint32_t bit=nf5_bit(t,level);
    if (!bit || !s || !s->enabled) return;
    t->writing&=~bit;
    if (!full || (flags&(D3DLOCK_READONLY|D3DLOCK_NO_DIRTY_UPDATE))) return;
    t->writing|=bit;
    ++s->tracked;
    if (slow) ++s->tracked_slow;
    if (t->held && (t->written&bit)) ++s->again;
}
#endif
