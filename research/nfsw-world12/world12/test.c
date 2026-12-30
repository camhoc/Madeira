#include <assert.h>
#include <stdio.h>
#define NF_HOST_TEST
#include "frames.h"
int main(void) {
    struct nf_window w={0};
    int64_t end=1000000;
    int i,ready;
    assert(nf_push(&w,1000000,end-1000,end,0,0)==-1);
    for(i=0;i<120;i++){
        end+=i<115 ? 16666 : 60000;
        ready=nf_push(&w,1000000,end-2000,end,100,200);
        assert(ready==(i==119));
    }
    assert(nf_quantile(&w,95)==17 && nf_quantile(&w,99)==60 && w.over50==5);
    assert(w.within60==115 && w.over20==5 && w.over33==5);
    assert(w.wait==24000 && w.sync==12000 && w.present==240000 && w.peak==60000 && w.worst_in==2000);
    assert(nf_push(&w,1000000,end+3000000,end+3000010,0,0)==-1 && w.n==0);
    assert(nf_push(&w,1000000,end,end+10,0,0)==0 && w.n==0);
    {
        struct nf_window exact={0};
        assert(nf_push(&exact,60000,59980,60000,0,0)==-1);
        assert(!nf_push(&exact,60000,60980,61000,0,0));
        assert(!nf_push(&exact,60000,61981,62001,0,0));
        assert(!nf_push(&exact,60000,63981,64001,0,0));
        assert(!nf_push(&exact,60000,65982,66002,0,0));
        assert(exact.within60==1 && exact.over20==2 && exact.over33==1);
    }
    puts("Frame windows, p95, p99, 60 FPS budget, 20/33 ms thresholds, spikes and pause handling: PASS");
}
