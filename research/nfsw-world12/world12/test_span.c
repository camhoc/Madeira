/* SPDX-License-Identifier: MIT
 * Linux host differential test for the exact header used by the i386 shim.
 * No game assets or device calls are involved.
 */
#include "nf_span.h"
#include <assert.h>
#include <stdio.h>

static uint32_t random_state = 0xfe10da31u;
static uint32_t storage[NF_MAX_INDICES + 2];
static uint32_t *const scratch = storage + 1;
static uint32_t raw[NF_MAX_INDICES + 32];
static uint32_t original[NF_MAX_INDICES];
static unsigned accepted[3], rejected[3];

static uint32_t rnd(void)
{
    uint32_t x = random_state;
    x ^= x << 13;
    x ^= x >> 17;
    x ^= x << 5;
    return random_state = x;
}

static void put(unsigned char *dst, uint32_t width, uint32_t v)
{
    if (width == 2) {
        uint16_t t = (uint16_t)v;
        memcpy(dst, &t, sizeof(t));
    } else {
        memcpy(dst, &v, sizeof(v));
    }
}

static uint32_t get(const void *src, uint32_t i, uint32_t width)
{
    const unsigned char *p = (const unsigned char *)src + i * width;
    if (width == 2) {
        uint16_t t;
        memcpy(&t, p, sizeof(t));
        return t;
    } else {
        uint32_t t;
        memcpy(&t, p, sizeof(t));
        return t;
    }
}

/* Compare the actual byte address of every vertex fetch before and after
 * the transformation. Compute the reference from independent 64-bit byte
 * positions using the original generated indices. */
static void compare(uint32_t size, uint32_t offset, uint32_t stride,
                    uint32_t type, uint32_t prims, uint32_t n,
                    int64_t base, unsigned char *ib, uint32_t at, uint32_t width)
{
    struct nf_span span;
    int64_t first = INT64_MAX, end = INT64_MIN;
    uint32_t ib_size = (at + n) * width;
    uint32_t i;
    int valid;
    for (i = 0; i < n; ++i) {
        int64_t pos = offset + (base + (width ? original[i] : i)) * stride;
        if (pos < first) first = pos;
        if (pos + stride > end) end = pos + stride;
        if (width)
            put(ib + (at + i) * width, width, original[i]);
    }
    valid = first >= (int64_t)offset && end <= size && end - first <= 65536;
    assert(nf_span_build(&span, scratch, size, offset, stride, type, prims,
                         base, ib, ib_size, at, width) == valid);
    if (!valid) {
        assert(!span.bytes && !span.indices && !span.count);
        ++rejected[width / 2];
        return;
    }
    ++accepted[width / 2];
    assert(span.start == first && span.bytes == end - first);
    assert(span.vertices == span.bytes / stride && span.count == n);
    assert((span.indices != NULL) == (width != 0));
    assert(!((uintptr_t)span.indices & 3u));
    for (i = 0; i < n; ++i) {
        uint32_t local = width ? get(span.indices, i, width) : i;
        int64_t pos = offset + (base + (width ? original[i] : i)) * stride;
        assert(local < span.vertices);
        assert(pos == (int64_t)span.start + (int64_t)stride * local);
        if (width)
            assert(get(ib, at + i, width) == original[i]);
    }
    if (width) {
        assert(!nf_span_build(&span, scratch, size, offset, stride, type, prims,
                              base, ib, ib_size - 1, at, width));
    }
}

static void randomized(void)
{
    static const unsigned mult[5] = {1, 2, 1, 3, 1};
    static const unsigned more[5] = {0, 0, 1, 0, 2};
    unsigned width, trial, i;
    for (width = 0; width <= 4; width += 2) {
        for (trial = 0; trial < 40000; ++trial) {
            uint32_t type = 1u + rnd() % 5;
            uint32_t prims = 1u + rnd() % 100;
            uint32_t n = prims * mult[type - 1] + more[type - 1];
            uint32_t stride = 4u * (1u + rnd() % 64);
            uint32_t off = 4u * (rnd() % 128);
            uint32_t at = width ? rnd() % 17 : 0;
            unsigned char *ib = width ? (unsigned char *)raw + rnd() % 4 : NULL;
            uint32_t bias = width ? rnd() % 48000 : 0;
            uint32_t spread = trial % 7 ? 128u : 16000u;
            uint32_t size = trial % 9 ? 786432u : rnd() % 4096;
            int64_t base;
            if (trial % 5 == 0) bias = 0;
            if (width == 4 && trial % 6 == 0) bias = 0x7ffff000u;
            base = (int64_t)(rnd() % (trial % 3 ? 256u : 14000u)) - bias;
            if (width && trial % 4 == 0) base -= 512;
            if (base < INT32_MIN) base = INT32_MIN;
            if (width) {
                for (i = 0; i < n; ++i)
                    original[i] = bias + rnd() % spread;
                original[n / 2] = bias;
            }
            compare(size, off, stride, type, prims, n, base, ib, at, width);
        }
        assert(accepted[width / 2] > 10000 && rejected[width / 2] > 1000);
    }
}

