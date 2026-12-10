import pefile,sys
p=pefile.PE(sys.argv[1]); oh=p.OPTIONAL_HEADER
img=bytearray(oh.SizeOfImage); img[:oh.SizeOfHeaders]=p.__data__[:oh.SizeOfHeaders]
for s in p.sections:
    raw=s.get_data()[:min(s.SizeOfRawData,s.Misc_VirtualSize or s.SizeOfRawData)]; img[s.VirtualAddress:s.VirtualAddress+len(raw)]=raw
open(sys.argv[2],'wb').write(img)
o=oh
print('%s %x %x %x %x' % (sys.argv[3], p.FILE_HEADER.TimeDateStamp, o.SizeOfImage, o.CheckSum, o.AddressOfEntryPoint))
