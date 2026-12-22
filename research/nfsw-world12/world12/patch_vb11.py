# SPDX-License-Identifier: GPL-3.0-or-later
from pathlib import Path
import shutil
root = Path("src/dxmt/src/d3d9shim")
def change(file, token, replacement):
    path=root/file
    s=path.read_text()
    assert s.count(token)==1,(file,token)
    path.write_text(s.replace(token,replacement))
def before(file,token,content):
    change(file,token,content+'\n'+token)
def after(file,token,content):
    change(file,token,token+'\n'+content)

shutil.copyfile('nf11_vb.h',root/'nf11_vb.h')
main='d3d9shim_main.c'
before(main,'#include "nf6_guest.h"','#define NF11_VB 1')
before(main,'    nf6_direct();','    if ((v11.open || v11.pending) && nf11_flush()) return 1;')
after('d3d9shim_object.h','void nf9_open(unsigned enable);','''void nf11_open(unsigned enable);
int nf11_flush(void);
int nf11_reuse(struct d3d9shim_device *,struct d3d9shim_impl *,uint64_t,uint32_t,uint32_t,uint32_t);
void nf11_note(struct d3d9shim_device *,struct d3d9shim_impl *,uint64_t,uint32_t,uint32_t,uint32_t);
int nf11_defer(struct d3d9shim_device *,struct d3d9shim_impl *,uint64_t);''')
after('d3d9shim_custom.c','            nf9_open(extra->nf_s.mode && nf_option("MADEIRA_NFSW_DRAW9"));',
    '            nf11_open(extra->nf_s.mode && nf_option("MADEIRA_NFSW_VB11"));')
h='nf6_guest.h'
before(h,'/* Synchronous packet.', '''#ifdef NF11_VB
#include "nf11_vb.h"
#endif''')
after(h,'    if (!n || q6.busy) return 0;', '''#ifdef NF11_VB
    if ((v11.open || v11.pending) && nf11_flush()) {
        nf6_stop(D3D9OP_VertexBuffer9_Unlock,E_FAIL);
        p->size=p->count=q6.pending9=0;
        return 1;
    }
#endif''')
for token in ('    if (q6.dev && q6.dev!=dev) {','    if (q6.dev!=dev) return;'):
    code='''#ifdef NF11_VB
    nf11_flush();
    v11.on=0;
#endif'''
    if '&&' in token: before(h,token,code)
    else: after(h,token,code)
after(h,'    char line[256];','''#ifdef NF11_VB
    if (q6.negotiated==3) {
        snprintf(line,sizeof(line),"[nfsw-vb11] frames=120 enabled=%u locks=%u reused=%u saved=%u deferred=%u flushed=%u errors=%u\\n",
            v11.on && q6.on && q6.stream8,v11.attempts,v11.hits,2u*v11.hits,v11.deferred,v11.closed,v11.errors);
        NF6_OUT(line);
        v11.attempts=v11.hits=v11.deferred=v11.closed=0;
    }
#endif''')
h='nf8_guest.h'
after(h,'    q6.owner=tid;','''#ifdef NF11_VB
    if (v11.open || (v11.pending && (req->vb!=v11.vb || v11.owner!=tid))) {
        if (nf11_flush()) { *result=E_FAIL; return 1; }
    }
#endif''')
after(h,'        q6.stream8=0;','''#ifdef NF11_VB
        if (nf11_flush()) retry=0;
#endif''')
thunks=root/'d3d9shim_thunks.c'
s=thunks.read_text()
i=s.index('static HRESULT STDMETHODCALLTYPE d3d9shim_VertexBuffer9_Lock(')
j=s.index('static HRESULT STDMETHODCALLTYPE d3d9shim_VertexBuffer9_GetDesc(',i)
chunk=s[i:j]
guard='nf && !_dev->multithreaded && !nf->busy && !nf->recording'
target='_dev,D3D9SHIM_IMPL(_self),_p.self'
args=target+',_p.OffsetToLock,_p.SizeToLock,_p.Flags'
for op, call, body in [
    ('Lock','nf11_reuse('+args+')','''        uint32_t data=D3D9SHIM_IMPL(_self)->nf_base + _p.OffsetToLock;
        *ppbData=(void *)(ULONG_PTR)data;
        nf_note_lock(D3D9SHIM_IMPL(_self),data,_p.OffsetToLock);'''),
    ('Unlock','nf11_defer('+target+')','        --D3D9SHIM_IMPL(_self)->nf_locks;')]:
    key='    if (d3d9shim_native_call(D3D9OP_VertexBuffer9_'+op+','
    assert chunk.count(key)==1
    chunk=chunk.replace(key,'    if ('+guard+' &&\n        '+call+') {\n'+body+'\n        return D3D_OK;\n    }\n'+key)
key='            nf_note_lock(D3D9SHIM_IMPL(_self),_p.ppbData,_p.OffsetToLock);'
assert chunk.count(key)==1
chunk=chunk.replace(key,key+'\n            if (!_dev->multithreaded && !nf->busy && !nf->recording && _p.ret==D3D_OK)\n                nf11_note('+args+');')
thunks.write_text(s[:i]+chunk+s[j:])
