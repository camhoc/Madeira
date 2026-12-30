"""Apply the WoW64 D3D9 guest reference fix to Madeira Nightly 0.2.225."""
from pathlib import Path
src=Path('src/dxmt/src/d3d9shim')
def sub(t, before, after):
    if t.count(before)!=1: raise ValueError(before)
    return t.replace(before,after)
obj=src/'d3d9shim_object.c'
cust=src/'d3d9shim_custom.c'
s=obj.read_text()
s=sub(s,'''    set_device_field(&impl->o.hdr, device);
    set_usage(&impl->o.hdr, usage);''','''    set_device_field(&impl->o.hdr, device);
    /* World Native 1. The allocator already returned public count 1.
     * Replay the normal 0 -> 1 edge once with the device now known.
     * create_wrapper runs under table_lock. Do not pin implicit cache
     * entries in adopt_child until a caller actually acquires them. */
    if (flags & D3D9SHIM_F_DEVICE_CHILD) {
        impl->o.hdr.refcount = 0;
        obj_addref_locked(&impl->o.hdr);
    }
    set_usage(&impl->o.hdr, usage);''')
s=sub(s,'''        if (impl->flags & D3D9SHIM_F_DEVICE_CHILD) {
            struct d3d9shim_object *dev = device_field(obj);

            if (dev && dev != obj)
                obj_release_locked(dev);
        }
        obj_maybe_destroy(impl);''','''        /* Match MTLD3D9StateBlock::Release. Hold the device through
         * child teardown, then release the pin last. Both drops can
         * destroy objects, so do not touch the child after the first. */
        struct d3d9shim_object *dev = NULL;
        if (impl->flags & D3D9SHIM_F_DEVICE_CHILD) {
            dev = device_field(obj);
            if (dev == obj) dev = NULL;
        }
        obj_maybe_destroy(impl);
        if (dev)
            obj_release_locked(dev);''')
s=sub(s,'''            impl->o.device.d3d9 = NULL;
            obj_release_locked(parent);''','''            impl->o.device.d3d9 = NULL;
            obj->parent = NULL; /* The public drop may delete the interface. */
            obj_release_locked(parent);''')
# Bounded diagnostic at the same ordinal as the old crash and once beyond it.
s=sub(s,'#include "d3d9shim_object.h"', '''#include "d3d9shim_object.h"
__declspec(dllimport) int __cdecl __wine_dbg_output(const char *text);''')
s=sub(s,'    impl->flags |= D3D9SHIM_F_DEAD;',r'''    impl->flags |= D3D9SHIM_F_DEAD;
    if (obj->kind == D3D9SHIM_KIND_STATEBLOCK) {
        static unsigned int seen; /* table_lock held */
        if (seen < 8) {
            ++seen;
            if (seen == 3)
                __wine_dbg_output("[nfsw-native1] state block teardown 3\n");
            if (seen == 8)
                __wine_dbg_output("[nfsw-native1] state block teardown 8\n");
        }
    }''')
u=cust.read_text()
u=sub(u,'#include "d3d9shim_object.h"',r'''#include "d3d9shim_object.h"
__declspec(dllimport) int __cdecl __wine_dbg_output(const char *text);
#define NF_BACKEND "native"
#define NF_PRINT(line) __wine_dbg_output(strcat((line), "\n"))
static volatile LONG nf_enabled;
''' + Path('frames.h').read_text())
u=sub(u,'    *device_out = dev;',r'''    InterlockedExchange(&nf_enabled, nf_for_game());
    __wine_dbg_output("[nfsw-native1] native device created, child reference fix active\n");
    *device_out = dev;''')
u=sub(u,'''    HRESULT hr;

    if (!window && extra)''','''    HRESULT hr;
    int64_t frame_start = nf_enabled ? nf_now() : 0;

    if (!window && extra)''')
u=sub(u,'''    hr = has_flags ? (HRESULT)p.present_ex.ret : (HRESULT)p.present.ret;
    d3d9shim_unlock(dev);
    return hr;''','''    hr = has_flags ? (HRESULT)p.present_ex.ret : (HRESULT)p.present.ret;
    d3d9shim_unlock(dev);
    if (frame_start && hr == D3D_OK) {
        /* Native shim has dimensions, but no host AA / GPU timings. */
        nf_report(dev, frame_start, nf_now(), 0, 0,
                  extra ? extra->backbuffer_width : 0, extra ? extra->backbuffer_height : 0,
                  0, 0, 0);
    }
    return hr;''')
obj.write_text(s)
cust.write_text(u)
