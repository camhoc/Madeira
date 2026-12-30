"""Shorten handle lookups and omit unneeded creation notes on phase-1 calls."""
from pathlib import Path

src = Path('src/dxmt/src/d3d9shim')
path = src / 'd3d9shim_object.c'
code = path.read_text()
ops = (src / 'd3d9shim_ops.h').read_text()
thunks = (src / 'd3d9shim_thunks.c').read_text()


def body(source, name):
    start = source.index(name)
    return source[start:source.index('\n}', start) + 2]


def replace_once(source, old, new):
    if source.count(old) != 1:
        raise RuntimeError('Unexpected source or patch already applied: ' + old[:60])
    return source.replace(old, new, 1)


# Native 225 stores (generation << 32) | (index + 1). The bucket does
# not establish identity. Lookup still checks both halves of every key.
code = replace_once(code, '#define D3D9SHIM_HASH_BUCKETS 257u',
                    '''#define D3D9SHIM_HASH_BUCKETS 16384u
_Static_assert((D3D9SHIM_HASH_BUCKETS & (D3D9SHIM_HASH_BUCKETS - 1u)) == 0,
               "D3D9 wrapper bucket count must be a power of two");''')
code = replace_once(code, '''    uint64_t h = native;

    h ^= h >> 32;
    h *= 0x9e3779b1u;
    h ^= h >> 16;
    return (unsigned int)(h % D3D9SHIM_HASH_BUCKETS);''',
                    '''    /* The low half is the dense slot index plus one. Full handle
     * comparison below rejects stale generations and bucket collisions. */
    return (uint32_t)native & (D3D9SHIM_HASH_BUCKETS - 1u);''')

bindings = ('Device9Ex_SetTexture', 'Device9Ex_SetStreamSource',
            'Device9Ex_SetIndices', 'Device9Ex_SetVertexDeclaration',
            'Device9Ex_SetVertexShader', 'Device9Ex_SetPixelShader')
others = ('Device9Ex_DrawPrimitiveUP', 'Device9Ex_DrawIndexedPrimitiveUP',
          'VertexBuffer9_Lock', 'VertexBuffer9_Unlock')
shadow = body(code, 'void\nd3d9shim_shadow_apply(')
wrapper = body(code, 'static struct d3d9shim_object *\ncreate_wrapper(')
note = body(code, 'void\nd3d9shim_obj_note_call(')
cases = []
for tag in bindings + others:
    op = 'D3D9OP_' + tag
    fields = body(ops, 'struct d3d9_' + tag + '_params {')
    call = body(thunks, 'static HRESULT STDMETHODCALLTYPE d3d9shim_' + tag + '(')
    if ('iface_out' in fields or 'd3d9shim_obj_from_native(' in call or
            'case ' + op + ':' in wrapper or
            'd3d9shim_native_call(' + op + ',' not in call):
        raise RuntimeError('Unexpected object creation or dispatch: ' + tag)
    if tag in bindings and ('case ' + op + ':' not in shadow or
                            'd3d9shim_shadow_apply(_dev, ' + op + ',' not in call):
        raise RuntimeError('Missing binding shadow: ' + tag)
    cases.append('    case ' + op + ':')

guard = '''#if D3D9SHIM_PHASE == 1
    /* No new wrapper is returned by these calls. Omit only the two
     * creation-context TLS writes. Binding updates still acquire the
     * table lock and retain and release the original private references. */
    switch (op) {
''' + '\n'.join(cases) + '''
        return;
    default:
        break;
    }
#endif
'''
needle = '    note_slots_init();'
code = replace_once(code, note, replace_once(note, needle, guard + needle))
path.write_text(code)
