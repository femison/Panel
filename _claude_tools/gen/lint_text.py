import re,glob,struct,sys
import os as _os
G=_os.path.dirname(_os.path.abspath(__file__)); TOOLS=_os.path.dirname(G)
sys.path.insert(0,G)
from build_ui import text_w
OUT=_os.path.join(TOOLS,'out','HMI','Frame','Basic')
data=open(_os.path.join(TOOLS,'test','ui_dump.bin'),'rb').read()
N=3750; snaps=[struct.unpack('<%dH'%N,data[i:i+N*2]) for i in range(0,len(data),N*2)]
names={}
bad=0
for f in glob.glob(OUT+'/7e2b9c41*.wcfg')+[OUT+'/1a463a6a-f7a4-48b9-b0da-4e7ebe52c4f3.wcfg',OUT+'/fde68d36-47cf-4442-a085-f99dde74368a.wcfg',OUT+'/278fa856-2017-4bda-b204-5066ec53d2bb.wcfg',OUT+'/01d9baca-dc94-4986-9981-d4db7b57f0e9.wcfg',OUT+'/c4b65ba5-d42f-4ca4-9c04-fb0926f2c57f.wcfg']:
    s=open(f,encoding='utf-8').read()
    wn=re.search(r'<WindowName>([^<]*)',s) or re.search(r'<Name>([^<]*)</Name>',s)
    for g in re.findall(r'<GraphicsBase i:type="NumericCharInfo">(.*?)</GraphicsBase>',s,re.S):
        if '<OperationAttrib>CharDisplay' not in g: continue
        w=int(re.search(r'<Width>(\d+)</Width>',g).group(1)); x=int(re.search(r'<X>(\d+)</X>',g).group(1))
        sz=int(re.search(r'<FontSize>(\d+)</FontSize>',g).group(1))
        a=int(re.search(r'<ReadAddress>.*?<MainAddress>(\d+)</MainAddress>',g,re.S).group(1))
        n=int(re.search(r'<CharCount>(\d+)</CharCount>',g).group(1))
        if not 3000<=a<3000+N: continue
        o=a-3000; worst=(0,'')
        for sn in snaps:
            t=''.join(chr(c) for c in sn[o:o+n]).split('\0')[0]
            tw=text_w(t,sz)
            if tw>worst[0]: worst=(tw,t)
        print("%-12s LW%d w=%d sz=%d est=%d %r"%(f.split("/")[-1][:12],a,w,sz,worst[0],worst[1][:50])) if worst[0]>0.85*w else None
        if worst[0] > w-2:
            bad+=1; print('%-40s LW%d w=%d sz=%d est=%d  %r'%(f.split('/')[-1][:12],a,w,sz,worst[0],worst[1]))
print('overflows:',bad)
