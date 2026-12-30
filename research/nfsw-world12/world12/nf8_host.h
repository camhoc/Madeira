/* SPDX-License-Identifier: GPL-3.0-or-later
 * Madeira 225 WoW64. Parameter blocks live on this native stack only for
 * the duration of a call. DXMT widens the two explicit guest pointers
 * (data and index_data) and checks their ranges through D3D9_IN_WINDOW.
 * Neither a temporary parameter block nor a guest pointer is retained.
 */
#ifndef NF8_HOST_H
#define NF8_HOST_H
#define NF8_INLINE static inline __attribute__((always_inline))
#define NF8_EFAIL ((int32_t)0x80004005u)
extern int32_t _d3d9_Device9Ex_DrawPrimitiveUP(void *);
extern int32_t _d3d9_Device9Ex_DrawIndexedPrimitiveUP(void *);

/* Layout from d3d9shim_ops.h, validated on both sides of the bridge. */
struct nf8_vb_args {
    uint64_t self, buffer;
    uint32_t stream_idx, offset, stride;
    int32_t ret;
};
struct nf8_ib_args {
    uint64_t self, buffer;
    int32_t ret;
    uint32_t pad;
};
struct nf8_up_args {
    uint64_t self;
    uint32_t topology, primitives, data, stride;
    int32_t ret;
    uint32_t pad;
};
struct nf8_iup_args {
    uint64_t self;
    uint32_t topology, min_vertex, vertices, primitives;
    uint32_t index_data, index_format, data, stride;
    int32_t ret;
    uint32_t pad;
};
#define NF8_ASSERT(type,len,offset) \
    _Static_assert(sizeof(struct type)==len && offsetof(struct type,ret)==offset, #type)
NF8_ASSERT(nf8_vb_args,32,28);
NF8_ASSERT(nf8_ib_args,24,16);
NF8_ASSERT(nf8_up_args,32,24);
NF8_ASSERT(nf8_iup_args,48,40);
NF8_ASSERT(nf8_stream,64,56);
#undef NF8_ASSERT

/* Recheck the transport bounds, without rescanning the original index
 * array. nf_span_build already checked the full index range and rebased
 * the indices before the host was called. */
NF8_INLINE int nf8_valid(const struct nf8_stream *s) {
    uint32_t count=s->primitives;
    if (!s->vb || !count || count>16384u || !s->vertices || s->vertices>16384u ||
        s->stride<4 || s->stride>256 || ((s->stride|s->offset)&3u)) return 0;
    switch(s->topology) {
        case 1:break;
        case 2:count*=2;break;
        case 3:count++;break;
        case 4:count*=3;break;
        case 5:count+=2;break;
        default:return 0;
    }
    uint32_t vbytes=s->vertices*s->stride;
    if (count>16384u || vbytes>65536u || s->offset>768u*1024u-vbytes ||
        s->data<65536u || s->data>0xffffffffu-(vbytes-1)) return 0;
    if (!s->ib)
        return s->vertices==count && !s->index_data && !s->index_format;
    if (s->index_format!=101 && s->index_format!=102) return 0;
    uint32_t ibytes=count*(s->index_format==101?2u:4u);
    return s->index_data>=65536u && !(s->index_data&3u) &&
           s->index_data<=0xffffffffu-(ibytes-1);
}

/* Never retry a draw, including on an NTSTATUS error. Restore every
 * possibly changed binding. A successful VB restore after failed detach
 * is the only result that allows falling back to an ordinary draw. */
NF8_INLINE int32_t nf8_submit(const struct nf8_stream *s, unsigned char *out,
                             int32_t *reported) {
    struct nf8_vb_args vb={s->self,0,0,0,0,NF8_EFAIL};
    int32_t rc=_d3d9_Device9Ex_SetStreamSource(&vb);
    int32_t hr=rc?NF8_EFAIL:vb.ret;
    uint32_t status=2;
    if (hr>=0) {
        status=1;
        if (s->ib) {
            struct nf8_iup_args up={s->self,s->topology,0,s->vertices,s->primitives,
                s->index_data,s->index_format,s->data,s->stride,NF8_EFAIL,0};
            rc=_d3d9_Device9Ex_DrawIndexedPrimitiveUP(&up);
            hr=rc?NF8_EFAIL:up.ret;
            struct nf8_ib_args ib={s->self,s->ib,NF8_EFAIL,0};
            int32_t irc=_d3d9_Device9Ex_SetIndices(&ib);
            if (irc || ib.ret<0) {
                status=3;
                rc=irc; hr=irc?NF8_EFAIL:ib.ret;
            }
        } else {
            struct nf8_up_args up={s->self,s->topology,s->primitives,
                                    s->data,s->stride,NF8_EFAIL,0};
            rc=_d3d9_Device9Ex_DrawPrimitiveUP(&up);
            hr=rc?NF8_EFAIL:up.ret;
        }
    }
    struct nf8_vb_args restore={s->self,s->vb,0,s->offset,s->stride,NF8_EFAIL};
    int32_t vrc=_d3d9_Device9Ex_SetStreamSource(&restore);
    if (vrc || restore.ret<0) {
        status=3;
        rc=vrc; hr=vrc?NF8_EFAIL:restore.ret;
    }
    __builtin_memcpy(out+offsetof(struct nf8_stream,ret),&hr,sizeof(hr));
    __builtin_memcpy(out+offsetof(struct nf8_stream,status),&status,sizeof(status));
    *reported=hr;
    return rc;
}
#undef NF8_EFAIL
#undef NF8_INLINE
#endif
