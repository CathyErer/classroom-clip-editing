"""导出两张封面图。先跑完 build.py（要用它生成的 ov/cover.png 和成片）。
用法: python3 cover.py <成片.mp4> <上图取帧秒> <下图取帧秒>
输出: cover_16x9.jpg（成片 0.5 秒那一帧，横版封面）、cover_3x4.jpg（两张课件画面 + 同一块标题，竖版封面）
取帧选画面最好看、看得到孩子的两个时刻（最好来自不同课件）。"""
import sys, subprocess
from PIL import Image, ImageDraw
mp4,t1,t2=sys.argv[1],sys.argv[2],sys.argv[3]
def grab(t,fn): subprocess.run(['ffmpeg','-v','error','-y','-ss',str(t),'-i',mp4,'-frames:v','1',fn],check=True)
grab(0.5,'_c0.png'); grab(t1,'_c1.png'); grab(t2,'_c2.png')
Image.open('_c0.png').convert('RGB').save('cover_16x9.jpg',quality=93)
W,H=1080,1440; im=Image.new('RGB',(W,H),(255,244,220)); d=ImageDraw.Draw(im)
for r,y in enumerate(range(-20,H+40,56)):
    for x in range(-20+(28 if r%2 else 0),W+40,56): d.ellipse([x-9,y-9,x+9,y+9],fill=(255,226,170))
def shot(fn,y):
    f=Image.open(fn).convert('RGB').crop((60,34,1860,934)).resize((1000,500),Image.LANCZOS)
    m=Image.new('L',(1000,500),0); ImageDraw.Draw(m).rounded_rectangle([0,0,999,499],radius=28,fill=255)
    b=Image.new('RGB',(1016,516),(255,255,255)); mb=Image.new('L',(1016,516),0); ImageDraw.Draw(mb).rounded_rectangle([0,0,1015,515],radius=34,fill=255)
    im.paste(b,(32,y-8),mb); im.paste(f,(40,y),m)
shot('_c1.png',60); shot('_c2.png',880)
cov=Image.open('ov/cover.png'); c=cov.crop((960-410,34+450-210,960+410,34+450+215)); im.paste(c,(W//2-410,720-212),c)
im.save('cover_3x4.jpg',quality=93); print('ok')