static void boundaries(void)
{
    struct nf_span s;
    uint32_t i, width;
    unsigned char *ib = (unsigned char *)raw;
    assert(!nf_span_build(NULL, scratch, 8, 0, 4, 1, 1, 0, NULL, 0, 0, 0));
    assert(nf_span_build(&s, NULL, 8, 0, 4, 1, 1, 1, NULL, 0, 0, 0));
    assert(s.start == 4 && s.bytes == 4 && !s.indices);
    compare(65536, 0, 4, 1, NF_MAX_INDICES, NF_MAX_INDICES, 0, NULL, 0, 0);
    compare(65535, 0, 4, 1, NF_MAX_INDICES, NF_MAX_INDICES, 0, NULL, 0, 0);
    compare(786432, 0, 256, 1, 257, 257, 0, NULL, 0, 0);
    compare(UINT32_MAX, UINT32_MAX-7, 4, 1, 1, 1, 0, NULL, 0, 0);
    compare(UINT32_MAX, UINT32_MAX-7, 4, 1, 2, 2, 0, NULL, 0, 0);
    for (width = 2; width <= 4; width += 2) {
        uint32_t bias = width == 2 ? 49152u : 0x80000000u;
        for (i = 0; i < NF_MAX_INDICES; ++i)
            original[i] = bias + NF_MAX_INDICES - 1u - i;
        compare(65536, 0, 4, 5, NF_MAX_INDICES - 2, NF_MAX_INDICES,
                -(int64_t)bias, ib + 1, 3, width);
        original[0] = 0;
        original[1] = 2;
        original[2] = 1;
        compare(12, 0, 4, 4, 1, 3, 0, ib, 0, width);
        assert(nf_span_build(&s, NULL, 12, 0, 4, 4, 1, 0, ib, 3*width, 0, width));
        assert(s.indices == ib);
        compare(12, 0, 4, 4, 1, 3, 0, ib + 1, 0, width);
        assert(!nf_span_build(&s, NULL, 12, 0, 4, 4, 1, 0, ib+1, 3*width, 0, width));
    }
    original[0] = UINT32_MAX;
    compare(UINT32_MAX, 0, 4, 1, 1, 1, INT32_MIN, ib, 0, 4);
    original[0] = 2;
    compare(16, 8, 4, 1, 1, 1, -3, ib, 0, 4);
    assert(!nf_span_build(&s, NULL, 16, 0, 4, 1, 1, 0, ib, 4, 0, 4));
#define BAD(...) assert(!nf_span_build(&s, scratch, __VA_ARGS__))
    BAD(786432, 0, 4, 0, 1, 0, NULL, 0, 0, 0);
    BAD(786432, 0, 4, 6, 1, 0, NULL, 0, 0, 0);
    BAD(786432, 0, 4, 4, 0, 0, NULL, 0, 0, 0);
    BAD(786432, 0, 4, 4, UINT32_MAX, 0, NULL, 0, 0, 0);
    BAD(786432, 0, 4, 3, NF_MAX_INDICES, 0, NULL, 0, 0, 0);
    BAD(786432, 0, 0, 1, 1, 0, NULL, 0, 0, 0);
    BAD(786432, 0, 260, 1, 1, 0, NULL, 0, 0, 0);
    BAD(786432, 2, 4, 1, 1, 0, NULL, 0, 0, 0);
    BAD(786432, 0, 7, 1, 1, 0, NULL, 0, 0, 0);
    BAD(786432, 0, 4, 1, 1, INT64_MIN, NULL, 0, 0, 0);
    BAD(786432, 0, 4, 1, 1, INT64_MAX, ib, 4, 0, 4);
    BAD(786432, 0, 4, 1, 1, INT64_MIN, ib, 4, 0, 4);
    BAD(786432, 0, 4, 1, 1, 0, NULL, 4, 0, 4);
    BAD(786432, 0, 4, 1, 1, 0, ib, 4, 0, 0);
    BAD(786432, 0, 4, 1, 1, 0, ib, 4, 0, 1);
    BAD(786432, 0, 4, 1, 1, 0, ib, 4, 0, UINT32_MAX);
    BAD(786432, 0, 4, 1, 1, 0, ib, UINT32_MAX, UINT32_MAX, 4);
    BAD(786432, 0, 4, 1, 1, 0, ib, UINT32_MAX, UINT32_MAX/2u, 2);
    BAD(786432, 0, 4, 1, 1, 0, (const void *)(UINTPTR_MAX - 1u), 4, 0, 4);
#undef BAD
}

int main(void)
{
    storage[0] = 0x1234abcdu;
    storage[NF_MAX_INDICES + 1] = 0xabcd1234u;
    randomized();
    boundaries();
    assert(storage[0] == 0x1234abcdu && storage[NF_MAX_INDICES + 1] == 0xabcd1234u);
    puts("PASS: 120000 randomized vertex spans, boundary/overflow cases, exact DP/16/32-bit indexed fetches, scratch canaries");
    return 0;
}
