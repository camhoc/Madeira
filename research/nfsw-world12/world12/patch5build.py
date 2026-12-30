"""Specialize the existing crossing for constant opcodes using LLVM LTO.
No alternative dispatcher, wire format, or change in retry behavior.
"""
from pathlib import Path
src=Path('src/dxmt/src/d3d9shim')
def update(name,a,b):
    f=src/name
    s=f.read_text()
    assert s.count(a)==1 and b not in s
    f.write_text(s.replace(a,b))
for f,ret,name in [('main','uint32_t','native_call'),('object','void','obj_note_call')]:
    key=ret+'\nd3d9shim_'+name+'('
    update('d3d9shim_'+f+'.c',key,'__attribute__((always_inline))\n'+key)
key='HRESULT\nd3d9shim_arena_grow('
update('d3d9shim_arena.c',key,'__attribute__((noinline,cold))\n'+key)
update('meson.build',"  link_args           : [ '-L' + windows_native_install_dir ],",
       """  c_args              : [ '-flto' ],
  link_args           : [ '-flto', '-L' + windows_native_install_dir ],""")
