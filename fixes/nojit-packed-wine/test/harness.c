#define WINE_IOS 1
#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <errno.h>
#include <pthread.h>
#include <sys/mman.h>
#include <fcntl.h>
#include <unistd.h>
#include <dlfcn.h>
/* --- stubs standing in for virtual_ios.c --- */
#define IOS_JIT_MAX_MAPPINGS 2048
#define IOS_JIT_MAX_CODE_RANGES 8
struct ios_jit_mapping { void *pe_base; void *jit_base; size_t size; size_t text_offset, text_size; unsigned code_range_count;
  struct { size_t offset, size; } code_ranges[IOS_JIT_MAX_CODE_RANGES]; uint64_t pe_image_base; intptr_t reloc_delta;
  unsigned int reloc_rva, reloc_size; void *owner_peb, *map_peb; unsigned short machine_cached; unsigned char machine_valid, unmapped, hybrid_cached, hybrid_valid, is_fex; };
static struct ios_jit_mapping ios_jit_mappings[IOS_JIT_MAX_MAPPINGS];
static int ios_jit_mapping_count;
static void *cur_peb;
void *ios_jit_current_peb(void){ return cur_peb; }
static int ios_image_view_readable(const void *b, size_t s){ return 1; }
static unsigned char ios_image_is_fex(const void *b, size_t s){ return 0; }
const char *ios_pe_module_name(const void *b, size_t s){ return "mod"; }
void ios_jit_add_mapping(void *pe, void *jit, size_t size){ int i=ios_jit_mapping_count++; memset(&ios_jit_mappings[i],0,sizeof ios_jit_mappings[i]); ios_jit_mappings[i].pe_base=pe; ios_jit_mappings[i].jit_base=jit; ios_jit_mappings[i].size=size; ios_jit_mappings[i].map_peb=cur_peb; }
void ios_jit_set_text_section(void *pe, size_t o, size_t s){ for(int i=0;i<ios_jit_mapping_count;i++) if(ios_jit_mappings[i].pe_base==pe){ ios_jit_mappings[i].text_offset=o; ios_jit_mappings[i].text_size=s; return;} }
void ios_jit_set_reloc_info(void *pe, uint64_t ib, intptr_t d, unsigned r, unsigned s){ for(int i=0;i<ios_jit_mapping_count;i++) if(ios_jit_mappings[i].pe_base==pe){ ios_jit_mappings[i].pe_image_base=ib; ios_jit_mappings[i].reloc_delta=d; ios_jit_mappings[i].reloc_rva=r; ios_jit_mappings[i].reloc_size=s; return;} }
static void ios_jit_mark_ec_ranges_for_copy(char *a, char *b, size_t s){}
typedef int kern_return_t; typedef uintptr_t vm_address_t;
#define KERN_SUCCESS 0
#define FALSE 0
#define VM_PROT_READ 1
#define VM_PROT_WRITE 2
static int mach_task_self(void){return 0;}
static int vm_protect(int t, vm_address_t a, size_t s, int f, int p){ return 0; }
/* fake dlopen: the "dylib" file is a raw PE image (built by mkimg.py) mapped 64K-aligned */
static void *fake_dlopen(const char *path, int mode){ int fd=open(path,O_RDONLY); if(fd<0) return NULL; off_t n=lseek(fd,0,SEEK_END);
  char *m=mmap(NULL,n+0x10000,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0); char *b=(char*)(((uintptr_t)m+0xffff)&~0xffffUL); pread(fd,b,n,0); close(fd); return b; }
#include <dlfcn.h>
#define dlopen fake_dlopen
#define dlsym(h,s) (h)
#define dlerror() "fake"
#include "../src/ios_nojit_packed.inc"
/* --- test --- */
static char *load_view(const char *p, size_t *sz){ return fake_dlopen(p,0); }
int main(int argc, char **argv)
{
    size_t sz; char *view = load_view(argv[1], &sz);
    uint32_t lf=*(uint32_t*)(view+0x3c); size_t isz=*(uint32_t*)(view+lf+0x18+0x38);
    setenv("MADEIRA_NOJIT_PACKED","1",1); setenv("MADEIRA_NOJIT_DIR",argv[2],1);
    printf("on=%d\n", ios_nojit_packed_on());
    cur_peb=NULL;
    int r = ios_nojit_packed_exec(view, 0x1000, 5, view, isz, NULL);
    printf("exec r=%d maps=%d jit=%p text=%#zx reloc_delta=%#lx\n", r, ios_jit_mapping_count, ios_jit_mappings[0].jit_base, ios_jit_mappings[0].text_size, (long)ios_jit_mappings[0].reloc_delta);
    /* compare: data of copy == view + delta on reloc'd words */
    cur_peb=(void*)0x1111;
    r = ios_nojit_packed_child_copy(view+0x100, (void*)0x1111);
    printf("child r=%d maps=%d jit=%p owner=%p\n", r, ios_jit_mapping_count, ios_jit_mappings[1].jit_base, ios_jit_mappings[1].owner_peb);
    r = ios_nojit_packed_child_copy(view+0x100, (void*)0x2222);
    printf("child2 r=%d (expect -1: only 2 copies)\n", r);
    ios_nojit_packed_release_peb((void*)0x1111);
    r = ios_nojit_packed_child_copy(view+0x100, (void*)0x2222);
    printf("child2 after release r=%d jit=%p\n", r, ios_jit_mappings[1].jit_base);
    return 0;
}
