"""按 plan.json 合成课堂切片成片（1920x1080，30fps）。
用法: python3 build.py plan.json            （当前目录要有 music.wav、chime.wav：先跑 music.py <总时长+1>）
输出: plan["out"]（默认 out.mp4），叠加层 PNG 在 ov/。
需要: ffmpeg、Pillow、Noto Sans CJK 字体。

plan.json 结构（时间一律是成片时间，秒）——见 references/plan-example.json：
  segments : [{"file": 片段.mov(1800x900, media_tools.sh 的 cut 切的), "join": "circle"|"fade"}]
             join 写在第 2 段起：换课件用 "circle"(0.45s 圆形展开+提示音)，同一课件内用 "fade"(0.2s 交叉淡化)
  book     : 左下角小标签（书名/课件名）
  cover    : ["英语原版阅读","互动课堂"]  封面两行字，压在开头 1.8 秒
  cards    : [[开始, 结束, "课件名", "一个问题"]]   课件标题卡，浮在画面中间约 2 秒
  hints    : [[开始, 结束, "中文动作提示"]]         画面中间偏上，不带 emoji
  subs     : [[开始, 结束, "English", "中文"]]      英文可为 ""（孩子说中文时只出中文一行）
  stickers : [[开始, 结束, "配图.png 或 .gif", x, y, 宽]]  可选。配图/动图贴纸（透明底），x,y 是它左上角在 1920x1080 成片里的位置，
             宽是显示宽度（高按比例）。GIF 会循环播放。0.2 秒淡入淡出。画框范围是 x 60–1860、y 34–934。
成片时间换算: 第 1 段从 0 开始；第 n 段起点 = 前一段起点 + 前一段时长 - 本段转场时长(circle 0.45 / fade 0.2)。
            成片时间 = 源时间 - 该段切片起点 + 该段在成片里的起点。脚本会打印每段起点供核对。
"""
import subprocess, os, sys, json
from PIL import Image, ImageDraw, ImageFont, ImageFilter
plan=json.load(open(sys.argv[1])); OUT=plan.get('out','out.mp4')
W,H=1920,1080; FX,FY,FW,FH=60,34,1800,900
# 字体：(路径, 简体所在的 index)。Linux 用 Noto，macOS、Windows 自动退到系统自带的黑体。plan 里可用 "font_bold"/"font_black": [路径, index] 指定。
def pick(key,cands):
    if key in plan: return tuple(plan[key])
    for c in cands:
        if os.path.exists(c[0]): return c
    raise SystemExit('找不到中文字体，请在 plan.json 里写 font_bold / font_black')
