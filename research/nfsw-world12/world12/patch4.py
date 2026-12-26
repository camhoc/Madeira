"""Apply to Native3, after generation. Only synchronous, single-thread NFSW."""
from pathlib import Path
src=Path('src/dxmt/src/d3d9shim')
def sub(s,old,new):
    if s.count(old)!=1: raise RuntimeError((old,s.count(old)))
    return s.replace(old,new,1)
def file(part):
    return src/('d3d9shim_'+part)
def save(p,code):
    p.write_text(code.replace('[nfsw-native3]','[nfsw-native4]'))
(src/'nf_state.h').write_bytes(Path('nf_state.h').read_bytes())
h=file('object.h')
s=sub(h.read_text(),'struct d3d9shim_device_extra {','''#include "nf_state.h"
struct d3d9shim_device_extra {''')
s=sub(s,'    struct nf_stream_state nf_s;','''    struct nf_stream_state nf_s;
    struct nf4_cache nf_cache;''')
s=sub(s,'/* ---- d3d9shim_object.c ','''int64_t nf4_lock_start(struct d3d9shim_device *dev);
void nf4_lock_end(struct d3d9shim_device *dev,int64_t t,unsigned kind,unsigned flags,unsigned full);

/* ---- d3d9shim_object.c ''')
save(h,s)
p=file('object.c')
save(p,p.read_text())
p=file('custom.c')
s=p.read_text()
setup=r'''/* Measure wall time at LockRect, never wait on the GPU for statistics. */
int64_t nf4_lock_start(struct d3d9shim_device *dev)
{
    struct d3d9shim_device_extra *extra=d3d9shim_extra(dev);
    return nf_enabled && extra && extra->nf_cache.enabled ? nf_now() : 0;
}
void nf4_lock_end(struct d3d9shim_device *dev,int64_t t,unsigned kind,unsigned flags,unsigned full)
{
    int64_t end=nf_now();
    struct nf4_cache *c=&d3d9shim_extra(dev)->nf_cache;
    LARGE_INTEGER hz;
    if (!c->clock_hz && QueryPerformanceFrequency(&hz)) c->clock_hz=hz.QuadPart;
    if (end>t && c->clock_hz && (uint64_t)(end-t)<=60*c->clock_hz)
        nf4_lock_time(&c->locks,kind,(unsigned)((end-t)*1000000/c->clock_hz),flags&D3DLOCK_READONLY,full);
}

static void nf4_report(struct nf4_cache *c)
{
    char line[320];
    const uint32_t *h=c->hits;
    unsigned i, total=0;
    if (!c->enabled || ++c->frames<120) return;
    for (i=0;i<NF4_GROUPS;i++) total+=h[i];
    snprintf(line,sizeof(line),
        "[nfsw-cache] frames=%u checks=%u saved=%u rs=%u ss=%u stage=%u vsf=%u psf=%u tex=%u shader=%u buffer=%u clears=%u errors=%u\n",
        c->frames,c->checked,total,h[NF4_RENDER],h[NF4_SAMPLER],h[NF4_STAGE],h[NF4_VS],
        h[NF4_PS],h[NF4_TEX],h[NF4_SHADER],h[NF4_BUFFER],c->clears,c->errors);
    __wine_dbg_output(line);
    if (c->locks.calls[0] || c->locks.calls[1] || c->locks.calls[2]) {
        const struct nf4_lock_stats *m=&c->locks;
        snprintf(line,sizeof(line),
            "[nfsw-lock] frames=%u texture=%u textureUs=%u surface=%u surfaceUs=%u cube=%u cubeUs=%u slow=%u readonlySlow=%u fullSlow=%u peakUs=%u\n",
            c->frames,m->calls[0],m->us[0],m->calls[1],m->us[1],m->calls[2],m->us[2],
            m->slow,m->readonly_slow,m->full_slow,m->peak);
        __wine_dbg_output(line);
        memset(&c->locks,0,sizeof(c->locks));
    }
    c->frames=c->checked=c->clears=c->errors=0;
    memset(c->hits,0,sizeof(c->hits));
}

static void nf4_reset_begin(struct d3d9shim_device_extra *e)
{
    if (e && e->nf_cache.enabled) nf4_clear(&e->nf_cache);
}

'''
s=sub(s,'static void nf_after_reset(',setup+'static void nf_after_reset(')
s=sub(s,'    e->nf_s.known=0;', '''    e->nf_cache.recording=0;
    if (e->nf_cache.enabled) nf4_clear(&e->nf_cache);
    e->nf_s.known=0;''')
s=sub(s,'        extra->nf_game = game;', '''        extra->nf_game = game;
        nf4_init(&extra->nf_cache, game && !is_ex && !dev->multithreaded &&
                D3D9SHIM_PHASE==1 && nf_option("MADEIRA_NFSW_CACHE"));''')
