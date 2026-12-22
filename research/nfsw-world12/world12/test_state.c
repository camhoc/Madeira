/* SPDX-License-Identifier: GPL-3.0-or-later
 * Host-only state mirror regressions. Use the same guarded call protocol
 * as the consumer: check eligible entries, commit only after success.
 */
#include "nf_state.h"
#include <assert.h>
#include <stdio.h>

static struct nf4_cache c;
static uint32_t rng=0x8c014372u;
static uint32_t random_word(void)
{
    rng^=rng<<13;
    rng^=rng>>17;
    rng^=rng<<5;
    return rng;
}

static void test_slots(void)
{
    unsigned slot, type;
    unsigned char seen[20]={0};
    nf4_init(&c,1);
    for(slot=0;slot<=512;slot++){
        unsigned valid=slot<16 || (slot>=257 && slot<=260);
        unsigned mapped=nf4_slot(slot);
        if(valid){
            assert(mapped<20 && seen[mapped]++==0);
            assert(mapped==(slot<16?slot:16+slot-257));
        }else assert(mapped==20);
        for(type=0;type<=34;type++){
            struct nf4_word *sam=nf4_entry(&c,NF4_SAMPLER,slot,type);
            struct nf4_word *stage=nf4_entry(&c,NF4_STAGE,slot,type);
            if(valid && type>0 && type<=13 && type!=8){
                assert(sam==&c.sampler[mapped][type]);
                assert(!nf4_word_hit(&c,sam,NF4_SAMPLER,0));
                nf4_word_commit(&c,sam,slot*64+type);
            }else assert(!sam);
            if(slot<8 && type>0 && type<=32){
                assert(stage==&c.stage[slot][type]);
                assert(!nf4_word_hit(&c,stage,NF4_STAGE,0));
                nf4_word_commit(&c,stage,slot*64+type);
            }else assert(!stage);
        }
    }
    for(slot=0;slot<20;slot++){
        unsigned raw=slot<16?slot:257+(slot-16);
        assert(seen[slot]==1);
        for(type=1;type<=13;type++)if(type!=8){
            struct nf4_word *e=nf4_entry(&c,NF4_SAMPLER,raw,type);
            assert(nf4_word_hit(&c,e,NF4_SAMPLER,raw*64+type));
            assert(!nf4_word_hit(&c,e,NF4_SAMPLER,raw*64+type+1));
        }
    }
    assert(nf4_slot(UINT32_MAX)==20);
    assert(!nf4_entry(&c,NF4_SAMPLER,256,1)); /* displacement map */
    assert(!nf4_entry(&c,NF4_SAMPLER,257,8)); /* FETCH4 */
    assert(!nf4_entry(&c,NF4_SAMPLER,UINT32_MAX,13));
    assert(!nf4_entry(&c,NF4_STAGE,0,UINT32_MAX));
    assert(!nf4_entry(&c,NF4_RENDER,0,UINT32_MAX));
    assert(!nf4_entry(&c,NF4_GROUPS,0,7));
    assert(!nf4_entry(&c,NF4_TEX,0,7));
    for(type=0;type<=256;type++){
        struct nf4_word *r=nf4_entry(&c,NF4_RENDER,0,type);
        if(type<7||type>=256){assert(!r);continue;}
        assert(r==&c.render[type] && nf4_entry(&c,NF4_RENDER,5,type)==r);
        assert(!nf4_word_hit(&c,r,NF4_RENDER,0));
        nf4_word_commit(&c,r,0);
        assert(nf4_word_hit(&c,r,NF4_RENDER,0));
        assert(!nf4_word_hit(&c,r,NF4_RENDER,0x80000000u));
    }
    assert(c.hits[NF4_RENDER]==249 && c.hits[NF4_SAMPLER]==240);
    assert(NF4_IB>=16 && NF4_VERTEX_SHADER>NF4_IB &&
           NF4_PIXEL_SHADER>NF4_VERTEX_SHADER && NF4_PIXEL_SHADER<32);
}

