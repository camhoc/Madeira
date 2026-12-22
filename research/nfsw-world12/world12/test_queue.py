#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Run the actual Native6 guest queue and C host together under GCC ASan/UBSan.

Only Windows helpers and device methods are simulated. The synthetic crossing
counts compare identical command traces, not frame times or device performance.
"""
from pathlib import Path
import os
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent
abi = (ROOT / 'd3d9shim/d3d9shim_ops.h').read_text()
wire = (ROOT / 'wire.h').read_text()
# Extract the generated fixed-width parameter types without Windows headers.
parts = [r'''
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "wire.h"
#include "nf_state.h"
''']
parts += re.findall(r'^#define D3D9SHIM_(?:API_HASH|OP_COUNT) .+$', abi, re.M)
parts.append(re.search(r'enum d3d9shim_op \{.*?\n\};', abi, re.S)[0])
for name in re.findall(r'X\((\w+),', wire):
    parts.append(re.search(r'struct d3d9_Device9Ex_' + name + r'_params \{.*?\n\};', abi, re.S)[0])

parts.append(r'''
#define DEV 0x1234567800000040ull
#define TEX 0x1234567800000080ull
#define FAIL ((int32_t)0x8876086cu)
struct extra { struct { unsigned mode; } nf_s; };
struct d3d9shim_device { struct { uint64_t native; } hdr; struct extra *extra; };
static struct extra ex;
static struct d3d9shim_device dev={{DEV},&ex}, other={{DEV+1},&ex};
static struct nf4_cache cache;
static int threads[2];
static unsigned thread_index;
static char logline[300];
#define NF6_THREAD() (&threads[thread_index])
#define NF6_OUT(s) ((void)snprintf(logline,sizeof(logline),"%s",(s)))
#define D3D9SHIM_IMPL(x) (x)
#define __wine_unixlib_handle 47
static int32_t dispatch(unsigned,unsigned,void *);
#define __wine_unix_call_dispatcher dispatch
#include "d3d9shim/nf6_guest.h"
int32_t nf6_entry(void *);

struct method { unsigned bytes,ret,kind; int32_t (*call)(void *); };
static int32_t native(unsigned op,void *block);
#define WRAP(name,id,sz,at,k) \
    int32_t _d3d9_Device9Ex_##name(void *p){return native(id,p);}
NF6_OPS(WRAP)
int32_t _d3d9_Device9Ex_DrawPrimitiveUP(void *p){(void)p;abort();}
int32_t _d3d9_Device9Ex_DrawIndexedPrimitiveUP(void *p){(void)p;abort();}
#define META(name,id,sz,at,k) [id]={sz,at,k,_d3d9_Device9Ex_##name},
static const struct method methods[324]={NF6_OPS(META)};
static float shader[32*4];
struct event {unsigned op; unsigned char input[40],extra[sizeof(shader)];};
static struct event events[1600], reference[1600];
static unsigned nevents,packets,direct,alive,inject_op,fail_transport,no_seal;
static int32_t injected_hr,injected_rc;
static unsigned char *ptr(void *block,unsigned offset){return (unsigned char *)block+offset;}
static uint32_t get(void *p,unsigned at){uint32_t x;memcpy(&x,ptr(p,at),4);return x;}
static void put(void *p,unsigned at,uint32_t x){memcpy(ptr(p,at),&x,4);}

int32_t _d3d9_init(void *p){
    struct nf6_init *v=p;
    assert(v->api==NF6_API && v->version==1 && v->ptr==4 && v->ops==324);
    v->answer=NF6_API;v->status=0;return 0;
}
static int32_t dispatch(unsigned handle,unsigned op,void *p){
    assert(handle==47 && op==D3D9OP_init && p==&q6.p && q6.busy);
    ++packets;
    if(fail_transport)return NF6_BAD;
    int32_t rc=nf6_entry(p);
    if(no_seal)q6.p.seal=0;
    return rc;
}
static int32_t native(unsigned op,void *block){
    assert(nevents<1600 && alive);
    const struct method *m=&methods[op];
    struct event *e=&events[nevents++];
    e->op=op;
    memcpy(e->input,block,m->ret);
    uint64_t self;memcpy(&self,block,8);assert(self==DEV);
    if(op==88){uint64_t t;memcpy(&t,ptr(block,8),8);assert(t==TEX);}
    if(m->kind>1){
        unsigned n=get(block,16);
        const void *data=(const void *)(uintptr_t)get(block,12);
        assert(n && n<=32 && get(block,8)+n<=m->kind);
        if(q6.busy)assert(data==ptr(block,m->bytes));
        else assert(data==shader);
        memcpy(e->extra,data,16*n);
        put(e->input,12,0); /* compare pointed-to contents, not storage addresses */
    }
    put(block,m->ret,inject_op==op?(uint32_t)injected_hr:0);
    return inject_op==op?injected_rc:0;
}
static void start(unsigned modern,unsigned enable){
    if(q6.dev)nf6_close(q6.dev);
    memset(&q6,0,sizeof(q6));memset(events,0,sizeof(events));
    thread_index=nevents=packets=direct=inject_op=fail_transport=no_seal=0;
    injected_hr=injected_rc=0;alive=1;
    struct nf6_init v={NF6_API,NF6_QUERY,1,4,324,0};
    assert(!(modern?nf6_entry(&v):_d3d9_init(&v)));
    q6.negotiated=v.answer==NF6_ACK;
    assert(q6.negotiated==modern);
    nf4_init(&cache,1);ex.nf_s.mode=2;
    nf6_open(&dev,&cache,enable);
    assert(q6.on==(modern && enable));
}
static int32_t submit(unsigned op,unsigned value){
    const struct method *m=&methods[op];
    uint64_t self=DEV,t=TEX;
    unsigned char b[40]={0};
    assert(m->call && m->bytes<=sizeof(b));memcpy(b,&self,8);
    if(m->kind>1){
        for(unsigned j=0;j<value*4;++j)shader[j]=(float)(op*100+j+value);
        put(b,8,m->kind-value);put(b,12,(uint32_t)(uintptr_t)shader);put(b,16,value);
    }else if(op==88)memcpy(b+8,&t,8);
    else if(op==80){put(b,8,7);put(b,12,value);}
    else if(op==104 || op==105){put(b,8,4);put(b,m->ret-4,2);}
    else put(b,8,value);
    put(b,m->ret,0xfefefefeu);
    int rc=nf6_record_call(&dev,op,b,m->bytes,m->ret,m->kind);
    if(rc==-1){
        nf6_direct();++direct;rc=m->call(b);
    }
    int32_t out=rc?NF6_BAD:(int32_t)get(b,m->ret);
    memset(b,0x55,sizeof(b));
    if(m->kind>1)memset(shader,0x66,sizeof(shader));
    return out;
}
static void barrier(unsigned op){
    nf6_direct();assert(!q6.p.count && !q6.p.size && nevents<1600);
    events[nevents++].op=op;++direct;
}
static void workload(unsigned modern){
    static const unsigned states[]={80,88,90,92,110,115,117,123,127,130,132};
    start(modern,1);
    for(unsigned frame=0;frame<120;++frame){
        for(unsigned j=0;j<sizeof(states)/sizeof(states[0]);++j)
            assert(!submit(states[j],1+(frame+j)%4));
        assert(nevents==13*frame+(modern?0:11));
        assert(!submit(frame%2?104:105,0));
        barrier(D3D9OP_Device9Ex_Present);
        nf6_report(&dev);
    }
    assert(nevents==1560 && !q6.stats.frames && !q6.stats.ops);
    if(!modern){
        assert(!packets && direct==1560);
        memcpy(reference,events,sizeof(events));
    }else{
        assert(packets==120 && direct==120 && !memcmp(reference,events,sizeof(events)));
        assert(strstr(logline,"direct=120 packets=120 ops=1440 saved=1320 peak=12 draws=120 "));
        printf("Synthetic 120 x (11 state calls + draw + Present): %u identical events, "
               "%u -> %u dispatcher calls, %u saved\n",nevents,nevents,packets+direct,nevents-packets-direct);
    }
    nf6_close(&dev);
}
static void boundaries(void){
    start(1,1);
    assert(!submit(104,0) && direct==1 && !packets);
    for(unsigned i=0;i<NF6_MAX;++i)assert(!submit(80,i));
    assert(q6.p.count==NF6_MAX && !packets);
    assert(!submit(80,400) && packets==1 && q6.p.count==1 && q6.stats.peak==128);
    assert(!submit(105,0) && packets==2 && !q6.p.count);
    for(unsigned i=0;i<128;++i)assert(get(events[1+i].input,12)==i);
    for(unsigned i=0;i<128;++i)assert(!submit(80,i));
    assert(!submit(104,0) && packets==3 && direct==2 && events[nevents-1].op==104);
    start(1,1);
    for(unsigned i=0;i<30;++i)assert(!submit(117,32));
    assert(!submit(80,0) && !submit(80,1) && q6.p.size==NF6_CAP);
    assert(!submit(132,32) && packets==1 && q6.p.count==1 && nevents==32);
    assert(!submit(104,0) && packets==2 && nevents==34);
    for(unsigned op=117;op<=132;op+=15){
        unsigned cap=methods[op].kind;
        uint32_t p=(uint32_t)(uintptr_t)shader;
        uint32_t bad[][3]={{0,0,1},{0,p,0},{0,p,33},{0,0xfffffff8u,1},{cap,p,1},{cap-30,p,32}};
        for(unsigned i=0;i<sizeof(bad)/sizeof(bad[0]);++i){
            unsigned char b[24]={0};memcpy(b+8,bad[i],12);
            assert(nf6_record_call(&dev,op,b,24,20,cap)==-1 && !q6.p.count);
        }
    }
}
static void lifetime(void){
    start(1,0);assert(!submit(80,1) && direct==1 && !packets);
    start(1,1);
    const unsigned barriers[]={D3D9OP_Texture9_LockRect,D3D9OP_Query9_GetData,
        D3D9OP_Device9Ex_Reset,D3D9OP_Device9Ex_BeginStateBlock,D3D9OP_Texture9_Release};
    for(unsigned i=0;i<sizeof(barriers)/sizeof(barriers[0]);++i){
        assert(!submit(88,0));barrier(barriers[i]);
        assert(events[2*i].op==88 && events[2*i+1].op==barriers[i]);
    }
    alive=0;nf6_close(&dev);assert(!q6.dev && !q6.cache && !q6.owner && !q6.on);
    start(1,1);
    assert(!submit(88,0));nf6_close(&other);assert(q6.p.count==1);
    nf6_close(&dev);alive=0;assert(nevents==1 && !q6.p.count);
    start(1,1);
    cache.recording=1;assert(!submit(80,1) && direct==1);cache.recording=0;
    assert(!submit(80,0));thread_index=1;
    assert(!submit(80,1) && !q6.on && packets==1 && direct==2 && nevents==3);
    start(1,1);assert(!submit(80,0));
    nf6_open(&other,&cache,1);assert(!q6.on && nevents==1 && !q6.p.count);
    nf6_close(&dev);
    nf6_open(&dev,&cache,1);assert(q6.on && !q6.owner && !q6.errors);
}
static void errors(void){
    start(1,1);inject_op=105;injected_hr=1;
    assert(!submit(80,1) && submit(105,0)==1 && q6.on);
    injected_hr=FAIL;assert(!submit(80,1) && submit(105,0)==FAIL);
    assert(!q6.on && nevents==4 && packets==2 && !direct && q6.errors==1);
    assert(q6.p.fail_op==105 && q6.p.error==2 && !cache.enabled && !ex.nf_s.mode);
    assert(!submit(80,0) && direct==1 && nevents==5);
    for(unsigned mode=0;mode<5;++mode){
        start(1,1);
        assert(!submit(80,1) && !submit(92,1));
        if(mode==0){inject_op=92;injected_hr=FAIL;}
        if(mode==1){inject_op=105;injected_rc=NF6_BAD;}
        if(mode==2)fail_transport=1;
        if(mode==3)no_seal=1;
        if(mode==4)put(q6.p.data,32,999);
        assert(submit(105,0)==NF6_BAD);
        unsigned expected[]={2,3,0,3,0};
        assert(nevents==expected[mode] && !q6.on && !q6.busy && !q6.p.count);
        assert(packets==1 && !direct && q6.errors==1 && cache.errors==1);
        if(!mode)assert(q6.p.fail_op==92 && q6.p.error==2 && q6.p.hr==FAIL);
        barrier(D3D9OP_Device9Ex_Present);
        assert(nevents==expected[mode]+1 && packets==1);
    }
}
int main(void){
    assert((uintptr_t)(&q6+1)<=UINT32_MAX && (uintptr_t)(shader+128)<=UINT32_MAX);
    workload(0);workload(1);boundaries();lifetime();errors();
    nf6_close(&dev);
    puts("PASS Native6 guest + C host: order, data copies, fallback, limits, barriers, device lifetime and errors");
}
''')
with tempfile.TemporaryDirectory(prefix='nf6-queue-', dir='/tmp') as tmp:
    exe = str(Path(tmp) / 'queue')
    subprocess.run(['gcc', '-std=c11', '-O2', '-g', '-Wall', '-Wextra', '-Werror',
                    '-fsanitize=address,undefined', '-fno-sanitize-recover=all',
                    '-fno-omit-frame-pointer', '-fno-pie', '-no-pie', '-I', str(ROOT),
                    str(ROOT / 'host.c'), '-x', 'c', '-', '-o', exe],
                   input='\n'.join(parts), text=True, check=True, cwd=tmp)
    subprocess.run([exe], check=True, cwd=tmp, env={**os.environ, 'ASAN_OPTIONS': os.getenv('ASAN_OPTIONS', 'detect_leaks=0')})
