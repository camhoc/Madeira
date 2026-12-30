/* SPDX-License-Identifier: GPL-3.0-or-later
 * Madeira World Native6. Private, versioned extension for Nightly 225.
 * No host pointers or function addresses cross the boundary.
 */
#ifndef NF6_WIRE_H
#define NF6_WIRE_H
#include <stdint.h>
#include <stddef.h>
#define NF6_QUERY  0x36514e4644423031ull
#define NF6_ACK    0x36414e4644423031ull
#define NF6_PACKET 0x36504e4644423031ull
#define NF6_SEAL   0x36444f4eu
#define NF6_CAP 16384u
#define NF6_MAX 128u
#define NF6_API 0xf49329770a2bc97bull
#define NF6_BAD ((int32_t)0xc000000du)
/* method, operation, ABI bytes, HRESULT offset, max float regs / 1=draw */
#define NF6_OPS(X) \
 X(SetRenderState,80,24,16,0) \
 X(SetTexture,88,24,20,0) \
 X(SetTextureStageState,90,24,20,0) \
 X(SetSamplerState,92,24,20,0) \
 X(DrawPrimitive,104,24,20,1) \
 X(DrawIndexedPrimitive,105,40,32,1) \
 X(SetVertexDeclaration,110,24,16,0) \
 X(SetVertexShader,115,24,16,0) \
 X(SetVertexShaderConstantF,117,24,20,256) \
 X(SetStreamSource,123,32,28,0) \
 X(SetIndices,127,24,16,0) \
 X(SetPixelShader,130,24,16,0) \
 X(SetPixelShaderConstantF,132,24,20,224)
struct nf6_init {
    uint64_t api, answer;
    uint32_t version, ptr, ops, status;
};
struct nf6_packet {
    uint64_t magic, device;
    uint32_t size, count; /* data bytes excluding header, command count */
    uint32_t done, error, fail_op; /* one-based index of first error */
    int32_t hr, rc; /* first failing HRESULT / NTSTATUS */
    uint32_t seal;
    unsigned char data[NF6_CAP];
};
struct nf6_record {
    uint32_t op, len; /* header included, 8-byte aligned */
};
_Static_assert(offsetof(struct nf6_packet,data)==48,"packet");
_Static_assert(sizeof(struct nf6_record)==8,"record");
_Static_assert(sizeof(struct nf6_init)==32,"startup");

/* Stream8 embeds one synchronous transient draw after zero or more state records.
 * Only 32-bit guest data offsets and opaque device/resource handles cross to DXMT. */
#define NF8_QUERY  0x38514e4644423031ull
#define NF8_ACK    0x38414e4644423031ull
#define NF8_PACKET 0x38504e4644423031ull
#define NF8_STREAM 0x80000008u
struct nf8_stream {
    uint64_t self,vb,ib;
    uint32_t offset,stride,topology,primitives,data,vertices,index_data,index_format;
    int32_t ret;
    uint32_t status;
};
_Static_assert(sizeof(struct nf8_stream)==64,"Stream8 ABI");
_Static_assert(offsetof(struct nf8_stream,ret)==56,"Stream8 result");

/* Draw9. A distinct packet type is only enabled after the new handshake. */
#define NF9_QUERY  0x39514e4644423031ull
#define NF9_ACK    0x39414e4644423031ull
#define NF9_PACKET 0x39504e4644423031ull
#define NF9_LIMIT 8u
#define NF9_KIND 0x90000009u
#endif
