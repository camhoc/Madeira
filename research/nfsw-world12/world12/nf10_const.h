/* SPDX-License-Identifier: GPL-3.0-or-later
 * NFS World i386. The caller has already checked the complete float
 * register range, source span, device cache and state-block conditions.
 * On a miss copy bytes directly into the queue and cache together.
 * No comparison or arithmetic uses float semantics. */
#ifndef NF10_CONST_H
#define NF10_CONST_H
#if defined(__i386__) && defined(_WIN32)
#include <emmintrin.h>

#if !defined(NF10_APPEND)
static __attribute__((always_inline)) inline int
nf10_same(const uint32_t *epoch, uint32_t gen, const unsigned char *old,
          const unsigned char *src, unsigned count)
{
    while (count>=4) {
        __m128i diff=_mm_xor_si128(_mm_loadu_si128((const __m128i_u*)epoch),
                                  _mm_set1_epi32((int)gen));
        for (unsigned j=0;j<4;++j)
            diff=_mm_or_si128(diff,_mm_xor_si128(
                _mm_loadu_si128((const __m128i_u*)(old+16*j)),
                _mm_loadu_si128((const __m128i_u*)(src+16*j))));
        if (_mm_movemask_epi8(_mm_cmpeq_epi8(diff,_mm_setzero_si128()))!=65535)
            return 0;
        count-=4; epoch+=4; src+=64; old+=64;
    }
    for (unsigned i=0;i<count;++i)
        if (epoch[i]!=gen || __builtin_memcmp(old+16*i,src+16*i,16)!=0)
            return 0;
    return 1;
}

static __attribute__((always_inline)) inline int
nf10_match(struct nf4_cache *cache, unsigned group, unsigned first,
           unsigned count, const void *source)
{
    if (count < 4)
        return nf4_const_hit(cache,group,first,count,source);
    struct nf4_regs *r=group==NF4_VS?&cache->vs:&cache->ps;
    return nf4_hit(cache,group,nf10_same(r->generation+first,cache->generation,
                   (const unsigned char *)r->data+first*16u,source,count));
}
#else
__attribute__((always_inline)) int
nf10_constants(struct d3d9shim_device *dev, struct nf4_cache *cache,
               unsigned group, unsigned first, unsigned count, const void *source)
{
    struct nf6_packet *p=&q6.p;
    const unsigned len=32u+16u*count;
    /* The usual path owns thread selection, negotiation, queue drains,
     * synchronous HRESULTs and error recovery. Only touch a queue we can
     * append to without calling any external function. */
    if (!q6.on || q6.dev!=dev || q6.busy || q6.cache!=cache ||
        q6.owner!=NF6_THREAD() || !q6.owner ||
        p->count>=NF6_MAX || p->size>NF6_CAP-len) return 0;
    struct nf4_regs *r=group==NF4_VS?&cache->vs:&cache->ps;
    unsigned char *old=(unsigned char *)r->data+16u*first;
    uint32_t *epoch=r->generation+first;
    const unsigned char *src=source;
    uint32_t gen=cache->generation;

    unsigned char *record=p->data+p->size, *dst=record+32;
    uint32_t hdr[8]={group==NF4_VS?117u:132u,len,(uint32_t)p->device,
                      (uint32_t)(p->device>>32),first,(uint32_t)(uintptr_t)dst,count,0};
    __builtin_memcpy(record,hdr,sizeof(hdr));
    while (count>=4) {
        for (unsigned j=0;j<4;++j) {
            __m128i v=_mm_loadu_si128((const __m128i_u*)(src+16*j));
            _mm_storeu_si128((__m128i_u*)(old+16*j),v);
            _mm_storeu_si128((__m128i_u*)(dst+16*j),v);
        }
        _mm_storeu_si128((__m128i_u*)epoch,_mm_set1_epi32((int)gen));
        count-=4; epoch+=4; src+=64; old+=64; dst+=64;
    }
    for (unsigned i=0;i<count;++i) {
        __m128i v=_mm_loadu_si128((const __m128i_u*)(src+16*i));
        _mm_storeu_si128((__m128i_u*)(old+16*i),v);
        _mm_storeu_si128((__m128i_u*)(dst+16*i),v);
        epoch[i]=gen;
    }
    p->size+=len;
    ++p->count;
    return 1;
}
#endif
#endif
#endif
