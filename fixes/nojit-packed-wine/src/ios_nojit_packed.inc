/*
 * Madeira no-JIT mode, Wine side: run Windows modules from signed copies packed into the app
 * instead of from copies in the JIT pool.
 *
 * Copyright 2026 camhawk (Madeira). LGPL-2.1-or-later, like virtual_ios.c, which includes this
 * file once, after ios_jit_copy_module_for_child.
 *
 * fix nojit-packed-wine. Off unless env.MADEIRA_NOJIT_PACKED = 1 and MADEIRA_NOJIT_DIR is set
 * (the no-JIT side build's app sets both). Off = no change at all: every entry point returns
 * "not packed" before reading anything.
 *
 * HOW IT FITS. With JIT, mprotect_exec copies a whole PE image into the JIT pool, applies its
 * DIR64 relocations against the copy's address, rewrites x18, and registers the copy with
 * ios_jit_add_mapping; from then on the copy IS the module (code, .data, pointers) and the view
 * is a shadow that exec faults translate away from. Here the copy is not made at run time: the
 * build packed every module into an iOS dylib that holds the PE image at its exact RVAs, code
 * signed and already x18-rewritten (TEB from TSD slot 6, see ios_nojit_packed.h), code
 * relocations already turned into PC-relative adr (tools/pe2dylib.py). At run time we only
 *   1. pick a free signed copy of that exact file (Wine runs several Windows processes in one
 *      iOS process and each needs its own copy, so the app ships N copies of the common ones),
 *   2. copy the view's non-code sections into the copy's writable segments,
 *   3. apply the same DIR64 relocations the pool path applies, to the writable segments,
 *   4. register it exactly like a pool copy (mapping, code ranges, reloc info, ARM64EC ranges).
 * Nothing is ever written to code, and no JIT pool is needed.
 *
 * Manifest: $MADEIRA_NOJIT_DIR/manifest.txt, one line per packed file:
 *   <arch a64|ec> <TimeDateStamp> <SizeOfImage> <CheckSum> <AddressOfEntryPoint> <copies> <stem>
 * (numbers in hex). Copy 0 is <dir>/<arch>/<stem>.dylib, copy k is <stem>.c<k>.dylib. A
 * candidate is used only if its PE headers equal the view's (ImageBase excepted).
 */

#ifdef WINE_IOS
#include <dlfcn.h>

#define PK_MAX_ENTS   2048
#define PK_MAX_COPIES 2048

struct pk_ent
{
    char arch;              /* 'a' = aarch64, 'e' = arm64ec */
    uint32_t ts, size, cksum, entry;
    int copies;
    char stem[80];
};

struct pk_copy
{
    int ent, k;
    void *handle;
    char *base;             /* the PE image inside the signed dylib */
    void *view;             /* the Wine view it serves, NULL = free */
    void *peb;              /* the pseudo-process that took it */
    void *wview;            /* rev 4: the Wine view (struct file_view) that IS this copy, NULL = none */
    uint32_t size;          /* rev 4: SizeOfImage */
};

static struct pk_ent *pk_ents;
static int pk_ent_count = -1;          /* -1 = manifest not read yet */
static struct pk_copy pk_copies[PK_MAX_COPIES];
static int pk_copy_count;
static pthread_mutex_t pk_lock = PTHREAD_MUTEX_INITIALIZER;

int ios_nojit_packed_on( void )
{
    static int on = -1;
    if (on < 0)
    {
        const char *e = getenv( "MADEIRA_NOJIT_PACKED" ), *d = getenv( "MADEIRA_NOJIT_DIR" );
        on = (e && e[0] == '1' && !e[1] && d && *d) ? 1 : 0;
        if (on)
            dprintf( 2, "[nojit-packed] on: Windows modules run from the signed copies in %s, no JIT pool "
                        "(env.MADEIRA_NOJIT_PACKED = 0 turns it off)\n", d );
    }
    return on;
}

static void pk_read_manifest( void )
{
    char path[1024], line[256];
    FILE *f;
    int cap = 0;

    pk_ent_count = 0;
    snprintf( path, sizeof(path), "%s/manifest.txt", getenv( "MADEIRA_NOJIT_DIR" ) );
    if (!(f = fopen( path, "r" )))
    {
        dprintf( 2, "[nojit-packed] no manifest at %s (errno %d): nothing can be packed\n", path, errno );
        return;
    }
    while (fgets( line, sizeof(line), f ))
    {
        struct pk_ent e;
        char arch[8];
        unsigned int ts, size, ck, ep;
        int copies;

        if (line[0] == '#') continue;
        if (sscanf( line, "%7s %x %x %x %x %d %79s", arch, &ts, &size, &ck, &ep, &copies, e.stem ) != 7) continue;
        if (copies < 1 || (strcmp( arch, "a64" ) && strcmp( arch, "ec" ))) continue;
        if (pk_ent_count == cap)
        {
            struct pk_ent *n;
            cap = cap ? cap * 2 : 256;
            if (cap > PK_MAX_ENTS || !(n = realloc( pk_ents, cap * sizeof(*n) ))) break;
            pk_ents = n;
        }
        e.arch = arch[0] == 'a' ? 'a' : 'e';
        e.ts = ts; e.size = size; e.cksum = ck; e.entry = ep; e.copies = copies;
        pk_ents[pk_ent_count++] = e;
    }
    fclose( f );
    dprintf( 2, "[nojit-packed] manifest %s: %d packed files\n", path, pk_ent_count );
}

