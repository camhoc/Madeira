"""Host regression test for the actual i386 lifetime code. No game binaries used."""
import os, subprocess,tempfile,re
from pathlib import Path
src=Path('src/dxmt/src/d3d9shim')
def get(s,a,b):
    start=s.index(a)
    return s[start:s.index(b,start+len(a))]
def body(s,a):
    return get(s,a,'\n}')+'\n}\n'
header=(src/'d3d9shim_object.h').read_text()
gen=(src/'d3d9shim_objects_gen.h').read_text()
ops=(src/'d3d9shim_ops.h').read_text()
def harness(code, stock=False):
    types=get(gen,'enum d3d9shim_kind {','/* ----------------')
    types+=get(header,'#define D3D9SHIM_F_SUBRESOURCE','#define D3D9SHIM_IMPL')+'\n#define D3D9SHIM_IMPL(obj) ((struct d3d9shim_impl *)(void *)(obj))\n'
    methods=body(ops,'enum d3d9shim_op {').rstrip()+';\n'
    wrapper=get(code,'static struct d3d9shim_object *\ncreate_wrapper(', '/* ----------------')
    for struct in sorted(set(re.findall(r'struct (d3d9_\w+_params)',wrapper))):
        methods+=body(ops,'struct '+struct+' {').rstrip()+';\n'
    tables=get(code,'static unsigned int\nhash_of','/* ----------------')
    alloc=get(code,'static struct d3d9shim_impl *\nobj_alloc_nolock','/* The locking')
    fields=get(code,'static struct d3d9shim_object *\ndevice_field','/* ----------------')
    refs=get(code,'static void obj_destroy(struct d3d9shim_impl *impl);','static void\nobj_native_release(')
    destroy=get(code,'static void\ndrop_child(', 'uint64_t\nd3d9shim_obj_native(')
    reset='' if stock else get(code,'static unsigned int\nnfsw_drop_unused(', 'struct d3d9shim_device_extra *\nd3d9shim_extra(')
    adopt=body(code,'static struct d3d9shim_object *\nadopt_child(')
    bind=body(code,'static void\nbind_slot(')
    return r'''
#include <stddef.h>
#include <stdint.h>
#include <stdlib.h>
#include <assert.h>
#include <string.h>
#include <stdio.h>
/* Queue lifetime is covered separately in test_queue.py. */
#define nf6_close(d) assert((d)->hdr.kind==D3D9SHIM_KIND_DEVICE)
typedef unsigned long ULONG;
typedef int32_t LONG;
enum { D3DFMT_DXT1=0x31545844, D3DFMT_DXT3=0x33545844, D3DFMT_DXT5=0x35545844, D3DFMT_A8R8G8B8=21, D3DFMT_X8R8G8B8=22, D3DPOOL_MANAGED=1, D3DLOCK_NO_DIRTY_UPDATE=0x8000, D3DLOCK_READONLY=0x10 };
#define InterlockedCompareExchange(p,v,c) __sync_val_compare_and_swap(p,c,v)
#define InterlockedExchangeAdd(p,v) __sync_fetch_and_add(p,v)
volatile LONG nf5_total;
typedef void *HDC;
typedef void *HANDLE;
#define D3DUSAGE_RENDERTARGET 1
#define D3DUSAGE_DEPTHSTENCIL 2
''' + types + methods + r'''
struct d3d9shim_device_extra { int fake; };
static struct {const void *vtbl; unsigned release_op,type_value;} d3d9shim_kinds[D3D9SHIM_KIND_COUNT];
#define D3D9SHIM_HASH_BUCKETS '''+re.search(r'^#define D3D9SHIM_HASH_BUCKETS (\d+u)$',code,re.M).group(1)+r'''
static struct d3d9shim_impl *d3d9shim_hash[D3D9SHIM_HASH_BUCKETS];
static unsigned allocations, fail, nout, events[1024], gone;
static void *new_mock(size_t n) {
    if(fail){fail=0;return NULL;}
    void *p=calloc(1,n); assert(p); allocations++;return p;
}
static void free_mock(void *p){assert(p && allocations); allocations--; free(p);}
#define HeapAlloc(h,f,s) new_mock(s)
#define HeapFree(h,f,p) free_mock(p)
static int depth;
static void table_lock(void){depth++;}
static void table_unlock(void){assert(depth>0);depth--;}
static void d3d9shim_window_on_device_destroy(struct d3d9shim_device *d){assert(d); ++gone;}
static void obj_native_release(struct d3d9shim_impl *impl){
    assert(nout<1024); events[nout++]=impl->o.hdr.kind;
}
static int __wine_dbg_output(const char *s){return s!=NULL;}
static struct d3d9shim_object *receiver;
static struct d3d9shim_object *note_receiver(void){return receiver;}
static unsigned note_op(void){return D3D9OP_Device9Ex_EndStateBlock;}
static const void *note_block(void){return NULL;}
void d3d9shim_device_invalidate_children(struct d3d9shim_device *dev);
''' +tables+alloc+fields+refs+destroy+wrapper+adopt+bind+reset+r'''
typedef struct d3d9shim_object Obj;
#define SB D3D9SHIM_KIND_STATEBLOCK
#define DEV D3D9SHIM_KIND_DEVICE
#define D9 D3D9SHIM_KIND_D3D9
static Obj *device(unsigned n) {
    assert(!allocations && !depth); nout=gone=0;
    struct d3d9shim_impl *d9=obj_alloc_nolock(D9,1,NULL,0);
    struct d3d9shim_impl *d=obj_alloc_nolock(DEV,2,&d9->o.hdr,0);
    d->o.device.d3d9=&d9->o.hdr;
    d3d9shim_obj_addref(&d9->o.hdr);
    d3d9shim_obj_release(&d9->o.hdr);
    receiver=&d->o.hdr;
    while(--n) d3d9shim_obj_addref(receiver);
    return receiver;
}
static void done(void){
    assert(gone==1 && depth==0 && !allocations);
    for(unsigned i=0;i<D3D9SHIM_HASH_BUCKETS;i++)assert(!d3d9shim_hash[i]);
}
#ifndef STOCK
/* A native table entry holds one COM reference until final Release. Use
 * the guest registry as a stand-in for that reference, with implicit
 * swapchain (3), back buffer (4) and auto-depth (5) as distinct handles. */
static struct d3d9shim_swapchain *implicit_chain(struct d3d9shim_device *dev){
    Obj *sc=adopt_child(&dev->hdr,D3D9SHIM_KIND_SWAPCHAIN,3,D3D9SHIM_F_IMPLICIT);
    dev->swapchains[0]=sc; dev->swapchain_count=1;
    assert(sc && !sc->refcount && !dev->hdr.priv_refcount);
    return &D3D9SHIM_IMPL(sc)->o.swapchain;
}
static Obj *implicit_surface(Obj *owner,unsigned handle){
    Obj *s=adopt_child(owner,D3D9SHIM_KIND_SURFACE,handle,D3D9SHIM_F_IMPLICIT);
    assert(s && d3d9shim_obj_addref(s)==1);
    assert(d3d9shim_obj_release(s)==0);
    return s;
}
static void reset_alias(int rt_first,int held,int teardown){
    Obj *d=device(1);
    struct d3d9shim_device *dev=&D3D9SHIM_IMPL(d)->o.device;
    struct d3d9shim_swapchain *sc=implicit_chain(dev);
    if(held) assert(d3d9shim_obj_addref(&sc->hdr)==1);
    for(unsigned i=0;i<100;i++){
        unsigned start=nout;
        if(rt_first) dev->render_targets[0]=implicit_surface(d,4);
        sc->back_buffers[0]=implicit_surface(&sc->hdr,4);
        sc->back_buffer_count=1;
        if(!rt_first) dev->render_targets[0]=implicit_surface(d,4);
        Obj *bb=sc->back_buffers[0];
        assert(bb==dev->render_targets[0] && bb->priv_refcount==2);
        dev->depth_stencil=implicit_surface(d,5);
        assert(!d->priv_refcount && nout==start);
        if(teardown){
            assert(!d3d9shim_obj_release(d));
            assert(nout==5 && events[4]==DEV);
            done(); return;
        }
        if(held){
            assert(d3d9shim_obj_addref(bb)==1 && d->refcount==3);
            assert(nfsw_prepare_reset(dev)==1); /* depth only */
            assert(!dev->depth_stencil && !d3d9shim_obj_lookup(5));
            assert(dev->render_targets[0]==bb && sc->back_buffers[0]==bb);
            assert(d3d9shim_obj_lookup(4)==D3D9SHIM_IMPL(bb));
            assert(bb->refcount==1 && bb->priv_refcount==2 && nout==start+1);
            unsigned int inventory[7]={0}; nfsw_reset_inventory(dev,inventory); assert(inventory[0]==1 && inventory[1]==0);
            /* The live app reference must still prevent a non-Ex reset. */
            assert(!nfsw_prepare_reset(dev));
            assert(!d3d9shim_obj_release(bb) && d->refcount==2);
        }
        assert(nfsw_prepare_reset(dev)==(held?2u:3u));
        assert(!d3d9shim_obj_lookup(4) && !d3d9shim_obj_lookup(5));
        assert(!sc->back_buffers[0] && !dev->render_targets[0] && !dev->depth_stencil);
        assert(!nfsw_prepare_reset(dev) && nout==start+2);
        assert(events[start]==D3D9SHIM_KIND_SURFACE && events[start+1]==D3D9SHIM_KIND_SURFACE);
        nfsw_finish_reset(dev);
        assert(dev->swapchains[0]==&sc->hdr && sc->hdr.refcount==held);
        assert(sc->hdr.priv_refcount==1 && d->refcount==1+held && !d->priv_refcount);
    }
    if(held) assert(!d3d9shim_obj_release(&sc->hdr) && d->refcount==1);
    assert(!d3d9shim_obj_release(d) && nout==203);
    done();
}
static void reset_bindings(void){
    Obj *d=device(1);
    struct d3d9shim_device *dev=&D3D9SHIM_IMPL(d)->o.device;
    Obj *tex=d3d9shim_obj_from_native(D3D9SHIM_KIND_TEXTURE,10);
    Obj *vb=d3d9shim_obj_from_native(D3D9SHIM_KIND_VERTEXBUFFER,11);
    Obj *ib=d3d9shim_obj_from_native(D3D9SHIM_KIND_INDEXBUFFER,12);
    Obj *ps=d3d9shim_obj_from_native(D3D9SHIM_KIND_PIXELSHADER,13);
    bind_slot(&dev->textures[0],10); bind_slot(&dev->textures[1],10);
    bind_slot(&dev->stream_buffers[1],11); bind_slot(&dev->index_buffer,12);
    bind_slot(&dev->pixel_shader,13);
    dev->stream_offsets[1]=128; dev->stream_strides[1]=24;
    assert(!d3d9shim_obj_release(tex) && !d3d9shim_obj_release(vb));
    assert(!d3d9shim_obj_release(ib) && !nout);
    assert(nfsw_prepare_reset(dev)==4 && nout==3);
    assert(!dev->textures[0] && !dev->textures[1] && !dev->stream_buffers[1] && !dev->index_buffer);
    assert(dev->pixel_shader==ps && ps->refcount==1 && ps->priv_refcount==1);
    nfsw_finish_reset(dev);
    assert(!dev->stream_offsets[1] && !dev->stream_strides[1]);
    assert(!dev->pixel_shader && !ps->priv_refcount && ps->refcount==1);
    assert(d3d9shim_obj_lookup(13)==D3D9SHIM_IMPL(ps));
    assert(!d3d9shim_obj_release(ps) && !d3d9shim_obj_release(d)); done();
}
#endif
static void replay(void) {
    /* Model the 66 child creations observed before the crash as successful,
     * with distinct handles. Public host refs and returned handles are not in the trace.
     * Each of the 3 temporary state blocks is released once in observed order. */
    Obj *d=device(3),*o[200]={0};
    unsigned nr=0;
    for(unsigned i=0;i<sizeof(steps)/sizeof(steps[0]);i++){
        const unsigned k=steps[i].kind, pos=steps[i].index;
        if(k==0){
            assert(nr && o[nr-1] && o[nr-1]->kind==SB);
            d3d9shim_obj_release(o[--nr]);
            assert(gone==0 && d->refcount==(int32_t)(nr+3));
            printf("After #%u: device alive, state blocks released=%u, modeled device refs=%d\n",pos,nout,d->refcount);
        }else{
            o[nr++]=d3d9shim_obj_from_native(k,1000+pos);
            assert(o[nr-1] && d->refcount==(int32_t)(nr+3));
        }
    }
    assert(nr==63 && nout==3 && !gone);
    while(nr)d3d9shim_obj_release(o[--nr]);
    assert(d->refcount==3 && nout==66 && gone==0);
    for(int i=2;i>=0;--i) assert(d3d9shim_obj_release(d)==(unsigned)i);
    assert(events[nout-1]==DEV && nout==68);done();
}
int main(void){
    Obj *d=device(3);
    Obj *b=d3d9shim_obj_from_native(SB, 100);
    assert(b && b->refcount==1);
    /* Both variants keep an external interface reference for this first test.
     * The full modified-only replay also tests early interface release. */
    Obj *root = d->parent; d3d9shim_obj_addref(root);
#ifdef STOCK
    assert(d->refcount==3);
    printf("Control: first state block does not hold a device reference (%d, expected 4)\n",d->refcount);
    d3d9shim_obj_release(b);d3d9shim_obj_release(d);d3d9shim_obj_release(d);d3d9shim_obj_release(root);done();return 0;
#else
    assert(d->refcount==4);
    assert(d3d9shim_obj_from_native(SB,100)==b && b->refcount==2 && d->refcount==4);
    assert(d3d9shim_obj_release(b)==1 && d->refcount==4);
    assert(d3d9shim_obj_release(b)==0 && d->refcount==3 && events[0]==SB);
    fail=1;assert(!d3d9shim_obj_from_native(SB,101) && d->refcount==3);
    while(d3d9shim_obj_release(d)){} d3d9shim_obj_release(root); done();
    replay();
    for(unsigned k=2;k<D3D9SHIM_KIND_COUNT;k++){
        d=device(1);
        b=d3d9shim_obj_from_native(k,3);
        assert(b && d->refcount==2);
        assert(d3d9shim_obj_release(d)==1 && !gone);
        assert(!d3d9shim_obj_release(b));
        assert(events[0]==k && events[nout-1]==DEV); done();
    }
    d=device(1);
    b=d3d9shim_obj_from_native(D3D9SHIM_KIND_PIXELSHADER,3);
    D3D9SHIM_IMPL(d)->o.device.pixel_shader=b;
    d3d9shim_obj_addref_private(b);
    for(int j=0;j<10000;j++){
        assert(d->refcount==2);
        assert(!d3d9shim_obj_release(b) && d->refcount==1 && !nout);
        assert(d3d9shim_obj_from_native(D3D9SHIM_KIND_PIXELSHADER,3)==b);
    }
    assert(d3d9shim_obj_release(d)==1);
    assert(!d3d9shim_obj_release(b));done();
    d=device(1);
    Obj *tex=d3d9shim_obj_from_native(D3D9SHIM_KIND_TEXTURE,3);
    Obj *sub=adopt_child(tex,D3D9SHIM_KIND_SURFACE,4,D3D9SHIM_F_SUBRESOURCE);
    assert(!sub->refcount && d->refcount==2);
    assert(d3d9shim_obj_addref(sub)==2 && d->refcount==2);
    assert(d3d9shim_obj_release(sub)==1 && d->refcount==2);
    d3d9shim_obj_release_private(sub);
    D3D9SHIM_IMPL(tex)->nf_t.charge=16384;
    assert(nf5_reserve(&D3D9SHIM_IMPL(tex)->nf_t) && nf5_total==16384);
    d3d9shim_obj_release(tex);
    assert(!nf5_total);
    assert(d->refcount==1); d3d9shim_obj_release(d);done();
    puts("PASS: public/private ownership, 13 child kinds, cached identity, allocation failure, child-first cleanup, subresources, 10000 reacquisitions");
    for(int rt_first=0;rt_first<=1;rt_first++){
        reset_alias(rt_first,0,0);
        reset_alias(rt_first,1,0);
        reset_alias(rt_first,0,1);
    }
    reset_bindings();
    puts("PASS: 400 reset cycles, both RT/BB orders, aliasing, app-held surfaces, teardown without reset, texture/stream/index and shader bindings");
    return 0;
#endif
}
'''
steps=Path('steps.h').read_text()
with tempfile.TemporaryDirectory() as t:
 for name,path in [('control',Path('control')),('modified',src)]:
    sample=harness((path/'d3d9shim_object.c').read_text(),stock=(name=='control')).replace('static void replay(void)',steps+'\nstatic void replay(void)')
    cmd=['gcc','-std=c11','-O1','-Wall','-Werror','-Wno-unused-function','-fno-sanitize-recover=all','-fsanitize=address,undefined','-no-pie','-x','c','-o',t+'/ref','-']
    if name=='control':cmd.insert(1,'-DSTOCK')
    subprocess.run(cmd,text=True,input=sample,check=True)
    subprocess.run([t+'/ref'],check=True,env={**os.environ,'ASAN_OPTIONS':'detect_leaks=0'})
