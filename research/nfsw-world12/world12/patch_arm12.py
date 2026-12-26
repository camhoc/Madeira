# SPDX-License-Identifier: GPL-3.0-or-later
"""Move the float constant cache into the per-device ARM64 packet receiver."""
from pathlib import Path
from shutil import copyfile
d=Path('src/dxmt/src/d3d9shim')
for h in ('nf12_guest.h','nf12_wire.h'):
    copyfile(h,d/h)
def change(file,a,b):
    p=d/file
    s=p.read_text()
    assert s.count(a)==1,(file,a)
    p.write_text(s.replace(a,b))
def after(f,a,b):
    change(f,a,a+'\n'+b)
def before(f,a,b):
    change(f,a,b+'\n'+a)
obj='d3d9shim_object.h'
after(obj,'extern int nf10_cpu;','''extern int nf12_arm;
int nf12_queue(struct d3d9shim_device *,unsigned,unsigned,unsigned,const void *);''')
custom='d3d9shim_custom.c'
after(custom,'    if (!nf_is_game()) return 0;\n    return 4u | (nf_option("MADEIRA_NFSW_CPU10") ? 1u : 0u)',
      '              | (nf_option("MADEIRA_NFSW_ARM12") ? 8u : 0u)')
main='d3d9shim_main.c'
after(main,'__attribute__((used)) int nf10_cpu;','''__attribute__((used)) int nf12_arm;
#include "nf12_wire.h"''')
after(main,'#include "nf9_guest.h"','#include "nf12_guest.h"')
after(main,'    params.native_hash = (modes&2) ? NF10_QUERY : NF9_QUERY;',
       '    if ((modes&15u)==15u) params.native_hash=NF12_QUERY;')
change(main,'    unsigned retained=(modes&2) && params.native_hash==NF10_ACK;',
       '''    nf12_arm=(modes&15u)==15u && params.native_hash==NF12_ACK;
    unsigned retained=nf12_arm || ((modes&2) && params.native_hash==NF10_ACK);''')
after(main,'    nf10_cpu=(modes & 1u) && q6.negotiated==3;',
       '    if (modes&4u) NF6_OUT(nf12_arm?"[nfsw-arm12] negotiated=1\\n":"[nfsw-arm12] negotiated=0\\n");')
h='nf6_guest.h'
after(h,'struct nf6_context {','''#ifdef NF11_VB
    union {
    struct {
#endif''')
after(h,'unsigned candidates,topology,state,bind,buffer,range,draws,packets,peak;} g9;',
      '''#ifdef NF11_VB
    };
    unsigned char prefix12[NF12_AT];
    };
    struct nf12_shadow shadow12;
#endif''')
after(h,'static struct nf6_context q6 __attribute__((aligned(16)));','''#ifdef NF11_VB
_Static_assert(offsetof(struct nf6_context,shadow12)==NF12_AT,"ARM12 state offset");
#endif''')
after(h,'    q6.p.device=dev->hdr.native;', '''#ifdef NF11_VB
    if (nf12_arm) {
        q6.shadow12.magic=NF12_STAMP;
        q6.shadow12.device=q6.p.device;
    }
#endif''')
after(h,'    char line[256];','''#ifdef NF11_VB
    if (nf12_arm) {
        struct nf12_shadow *z=&q6.shadow12;
        snprintf(line,sizeof(line),"[nfsw-arm12] frames=120 enabled=%u checks=%u hits=%u vectors=%u errors=%u\\n",
            q6.on,z->checks,z->hits,z->vectors,q6.errors);
        NF6_OUT(line);
        z->checks=z->hits=z->vectors=0;
    }
#endif''')
th='d3d9shim_thunks.c'
for group,op,name in [('NF4_PS',132,'Pixel'),('NF4_VS',117,'Vertex')]:
    key='d3d9shim_Device9Ex_Set'+name+'ShaderConstantF'
    p=d/th
    t=p.read_text()
    i=t.index('static HRESULT STDMETHODCALLTYPE '+key+'(')
    j=t.index('\n}',i)+2
    params=t[i:t.index('\n',i)]
    original=t[i:j]
    tag='            if (nf10_cpu) {'
    assert original.count(tag)==1
    original=original.replace(tag,'''            if (nf12_arm) {
                /* A cold setter may use
                   the regular batch or synchronous path. Its arguments can
                   overlap any preceding or following set, so retire the
                   previous ARM mirror generation. */
                nf4_clear(cache);
            }
''' + tag)
    cond='#if D3D9SHIM_PHASE == 1 && defined(__i386__) && defined(_WIN32)'
    slow='nf12_slow_'+key
    new=cond+'\n#define '+key+' '+slow+'\n__attribute__((noinline,used))\n#endif\n'+original+'\n'+cond+'\n#undef '+key+'\n'+params+'''
{
    int handled=nf12_queue((struct d3d9shim_device *)iface,'''+str(op)+'''u,reg_idx,count,data);
    if (__builtin_expect(handled!=0,1)) return handled>0?D3D_OK:E_FAIL;
    __attribute__((musttail)) return '''+slow+'''(iface,reg_idx,data,count);
}
#endif'''
    p.write_text(t[:i]+new+t[j:])
copyfile('nf12_timing.h',d/'nf12_timing.h')
after(obj,'extern int nf12_arm;','''extern int nf12_measure;
void nf12_frame(struct d3d9shim_device *,int,unsigned,int64_t);''')
after(main,'__attribute__((used)) int nf12_arm;','int nf12_measure;')
after(custom,'    if (!nf_is_game()) return 0;\n    return 4u | (nf_option("MADEIRA_NFSW_CPU10") ? 1u : 0u)',
      '              | (nf_option("MADEIRA_NFSW_MEASURE12") ? 16u : 0u)')
after(main,'    unsigned modes=nf10_modes();','    nf12_measure=(modes&16u)!=0;')
after(h,'#include "nf11_vb.h"','#include "nf12_timing.h"')
for path in [h,'nf8_guest.h']:
    k='    int32_t rc=__wine_unix_call_dispatcher(__wine_unixlib_handle,D3D9OP_init,p);'
    change(path,k,'#ifdef NF11_VB\n    int32_t rc=nf12_dispatch(p);\n#else\n'+k+'\n#endif')
after(h,'    q6.p.device=dev->hdr.native;', '''#ifdef NF11_VB
    sampling12=0;
    s12=(struct nf12_sample){0};
#endif''')
after(custom,'    struct d3d9shim_device *d=(struct d3d9shim_device *)chain;',
    '    nf12_frame(d,ready,w.n,hz);')
