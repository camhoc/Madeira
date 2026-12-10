/*
 * Madeira no-JIT mode: Windows modules run from signed copies packed into the app.
 *
 * Copyright 2026 camhawk (Madeira). LGPL-2.1-or-later, like the Wine files that include it.
 *
 * fix nojit-packed-wine. Off unless env.MADEIRA_NOJIT_PACKED = 1 AND the app names the folder
 * of packed copies in MADEIRA_NOJIT_DIR (the no-JIT side build does both).
 *
 * The packed copies (tools/pe2dylib.py) read the TEB from pthread TSD slot 6 (offset 0x30
 * from TPIDRRO_EL0), which Apple leaves unused for Windows 64-bit interop
 * (_PTHREAD_TSD_SLOT_RESERVED_WIN64). Wine's own TEB key gets a dynamic slot, so every place
 * that publishes the TEB through ios_teb_tls_key also mirrors it into slot 6 here.
 */
#ifndef MADEIRA_IOS_NOJIT_PACKED_H
#define MADEIRA_IOS_NOJIT_PACKED_H

#include <stdint.h>

#define IOS_NOJIT_TEB_TSD_SLOT 6

extern int ios_nojit_packed_on( void );   /* virtual_ios.c; cached after the first call */

/* Async-signal-safe: one register read and one store into this thread's own TSD array. */
static inline void ios_nojit_teb_mirror( void *teb )
{
    uintptr_t tsd_base;
    if (!ios_nojit_packed_on()) return;
    __asm__ volatile( "mrs %0, TPIDRRO_EL0" : "=r"(tsd_base) );
    ((void **)(tsd_base & ~(uintptr_t)7))[IOS_NOJIT_TEB_TSD_SLOT] = teb;
}

#endif
