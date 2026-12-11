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

/* rev 4 stubs */
typedef unsigned char BYTE;
typedef size_t SIZE_T;
typedef struct { unsigned short Length, MaximumLength; unsigned short *Buffer; } UNICODE_STRING;
struct file_view;
struct pe_image_info { unsigned short machine; unsigned int entry_point; };
typedef unsigned int UINT; typedef unsigned long ULONG;
typedef struct { uint32_t VirtualAddress, Size; } IMAGE_DATA_DIRECTORY;
typedef struct { uint32_t Signature; } IMAGE_NT_HEADERS;
#define IMAGE_FILE_MACHINE_AMD64 0x8664
#define IMAGE_DIRECTORY_ENTRY_LOAD_CONFIG 10
static int ec_ranges_calls;
static IMAGE_DATA_DIRECTORY ec_dir;
static IMAGE_DATA_DIRECTORY *get_data_dir( IMAGE_NT_HEADERS *nt, SIZE_T total_size, ULONG dir ){ char *n=(char*)nt; ec_dir=*(IMAGE_DATA_DIRECTORY*)(n+0x18+0x70+dir*8); return ec_dir.VirtualAddress?&ec_dir:NULL; }
static void update_arm64ec_ranges( struct file_view *view, IMAGE_NT_HEADERS *nt, const IMAGE_DATA_DIRECTORY *dir, UINT *entry_point ){ ec_ranges_calls++; }
struct file_view { void *base; size_t size; unsigned int protect; };
#define IMAGE_FILE_MACHINE_ARM64 0xaa64
#define SEC_IMAGE 0x1000000
#define SEC_FILE 0x800000
#define VPROT_READ 1
#define VPROT_WRITE 2
#define VPROT_EXEC 4
#define VPROT_WRITECOPY 8
#define VPROT_COMMITTED 0x40
#define IMAGE_SCN_MEM_EXECUTE 0x20000000
#define IMAGE_SCN_MEM_READ 0x40000000
#define IMAGE_SCN_MEM_WRITE 0x80000000
static size_t page_size = 0x1000, page_mask = 0xfff;
static const char *debugstr_us(const UNICODE_STRING *u){ return "L\"ntdll.dll\""; }
static struct file_view views[16]; static int nviews;
static int vprot_calls;
static void set_page_vprot(const void *a, size_t s, BYTE v){ vprot_calls++; }
static struct file_view *find_view_range(const void *a, size_t s){ for(int i=0;i<nviews;i++) if(views[i].base && (char*)a < (char*)views[i].base+views[i].size && (char*)a+s > (char*)views[i].base) return &views[i]; return NULL; }
static int ios_nojit_packed_view_gone( void *view, void *base );
static int unmapped;
static void delete_view(struct file_view *v){ if(!ios_nojit_packed_view_gone(v, v->base)) unmapped++; v->base=NULL; }
static unsigned int create_view(struct file_view **ret, void *base, size_t size, unsigned int prot){ if(find_view_range(base,size)) return 0xc0000018; struct file_view *v=&views[nviews++]; v->base=base; v->size=size; v->protect=prot; *ret=v; return 0; }
/* count mprotect calls by kind */
static int mp_calls; static uintptr_t mp_lo[64], mp_hi[64]; static int mp_prot[64];
#define mprotect(a,s,p) (mp_lo[mp_calls]=(uintptr_t)(a), mp_hi[mp_calls]=(uintptr_t)(a)+(s), mp_prot[mp_calls++]=(p), 0)
#include "../src/ios_nojit_packed.inc"
#undef mprotect
/* --- test --- */
static char *load_view(const char *p, size_t *sz){ return fake_dlopen(p,0); }