/* PE headers of the view vs the signed copy: equal from the NT signature to the end of the
 * section table, except OptionalHeader.ImageBase (Wine may rewrite it for a moved view). */
static int pk_same_headers( const unsigned char *view, const unsigned char *copy, size_t image_size )
{
    uint32_t lf = *(const uint32_t *)(view + 0x3c), end;
    uint16_t nsec, optsz;

    if (lf != *(const uint32_t *)(copy + 0x3c) || (size_t)lf + 0x108 > image_size) return 0;
    nsec = *(const uint16_t *)(view + lf + 6);
    optsz = *(const uint16_t *)(view + lf + 0x14);
    end = lf + 0x18 + optsz + nsec * 40;
    if (end > image_size || end > 0x4000) return 0;
    if (memcmp( view + lf, copy + lf, 0x18 + 0x18 )) return 0;                          /* up to ImageBase */
    return !memcmp( view + lf + 0x18 + 0x20, copy + lf + 0x18 + 0x20, end - (lf + 0x18 + 0x20) );
}

static int pk_open( struct pk_copy *c )
{
    const struct pk_ent *e = &pk_ents[c->ent];
    char path[1024];

    if (c->k) snprintf( path, sizeof(path), "%s/%s/%s.c%d.dylib", getenv( "MADEIRA_NOJIT_DIR" ),
                        e->arch == 'a' ? "a64" : "ec", e->stem, c->k );
    else snprintf( path, sizeof(path), "%s/%s/%s.dylib", getenv( "MADEIRA_NOJIT_DIR" ),
                   e->arch == 'a' ? "a64" : "ec", e->stem );
    c->handle = dlopen( path, RTLD_NOW | RTLD_LOCAL );
    if (!c->handle)
    {
        const char *err = dlerror();
        dprintf( 2, "[nojit-packed] dlopen %s failed: %s\n", path, err ? err : "?" );
        return 0;
    }
    c->base = dlsym( c->handle, "madeira_pe_image" );
    /* rev 2: dyld slides by 16K pages, so 64K alignment held for only some copies (NoJIT 4: explorer.exe and
     * ntdll.dll copy 0 refused). The PE image only needs page alignment: RVAs stay relative. */
    if (!c->base || ((uintptr_t)c->base & 0x3fff))
    {
        dprintf( 2, "[nojit-packed] %s: madeira_pe_image not 16K-aligned (%p)\n", path, c->base );
        c->base = NULL;
        return 0;
    }
    return 1;
}

/* Pick a free signed copy of the file mapped at `view`. `reuse` = a copy this view had before
 * (mprotect_exec's in-place reload of an unloaded image): taken again if it is ours. Called with
 * pk_lock held. */
static struct pk_copy *pk_take( const unsigned char *view, size_t image_size, char arch, void *peb, void *reuse )
{
    uint32_t lf = *(const uint32_t *)(view + 0x3c);
    uint32_t ts = *(const uint32_t *)(view + lf + 8);
    uint32_t size = *(const uint32_t *)(view + lf + 0x18 + 0x38);
    uint32_t ck = *(const uint32_t *)(view + lf + 0x18 + 0x40);
    uint32_t ep = *(const uint32_t *)(view + lf + 0x18 + 0x10);
    int i, k, n;

    if (pk_ent_count < 0) pk_read_manifest();
    if (reuse)
        for (n = 0; n < pk_copy_count; n++)
            if (pk_copies[n].base == reuse && pk_copies[n].view == view) return &pk_copies[n];

    for (i = 0; i < pk_ent_count; i++)
    {
        const struct pk_ent *e = &pk_ents[i];
        if (e->arch != arch || e->ts != ts || e->size != size || e->cksum != ck || e->entry != ep) continue;
        for (k = 0; k < e->copies; k++)
        {
            struct pk_copy *c = NULL;
            for (n = 0; n < pk_copy_count; n++)
                if (pk_copies[n].ent == i && pk_copies[n].k == k) { c = &pk_copies[n]; break; }
            if (c && (c->view || !c->base)) continue;          /* busy, or it failed to open */
            if (!c)
            {
                if (pk_copy_count >= PK_MAX_COPIES) return NULL;
                c = &pk_copies[pk_copy_count++];
                memset( c, 0, sizeof(*c) );
                c->ent = i;
                c->k = k;
                if (!pk_open( c )) continue;
            }
            if (!pk_same_headers( view, (const unsigned char *)c->base, image_size )) break;   /* other file, same numbers */
            c->view = (void *)view;
            c->peb = peb;
            return c;
        }
    }
    return NULL;
}

/* Apply the DIR64 relocations of the image at dst (its .reloc already filled) for `delta`, to the
 * writable parts only: code was adr'd at build time, headers are never relocated. sh = section
 * table. Returns the number of fixups applied; *code_skipped counts the ones left as built. */
