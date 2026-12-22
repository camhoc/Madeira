/* SPDX-License-Identifier: GPL-3.0-or-later
 * NFS World, Native 4. Per-device mirror of successfully applied state.
 * No object references here: the binding acceptance bits are only valid
 * in combination with the existing guest shadow's private references.
 */
#ifndef NF_STATE_H
#define NF_STATE_H
#include <stdint.h>
#include <string.h>

enum { NF4_RENDER, NF4_SAMPLER, NF4_STAGE, NF4_VS, NF4_PS, NF4_TEX, NF4_SHADER, NF4_BUFFER, NF4_GROUPS };
enum { NF4_IB=16, NF4_VERTEX_SHADER=17, NF4_PIXEL_SHADER=18 };
struct nf4_word { uint32_t generation, value; };
struct nf4_regs { uint32_t data[256][4], generation[256]; };
struct nf4_lock_stats {
    uint32_t calls[3], us[3], slow, readonly_slow, full_slow, peak;
};
struct nf4_cache {
    struct nf4_lock_stats locks;
    uint64_t clock_hz;
    uint32_t enabled, recording, generation;
    uint32_t frames, checked, hits[NF4_GROUPS], clears, errors;
    uint32_t tex_known, bind_known;
    struct nf4_word render[256], sampler[20][14], stage[8][33];
    struct nf4_regs vs, ps;
};
static inline void nf4_lock_time(struct nf4_lock_stats *m, unsigned kind, unsigned us,
                                 unsigned readonly, unsigned full)
{
    if (kind>=3) return;
    ++m->calls[kind]; m->us[kind]+=us;
    if (us>m->peak) m->peak=us;
    if (us>=1000) {
        ++m->slow;
        if (readonly) ++m->readonly_slow;
        if (full) ++m->full_slow;
    }
}
static inline void nf4_clear(struct nf4_cache *c)
{
    c->bind_known=c->tex_known=0;
    ++c->clears;
    if (!++c->generation) {
        memset(c->render,0,sizeof(c->render));
        memset(c->sampler,0,sizeof(c->sampler));
        memset(c->stage,0,sizeof(c->stage));
        memset(c->vs.generation,0,sizeof(c->vs.generation));
        memset(c->ps.generation,0,sizeof(c->ps.generation));
        c->generation=1;
    }
}
static inline void nf4_init(struct nf4_cache *c, uint32_t enabled)
{
    memset(c,0,sizeof(*c));
    c->generation=1;
    c->enabled=enabled;
}
static inline void nf4_failure(struct nf4_cache *c)
{
    ++c->errors;
    nf4_clear(c);
}
static inline unsigned nf4_slot(unsigned s)
{
    return s<16?s:s>=257 && s<=260?s-241:20;
}
static inline struct nf4_word *nf4_entry(struct nf4_cache *c, unsigned group,
                                        unsigned slot, unsigned type)
{
    if (group==NF4_RENDER)
        return type>=7 && type<256?&c->render[type]:NULL;
    if (group==NF4_SAMPLER) {
        slot=nf4_slot(slot);
        /* MIPMAPLODBIAS also drives the FETCH4 latch. Always forward it. */
        return slot<20 && type && type<=13 && type!=8?&c->sampler[slot][type]:NULL;
    }
    return group==NF4_STAGE && slot<8 && type && type<=32 ? &c->stage[slot][type] : NULL;
}
static inline int nf4_hit(struct nf4_cache *c, unsigned group, int same)
{
    ++c->checked;
    if (same) ++c->hits[group];
    return same;
}
static inline int nf4_word_hit(struct nf4_cache *c, struct nf4_word *entry, unsigned group, uint32_t value)
{
    return nf4_hit(c,group,entry->generation==c->generation && entry->value==value);
}
static inline void nf4_word_commit(struct nf4_cache *c, struct nf4_word *entry,uint32_t value)
{
    entry->value=value; entry->generation=c->generation;
}
/* Cache short writes to the hardware float registers. Overlapping ranges
 * compare by register, never by address or just the first register. */
static inline int nf4_const_range(unsigned group,unsigned first,unsigned count,const void *p)
{
    unsigned cap=group==NF4_VS?256:224;
    return p && count && count<=32 && first<cap && count<=cap-first &&
        (uintptr_t)p<=UINTPTR_MAX-(count*16u-1u);
}
static inline int nf4_const_hit(struct nf4_cache *c, unsigned group, unsigned first,
                               unsigned count, const void *p)
{
    const unsigned char *src=(const unsigned char *)p;
    const struct nf4_regs *r=group==NF4_VS?&c->vs:&c->ps;
    unsigned i;
    for (i=0;i<count;++i)
        if (r->generation[first+i]!=c->generation ||
                __builtin_memcmp(r->data[first+i],src+16*i,16)!=0)
            return nf4_hit(c,group,0);
    return nf4_hit(c,group,1);
}
static inline void nf4_const_commit(struct nf4_cache *c, unsigned group,unsigned first,
                                   unsigned count, const void *p)
{
    struct nf4_regs *r=group==NF4_VS?&c->vs:&c->ps;
    const unsigned char *src=(const unsigned char *)p;
    unsigned i;
    for (i=0;i<count;++i) {
        __builtin_memcpy(r->data[first+i],src+16*i,16);
        r->generation[first+i]=c->generation;
    }
}
#endif