s=sub(s,r'ex=%u stream=%u mt=%u\n',r'ex=%u stream=%u mt=%u cache=%u\n')
s=sub(s,'extra ? extra->nf_s.mode : 0, (unsigned int)dev->multithreaded);',
      '''extra ? extra->nf_s.mode : 0, (unsigned int)dev->multithreaded,
                extra ? extra->nf_cache.enabled : 0);''')
s=sub(s,'    if (cleanup)\n        dropped = nfsw_prepare_reset(dev);',
      '''    nf4_reset_begin(extra);
    if (cleanup)
        dropped = nfsw_prepare_reset(dev);''')
s=sub(s,'        nf_stream_report(&extra->nf_s);','''        nf_stream_report(&extra->nf_s);
    if (frame_start && hr == D3D_OK && extra)
        nf4_report(&extra->nf_cache);''')
save(p,s)
p=file('thunks.c')
s=p.read_text()
s=sub(s,'#include "nf_stream.h"', '''#include "nf_stream.h"

/* Do not read back a cached value on other applications, Ex or MT devices.
 * During recording the device's live values do not reflect the block. */
static inline struct nf4_cache *nf4_any(struct d3d9shim_device *d)
{
    struct d3d9shim_device_extra *e=d?D3D9SHIM_IMPL(d)->extra:NULL;
    return e && e->nf_cache.enabled?&e->nf_cache:NULL;
}
static inline struct nf4_cache *nf4_active(struct d3d9shim_device *d)
{
    struct nf4_cache *c=nf4_any(d);
    return c && !c->recording ? c:NULL;
}''')
def body(tag):
    start=s.index('static HRESULT STDMETHODCALLTYPE d3d9shim_'+tag+'(')
    return s[start:s.index('\n}',start)+2]
def update(tag,call):
    global s
    b=body(tag)
    s=sub(s,b,call(b))
def marker(tag):
    return '    if (d3d9shim_native_call(D3D9OP_'+tag+', &_p, sizeof(_p))) {'
def before(b,token,addition):
    return sub(b,token,addition+'\n'+token)
def preflush(b,addition):
    return before(b,'    _hr = d3d9shim_flush(_dev);',addition)
def before_return(b,addition):
    return before(b,'    return (HRESULT)_p.ret;\n}',addition)

# The generated phase 1 Flush is a no-op. No setter below creates a
# wrapper or has guest shadow work (verified by patch_fast.py).
main=file('main.c').read_text()
assert 'd3d9shim_flush(struct d3d9shim_device *dev)\n{\n    (void)dev;\n    return D3D_OK;' in main
def scalar(name,group,slot):
    tag='Device9Ex_'+name
    def patch(b):
        fields=b[b.rindex('    memset(&_p, 0, sizeof(_p));'):b.index(marker(tag))]
        assert '_p.value =' in fields or '_p.count =' in fields
        if slot is not None:
            action=f'''        struct nf4_word *cell=nf4_entry(cache,{group},{slot},state);
        if (cell) {{
            if (nf4_word_hit(cache,cell,{group},value)) return D3D_OK;'''
            commit='nf4_word_commit(cache,cell,value);'
            alt=''
        else:
            action=f'''        if (nf4_const_range({group},reg_idx,count,data)) {{
            if (nf4_const_hit(cache,{group},reg_idx,count,data)) return D3D_OK;'''
            commit=f'nf4_const_commit(cache,{group},reg_idx,count,data);'
            alt=''' else if (count) {
            /* Arbitrary writes can overlap the hot part of a mixed-VP file. */
            nf4_clear(cache);
        }'''
        op=f'''#if D3D9SHIM_PHASE == 1
    struct nf4_cache *cache=nf4_active(_self);
    if (cache) {{
{action}
'''+''.join('        '+line+'\n' for line in fields.splitlines())+f'''            if (d3d9shim_native_call(D3D9OP_{tag}, &_p, sizeof(_p))) {{
                nf4_failure(cache);
                return E_FAIL;
            }}
            if ((HRESULT)_p.ret==D3D_OK) {{
                {commit}
            }} else nf4_failure(cache);
            return (HRESULT)_p.ret;
        }}{alt}
    }}
#endif'''
        # Enter before the regular helper calls. Non-filtered arguments
        # continue into the unchanged upstream thunk, including validation.
        return before(b,'    struct d3d9shim_device *_dev = d3d9shim_device_of(&_self->hdr);',op)
    update(tag,patch)
scalar('SetRenderState','NF4_RENDER','0')
scalar('SetSamplerState','NF4_SAMPLER','sampler_idx')
scalar('SetTextureStageState','NF4_STAGE','stage')
scalar('SetVertexShaderConstantF','NF4_VS',None)
scalar('SetPixelShaderConstantF','NF4_PS',None)

