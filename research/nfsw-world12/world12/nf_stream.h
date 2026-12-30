/* SPDX-License-Identifier: GPL-3.0-or-later
 * Madeira World Native 3, 32-bit NFS World, DXMT native Nightly 225.
 * Use the existing upload ring for small transient draws, never for a
 * guessed memory range. This depends on the stable guest mirror in this
 * specific native DXMT implementation, not a general D3D9 guarantee.
 */
#pragma once
#include "nf_span.h"

#define NF_TARGET_SIZE (768u * 1024u)
#define NF_VERTEX_KNOWN 1u
#define NF_INDEX_KNOWN  2u
#define NF_DECL_KNOWN   4u

/* A declaration must fetch entirely within one record in stream zero. */
static unsigned nf_decl_width(const D3DVERTEXELEMENT9 *el)
{
    static const unsigned char sizes[] = {4,8,12,16,4,4,4,8,4,4,8,4,8,4,4,4,8};
    unsigned i, extent=0;
    if (!el) return 0;
    for (i=0;i<64;i++,el++) {
        unsigned end;
        if (el->Stream==0xff) return extent;
        if (el->Stream || el->Type>=sizeof(sizes) || el->Method!=0) return 0;
        end=el->Offset+sizes[el->Type];
        if (end>extent) extent=end;
    }
    return 0;
}

/* DXMT d3d9_fvf.cpp: accept only packed XYZ/XYZRHW with optional
 * normal, point size, colours and default 2D texture coordinates. */
static unsigned nf_fvf_width(uint32_t fvf)
{
    unsigned pos=fvf&14u, tex=(fvf>>8)&15u;
    if ((fvf&~0xffeu) || (pos!=2 && pos!=4) || tex>8) return 0;
    return (pos==2?12u:16u)+((fvf&16)?12u:0u)+((fvf&32)?4u:0u)+
           ((fvf&64)?4u:0u)+((fvf&128)?4u:0u)+8u*tex;
}

static void nf_frequency(struct nf_stream_state *s, unsigned slot, uint32_t setting)
{
    if (slot<D3D9_MAX_VERTEX_STREAMS) {
        uint32_t bit=1u<<slot;
        if (setting!=1) s->freq_seen|=bit;
        if (!s->recording)
            s->freq_bad=setting==1?s->freq_bad&~bit:s->freq_bad|bit;
    }
}

/* In this native runtime a write marks the whole persistent mirror dirty.
 * A Lock interval may be smaller than the data the game actually writes.
 * Only use the pointer to locate the mirror. Bounds come from the draw. */
static void nf_note_lock(struct d3d9shim_impl *b, uint32_t data, uint32_t offset)
{
    uint32_t base;
    if (!b->nf_size) return;
    if (offset >= b->nf_size || data <= offset) {
        b->nf_size=0;
        return;
    }
    base=data-offset;
    if (base<65536 || base>UINT32_MAX-b->nf_size || (b->nf_base && b->nf_base!=base)) {
        b->nf_size=0;
        return;
    }
    b->nf_base=base;
    b->nf_dirty=1;
    b->nf_locks++;
}

static HRESULT nf_stream_bind(struct d3d9shim_device *dev, uint64_t vb, uint32_t offset, uint32_t stride)
{
    struct d3d9_Device9Ex_SetStreamSource_params p={0};
    p.self=dev->hdr.native;
    p.buffer=vb;
    p.offset=offset;
    p.stride=stride;
    p.ret=E_FAIL;
    if (d3d9shim_native_call(D3D9OP_Device9Ex_SetStreamSource,&p,sizeof(p)))
        return E_FAIL;
    return (HRESULT)p.ret;
}

static HRESULT nf_index_bind(struct d3d9shim_device *dev, uint64_t ib)
{
    struct d3d9_Device9Ex_SetIndices_params p={0};
    p.self=dev->hdr.native;
    p.buffer=ib;
    p.ret=E_FAIL;
    if (d3d9shim_native_call(D3D9OP_Device9Ex_SetIndices,&p,sizeof(p)))
        return E_FAIL;
    return (HRESULT)p.ret;
}

/* 0 asks the caller to use the original draw. 1 means the operation has
 * completed (including any error). Never retry a possibly submitted draw.
 * State mutations are native-only, under the same device lock as the
 * generated binding thunks. The guest shadow retains the original objects. */
