"""Apply the second NFS World change after patch.py. Only the i386 DXMT guest is rebuilt."""
from pathlib import Path
src=Path('src/dxmt/src/d3d9shim')
def update(name, edits):
    f=src/('d3d9shim_'+name)
    s=f.read_text()
    for before,after in edits:
        assert s.count(before)==1, (name,before)
        s=s.replace(before,after)
    f.write_text(s.replace('[nfsw-native1]', '[nfsw-native2]'))

update('object.h', [
('    UINT           backbuffer_height;', '''    UINT           backbuffer_height;
    unsigned int   nf_aa, nf_quality, nf_samples, nf_resets;
    int            nf_game;'''),
('/* Reset invalidates', '''unsigned int nfsw_prepare_reset(struct d3d9shim_device *dev);
void nfsw_finish_reset(struct d3d9shim_device *dev);
extern volatile LONG nfsw_msaa_cap;
static inline unsigned int nfsw_samples(unsigned int requested, unsigned int quality)
{
    return requested == 4 && quality == 0 && nfsw_msaa_cap ? 2 : requested;
}

/* Reset invalidates''')])

reset_helpers=r'''static unsigned int
nfsw_drop_unused(struct d3d9shim_object **slot, int all)
{
    /* The guest holds one private ref per binding. Public refs belong
     * to the game. A sublevel delegates its public count to its texture;
     * this only releases a binding, never the texture's sublevel slot. */
    if (!*slot || (!all && (*slot)->refcount != 0))
        return 0;
    drop_child(slot);
    return 1;
}

static unsigned int
nfsw_release_slots(struct d3d9shim_device *dev, int all)
{
    unsigned int i, j, count = 0;
    table_lock();
    for (i = 0; i < D3D_MAX_SIMULTANEOUS_RENDERTARGETS; ++i)
        count += nfsw_drop_unused(&dev->render_targets[i], all);
    count += nfsw_drop_unused(&dev->depth_stencil, all);
    for (i = 0; i < D3D9SHIM_MAX_SWAPCHAINS; ++i) {
        struct d3d9shim_object *obj = dev->swapchains[i];
        struct d3d9shim_swapchain *sc;
        if (!obj)
            continue;
        sc = &D3D9SHIM_IMPL(obj)->o.swapchain;
        for (j = 0; j < D3D9SHIM_MAX_BACK_BUFFERS; ++j)
            count += nfsw_drop_unused(&sc->back_buffers[j], all);
        /* DXMT resets its implicit chain in place. Keep that wrapper so
         * a retained GetSwapChain(0) stays visible to future resets. */
        if (all)
            sc->back_buffer_count = 0;
    }
    for (i = 0; i < D3D9SHIM_MAX_TEXTURE_SLOTS; ++i)
        count += nfsw_drop_unused(&dev->textures[i], all);
    for (i = 0; i < D3D9_MAX_VERTEX_STREAMS; ++i) {
        count += nfsw_drop_unused(&dev->stream_buffers[i], all);
        if (!dev->stream_buffers[i]) {
            dev->stream_offsets[i] = 0;
            dev->stream_strides[i] = 0;
        }
    }
    count += nfsw_drop_unused(&dev->index_buffer, all);
    if (all) {
        drop_child(&dev->vertex_declaration);
        drop_child(&dev->vertex_shader);
        drop_child(&dev->pixel_shader);
        dev->in_scene = 0;
    }
    table_unlock();
    return count;
}

unsigned int nfsw_prepare_reset(struct d3d9shim_device *dev)
{
    /* Each surviving wrapper owns a host reference. Retire cache-only
     * wrappers before the non-Ex runtime checks losable resources. */
    return nfsw_release_slots(dev, 0);
}

void nfsw_finish_reset(struct d3d9shim_device *dev)
{
    (void)nfsw_release_slots(dev, 1);
}

'''
update('object.c',[
('''        for (i = 0; i < D3D9SHIM_MAX_SWAPCHAINS; i++)
            drop_child(&impl->o.device.swapchains[i]);
        for (i = 0; i < D3D_MAX_SIMULTANEOUS_RENDERTARGETS; i++)
            drop_child(&impl->o.device.render_targets[i]);
        drop_child(&impl->o.device.depth_stencil);''',
'''        /* Break the two-way private chain/backbuffer link at shutdown. */
        d3d9shim_device_invalidate_children(&impl->o.device);'''),
('''            impl->o.volume.container = container;
    }
    d3d9shim_obj_addref_private(child);
    if (!(D3D9SHIM_IMPL(child)->flags & D3D9SHIM_F_SUBRESOURCE))
        d3d9shim_obj_addref_private(container);''',
'''            impl->o.volume.container = container;
        /* Match obj_destroy exactly once per wrapper, even when RT0 and
         * GetBackBuffer alias. A device is pinned by public refs only. */
        if (!(extra_flags & D3D9SHIM_F_SUBRESOURCE) &&
                container->kind != D3D9SHIM_KIND_DEVICE &&
                container->kind != D3D9SHIM_KIND_D3D9)
            d3d9shim_obj_addref_private(container);
    }
    d3d9shim_obj_addref_private(child);'''),
('/* Reset destroys and recreates the implicit swapchain',reset_helpers+'/* Reset destroys and recreates the implicit swapchain')])

