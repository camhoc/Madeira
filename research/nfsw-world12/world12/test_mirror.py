"""Exercise Native 5 guest headers on Linux x86-64 with a model of DXMT 225.

The model covers managed CPU copies, write uploads, sibling locks and the
download threshold. Counts describe the test sequence, not a game benchmark.
"""
from pathlib import Path
import os
import subprocess
import tempfile

here = Path(__file__).resolve().parent
ops = (here / 'src/dxmt/src/d3d9shim/d3d9shim_ops.h').read_text()


def declaration(start):
    i = ops.index(start)
    return ops[i:ops.index('\n};', i) + 3] + '\n'


code = r'''
#define _GNU_SOURCE
#include <assert.h>
#include <pthread.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/mman.h>
typedef int32_t LONG, HRESULT;
typedef uintptr_t ULONG_PTR;
typedef struct { int32_t Pitch; uint32_t pBits; } D3DLOCKED_RECT;
#define E_FAIL ((HRESULT)0x80004005u)
#define BAD ((HRESULT)0x8876086cu)
#define D3D_OK 0
#define D3DPOOL_MANAGED 1
#define D3DFMT_DXT1 0x31545844u
#define D3DFMT_DXT3 0x33545844u
#define D3DFMT_DXT5 0x35545844u
#define D3DFMT_A8R8G8B8 21
#define D3DFMT_X8R8G8B8 22
#define D3DLOCK_READONLY 0x10u
#define D3DLOCK_NO_DIRTY_UPDATE 0x8000u
#define InterlockedExchangeAdd(p,x) __sync_fetch_and_add((p),(x))
#define InterlockedCompareExchange(p,x,y) __sync_val_compare_and_swap((p),(y),(x))

volatile LONG nf5_total;
#include "nf_mirror.h"
struct d3d9shim_device_extra { struct nf5_stats nf_m; };
struct d3d9shim_device { struct d3d9shim_device_extra *extra; };
#define D3D9SHIM_IMPL(d) (d)
static int d3d9shim_native_call(unsigned, void *, unsigned);
static unsigned warnings;
static void d3d9shim_log_once(const char *msg) {
    assert(msg && *msg);
    ++warnings;
}
''' + declaration('enum d3d9shim_op {')
for name in ['LockRect', 'UnlockRect']:
    code += declaration('struct d3d9_Texture9_' + name + '_params {')