static int pk_relocate( char *dst, const char *sh, int nsec, size_t image_size, unsigned int reloc_rva,
                        unsigned int reloc_sz, uint64_t pe_image_base, intptr_t delta, int *code_skipped )
{
    int s, fixups = 0;

    if (reloc_rva && reloc_sz && (size_t)reloc_rva < image_size && reloc_sz <= image_size - reloc_rva && delta)
    {
        const char *r = dst + reloc_rva, *r_end = r + reloc_sz;
        while (r_end - r >= 8)
        {
            uint32_t block_rva = *(const uint32_t *)r, block_size = *(const uint32_t *)(r + 4);
            const uint16_t *ent = (const uint16_t *)(r + 8);
            int j, num;
            if (block_size < 8 || block_size > (size_t)(r_end - r)) break;
            num = (block_size - 8) / 2;
            for (j = 0; j < num; j++)
            {
                uint32_t at = block_rva + (ent[j] & 0xfff);
                uint64_t *fix;
                int in_code = 0;
                if ((ent[j] >> 12) != 10 || (size_t)at + 8 > image_size) continue;   /* DIR64 only, like the pool copy */
                for (s = 0; s < nsec; s++)
                {
                    const char *h = sh + s * 40;
                    uint32_t rva = *(const uint32_t *)(h + 12), vs = *(const uint32_t *)(h + 8);
                    if (at >= rva && at < rva + vs && (*(const uint32_t *)(h + 36) & 0x20000000) &&
                        memcmp( h, ".hexpthk", 8 )) { in_code = 1; break; }
                }
                if (in_code || at < 0x1000) { (*code_skipped)++; continue; }   /* adr'd at build time / headers */
                fix = (uint64_t *)(dst + at);
                if (*fix >= pe_image_base && *fix < pe_image_base + image_size)
                {
                    *fix += delta;
                    fixups++;
                }
            }
            r += block_size;
        }
    }
    return fixups;
}

/* Copy the view's non-code sections into the signed copy and relocate them like the pool copy.
 * Returns the number of DIR64 fixups applied; *delta / *pe_image_base / reloc dir out. */
static int pk_fill( char *dst, const char *view, size_t image_size, uint64_t *pe_image_base, intptr_t *delta,
                    unsigned int *reloc_rva_out, unsigned int *reloc_size_out, int *code_skipped )
{
    uint32_t lf = *(const uint32_t *)(view + 0x3c);
    uint16_t nsec = *(const uint16_t *)(view + lf + 6), optsz = *(const uint16_t *)(view + lf + 0x14);
    const char *sh = view + lf + 0x18 + optsz;
    unsigned int reloc_rva = *(const uint32_t *)(view + lf + 0xB0), reloc_sz = *(const uint32_t *)(view + lf + 0xB4);
    int s, fixups;

    *pe_image_base = *(const uint64_t *)(view + lf + 0x30);
    *delta = (intptr_t)dst - (intptr_t)*pe_image_base;
    *code_skipped = 0;

    for (s = 0; s < nsec; s++)
    {
        const char *h = sh + s * 40;
        uint32_t rva = *(const uint32_t *)(h + 12), chars = *(const uint32_t *)(h + 36);
        uint32_t end = s + 1 < nsec ? *(const uint32_t *)(sh + (s + 1) * 40 + 12) : (uint32_t)image_size;
        if ((chars & 0x20000000) && memcmp( h, ".hexpthk", 8 )) continue;   /* signed code: already right */
        if (end > image_size) end = image_size;
        if (end > rva) memcpy( dst + rva, view + rva, end - rva );
    }

    fixups = pk_relocate( dst, sh, nsec, image_size, reloc_rva, reloc_sz, *pe_image_base, *delta, code_skipped );
    *reloc_rva_out = reloc_rva;
    *reloc_size_out = reloc_sz;
    return fixups;
}

static void pk_register_code( void *pe_base, const char *view, size_t image_size )
{
    uint32_t lf = *(const uint32_t *)(view + 0x3c);
    uint16_t nsec = *(const uint16_t *)(view + lf + 6), optsz = *(const uint16_t *)(view + lf + 0x14);
    const char *sh = view + lf + 0x18 + optsz;
    int s;
    /* rev 2 (NoJIT 4: explorer.exe's protect of .text RW let the IAT sync memmove the 0x1aa0 bytes
     * between .text's end and the next section into the signed copy, which is read-only there):
     * a code range is registered up to the next section, i.e. the whole read-only segment
     * pe2dylib made, so every "skip the code" test in the sync paths skips all of it. */
    for (s = 0; s < nsec; s++)
    {
        const char *h = sh + s * 40;
        uint32_t rva = *(const uint32_t *)(h + 12), vs = *(const uint32_t *)(h + 8);
        uint32_t end = s + 1 < nsec ? *(const uint32_t *)(h + 40 + 12) : (uint32_t)image_size;
        if (!(*(const uint32_t *)(h + 36) & 0x20000000)) continue;
        if (memcmp( h, ".hexpthk", 8 ) && end > rva + vs && end <= image_size) vs = end - rva;
        ios_jit_set_text_section( pe_base, rva, vs );
    }
}

