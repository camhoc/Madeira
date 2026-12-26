/* SPDX-License-Identifier: GPL-3.0-or-later
 * The single active device owns its cache through nf6_close. Cache hits
 * never touch the queue, matching the original nf4_word_hit semantics.
 * A miss can append only from the registered thread to a ready queue.
 * All other cases continue through the complete original setter. */
#ifndef NF12_SCALAR_H
#define NF12_SCALAR_H
#if defined(__i386__) && defined(_WIN32)
#include <emmintrin.h>
__attribute__((always_inline))
int nf12_scalar(struct d3d9shim_device *dev, unsigned group,
                uint32_t slot, uint32_t state, uint32_t value)
{
    struct nf6_packet *p=&q6.p;
    struct nf4_cache *cache=q6.cache;
    if (!nf12_arm || q6.dev!=dev || !q6.on || !cache->enabled || cache->recording) return 0;
    struct nf4_word *cell;
    if (group==NF4_SAMPLER && slot<16)
        cell=state-1u<13 && state!=8?&cache->sampler[slot][state]:NULL;
    else cell=nf4_entry(cache,group,slot,state);
    if (!cell) return 0;
    if (cell->generation==cache->generation && cell->value==value) {
        ++*(volatile uint32_t*)&cache->checked;
        ++*(volatile uint32_t*)&cache->hits[group];
        return 1;
    }
    if (q6.busy || !q6.owner || q6.owner!=NF6_THREAD() ||
        p->count>=NF6_MAX || p->size>NF6_CAP-32u) return 0;
    uint32_t op=group==NF4_RENDER?80:group==NF4_SAMPLER?92:90;
    unsigned char *dst=p->data+p->size;
    __m128i id=_mm_loadl_epi64((const __m128i_u*)&p->device);
    __m128i hdr=_mm_unpacklo_epi64(_mm_set_epi32(0,0,32,op),id);
    _mm_storeu_si128((__m128i_u*)dst,hdr);
    uint32_t data[4]={group==NF4_RENDER?state:slot,group==NF4_RENDER?value:state,group==NF4_RENDER?0u:value,0};
    __builtin_memcpy(dst+16,data,16);
    p->size+=32;
    ++p->count;
    nf4_hit(cache,group,0);
    nf4_word_commit(cache,cell,value);
    return 1;
}
#endif
#endif
