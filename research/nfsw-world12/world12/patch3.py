"""Install host-compatible compact VB uploads into the Nightly 225 i386 shim.
Apply after upstream generation, patch.py, patch2.py, and patch_fast.py.
This post-generation transformation checks all insertion sites.
"""
from pathlib import Path
src=Path('src/dxmt/src/d3d9shim')
def sub(s,old,new):
    if s.count(old)!=1: raise RuntimeError((old,s.count(old)))
    return s.replace(old,new,1)
for name in ['nf_stream.h','nf_span.h']:
    (src/name).write_bytes(Path(name).read_bytes())
header=src/'d3d9shim_object.h'
s=header.read_text()
s=sub(s,'    HANDLE                         gdi_bitmap;', '''    HANDLE                         gdi_bitmap;
    /* Private, per-wrapper: never recover a base from a recycled handle. */
    uint32_t nf_size, nf_base, nf_format, nf_extent, nf_dirty, nf_locks;''')
s=sub(s,'struct d3d9shim_device_extra {','''struct nf_stream_state {
    uint32_t mode, recording, busy, freq_bad, known, fvf_width, freq_seen;
    uint32_t candidate, state_skip, index_skip, range_skip, dp, dip, errors, frames;
    uint64_t bytes;
    uint32_t scratch[16384];
};

struct d3d9shim_device_extra {''')
s=sub(s,'    int            nf_game;', '''    int            nf_game;
    struct nf_stream_state nf_s;''')
header.write_text(s)
obj=src/'d3d9shim_object.c'
obj.write_text(obj.read_text().replace('[nfsw-native2]', '[nfsw-native3]'))
cust=src/'d3d9shim_custom.c'
s=cust.read_text().replace('[nfsw-native2]', '[nfsw-native3]')
setup=r'''static unsigned int nf_stream_mode(void)
{
    char option[8];
    DWORD n=GetEnvironmentVariableA("MADEIRA_NFSW_STREAM",option,sizeof(option));
    if (n==1 && option[0]=='0') return 0;
    if (n==1 && option[0]=='1') return 1;
    return 2;
}

static void nf_after_reset(struct d3d9shim_device_extra *e)
{
    e->nf_s.known=0;
    e->nf_s.recording=0;
    e->nf_s.freq_bad=e->nf_s.freq_seen=e->nf_s.fvf_width=0;
}

static void nf_stream_report(struct nf_stream_state *s)
{
    char line[272];
    if (++s->frames<120 && !s->errors) return;
    if (s->frames==120 || s->errors) {
        snprintf(line,sizeof(line),
                 "[nfsw-stream] mode=%u frames=%u candidate=%u dp=%u dip=%u sentKiB=%u stateSkip=%u indexSkip=%u rangeSkip=%u errors=%u\n",
                 s->mode,s->frames,s->candidate,s->dp,s->dip,(unsigned int)(s->bytes>>10),
                 s->state_skip,s->index_skip,s->range_skip,s->errors);
        __wine_dbg_output(line);
        s->frames=s->candidate=s->dp=s->dip=s->state_skip=s->index_skip=s->range_skip=s->errors=0;
        s->bytes=0;
    }
}

'''
s=sub(s,'volatile LONG nfsw_msaa_cap;',setup+'volatile LONG nfsw_msaa_cap;')
s=sub(s,'        extra->nf_game = game;', '''        extra->nf_game = game;
        extra->nf_s.mode = game && !is_ex ? nf_stream_mode() : 0;''')
s=sub(s,r'bbSamples=%u ex=%u\n',r'bbSamples=%u ex=%u stream=%u mt=%u\n')
s=sub(s,'extra ? extra->nf_samples : 0, (unsigned int)is_ex);','''extra ? extra->nf_samples : 0, (unsigned int)is_ex,
                extra ? extra->nf_s.mode : 0, (unsigned int)dev->multithreaded);''')
s=sub(s,'            extra->nf_samples = 0; /* only queried on an unpublished device */','''            extra->nf_samples = 0; /* only queried on an unpublished device */
            nf_after_reset(extra);''')
s=sub(s,'''    hr = has_flags ? (HRESULT)p.present_ex.ret : (HRESULT)p.present.ret;
    d3d9shim_unlock(dev);''','''    hr = has_flags ? (HRESULT)p.present_ex.ret : (HRESULT)p.present.ret;
    if (frame_start && hr == D3D_OK && extra && (extra->nf_s.mode || extra->nf_s.errors))
        nf_stream_report(&extra->nf_s);
    d3d9shim_unlock(dev);''')
cust.write_text(s)

th=src/'d3d9shim_thunks.c'
s=th.read_text()
s=sub(s,'#include "d3d9shim_objects_gen.h"','''#include "d3d9shim_object.h"
#include "nf_stream.h"
_Static_assert(sizeof(((struct nf_stream_state *)0)->scratch)/sizeof(uint32_t)==NF_MAX_INDICES,
               "Index work area must fit a complete compact draw");''')
def body(name):
    start=s.index('static HRESULT STDMETHODCALLTYPE d3d9shim_'+name+'(')
    return s[start:s.index('\n}',start)+2]
