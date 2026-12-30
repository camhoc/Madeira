"""Exercise the actual TLS and pre-lock guards for all DXMT opcodes in both phases."""
from pathlib import Path
import re
import subprocess
import tempfile

src = Path('src/dxmt/src/d3d9shim')
obj = (src / 'd3d9shim_object.c').read_text()
ops = (src / 'd3d9shim_ops.h').read_text()
main = (src / 'd3d9shim_main.c').read_text()

def body(s, name):
    i = s.index(name)
    return s[i:s.index('\n}', i) + 2] + '\n'

enum = body(ops, 'enum d3d9shim_op {').rstrip() + ';\n'
helper = body(obj, 'static inline int\nnfsw_no_guest_bookkeeping(')
shadow = body(obj, 'void\nd3d9shim_shadow_apply(')
note = body(obj, 'void\nd3d9shim_obj_note_call(')
# Instrument only the guard before the untouched binding updates. The
# full guest refcount and resource-release paths run in test_refs.py.
guard = shadow[:shadow.index('    table_lock();')] + '    table_lock();\n}\n'
fast = set(re.findall(r'case (D3D9OP_\w+):', helper))
assert len(fast) == 15
for op in fast:
    assert op not in shadow
    assert 'iface_out' not in body(ops, 'struct d3d9_' + op[len('D3D9OP_'):] + '_params {')
transport = body(main, 'uint32_t\nd3d9shim_native_call(')
assert transport.index('d3d9shim_obj_note_call(slot, block);') < transport.index('__wine_unix_call_dispatcher(')

test = r'''
#include <stdint.h>
#include <stdio.h>
#include <assert.h>
typedef void *LPVOID;
typedef uintptr_t ULONG_PTR;
#define TLS_OUT_OF_INDEXES UINT32_MAX
struct d3d9shim_device { int dummy; };
static unsigned writes, init, locks;
static unsigned tls_note_op = 0, tls_note_block = 1;
static LPVOID tls[2];
static void note_slots_init(void){ ++init; }
static void TlsSetValue(unsigned i, LPVOID v){ assert(i < 2); ++writes; tls[i] = v; }
static void table_lock(void){ ++locks; }
''' + enum + helper + note + guard + r'''
int main(void) {
    struct d3d9shim_device d = {0};
    unsigned block = 99, skipped = 0, notes_only = 0;
    for (unsigned i = 0; i <= D3D9OP_COUNT_; ++i) {
        int expected = D3D9SHIM_PHASE == 1 && (
            i == D3D9OP_Device9Ex_DrawPrimitive || i == D3D9OP_Device9Ex_DrawIndexedPrimitive ||
            i == D3D9OP_Device9Ex_SetRenderState || i == D3D9OP_Device9Ex_SetSamplerState ||
            i == D3D9OP_Device9Ex_SetTextureStageState || i == D3D9OP_Device9Ex_Clear ||
            i == D3D9OP_Device9Ex_SetTransform || i == D3D9OP_Device9Ex_SetViewport ||
            i == D3D9OP_Device9Ex_SetScissorRect ||
            i == D3D9OP_Device9Ex_SetVertexShaderConstantF || i == D3D9OP_Device9Ex_SetVertexShaderConstantI ||
            i == D3D9OP_Device9Ex_SetVertexShaderConstantB || i == D3D9OP_Device9Ex_SetPixelShaderConstantF ||
            i == D3D9OP_Device9Ex_SetPixelShaderConstantI || i == D3D9OP_Device9Ex_SetPixelShaderConstantB);
        int skip_note_only = D3D9SHIM_PHASE == 1 && (
            i == D3D9OP_Device9Ex_SetTexture || i == D3D9OP_Device9Ex_SetStreamSource ||
            i == D3D9OP_Device9Ex_SetIndices || i == D3D9OP_Device9Ex_SetVertexDeclaration ||
            i == D3D9OP_Device9Ex_SetVertexShader || i == D3D9OP_Device9Ex_SetPixelShader ||
            i == D3D9OP_Device9Ex_DrawPrimitiveUP || i == D3D9OP_Device9Ex_DrawIndexedPrimitiveUP ||
            i == D3D9OP_VertexBuffer9_Lock || i == D3D9OP_VertexBuffer9_Unlock);
        init = writes = locks = 0;
        tls[0] = tls[1] = NULL;
        d3d9shim_obj_note_call(i, &block);
        d3d9shim_shadow_apply(&d, i, &block);
        if (expected) {
            assert(!init && !writes && !locks && !tls[0] && !tls[1]); ++skipped;
        } else if (skip_note_only) {
            assert(!init && !writes && locks == 1 && !tls[0] && !tls[1]); ++notes_only;
        } else {
            assert(init == 1 && writes == 2 && locks == 1);
            assert(tls[0] == (void *)(uintptr_t)(i + 1) && tls[1] == &block);
        }
    }
    assert(skipped == (D3D9SHIM_PHASE == 1 ? 15u : 0u));
    assert(notes_only == (D3D9SHIM_PHASE == 1 ? 10u : 0u));
    printf("PASS: phase %d, %u opcodes + unknown, %u TLS/lock and %u TLS-only paths omitted\n",
           D3D9SHIM_PHASE, (unsigned)D3D9OP_COUNT_, skipped, notes_only);
}
'''
with tempfile.TemporaryDirectory() as td:
    for phase in (1, 2):
        exe = td + '/guard'
        subprocess.run(['gcc', '-std=c11', '-O2', '-Wall', '-Wextra', '-Werror',
                        '-DD3D9SHIM_PHASE=' + str(phase), '-x', 'c', '-', '-o', exe],
                       input=test, text=True, check=True)
        subprocess.run([exe], check=True)
