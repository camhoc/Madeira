/* SPDX-License-Identifier: GPL-3.0-or-later
 * Per-device totals on the same boundaries as nf_push, without polling the GPU.
 * Time inside LockRect can include other work. It is not necessarily GPU wait.
 */
#pragma once
#include <stdint.h>
struct nf10_times {
    uint64_t pending, total, peak, rest;
    unsigned n, locked, over33, both, over20_both, within60_rest;
};
static inline void nf10_accumulate(struct nf10_times *t, uint64_t us)
{
    t->pending+=us;
}
static inline void nf10_step(struct nf10_times *t,int ready,int64_t dt,int64_t hz)
{
    uint64_t locked=t->pending;
    t->pending=0;
    if (ready<0 || dt<=0 || hz<=0 || dt>hz*2) {
        *t=(struct nf10_times){0};return;
    }
    uint64_t us=((uint64_t)dt*1000000u)/(uint64_t)hz;
    uint64_t rest=us>locked?us-locked:0;
    ++t->n;
    t->total+=locked;
    t->rest+=rest;
    if(locked>t->peak)t->peak=locked;
    if(rest<=16666u)++t->within60_rest;
    if(dt*30>hz)++t->over33;
    if(locked>=1000) {
        ++t->locked;
        if(dt*30>hz)++t->both;
        if(dt*50>hz)++t->over20_both;
    }
}
