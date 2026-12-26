/* SPDX-License-Identifier: GPL-3.0-or-later
 * ARM64 static receiver. Only the 32-bit D3D9 startup slot is extended.
 * Standalone and regular source builds use the same receiver. */
#include "wire.h"
extern int32_t _d3d9_init(void *);
#define NF_DECL(name,op,bytes,offset,kind) extern int32_t _d3d9_Device9Ex_##name(void *);
NF6_OPS(NF_DECL)
#undef NF_DECL
#include "nf8_host.h"
static inline __attribute__((always_inline)) uint32_t word(const void *p) {
    uint32_t u; __builtin_memcpy(&u,p,4); return u;
}
static inline __attribute__((always_inline)) uint64_t wide(const void *p) {
    uint64_t u; __builtin_memcpy(&u,p,8); return u;
}
#include "nf12_host.h"
int32_t nf6_entry(void *arg) {
    if (!arg) return NF6_BAD;
    uint64_t magic=wide(arg);
    int streaming=magic==NF8_PACKET, multi=magic==NF9_PACKET;
    if (!streaming && !multi && magic!=NF6_PACKET) {
        struct nf6_init *v=(struct nf6_init *)arg;
        int ask8=v->answer==NF8_QUERY, ask9=v->answer==NF9_QUERY;
        int ask=(ask9 || ask8 || v->answer==NF6_QUERY) && v->api==NF6_API && v->ptr==4 &&
                v->version==1 && v->ops==324;
        int32_t status=_d3d9_init(arg);
        if (ask && !status && !v->status && v->answer==NF6_API)
            v->answer=ask9?NF9_ACK:ask8?NF8_ACK:NF6_ACK;
        return status;
    }
    if ((uintptr_t)arg & 7) return NF6_BAD;
    struct nf6_packet *p=(struct nf6_packet *)arg;
    uint32_t bytes=p->size, n=p->count, pos=0;
    p->done=p->error=p->fail_op=p->seal=0; p->hr=p->rc=0;
    if (!n || n>NF6_MAX || bytes>NF6_CAP || bytes<n*32 ||
        !p->device || (bytes&7) ||
        (uint32_t)(uintptr_t)arg>0xffffffffu-48u-bytes) return NF6_BAD;
    /* A Stream8 packet must finish with exactly one stream command.
       Keep the validated arguments on our stack across state setters. */
    struct nf8_stream stream;
    unsigned char *tail=0;
    struct nf12_shadow *cache12=0;
    /* Capture offsets, opcodes and float register bounds in native memory
       during the validation pass. No second interpretation of mutable
       guest lengths or array indices after dispatch begins. */
    struct nf12_plan {uint16_t pos; uint8_t op, count; uint32_t first;} plan[NF6_MAX];
    uint32_t normal=n, draw_count=0;
    if (streaming) {
        const uint32_t length=sizeof(stream)+8u;
        if (bytes<length) return NF6_BAD;
        normal=n-1;
        bytes-=length;
        tail=p->data+bytes+8;
        if (word(tail-8)!=NF8_STREAM || word(tail-4)!=length) return NF6_BAD;
        __builtin_memcpy(&stream,tail,sizeof(stream));
        if (stream.self!=p->device || !nf8_valid(&stream)) return NF6_BAD;
    }
    /* All records checked before any call. The Wow64 B windows of this
       build are aligned to 4 GiB. Shader pointers address the inline
       copy directly following the parameter block. No pointer retention. */
    for (uint32_t i=0;i<normal;++i) {
        if (bytes-pos<32) return NF6_BAD;
        unsigned char *b=p->data+pos+8;
        uint32_t op=word(b-8), len=word(b-4), fixed, kind;
        if (len>bytes-pos || wide(b)!=p->device) return NF6_BAD;
        unsigned marked=op&NF12_MARK;
        if (marked) {
            op^=NF12_MARK;
            if ((op!=117 && op!=132) || len<32 || !word(b+20) ||
                (uint32_t)(uintptr_t)arg>0xffffffffu-NF12_AT-sizeof(struct nf12_shadow)) return NF6_BAD;
            if (!cache12) {
                cache12=(struct nf12_shadow*)((unsigned char*)arg+NF12_AT);
                if (cache12->magic!=NF12_STAMP || cache12->device!=p->device) return NF6_BAD;
            }
        }
        switch(op) {
#define NF_CHECK(name,id,sz,off,k) case id:fixed=sz+8;kind=k;break;
            NF6_OPS(NF_CHECK)
#undef NF_CHECK
            default:return NF6_BAD;
        }
        /* Require the full ABI prefix before reading any op-specific fields. */
        if (len<fixed) return NF6_BAD;
        uint32_t vectors=0,start=0;
        if (kind>1) {
            uint32_t count=word(b+16);
            if (!count || count>32 || word(b+8)>kind-count ||
                word(b+12)!=(uint32_t)(uintptr_t)(b+24)) return NF6_BAD;
            fixed+=16*count;
            if (marked) {vectors=count;start=word(b+8);}
        } else if (kind==1) {
            if (multi) {
                /* Draw9 has no transient payloads. Validate all records,
                 * including any trailing state, before the first dispatch. */
                if (op!=105 || len!=48 || word(b+8)!=4 || !word(b+20) ||
                    !word(b+28) || ++draw_count>NF9_LIMIT) return NF6_BAD;
            } else if (i+1!=n) return NF6_BAD;
        }
        if (len!=fixed) return NF6_BAD;
        plan[i]=(struct nf12_plan){pos,op,vectors,start};
        pos+=len;
    }
    if (pos!=bytes || (multi && !draw_count)) return NF6_BAD;
    for (uint32_t i=0;i<normal;++i) {
        unsigned char *b=p->data+plan[i].pos+8;
        uint32_t op=plan[i].op;
        int32_t rc,hr;
        if (plan[i].count) {
            if (word(b+8)!=plan[i].first || word(b+16)!=plan[i].count ||
                word(b+12)!=(uint32_t)(uintptr_t)(b+24) || !word(b+20)) return NF6_BAD;
            if (nf12_filter(cache12,b,op,plan[i].first,plan[i].count)) {p->done=i+1;continue;}
        }
        switch(op) {
#define NF_DO(name,id,sz,off,k) case id:rc=_d3d9_Device9Ex_##name(b);hr=(int32_t)word(b+off);break;
            NF6_OPS(NF_DO)
#undef NF_DO
            default:return NF6_BAD;
        }
        p->done=i+1;
        if (rc || hr<0) {
            p->error=i+1; p->fail_op=op; p->hr=hr; p->rc=rc;
            /* No command can be replayed twice, including a failed draw. */
            break;
        }
    }
    if (streaming && !p->error) {
        int32_t hr;
        int32_t rc=nf8_submit(&stream,tail,&hr);
        p->done=n;
        if (rc || hr<0) {
            p->error=n; p->fail_op=NF8_STREAM; p->hr=hr; p->rc=rc;
        }
    }
    p->seal=NF6_SEAL;
    return 0;
}