static int nf_stream_draw(struct d3d9shim_device *dev, struct nf_stream_state *s,
                          unsigned topology, unsigned primitives, int64_t base,
                          unsigned start_idx, int indexed, HRESULT *result)
{
    struct d3d9shim_object *v=dev->stream_buffers[0], *ib=NULL;
    struct d3d9shim_impl *vb, *idx=NULL;
    unsigned required=NF_VERTEX_KNOWN|NF_DECL_KNOWN, width=0, i, data, extent;
    unsigned stride=dev->stream_strides[0], offset=dev->stream_offsets[0];
    struct nf_span span;
    HRESULT hr, vb_restore, ib_restore=D3D_OK;
    int crossed;

    if (!s->mode || !v || v->kind!=D3D9SHIM_KIND_VERTEXBUFFER) return 0;
    vb=D3D9SHIM_IMPL(v);
    if (vb->nf_size!=NF_TARGET_SIZE || !vb->nf_dirty || !vb->nf_base) return 0;
    s->candidate++;
    if (indexed) required|=NF_INDEX_KNOWN;
    extent=s->fvf_width;
    if (dev->vertex_declaration && dev->vertex_declaration->kind==D3D9SHIM_KIND_VERTEXDECL)
        extent=D3D9SHIM_IMPL(dev->vertex_declaration)->nf_extent;
    if (s->recording || s->busy || s->freq_bad || (s->known&required)!=required ||
            !extent || extent>stride) {
        s->state_skip++; return 0;
    }
    for (i=1;i<D3D9_MAX_VERTEX_STREAMS;i++)
        if (dev->stream_buffers[i]) {s->state_skip++;return 0;}
    if (indexed) {
        ib=dev->index_buffer;
        if (s->mode<2 || !ib || ib->kind!=D3D9SHIM_KIND_INDEXBUFFER) {
            s->index_skip++; return 0;
        }
        idx=D3D9SHIM_IMPL(ib);
        width=idx->nf_format==D3DFMT_INDEX16?2:idx->nf_format==D3DFMT_INDEX32?4:0;
        if (!width || !idx->nf_size || !idx->nf_base) {
            s->index_skip++; return 0;
        }
    }
    if (!nf_span_build(&span,s->scratch,vb->nf_size,offset,stride,topology,primitives,base,
            idx ? (const void *)(uintptr_t)idx->nf_base : NULL,idx?idx->nf_size:0,start_idx,width)) {
        s->range_skip++; return 0;
    }
    data=vb->nf_base+span.start;
    s->busy=1;
    /* BuildDrawCapture refreshes every bound dirty VB, even for UP.
     * Detach first. The default index-range path ignores the empty IB
     * request issued by UP. Indexed UP clears the IB on return. */
    hr=nf_stream_bind(dev,0,0,0);
    if (FAILED(hr)) {
        s->errors++; s->mode=0; s->busy=0;
        if (FAILED(nf_stream_bind(dev,v->native,offset,stride))) {
            *result=E_FAIL; return 1;
        }
        return 0;
    }
    if (!indexed) {
        struct d3d9_Device9Ex_DrawPrimitiveUP_params u={0};
        u.self=dev->hdr.native;
        u.primitive_type=topology;
        u.primitive_count=primitives;
        u.stride=stride;
        u.data=data;
        u.ret=E_FAIL;
        crossed=d3d9shim_native_call(D3D9OP_Device9Ex_DrawPrimitiveUP,&u,sizeof(u));
        hr=crossed?E_FAIL:(HRESULT)u.ret;
    } else {
        struct d3d9_Device9Ex_DrawIndexedPrimitiveUP_params u={0};
        u.self=dev->hdr.native;
        u.primitive_type=topology;
        u.primitive_count=primitives;
        u.stride=stride;
        u.vertex_count=span.vertices;
        u.data=data;
        u.index_data=(uint32_t)(uintptr_t)span.indices;
        u.index_format=idx->nf_format;
        u.ret=E_FAIL;
        crossed=d3d9shim_native_call(D3D9OP_Device9Ex_DrawIndexedPrimitiveUP,&u,sizeof(u));
        hr=crossed?E_FAIL:(HRESULT)u.ret;
        ib_restore=nf_index_bind(dev,ib->native);
    }
    vb_restore=nf_stream_bind(dev,v->native,offset,stride);
    s->busy=0;
    if (FAILED(vb_restore) || FAILED(ib_restore) || FAILED(hr)) {
        s->mode=0; s->errors++; s->known=0;
        *result=FAILED(vb_restore)?vb_restore:FAILED(ib_restore)?ib_restore:hr;
        return 1;
    }
    if (indexed) s->dip++; else s->dp++;
    s->bytes+=span.bytes+span.count*width;
    *result=hr;
    return 1;
}

/* A successful ordinary draw refreshed this buffer on the host. A buffer
 * still write-locked at draw time may change again before its next draw. */
static void nf_original_draw(struct d3d9shim_device *dev, struct nf_stream_state *s)
{
    struct d3d9shim_object *v=dev->stream_buffers[0];
    if (v && (s->known&NF_VERTEX_KNOWN) && !s->recording) {
        struct d3d9shim_impl *vb=D3D9SHIM_IMPL(v);
        if (!vb->nf_locks) vb->nf_dirty=0;
    }
}
