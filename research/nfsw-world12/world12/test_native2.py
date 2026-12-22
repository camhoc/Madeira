"""Compile the actual AA policy, call filter, initial probe and custom_reset.
Mock the i386 dispatch boundary on Linux. Guest pointer fields are widened
in the mock layout only. No driver, device or game is involved in this test."""
import os, re, subprocess, tempfile
from pathlib import Path
src=Path('src/dxmt/src/d3d9shim')
hdr=(src/'d3d9shim_object.h').read_text()
ops=(src/'d3d9shim_ops.h').read_text()
custom=(src/'d3d9shim_custom.c').read_text()
main=(src/'d3d9shim_main.c').read_text()
def body(s,a):
    i=s.index(a)
    return s[i:s.index('\n}',i)+2]+'\n'
def widen(s):
    return s.replace('(uint32_t)(ULONG_PTR)','(uintptr_t)(ULONG_PTR)')
kinds=['Device9Ex_CreateRenderTarget','Device9Ex_CreateDepthStencilSurface','Device9Ex_CreateRenderTargetEx',
       'Device9Ex_CreateDepthStencilSurfaceEx','Device9Ex_CreateAdditionalSwapChain','Device9Ex_Reset',
       'Device9Ex_ResetEx','Device9Ex_GetBackBuffer','Surface9_GetDesc','Surface9_Release']
c=r'''
#include <stdio.h>
#include <string.h>
#include <stdint.h>
#include <assert.h>
typedef unsigned short WCHAR;
typedef unsigned int DWORD;
typedef int LONG;
typedef uintptr_t ULONG_PTR;
typedef int32_t HRESULT;
typedef uintptr_t HWND;
typedef struct {unsigned MultiSampleType,MultiSampleQuality,Windowed; HWND hDeviceWindow;} D3DPRESENT_PARAMETERS;
typedef int D3DDISPLAYMODEEX;
typedef struct {unsigned Width,Height,MultiSampleType;} D3DSURFACE_DESC;
struct d3d9shim_device {struct {uint64_t native;} hdr;};
typedef struct d3d9shim_device IDirect3DDevice9Ex;
struct d3d9shim_device_extra {unsigned nf_aa,nf_samples,nf_quality,nf_resets;int nf_game,is_ex; HWND focus_window;};
static struct d3d9shim_device_extra extra;
static void nf4_reset_begin(struct d3d9shim_device_extra *e){ assert(e); }
static void nf_after_reset(struct d3d9shim_device_extra *e){ assert(e); }
#define D3DMULTISAMPLE_NONE 0
#define D3DMULTISAMPLE_NONMASKABLE 1
#define D3DBACKBUFFER_TYPE_MONO 0
#define D3DERR_INVALIDCALL ((HRESULT)0x8876086cu)
#define E_FAIL ((HRESULT)0x80004005u)
#define FAILED(hr) ((hr)<0)
#define SUCCEEDED(hr) ((hr)>=0)
static const char *exe,*override="",*probe="";
static DWORD GetModuleFileNameW(void *h,WCHAR *p,DWORD n) {
    unsigned i=0; (void)h;
    for (;i<n && exe[i];i++) p[i]=(unsigned char)exe[i];
    return i;
}
static DWORD GetEnvironmentVariableA(const char *k,char *p,DWORD n) {
    assert(n>=2);
    const char *s = !strcmp(k,"MADEIRA_NFSW_PROBE")?probe:override;
    *p=*s; return strlen(s);
}
static unsigned prepared, finished, invalidated, changes, messages, releases, locks;
static int query_failure, transport_failure, flush_error, held;
static unsigned sample_mode=2, target;
static struct d3d9shim_device_extra *d3d9shim_extra(IDirect3DDevice9Ex *d){assert(d);return &extra;}
static void d3d9shim_lock(IDirect3DDevice9Ex *d){assert(d && !locks);locks++;}
static void d3d9shim_unlock(IDirect3DDevice9Ex *d){assert(d && locks==1);locks--;}
static HRESULT d3d9shim_flush(IDirect3DDevice9Ex *d){assert(d && locks);return flush_error? E_FAIL:0;}
static void d3d9shim_window_push(HWND w,int fs){(void)w;(void)fs;}
static void d3d9shim_window_on_device_reset(IDirect3DDevice9Ex *d,D3DPRESENT_PARAMETERS *pp){assert(d && pp); changes++;}
static unsigned nfsw_prepare_reset(IDirect3DDevice9Ex *d){assert(d && locks);prepared++;return 3;}
static void nfsw_reset_inventory(IDirect3DDevice9Ex *d,unsigned *c){assert(d); c[0]=1;}
static void nfsw_finish_reset(IDirect3DDevice9Ex *d){assert(d && locks);finished++;}
static void d3d9shim_device_invalidate_children(IDirect3DDevice9Ex *d){assert(d && locks);invalidated++;}
static void d3d9shim_log_once(const char *s){assert(s);}
static void __wine_dbg_output(const char *s){assert(s && strstr(s,"[nfsw-native6]"));messages++;}
'''
c+=body(ops,'enum d3d9shim_op {')+';\n'
for k in kinds:
    st=body(ops,'struct d3d9_'+k+'_params {')
    c+=re.sub(r'uint32_t\s+(pDesc|mode|parameters);',r'uintptr_t \1;',st)+';\n'
