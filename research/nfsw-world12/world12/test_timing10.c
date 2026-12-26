/* SPDX-License-Identifier: GPL-3.0-or-later */
#include <assert.h>
#include <stdio.h>
#include <stdint.h>
#include <string.h>
#define NF_HOST_TEST
#include "frames.h"
#include "nf10_timing.h"
int main(void){
    struct nf10_times t={0};
    struct nf_window w={0};
    int64_t hz=10000000;
    uint64_t ticks=13;
    unsigned windows=0;
    uint64_t sum=0;
    nf10_accumulate(&t,80000);
    int status=nf_push(&w,hz,1,ticks,0,0);
    nf10_step(&t,status,ticks,hz);
    assert(status<0 && !t.pending && !t.n);
    for(unsigned i=0;i<10000;i++){
        unsigned l=i%5?0:17223;
        unsigned us=i%7==0?33800:i%5==0?35200:i%3==0?16667:16200;
        nf10_accumulate(&t,l/2);
        nf10_accumulate(&t,l-l/2);
        ticks+=10ull*us;
        status=nf_push(&w,hz,ticks-10,ticks,0,0);
        nf10_step(&t,status,us*10,hz);
        sum+=l;
        assert(status>=0 && t.n==w.n && t.over33==w.over33 && !t.pending && t.total==sum);
        assert(t.peak==17223 || t.locked==0);
        assert(t.both==t.locked && t.both==t.over20_both);
        assert(t.rest+t.total==(uint64_t)w.total/10);
        if(status){
            assert(t.locked<=t.over33 && t.within60_rest>=w.within60);
            ++windows;
            assert(nf_quantile(&w,95)>32);
            w=(struct nf_window){.last=ticks};t=(struct nf10_times){0};sum=0;
        }
    }
    nf10_accumulate(&t,1001);
    nf10_step(&t,-1,3*hz,hz);
    assert(!t.pending && !t.n && !t.both && !t.total);
    assert(windows>=82);
    puts("PASS 10000 per-frame texture timings, deadlines, overlap counts, multi-lock frames, long pauses and frame-window alignment");
    return 0;
}
