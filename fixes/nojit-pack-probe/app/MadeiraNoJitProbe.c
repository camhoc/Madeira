// SPDX-License-Identifier: GPL-3.0-or-later
/*
 * Madeira no-JIT feasibility probe (fix folder nojit-pack-probe; switch env.MADEIRA_NOJIT_PROBE, on by default only
 * in the no-JIT side build, off line env.MADEIRA_NOJIT_PROBE = 0).
 *
 * Question it answers: can Windows DLL code (Wine's aarch64 PE DLLs) run on iOS with NO JIT, if the PE image is
 * packed at build time into a signed dylib (tools/pe2dylib.py) instead of being copied into the JIT pool?
 *
 * Steps, each logged as one line:
 *  1. JIT state: CS_DEBUGGED from csops (the test means something only when it is OFF).
 *  2. dlopen <app>/nojit/a64-msvcrt.dylib and a64-kernelbase.dylib (signed with the app).
 *  3. Find exports through the PE export table inside the packed image, call msvcrt strlen and abs natively.
 *  4. TEB through x18-rewritten code: put a fake TEB in pthread TSD slot 6 (Apple leaves it unused "for Windows
 *     64-bit ABI interoperability"), call kernelbase GetLastError (original code: ldr w0, [x18, #0x68]).
 * Nothing here touches Wine, FEX or any game. Written for Madeira by camhawk's project, Dec 2026.
 */
#include "MadeiraNoJitProbe.h"
#include <dlfcn.h>
#include <stdarg.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>

extern int csops(pid_t pid, unsigned int ops, void *useraddr, size_t usersize);
#define CS_OPS_STATUS 0
#define CS_DEBUGGED 0x10000000

int madeira_nojit_probe_build(void) {
#ifdef MADEIRA_NOJIT_PROBE_BUILD
  return 1;
#else
  return 0;
#endif
}

static void say(char **p, size_t *left, const char *fmt, ...) {
  va_list ap;
  va_start(ap, fmt);
  int n = vsnprintf(*p, *left, fmt, ap);
  va_end(ap);
  if (n < 0) return;
  if ((size_t)n >= *left) n = (int)*left - 1;
  *p += n;
  *left -= n;
}

// Look up an export by name in a PE32+ image mapped at its RVAs.
static void *pe_export(const uint8_t *base, const char *name) {
  uint32_t nt = *(const uint32_t *)(base + 0x3c);
  if (memcmp(base + nt, "PE\0\0", 4)) return NULL;
  const uint8_t *opt = base + nt + 24;
  if (*(const uint16_t *)opt != 0x20b) return NULL;            // PE32+
  uint32_t exp_rva = *(const uint32_t *)(opt + 112);
  if (!exp_rva) return NULL;
  const uint8_t *exp = base + exp_rva;
  uint32_t nnames = *(const uint32_t *)(exp + 0x18);
  const uint32_t *funcs = (const uint32_t *)(base + *(const uint32_t *)(exp + 0x1c));
  const uint32_t *names = (const uint32_t *)(base + *(const uint32_t *)(exp + 0x20));
  const uint16_t *ords = (const uint16_t *)(base + *(const uint32_t *)(exp + 0x24));
  for (uint32_t i = 0; i < nnames; ++i)
    if (!strcmp((const char *)(base + names[i]), name)) return (void *)(base + funcs[ords[i]]);
  return NULL;
}

static const uint8_t *open_image(const char *app_dir, const char *file, char **p, size_t *left, int *fails) {
  char path[1024];
  snprintf(path, sizeof(path), "%s/nojit/%s", app_dir, file);
  void *h = dlopen(path, RTLD_NOW | RTLD_LOCAL);
  if (!h) {
    say(p, left, "[nojit-probe] FAIL dlopen %s: %s\n", file, dlerror());
    ++*fails;
    return NULL;
  }
  const uint8_t *img = dlsym(h, "madeira_pe_image");
  say(p, left, "[nojit-probe] %s dlopen %s, PE image at %p\n", img ? "OK" : "FAIL", file, (const void *)img);
  if (!img) ++*fails;
  return img;
}

int madeira_nojit_probe(const char *app_dir, char *buf, size_t len) {
  char *p = buf;
  size_t left = len;
  int fails = 0;
  buf[0] = 0;

  uint32_t cs = 0;
  csops(getpid(), CS_OPS_STATUS, &cs, sizeof(cs));
  say(&p, &left, "[nojit-probe] JIT %s (cs flags %#x)%s\n", (cs & CS_DEBUGGED) ? "ON" : "OFF", cs,
      (cs & CS_DEBUGGED) ? " -- restart Madeira WITHOUT enabling JIT for a real result" : "");

  const uint8_t *crt = open_image(app_dir, "a64-msvcrt.dylib", &p, &left, &fails);
  if (crt) {
    size_t (*pe_strlen)(const char *) = (size_t (*)(const char *))pe_export(crt, "strlen");
    int (*pe_abs)(int) = (int (*)(int))pe_export(crt, "abs");
    if (pe_strlen && pe_abs) {
      size_t n = pe_strlen("madeira");
      int a = pe_abs(-42);
      int ok = n == 7 && a == 42;
      say(&p, &left, "[nojit-probe] %s msvcrt strlen(\"madeira\") = %zu, abs(-42) = %d (packed Windows code ran natively)\n",
          ok ? "OK" : "FAIL", n, a);
      fails += !ok;
    } else {
      say(&p, &left, "[nojit-probe] FAIL msvcrt exports strlen/abs not found\n");
      ++fails;
    }
  }

  const uint8_t *kb = open_image(app_dir, "a64-kernelbase.dylib", &p, &left, &fails);
  if (kb) {
    uint32_t (*pe_getlasterror)(void) = (uint32_t (*)(void))pe_export(kb, "GetLastError");
    if (!pe_getlasterror) {
      say(&p, &left, "[nojit-probe] FAIL kernelbase GetLastError not found\n");
      ++fails;
    } else {
      static _Alignas(16) uint8_t fake_teb[0x2000];
      memset(fake_teb, 0, sizeof(fake_teb));
      *(uint32_t *)(fake_teb + 0x68) = 0x1234;                // TEB.LastErrorValue
      uint64_t tsd;
      __asm__ volatile("mrs %0, tpidrro_el0" : "=r"(tsd));
      uint64_t *slots = (uint64_t *)(tsd & ~7ULL);
      uint64_t old = slots[6];
      slots[6] = (uint64_t)fake_teb;
      uint32_t got = pe_getlasterror();
      slots[6] = old;
      int ok = got == 0x1234;
      say(&p, &left, "[nojit-probe] %s kernelbase GetLastError = %#x via TSD slot 6 (slot held %#llx before; x18 rewritten at build time)\n",
          ok ? "OK" : "FAIL", got, (unsigned long long)old);
      fails += !ok;
    }
  }
  say(&p, &left, "[nojit-probe] done: %d failed step(s)\n", fails);
  return fails;
}
