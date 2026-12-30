/* SPDX-License-Identifier: GPL-3.0-or-later
 * Native DXMT 225 clears its shared backing in dropMirror only if NO
 * mip is locked. READONLY Unlock does not upload, dirty, or trigger
 * noteLevelUploaded. Hold one already-written sibling solely around
 * the original write Unlock. Never dereference a mapped pointer or
 * unlock a mip whose temporary lock did not succeed. */
#pragma once
static inline struct nf5_stats *nf5_get(struct d3d9shim_device *d)
{
    struct d3d9shim_device_extra *e=d?D3D9SHIM_IMPL(d)->extra:NULL;
    return e && e->nf_m.enabled ? &e->nf_m:NULL;
}
static inline int nf5_unlock(struct nf5_tex *t,struct nf5_stats *s,
                            struct d3d9_Texture9_UnlockRect_params *p)
{
    unsigned level=p->Level, bit=nf5_bit(t,level), other=level?0:1;
    int taken=0, crossed;
    if (!s || !(t->writing&bit))
        return d3d9shim_native_call(D3D9OP_Texture9_UnlockRect,p,sizeof(*p));
    t->writing&=~bit;
    if ((t->written|bit)==t->mask && !t->writing) {
        ++s->closing;
        if (nf5_reserve(t)) {
            D3DLOCKED_RECT target={0};
            struct d3d9_Texture9_LockRect_params g={0};
            g.self=p->self;
            g.level=other;
            g.flags=D3DLOCK_READONLY;
            g.locked_rect=(uint32_t)(ULONG_PTR)&target;
            g.ret=E_FAIL;
            if (!d3d9shim_native_call(D3D9OP_Texture9_LockRect,&g,sizeof(g)) &&
                    (HRESULT)g.ret==D3D_OK) taken=1;
            else ++s->busy;
        } else ++s->limited;
    }
    crossed=d3d9shim_native_call(D3D9OP_Texture9_UnlockRect,p,sizeof(*p));
    /* Cleanup on all paths, including failure of the original operation.
     * Preserve the caller's original status, never resubmit its write. */
    if (taken) {
        struct d3d9_Texture9_UnlockRect_params u={0};
        u.self=p->self;
        u.Level=other;
        u.ret=E_FAIL;
        if (d3d9shim_native_call(D3D9OP_Texture9_UnlockRect,&u,sizeof(u)) ||
                (HRESULT)u.ret!=D3D_OK) {
            ++s->failures;
            t->mask=0;
            d3d9shim_log_once("[nfsw-mirror] sibling unlock failed, disabling this texture");
        } else if (!crossed && (HRESULT)p->ret==D3D_OK) {
            ++s->guarded;
            if (t->written!=t->mask) ++s->first;
        }
    }
    if (!crossed && (HRESULT)p->ret==D3D_OK) t->written|=bit;
    else { ++s->failures; t->mask=0; }
    return crossed;
}