# Affect resource creation, never capability queries. Use the actual generated
# structure for each slot rather than relying on shared member offsets.
surface_switch='''    switch (slot) {\n'''
for i in ['CreateRenderTarget','CreateDepthStencilSurface','CreateRenderTargetEx','CreateDepthStencilSurfaceEx']:
    surface_switch+=f'''    case D3D9OP_Device9Ex_{i}: {{
        struct d3d9_Device9Ex_{i}_params *p = block;
        p->multisample_type = nfsw_samples(p->multisample_type, p->multisample_quality);
        break;
    }}
'''
surface_switch+='''    case D3D9OP_Device9Ex_CreateAdditionalSwapChain: {
        struct d3d9_Device9Ex_CreateAdditionalSwapChain_params *p = block;
        D3DPRESENT_PARAMETERS *pp = (D3DPRESENT_PARAMETERS *)(ULONG_PTR)p->parameters;
        if (pp && nfsw_msaa_cap)
            pp->MultiSampleType = nfsw_samples(pp->MultiSampleType, pp->MultiSampleQuality);
        break;
    }
    default:
        break;
    }

'''
update('main.c',[('    d3d9shim_obj_note_call(slot, block);',
    surface_switch+'    d3d9shim_obj_note_call(slot, block);')])

probe=r'''volatile LONG nfsw_msaa_cap;

static unsigned int nf_apply(D3DPRESENT_PARAMETERS *pp)
{
    unsigned int requested = pp->MultiSampleType;
    if (nfsw_msaa_cap)
        pp->MultiSampleType = nfsw_samples(requested, pp->MultiSampleQuality);
    return requested;
}

/* Probe only an unpublished, newly created device. At this point no
 * client can already own this backbuffer handle. Do not use this on
 * arbitrary live objects: interned handles own only one host reference. */
static unsigned int nf_initial_samples(uint64_t device)
{
    struct d3d9_Device9Ex_GetBackBuffer_params b = {0};
    struct d3d9_Surface9_GetDesc_params q = {0};
    struct d3d9_Surface9_Release_params r = {0};
    D3DSURFACE_DESC desc = {0};
    unsigned int count = 0;
    b.self = device;
    b.backbuffer_type = D3DBACKBUFFER_TYPE_MONO;
    b.ret = E_FAIL;
    if (d3d9shim_native_call(D3D9OP_Device9Ex_GetBackBuffer, &b, sizeof(b)) ||
            FAILED((HRESULT)b.ret) || !b.backbuffer)
        return 0;
    q.self = b.backbuffer;
    q.pDesc = (uint32_t)(ULONG_PTR)&desc;
    q.ret = E_FAIL;
    if (!d3d9shim_native_call(D3D9OP_Surface9_GetDesc, &q, sizeof(q)) &&
            SUCCEEDED((HRESULT)q.ret) && desc.Width && desc.Height)
        count = desc.MultiSampleType == D3DMULTISAMPLE_NONE ? 1 :
                desc.MultiSampleType == D3DMULTISAMPLE_NONMASKABLE ? 0 :
                (unsigned int)desc.MultiSampleType;
    r.self = b.backbuffer;
    if (d3d9shim_native_call(D3D9OP_Surface9_Release, &r, sizeof(r)))
        d3d9shim_log_once("native backbuffer probe release failed");
    return count;
}

'''
update('custom.c',[
('static int nf_for_game(void)','static int nf_is_game(void)'),
('    char option[4];\n    if (n<8','    if (n<8'),
('    return GetEnvironmentVariableA("MADEIRA_NFSW_PROBE",option,sizeof(option))!=1 || option[0]!=\'0\';',
'''    return 1;
}
static int nf_option(const char *key)
{
    char option[4];
    return GetEnvironmentVariableA(key,option,sizeof(option))!=1 || option[0]!='0';'''),
('HRESULT\nd3d9shim_custom_create_device(',probe+'HRESULT\nd3d9shim_custom_create_device('),
('''    if (device_out)
        *device_out = NULL;''','''    unsigned int requested, sent;
    int game;
    if (device_out)
        *device_out = NULL;'''),
('    /* MUST-NOT-FORGET', '''    game = nf_is_game();
    InterlockedExchange(&nfsw_msaa_cap, game && nf_option("MADEIRA_NFSW_MSAA"));
    requested = nf_apply(parameters);
    sent = parameters->MultiSampleType;

    /* MUST-NOT-FORGET'''),
('        extra->is_ex = is_ex;', '''        extra->is_ex = is_ex;
        extra->nf_game = game;
        extra->nf_aa = sent;
        extra->nf_quality = parameters->MultiSampleQuality;
        extra->nf_samples = game && nf_option("MADEIRA_NFSW_PROBE") ? nf_initial_samples(handle) : 0;'''),
(r'''    InterlockedExchange(&nf_enabled, nf_for_game());
    __wine_dbg_output("[nfsw-native1] native device created, child reference fix active\n");''',
r'''    InterlockedExchange(&nf_enabled, game && nf_option("MADEIRA_NFSW_PROBE"));
    if (game) {
        char line[192];
        snprintf(line, sizeof(line),
                "[nfsw-native2] create requested=%u sent=%u bbSamples=%u ex=%u\n",
                requested, sent, extra ? extra->nf_samples : 0, (unsigned int)is_ex);
        __wine_dbg_output(line);
    }'''),
('''    HRESULT hr;

    if (!parameters)
        return D3DERR_INVALIDCALL;''',
'''    HRESULT hr;
    unsigned int requested, sent, dropped = 0;
    int cleanup = extra && extra->nf_game && !is_ex && !extra->is_ex;

    if (!parameters)
        return D3DERR_INVALIDCALL;'''),
('    device_window = parameters->hDeviceWindow;', '''    requested = nf_apply(parameters);
    sent = parameters->MultiSampleType;
    if (cleanup)
        dropped = nfsw_prepare_reset(dev);
    device_window = parameters->hDeviceWindow;'''),
('''    if (SUCCEEDED(hr)) {
        /* A Reset destroys and recreates the implicit chain and its back
         * buffers, so every cached child identity is stale: drop them and let
         * the next GetBackBuffer / GetSwapChain resolve fresh handles. */
        d3d9shim_device_invalidate_children(dev);''',
r'''    if (extra && extra->nf_game) {
        unsigned int seq = ++extra->nf_resets;
        if (seq <= 4 || !(seq & (seq-1)) || SUCCEEDED(hr)) {
            char line[224];
            snprintf(line, sizeof(line),
                    "[nfsw-native2] reset #%u requested=%u sent=%u dropped=%u result=0x%08x\n",
                    seq, requested, sent, dropped, (unsigned int)hr);
            __wine_dbg_output(line);
        }
    }
    if (SUCCEEDED(hr)) {
        if (extra) {
            extra->nf_aa = sent;
            extra->nf_quality = parameters->MultiSampleQuality;
            extra->nf_samples = 0; /* only queried on an unpublished device */
        }
        if (cleanup)
            nfsw_finish_reset(dev);
        else
            d3d9shim_device_invalidate_children(dev);'''),
('        /* Native shim has dimensions, but no host AA / GPU timings. */',
'        /* Zero bbSamples = no descriptor measured for this swapchain. */'),
('                  0, 0, 0);','''                  extra ? extra->nf_aa : 0, extra ? extra->nf_quality : 0,
                  extra ? extra->nf_samples : 0);''')])

