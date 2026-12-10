// SPDX-License-Identifier: GPL-3.0-or-later
// Madeira no-JIT feasibility probe (fix folder nojit-pack-probe). See MadeiraNoJitProbe.c.
#pragma once
#include <stddef.h>
// 1 in the no-JIT side build (MADEIRA_NOJIT_PROBE_BUILD defined), else 0: the default of env.MADEIRA_NOJIT_PROBE.
int madeira_nojit_probe_build(void);
// Runs the probe once and writes a one-line report per step into buf. Returns the number of failed steps.
int madeira_nojit_probe(const char *app_dir, const char *docs_dir, char *buf, size_t len);
