"""Compile the Native 3 stream path with generated wire structs and a mock DXMT.

The static guest mirrors and rebased scratch must actually fit the 32-bit wire
addresses. Run on x86-64 Linux, without PIE. No game files or GPU are needed.
"""
from pathlib import Path
import os, subprocess, tempfile

here = Path(__file__).resolve().parent
src = here / 'src/dxmt/src/d3d9shim'
ops = (src / 'd3d9shim_ops.h').read_text()

def decl(start):
    i = ops.index(start)
    return ops[i:ops.index('\n};', i) + 3] + '\n'

c = r'''
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <assert.h>
typedef int32_t HRESULT;
#define E_FAIL ((HRESULT)0x80004005u)
#define BAD_CALL ((HRESULT)0x8876086cu)
#define FAILED(hr) ((hr)<0)
#define D3D_OK 0
#define D3D9_MAX_VERTEX_STREAMS 16
#define D3DFMT_INDEX16 101
#define D3DFMT_INDEX32 102
enum { D3D9SHIM_KIND_VERTEXBUFFER=8, D3D9SHIM_KIND_INDEXBUFFER, D3D9SHIM_KIND_VERTEXDECL };
typedef struct { uint16_t Stream,Offset; uint8_t Type,Method,Usage,UsageIndex; } D3DVERTEXELEMENT9;
struct d3d9shim_object { uint64_t native; unsigned kind; };
struct d3d9shim_impl {
    struct d3d9shim_object hdr;
    uint32_t nf_size,nf_base,nf_format,nf_extent,nf_dirty,nf_locks;
};
#define D3D9SHIM_IMPL(x) ((struct d3d9shim_impl *)(void *)(x))
struct d3d9shim_device {
    struct d3d9shim_object hdr,*stream_buffers[16],*vertex_declaration,*index_buffer;
    uint32_t stream_offsets[16],stream_strides[16];
};
struct nf_stream_state {
    uint32_t mode, recording, busy, freq_bad, known, fvf_width, freq_seen, candidate, state_skip, index_skip,
             range_skip, dp, dip, errors, frames;
    uint64_t bytes;
    uint32_t scratch[16384];
};
static uint32_t d3d9shim_native_call(unsigned,void *,unsigned);
''' + decl('enum d3d9shim_op {')
for name in ['SetStreamSource', 'SetIndices', 'DrawPrimitiveUP', 'DrawIndexedPrimitiveUP']:
    c += decl('struct d3d9_Device9Ex_' + name + '_params {')

