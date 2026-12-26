/* SPDX-License-Identifier: GPL-3.0-or-later
 * Bound overhead to one sparse sample per ~128 packet dispatches. Timing
 * is independent of the cache toggle. Direct, non-packet calls are excluded.
 * A back-to-back clock read estimates the measurement baseline. */
#ifndef NF12_TIMING_H
#define NF12_TIMING_H
#include <stdint.h>
struct nf12_sample {
    uint32_t samples, calls;
    uint64_t raw, tick, worst;
};
static struct nf12_sample s12;
static uint32_t dice12=0x9e3779b9u;
static int sampling12;
static inline int nf12_pick(void) {
    if (!sampling12) return 0;
    ++s12.calls;
    dice12=dice12*1664525u+1013904223u;
    return (dice12>>25)==0;
}
static inline void nf12_account(int64_t a,int64_t b,int64_t c) {
    if (a<=0 || b<a || c<b) return;
    uint64_t cost=(uint64_t)(c-b);
    ++s12.samples;
    s12.raw+=cost;
    s12.tick+=(uint64_t)(b-a);
    if (s12.worst<cost) s12.worst=cost;
}
static inline uint32_t nf12_us(uint64_t ticks,uint64_t hz) {
    if (!hz || ticks>UINT64_MAX/1000000u) return 0;
    uint64_t us=ticks*1000000u/hz;
    return us>UINT32_MAX?UINT32_MAX:(uint32_t)us;
}
#ifndef NF12_TEST
static __attribute__((noinline)) int32_t nf12_sample_dispatch(struct nf6_packet *p)
{
    LARGE_INTEGER a={0},b={0},c={0};
    int ok=QueryPerformanceCounter(&a);
    ok&=!!QueryPerformanceCounter(&b);
    int32_t rc=__wine_unix_call_dispatcher(__wine_unixlib_handle,D3D9OP_init,p);
    if (QueryPerformanceCounter(&c) && ok)
        nf12_account(a.QuadPart,b.QuadPart,c.QuadPart);
    return rc;
}
static inline int32_t nf12_dispatch(struct nf6_packet *p)
{
    if (__builtin_expect(nf12_pick(),0)) return nf12_sample_dispatch(p);
    return __wine_unix_call_dispatcher(__wine_unixlib_handle,D3D9OP_init,p);
}
void nf12_frame(struct d3d9shim_device *d,int ready,unsigned n,int64_t hz)
{
    if (!ready || d!=q6.dev) return;
    if (ready>0 && sampling12 && s12.calls) {
        char line[230];
        snprintf(line,sizeof(line),"[nfsw-dispatch12] n=%u calls=%u samples=%u rawUs=%u clockUs=%u peakUs=%u\n",
                 n,s12.calls,s12.samples,nf12_us(s12.raw,hz),nf12_us(s12.tick,hz),nf12_us(s12.worst,hz));
        NF6_OUT(line);
    }
    s12=(struct nf12_sample){0};
    sampling12=q6.on && !d->multithreaded && hz>0 && nf12_measure;
}
#endif
#endif