def append(name,content):
    global s
    b=body(name)
    end='    return (HRESULT)_p.ret;\n}'
    s=sub(s,b,sub(b,end,content+'\n'+end))

for kind in ['Vertex','Index']:
    fmt='0' if kind=='Vertex' else '_p.format'
    append('Device9Ex_Create'+kind+'Buffer','''    if (SUCCEEDED((HRESULT)_p.ret) && buffer && *buffer && !_p.shared_handle &&
            d3d9shim_extra(_dev) && d3d9shim_extra(_dev)->nf_s.mode) {
        struct d3d9shim_impl *obj=D3D9SHIM_IMPL(*buffer);
        obj->nf_size=_p.size;
        obj->nf_format='''+fmt+''';
    }''')
append('Device9Ex_CreateVertexDeclaration','''    if (SUCCEEDED((HRESULT)_p.ret) && declaration && *declaration &&
            d3d9shim_extra(_dev) && d3d9shim_extra(_dev)->nf_s.mode)
        D3D9SHIM_IMPL(*declaration)->nf_extent=nf_decl_width(elements);''')

# Serialize the dispatch + shadow update with the temporary UP binding sequence
# on multithreaded devices. Keep the original thunks elsewhere.
def hook(name, after='', predraw='', shadow_guard=False):
    global s
    b=body(name)
    op='D3D9OP_'+name
    marker='    if (d3d9shim_native_call('+op+', &_p, sizeof(_p))) {'
    block=b[b.index(marker):]
    assert block.count('return E_FAIL;')==1
    temp='''    struct d3d9shim_device_extra *nf_ex=d3d9shim_extra(_dev);
    struct nf_stream_state *nf=nf_ex && nf_ex->nf_s.mode ? &nf_ex->nf_s : NULL;
    if (nf && _dev->multithreaded) d3d9shim_lock(_dev);
'''
    if predraw:
        temp+='''    if (nf && '''+predraw+''') {
        if (_dev->multithreaded) d3d9shim_unlock(_dev);
        return _hr;
    }
'''
    x=sub(block,'        return E_FAIL;','''        if (nf && _dev->multithreaded) d3d9shim_unlock(_dev);
        return E_FAIL;''')
    if shadow_guard:
        x=sub(x,'    if (SUCCEEDED((HRESULT)_p.ret))\n        d3d9shim_shadow_apply(',
              '    if (SUCCEEDED((HRESULT)_p.ret) && (!nf || !nf->recording))\n        d3d9shim_shadow_apply(')
    tail='    return (HRESULT)_p.ret;\n}'
    x=sub(x,tail,'''    if (nf) {
        if (SUCCEEDED((HRESULT)_p.ret)) {
            '''+after+'''
        }
        if (_dev->multithreaded) d3d9shim_unlock(_dev);
    }
'''+tail)
    s=sub(s,b,sub(b,block,temp+x))

for kind in ['Vertex','Index']:
    hook(kind+'Buffer9_Lock','nf_note_lock(D3D9SHIM_IMPL(_self),_p.ppbData,_p.OffsetToLock);')
    hook(kind+'Buffer9_Unlock','if (D3D9SHIM_IMPL(_self)->nf_locks) --D3D9SHIM_IMPL(_self)->nf_locks;')
hook('Device9Ex_SetStreamSource','if (!nf->recording && !_p.stream_idx) nf->known|=NF_VERTEX_KNOWN;',shadow_guard=True)
hook('Device9Ex_SetIndices','if (!nf->recording) nf->known|=NF_INDEX_KNOWN;',shadow_guard=True)
hook('Device9Ex_SetVertexDeclaration','if (!nf->recording) { nf->fvf_width=0; nf->known|=NF_DECL_KNOWN; }',shadow_guard=True)
hook('Device9Ex_SetFVF','if (!nf->recording) { nf->fvf_width=nf_fvf_width(_p.fvf); nf->known|=NF_DECL_KNOWN; }',shadow_guard=True)
hook('Device9Ex_SetStreamSourceFreq','nf_frequency(nf,_p.stream_idx,_p.frequency);')
hook('Device9Ex_BeginStateBlock','nf->recording=1;')
hook('Device9Ex_EndStateBlock','nf->recording=0;')
hook('StateBlock9_Apply','nf->known=nf->fvf_width=0; nf->freq_bad=nf->freq_seen;')
hook('Device9Ex_DrawPrimitiveUP','nf->known&=~NF_VERTEX_KNOWN;')
hook('Device9Ex_DrawIndexedPrimitiveUP','nf->known&=~(NF_VERTEX_KNOWN|NF_INDEX_KNOWN);')
hook('Device9Ex_DrawPrimitive','if (_p.primitive_count) nf_original_draw(_dev,nf);',
     'nf_stream_draw(_dev,nf,_p.primitive_type,_p.primitive_count,_p.start_vertex,0,0,&_hr)')
hook('Device9Ex_DrawIndexedPrimitive','if (_p.primitive_count && _p.vertex_count) nf_original_draw(_dev,nf);',
     '_p.vertex_count && nf_stream_draw(_dev,nf,_p.primitive_type,_p.primitive_count,(int32_t)_p.base_vertex_idx,_p.start_idx,1,&_hr)')
th.write_text(s)
