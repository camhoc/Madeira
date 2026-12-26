#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Run after patch6.py on the pinned 225 OG DXMT tree."""
from pathlib import Path
import shutil
d=Path("src/dxmt/src/d3d9shim")
def sub(name,old,new):
    p=d/name
    s=p.read_text()
    if s.count(old)!=1: raise ValueError(f"{name} expected exactly one: {old}")
    p.write_text(s.replace(old,new))
for name in ['wire.h','nf8_guest.h']:
    shutil.copyfile(name,d/name)
sub('d3d9shim_main.c','#include "nf6_guest.h"','#include "nf6_guest.h"\n#include "nf8_guest.h"')
sub('d3d9shim_main.c','params.native_hash = NF6_QUERY;', 'params.native_hash = NF8_QUERY;')
sub('d3d9shim_main.c','q6.negotiated = params.native_hash == NF6_ACK;','q6.negotiated = params.native_hash == NF8_ACK ? 2 : 0;')
sub('d3d9shim_custom.c','''        if (extra && !is_ex && !dev->multithreaded)
            nf6_open(dev,&extra->nf_cache,nf_option("MADEIRA_NFSW_BATCH"));''','''        if (extra && !is_ex && !dev->multithreaded) {
            nf6_open(dev,&extra->nf_cache,nf_option("MADEIRA_NFSW_BATCH"));
            nf8_open(extra->nf_s.mode && nf_option("MADEIRA_NFSW_STREAM8"));
        }''')
sub('d3d9shim_object.h','void nf6_report(struct d3d9shim_device *dev);','''void nf6_report(struct d3d9shim_device *dev);
#include "wire.h"
#define NF8_SHIM 1
void nf8_open(unsigned enable);
int nf8_submit(struct d3d9shim_device *dev, const struct nf8_stream *req, int32_t *result);''')
sub('nf6_guest.h','ops, peak, draws, bytes, frames;', 'ops, peak, draws, bytes, frames, merged, with_state, avoided;')
sub('nf6_guest.h','unsigned busy, on, errors, negotiated;', 'unsigned busy, on, errors, negotiated, stream8;')
sub('nf6_guest.h','    memset(s,0,sizeof(*s));','''    if (q6.negotiated==2) {
        snprintf(line,sizeof(line),"[nfsw-stream8] frames=120 enabled=%u merged=%u withState=%u avoided=%u errors=%u\\n",
                 q6.stream8 && q6.on, s->merged, s->with_state, s->avoided, q6.errors);
        NF6_OUT(line);
    }
    memset(s,0,sizeof(*s));''')
sub('nf_stream.h','    s->busy=1;','''    s->busy=1;
#ifdef NF8_SHIM
    if (v->native && (!indexed || (ib->native && span.indices))) {
        struct nf8_stream req={
            dev->hdr.native, v->native, indexed ? ib->native : 0,
            offset,stride,topology,primitives,data,span.vertices,
            indexed ? (uint32_t)(uintptr_t)span.indices : 0,
            indexed ? idx->nf_format : 0,(int32_t)E_FAIL,0
        };
        int32_t outcome=(int32_t)E_FAIL;
        int handled=nf8_submit(dev,&req,&outcome);
        if (handled>=0) {
            s->busy=0;
            if (FAILED((HRESULT)outcome)) {
                s->mode=0; s->errors++; s->known=0;
            } else {
                if (indexed) s->dip++; else s->dp++;
                s->bytes+=span.bytes+span.count*width;
            }
            *result=(HRESULT)outcome;
            return handled;
        }
    }
#endif''')