c+=r'''
static unsigned d3d9shim_native_call(unsigned op,void *block,unsigned size){
    assert(size);
    switch(op){
    case D3D9OP_Device9Ex_GetBackBuffer:{
        struct d3d9_Device9Ex_GetBackBuffer_params *p=block;
        assert(p->self==99 && !p->backbuffer_idx && !p->swapchain_idx);
        p->ret=0;p->backbuffer=123;return 0;
    }
    case D3D9OP_Surface9_GetDesc:{
        struct d3d9_Surface9_GetDesc_params *p=block;
        D3DSURFACE_DESC *q=(void *)p->pDesc;
        assert(p->self==123);
        *q=(D3DSURFACE_DESC){1720,1200,sample_mode};p->ret=query_failure?E_FAIL:0;return 0;
    }
    case D3D9OP_Surface9_Release:{
        struct d3d9_Surface9_Release_params *p=block;
        assert(p->self==123);releases++;return 0;
    }
    case D3D9OP_Device9Ex_Reset:{
        struct d3d9_Device9Ex_Reset_params *p=block;
        assert(locks && (!extra.nf_game || prepared) && ((D3DPRESENT_PARAMETERS*)p->parameters)->MultiSampleType==target);
        p->ret=held?D3DERR_INVALIDCALL:0;return transport_failure;
    }
    case D3D9OP_Device9Ex_ResetEx:{
        struct d3d9_Device9Ex_ResetEx_params *p=block;
        assert(locks && ((D3DPRESENT_PARAMETERS*)p->parameters)->MultiSampleType==target);
        p->ret=0; return 0;
    }
    default:assert(0);return 1;
    }
}
volatile LONG nfsw_msaa_cap;
'''
c+=body(hdr,'static inline unsigned int nfsw_samples(')
for name in ['static int nf_is_game(','static int nf_option(','static unsigned int nf_apply(',
             'static unsigned int nf_initial_samples(','static HRESULT\ncustom_reset(']:
    c+=widen(body(custom,name))