c += r'''
#include "d3d9shim/nf_stream.h"
static struct d3d9shim_device dev;
static struct d3d9shim_impl vb,ib,decl;
static struct nf_stream_state state;
static uint8_t vertices[NF_TARGET_SIZE];
static uint32_t indices[16];
static unsigned calls, bad_mask, io_fail, width, attempts;
static uint64_t bound_vb, bound_ib;
static HRESULT result;
enum { OFF=48, STRIDE=24, FIRST=7 };
static const unsigned actual[6] = {13,11,14,12,11,13};
static uint32_t addr(const void *p) {
    assert((uintptr_t)p >= 65536 && (uintptr_t)p<=UINT32_MAX);
    return (uint32_t)(uintptr_t)p;
}
static void setup(unsigned bytes) {
    width=bytes;
    calls=bad_mask=io_fail=attempts=0;
    result=123;
    memset(&dev,0,sizeof(dev));
    memset(&state,0,sizeof(state));
    state.mode=2;
    state.known=NF_VERTEX_KNOWN|NF_INDEX_KNOWN|NF_DECL_KNOWN;
    vb=(struct d3d9shim_impl){.hdr={0x100000002ull,D3D9SHIM_KIND_VERTEXBUFFER},.nf_size=sizeof(vertices)};
    ib=(struct d3d9shim_impl){.hdr={0x100000003ull,D3D9SHIM_KIND_INDEXBUFFER},.nf_size=sizeof(indices),
                              .nf_format=bytes==4?D3DFMT_INDEX32:D3DFMT_INDEX16};
    decl=(struct d3d9shim_impl){.hdr={4,D3D9SHIM_KIND_VERTEXDECL},.nf_extent=STRIDE};
    bound_vb=vb.hdr.native; bound_ib=ib.hdr.native;
    dev.hdr.native=0x100000001ull;
    dev.stream_buffers[0]=&vb.hdr; dev.index_buffer=&ib.hdr; dev.vertex_declaration=&decl.hdr;
    dev.stream_offsets[0]=OFF; dev.stream_strides[0]=STRIDE;
    nf_note_lock(&vb,addr(vertices+100),100);
    nf_note_lock(&ib,addr(indices),0);
    assert(vb.nf_dirty && ib.nf_dirty && vb.nf_base==addr(vertices) && ib.nf_base==addr(indices));
    --vb.nf_locks; --ib.nf_locks;
    if (bytes)
        for(unsigned j=0;j<6;++j) memcpy((uint8_t*)indices+(1+j)*bytes,&actual[j],bytes);
}
static uint32_t d3d9shim_native_call(unsigned op,void *block,unsigned size) {
    ++calls;
    int bad=(bad_mask&(1u<<calls))!=0;
    HRESULT code=bad?BAD_CALL:D3D_OK;
    assert(calls<6 && dev.stream_buffers[0]==&vb.hdr && dev.index_buffer==&ib.hdr);
    switch(op) {
    case D3D9OP_Device9Ex_SetStreamSource: {
        struct d3d9_Device9Ex_SetStreamSource_params *p=block;
        assert(size==sizeof(*p) && p->self==dev.hdr.native && p->stream_idx==0);
        if(calls==1) {
            assert(!p->buffer && !p->offset && !p->stride);
        } else {
            assert(calls==(attempts?(width?4u:3u):2u));
            assert(p->buffer==vb.hdr.native && p->offset==OFF && p->stride==STRIDE);
        }
        if(!bad)bound_vb=p->buffer;
        p->ret=code; break;
    }
    case D3D9OP_Device9Ex_SetIndices: {
        struct d3d9_Device9Ex_SetIndices_params *p=block;
        assert(calls==3 && width && p->self==dev.hdr.native && size==sizeof(*p));
        assert(p->buffer==ib.hdr.native);
        if(!bad)bound_ib=p->buffer;
        p->ret=code; break;
    }
    case D3D9OP_Device9Ex_DrawPrimitiveUP: {
        struct d3d9_Device9Ex_DrawPrimitiveUP_params *p=block;
        assert(calls==2 && !width && !bound_vb && state.busy && p->self==dev.hdr.native);
        assert(size==sizeof(*p) && p->primitive_type==4 && p->primitive_count==2);
        assert(p->stride==STRIDE && p->data==addr(vertices+OFF+FIRST*STRIDE));
        assert((uint64_t)p->data+6*STRIDE<=addr(vertices+sizeof(vertices)));
        ++attempts; p->ret=code; break;
    }
    case D3D9OP_Device9Ex_DrawIndexedPrimitiveUP: {
        struct d3d9_Device9Ex_DrawIndexedPrimitiveUP_params *p=block;
        assert(calls==2 && width && !bound_vb && state.busy && p->self==dev.hdr.native);
        assert(size==sizeof(*p) && p->primitive_type==4 && p->primitive_count==2);
        assert(p->stride==STRIDE && p->data==addr(vertices+OFF+FIRST*STRIDE));
        assert(!p->min_vertex_idx && p->vertex_count==4 && p->index_format==ib.nf_format);
        assert((uint64_t)p->data+p->vertex_count*STRIDE<=addr(vertices+sizeof(vertices)));
        assert(p->index_data==addr(state.scratch) && 6*width<=sizeof(state.scratch));
        for(unsigned j=0;j<6;j++){
            unsigned val=0;
            memcpy(&val,(const uint8_t*)(uintptr_t)p->index_data+j*width,width);
            assert(val==actual[j]-11);
            val=0;
            memcpy(&val,(const uint8_t*)indices+(1+j)*width,width);
            assert(val==actual[j]);
        }
        ++attempts; bound_ib=0; p->ret=code; break;
    }
    default:assert(0);
    }
    return bad && io_fail;
}
static int draw(void){
    struct d3d9shim_device before=dev;
    int done=nf_stream_draw(&dev,&state,4,2,width?-4:FIRST,!!width,!!width,&result);
    assert(!memcmp(&before,&dev,sizeof(dev)));
    return done;
}
static void skipped(void){
    assert(!draw() && !calls && !attempts && result==123);
}
int main(void) {
    D3DVERTEXELEMENT9 elems[]={{.Type=2},{.Type=2,.Offset=12},{.Stream=255}};
    assert(!nf_decl_width(NULL) && nf_decl_width(elems)==24);
    elems[1].Method=1; assert(!nf_decl_width(elems));
    elems[1].Method=0; elems[1].Stream=1; assert(!nf_decl_width(elems));
    elems[1].Stream=0; elems[1].Type=17; assert(!nf_decl_width(elems));
    D3DVERTEXELEMENT9 no_end[64]={{0}}; assert(!nf_decl_width(no_end));

    for(unsigned w=0;w<=4;w+=2) {
        setup(w);
        assert(draw()==1 && result==D3D_OK && attempts==1 && calls==(w?4u:3u));
        assert(bound_vb==vb.hdr.native && bound_ib==ib.hdr.native);
        assert(state.dp==!w && state.dip==!!w && !state.errors && !state.busy);
        assert(state.bytes==(w?4*STRIDE+6*w:6*STRIDE));
        assert(vb.nf_dirty && !vb.nf_locks);
        for(unsigned io=0;io<=1;io++) {
            for(unsigned n=1;n<=(w?4u:3u);n++) {
                setup(w); bad_mask=1u<<n; io_fail=io;
                int handled=draw();
                assert(!state.busy && !state.mode && state.errors==1 && !state.dp && !state.dip);
                if(n==1) {
                    assert(!handled && !attempts && calls==2 && bound_vb==vb.hdr.native);
                } else {
                    assert(handled && attempts==1 && calls==(w?4u:3u));
                    assert(result==(io?E_FAIL:BAD_CALL) && !state.known);
                    if(n==2) assert(bound_vb==vb.hdr.native && bound_ib==ib.hdr.native);
                    if(w && n==3) assert(bound_vb==vb.hdr.native);
                    assert(!draw() && attempts==1);
                }
            }
        }
        setup(w); bad_mask=(1u<<1)|(1u<<2);
        assert(draw() && !attempts && calls==2 && FAILED(result) && !state.mode);
    }
    setup(0); state.mode=1; assert(draw() && state.dp==1);
    setup(0); dev.vertex_declaration=NULL; state.fvf_width=nf_fvf_width(0x142);
    assert(state.fvf_width==24 && draw());
    assert(!nf_fvf_width(0x8002) && !nf_fvf_width(0x6) && !nf_fvf_width(0x902));
    assert(nf_fvf_width(0x144)==28);
    setup(0); nf_frequency(&state,0,3); assert(state.freq_bad && state.freq_seen); skipped();
    nf_frequency(&state,0,1); assert(!state.freq_bad && draw());
    setup(0); state.recording=1; nf_frequency(&state,1,7);assert(!state.freq_bad && state.freq_seen==2);
    setup(2); state.mode=1; skipped();
    setup(0); state.mode=0; skipped();
    setup(0); state.recording=1; skipped();
    setup(0); state.freq_bad=1; skipped();
    setup(0); state.busy=1; skipped();
    setup(0); state.known&=~NF_DECL_KNOWN; skipped();
    setup(2); state.known&=~NF_INDEX_KNOWN; skipped();
    setup(0); state.known&=~NF_VERTEX_KNOWN; skipped();
    setup(0); dev.stream_buffers[2]=&vb.hdr; skipped();
    setup(0); dev.vertex_declaration=NULL; skipped();
    setup(0); decl.nf_extent=STRIDE+1; skipped();
    setup(0); vb.nf_size--; skipped();
    setup(0); vb.nf_dirty=0; skipped();
    setup(2); dev.index_buffer=NULL; skipped();
    setup(2); ib.nf_format=0; skipped();
    setup(2); ib.nf_size=11; skipped();
    setup(0); dev.stream_offsets[0]=NF_TARGET_SIZE-8; skipped();
    setup(0); nf_note_lock(&vb,addr(vertices+400),400);
    assert(vb.nf_base==addr(vertices) && vb.nf_locks==1 && vb.nf_dirty);
    nf_original_draw(&dev,&state); assert(vb.nf_dirty);
    --vb.nf_locks; nf_original_draw(&dev,&state); assert(!vb.nf_dirty);
    nf_note_lock(&vb,addr(vertices+401),400); assert(!vb.nf_size); skipped();
    setup(0); nf_note_lock(&vb,1,1); skipped();
    setup(0); nf_note_lock(&vb,UINT32_MAX-1024,0); skipped();
    setup(0); nf_note_lock(&vb,addr(vertices),NF_TARGET_SIZE); skipped();
    setup(0); nf_note_lock(&vb,0x100,0); skipped();
    puts("PASS: mock DP/UP and indexed UP, 16/32-bit rebasing, guest shadow, restoration, validation, mirror lifetime and injected failures");
}
'''
with tempfile.TemporaryDirectory() as td:
    exe = td + '/test_stream'
    subprocess.run(['gcc', '-std=c11', '-O1', '-Wall', '-Wextra', '-Werror', '-no-pie',
                    '-fsanitize=address,undefined', '-fno-sanitize-recover=all',
                    '-I', str(here), '-x', 'c', '-', '-o', exe], input=c, text=True, check=True)
    subprocess.run([exe], check=True, env={**os.environ,'ASAN_OPTIONS':'detect_leaks=0'})