/* 'a' aarch64, 'e' ARM64EC hybrid, 0 = not packable (x64, i386, ...). */
static char pk_arch( const char *view, size_t image_size )
{
    uint32_t lf = *(const uint32_t *)(view + 0x3c);
    uint16_t machine, nsec, optsz;
    const char *sh;
    int s;
    if ((size_t)lf + 0x108 > image_size) return 0;
    machine = *(const uint16_t *)(view + lf + 4);
    if (machine == 0xAA64) return 'a';
    if (machine != 0x8664) return 0;
    nsec = *(const uint16_t *)(view + lf + 6);
    optsz = *(const uint16_t *)(view + lf + 0x14);
    sh = view + lf + 0x18 + optsz;
    for (s = 0; s < nsec; s++)
        if (!memcmp( sh + s * 40, ".hexpthk", 8 ) || !memcmp( sh + s * 40, ".a64xrm", 7 )) return 'e';
    return 0;
}

static void pk_log_miss( const char *what, const void *view, size_t image_size )
{
    static int n;
    if (n++ < 64)
        dprintf( 2, "[nojit-packed] %s %s %p+0x%lx: no signed copy (%s) -- it cannot run without JIT\n", what,
                 ios_pe_module_name( view, image_size ), view, (unsigned long)image_size,
                 !pk_arch( view, image_size ) ? "x64/x86 code: needs the interpreter" :
                 "not packed, or all its copies are in use" );
}

/* mprotect_exec's image path. 0 = done (the image runs from a signed copy), 1 = not packed. */
static int ios_nojit_packed_exec( void *base, size_t size, int unix_prot, void *image_base, size_t image_size,
                                  void *reload )
{
    struct pk_copy *c;
    char arch;
    uint64_t pe_image_base;
    intptr_t delta;
    unsigned int reloc_rva, reloc_sz;
    int fixups, code_skipped;
    void *peb = ios_jit_current_peb();

    if (!ios_nojit_packed_on() || !ios_image_view_readable( image_base, image_size )) return 1;
    if (!(arch = pk_arch( image_base, image_size ))) { pk_log_miss( "image", image_base, image_size ); return 1; }

    pthread_mutex_lock( &pk_lock );
    c = pk_take( image_base, image_size, arch, peb, reload );
    pthread_mutex_unlock( &pk_lock );
    if (!c) { pk_log_miss( "image", image_base, image_size ); return 1; }

    fixups = pk_fill( c->base, image_base, image_size, &pe_image_base, &delta, &reloc_rva, &reloc_sz, &code_skipped );
    ios_jit_add_mapping( image_base, c->base, image_size );
    pk_register_code( image_base, image_base, image_size );
    ios_jit_set_reloc_info( image_base, pe_image_base, delta, reloc_rva, reloc_sz );
    ios_jit_mark_ec_ranges_for_copy( c->base, c->base, image_size );

    dprintf( 2, "[nojit-packed] %s %p+0x%lx -> signed copy %s%s%d at %p (peb %p): %d DIR64 fixups, %d in code/headers "
                "left as built\n", ios_pe_module_name( image_base, image_size ), image_base, (unsigned long)image_size,
             pk_ents[c->ent].stem, c->k ? ".c" : " #", c->k, c->base, peb, fixups, code_skipped );

    /* the view itself never runs: same end state as the pool path */
    if (unix_prot & PROT_WRITE)
    {
        if (vm_protect( mach_task_self(), (vm_address_t)base, size, FALSE, VM_PROT_READ | VM_PROT_WRITE ) != KERN_SUCCESS)
            mprotect( base, size, PROT_READ | PROT_WRITE );
    }
    else mprotect( base, size, PROT_READ );
    return 0;
}

/* ios_jit_copy_module_for_child's packed form: the child's own signed copy of ntdll (or any
 * module mapped once and shared). 0 = done, -1 = failed (logged). */
