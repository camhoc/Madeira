"""Static check of the actual i386 optimized build before symbol stripping."""
from pathlib import Path
import re,subprocess
f=Path('dx-build/src/d3d9shim/d3d9shim.dll')
a=subprocess.check_output(['llvm/bin/llvm-objdump','-d','--no-show-raw-insn',str(f)],text=True)
ops=('DrawIndexedPrimitive','SetRenderState','SetSamplerState','SetTextureStageState','SetTexture','SetVertexShaderConstantF','SetPixelShaderConstantF','SetStreamSource')
for op in ops:
    name='<_d3d9shim_Device9Ex_'+op+'@'
    block=re.split(r'\n[\da-f]+ <',a.split(name,1)[1],1)[0]
    if op in ('SetRenderState','SetTextureStageState','SetSamplerState'):
        slow='<_nf12_slow_'+op+'@'
        assert slow in block and re.search(r'jmp\s+\S+\s+'+re.escape(slow),block),op
        assert 'calll' not in block and 'retl' in block,op
        block+=re.split(r'\n[\da-f]+ <',a.split(slow+('12>:' if op=='SetRenderState' else '16>:'),1)[1],1)[0]
    if op in ('SetVertexShaderConstantF','SetPixelShaderConstantF'):
        slow='<_nf12_slow_d3d9shim_Device9Ex_'+op+'@16>'
        assert slow in block and re.search(r'jmp\s+\S+\s+'+re.escape(slow),block),op
        block+=re.split(r'\n[\da-f]+ <',a.split(slow+':',1)[1],1)[0]
    assert all(('<_d3d9shim_'+q+'>') not in block for q in (
        'native_call','obj_note_call','device_of','obj_native','flush','extra')),op
    assert '<_d3d9shim_arena_grow>' in block and re.search(r'calll\s+\*\(%',block),op
    assert ('<_d3d9shim_shadow_apply>' in block)==(op in ('SetTexture','SetStreamSource')),op
print('PASS: i386 LTO code for 8 frequent methods, 3 in-place scalar paths, folded helper calls, arena growth and required binding updates present')
