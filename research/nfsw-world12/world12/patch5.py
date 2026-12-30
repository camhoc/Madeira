"""Small MANAGED texture retention for the exact Madeira Nightly 225 DXMT."""
from pathlib import Path
src=Path('src/dxmt/src/d3d9shim')
def sub(s,old,new):
    if s.count(old)!=1: raise RuntimeError((old,s.count(old)))
    return s.replace(old,new,1)
def file(part):
    return src/('d3d9shim_'+part)
def save(p,code):
    p.write_text(code.replace('[nfsw-native4]','[nfsw-native5]'))
for f in ('nf_mirror.h','nf_guard.h'):
    (src/f).write_bytes(Path(f).read_bytes())
# Refuse to apply to hosts that don't have the expected lock contract.
sur=(src.parent/'d3d9/d3d9_surface.cpp').read_text()
tex=(src.parent/'d3d9/d3d9_texture.cpp').read_text()
assert 'if (level->locked())\n      return;' in tex
assert 'm_uploaded_mask == m_all_levels_mask' in tex
assert '&& !m_locked_readonly && !defer_no_dirty' in sur
assert 'm_lazyMirrorParent->noteLevelUploaded(m_lazy_subresource);' in sur
p=file('object.h')
s=sub(p.read_text(),'struct d3d9shim_device_extra;','#include "nf_mirror.h"\nstruct d3d9shim_device_extra;')
s=sub(s,'    uint32_t nf_size, nf_base, nf_format, nf_extent, nf_dirty, nf_locks;',
      '    uint32_t nf_size, nf_base, nf_format, nf_extent, nf_dirty, nf_locks;\n    struct nf5_tex nf_t;')
s=sub(s,'    struct nf4_cache nf_cache;','    struct nf4_cache nf_cache;\n    struct nf5_stats nf_m;')
save(p,s)
p=file('object.c')
s=sub(p.read_text(),'#define D3D9SHIM_HASH_BUCKETS 257u','volatile LONG nf5_total;\n#define D3D9SHIM_HASH_BUCKETS 257u')
s=sub(s,'    impl->flags |= D3D9SHIM_F_DEAD;', '''    impl->flags |= D3D9SHIM_F_DEAD;
    if (obj->kind == D3D9SHIM_KIND_TEXTURE) nf5_release(&impl->nf_t);''')
save(p,s)

p=file('custom.c')
s=sub(p.read_text(),'static void nf4_report(',r'''static void nf5_report(struct nf5_stats *s)
{
    char line[320];
    if (!s->enabled || ++s->frames<120) return;
    snprintf(line,sizeof(line),
        "[nfsw-mirror] frames=%u new=%u tracked=%u slow=%u reuse=%u closing=%u guarded=%u first=%u limited=%u busy=%u errors=%u chargedKiB=%u capKiB=%u\n",
        s->frames,s->created,s->tracked,s->tracked_slow,s->again,s->closing,s->guarded,
        s->first,s->limited,s->busy,s->failures,(uint32_t)InterlockedCompareExchange(&nf5_total,0,0)>>10,NF5_BUDGET>>10);
    __wine_dbg_output(line);
    memset(s,0,sizeof(*s));
    s->enabled=1;
}
static void nf4_report(''')
s=sub(s,'        extra->nf_game = game;', '''        extra->nf_game = game;
        extra->nf_m.enabled = game && !is_ex && !dev->multithreaded &&
                D3D9SHIM_PHASE==1 && nf_option("MADEIRA_NFSW_MIRROR");''')
s=sub(s,r'mt=%u cache=%u\n',r'mt=%u cache=%u mirror=%u\n')
s=sub(s,'extra ? extra->nf_cache.enabled : 0);','extra ? extra->nf_cache.enabled : 0, extra ? extra->nf_m.enabled : 0);')
s=sub(s,'        nf4_report(&extra->nf_cache);','''        nf4_report(&extra->nf_cache);
    if (frame_start && hr == D3D_OK && extra)
        nf5_report(&extra->nf_m);''')
save(p,s)

p=file('thunks.c')
s=sub(p.read_text(),'#include "nf_stream.h"','#include "nf_stream.h"\n#include "nf_guard.h"')
call='        *texture = (IDirect3DTexture9 *)(_p.texture ? d3d9shim_obj_from_native(D3D9SHIM_KIND_TEXTURE, _p.texture) : NULL);'
s=sub(s,call,call+'''
    if ((HRESULT)_p.ret==D3D_OK && texture && *texture && !shared_handle)
        nf5_init(&D3D9SHIM_IMPL(*texture)->nf_t,nf5_get(_dev),width,height,levels,usage,format,pool);''')
call='    if (nf_start) nf4_lock_end(_dev,nf_start,0,_p.flags,!_p.rect);'
s=sub(s,call,'''    struct d3d9shim_device_extra *nx=_dev?D3D9SHIM_IMPL(_dev)->extra:NULL;
    unsigned slow_before=nx?nx->nf_cache.locks.slow:0;
'''+call+'''
    if ((HRESULT)_p.ret==D3D_OK && nx && nx->nf_m.enabled)
        nf5_locked(&D3D9SHIM_IMPL(_self)->nf_t,&nx->nf_m,level,flags,rect==NULL,
                   nx->nf_cache.locks.slow!=slow_before);''')
s=sub(s,'    if (d3d9shim_native_call(D3D9OP_Texture9_UnlockRect, &_p, sizeof(_p))) {',
        '    if (nf5_unlock(&D3D9SHIM_IMPL(_self)->nf_t,nf5_get(_dev),&_p)) {')
save(p,s)