code += r'''
#include "nf_guard.h"
_Static_assert(sizeof(struct d3d9_Texture9_LockRect_params)==32, "wire");
_Static_assert(sizeof(struct d3d9_Texture9_UnlockRect_params)==16, "wire");
_Static_assert(sizeof(D3DLOCKED_RECT)==8, "guest rect");
static uintptr_t low, high;
enum { PAGE=16384, N=6, ALL=(1<<N)-1, BYTES=10920 };
static const unsigned offsets[N+1]={0,8192,10240,10752,10880,10912,BYTES};
static const uint64_t handle=0x1234567887654321ull;
static struct nf5_tex tex;
static struct nf5_stats stats;
static struct {
    uint8_t cpu[BYTES], gpu[BYTES];
    unsigned uploaded, locks, stale, drains, retained, uploads;
    unsigned acquired, attempts, cleaned, writes, guard, calls;
    unsigned fail_at, transport;
    struct d3d9_Texture9_UnlockRect_params *original;
} host;

static void reset(int enabled) {
    nf5_release(&tex);
    assert(!nf5_total);
    memset(&host,0,sizeof(host));
    tex=(struct nf5_tex){0};
    stats=(struct nf5_stats){.enabled=enabled};
    warnings=0;
    nf5_init(&tex,&stats,128,128,N,0,D3DFMT_DXT1,D3DPOOL_MANAGED);
    if(enabled) assert(tex.mask==ALL && tex.charge==PAGE && stats.created==1);
    else assert(!tex.mask && !stats.created);
}
static void lock_level(unsigned lev) {
    assert(lev<N && !(host.locks & (1u<<lev)));
    if(host.stale) {
        assert(!host.locks);
        memcpy(host.cpu,host.gpu,BYTES);
        ++host.drains;
        host.stale=0;
    }
    host.locks|=1u<<lev;
}
static void finish(unsigned lev,int readonly) {
    assert(lev<N && (host.locks & (1u<<lev)));
    host.locks&=~(1u<<lev);
    if(readonly) return;
    unsigned start=offsets[lev];
    memcpy(host.gpu+start,host.cpu+start,offsets[lev+1]-start);
    ++host.uploads;
    host.uploaded|=1u<<lev;
    /* d3d9_texture.cpp: noteLevelUploaded/dropMirror on a resource
       outside the existing cache, with multiple levels allowed to map. */
    if(host.uploaded==ALL && !host.locks && !host.retained && host.drains<=4) {
        host.stale=1;
        host.uploaded=0;
        memset(host.cpu,0xcc,BYTES);
    }
}
static int d3d9shim_native_call(unsigned op,void *block,unsigned size) {
    int bad=(++host.calls==host.fail_at);
    if(op==D3D9OP_Texture9_LockRect) {
        struct d3d9_Texture9_LockRect_params *p=block;
        ++host.attempts;
        assert(size==sizeof(*p) && p->self==handle && !p->rect);
        assert(p->flags==D3DLOCK_READONLY && p->level<N && !host.guard);
        assert(host.original && host.original->Level!=p->level);
        assert(tex.written & (1u<<p->level));
        assert(p->locked_rect>=low && p->locked_rect<=high-sizeof(D3DLOCKED_RECT));
        if(bad && host.transport) return 1;
        if(bad || (host.locks & (1u<<p->level))) {
            p->ret=BAD;
            return 0;
        }
        lock_level(p->level);
        D3DLOCKED_RECT *out=(void *)(uintptr_t)p->locked_rect;
        uintptr_t ptr=(uintptr_t)(host.cpu+offsets[p->level]);
        assert(ptr<=UINT32_MAX);
        out->Pitch=256>>p->level;
        out->pBits=(uint32_t)ptr;
        host.guard=1u<<p->level;
        ++host.acquired;
        p->ret=D3D_OK;
        return 0;
    }
    assert(op==D3D9OP_Texture9_UnlockRect);
    struct d3d9_Texture9_UnlockRect_params *p=block;
    assert(size==sizeof(*p) && p->self==handle && p->Level<N);
    int readonly=(p!=host.original);
    if(readonly) {
        assert(host.guard==(1u<<p->Level));
        ++host.cleaned;
    } else ++host.writes;
    if(bad && host.transport) return 1;
    p->ret=bad?BAD:D3D_OK;
    if(!bad) {
        finish(p->Level,readonly);
        if(readonly) host.guard=0;
    }
    return 0;
}
static int unlock(unsigned lev, HRESULT *hr) {
    struct d3d9_Texture9_UnlockRect_params p={.self=handle,.Level=lev,.ret=E_FAIL};
    unsigned writes=host.writes;
    host.original=&p;
    int crossed=nf5_unlock(&tex,stats.enabled?&stats:NULL,&p);
    host.original=NULL;
    assert(host.writes==writes+1 && p.Level==lev && p.self==handle);
    *hr=p.ret;
    return crossed;
}
static void ok(unsigned lev) {
    HRESULT hr;
    assert(!unlock(lev,&hr) && hr==D3D_OK);
}
static void begin(unsigned lev) {
    unsigned before=host.drains;
    lock_level(lev);
    nf5_locked(&tex,&stats,lev,0,1,before!=host.drains);
}
static void prime(void) {
    for(unsigned i=0;i<N-1;i++) {
        begin(i);
        ok(i);
    }
    assert(!host.attempts && !host.locks);
}
static unsigned replay(int enabled,int retained,uint8_t *result) {
    reset(enabled);
    host.retained=retained;
    uint8_t expected[BYTES]={0};
    for(unsigned pass=0;pass<9;pass++) {
        for(unsigned j=0;j<N;j++) {
            unsigned k=pass%2?N-1-j:j;
            begin(k);
            /* A full-area mapping is not a promise to overwrite all bytes. */
            assert(!memcmp(expected,host.cpu,BYTES));
            for(unsigned i=offsets[k];i<offsets[k+1];i+=pass+1)
                host.cpu[i]=expected[i]=(uint8_t)(i+11*k+pass*31);
            ok(k);
            assert(!memcmp(expected,host.gpu,BYTES) && !host.locks && !host.guard);
        }
    }
    assert(host.uploads==9*N && host.writes==host.uploads);
    assert(host.acquired==host.cleaned && !warnings);
    if(enabled) {
        assert(stats.first==1 && stats.again==8*N && stats.guarded==8*N+1);
        assert(host.acquired==stats.guarded && !stats.tracked_slow && !stats.failures);
        assert(tex.held==PAGE && nf5_total==PAGE);
    } else assert(!host.attempts && !nf5_total);
    memcpy(result,host.gpu,BYTES);
    return host.drains;
}
static void eligibility(void) {
    struct d3d9shim_device d={0};
    struct d3d9shim_device_extra e={0};
    assert(!nf5_get(NULL) && !nf5_get(&d));
    d.extra=&e;
    assert(!nf5_get(&d));
    e.nf_m.enabled=1;
    assert(nf5_get(&d)==&e.nf_m);
    struct nf5_stats s={.enabled=1};
    struct nf5_tex t={0};
    nf5_init(&t,NULL,8,8,0,0,D3DFMT_DXT3,1);
    nf5_init(&t,&s,0,8,2,0,D3DFMT_DXT1,1);
    nf5_init(&t,&s,8,UINT32_MAX,2,0,D3DFMT_DXT1,1);
    nf5_init(&t,&s,2049,8,2,0,D3DFMT_DXT1,1);
    nf5_init(&t,&s,1,1,0,0,D3DFMT_DXT1,1);
    nf5_init(&t,&s,8,8,1,0,D3DFMT_DXT1,1);
    nf5_init(&t,&s,8,8,5,0,D3DFMT_DXT1,1);
    nf5_init(&t,&s,8,8,2,0x400,D3DFMT_DXT5,1);
    nf5_init(&t,&s,8,8,2,0,D3DFMT_DXT1,0);
    nf5_init(&t,&s,8,8,2,0,D3DFMT_DXT1,2);
    nf5_init(&t,&s,8,8,2,0,0xffffffff,1);
    nf5_init(&t,&s,2048,2048,0,0,D3DFMT_DXT1,1);
    nf5_init(&t,&s,256,256,0,0,D3DFMT_X8R8G8B8,1);
    assert(!t.mask && !t.charge && !s.created && !nf5_reserve(&t));
    nf5_init(&t,&s,1,2048,0,0,D3DFMT_DXT3,1);
    assert(t.mask==0xfff && t.charge==2*PAGE && s.created==1);
    nf5_init(&t,&s,8,8,2,0,D3DFMT_DXT1,1);
    assert(t.mask==0xfff && s.created==1);
    assert(nf5_bit(&t,11)==2048 && !nf5_bit(&t,12) && !nf5_bit(&t,UINT32_MAX));
    t=(struct nf5_tex){0};
    nf5_init(&t,&s,129,65,0,0,D3DFMT_DXT5,1);
    assert(t.mask==255 && t.charge==PAGE);
    t=(struct nf5_tex){0};
    nf5_init(&t,&s,128,128,0,0,D3DFMT_A8R8G8B8,1);
    assert(t.mask==255 && t.charge==6*PAGE);
    nf5_locked(&t,&s,0,D3DLOCK_READONLY,1,1);
    nf5_locked(&t,&s,1,D3DLOCK_NO_DIRTY_UPDATE,1,1);
    nf5_locked(&t,&s,2,0,0,1);
    nf5_locked(&t,&s,UINT32_MAX,0,1,1);
    nf5_locked(&t,NULL,0,0,1,1);
    assert(!t.writing && !s.tracked && !s.tracked_slow);
    nf5_locked(&t,&s,3,0,1,1);
    assert(t.writing==8 && s.tracked==1 && s.tracked_slow==1);
}
static void budget(void) {
    reset(1);
    static struct nf5_tex other[NF5_BUDGET/PAGE];
    unsigned count=sizeof(other)/sizeof(other[0]);
    for(unsigned i=0;i<count;i++) {
        other[i].charge=PAGE;
        assert(nf5_reserve(&other[i]) && nf5_reserve(&other[i]));
    }
    assert(nf5_total==NF5_BUDGET && !nf5_reserve(&tex));
    prime();
    begin(N-1);
    ok(N-1);
    assert(host.stale && !host.attempts && stats.limited==1 && !tex.held);
    nf5_release(other);
    nf5_release(other);
    assert(nf5_total==NF5_BUDGET-PAGE);
    begin(0);
    ok(0);
    assert(stats.tracked_slow==1 && host.drains==1 && stats.guarded==1);
    assert(nf5_total==NF5_BUDGET && tex.held==PAGE);
    for(unsigned i=0;i<count;i++) nf5_release(&other[i]);
    nf5_release(&tex);
    nf5_release(&tex);
    assert(!nf5_total);
}
static void fallback(void) {
    for(unsigned stage=1;stage<=3;stage++) for(unsigned io=0;io<=1;io++) {
        reset(1);
        prime();
        begin(N-1);
        host.fail_at=host.calls+stage;
        host.transport=io;
        HRESULT hr;
        int crossed=unlock(N-1,&hr);
        assert(host.writes==N && host.attempts==1 && !stats.guarded);
        assert(crossed==(stage==2 && io));
        assert(hr==(stage==2?(io?E_FAIL:BAD):D3D_OK));
        if(stage==1) {
            assert(stats.busy==1 && !host.acquired && !host.cleaned && !host.locks);
            assert(host.stale && !stats.failures);
        } else {
            assert(host.acquired==1 && host.cleaned==1 && !tex.mask && stats.failures==1);
            assert(warnings==(stage==3));
            if(stage==2) assert(!host.guard && host.locks==(1u<<(N-1)));
            else assert(host.locks==host.guard && host.guard==1 && host.uploads==N);
        }
    }
    reset(1);
    prime();
    /* Existing game read lock on sibling: no ownership of its unlock. */
    lock_level(0);
    nf5_locked(&tex,&stats,0,D3DLOCK_READONLY,1,0);
    begin(N-1);
    ok(N-1);
    assert(stats.busy==1 && !host.acquired && !host.cleaned && host.locks==1);
    finish(0,1);
    assert(!host.stale);
    reset(1);
    begin(0);
    for(unsigned i=1;i<N;i++) {
        begin(i);
        ok(i);
    }
    assert(!host.attempts && host.locks==1);
    ok(0);
    assert(stats.guarded==1 && !host.locks && !host.stale);
    begin(2);
    begin(3);
    ok(2);
    assert(stats.guarded==1 && host.locks==8);
    ok(3);
    assert(stats.guarded==2 && !host.locks && !host.stale);
}
static void *run(void *arg) {
    (void)arg;
    uint8_t base[BYTES], enabled[BYTES];
    eligibility();
    unsigned unheld=replay(0,0,base);
    unsigned held=replay(1,0,enabled);
    assert(unheld==5 && held==0 && !memcmp(base,enabled,BYTES));
    assert(!replay(0,1,base) && !replay(1,1,enabled) && !memcmp(base,enabled,BYTES));
    budget();
    fallback();
    nf5_release(&tex);
    assert(!nf5_total);
    printf("PASS: mock DXMT 225, 9 updates of 6 mips, identical bytes, modeled drains "
           "%u -> %u outside host cache. Eligibility, concurrent mip locks, limits, teardown, "
           "injected transport and HRESULT errors passed.\n",unheld,held);
    return NULL;
}
int main(void) {
    /* The helper passes an actual stack pointer over a 32-bit wire. Run it
       on a genuine low-address thread stack so the mock can write the result. */
    size_t size=4u<<20;
    void *stack=mmap(NULL,size,PROT_READ|PROT_WRITE,
                     MAP_PRIVATE|MAP_ANONYMOUS|MAP_32BIT,-1,0);
    assert(stack!=MAP_FAILED);
    low=(uintptr_t)stack;
    high=low+size;
    assert(high<=UINT32_MAX);
    pthread_attr_t attr;
    pthread_t tid;
    assert(!pthread_attr_init(&attr));
    assert(!pthread_attr_setstack(&attr,stack,size));
    assert(!pthread_create(&tid,&attr,run,NULL));
    assert(!pthread_join(tid,NULL));
    assert(!pthread_attr_destroy(&attr));
    assert(!munmap(stack,size));
    return 0;
}
'''
with tempfile.TemporaryDirectory() as td:
    exe = Path(td) / 'test_mirror'
    subprocess.run(['gcc', '-std=c11', '-O1', '-Wall', '-Wextra', '-Werror', '-no-pie',
                    '-pthread', '-fsanitize=address,undefined', '-fno-sanitize-recover=all',
                    '-I', str(here), '-x', 'c', '-', '-o', exe], input=code, text=True, check=True)
    subprocess.run([exe], check=True, env={**os.environ,
                    'ASAN_OPTIONS': 'detect_leaks=0:detect_stack_use_after_return=0'})