BOLD=pick('font_bold',[("/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",2),("/System/Library/Fonts/Hiragino Sans GB.ttc",2),("/System/Library/Fonts/STHeiti Medium.ttc",0),("C:/Windows/Fonts/msyhbd.ttc",0)])
BLACK=pick('font_black',[("/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc",2),("/System/Library/Fonts/Hiragino Sans GB.ttc",2),("/System/Library/Fonts/STHeiti Medium.ttc",0),("C:/Windows/Fonts/msyhbd.ttc",0)])
def font(p,s): return ImageFont.truetype(p[0],s,index=p[1])
os.makedirs('ov',exist_ok=True)
CREAM=(255,244,220); DOT=(255,226,170); INK=(62,48,40); ORANGE=(255,150,60); NAVY=(28,36,84)
def dur(f): return float(subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',f],capture_output=True,text=True).stdout)
def text_w(dr,t,f): b=dr.textbbox((0,0),t,font=f); return b[2]-b[0]

# ---- 画框：奶油色波点 + 白色圆角框（中间挖空） ----
bg=Image.new('RGBA',(W,H),CREAM+(255,)); d=ImageDraw.Draw(bg)
for r,y in enumerate(range(-20,H+40,56)):
    for x in range(-20+(28 if r%2 else 0),W+40,56): d.ellipse([x-9,y-9,x+9,y+9],fill=DOT+(255,))
sh=Image.new('RGBA',(W,H),(0,0,0,0)); ImageDraw.Draw(sh).rounded_rectangle([FX-12,FY-6,FX+FW+12,FY+FH+18],radius=40,fill=(120,80,30,90))
bg=Image.alpha_composite(bg,sh.filter(ImageFilter.GaussianBlur(10))); d=ImageDraw.Draw(bg)
d.rounded_rectangle([FX-12,FY-12,FX+FW+12,FY+FH+12],radius=40,fill=(255,255,255,255))
mask=Image.new('L',(W*2,H*2),0); ImageDraw.Draw(mask).rounded_rectangle([FX*2,FY*2,(FX+FW)*2,(FY+FH)*2],radius=56,fill=255)
mask=mask.resize((W,H),Image.LANCZOS); a=bg.split()[3]; bg.putalpha(Image.composite(Image.new('L',(W,H),0),a,mask)); bg.save('ov/frame.png')

def shadow(im,box,r,alpha=115,blur=7):
    s=Image.new('RGBA',(W,H),(0,0,0,0)); ImageDraw.Draw(s).rounded_rectangle(box,radius=r,fill=(0,0,0,alpha)); return Image.alpha_composite(im,s.filter(ImageFilter.GaussianBlur(blur)))
def sub(name,en,zh):   # 字幕在画框下方的奶油色条上：英文在上，中文小号在下，白字黑边
    im=Image.new('RGBA',(W,H),(0,0,0,0)); dr=ImageDraw.Draw(im); y=950
    if en:
        f=font(BOLD,46)
        while text_w(dr,en,f)>1700: f=font(BOLD,f.size-2)
        dr.text((W/2,y+28),en,font=f,fill=(255,255,255),anchor='mm',stroke_width=3,stroke_fill=(20,20,20)); y+=62
    else: y+=20
    dr.text((W/2,y+22),zh,font=font(BOLD,34 if en else 44),fill=(255,255,255),anchor='mm',stroke_width=3,stroke_fill=(20,20,20)); im.save(f'ov/{name}.png')
def hint(name,t):
    im=Image.new('RGBA',(W,H),(0,0,0,0)); dr=ImageDraw.Draw(im); f=font(BLACK,44); w=text_w(dr,t,f); x0=W/2-w/2-40; y0=FY+86
    im=shadow(im,[x0,y0+6,x0+w+80,y0+88],44); dr=ImageDraw.Draw(im)
    dr.rounded_rectangle([x0,y0,x0+w+80,y0+82],radius=41,fill=(255,250,235,245),outline=ORANGE+(255,),width=5)
    dr.text((W/2,y0+39),t,font=f,fill=INK,anchor='mm'); im.save(f'ov/{name}.png')
def card(name,top,bottom):
    im=Image.new('RGBA',(W,H),(0,0,0,0)); dr=ImageDraw.Draw(im); f1=font(BOLD,40); f2=font(BLACK,60)
    w=max(text_w(dr,top,f1),text_w(dr,bottom,f2))+110; x0=W/2-w/2; y0=FY+FH/2-95
    im=shadow(im,[x0,y0+8,x0+w,y0+198],40,120,8); dr=ImageDraw.Draw(im)
    dr.rounded_rectangle([x0,y0,x0+w,y0+190],radius=40,fill=(255,250,235,248),outline=ORANGE+(255,),width=6)
    dr.text((W/2,y0+52),top,font=f1,fill=ORANGE,anchor='mm'); dr.text((W/2,y0+124),bottom,font=f2,fill=INK,anchor='mm'); im.save(f'ov/{name}.png')
def cover(l1,l2,book):   # 整块宽 780，落在中间 3:4 区域（约 810px）以内
    im=Image.new('RGBA',(W,H),(0,0,0,0)); w=780; x0=W/2-w/2; y0=FY+FH/2-190; h=380
    im=shadow(im,[x0,y0+10,x0+w,y0+h+10],48,130,10); dr=ImageDraw.Draw(im)
    dr.rounded_rectangle([x0,y0,x0+w,y0+h],radius=48,fill=(255,250,235,250),outline=ORANGE+(255,),width=8)
    f=font(BLACK,96)
    while text_w(dr,l1,f)>w-90: f=font(BLACK,f.size-4)
    dr.text((W/2,y0+92),l1,font=f,fill=INK,anchor='mm'); dr.text((W/2,y0+212),l2,font=font(BLACK,104),fill=ORANGE,anchor='mm')
    f=font(BOLD,36)
    while text_w(dr,book,f)>w-140: f=font(BOLD,f.size-2)
    tw=text_w(dr,book,f); dr.rounded_rectangle([W/2-tw/2-28,y0+290,W/2+tw/2+28,y0+348],radius=29,fill=NAVY)
    dr.text((W/2,y0+317),book,font=f,fill=(255,236,170),anchor='mm'); im.save('ov/cover.png')
def tag(book):
    im=Image.new('RGBA',(W,H),(0,0,0,0)); dr=ImageDraw.Draw(im); f=font(BOLD,28); tw=text_w(dr,book,f)
    dr.rounded_rectangle([FX+18,FY+FH-64,FX+18+tw+40,FY+FH-16],radius=24,fill=(255,250,235,235),outline=ORANGE+(255,),width=3)
    dr.text((FX+38,FY+FH-41),book,font=f,fill=INK,anchor='lm'); im.save('ov/tag.png')

# ---- 时间线 ----
segs=plan['segments']; JD={'circle':0.45,'fade':0.2}; starts=[0.0]; durs=[dur(s['file']) for s in segs]
for i in range(1,len(segs)): starts.append(starts[-1]+durs[i-1]-JD[segs[i].get('join','fade')])
END=round(starts[-1]+durs[-1]-0.02,2)
for s,st,du in zip(segs,starts,durs): print(f"{s['file']}: 成片 {st:.2f} 起, 时长 {du:.2f}")
print('总时长',END)
subs=plan.get('subs',[]); hints=plan.get('hints',[]); cards=plan.get('cards',[])
for x,y in zip(subs,subs[1:]): assert x[1]<=y[0], f'字幕重叠: {x} / {y}'
for x in subs+hints+cards: assert x[1]<=END+0.01, f'超出成片: {x}'
book=plan['book']; cover(plan['cover'][0],plan['cover'][1],book); tag(book)
ovs=[('ov/tag.png',2.0,END,0.3),('ov/cover.png',0,1.8,0.3)]
for i,(a,b,t1,t2) in enumerate(cards): card(f'card{i}',t1,t2); ovs.append((f'ov/card{i}.png',a,b,0.25))
for i,(a,b,t) in enumerate(hints): hint(f'hint{i}',t); ovs.append((f'ov/hint{i}.png',a,b,0.2))
for i,(a,b,en,zh) in enumerate(subs): sub(f'sub{i}',en,zh); ovs.append((f'ov/sub{i}.png',a,b,0))   # 字幕不淡入：和说话同步

inp=[]; fc=[]
for s in segs: inp+=['-i',s['file']]
n=len(segs); lv='0:v'; la='0:a'; chimes=[]
for i in range(1,n):
    j=segs[i].get('join','fade'); tr='circleopen' if j=='circle' else 'fade'
    fc.append(f"[{lv}][{i}:v]xfade=transition={tr}:duration={JD[j]}:offset={starts[i]:.3f}[xv{i}]"); lv=f'xv{i}'
    fc.append(f"[{la}][{i}:a]acrossfade=d={JD[j]}:c1=tri:c2=tri[xa{i}]"); la=f'xa{i}'
    if j=='circle': chimes.append(starts[i])
inp+=['-loop','1','-framerate','30','-t',str(END),'-i','ov/frame.png']; k=n+1
fc+=[f"[{lv}]pad={W}:{H}:{FX}:{FY}:color=0xFFF4DC[p0]",f"[p0][{n}:v]overlay=0:0[v0]"]; last='v0'
for m,(fn,a,b,fd) in enumerate(ovs):
    inp+=['-loop','1','-framerate','30','-t',f'{b-a+0.05:.3f}','-i',fn]
    fi=f"fade=t=in:st=0:d={fd}:alpha=1," if (fd>0 and a>0) else ""
    fo=f"fade=t=out:st={b-a-fd:.3f}:d={fd}:alpha=1," if fd>0 else ""
    fc.append(f"[{k}:v]format=rgba,{fi}{fo}setpts=PTS+{a}/TB[o{m}]")
    fc.append(f"[{last}][o{m}]overlay=0:0:enable='between(t,{a},{b})':eof_action=pass[v{m+1}]"); last=f'v{m+1}'; k+=1
# ---- 配图贴纸（图片/动图） ----
for m,(a,b,fn,x,y,w) in enumerate(plan.get('stickers',[])):
    assert os.path.exists(fn), f'找不到配图 {fn}'; assert b<=END+0.01
    gif=fn.lower().endswith('.gif')
    inp+=(['-ignore_loop','0'] if gif else ['-loop','1','-framerate','30'])+['-t',f'{b-a+0.05:.3f}','-i',fn]
    fi="fade=t=in:st=0:d=0.2:alpha=1," if a>0 else ""
    fc.append(f"[{k}:v]fps=30,scale={w}:-1:flags=lanczos,format=rgba,{fi}fade=t=out:st={b-a-0.2:.3f}:d=0.2:alpha=1,setpts=PTS-STARTPTS+{a}/TB[s{m}]")
    fc.append(f"[{last}][s{m}]overlay={x}:{y}:enable='between(t,{a},{b})':eof_action=pass[vs{m}]"); last=f'vs{m}'; k+=1
# ---- 声音：人声动态平衡 + -15 LUFS；配乐压低并随人声自动让位；不加任何循环环境音 ----
inp+=['-i','music.wav']; mi=k; k+=1
fc+=[f"[{la}]highpass=f=90,afftdn=nr=8:nf=-40,dynaudnorm=f=200:g=11:m=12:p=0.9,loudnorm=I=-15:TP=-1.5:LRA=7,aresample=48000,asplit[sp][sc]",
     f"[{mi}:a]volume=0.20[mu0]","[mu0][sc]sidechaincompress=threshold=0.03:ratio=4:attack=30:release=500[mu]"]
mix=['[sp]','[mu]']
for c,t in enumerate(chimes):
    inp+=['-i','chime.wav']; fc.append(f"[{k}:a]adelay={int(t*1000)}:all=1,volume=0.35[ch{c}]"); mix.append(f'[ch{c}]'); k+=1
fc.append(f"{''.join(mix)}amix=inputs={len(mix)}:normalize=0:duration=first,alimiter=limit=0.89,afade=t=out:st={END-0.6}:d=0.6[aout]")
subprocess.run(['ffmpeg','-v','error','-y']+inp+['-filter_complex',';'.join(fc),'-map',f'[{last}]','-map','[aout]','-t',str(END),'-r','30',
    '-c:v','libx264','-preset','medium','-crf','18','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-movflags','+faststart',OUT],check=True)
print('done',OUT)