i=main.index('    switch (slot) {',main.index('uint32_t\nd3d9shim_native_call('))
c+='static void prepare_surface(unsigned slot,void *block){\n'+widen(main[i:main.index('    d3d9shim_obj_note_call(slot, block);',i)])+'}\n'
c+=r'''
int main(void){
    exe="SBRW.Launcher.exe"; assert(!nf_is_game());
    exe="C:\\GAMES\\NotNFSW.EXE"; assert(!nf_is_game());
    exe="C:\\games\\NfSw.ExE"; assert(nf_is_game());
    probe="0";assert(!nf_option("MADEIRA_NFSW_PROBE") && nf_option("MADEIRA_NFSW_MSAA"));
    override="0";assert(!nf_option("MADEIRA_NFSW_MSAA"));override="";
    IDirect3DDevice9Ex dev={{99}};
    D3DPRESENT_PARAMETERS pp={4,0,1,1};
    for(int enabled=0;enabled<=1;enabled++){
        nfsw_msaa_cap=enabled;
        for(unsigned q=0;q<3;q++)for(unsigned aa=0;aa<=16;aa++){
            pp.MultiSampleType=aa; pp.MultiSampleQuality=q;
            unsigned expected=enabled && aa==4 && !q ? 2 : aa;
            assert(nf_apply(&pp)==aa && pp.MultiSampleType==expected && pp.MultiSampleQuality==q);
            pp.MultiSampleType=aa;
            struct d3d9_Device9Ex_CreateAdditionalSwapChain_params chain={0};
            chain.parameters=(uintptr_t)&pp;
            prepare_surface(D3D9OP_Device9Ex_CreateAdditionalSwapChain,&chain);
            assert(pp.MultiSampleType==expected);
'''
for k in kinds[:4]:
    c+=f'''            {{struct d3d9_{k}_params a={{0}};a.multisample_type=aa;a.multisample_quality=q;
            prepare_surface(D3D9OP_{k},&a);assert(a.multisample_type==expected && a.multisample_quality==q);}}\n'''
c+=r'''
        }
    }
    assert(nf_initial_samples(99)==2 && releases==1);
    sample_mode=0;assert(nf_initial_samples(99)==1 && releases==2);
    query_failure=1;assert(!nf_initial_samples(99) && releases==3);
    pp=(D3DPRESENT_PARAMETERS){4,0,1,1};
    extra.nf_game=1; extra.nf_samples=4;extra.nf_aa=4;target=2;
    assert(custom_reset(&dev,NULL,NULL,0)==D3DERR_INVALIDCALL && !locks);
    flush_error=1;
    assert(custom_reset(&dev,&pp,NULL,0)==E_FAIL && !locks && !prepared && pp.MultiSampleType==4);
    flush_error=0; held=1;
    for(int i=0;i<306850;++i){
        pp.MultiSampleType=4;
        assert(custom_reset(&dev,&pp,NULL,0)==D3DERR_INVALIDCALL && !locks);
    }
    assert(messages<=42 && messages>=32 && !finished && !changes && extra.nf_samples==4 && extra.nf_aa==4);
    held=0; transport_failure=1;
    assert(custom_reset(&dev,&pp,NULL,0)==E_FAIL && !changes && !locks);transport_failure=0;
    assert(custom_reset(&dev,&pp,NULL,0)==0 && !locks && changes==1 && finished==1 && !invalidated);
    assert(extra.nf_aa==2 && !extra.nf_samples);
    unsigned old=prepared;
    extra.is_ex=1;pp.MultiSampleType=4;
    assert(!custom_reset(&dev,&pp,NULL,1) && prepared==old && invalidated==1 && changes==2);
    extra.nf_game=extra.is_ex=0;nfsw_msaa_cap=0;target=4;pp.MultiSampleType=4;
    assert(!custom_reset(&dev,&pp,NULL,0) && prepared==old && invalidated==2 && changes==3);
    puts("PASS: game scope, AA values 0..16, quality 0..2, 5 surface/chain slots, probe release on success and failure");
    puts("PASS: simulated Reset/Ex, failure propagation, 306850 mock rejections with bounded extra diagnostics, subsequent success");
}
'''
with tempfile.TemporaryDirectory() as t:
    subprocess.run(['gcc','-std=c11','-Wall','-Werror','-O1','-fsanitize=address,undefined',
                    '-fno-sanitize-recover=all','-no-pie','-x','c','-o',t+'/test','-'],input=c,text=True,check=True)
    subprocess.run([t+'/test'],check=True,env={**os.environ,'ASAN_OPTIONS':'detect_leaks=0'})
