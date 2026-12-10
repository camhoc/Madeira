import pefile,sys,collections,json
from concurrent.futures import ProcessPoolExecutor
def one(f):
    pe=pefile.PE(f,fast_load=True); pe.parse_data_directories(directories=[5])
    oh=pe.OPTIONAL_HEADER; ex=[];r={'f':f,'m':pe.FILE_HEADER.Machine,'align':oh.SectionAlignment,'img':oh.SizeOfImage}
    secs=[]
    for s in pe.sections:
        c=s.Characteristics; secs.append((s.Name.rstrip(b'\0').decode(errors='replace'),s.VirtualAddress,s.Misc_VirtualSize,bool(c&0x20000000),bool(c&0x80000000)))
    r['secs']=secs
    xr=collections.Counter()
    for b in getattr(pe,'DIRECTORY_ENTRY_BASERELOC',[]):
        for e in b.entries:
            if e.type==0: continue
            for n,a,sz,X,W in secs:
                if a<=e.rva<a+max(sz,1):
                    if X: xr[n]+=1
                    break
    r['xrel']=dict(xr)
    # shared 16K pages code/write
    P=0x4000
    xp=set();wp=set()
    for n,a,sz,X,W in secs:
        pg=set(range(a//P,(a+max(sz,1)-1)//P+1))
        if X: xp|=pg
        elif W: wp|=pg
    r['shared']=len(xp&wp)
    # x18 count (rough: word scan of exec sections using wine's roles, loads/data-proc only)
    data=pe.__data__; n18=0;xb=0
    for s in pe.sections:
        if not s.Characteristics&0x20000000: continue
        nm=s.Name.rstrip(b'\0')
        if nm==b'.hexpthk': continue
        buf=s.get_data()[:s.Misc_VirtualSize]; xb+=len(buf)
        for i in range(0,len(buf)-3,4):
            w=int.from_bytes(buf[i:i+4],'little')
            if ((w>>5)&31)==18 or ((w>>16)&31)==18 or ((w>>10)&31)==18: 
                t8=w>>24
                if (t8&0x3f) in (0x39,0x3d,0xb9&0x3f,0xf9&0x3f,0x79&0x3f) and ((w>>5)&31)==18: n18+=1
                elif (t8&0x1f) in (0x11,0x0b) and (((w>>5)&31)==18 or ((w>>16)&31)==18): n18+=1
    r['x18']=n18; r['xbytes']=xb
    return r
fs=sys.argv[2:]
with ProcessPoolExecutor(4) as ex: res=list(ex.map(one,fs))
json.dump(res,open(sys.argv[1],'w'))