static void test_bounds_bits(void)
{
    _Alignas(16) unsigned char storage[32*16+16];
    const uint32_t bits[4]={0u,0x80000000u,0x7fc00001u,0x7f800001u};
    unsigned k,off;
    nf4_init(&c,1);
    assert(sizeof(c.vs.data[0])==16 && sizeof(c.ps.data[0])==16);
    for(k=0;k<2;k++){
        unsigned group=k?NF4_PS:NF4_VS, cap=k?224:256;
        assert(nf4_const_range(group,cap-1,1,storage));
        assert(nf4_const_range(group,cap-32,32,storage));
        assert(!nf4_const_range(group,cap,1,storage));
        assert(!nf4_const_range(group,cap-31,32,storage));
        assert(!nf4_const_range(group,0,33,storage));
        assert(!nf4_const_range(group,0,0,storage));
        assert(!nf4_const_range(group,0,1,NULL));
        assert(!nf4_const_range(group,UINT32_MAX,1,storage));
        assert(!nf4_const_range(group,1,UINT32_MAX,storage));
        /* Check wire bounds without dereferencing any synthetic address. */
        assert(nf4_const_range(group,0,32,(const void *)(UINTPTR_MAX-511u)));
        assert(!nf4_const_range(group,0,32,(const void *)(UINTPTR_MAX-510u)));
        assert(!nf4_const_range(group,0,1,(const void *)(UINTPTR_MAX-14u)));
        for(off=0;off<16;off++){
            unsigned char *p=storage+off;
            unsigned lane;
            memcpy(p,bits,16);
            assert(!nf4_const_hit(&c,group,off,1,p));
            nf4_const_commit(&c,group,off,1,p);
            assert(nf4_const_hit(&c,group,off,1,p));
            for(lane=0;lane<4;lane++){
                uint32_t delta=lane<2?0x80000000u:2u;
                uint32_t newbits=bits[lane]^delta;
                memcpy(p+lane*4,&newbits,4);
                assert(!nf4_const_hit(&c,group,off,1,p));
                memcpy(p,bits,16);
                assert(nf4_const_hit(&c,group,off,1,p));
            }
        }
    }
    memset(storage,0,sizeof(storage));
    nf4_const_commit(&c,NF4_VS,20,32,storage+1);
    assert(!nf4_const_hit(&c,NF4_PS,20,32,storage+1));
    assert(nf4_const_hit(&c,NF4_VS,20,32,storage+9));
    storage[1+31*16+15]=0x82;
    assert(!nf4_const_hit(&c,NF4_VS,20,32,storage+1));
    nf4_const_commit(&c,NF4_VS,51,1,storage+1+31*16);
    assert(nf4_const_hit(&c,NF4_VS,20,32,storage+1));
    storage[1+31*16+15]=0;
    assert(!nf4_const_hit(&c,NF4_VS,51,1,storage+1));
}

