import sys,struct,subprocess,pefile
dll,dy=sys.argv[1:3]
pe=pefile.PE(dll); oh=pe.OPTIONAL_HEADER
img=bytearray(oh.SizeOfImage); img[:oh.SizeOfHeaders]=pe.__data__[:oh.SizeOfHeaders]
for s in pe.sections:
    raw=s.get_data()[:min(s.SizeOfRawData,s.Misc_VirtualSize or s.SizeOfRawData)]; img[s.VirtualAddress:s.VirtualAddress+len(raw)]=raw
data=open(dy,'rb').read()
# parse LC_SEGMENT_64
ncmds=struct.unpack_from('<I',data,16)[0]; off=32; vm={}
segs=[]
for _ in range(ncmds):
    cmd,sz=struct.unpack_from('<II',data,off)
    if cmd==0x19:
        name=data[off+8:off+24].rstrip(b'\0').decode(); va,vs,fo,fs=struct.unpack_from('<QQQQ',data,off+24); segs.append((name,va,vs,fo,fs))
    off+=sz
mem=bytearray(max(va+vs for _,va,vs,_,_ in segs))
for n,va,vs,fo,fs in segs: mem[va:va+fs]=data[fo:fo+fs]
base=int([l for l in subprocess.check_output([next(c for c in ['llvm-nm']+[f'llvm-nm-{v}' for v in range(25,15,-1)] if __import__('shutil').which(c)),dy],text=True).splitlines() if l.endswith('_madeira_pe_image')][0].split()[0],16)
got=mem[base:base+oh.SizeOfImage]
diff=[i for i in range(0,oh.SizeOfImage,4) if got[i:i+4]!=img[i:i+4]]
bad=0
nadr=0
for i in diff:
    w=struct.unpack_from('<I',got,i)[0]
    o=struct.unpack_from('<I',img,i)[0]
    if (w&0x9F000000)==0x10000000 and (o&0xFF000000)==0x58000000:   # ldr-literal -> adr (code reloc)
        d=(((w>>5)&0x7ffff)<<2)|((w>>29)&3); d=d-(1<<21) if d&(1<<20) else d
        li=(o>>5)&0x7ffff; li=li-(1<<19) if li&(1<<18) else li
        val=struct.unpack_from('<Q',img,i+li*4)[0]-oh.ImageBase
        if i+d!=val or (w&0x1f)!=(o&0x1f): bad+=1
        nadr+=1; continue
    if w>>26!=5: bad+=1; continue
    d=((w&0x3ffffff)^0x2000000)-0x2000000
    t=base+i+d*4
    tw=struct.unpack_from('<5I',mem,t)
    # last word of trampoline must branch back to base+i+4
    k=[j for j in range(5) if tw[j]>>26==5][0]
    bd=((tw[k]&0x3ffffff)^0x2000000)-0x2000000
    if t+k*4+bd*4!=base+i+4: bad+=1
    if any(x==0xD53BD060|r for x in tw for r in range(32))==False: bad+=1
print(f'{len(diff)} words differ from the PE image; {len(diff)-bad-nadr} are correct x18 branches with round-trip trampolines; {nadr} correct ldr->adr; {bad} bad')
