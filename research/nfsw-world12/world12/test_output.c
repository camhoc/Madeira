/* Host doubles for the Windows clock, exe name, setting and log sink. */
#include <stdio.h>
#include <stdint.h>
#include <assert.h>
#include <string.h>
typedef unsigned short WCHAR;
typedef unsigned long DWORD;
typedef long LONG;
typedef struct {int64_t QuadPart;} LARGE_INTEGER;
static const char *exe, *opt;
static char log_line[512];
static DWORD GetModuleFileNameW(void *h,WCHAR *p,DWORD n) {
    DWORD i=0;
    (void)h;
    for (;i<n && exe[i];i++) p[i]=(unsigned char)exe[i];
    return i;
}
static DWORD GetEnvironmentVariableA(const char *k,char *p,DWORD n) {
    assert(!strcmp(k,"MADEIRA_NFSW_PROBE") && n>=2);
    p[0]=opt[0];return strlen(opt);
}
static int QueryPerformanceCounter(LARGE_INTEGER *v){v->QuadPart=10000;return 1;}
static int QueryPerformanceFrequency(LARGE_INTEGER *v){v->QuadPart=1000000;return 1;}
static long InterlockedCompareExchange(volatile LONG *p,long a,long b){long t=*p;if(t==b)*p=a;return t;}
static void InterlockedExchange(volatile LONG *p,long v){*p=v;}
#define NF_BACKEND "dxmt"
#define NF_PRINT(line) strcpy(log_line,line)
#include "frames.h"
int main(void){
    int i;
    int64_t t=nf_now();
    exe="C:/NFSW/NfSw.ExE"; opt="";assert(nf_for_game());
    opt="0";assert(!nf_for_game());opt="";
    exe="C:/Systems/notnfsw.exe";assert(!nf_for_game());
    exe="SBRW.Launcher.exe";assert(!nf_for_game());
    exe="nfsw.exe";assert(nf_for_game());
    for (i=0;i<=120;i++){
        nf_report(&t,t-1500,t,400,700,1680,1050,2,0,2);
        t+=20000;
    }
    puts(log_line);
    assert(strstr(log_line,"within60=0 over20=0 over33=0"));
    assert(strstr(log_line,"fps10=500 meanUs=20000 p95Ms=20 p99Ms=20"));
    assert(strstr(log_line,"presentUs=1500 outsideUs=18500 syncUs=400 waitUs=700"));
    nf_report(&t,t-1500,t,400,700,1280,800,4,0,4);
    assert(strstr(log_line,"start bb=1280x800 aaType=4 quality=0 bbSamples=4"));
    puts("Game filter, disable switch, rate, timing, resolution switch: PASS");
    return 0;
}