def binding(name,group,key,gate,same):
    tag='Device9Ex_'+name
    def patch(b):
        field='tex_known' if group=='NF4_TEX' else 'bind_known'
        lookup=f'''    struct nf4_cache *cache=nf4_active(_dev);
    unsigned nf_key={key};
    uint32_t bit=cache && ({gate})?(1u<<nf_key):0;
    if (bit && nf4_hit(cache,{group},(cache->{field}&bit) && ({same})))
        return D3D_OK;'''
        b=preflush(b,lookup)
        b=sub(b,marker(tag),marker(tag)+'''
        if (cache) nf4_failure(cache);''')
        # Never replace the live shadow with state that was only recorded.
        if name not in ['SetStreamSource','SetIndices']:
            b=sub(b,'    if (SUCCEEDED((HRESULT)_p.ret))\n        d3d9shim_shadow_apply(',
                  '    if (SUCCEEDED((HRESULT)_p.ret) && (!nf4_any(_dev) || cache))\n        d3d9shim_shadow_apply(')
        else:
            b=sub(b,'&& (!nf || !nf->recording))','&& (!nf || !nf->recording) && (!nf4_any(_dev) || cache))')
        return before_return(b,f'''    if (cache) {{
        if ((HRESULT)_p.ret!=D3D_OK) nf4_failure(cache);
        else if (bit) cache->{field}|=bit;
    }}''')
    update(tag,patch)
binding('SetTexture','NF4_TEX','nf4_slot(stage)','nf_key<20',
        '(_dev->textures[nf_key]==(struct d3d9shim_object *)texture)')
binding('SetPixelShader','NF4_SHADER','NF4_PIXEL_SHADER','1',
        '(_dev->pixel_shader==(struct d3d9shim_object *)shader)')
binding('SetVertexShader','NF4_SHADER','NF4_VERTEX_SHADER','1',
        '(_dev->vertex_shader==(struct d3d9shim_object *)shader)')
binding('SetIndices','NF4_BUFFER','NF4_IB','1',
        '(_dev->index_buffer==(struct d3d9shim_object *)buffer)')
binding('SetStreamSource','NF4_BUFFER','stream_idx','nf_key<16',
        'buffer && _dev->stream_buffers[nf_key]==(struct d3d9shim_object *)buffer && _dev->stream_offsets[nf_key]==offset && _dev->stream_strides[nf_key]==stride')

for name in ['Device9Ex_BeginStateBlock','Device9Ex_EndStateBlock','StateBlock9_Apply']:
    def boundary(b):
        b=preflush(b,'''    struct nf4_cache *cache=nf4_any(_dev);
    if (cache) nf4_clear(cache);''')
        b=sub(b,marker(name),marker(name)+'''
        if (cache) { nf4_failure(cache); cache->enabled=0; }''')
        value='1' if name.endswith('BeginStateBlock') else '0'
        if name!='StateBlock9_Apply':
            b=before_return(b,'    if (cache && SUCCEEDED((HRESULT)_p.ret)) cache->recording='+value+';')
        return b
    update(name,boundary)
for name in ['Device9Ex_DrawPrimitiveUP','Device9Ex_DrawIndexedPrimitiveUP']:
    mask='1u' if name=='Device9Ex_DrawPrimitiveUP' else '(1u|(1u<<NF4_IB))'
    def invalidate(b):
        b=preflush(b,f'''    struct nf4_cache *cache=nf4_any(_dev);
    if (cache) cache->bind_known&=~{mask};''')
        bits='NF_VERTEX_KNOWN' if name=='Device9Ex_DrawPrimitiveUP' else '(NF_VERTEX_KNOWN|NF_INDEX_KNOWN)'
        return before(b,marker(name),'    if (nf) nf->known&=~'+bits+';')
    update(name,invalidate)
for name in ['Device9Ex_DrawPrimitive','Device9Ex_DrawIndexedPrimitive']:
    def rollback(b):
        b=sub(b,'        return _hr;\n    }\n'+marker(name),'''        if (FAILED(_hr) || !nf->mode) {
            struct nf4_cache *cache=nf4_any(_dev);
            if (cache) nf4_failure(cache);
        }
        return _hr;
    }
'''+marker(name))
        return before(b,marker(name),'''    if (nf && !nf->mode) {
        struct nf4_cache *cache=nf4_any(_dev);
        if (cache) nf4_failure(cache);
    }''')
    update(name,rollback)
for idx,tag in enumerate(['Texture9_LockRect','Surface9_LockRect','CubeTexture9_LockRect']):
    def time_lock(b):
        b=before(b,marker(tag),'    int64_t nf_start=nf4_lock_start(_dev);')
        return before_return(b,f'    if (nf_start) nf4_lock_end(_dev,nf_start,{idx},_p.flags,!_p.rect);')
    update(tag,time_lock)
save(p,s)
