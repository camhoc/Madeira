/* SPDX-License-Identifier: GPL-3.0-or-later
 * Stream8 is a single synchronous operation. Both vertex and index mirrors
 * remain live until the host finishes restoring the device bindings. */
#ifndef NF8_GUEST_H
#define NF8_GUEST_H
_Static_assert(D3D9OP_Device9Ex_DrawPrimitiveUP == 106 &&
               sizeof(struct d3d9_Device9Ex_DrawPrimitiveUP_params)==32 &&
               offsetof(struct d3d9_Device9Ex_DrawPrimitiveUP_params,ret)==24,"UP ABI");
_Static_assert(D3D9OP_Device9Ex_DrawIndexedPrimitiveUP == 107 &&
               sizeof(struct d3d9_Device9Ex_DrawIndexedPrimitiveUP_params)==48 &&
               offsetof(struct d3d9_Device9Ex_DrawIndexedPrimitiveUP_params,ret)==40,"indexed UP ABI");
__attribute__((used,noinline))
void nf8_open(unsigned enable)
{
    char line[128];
    q6.stream8=enable && q6.on && q6.negotiated==2;
    snprintf(line,sizeof(line),"[nfsw-stream8] host=%u enabled=%u\n",q6.negotiated==2,q6.stream8);
    NF6_OUT(line);
}

/* -1 before submission uses the old split path. 0 indicates a failed
 * detach followed by verified restoration, so the original draw can run
 * once. 1 returns the result of the operation, including any errors. */
int nf8_submit(struct d3d9shim_device *dev, const struct nf8_stream *req, int32_t *result)
{
    struct nf6_packet *p=&q6.p;
    const unsigned len=8+sizeof(*req);
    unsigned n=p->count;
    if (!q6.stream8 || !q6.on || q6.dev!=dev || q6.busy || q6.cache->recording ||
        n>=NF6_MAX || p->size>NF6_CAP-len || !req->vb || !req->data ||
        !req->stride || !req->vertices || req->self!=p->device) return -1;
    void *tid=NF6_THREAD();
    if (q6.owner && q6.owner!=tid) {
        nf6_drain(NULL);
        q6.on=q6.stream8=0;
        NF6_OUT("[nfsw-batch] thread changed, remaining calls synchronous\n");
        return -1;
    }
    q6.owner=tid;
    unsigned char *b=p->data+p->size;
    const unsigned op=NF8_STREAM;
    memcpy(b,&op,4); memcpy(b+4,&len,4);
    memcpy(b+8,req,sizeof(*req));
    p->size+=len;
    p->count=++n;
    p->magic=NF8_PACKET;
    p->done=p->seal=p->error=p->fail_op=0;
    p->hr=p->rc=0;
    q6.busy=1;
    int32_t rc=__wine_unix_call_dispatcher(__wine_unixlib_handle,D3D9OP_init,p);
    uint32_t status;
    int32_t hr;
    memcpy(&hr,b+8+offsetof(struct nf8_stream,ret),4);
    memcpy(&status,b+8+offsetof(struct nf8_stream,status),4);
    p->magic=NF6_PACKET;
    ++q6.stats.packets;
    q6.stats.ops+=p->done;
    q6.stats.bytes+=p->size;
    if (n>q6.stats.peak) q6.stats.peak=n;
    int complete=!rc && p->seal==NF6_SEAL && p->done==n;
    int ok=complete && !p->rc && !p->error && status==1 && hr>=0;
    int retry=complete && status==2 && hr<0 && p->error==n && p->fail_op==op;
    if (ok) {
        unsigned extra=2u+!!req->ib;
        q6.stats.ops+=extra;
        ++q6.stats.draws;
        ++q6.stats.merged;
        q6.stats.with_state+=n>1;
        q6.stats.avoided+=extra+(n>1);
    } else {
        int32_t why=rc?rc:p->rc?p->rc:p->hr?p->hr:NF6_BAD;
        nf6_stop(p->fail_op,why);
        q6.stream8=0;
        if (!complete || hr>=0) hr=(int32_t)0x80004005u;
    }
    p->size=p->count=0;
    q6.busy=0;
    *result=hr;
    return retry ? 0 : 1;
}
#endif
