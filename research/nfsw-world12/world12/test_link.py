"""Model creation, locking, unlock and reporting through compiled generated bodies."""
import subprocess, tempfile, os
from pathlib import Path
src=Path('src/dxmt/src/d3d9shim')
ops=(src/'d3d9shim_ops.h').read_text()
thunks=(src/'d3d9shim_thunks.c').read_text()
custom=(src/'d3d9shim_custom.c').read_text()
def body(s,key):
    i=s.index(key)
    return s[i:s.index('\n}',i)+2]+'\n'
def decl(key):
    return body(ops,key).strip()+';\n'
# Same simulated wire and system types as test_mirror.py.
p=Path('test_mirror.py').read_text().split("code = r'''",1)[1]
c=p[:p.index('struct d3d9shim_device_extra')]+r'''
#define D3D9SHIM_IMPL(x) (x)
#define STDMETHODCALLTYPE
#define FAILED(hr) ((hr)<0)
#define D3D9SHIM_KIND_TEXTURE 3
typedef uint32_t UINT,DWORD,D3DFORMAT,D3DPOOL,RECT;
typedef void *HANDLE;
struct d3d9shim_device_extra {
    struct nf5_stats nf_m;
    struct {struct {unsigned slow;} locks;} nf_cache;
};
struct d3d9shim_object {uint64_t native;};
typedef struct d3d9shim_texture {struct d3d9shim_object hdr;struct nf5_tex nf_t;} IDirect3DTexture9;
typedef struct d3d9shim_device {struct d3d9shim_object hdr; struct d3d9shim_device_extra *extra;} IDirect3DDevice9Ex;
static struct d3d9shim_device_extra e;
static IDirect3DDevice9Ex dev={{17},&e};
static IDirect3DTexture9 surface={{22},{0}};
static struct d3d9shim_device *d3d9shim_device_of(struct d3d9shim_object *o){
    assert(o==&dev.hdr || o==&surface.hdr);return &dev;
}
static void *d3d9shim_obj_from_native(unsigned kind,uint64_t native){
    assert(kind==3 && native==22);return &surface;
}
static HRESULT d3d9shim_flush(IDirect3DDevice9Ex *d){assert(d==&dev);return 0;}
static void d3d9shim_log_once(const char *s){assert(s && 0);}
static int64_t nf4_lock_start(IDirect3DDevice9Ex *d){assert(d==&dev);return 1;}
static void nf4_lock_end(IDirect3DDevice9Ex *d,int64_t t,unsigned kind,unsigned flags,unsigned full){
    assert(d==&dev && t==1 && !kind && !flags && full);++e.nf_cache.locks.slow;
}
static unsigned prints;
static void __wine_dbg_output(const char *s) {
    ++prints;assert(strstr(s,"[nfsw-mirror] frames=120 new=1 tracked=12 slow=12 reuse=6 closing=7 guarded=7 first=1 limited=0 busy=0 errors=0 chargedKiB=16 "));
}
''' + decl('enum d3d9shim_op {')
methods=['Device9Ex_CreateTexture','Texture9_LockRect','Texture9_UnlockRect']
for m in methods: c+=decl('struct d3d9_'+m+'_params {')
c+=r'''
static unsigned locks, writes, reads;
static int d3d9shim_native_call(unsigned op,void *block,unsigned size){
    if(op==D3D9OP_Device9Ex_CreateTexture){
        struct d3d9_Device9Ex_CreateTexture_params *p=block;
        assert(p->self==17 && size==sizeof(*p) && p->levels==6);
        p->texture=22; p->ret=0; return 0;
    }
    if(op==D3D9OP_Texture9_LockRect){
        struct d3d9_Texture9_LockRect_params *p=block;
        assert(p->self==22 && size==sizeof(*p) && p->level<6 && !(locks&(1u<<p->level)));
        locks|=1u<<p->level;
        if(p->flags==D3DLOCK_READONLY) ++reads;
        else {assert(!p->flags); ++writes;}
        p->ret=0;return 0;
    }
    struct d3d9_Texture9_UnlockRect_params *p=block;
    assert(op==D3D9OP_Texture9_UnlockRect && size==sizeof(*p) && p->self==22 && p->Level<6);
    assert(locks&(1u<<p->Level)); locks&=~(1u<<p->Level);
    p->ret=0; return 0;
}
#include "nf_guard.h"
''' + body(custom,'static void nf5_report(')
for m in methods:c+=body(thunks,'static HRESULT STDMETHODCALLTYPE d3d9shim_'+m+'(')
c+=r'''
int main(void){
    for (unsigned mode=0;mode<4;mode++){
        IDirect3DTexture9 *t=NULL;
        HANDLE shared=NULL;
        unsigned active=mode==1;
        surface.nf_t=(struct nf5_tex){0};reads=writes=prints=0;
        e.nf_m=(struct nf5_stats){.enabled=mode!=0};
        assert(!d3d9shim_Device9Ex_CreateTexture(&dev,128,128,6,mode==3,D3DFMT_DXT1,
            D3DPOOL_MANAGED,&t,mode==2?&shared:NULL) && t==&surface);
        assert(e.nf_m.created==active);
        for(unsigned j=0;j<12;++j){
            D3DLOCKED_RECT r={0};
            unsigned k=5-(j%6);
            assert(!d3d9shim_Texture9_LockRect(t,k,&r,NULL,0));
            assert(!d3d9shim_Texture9_UnlockRect(t,k));
            assert(!locks);
        }
        assert(writes==12 && reads==active*7 && nf5_total==(LONG)(active*16384));
        if(mode<2){
            for(unsigned j=0;j<120;++j)nf5_report(&e.nf_m);
            assert(prints==active && e.nf_m.enabled==active && !e.nf_m.tracked);
        }
        nf5_release(&t->nf_t);
        assert(!nf5_total);
    }
    puts("PASS: generated CreateTexture, LockRect, UnlockRect and mirror report, descending mip order, shared, off and usage exclusions");
}
'''
with tempfile.TemporaryDirectory() as td:
    exe=td+'/integration'
    subprocess.run(['gcc','-std=c11','-O2','-Wall','-Wextra','-Werror','-fsanitize=address,undefined','-fno-sanitize-recover=all','-no-pie','-x','c','-o',exe,'-'],input=c,text=True,check=True)
    subprocess.run([exe],check=True,env={**os.environ,'ASAN_OPTIONS':'detect_leaks=0'})