static void test_lifecycle(void)
{
    uint32_t zero[4]={0};
    unsigned i;
    struct nf4_word *entries[3];
    memset(&c,0xa5,sizeof(c));
    nf4_init(&c,0);
    assert(!c.enabled && !c.recording && c.generation==1 && !c.frames &&
           !c.errors && !c.clears && !c.checked && !c.tex_known && !c.bind_known);
    for(i=0;i<NF4_GROUPS;i++) assert(!c.hits[i]);
    nf4_init(&c,1);
    entries[0]=nf4_entry(&c,NF4_RENDER,0,7);
    entries[1]=nf4_entry(&c,NF4_SAMPLER,260,13);
    entries[2]=nf4_entry(&c,NF4_STAGE,7,32);
    for(i=0;i<3;i++)nf4_word_commit(&c,entries[i],0);
    nf4_const_commit(&c,NF4_VS,255,1,zero);
    nf4_const_commit(&c,NF4_PS,223,1,zero);
    c.tex_known=c.bind_known=UINT32_MAX;
    nf4_clear(&c);
    assert(c.generation==2 && c.clears==1 && !c.errors && !c.tex_known && !c.bind_known);
    for(i=0;i<3;i++)assert(!nf4_word_hit(&c,entries[i],i,0));
    assert(!nf4_const_hit(&c,NF4_VS,255,1,zero));
    assert(!nf4_const_hit(&c,NF4_PS,223,1,zero));
    nf4_word_commit(&c,&c.render[9],42);
    assert(!nf4_word_hit(&c,&c.render[9],NF4_RENDER,43));
    c.tex_known=c.bind_known=7;
    nf4_failure(&c);
    assert(!c.tex_known && !c.bind_known && c.generation==3 && c.errors==1 && c.clears==2);
    assert(!nf4_word_hit(&c,&c.render[9],NF4_RENDER,42));
    assert(!nf4_word_hit(&c,&c.render[9],NF4_RENDER,43));
    c.generation=UINT32_MAX; /* stale generation-one values must not revive */
    nf4_const_commit(&c,NF4_PS,0,1,zero);
    nf4_word_commit(&c,&c.render[10],0);
    c.tex_known=c.bind_known=UINT32_MAX;
    nf4_clear(&c);
    assert(c.enabled && c.generation==1 && c.clears==3 && c.errors==1 &&
           !c.tex_known && !c.bind_known);
    for(i=0;i<3;i++)assert(!nf4_word_hit(&c,entries[i],i,0));
    assert(!nf4_word_hit(&c,&c.render[10],NF4_RENDER,0));
    assert(!nf4_const_hit(&c,NF4_VS,255,1,zero));
    assert(!nf4_const_hit(&c,NF4_PS,223,1,zero));
    assert(!nf4_const_hit(&c,NF4_PS,0,1,zero));
}

static void test_oracle(void)
{
    unsigned char oracle[2][256*16]={{0}}, valid[2][256]={{0}};
    _Alignas(16) unsigned char storage[32*16+16];
    unsigned i,hits[2]={0},misses=0;
    nf4_init(&c,1);
    for(i=0;i<120000;i++){
        unsigned k=random_word()%2, group=k?NF4_PS:NF4_VS,cap=k?224:256;
        unsigned count=random_word()%32+1,first=random_word()%(cap-count+1);
        unsigned char *p=storage+(random_word()&15u);
        int expected=1,actual;
        unsigned j;
        memcpy(p,oracle[k]+first*16,count*16);
        if(random_word()&1u) p[random_word()%(count*16)]^=1u<<(random_word()%8);
        for(j=0;j<count;j++) if(!valid[k][first+j])expected=0;
        if(memcmp(p,oracle[k]+first*16,count*16))expected=0;
        assert(nf4_const_range(group,first,count,p));
        actual=nf4_const_hit(&c,group,first,count,p);
        assert(actual==expected);
        if(actual)hits[k]++;
        else {
            misses++;
            if(random_word()%257==0){
                nf4_failure(&c);
                memset(valid,0,sizeof(valid));
            }else{
                nf4_const_commit(&c,group,first,count,p);
                memcpy(oracle[k]+first*16,p,count*16);
                memset(valid[k]+first,1,count);
            }
        }
        if(random_word()%1021==0){
            nf4_clear(&c);
            memset(valid,0,sizeof(valid));
        }
    }
    assert(c.checked==120000 && c.hits[NF4_VS]==hits[0] && c.hits[NF4_PS]==hits[1]);
    assert(hits[0]>10000 && hits[1]>10000 && misses>40000 && c.errors && c.clears>c.errors);
}
int main(void)
{
    test_slots(); test_bounds_bits(); test_lifecycle(); test_oracle();
    struct nf4_lock_stats m={0};
    nf4_lock_time(&m,0,500,0,0);
    nf4_lock_time(&m,0,1000,16,1);
    nf4_lock_time(&m,1,9234,0,1);
    nf4_lock_time(&m,2,5000,0,0);
    nf4_lock_time(&m,3,20000,0,0);
    assert(m.peak==9234 && m.calls[0]==2 && m.us[0]==1500 && m.slow==3 && m.readonly_slow==1 && m.full_slow==2);
    puts("PASS: lock timing buckets");
    puts("PASS: state slots, signed zero/NaN payloads, unaligned reads, failure/rollover and 120000 overlapping VS/PS write checks");
    return 0;
}