static int ios_nojit_packed_child_copy( void *module_addr, void *child_peb )
{
    struct ios_jit_mapping *m = NULL;
    struct pk_copy *c;
    uint64_t pe_image_base;
    intptr_t delta;
    unsigned int reloc_rva, reloc_sz;
    int i, fixups, code_skipped, swept = 0, slot = -1;
    char arch;

    for (i = 0; i < ios_jit_mapping_count; i++)
    {
        uintptr_t b = (uintptr_t)ios_jit_mappings[i].pe_base;
        if ((uintptr_t)module_addr >= b && (uintptr_t)module_addr < b + ios_jit_mappings[i].size)
        {
            if (ios_jit_mappings[i].owner_peb == child_peb) return 0;
            if (!ios_jit_mappings[i].owner_peb) m = &ios_jit_mappings[i];
        }
    }
    if (!m || !ios_image_view_readable( m->pe_base, m->size ))
    {
        dprintf( 2, "[nojit-packed] child copy for %p: no parent mapping\n", module_addr );
        return -1;
    }
    if (!(arch = pk_arch( m->pe_base, m->size ))) { pk_log_miss( "child", m->pe_base, m->size ); return -1; }
    pthread_mutex_lock( &pk_lock );
    c = pk_take( m->pe_base, m->size, arch, child_peb, NULL );
    pthread_mutex_unlock( &pk_lock );
    if (!c) { pk_log_miss( "child", m->pe_base, m->size ); return -1; }

    fixups = pk_fill( c->base, m->pe_base, m->size, &pe_image_base, &delta, &reloc_rva, &reloc_sz, &code_skipped );
    /* pointers the unix side stored into the parent's copy (pool-pointer sweep of the pool path),
     * writable segments only */
    {
        uint32_t lf = *(const uint32_t *)((char *)m->pe_base + 0x3c);
        uint16_t nsec = *(const uint16_t *)((char *)m->pe_base + lf + 6), optsz = *(const uint16_t *)((char *)m->pe_base + lf + 0x14);
        const char *sh = (char *)m->pe_base + lf + 0x18 + optsz;
        uintptr_t pj = (uintptr_t)m->jit_base;
        int s;
        for (s = 0; s < nsec; s++)
        {
            const char *h = sh + s * 40;
            uint32_t rva = *(const uint32_t *)(h + 12), vs = *(const uint32_t *)(h + 8);
            uint64_t *p, *e;
            if ((*(const uint32_t *)(h + 36) & 0x20000000) && memcmp( h, ".hexpthk", 8 )) continue;
            if ((size_t)rva + vs > m->size) vs = m->size - rva;
            for (p = (uint64_t *)(c->base + rva), e = (uint64_t *)(c->base + rva + (vs & ~7u)); p < e; p++)
                if (*p >= pj && *p < pj + m->size) { *p = (uintptr_t)c->base + (*p - pj); swept++; }
        }
    }
    ios_jit_mark_ec_ranges_for_copy( c->base, c->base, m->size );

    for (i = 0; i < ios_jit_mapping_count; i++)
        if (!ios_jit_mappings[i].pe_base) { slot = i; break; }
    if (slot < 0)
    {
        if (ios_jit_mapping_count >= IOS_JIT_MAX_MAPPINGS)
        {
            dprintf( 2, "[nojit-packed] child copy: mapping table full\n" );
            pthread_mutex_lock( &pk_lock );
            c->view = NULL; c->peb = NULL;
            pthread_mutex_unlock( &pk_lock );
            return -1;
        }
        slot = ios_jit_mapping_count;
    }
    ios_jit_mappings[slot].machine_cached = 0;
    ios_jit_mappings[slot].machine_valid = 0;
    ios_jit_mappings[slot].hybrid_cached = 0;
    ios_jit_mappings[slot].hybrid_valid = 0;
    ios_jit_mappings[slot].is_fex = ios_image_is_fex( m->pe_base, m->size );
    ios_jit_mappings[slot].jit_base = c->base;
    ios_jit_mappings[slot].unmapped = 0;
    ios_jit_mappings[slot].size = m->size;
    ios_jit_mappings[slot].text_offset = m->text_offset;
    ios_jit_mappings[slot].text_size = m->text_size;
    ios_jit_mappings[slot].code_range_count = m->code_range_count;
    memcpy( ios_jit_mappings[slot].code_ranges, m->code_ranges, sizeof m->code_ranges );
    ios_jit_mappings[slot].pe_image_base = pe_image_base;
    ios_jit_mappings[slot].reloc_delta = delta;
    ios_jit_mappings[slot].reloc_rva = reloc_rva;
    ios_jit_mappings[slot].reloc_size = reloc_sz;
    ios_jit_mappings[slot].owner_peb = child_peb;
    ios_jit_mappings[slot].map_peb = child_peb;
    __sync_synchronize();
    ios_jit_mappings[slot].pe_base = m->pe_base;
    if (slot == ios_jit_mapping_count) ios_jit_mapping_count++;

    dprintf( 2, "[nojit-packed] child %s %p -> signed copy %s%s%d at %p owner_peb=%p: %d fixups, %d parent-copy "
                "pointers rebased\n", ios_pe_module_name( m->pe_base, m->size ), m->pe_base, pk_ents[c->ent].stem,
             c->k ? ".c" : " #", c->k, c->base, child_peb, fixups, swept );
    return 0;
}

/* A pseudo-process died (ios_jit_reclaim_process): its signed copies become free, and the
 * mapping entries that point at them are tombstoned so no translation reaches a copy another
 * process takes next. */
