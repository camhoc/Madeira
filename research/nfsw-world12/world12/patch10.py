#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Applies to the private 32-bit Madeira World fork after patch9.py."""
from pathlib import Path
import shutil
src=Path('src/dxmt/src/d3d9shim')
def sub(file,a,b):
    f=src/file
    s=f.read_text()
    if s.count(a)!=1: raise RuntimeError((file,a[:80],s.count(a)))
    f.write_text(s.replace(a,b))
main='d3d9shim_main.c'
custom='d3d9shim_custom.c'
obj='d3d9shim_object.h'
shutil.copyfile('nf10_timing.h',src/'nf10_timing.h')
sub(obj,'#include "nf_state.h"','''#include "nf_state.h"
#include "nf10_timing.h"
extern int nf10_cpu;
unsigned nf10_modes(void);''')
sub(obj, '    int            is_ex;\n};','''    int            is_ex;
    struct nf10_times nf_times;
};''')
sub(custom, 'static int64_t nf_now(void)', '''unsigned nf10_modes(void)
{
    if (!nf_is_game()) return 0;
    return 4u | (nf_option("MADEIRA_NFSW_CPU10") ? 1u : 0u)
              | (nf_option("MADEIRA_NFSW_TEX10") ? 2u : 0u);
}
static int64_t nf_now(void)''')
sub(main,'#include "nf6_guest.h"','''/* Set once on transport initialization, before handing out a device. */
__attribute__((used)) int nf10_cpu;
#define NF10_QUERY 0x41514e4644423031ull
#define NF10_ACK   0x41414e4644423031ull
#include "nf6_guest.h"''')
sub(main,'    params.native_hash = NF9_QUERY;', '''    unsigned modes=nf10_modes();
    params.native_hash = (modes&2) ? NF10_QUERY : NF9_QUERY;''')
sub(main,'    q6.negotiated = params.native_hash == NF9_ACK ? 3 : 0;', r'''    unsigned retained=(modes&2) && params.native_hash==NF10_ACK;
    q6.negotiated = (retained || params.native_hash == NF9_ACK) ? 3 : 0;
    nf10_cpu=(modes & 1u) && q6.negotiated==3;
    if (modes&4) {
        char line[160];
        snprintf(line,sizeof(line),"[nfsw-10] cpu=%u textures=%u requested=%u host=%u\n",
            (unsigned)nf10_cpu,retained,modes&3u,q6.negotiated);
        NF6_OUT(line);
    }''')
# Never elide the critical section itself. On the prepared path use an
# acquire read, no write. Initial publication remains a full InterlockedExchange.
sub(obj,'    if (InterlockedCompareExchange(state, 2, 2) == 2)','''    if (nf10_cpu ? __atomic_load_n(state,__ATOMIC_ACQUIRE)==2 :
                   InterlockedCompareExchange(state, 2, 2)==2)''')
# Use four real 16-byte reads, masking stream 0. No reads past stream 15.
# Test all 128 bits in the integer domain. No SSE4 or alignment assumptions.
sub('nf9_guest.h','''    for (unsigned j=1;j<D3D9_MAX_VERTEX_STREAMS;j++) {
        if (d->stream_buffers[j]) {++q6.g9.bind; return 0;}
    }''','''#if defined(__i386__) && defined(__SSE2__)
    if (nf10_cpu) {
        typedef unsigned int v4 __attribute__((vector_size(16)));
        _Static_assert(sizeof(d->stream_buffers)==64,"i386 D3D9 stream layout");
        v4 a,b,c,e;
        __builtin_memcpy(&a,d->stream_buffers,16);
        __builtin_memcpy(&b,d->stream_buffers+4,16);
        __builtin_memcpy(&c,d->stream_buffers+8,16);
        __builtin_memcpy(&e,d->stream_buffers+12,16);
        a[0]=0;
        v4 m=(a|b)|(c|e);
        if ((m[0]|m[1]|m[2]|m[3])!=0) {++q6.g9.bind; return 0;}
    } else
#endif
    for (unsigned j=1;j<D3D9_MAX_VERTEX_STREAMS;j++) {
        if (d->stream_buffers[j]) {++q6.g9.bind; return 0;}
    }''')
sub(custom,'''    if (end>t && c->clock_hz && (uint64_t)(end-t)<=60*c->clock_hz)
        nf4_lock_time(&c->locks,kind,(unsigned)((end-t)*1000000/c->clock_hz),flags&D3DLOCK_READONLY,full);''','''    if (end>t && c->clock_hz && (uint64_t)(end-t)<=60*c->clock_hz) {
        unsigned us=(unsigned)((end-t)*1000000/c->clock_hz);
        nf4_lock_time(&c->locks,kind,us,flags&D3DLOCK_READONLY,full);
        if (!kind && !dev->multithreaded)
            nf10_accumulate(&d3d9shim_extra(dev)->nf_times,us);
    }''')
sub(custom,'    ready=nf_push(&w,hz,start,end,sync,wait);',r'''    int64_t dt=end-w.last;
    ready=nf_push(&w,hz,start,end,sync,wait);
    struct d3d9shim_device *d=(struct d3d9shim_device *)chain;
    struct d3d9shim_device_extra *ex=d3d9shim_extra(d);
    if (ex && !d->multithreaded && ex->nf_cache.enabled) {
        struct nf10_times *u=&ex->nf_times;
        nf10_step(u,ready,dt,hz);
        if (ready>0) {
            char detail[256];
            snprintf(detail,sizeof(detail),
                "[nfsw-timing10] n=%u lockMs=%u lockMaxUs=%u lockFrames=%u over33=%u over33Lock=%u over20Lock=%u restUs=%u rest16=%u\n",
                u->n,(unsigned)(u->total/1000u),(unsigned)u->peak,u->locked,u->over33,u->both,
                u->over20_both,(unsigned)(u->rest/u->n),u->within60_rest);
            __wine_dbg_output(detail);
            *u=(struct nf10_times){0};
        }
    }''')
