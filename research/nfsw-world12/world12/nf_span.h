/* SPDX-License-Identifier: MIT
 * Madeira World Native 3. Derive a compact vertex slice from a D3D9 draw.
 * The caller owns a stable IB mirror and separate, 4-byte aligned scratch
 * storage for NF_MAX_INDICES uint32_t. Use the result synchronously.
 */
#ifndef MADEIRA_NF_SPAN_H
#define MADEIRA_NF_SPAN_H

#include <stdint.h>
#include <string.h>

#define NF_MAX_INDICES 16384u

struct nf_span {
    uint32_t start, bytes, vertices, count;
    const void *indices;
};

/* Access through memcpy for possibly unaligned byte-addressed lock mirrors.
 * All native targets here have the same byte order as the D3D9 guest. */
static inline uint32_t nf_span_load(const unsigned char *p, uint32_t width)
{
    if (width == 2) {
        uint16_t v;
        memcpy(&v, p, sizeof(v));
        return v;
    } else {
        uint32_t v;
        memcpy(&v, p, sizeof(v));
        return v;
    }
}

/* start includes the stream offset. count is the actual index count (or
 * vertex count for a non-indexed draw). A zero return requests the normal
 * renderer path. Never infer the fetch interval from the last Lock size. */
static inline int nf_span_build(struct nf_span *out, uint32_t *scratch,
                                uint32_t vb_size, uint32_t offset,
                                uint32_t stride, uint32_t topology,
                                uint32_t primitives, int64_t base,
                                const void *ib, uint32_t ib_size,
                                uint32_t start_idx, uint32_t width)
{
    uint32_t i, n, lo, hi, vertices;
    int64_t first, last;
    const unsigned char *src = NULL;
    if (!out)
        return 0;
    memset(out, 0, sizeof(*out));
    if (offset >= vb_size || stride < 4 || stride > 256 ||
        ((offset | stride) & 3u) || !primitives || primitives > NF_MAX_INDICES)
        return 0;
    switch (topology) {
    case 1: n = primitives; break;      /* point list */
    case 2: n = 2 * primitives; break;  /* line list */
    case 3: n = primitives + 1; break;  /* line strip */
    case 4: n = 3 * primitives; break;  /* triangle list */
    case 5: n = primitives + 2; break;  /* triangle strip */
    default: return 0;
    }
    if (n > NF_MAX_INDICES)
        return 0;
    if (!width) {
        if (ib || ib_size || start_idx || base < 0 || base > UINT32_MAX)
            return 0;
        lo = 0;
        hi = n - 1;
    } else {
        uint32_t capacity;
        if (!ib || (width != 2 && width != 4) ||
            base < INT32_MIN || base > INT32_MAX)
            return 0;
        /* Bound the entire read before multiplying start_idx by width.
         * Reject a wrapped guest address even on a 32-bit build. */
        capacity = ib_size / width;
        if (start_idx > capacity || n > capacity - start_idx ||
            (uintptr_t)ib > UINTPTR_MAX - ((start_idx + n) * width - 1u))
            return 0;
        src = (const unsigned char *)ib + start_idx * width;
        lo = UINT32_MAX;
        hi = 0;
        for (i = 0; i < n; ++i) {
            uint32_t v = nf_span_load(src + i * width, width);
            if (v < lo) lo = v;
            if (v > hi) hi = v;
        }
    }

    /* A negative BaseVertexIndex is legal. Check in signed 64-bit space
     * before converting to byte offsets. Both products now fit uint32_t. */
    first = base + (int64_t)lo;
    last = base + (int64_t)hi;
    if (first < 0 || last >= (int64_t)((vb_size - offset) / stride))
        return 0;
    vertices = (uint32_t)(last - first + 1);
    if (vertices * stride > 65536u)
        return 0;
    if (src && (lo || ((uintptr_t)src & 3u))) {
        unsigned char *dst = (unsigned char *)scratch;
        if (!scratch || ((uintptr_t)scratch & 3u))
            return 0;
        if (!lo) {
            memcpy(dst, src, n * width);
        } else if (width == 2) {
            for (i = 0; i < n; ++i) {
                uint16_t v = (uint16_t)(nf_span_load(src + 2 * i, 2) - lo);
                memcpy(dst + 2 * i, &v, sizeof(v));
            }
        } else {
            for (i = 0; i < n; ++i)
                scratch[i] = nf_span_load(src + 4 * i, 4) - lo;
        }
        src = dst;
    }
    out->start = offset + (uint32_t)first * stride;
    out->bytes = vertices * stride;
    out->vertices = vertices;
    out->count = n;
    out->indices = src;
    return 1;
}

#endif