static void ios_nojit_packed_release_peb( void *peb )
{
    int n, i, freed = 0;

    if (!ios_nojit_packed_on() || !peb) return;
    pthread_mutex_lock( &pk_lock );
    for (n = 0; n < pk_copy_count; n++)
    {
        struct pk_copy *c = &pk_copies[n];
        if (!c->view || c->peb != peb) continue;
        for (i = 0; i < ios_jit_mapping_count; i++)
            if (ios_jit_mappings[i].pe_base && ios_jit_mappings[i].jit_base == c->base)
            {
                ios_jit_mappings[i].size = 0;
                __sync_synchronize();
                ios_jit_mappings[i].pe_base = NULL;
            }
        c->view = NULL;
        c->wview = NULL;    /* rev 4: a view still on it is stale now; the next taker removes it */
        c->peb = NULL;
        freed++;
    }
    pthread_mutex_unlock( &pk_lock );
    if (freed) dprintf( 2, "[nojit-packed] process peb=%p ended: %d signed copies free again\n", peb, freed );
}
/* ------------------------------------------------------------------------------------------------
 * rev 4: THE WINE VIEW OF A PACKED IMAGE IS ITS SIGNED COPY.
 *
 * NoJIT 6 (Madeira-2026-12-10-152149.ips): the loader called win32u's DllMain at the VIEW address,
 * and with JIT off iOS kills the process on a jump to a page without exec ("CODESIGNING, Invalid
 * Page"): no signal, so the exec-fault redirect the pool design relies on cannot exist here. So
 * there is no separate view any more. virtual_map_image asks ios_nojit_packed_map first: when the
 * file has a free signed copy, the copy's headers and writable sections are filled from the file,
 * relocated to the copy's own address, and the Wine view is created over the copy itself (as
 * virtual_create_builtin_view does for a dlopen'ed module). DllBase, exports, entry points, IATs,
 * unwind tables: every address Windows code ever sees is then a signed-copy address.
 * Code pages are never mprotect'ed (ios_nojit_packed_protect), nothing is registered in the JIT
 * mapping table (no translation, no sync), and the dylib is never unmapped (delete_view asks
 * ios_nojit_packed_view_gone). aarch64 images only for now; ARM64EC keeps the rev 2 path.
 * ---------------------------------------------------------------------------------------------- */

/* The copy whose image contains [a, a+len), with a live view. Lock-free: a reader can see a copy
 * being taken or released, which is harmless for protect (worst case one mprotect of a data page). */
static struct pk_copy *pk_view_copy( uintptr_t a, size_t len )
{
    int n, count = pk_copy_count;
    for (n = 0; n < count; n++)
    {
        struct pk_copy *c = &pk_copies[n];
        uintptr_t cb = (uintptr_t)c->base;
        if (!c->wview || !cb) continue;
        if (a + len > cb && a < cb + c->size) return c;
    }
    return NULL;
}

/* mprotect_exec's first step when the switch is on. 1 = not a packed view (go on as before),
 * otherwise the result. Code segments keep their signed r-x protection whatever is asked (a write
 * there would break the signature and an r-- code page kills the process at its next call); the
 * header and data segments get the protection asked, without exec. */
static int pk_protect_copy( const struct pk_copy *c, uintptr_t a, uintptr_t e, int unix_prot, int *data )
{
    const char *img = c->base, *sh;
    uintptr_t cur, cb = (uintptr_t)img;
    uint32_t lf;
    uint16_t nsec, optsz;
    int s, ret = 0;

    *data = 0;
    if (a < cb) a = cb;
    if (e > cb + c->size) e = cb + c->size;
    lf = *(const uint32_t *)(img + 0x3c);
    nsec = *(const uint16_t *)(img + lf + 6);
    optsz = *(const uint16_t *)(img + lf + 0x14);
    sh = img + lf + 0x18 + optsz;
    cur = a;
    for (s = 0; s < nsec && cur < e; s++)
    {
        const char *h = sh + s * 40;
        uint32_t rva = *(const uint32_t *)(h + 12);
        uint32_t end = s + 1 < nsec ? *(const uint32_t *)(h + 40 + 12) : c->size;
        uintptr_t cs = cb + rva, ce = cb + end;
        if (!(*(const uint32_t *)(h + 36) & 0x20000000) || !memcmp( h, ".hexpthk", 8 )) continue;
        if (ce <= cur) continue;
        if (cs > cur)
        {
            uintptr_t to = cs < e ? cs : e;
            if (mprotect( (void *)cur, to - cur, unix_prot & ~PROT_EXEC )) ret = -1;
            *data = 1;
        }
        if (ce > cur) cur = ce;
    }
    if (cur < e)
    {
        if (mprotect( (void *)cur, e - cur, unix_prot & ~PROT_EXEC )) ret = -1;
        *data = 1;
    }
    return ret;
}

static int ios_nojit_packed_protect( void *base, size_t size, int unix_prot )
{
    struct pk_copy *c = pk_view_copy( (uintptr_t)base, size );
    static int exec_asked_n;
    int ret, data;

    if (!c) return 1;
    ret = pk_protect_copy( c, (uintptr_t)base, (uintptr_t)base + size, unix_prot, &data );
    if ((unix_prot & PROT_EXEC) && data && exec_asked_n++ < 16)
        dprintf( 2, "[nojit-packed] protect %p+0x%lx with exec on a data part of %s: given without exec\n",
                 base, (unsigned long)size, pk_ents[c->ent].stem );
    return ret;
}

/* delete_view's question: 1 = this view lies on a signed copy (never unmap it); the copy is free
 * again when this was its live view. Called with virtual_mutex held. */
