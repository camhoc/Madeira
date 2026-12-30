/* SPDX-License-Identifier: GPL-3.0-or-later
 * One bounded copy into the device packet. The caller has validated the
 * source range, count, device cache, generation and state block flags.
 * No external pointers survive this method. The native receiver owns
 * comparisons and epoch updates, in the same order as the draws.
 */
#ifndef NF12_GUEST_H
#define NF12_GUEST_H
#include <emmintrin.h>

static __attribute__((noinline)) int nf12_space(void)
{
    return !nf6_drain(NULL) && q6.on && !q6.busy &&
        q6.owner==NF6_THREAD() && q6.cache->enabled && !q6.cache->recording;
}
__attribute__((always_inline))
int nf12_queue(struct d3d9shim_device *dev, 
               unsigned op, unsigned reg, unsigned count, const void *data)
{
    struct nf6_packet *p=&q6.p;
    struct nf4_cache *cache=q6.cache;
    if (!nf12_arm || q6.dev!=dev || !q6.on || q6.busy ||
        !cache->enabled || cache->recording ||
        !nf4_const_range(op==117?NF4_VS:NF4_PS,reg,count,data)) return 0;
    unsigned len=32u+16u*count;
    if (!cache->generation) return 0;
    void *tid=NF6_THREAD();
    if (q6.owner!=tid) {
        if (q6.owner || !tid) return 0;
        q6.owner=tid;
    }
    if ((p->count>=NF6_MAX || p->size>NF6_CAP-len) && !nf12_space()) return -1;
    unsigned char *b=p->data+p->size;
    unsigned char *dst=b+32;
    const unsigned char *src=data;
    uint32_t hdr[8]={op|NF12_MARK,len,0,0,
        reg,(uint32_t)(uintptr_t)dst,count,cache->generation};
    __builtin_memcpy(hdr+2,&p->device,8);
    __builtin_memcpy(b,hdr,32);
#pragma clang loop unroll(disable)
    while (count>=4) {
        __builtin_memcpy(dst,src,64);
        count-=4; src+=64; dst+=64;
    }
    if (count&2) {
        __builtin_memcpy(dst,src,32);
        src+=32; dst+=32;
    }
    if (count&1) __builtin_memcpy(dst,src,16);
    p->size+=len;
    ++p->count;
    return 1;
}
#endif
