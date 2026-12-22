/* SPDX-License-Identifier: GPL-3.0-or-later
 * Only hardware-VP, bound-buffer triangle lists in the pinned DXMT 225.
 * No user-memory draw, lock, object pointer or guest pointer in the queue.
 * Device state setters and geometry records stay in original order.
 */
#ifndef NF9_GUEST_H
#define NF9_GUEST_H
__attribute__((used,noinline))
void nf9_open(unsigned enable)
{
    char line[128];
    q6.draw9=enable && q6.on && q6.negotiated==3;
    snprintf(line,sizeof(line),"[nfsw-draw9] host=%u enabled=%u limit=%u\n",
             q6.negotiated==3,q6.draw9,NF9_LIMIT);
    NF6_OUT(line);
}
int nf9_can_draw(struct d3d9shim_device *d, struct nf_stream_state *s,
                 const struct d3d9_Device9Ex_DrawIndexedPrimitive_params *p)
{
    if (!q6.draw9 || q6.dev!=d || !q6.on || q6.busy) return 0;
    ++q6.g9.candidates;
    if (p->primitive_type!=4 || !p->vertex_count || !p->primitive_count) {
        ++q6.g9.topology; return 0;
    }
    if (!s || !s->mode || d->can_software_vp || d->vs_const_f_count!=256 || d->multithreaded ||
        s->recording || s->busy || s->freq_bad || (s->known&7u)!=7u ||
        !q6.cache || !q6.cache->enabled || q6.cache->recording ||
        !d->vertex_declaration || d->vertex_declaration->kind!=D3D9SHIM_KIND_VERTEXDECL ||
        !d->vertex_declaration->native) {
        ++q6.g9.state; return 0;
    }
    struct d3d9shim_object *v=d->stream_buffers[0], *i=d->index_buffer;
    if (!v || !i || v->kind!=D3D9SHIM_KIND_VERTEXBUFFER || i->kind!=D3D9SHIM_KIND_INDEXBUFFER ||
        !v->native || !i->native) {
        ++q6.g9.bind; return 0;
    }
    for (unsigned j=1;j<D3D9_MAX_VERTEX_STREAMS;j++) {
        if (d->stream_buffers[j]) {++q6.g9.bind; return 0;}
    }
    struct d3d9shim_impl *vb=D3D9SHIM_IMPL(v), *ib=D3D9SHIM_IMPL(i);
    if (!vb->nf_size || vb->nf_size==768u*1024u || !ib->nf_size || vb->nf_locks || ib->nf_locks) {
        ++q6.g9.buffer; return 0;
    }
    uint32_t step=d->stream_strides[0], offset=d->stream_offsets[0];
    uint32_t width=ib->nf_format==101?2u:ib->nf_format==102?4u:0u;
    int64_t first=(int32_t)p->base_vertex_idx+(int64_t)p->min_vertex_idx;
    if (!step || step>256 || !width || first<0 ||
        offset+((uint64_t)first+p->vertex_count)*step>vb->nf_size ||
        ((uint64_t)p->start_idx+3ull*p->primitive_count)*width>ib->nf_size) {
        ++q6.g9.range; return 0;
    }
    return 1;
}
#endif
