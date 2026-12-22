#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Run after patch8.py on the pinned 225 OG DXMT tree."""
from pathlib import Path
import shutil
d=Path("src/dxmt/src/d3d9shim")
def sub(name,old,new):
    p=d/name
    s=p.read_text()
    if s.count(old)!=1: raise ValueError(f"{name} expected exactly one: {old}")
    p.write_text(s.replace(old,new))
for name in ['wire.h','nf9_guest.h']:
    shutil.copyfile(name,d/name)
m='d3d9shim_main.c'
sub(m,'#include "nf8_guest.h"','#include "nf8_guest.h"\n#include "nf9_guest.h"')
sub(m,'params.native_hash = NF8_QUERY;', 'params.native_hash = NF9_QUERY;')
sub(m,'q6.negotiated = params.native_hash == NF8_ACK ? 2 : 0;', 'q6.negotiated = params.native_hash == NF9_ACK ? 3 : 0;')
sub('d3d9shim_custom.c','''            nf8_open(extra->nf_s.mode && nf_option("MADEIRA_NFSW_STREAM8"));''','''            nf8_open(extra->nf_s.mode && nf_option("MADEIRA_NFSW_STREAM8"));
            nf9_open(extra->nf_s.mode && nf_option("MADEIRA_NFSW_DRAW9"));''')
sub('d3d9shim_object.h','void nf8_open(unsigned enable);','''void nf8_open(unsigned enable);
void nf9_open(unsigned enable);
int nf9_can_draw(struct d3d9shim_device *d, struct nf_stream_state *s,
                 const struct d3d9_Device9Ex_DrawIndexedPrimitive_params *p);''')
old='    if (nf6_route(_self, D3D9OP_Device9Ex_DrawIndexedPrimitive, &_p, sizeof(_p), 32, 1, 1)) {'
sub('d3d9shim_thunks.c',old,'''    unsigned kind9=nf9_can_draw(_self,nf,&_p) ? NF9_KIND : 1;
    if (nf6_route(_self, D3D9OP_Device9Ex_DrawIndexedPrimitive, &_p, sizeof(_p), 32, kind9, 1)) {''')
h='nf6_guest.h'
sub(h,'    unsigned busy, on, errors, negotiated, stream8;', '''    unsigned busy, on, errors, negotiated, stream8;
    unsigned draw9, pending9;
    struct nf9_stats {unsigned candidates,topology,state,bind,buffer,range,draws,packets,peak;} g9;''')
sub(h,'    q6.on=0;\n    ++q6.errors;', '    q6.draw9=q6.on=0;\n    ++q6.errors;')
sub(h,'    q6.busy=1;', '''    q6.busy=1;
    unsigned grouped=q6.pending9;
    if (grouped) p->magic=NF9_PACKET;''')
sub(h,'    ++q6.stats.packets;', '''    if (grouped) {
        p->magic=NF6_PACKET;
        q6.pending9=0;
        ++q6.g9.packets;
        if (grouped>q6.g9.peak) q6.g9.peak=grouped;
    }
    ++q6.stats.packets;''')
sub(h,'void nf6_close(struct d3d9shim_device *dev)','__attribute__((used,noinline))\nvoid nf6_close(struct d3d9shim_device *dev)')
sub(h,'if (q6.negotiated==2)', 'if (q6.negotiated>=2)')
sub(h,'    memset(s,0,sizeof(*s));','''    if (q6.negotiated==3) {
        struct nf9_stats *t=&q6.g9;
        snprintf(line,sizeof(line),"[nfsw-draw9] frames=120 enabled=%u candidates=%u grouped=%u packets=%u peak=%u topology=%u state=%u binding=%u buffer=%u range=%u errors=%u\\n",
                 q6.draw9 && q6.on,t->candidates,t->draws,t->packets,t->peak,t->topology,t->state,t->bind,t->buffer,t->range,q6.errors);
        NF6_OUT(line);
        memset(t,0,sizeof(*t));
    }
    memset(s,0,sizeof(*s));''')
sub(h,'    if (kind==1 && !p->count) return -1;', '''    /* A synchronous draw is a barrier. Never put it in a Draw9 packet.
     * A failed submission is final. No replay of a partially run packet. */
    unsigned group=kind==NF9_KIND;
    if (group) {
        if (!q6.draw9 || op!=105 || size!=40 || ret_offset!=32) return -1;
        kind=1;
    } else if (kind==1) {
        if (q6.pending9 && nf6_drain(NULL)) return 1;
        if (!p->count) return -1;
    }''')
sub(h,'        if (nf6_drain(NULL) || kind==1) return -1;', '''        if (nf6_drain(NULL)) return 1;
        if (!group && kind==1) return -1;''')
sub(h,'        ++q6.stats.draws;', '''        ++q6.stats.draws;
        if (group) {
            ++q6.g9.draws;
            if (++q6.pending9<NF9_LIMIT) {
                /* DXMT 225 returns D3D_OK for the guarded path. A late
                 * unexpected failure disables grouping and is never retried. */
                memcpy((unsigned char*)block+ret_offset,&result,4);
                return 0;
            }
        }''')
e='nf8_guest.h'
sub(e,'enable && q6.on && q6.negotiated==2','enable && q6.on && q6.negotiated>=2')
sub(e,'q6.negotiated==2,q6.stream8','q6.negotiated>=2,q6.stream8')
sub(e,'    unsigned n=p->count;', '''    if (q6.pending9 && !q6.busy && nf6_drain(NULL)) {
        *result=(int32_t)0x80004005u;
        return 1;
    }
    unsigned n=p->count;''')
