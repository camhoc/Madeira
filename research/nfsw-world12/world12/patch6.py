#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Apply the Native6 transport after Native5's generated thunk edits."""
from pathlib import Path
import re, shutil

d = Path("src/dxmt/src/d3d9shim")
def change(s,old,new):
    if s.count(old)!=1:
        raise ValueError(f"{s.count(old)} occurrences of {old!r}, expected one")
    return s.replace(old,new)

for name in ['wire.h','nf6_guest.h']:
    shutil.copyfile(name,d/name)
p=d/'d3d9shim_main.c'
s=p.read_text()
s=change(s,'static LONG transport_state;', '#include "nf6_guest.h"\n\nstatic LONG transport_state;')
s=change(s,'params.api_hash = D3D9SHIM_API_HASH;', '''params.api_hash = D3D9SHIM_API_HASH;
    params.native_hash = NF6_QUERY;''')
s=change(s,'    transport_state = 1;', '''    q6.negotiated = params.native_hash == NF6_ACK;
    transport_state = 1;''')
key='    if (transport_state != 1 && !d3d9shim_transport_init())\n        return 1;'
s=change(s,key,key+'''
    /* Phase 1's flush hook precedes even a cached setter. Only an
       actual independent native call is a Native6 barrier. */
    nf6_direct();''')
p.write_text(s)

p=d/'d3d9shim_object.h'
key='struct d3d9shim_device_extra *d3d9shim_extra(struct d3d9shim_device *dev);'
p.write_text(change(p.read_text(),key,key+'''
void nf6_open(struct d3d9shim_device *dev,struct nf4_cache *cache,unsigned enable);
void nf6_close(struct d3d9shim_device *dev);
void nf6_report(struct d3d9shim_device *dev);
int nf6_record_call(struct d3d9shim_device *dev,unsigned op,void *block,
                    unsigned size,unsigned ret_offset,unsigned kind);'''))

p=d/'d3d9shim_object.c'
key='    impl->flags |= D3D9SHIM_F_DEAD;'
s=change(p.read_text(),key,'''    if (obj->kind == D3D9SHIM_KIND_DEVICE)
        nf6_close(&impl->o.device);
'''+key)
p.write_text(s.replace('[nfsw-native5]','[nfsw-native6]'))

p=d/'d3d9shim_custom.c'
s=change(p.read_text(),'''    if (game) {
        char line[192];''','''    if (game) {
        if (extra && !is_ex && !dev->multithreaded)
            nf6_open(dev,&extra->nf_cache,nf_option("MADEIRA_NFSW_BATCH"));
        char line[192];''')
key='        nf5_report(&extra->nf_m);'
s=change(s,key,key+'''
    if (frame_start && hr == D3D_OK && extra && extra->nf_game)
        nf6_report(dev);''')
p.write_text(s.replace('[nfsw-native5]','[nfsw-native6]'))

p=d/'d3d9shim_thunks.c'
key='#include "nf_guard.h"'
s=change(p.read_text(),key,key+'''

static inline __attribute__((always_inline)) uint32_t
nf6_route(struct d3d9shim_device *dev,unsigned op,void *block,unsigned size,
          unsigned ret_at,unsigned kind,int allowed)
{
    if (allowed) {
        int result=nf6_record_call(dev,op,block,size,ret_at,kind);
        if (result>=0) return (uint32_t)result;
    }
    return d3d9shim_native_call(op,block,size);
}''')
methods=re.findall(r'X\((\w+),(\d+),(\d+),(\d+),(\d+)\)',Path('wire.h').read_text())
assert len(methods)==13
objs={'SetTexture':'texture','SetIndices':'buffer','SetStreamSource':'buffer',
      'SetVertexShader':'shader','SetPixelShader':'shader','SetVertexDeclaration':'declaration'}
gates={'SetTexture':'stage<16 && ','SetStreamSource':'stream_idx<16 && '}
for method,op,size,off,kind in methods:
    start=s.index('static HRESULT STDMETHODCALLTYPE d3d9shim_Device9Ex_'+method+'(')
    end=s.index('\n}',start)
    body=s[start:end]
    token='D3D9OP_Device9Ex_'+method+', &_p, sizeof(_p)'
    old='d3d9shim_native_call('+token+')'
    gate='1'
    if method in objs:
        gate=gates.get(method,'')+'d3d9shim_same_device(&_self->hdr,(struct d3d9shim_object *)'+objs[method]+')'
    elif kind!='1':
        # Only the checked fast path may be queued. The generic fallback
        # (invalid ranges or recording) still uses a real sync call.
        assert body.count(old)==2 and 'nf4_active(' in body[:body.index(old)],method
    assert old in body,method
    new=f'nf6_route(_self, {token}, {off}, {kind}, {gate})'
    s=s[:start]+body.replace(old,new,1)+s[end:]
assert s.count('nf6_route(_self,')==13
p.write_text(s)