static int ios_nojit_packed_view_gone( void *view, void *base )
{
    int n, ours = 0;

    if (!ios_nojit_packed_on()) return 0;
    pthread_mutex_lock( &pk_lock );
    for (n = 0; n < pk_copy_count; n++)
    {
        struct pk_copy *c = &pk_copies[n];
        if (c->base != base) continue;
        ours = 1;
        if (c->wview == view)
        {
            dprintf( 2, "[nojit-packed] view %p unmapped: signed copy %s%s%d free again\n", base,
                     pk_ents[c->ent].stem, c->k ? ".c" : " #", c->k );
            c->wview = NULL;
            c->view = NULL;
            c->peb = NULL;
        }
        break;
    }
    pthread_mutex_unlock( &pk_lock );
    return ours;
}

/* Fill the signed copy from the PE file: headers, then every writable section (zeroed up to the
 * next section, then the raw data), relocations for the copy's address, ImageBase = the copy.
 * Code segments are not touched: they are the signed build of these same bytes. 0 = ok. */
static int pk_fill_from_file( struct pk_copy *c, int fd, int *fixups, int *code_skipped )
{
    char *dst = c->base;
    uint32_t lf, hdr_size, first_rva = c->size;
    uint16_t nsec, optsz;
    const char *sh;
    uint64_t pe_image_base;
    int s;

    /* a reused copy keeps the protection its last process left (.rdata read-only after the import
     * fixups, a header made read-only): writable again first, code untouched */
    pk_protect_copy( c, (uintptr_t)dst, (uintptr_t)dst + c->size, PROT_READ | PROT_WRITE, &s );
    lf = *(const uint32_t *)(dst + 0x3c);
    nsec = *(const uint16_t *)(dst + lf + 6);
    optsz = *(const uint16_t *)(dst + lf + 0x14);
    sh = dst + lf + 0x18 + optsz;
    for (s = 0; s < nsec; s++)
        if (*(const uint32_t *)(sh + s * 40 + 12) < first_rva) first_rva = *(const uint32_t *)(sh + s * 40 + 12);
    hdr_size = *(const uint32_t *)(dst + lf + 0x18 + 0x3c);
    if (hdr_size > first_rva) hdr_size = first_rva;
    if (pread( fd, dst, hdr_size, 0 ) != (ssize_t)hdr_size) return -1;
    /* the header was just re-read: the section table is the file's, same as the one checked */
    for (s = 0; s < nsec; s++)
    {
        const char *h = sh + s * 40;
        uint32_t rva = *(const uint32_t *)(h + 12), raw_size = *(const uint32_t *)(h + 16);
        uint32_t raw_ptr = *(const uint32_t *)(h + 20);
        uint32_t end = s + 1 < nsec ? *(const uint32_t *)(h + 40 + 12) : c->size;
        if ((*(const uint32_t *)(h + 36) & 0x20000000) && memcmp( h, ".hexpthk", 8 )) continue;
        if (end > c->size || end < rva) return -1;
        memset( dst + rva, 0, end - rva );
        if (raw_size > end - rva) raw_size = end - rva;
        if (raw_size && raw_ptr && pread( fd, dst + rva, raw_size, raw_ptr ) != (ssize_t)raw_size) return -1;
    }
    pe_image_base = *(const uint64_t *)(dst + lf + 0x30);
    *code_skipped = 0;
    *fixups = pk_relocate( dst, sh, nsec, c->size, *(const uint32_t *)(dst + lf + 0xB0),
                           *(const uint32_t *)(dst + lf + 0xB4), pe_image_base,
                           (intptr_t)dst - (intptr_t)pe_image_base, code_skipped );
    *(uint64_t *)(dst + lf + 0x30) = (uint64_t)(uintptr_t)dst;
    return 0;
}

/* rev 5: ARM64EC images (step B). Both are defined further down virtual_ios.c. */
static void update_arm64ec_ranges( struct file_view *view, IMAGE_NT_HEADERS *nt,
                                   const IMAGE_DATA_DIRECTORY *dir, UINT *entry_point );
static IMAGE_DATA_DIRECTORY *get_data_dir( IMAGE_NT_HEADERS *nt, SIZE_T total_size, ULONG dir );

/* virtual_map_image's first step when the switch is on, inside virtual_mutex. 0 = *view_ret is a
 * new view over a signed copy, filled and relocated; 1 = not packed here (the normal map runs). */
