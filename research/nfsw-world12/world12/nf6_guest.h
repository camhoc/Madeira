/* SPDX-License-Identifier: GPL-3.0-or-later
 * One serialized non-Ex device in nfsw.exe only. The device's existing
 * state shadow retains resources. No draw or pointer escapes its call.
 * The guest's normal dispatcher is the barrier for any other method. */
#ifndef NF6_GUEST_H
#define NF6_GUEST_H
#include "wire.h"
#define NF_ABI(name,id,sz,ret_at,k) \
 _Static_assert(D3D9OP_Device9Ex_##name==id && \
 sizeof(struct d3d9_Device9Ex_##name##_params)==sz && \
 offsetof(struct d3d9_Device9Ex_##name##_params,ret)==ret_at,"Native6 " #name);
NF6_OPS(NF_ABI)
#undef NF_ABI
_Static_assert(D3D9SHIM_API_HASH==NF6_API && D3D9SHIM_OP_COUNT==324,"Expected DXMT 225");
struct nf6_stats { uint32_t direct, packets, ops, peak, draws, bytes, frames; };
struct nf6_context {
    struct nf6_packet p;
    struct nf6_stats stats;
    struct d3d9shim_device *dev;
    struct nf4_cache *cache;
    void *owner;
    unsigned busy, on, errors, negotiated;
};
static struct nf6_context q6 __attribute__((aligned(16)));
#ifndef NF6_THREAD
#define NF6_THREAD() ((void *)NtCurrentTeb())
#endif
#ifndef NF6_OUT
__declspec(dllimport) int __cdecl __wine_dbg_output(const char *text);
#define NF6_OUT(msg) __wine_dbg_output(msg)
#endif
static void nf6_stop(unsigned op, int32_t reason)
{
    char line[196];
    q6.on=0;
    ++q6.errors;
    if (q6.cache) {
        nf4_failure(q6.cache);
        q6.cache->enabled=0;
        D3D9SHIM_IMPL(q6.dev)->extra->nf_s.mode=0;
    }
    snprintf(line,sizeof(line),"[nfsw-batch] disabled op=%u status=%08x done=%u/%u firstError=%u\n",
             op,(unsigned)reason,q6.p.done,q6.p.count,q6.p.error);
    NF6_OUT(line);
}
/* Synchronous packet. No normal arena-exhaustion retry on this call:
 * any prefix may already have executed. Successful draws return their
 * exact synchronous HRESULT. Late state errors end the experiment. */
static int nf6_drain(const void *draw)
{
    struct nf6_packet *p=&q6.p;
    uint32_t n=p->count;
    if (!n || q6.busy) return 0;
    q6.busy=1;
    p->done=p->seal=p->error=p->fail_op=0;
    p->hr=p->rc=0;
    int32_t rc=__wine_unix_call_dispatcher(__wine_unixlib_handle,D3D9OP_init,p);
    ++q6.stats.packets;
    q6.stats.ops+=p->done;
    q6.stats.bytes+=p->size;
    if (n>q6.stats.peak) q6.stats.peak=n;
    int failed=rc || p->seal!=NF6_SEAL || p->done!=n || p->error;
    if (failed) {
        int32_t why=rc?rc:p->rc?p->rc:p->hr?p->hr:NF6_BAD;
        nf6_stop(p->fail_op,why);
    }
    p->size=p->count=0;
    q6.busy=0;
    if (draw && !rc && p->seal==NF6_SEAL && p->done==n && !p->rc &&
        (!p->error || p->error==n)) {
        return 0;
    }
    return failed;
}
void nf6_open(struct d3d9shim_device *dev,struct nf4_cache *cache,unsigned enable)
{
    if (q6.dev && q6.dev!=dev) {
        nf6_drain(NULL);
        q6.on=0;
        return;
    }
    unsigned negotiated=q6.negotiated;
    memset(&q6,0,sizeof(q6));
    q6.negotiated=negotiated;
    q6.dev=dev;
    q6.cache=cache;
    q6.p.magic=NF6_PACKET;
    q6.p.device=dev->hdr.native;
    q6.on=negotiated && enable && cache && cache->enabled && !!q6.p.device;
    char line[132];
    snprintf(line,sizeof(line),"[nfsw-batch] host=%u enabled=%u protocol=1 commands=%u bytes=%u\n",
             negotiated,q6.on,NF6_MAX,NF6_CAP);
    NF6_OUT(line);
}
void nf6_close(struct d3d9shim_device *dev)
{
    if (q6.dev!=dev) return;
    nf6_drain(NULL);
    q6.on=0; q6.dev=NULL; q6.cache=NULL; q6.owner=NULL;
}
void nf6_report(struct d3d9shim_device *dev)
{
    struct nf6_stats *s=&q6.stats;
    if (q6.dev!=dev || ++s->frames!=120) return;
    char line[256];
    snprintf(line,sizeof(line),"[nfsw-batch] frames=120 enabled=%u direct=%u packets=%u ops=%u saved=%u peak=%u draws=%u KiB=%u errors=%u\n",
        q6.on,s->direct,s->packets,s->ops,s->ops>s->packets?s->ops-s->packets:0,
        s->peak,s->draws,s->bytes/1024,q6.errors);
    NF6_OUT(line);
    memset(s,0,sizeof(*s));
}
/* Called before a real non-batched operation, including resource release,
 * temporary stream binds, reset, locks, GetData, state blocks and Present. */
static inline void nf6_direct(void)
{
    if (q6.dev && !q6.busy) {
        if (q6.p.count) nf6_drain(NULL);
        ++q6.stats.direct;
    }
}
/* Returns -1 for synchronous fallback, 0 for handled, 1 for failed.
 * No indirect arguments except a private copy of each float array.
 * No heap, callbacks or clock reads on append. */
#if defined(__clang__)
__attribute__((always_inline))
#endif
int nf6_record_call(struct d3d9shim_device *dev, unsigned op,void *block,
                    unsigned size, unsigned ret_offset,unsigned kind)
{
    struct nf6_packet *p=&q6.p;
    if (!q6.on || q6.dev!=dev || q6.busy || q6.cache->recording) return -1;
    if (kind==1 && !p->count) return -1;
    void *tid=NF6_THREAD();
    if (q6.owner!=tid) {
        if (q6.owner) {
            nf6_drain(NULL);
            q6.on=0;
            NF6_OUT("[nfsw-batch] thread changed, remaining calls synchronous\n");
            return -1;
        }
        q6.owner=tid;
    }
    uint32_t len=size+8;
    uint32_t count=0;
    const unsigned char *source=NULL;
    if (kind>1) {
        uint32_t reg,ptr;
        memcpy(&reg,(unsigned char*)block+8,4);
        memcpy(&ptr,(unsigned char*)block+12,4);
        memcpy(&count,(unsigned char*)block+16,4);
        if (!ptr || !count || count>32 || reg>kind-count ||
            ptr>0xffffffffu-(16*count-1)) return -1;
        len+=16*count;
        source=(const unsigned char*)(uintptr_t)ptr;
    }
    if (p->count==NF6_MAX || p->size>NF6_CAP-len) {
        if (nf6_drain(NULL) || kind==1) return -1;
    }
    unsigned char *b=p->data+p->size+8;
    memcpy(b-8,&op,4); memcpy(b-4,&len,4);
    memcpy(b,block,size);
    if (kind>1) {
        uint32_t ptr=(uint32_t)(uintptr_t)(b+size);
        /* Short writes are common. Keep the 16-byte copy local in the
           guest instead of calling the Windows C runtime per write. */
        for (unsigned i=0;i<count;i++)
            __builtin_memcpy(b+size+16*i,source+16*i,16);
        memcpy(b+12,&ptr,4);
    }
    p->size+=len;
    ++p->count;
    int32_t result=0;
    if (kind==1) {
        ++q6.stats.draws;
        if (nf6_drain(b+ret_offset)) return 1;
        memcpy(&result,b+ret_offset,4);
    }
    memcpy((unsigned char*)block+ret_offset,&result,4);
    return 0;
}
#endif
