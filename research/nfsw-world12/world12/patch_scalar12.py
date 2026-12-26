#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Append validated scalar changes in-place, without a second stack packet."""
from pathlib import Path
import shutil
base=Path('src/dxmt/src/d3d9shim')
main=base/'d3d9shim_main.c'
thunks=base/'d3d9shim_thunks.c'
m=main.read_text()
t=thunks.read_text()
assert 'nf12_scalar' not in m+t
assert 'nf12_arm' in (base/'d3d9shim_object.h').read_text()
mark='#include "nf9_guest.h"'
assert m.count(mark)==1
m=m.replace(mark,mark+'\n#include "nf12_scalar.h"')
mark='extern int nf10_cpu;'
assert t.count(mark)==1
t=t.replace(mark,mark+'''
int nf12_scalar(struct d3d9shim_device *, unsigned, uint32_t, uint32_t, uint32_t);''')
for group,op,arg in [('RENDER','SetRenderState',''),
                    ('SAMPLER','SetSamplerState','sampler_idx'),
                    ('STAGE','SetTextureStageState','stage')]:
    name='d3d9shim_Device9Ex_'+op
    i=t.index('static HRESULT STDMETHODCALLTYPE '+name+'(')
    j=t.index('\n}',i)+2
    params=t[i:t.index('\n',i)]
    original=t[i:j]
    cond='#if D3D9SHIM_PHASE == 1 && defined(__i386__) && defined(_WIN32)'
    slow='nf12_slow_'+op
    new=cond+'\n#define '+name+' '+slow+'\n__attribute__((noinline,used))\n#endif\n'+original+'\n'+cond+'\n#undef '+name+'\n'+params+'''
{
    if (__builtin_expect(nf12_scalar((struct d3d9shim_device *)iface,NF4_'''+group+','+(arg or '0')+''',state,value),1))
        return D3D_OK;
    __attribute__((musttail)) return '''+slow+'(iface,'+(arg+',' if arg else '')+'''state,value);
}
#endif'''
    t=t[:i]+new+t[j:]
shutil.copyfile('nf12_scalar.h',base/'nf12_scalar.h')
main.write_text(m)
thunks.write_text(t)