static int ios_nojit_packed_map( struct file_view **view_ret, struct pe_image_info *image_info, SIZE_T size,
                                 int fd, const UNICODE_STRING *nt_name )
{
    static unsigned char hdr[0x4000];   /* virtual_mutex held: one caller at a time */
    struct pk_copy *c;
    struct file_view *stale;
    uint32_t lf, image_size;
    int fixups, code_skipped, i;
    unsigned int status;
    ssize_t got;
    char want;
    void *peb = ios_jit_current_peb();

    /* rev 5: ARM64EC (machine AMD64 + .hexpthk/.a64xrm) as well as ARM64. Pure x64 images (pk_arch 0) keep
     * the normal map: the interpreter only reads their code. */
    if (image_info->machine == IMAGE_FILE_MACHINE_ARM64) want = 'a';
    else if (image_info->machine == IMAGE_FILE_MACHINE_AMD64) want = 'e';
    else return 1;
    memset( hdr, 0, sizeof(hdr) );
    if ((got = pread( fd, hdr, sizeof(hdr), 0 )) < 0x200 || hdr[0] != 'M' || hdr[1] != 'Z') return 1;
    lf = *(const uint32_t *)(hdr + 0x3c);
    if (lf + 0x108 > sizeof(hdr) || memcmp( hdr + lf, "PE\0\0", 4 )) return 1;
    if (pk_arch( (const char *)hdr, sizeof(hdr) ) != want) return 1;
    image_size = *(const uint32_t *)(hdr + lf + 0x18 + 0x38);
    if (!image_size || (image_size & 0x3fff) || size > image_size) return 1;

    pthread_mutex_lock( &pk_lock );
    c = pk_take( hdr, sizeof(hdr), want, peb, NULL );
    if (c)
    {
        c->view = c->base;          /* busy */
        c->size = image_size;
    }
    pthread_mutex_unlock( &pk_lock );
    if (!c)
    {
        static int miss;
        if (miss++ < 64)
            dprintf( 2, "[nojit-packed] map %s: no free signed copy (not packed, or all copies in use) -- "
                        "normal map, it cannot run without JIT\n", nt_name ? debugstr_us( nt_name ) : "?" );
        return 1;
    }

    /* A copy freed when its process ended can still carry that process's view. */
    while ((stale = find_view_range( c->base, image_size )))
    {
        dprintf( 2, "[nojit-packed] signed copy %p reused: old view %p+0x%lx removed\n", c->base, stale->base,
                 (unsigned long)stale->size );
        delete_view( stale );   /* ios_nojit_packed_view_gone keeps the dylib mapped */
    }

    if (pk_fill_from_file( c, fd, &fixups, &code_skipped ))
    {
        dprintf( 2, "[nojit-packed] map %s: reading the file into signed copy %p failed (errno %d)\n",
                 nt_name ? debugstr_us( nt_name ) : "?", c->base, errno );
        goto fail;
    }
    if ((status = create_view( view_ret, c->base, size, SEC_IMAGE | SEC_FILE | VPROT_COMMITTED | VPROT_READ |
                                                         VPROT_WRITECOPY | VPROT_EXEC )))
    {
        dprintf( 2, "[nojit-packed] map %s: create_view over signed copy %p failed 0x%x\n",
                 nt_name ? debugstr_us( nt_name ) : "?", c->base, status );
        goto fail;
    }
    {
        const char *img = c->base, *sh;
        uint16_t nsec = *(const uint16_t *)(img + lf + 6), optsz = *(const uint16_t *)(img + lf + 0x14);
        sh = img + lf + 0x18 + optsz;
        set_page_vprot( c->base, page_size, VPROT_COMMITTED | VPROT_READ );   /* header: read-only, as Wine maps it */
        for (i = 0; i < nsec; i++)
        {
            const char *h = sh + i * 40;
            uint32_t rva = *(const uint32_t *)(h + 12), vs = *(const uint32_t *)(h + 8), ch = *(const uint32_t *)(h + 36);
            BYTE vprot = VPROT_COMMITTED;
            if (!vs) vs = *(const uint32_t *)(h + 16);
            vs = (vs + page_mask) & ~page_mask;
            if ((size_t)rva + vs > size) vs = size - rva;
            if (ch & IMAGE_SCN_MEM_READ) vprot |= VPROT_READ;
            if (ch & IMAGE_SCN_MEM_WRITE) vprot |= VPROT_WRITECOPY;
            if (ch & IMAGE_SCN_MEM_EXECUTE) vprot |= VPROT_EXEC;
            set_page_vprot( c->base + rva, vs, vprot );
        }
    }
#if defined(__aarch64__) || defined(NOJIT_HARNESS)
    if (want == 'e')
    {
        /* what map_image_into_view does for an ARM64EC image: its native code ranges go into the EC
         * code bitmap, and the entry point is redirected to its ARM64EC body */
        IMAGE_NT_HEADERS *nt = (IMAGE_NT_HEADERS *)(c->base + lf);
        IMAGE_DATA_DIRECTORY *dir = get_data_dir( nt, size, IMAGE_DIRECTORY_ENTRY_LOAD_CONFIG );
        if (dir) update_arm64ec_ranges( *view_ret, nt, dir, &image_info->entry_point );
        else dprintf( 2, "[nojit-packed] %s: ARM64EC image without a load config, no EC ranges\n",
                      nt_name ? debugstr_us( nt_name ) : "?" );
    }
#endif
    pthread_mutex_lock( &pk_lock );
    c->wview = *view_ret;
    pthread_mutex_unlock( &pk_lock );
    dprintf( 2, "[nojit-packed] rev4 %s mapped AS signed copy %s%s%d at %p+0x%x (peb %p): %d DIR64 fixups, %d in "
                "code/headers left as built\n", nt_name ? debugstr_us( nt_name ) : "?", pk_ents[c->ent].stem,
             c->k ? ".c" : " #", c->k, c->base, image_size, peb, fixups, code_skipped );
    return 0;

fail:
    pthread_mutex_lock( &pk_lock );
    c->view = NULL;
    c->peb = NULL;
    c->wview = NULL;
    pthread_mutex_unlock( &pk_lock );
    return 1;
}
#endif  /* WINE_IOS */
