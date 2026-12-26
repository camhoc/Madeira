/* SPDX-License-Identifier: GPL-3.0-or-later
 * Host exercise for the proposed source integration. Compile through
 * check.py with the 225 native declarations. No Wine or Metal needed.
 */
#include <assert.h>
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
#include "d3d9_unix_glue.h"
#include "nfsw_dispatch.inc"

static unsigned long base;
static unsigned draws, fail_at;
unsigned long ios_wow_base(void) { return base; }
NTSTATUS _d3d9_init(void *args)
{
    struct d3d9_init_params *p = args;
    p->native_hash = D3D9SHIM_API_HASH;
    p->status = !(p->api_hash == D3D9SHIM_API_HASH && p->api_version == 1 &&
                  p->op_count == 324 && p->ptr_size == 4);
    return p->status ? STATUS_REVISION_MISMATCH : STATUS_SUCCESS;
}
static int32_t mock(void *args, unsigned op, unsigned at)
{
    assert(op == 105);
    int32_t result = ++draws == fail_at ? (int32_t)0x80004005u : 0;
    memcpy((unsigned char *)args + at, &result, sizeof(result));
    return 0;
}
#define MAKE(name,id,sz,at,k) \
    int32_t _d3d9_Device9Ex_##name(void *args) { return mock(args, id, at); }
NF6_OPS(MAKE)
#undef MAKE
int32_t _d3d9_Device9Ex_DrawPrimitiveUP(void *args) { (void)args; abort(); }
int32_t _d3d9_Device9Ex_DrawIndexedPrimitiveUP(void *args) { (void)args; abort(); }

static struct d3d9_init_params init;
static struct nf6_packet msg;
static void ask(uint64_t request, uint64_t expected)
{
    init = (struct d3d9_init_params){NF6_API, request, 1, 4, 324, 1};
    int r = nf_wow64_entry(&init);
    if (r || init.status || init.native_hash != expected) fprintf(stderr, "query %llx reply %llx expected %llx rc=%d status=%d\n",(unsigned long long)request,(unsigned long long)init.native_hash,(unsigned long long)expected,r,init.status);
    assert(!r && !init.status && init.native_hash == expected);
}
static void prepare(unsigned n)
{
    memset(&msg, 0, sizeof msg);
    msg.magic = NF9_PACKET;
    msg.device = 0x1122334455667788ull;
    msg.count = n;
    msg.size = n*48;
    for (unsigned j = 0; j < n; ++j) {
        uint32_t rec[] = {105,48,0x55667788,0x11223344,4,0,0,6,0,2,0,0};
        memcpy(msg.data + 48*j, rec, sizeof rec);
    }
    draws = fail_at = 0;
}
int main(void)
{
    base = (uintptr_t)&init & ~(uintptr_t)UINT32_MAX;
    assert(base && (uintptr_t)&msg >> 32 == base >> 32);
    assert(nf_wow64_entry(NULL) == STATUS_INVALID_PARAMETER);
    assert(nf_wow64_entry((void *)(base + UINT32_MAX - 4)) == STATUS_INVALID_PARAMETER);
    ask(0, NF6_API);
    assert(!dxmt_nfsw_warm_mirror(&msg));
    ask(NF6_QUERY,NF6_ACK);
    ask(NF8_QUERY,NF8_ACK);
    ask(NF9_QUERY,NF9_ACK);
    assert(!dxmt_nfsw_warm_mirror(&msg));
    ask(NF10_QUERY,NF10_ACK);
    assert(dxmt_nfsw_warm_mirror(&msg));
    assert(!dxmt_nfsw_warm_mirror(NULL));
    assert(!dxmt_nfsw_warm_mirror((void *)(base + (1ull << 32))));
    ask(0, NF6_API);
    assert(!dxmt_nfsw_warm_mirror(&msg));
    ask(NF12_QUERY,NF12_ACK);
    assert(dxmt_nfsw_warm_mirror(&msg));
    init.native_hash = NF12_QUERY;
    init.ptr_size = 8;
    assert(nf_wow64_entry(&init) && init.status);
    assert(!dxmt_nfsw_warm_mirror(&msg));
    ask(NF12_QUERY,NF12_ACK);
    for (unsigned n = 1; n <= 8; ++n) {
        prepare(n);
        assert(!nf_wow64_entry(&msg) && draws == n && msg.done == n &&
               !msg.error && msg.seal == NF6_SEAL);
    }
    prepare(9);
    assert(nf_wow64_entry(&msg) == NF6_BAD && !draws);
    prepare(8);
    fail_at = 4;
    assert(!nf_wow64_entry(&msg) && draws == 4 && msg.done == 4 &&
           msg.error == 4 && msg.fail_op == 105 && msg.hr < 0);
    puts("PASS native source handshake, texture owner, revocation, indexed draws and error prefix");
    return 0;
}
