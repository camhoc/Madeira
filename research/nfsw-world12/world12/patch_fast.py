"""Trim i386 phase-1 bookkeeping on a narrow, verified set of DXMT methods.

Run after patch2.py. All native calls and their HRESULTs are left intact.
"""
from pathlib import Path

src = Path('src/dxmt/src/d3d9shim')
file = src / 'd3d9shim_object.c'
code = file.read_text()
thunks = (src / 'd3d9shim_thunks.c').read_text()
ops = (src / 'd3d9shim_ops.h').read_text()

# Only calls which have no guest shadow field and return no object. The
# renderer still sees every state change, even in a state block.
methods = (
    'DrawPrimitive', 'DrawIndexedPrimitive',
    'SetRenderState', 'SetSamplerState', 'SetTextureStageState',
    'SetVertexShaderConstantF', 'SetVertexShaderConstantI', 'SetVertexShaderConstantB',
    'SetPixelShaderConstantF', 'SetPixelShaderConstantI', 'SetPixelShaderConstantB',
    'SetViewport', 'SetScissorRect', 'SetTransform', 'Clear',
)

def body(s, name):
    start = s.index(name)
    return s[start:s.index('\n}', start) + 2]

shadow = body(code, 'void\nd3d9shim_shadow_apply(')
wrapper = body(code, 'static struct d3d9shim_object *\ncreate_wrapper(')
cases = []
for m in methods:
    tag = 'Device9Ex_' + m
    op = 'D3D9OP_' + tag
    p = body(ops, 'struct d3d9_' + tag + '_params {')
    call = body(thunks, 'static HRESULT STDMETHODCALLTYPE d3d9shim_' + tag + '(')
    if (op in shadow or op in wrapper or 'iface_out' in p or
            'd3d9shim_obj_from_native(' in call or
            'd3d9shim_native_call(' + op + ',' not in call or
            'd3d9shim_shadow_apply(_dev, ' + op + ',' not in call):
        raise RuntimeError('Unexpected DXMT operation semantics: ' + tag)
    cases.append('    case ' + op + ':')

helper = '''/* A synchronous method that cannot create a guest object and has
 * no case in shadow_apply needs neither creation TLS nor the table lock.
 * Unknown/other opcodes and the deferred transport keep the original path. */
static inline int
nfsw_no_guest_bookkeeping(unsigned int op)
{
#if D3D9SHIM_PHASE == 1
    switch (op) {
''' + '\n'.join(cases) + '''
        return 1;
    default:
        break;
    }
#else
    (void)op;
#endif
    return 0;
}

'''
note = body(code, 'void\nd3d9shim_obj_note_call(')
guard = '    if (nfsw_no_guest_bookkeeping(op))\n        return;\n'
if ('nfsw_no_guest_bookkeeping' in code or note.count('    note_slots_init();') != 1
        or shadow.count('    table_lock();') != 1):
    raise RuntimeError('Unexpected bookkeeping implementation or patch already applied')
code = code.replace(note, helper + note.replace('    note_slots_init();', guard + '    note_slots_init();'), 1)
code = code.replace(shadow, shadow.replace('    table_lock();', guard + '    table_lock();'), 1)
file.write_text(code)
