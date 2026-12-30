/* SPDX-License-Identifier: GPL-3.0-or-later */
#define NF12_TEST 1
#include "nf12_timing.h"
#include <assert.h>
#include <stdio.h>
int main(void) {
    for (unsigned i=0;i<1000;i++) assert(!nf12_pick());
    assert(!s12.calls);
    sampling12=1;
    unsigned phases[128]={0};
    for (unsigned i=0;i<1024000;i++) if (nf12_pick()) {
        phases[i&127]++;
        nf12_account(300,303,323);
    }
    assert(s12.calls==1024000 && s12.samples>7500 && s12.samples<8500);
    for (unsigned i=0;i<128;i++) assert(phases[i]>10);
    assert(s12.worst==20 && s12.raw==s12.samples*20 && s12.tick==s12.samples*3);
    assert(nf12_us(s12.raw,10000000)==s12.samples*2);
    unsigned n=s12.samples;
    nf12_account(0,1,1); nf12_account(9,8,7); nf12_account(1,2,-1);
    assert(n==s12.samples && !nf12_us(100,0) && !nf12_us(UINT64_MAX,100));
    printf("PASS sampling, %u of %u calls, all 128 phases, disabled path, timer failure and units\n",
           s12.samples, s12.calls);
}
