/* SPDX-License-Identifier: MIT
 * NFS World, 32-bit D3D9. Clock successful Present calls, never poll the GPU.
 * Durations are elapsed time on the caller, not GPU timestamps.
 */
#include <stdio.h>
#include <string.h>
#include <stdint.h>
struct nf_window {
    int64_t last, total, present, sync, wait, peak, worst_in;
    unsigned n, over50, over20, over33, within60, bins[201];
};
static unsigned nf_quantile(const struct nf_window *w, unsigned percent)
{
    unsigned i, cumulative=0, target=(w->n*percent+99)/100;
    for (i=0;i<200;i++) if ((cumulative+=w->bins[i])>=target) return i;
    return 200;
}
static int nf_push(struct nf_window *w, int64_t hz, int64_t start, int64_t end,
                   int64_t sync, int64_t wait)
{
    int64_t dt=end-w->last, inside=end-start;
    unsigned ms;
    if (hz<=0 || end<start || start<w->last || dt<=0) return 0;
    if (!w->last || dt>hz*2) {
        memset(w,0,sizeof(*w));
        w->last=end;
        return -1;
    }
    w->last=end;
    w->n++;
    w->total+=dt;
    w->present+=inside;
    w->sync+=sync;
    w->wait+=wait;
    if (dt>w->peak) { w->peak=dt; w->worst_in=inside; }
    ms=(unsigned)((dt*1000+hz-1)/hz);
    w->bins[ms>200 ? 200 : ms]++;
    if (dt*20>hz) w->over50++;
    if (dt*50>hz) w->over20++;
    if (dt*30>hz) w->over33++;
    if (dt*60<=hz) w->within60++;
    return w->n>=120 || (w->n>=12 && w->total>=hz*3);
}
#ifndef NF_HOST_TEST
static int nf_for_game(void)
{
    WCHAR path[1024];
    DWORD n=GetModuleFileNameW(NULL,path,1024);
    static const char name[]="nfsw.exe";
    unsigned i;
    char option[4];
    if (n<8 || n>=1024 || (n>8 && path[n-9]!='/' && path[n-9]!=92)) return 0;
    for (i=0;i<8;i++) {
        unsigned c=path[n-8+i];
        if (c>='A' && c<='Z') c+='a'-'A';
        if (c!=(unsigned)name[i]) return 0;
    }
    return GetEnvironmentVariableA("MADEIRA_NFSW_PROBE",option,sizeof(option))!=1 || option[0]!='0';
}
static int64_t nf_now(void)
{
    LARGE_INTEGER t;
    return QueryPerformanceCounter(&t) ? t.QuadPart : 0;
}
static void nf_report(const void *chain, int64_t start, int64_t end, int64_t sync, int64_t wait,
                      unsigned width, unsigned height, unsigned aa, unsigned quality, unsigned samples)
{
    static struct nf_window w;
    static const void *active;
    static volatile LONG busy;
    static int64_t hz;
    static unsigned old_w,old_h,old_aa,old_q,old_samples;
    LARGE_INTEGER f;
    char line[480]={0};
    int ready;
    if (!start || !end || InterlockedCompareExchange(&busy,1,0)) return;
    if (!hz && QueryPerformanceFrequency(&f)) hz=f.QuadPart;
    if (chain!=active || old_w!=width || old_h!=height || old_aa!=aa || old_q!=quality || old_samples!=samples) {
        memset(&w,0,sizeof(w));
        active=chain; old_w=width; old_h=height; old_aa=aa; old_q=quality; old_samples=samples;
    }
    ready=nf_push(&w,hz,start,end,sync,wait);
    if (ready<0) {
        snprintf(line,sizeof(line),"[nfsw-frame] %s start bb=%ux%u aaType=%u quality=%u bbSamples=%u",
                 NF_BACKEND,width,height,aa,quality,samples);
    } else if (ready>0) {
        int64_t div=hz*w.n;
        snprintf(line,sizeof(line),"[nfsw-frame] %s n=%u bb=%ux%u aaType=%u quality=%u bbSamples=%u fps10=%u meanUs=%u p95Ms=%u p99Ms=%u maxUs=%u over50=%u presentUs=%u outsideUs=%u syncUs=%u waitUs=%u worstPresentUs=%u within60=%u over20=%u over33=%u",
            NF_BACKEND,w.n,width,height,aa,quality,samples,(unsigned)((hz*w.n*10+w.total/2)/w.total),
            (unsigned)(w.total*1000000/div),nf_quantile(&w,95),nf_quantile(&w,99),
            (unsigned)(w.peak*1000000/hz),w.over50,(unsigned)(w.present*1000000/div),
            (unsigned)((w.total-w.present)*1000000/div),(unsigned)(w.sync*1000000/div),
            (unsigned)(w.wait*1000000/div),(unsigned)(w.worst_in*1000000/hz),w.within60,w.over20,w.over33);
        memset(&w,0,sizeof(w)); w.last=end;
    }
    InterlockedExchange(&busy,0);
    if (line[0]) NF_PRINT(line);
}
#endif
