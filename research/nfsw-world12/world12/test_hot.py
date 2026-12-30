"""Compare wrapper probes using real stock and patched table code, with synthetic handles."""
from pathlib import Path
import re
import subprocess
import tempfile


def table_code(path, buckets):
    source = path.read_text()
    define = re.search(r'^#define D3D9SHIM_HASH_BUCKETS (\d+)u$', source, re.M)
    assert define and int(define[1]) == buckets
    a = source.index('static unsigned int\nhash_of(')
    b = source.index('\n}', source.index('static void\ntable_remove(', a)) + 2
    code = source[a:b]
    comparison = 'if (it->o.hdr.native == native)'
    assert code.count(comparison) == 1
    code = code.replace(comparison, 'if ((++probes, it->o.hdr.native == native))')
    return (define[0] + '\n' +
            'static struct d3d9shim_impl *d3d9shim_hash[D3D9SHIM_HASH_BUCKETS];\n' +
            code + '\n')


types = r'''
#include <assert.h>
#include <stdint.h>
#include <stddef.h>
#include <stdio.h>
struct d3d9shim_impl {
    struct { struct { uint64_t native; } hdr; } o;
    struct d3d9shim_impl *hash_next;
};
static uint64_t probes;
'''

driver = r'''
enum { CAP = 3 * 16384 };
static struct d3d9shim_impl slots[CAP];
static uint64_t handle(unsigned index, unsigned generation) {
    return ((uint64_t)generation << 32) | (index + 1u);
}
static void check_empty(void) {
    for (unsigned i = 0; i < D3D9SHIM_HASH_BUCKETS; ++i)
        assert(!d3d9shim_hash[i]);
    assert(!d3d9shim_obj_lookup(0));
}
int main(void) {
    check_empty();
    /* A dense index space with mixed generations, one lookup per object.
     * Count only full-handle comparisons, independent of host timing. */
    for (unsigned i = 0; i < CAP; ++i) {
        slots[i].o.hdr.native = handle(i, 1 + (i % 7 == 0 ? i % 23 : 0));
        table_insert(&slots[i]);
        unsigned n = i + 1;
        if (n == 3000 || n == 6000 || n == 12000 || n == CAP) {
            probes = 0;
            for (unsigned k = 0; k < n; ++k)
                assert(d3d9shim_obj_lookup(slots[k].o.hdr.native) == &slots[k]);
            printf("%u %llu\n", n, (unsigned long long)probes);
        }
    }
    /* Three objects per new bucket. Remove the middle first, reuse the
     * same low index with a new generation, check deleted keys stay gone.
     * Removing the remaining old entries exercises tail and middle removal. */
    for (unsigned i = 16384; i < 32768; ++i) {
        uint64_t old = slots[i].o.hdr.native;
        assert(!d3d9shim_obj_lookup(handle(i, UINT32_MAX)));
        table_remove(&slots[i]);
        assert(!slots[i].hash_next && !d3d9shim_obj_lookup(old));
        slots[i].o.hdr.native = handle(i, UINT32_MAX);
        table_insert(&slots[i]);
        assert(!d3d9shim_obj_lookup(old));
        assert(d3d9shim_obj_lookup(slots[i].o.hdr.native) == &slots[i]);
    }
    for (unsigned i = 0; i < CAP; ++i) {
        assert(d3d9shim_obj_lookup(slots[i].o.hdr.native) == &slots[i]);
        table_remove(&slots[i]);
        assert(!d3d9shim_obj_lookup(slots[i].o.hdr.native));
        assert(!slots[i].hash_next);
    }
    check_empty();
    return 0;
}
'''


def run(path, buckets):
    code = types + table_code(path, buckets) + driver
    with tempfile.TemporaryDirectory() as td:
        exe = Path(td) / 'hash_check'
        subprocess.run(['gcc', '-std=c11', '-O2', '-Wall', '-Wextra', '-Werror',
                        '-x', 'c', '-', '-o', exe], input=code, text=True, check=True)
        rows = subprocess.check_output([exe], text=True).splitlines()
    return dict(tuple(map(int, row.split())) for row in rows)


stock = run(Path('control/d3d9shim_object.c'), 257)
new = run(Path('src/dxmt/src/d3d9shim/d3d9shim_object.c'), 16384)
assert new == {3000: 3000, 6000: 6000, 12000: 12000, 49152: 98304}
assert stock.keys() == new.keys()
for n in sorted(new):
    assert stock[n] > new[n]
    print(f'PASS: {n} synthetic handles, comparisons per successful lookup '
          f'{stock[n] / n:.3f} -> {new[n] / n:.3f}')
print('PASS: collision chains, stale generation rejection, slot reuse, complete removal')
