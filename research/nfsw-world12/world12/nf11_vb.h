/* SPDX-License-Identifier: GPL-3.0-or-later
 * Private DXMT 225 x86 shim. Collapse consecutive writes to the same
 * persistent mirror while only synchronous Stream8 consumes the data.
 * A pending Unlock never crosses an ordinary dispatch or a Batch6 draw.
 * No allocation or retained guest object reference. */
#ifndef NF11_VB_H
#define NF11_VB_H
_Static_assert(D3D9OP_VertexBuffer9_Lock==275 && D3D9OP_VertexBuffer9_Unlock==276,
               "Unexpected buffer slots");
static struct {
    unsigned on, open, pending, attempts, hits, deferred, closed, errors;
    void *owner;
    uint64_t vb;
    uint32_t base;
} v11;

__attribute__((used,noinline))
int nf11_flush(void)
{
    /* A logical Lock is still active: leave it to its real Unlock. */
    v11.open=0;
    if (!v11.pending) return 0;
    v11.pending=0;
    struct d3d9_VertexBuffer9_Unlock_params p={0};
    p.self=v11.vb;
    p.ret=E_FAIL;
    LONG rc=__wine_unix_call_dispatcher(__wine_unixlib_handle,D3D9OP_VertexBuffer9_Unlock,&p);
    ++q6.stats.direct;
    ++v11.closed;
    if (rc || (HRESULT)p.ret!=D3D_OK) {
        v11.on=0;
        ++v11.errors;
        NF6_OUT("[nfsw-vb11] disabled after native Unlock failure\n");
        return 1;
    }
    return 0;
}

__attribute__((used,noinline))
void nf11_open(unsigned enable)
{
    int bad=nf11_flush();
    memset(&v11,0,sizeof(v11));
    v11.on=!bad && enable && q6.on && q6.stream8 && q6.negotiated==3;
    NF6_OUT(v11.on ? "[nfsw-vb11] enabled=1\n":"[nfsw-vb11] enabled=0\n");
}

static inline int nf11_ok(struct d3d9shim_device *d,struct d3d9shim_impl *b,uint64_t vb)
{
    return v11.on && vb && q6.on && q6.dev==d && !d->multithreaded &&
        !q6.busy && !q6.pending9 && q6.stream8 && q6.cache && q6.cache->enabled &&
        !q6.cache->recording && q6.owner && q6.owner==NF6_THREAD() &&
        b->nf_size==768u*1024u && b->nf_dirty && b->nf_base>=65536 &&
        b->nf_base<=UINT32_MAX-b->nf_size;
}

static inline int nf11_write(struct d3d9shim_impl *b,uint32_t off,uint32_t size,uint32_t flags)
{
    return off<b->nf_size && size<=b->nf_size-off &&
        (flags==0 || flags==0x1000u || flags==0x2000u);
}

int nf11_reuse(struct d3d9shim_device *d,struct d3d9shim_impl *b,uint64_t vb,
               uint32_t off,uint32_t size,uint32_t flags)
{
    if (!v11.on) return 0;
    ++v11.attempts;
    if (!v11.pending || v11.vb!=vb || v11.base!=b->nf_base || b->nf_locks ||
        v11.owner!=q6.owner || !nf11_ok(d,b,vb) || !nf11_write(b,off,size,flags)) return 0;
    v11.pending=0;
    v11.open=1;
    ++v11.hits;
    return 1;
}

void nf11_note(struct d3d9shim_device *d,struct d3d9shim_impl *b,uint64_t vb,
               uint32_t off,uint32_t size,uint32_t flags)
{
    if (v11.pending || b->nf_locks!=1 || !nf11_ok(d,b,vb) || !nf11_write(b,off,size,flags)) return;
    v11.open=1;
    v11.owner=q6.owner;
    v11.vb=vb;
    v11.base=b->nf_base;
}

int nf11_defer(struct d3d9shim_device *d,struct d3d9shim_impl *b,uint64_t vb)
{
    if (!v11.open || v11.pending || v11.vb!=vb || v11.base!=b->nf_base ||
        b->nf_locks!=1 || v11.owner!=q6.owner || !nf11_ok(d,b,vb)) return 0;
    v11.open=0;
    v11.pending=1;
    ++v11.deferred;
    return 1;
}
#endif