# These counters are an inventory for diagnosis, never authority to release
# an object. Do not scan on any draw/present or in the steady-state loop.
update('object.h', [
('#define D3D9SHIM_F_DEAD', '#define NFSW_DEFAULT_POOL 0x0040u\n#define D3D9SHIM_F_DEAD'),
('unsigned int nfsw_prepare_reset(', '''void nfsw_reset_inventory(struct d3d9shim_device *dev, unsigned int *counts);
unsigned int nfsw_prepare_reset(''')])
pool_edits=[]
for obj in ('Texture','CubeTexture','VolumeTexture','VertexBuffer','IndexBuffer'):
    line='        usage = ((const struct d3d9_Device9Ex_Create'+obj+'_params *)block)->usage;'
    pool_edits.append((line, line+'\n        if (((const struct d3d9_Device9Ex_Create'+obj+'_params *)block)->pool == 0)\n            flags |= NFSW_DEFAULT_POOL;'))
update('object.c',pool_edits+[
('void nfsw_finish_reset(','''void nfsw_reset_inventory(struct d3d9shim_device *dev, unsigned int *counts)
{
    unsigned int b;
    struct d3d9shim_impl *it;
    table_lock();
    for (b = 0; b < D3D9SHIM_HASH_BUCKETS; ++b) {
        for (it = d3d9shim_hash[b]; it; it = it->hash_next) {
            struct d3d9shim_object *o = &it->o.hdr;
            if (device_field(o) != &dev->hdr || (it->flags & D3D9SHIM_F_DEAD))
                continue;
            if (o->kind == D3D9SHIM_KIND_SURFACE && (it->flags & D3D9SHIM_F_IMPLICIT))
                ++counts[o->refcount ? 0 : 1];
            else if (o->kind == D3D9SHIM_KIND_STATEBLOCK)
                ++counts[2];
            else if (it->flags & NFSW_DEFAULT_POOL)
                ++counts[o->refcount ? 3 : 4];
            else if (o->kind == D3D9SHIM_KIND_SURFACE &&
                     !(it->flags & D3D9SHIM_F_SUBRESOURCE) &&
                     (get_usage(o) & (D3DUSAGE_RENDERTARGET | D3DUSAGE_DEPTHSTENCIL)))
                ++counts[5];
            else if (o->kind == D3D9SHIM_KIND_SWAPCHAIN && !(it->flags & D3D9SHIM_F_IMPLICIT))
                ++counts[6];
        }
    }
    table_unlock();
}

void nfsw_finish_reset(''')])
update('custom.c',[('''            __wine_dbg_output(line);
        }
    }
    if (SUCCEEDED(hr)) {
        if (extra)''',r'''            __wine_dbg_output(line);
            if (FAILED(hr) && cleanup) {
                unsigned int c[7] = {0};
                nfsw_reset_inventory(dev, c);
                snprintf(line, sizeof(line),
                        "[nfsw-native2] held implicitPublic=%u implicitPrivate=%u blocks=%u defaultPublic=%u defaultPrivate=%u rtDs=%u additionalChains=%u\n",
                        c[0], c[1], c[2], c[3], c[4], c[5], c[6]);
                __wine_dbg_output(line);
            }
        }
    }
    if (SUCCEEDED(hr)) {
        if (extra)''')])
