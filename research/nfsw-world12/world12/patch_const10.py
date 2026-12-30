#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Private shader path for the 32-bit Madeira World fork after patch9."""
from pathlib import Path
import shutil
d=Path("src/dxmt/src/d3d9shim")
def sub(name,old,new):
    p=d/name
    s=p.read_text()
    if s.count(old)!=1: raise ValueError(f"{name} expected exactly one: {old}")
    p.write_text(s.replace(old,new))
shutil.copyfile("nf10_const.h", d/"nf10_const.h")
sub("d3d9shim_main.c",'#include "nf9_guest.h"','#include "nf9_guest.h"\n#define NF10_APPEND\n#include "nf10_const.h"\n#undef NF10_APPEND')
key='#include "nf_guard.h"'
sub("d3d9shim_thunks.c",key,key+'''
#if defined(__i386__) && defined(_WIN32)
#include "nf10_const.h"
extern int nf10_cpu;
int nf10_constants(struct d3d9shim_device *dev, struct nf4_cache *cache,
        unsigned group, unsigned first, unsigned count, const void *source);
#endif''')
for group in ['NF4_VS','NF4_PS']:
    key=f'            if (nf4_const_hit(cache,{group},reg_idx,count,data)) return D3D_OK;'
    sub("d3d9shim_thunks.c",key,f'''#if defined(__i386__) && defined(_WIN32)
            if (nf10_cpu) {{
                if (nf10_match(cache,{group},reg_idx,count,data) ||
                    nf10_constants(_self,cache,{group},reg_idx,count,data)) return D3D_OK;
            }} else
#endif
{key}''')
