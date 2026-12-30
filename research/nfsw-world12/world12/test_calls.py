"""Exercise the actual generated i386 state thunks against a mock DXMT.
No driver or NFS World is needed. Use no PIE for low static data addresses."""
from pathlib import Path
import tempfile, os, subprocess
src=Path('src/dxmt/src/d3d9shim')
code=(src/'d3d9shim_thunks.c').read_text()
ops=(src/'d3d9shim_ops.h').read_text()
def body(s,key):
 i=s.index(key);return s[i:s.index('\n}',i)+2]+'\n'
methods=['Device9Ex_'+op for op in ('SetRenderState','SetTextureStageState','SetSamplerState','SetVertexShaderConstantF','SetPixelShaderConstantF','SetTexture','SetIndices','SetStreamSource','SetVertexShader','SetPixelShader','BeginStateBlock','EndStateBlock','DrawPrimitiveUP','DrawIndexedPrimitiveUP')]+['StateBlock9_Apply']
c=r'''
#include <stdio.h>
#include <stddef.h>
#include <stdint.h>
#include <assert.h>
#include "nf_state.h"
#define D3D9SHIM_PHASE 1
#define STDMETHODCALLTYPE
#define D3D_OK 0
#define E_FAIL ((int32_t)0x80004005u)
#define FAILED(hr) ((hr)<0)
#define SUCCEEDED(hr) ((hr)>=0)
#define NF_VERTEX_KNOWN 1
#define NF_INDEX_KNOWN 2
#define D3D9SHIM_KIND_STATEBLOCK 13
typedef unsigned UINT,DWORD,D3DFORMAT,D3DRENDERSTATETYPE,D3DTEXTURESTAGESTATETYPE,D3DSAMPLERSTATETYPE,D3DPRIMITIVETYPE;
typedef uintptr_t ULONG_PTR;
typedef int32_t HRESULT;
struct d3d9shim_object { uint64_t native; };
struct nf_stream_state { unsigned mode, recording, known, freq_bad, freq_seen,fvf_width; };
struct d3d9shim_device_extra { struct nf_stream_state nf_s;struct nf4_cache nf_cache; };
struct d3d9shim_device {
 struct d3d9shim_object hdr;
 struct d3d9shim_device_extra *extra;
 unsigned multithreaded;
 struct d3d9shim_object *textures[20],*index_buffer,*stream_buffers[16],*vertex_shader,*pixel_shader;
 uint32_t stream_offsets[16],stream_strides[16];
};
struct d3d9shim_stateblock {struct d3d9shim_object hdr;};
#define D3D9SHIM_IMPL(d) (d)
typedef struct d3d9shim_device IDirect3DDevice9Ex;
typedef struct d3d9shim_stateblock IDirect3DStateBlock9;
typedef struct d3d9shim_object IDirect3DIndexBuffer9,IDirect3DVertexBuffer9,IDirect3DBaseTexture9,IDirect3DVertexShader9,IDirect3DPixelShader9;
static struct d3d9shim_device_extra extra;
static struct d3d9shim_device dev={.hdr={1},.extra=&extra};
static struct d3d9shim_object objects[8]={{0},{1},{2},{3},{4},{5},{6},{7}};
static struct d3d9shim_stateblock block={{7}};
static float data[4096];
#define d3d9shim_extra(d) ((d)->extra)
#define d3d9shim_device_of(obj) (&dev)
#define d3d9shim_obj_from_native(kind,x) ((void *)&block)
#define d3d9shim_obj_native(x) ((x)?(x)->native:0)
#define d3d9shim_log_once(x) ((void)0)
#define d3d9shim_flush(x) 0
/* Invoke the real route with the batch switch off. The queue is tested
   both enabled and disabled by test_queue.py. */
#define d3d9shim_same_device(x,y) 1
#define nf6_record_call(dev,op,block,size,ret_at,kind) (-1)
#define d3d9shim_lock(x) assert(0)
#define d3d9shim_unlock(x) assert(0)
''' + body(ops,'enum d3d9shim_op {')+';\n'
for k in methods: c+=body(ops,'struct d3d9_'+k+'_params {')+';\n'
c+=r'''
static unsigned calls, transport;
static HRESULT error;
static uint32_t d3d9shim_native_call(unsigned op, void *b,unsigned n) {
    ++calls;
    if (transport) { transport=0; return 1; }
    switch(op){
'''
for k in methods:c+='case D3D9OP_'+k+': { struct d3d9_'+k+'_params *p=b; assert(n==sizeof(*p));p->ret=error; break;}\n'
c+=r'''
    default:assert(0);
    }
    error=0;return 0;
}
static void d3d9shim_shadow_apply(struct d3d9shim_device *d,unsigned op,const void *ptr){
#define P(k) ((const struct d3d9_Device9Ex_##k##_params *)ptr)
#define OBJ(h) ((h)?&objects[(h)]:NULL)
    switch(op){
    case D3D9OP_Device9Ex_SetStreamSource:{
        const struct d3d9_Device9Ex_SetStreamSource_params *p=ptr;
        if(p->stream_idx>=16) return;
        d->stream_buffers[p->stream_idx]=OBJ(p->buffer);
        d->stream_offsets[p->stream_idx]=p->offset;d->stream_strides[p->stream_idx]=p->stride;break;
    }
    case D3D9OP_Device9Ex_SetTexture:{
        unsigned slot=nf4_slot(P(SetTexture)->stage);
        if(slot<20) d->textures[slot]=OBJ(P(SetTexture)->texture);
        break;
    }
    case D3D9OP_Device9Ex_SetIndices:d->index_buffer=OBJ(P(SetIndices)->buffer);break;
    case D3D9OP_Device9Ex_SetPixelShader:d->pixel_shader=OBJ(P(SetPixelShader)->shader);break;
    case D3D9OP_Device9Ex_SetVertexShader:d->vertex_shader=OBJ(P(SetVertexShader)->shader);break;
    }
}
'''
c+=body(code,'static inline __attribute__((always_inline)) uint32_t\nnf6_route(')
for k in ['nf4_any','nf4_active']:c+=body(code,'static inline struct nf4_cache *'+k+'(')
for k in methods:c+=body(code,'static HRESULT STDMETHODCALLTYPE d3d9shim_'+k+'(')
c+=r'''
#define CMD(name,...) d3d9shim_Device9Ex_##name(&dev,__VA_ARGS__)
#define RUN(want,expr) do {unsigned old=calls; assert((expr)==0);assert(calls==old+(want));}while(0)
#define TWICE(name,...) do{RUN(1,CMD(name,__VA_ARGS__));RUN(0,CMD(name,__VA_ARGS__));}while(0)
static void check(unsigned streaming) {
    struct nf4_cache *c=&extra.nf_cache;
    nf4_init(c,1);extra.nf_s.mode=streaming;
    TWICE(SetRenderState,7,0);
    TWICE(SetSamplerState,0,1,1);
    TWICE(SetSamplerState,257,1,2);
    RUN(1,CMD(SetSamplerState,0,8,7)); RUN(1,CMD(SetSamplerState,0,8,7));
    TWICE(SetTextureStageState,7,32,1);
    TWICE(SetTexture,5,&objects[1]);
    TWICE(SetTexture,258,&objects[2]);
    TWICE(SetVertexShader,&objects[3]);
    TWICE(SetPixelShader,&objects[4]);
    TWICE(SetStreamSource,0,&objects[5],4,24);
    TWICE(SetIndices,&objects[6]);
    TWICE(SetStreamSource,0,&objects[5],8,24);
    TWICE(SetStreamSource,0,&objects[5],8,16);
    TWICE(SetPixelShaderConstantF,10,data,4);
    TWICE(SetVertexShaderConstantF,10,data,4);
    RUN(0,CMD(SetVertexShaderConstantF,11,data,2));
    data[8]=42;
    RUN(1,CMD(SetVertexShaderConstantF,12,data+8,1));
    data[8]=0;
    RUN(1,CMD(SetVertexShaderConstantF,10,data,4));
    RUN(1,CMD(SetVertexShaderConstantF,10,data,40));
    RUN(1,CMD(SetVertexShaderConstantF,10,data,4));
    RUN(1,CMD(SetVertexShaderConstantF,255,data,2));
    RUN(1,CMD(SetVertexShaderConstantF,UINT32_MAX,data,2));
    TWICE(SetRenderState,7,1);
    RUN(1,d3d9shim_Device9Ex_BeginStateBlock(&dev));assert(c->recording);
    RUN(1,CMD(SetRenderState,7,1));RUN(1,CMD(SetRenderState,7,1));
    RUN(1,CMD(SetTexture,5,&objects[3]));assert(dev.textures[5]==&objects[1]);
    RUN(1,CMD(SetStreamSource,0,&objects[3],64,32));assert(dev.stream_buffers[0]==&objects[5]);
    RUN(1,d3d9shim_Device9Ex_EndStateBlock(&dev,NULL));assert(!c->recording);
    TWICE(SetRenderState,7,1);
    RUN(1,d3d9shim_StateBlock9_Apply(&block));
    TWICE(SetRenderState,7,1);
    TWICE(SetIndices,&objects[6]);
    TWICE(SetStreamSource,0,&objects[5],8,16);
    RUN(1,CMD(DrawPrimitiveUP,4,1,data,16));
    TWICE(SetStreamSource,0,&objects[5],8,16);
    RUN(0,CMD(SetIndices,&objects[6]));
    RUN(1,CMD(DrawIndexedPrimitiveUP,4,0,3,1,data,101,data,16));
    TWICE(SetStreamSource,0,&objects[5],8,16);
    TWICE(SetIndices,&objects[6]);
    error=E_FAIL;assert(CMD(SetRenderState,7,3)==E_FAIL);
    TWICE(SetRenderState,7,3);
    transport=1;assert(CMD(SetRenderState,7,4)==E_FAIL);
    TWICE(SetRenderState,7,4);
    transport=1;assert(CMD(SetIndices,&objects[2])==E_FAIL);
    TWICE(SetIndices,&objects[2]);
    nf4_clear(c);
    TWICE(SetIndices,&objects[2]);
    assert(c->errors==3);
    c->enabled=0;
    RUN(1,CMD(SetRenderState,7,4));RUN(1,CMD(SetRenderState,7,4));
    RUN(1,CMD(SetIndices,&objects[2]));
}
int main(void){
    check(1);check(0);
    puts("PASS: actual cached thunks, value changes, shader ranges, references, recording, Apply, UP draws, cache off, HRESULT and transport errors");
}
'''
with tempfile.TemporaryDirectory() as t:
    subprocess.run(['gcc','-O1','-Wall','-Werror','-std=c11','-fno-sanitize-recover=all','-fsanitize=address,undefined','-no-pie','-x','c','-o',t+'/calls','-'],input=c,text=True,check=True)
    subprocess.run([t+'/calls'],check=True,env={**os.environ,'ASAN_OPTIONS':'detect_leaks=0'})