static int rev4(const char *pefile)
{
    int fd=open(pefile,O_RDONLY); struct pe_image_info ii={0xaa64}; struct file_view *v1,*v2,*v3; int bad=0;
    unsigned char *f=malloc(0x200000); pread(fd,f,0x200000,0);
    uint32_t lf=*(uint32_t*)(f+0x3c); uint64_t ib=*(uint64_t*)(f+lf+0x30); uint32_t isz=*(uint32_t*)(f+lf+0x50);
    cur_peb=(void*)0x3333;
    /* copy 0 and copy 1 are taken by the old-path test above? release them first */
    ios_nojit_packed_release_peb(NULL); for(int n=0;n<pk_copy_count;n++){pk_copies[n].view=NULL;pk_copies[n].peb=NULL;}
    char before[0x100]; 
    int r=ios_nojit_packed_map(&v1,&ii,isz,fd,NULL); printf("rev4 map1 r=%d view=%p\n",r,r?NULL:v1->base);
    if(r) return 1;
    char *c=v1->base; memcpy(before,c,1);
    printf("ImageBase now %#lx (copy %p) %s\n",(long)*(uint64_t*)(c+lf+0x30),c, *(uint64_t*)(c+lf+0x30)==(uintptr_t)c?"OK":"BAD");
    /* check every DIR64 target in writable sections = file value + delta */
    uint16_t nsec=*(uint16_t*)(f+lf+6), opt=*(uint16_t*)(f+lf+0x14); unsigned char *sh=f+lf+0x18+opt;
    uint32_t rr=*(uint32_t*)(f+lf+0xB0), rs=*(uint32_t*)(f+lf+0xB4);
    intptr_t delta=(intptr_t)c-(intptr_t)ib; int checked=0;
    /* map rva->file offset */
    #define FOFF(rva) ({ long _o=-1; for(int _s=0;_s<nsec;_s++){ unsigned char*h=sh+_s*40; uint32_t va=*(uint32_t*)(h+12),rsz=*(uint32_t*)(h+16),rp=*(uint32_t*)(h+20); if((rva)>=va&&(rva)<va+rsz) _o=rp+((rva)-va);} _o; })
    for(unsigned char *p=(unsigned char*)c+rr; p<(unsigned char*)c+rr+rs;){ uint32_t br=*(uint32_t*)p, bs=*(uint32_t*)(p+4); if(bs<8)break;
      for(int j=0;j<(bs-8)/2;j++){ uint16_t e=*(uint16_t*)(p+8+2*j); if((e>>12)!=10) continue; uint32_t at=br+(e&0xfff); int code=0;
        for(int s2=0;s2<nsec;s2++){unsigned char*h=sh+s2*40; uint32_t va=*(uint32_t*)(h+12),vs=*(uint32_t*)(h+8); if(at>=va&&at<va+vs&&(*(uint32_t*)(h+36)&0x20000000)) code=1;}
        if(code) continue; long fo=FOFF(at); if(fo<0) continue; uint64_t want=*(uint64_t*)(f+fo); if(want>=ib&&want<ib+isz) want+=delta;
        if(*(uint64_t*)(c+at)!=want){ if(bad++<5) printf("  BAD fix at %#x: %#lx want %#lx\n",at,(long)*(uint64_t*)(c+at),(long)want);} checked++; }
      p+=bs; }
    printf("relocs checked %d bad %d\n",checked,bad);
    /* protect: whole image rwx -> only non-code pieces get mprotect, without exec */
    mp_calls=0; r=ios_nojit_packed_protect(c,isz,7);
    printf("protect whole r=%d calls=%d:",r,mp_calls); for(int i=0;i<mp_calls;i++) printf(" [%#lx-%#lx p%d]",(long)(mp_lo[i]-(uintptr_t)c),(long)(mp_hi[i]-(uintptr_t)c),mp_prot[i]); printf("\n");
    for(int i=0;i<mp_calls;i++) for(int s2=0;s2<nsec;s2++){unsigned char*h=sh+s2*40; uint32_t va=*(uint32_t*)(h+12),vs=*(uint32_t*)(h+8); if((*(uint32_t*)(h+36)&0x20000000) && mp_lo[i]-(uintptr_t)c < va+vs && mp_hi[i]-(uintptr_t)c > va){ printf("  BAD: mprotect touches code\n"); bad++;} if(mp_prot[i]&4){printf("  BAD exec\n");bad++;}}
    mp_calls=0; r=ios_nojit_packed_protect((char*)c+0x10000,0x4000,5); printf("protect code page r=%d calls=%d (want 0,0)\n",r,mp_calls); if(r||mp_calls)bad++;
    r=ios_nojit_packed_protect((void*)0x1000,0x1000,5); printf("protect elsewhere r=%d (want 1)\n",r); if(r!=1)bad++;
    r=ios_nojit_packed_map(&v2,&ii,isz,fd,NULL); printf("map2 r=%d view=%p (other copy)\n",r,r?NULL:v2->base); if(r||v2->base==c) bad++;
    r=ios_nojit_packed_map(&v3,&ii,isz,fd,NULL); printf("map3 r=%d (want 1: 2 copies)\n",r); if(r!=1) bad++;
    delete_view(v1); printf("unmap view1: unmapped=%d (want 0)\n",unmapped); if(unmapped) bad++;
    r=ios_nojit_packed_map(&v3,&ii,isz,fd,NULL); printf("map3 after unmap r=%d view=%p (want copy %p)\n",r,r?NULL:v3->base,c); if(r||v3->base!=c) bad++;
    /* process death: release by peb, stale view stays, next map removes it */
    ios_nojit_packed_release_peb((void*)0x3333); cur_peb=(void*)0x4444;
    r=ios_nojit_packed_map(&v1,&ii,isz,fd,NULL); printf("map after peb release r=%d unmapped=%d\n",r,unmapped); if(r||unmapped) bad++;
    printf("REV4 %s (%d bad)\n", bad?"FAILED":"PASSED", bad); free(f);
    if (getenv("EC_PE")) {   /* rev 5: an ARM64EC image (manifest arch ec) */
        int efd=open(getenv("EC_PE"),O_RDONLY); struct pe_image_info ei={0x8664,0}; struct file_view *ev;
        unsigned char eh[0x1000]; pread(efd,eh,sizeof eh,0); uint32_t elf=*(uint32_t*)(eh+0x3c);
        int er=ios_nojit_packed_map(&ev,&ei,*(uint32_t*)(eh+elf+0x50),efd,NULL);
        printf("EC map r=%d ec_ranges_calls=%d %s\n",er,ec_ranges_calls,(!er&&ec_ranges_calls==1)?"PASSED":"FAILED");
        if (er||ec_ranges_calls!=1) bad++;
    }
    return bad;
}
int main(int argc, char **argv)
{ setvbuf(stdout,NULL,_IONBF,0);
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
    return rev4(argv[3]);
}
