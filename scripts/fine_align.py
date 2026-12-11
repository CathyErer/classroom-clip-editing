"""候选片段的精细对时：按 0.16 秒静音把一个时间窗切成短句，逐句识别，用来定剪接点和字幕起止。
用法: python3 fine_align.py <工作目录> <音频>:<开始秒>:<结束秒> [...]
剪接点选在两句之间的静音里；字幕起点=这句话的起点（不能提前），终点=这句话的终点。"""
import sys, subprocess, numpy as np, sherpa_onnx
W=sys.argv[1]; M=W+'/sherpa-onnx-whisper-turbo'
rec=sherpa_onnx.OfflineRecognizer.from_whisper(encoder=M+'/turbo-encoder.int8.onnx',decoder=M+'/turbo-decoder.int8.onnx',tokens=M+'/turbo-tokens.txt',num_threads=4,language='en',task='transcribe')
def load(p):
    raw=subprocess.run(['ffmpeg','-v','error','-i',p,'-f','s16le','-ac','1','-ar','16000','-'],capture_output=True).stdout
    return np.frombuffer(raw,np.int16).astype(np.float32)/32768
for spec in sys.argv[2:]:
    p,a,b=spec.rsplit(':',2); a=float(a); b=float(b)
    s=load(p)[int(a*16000):int(b*16000)]; fr=320
    e=np.array([np.sqrt((s[i:i+fr]**2).mean()) for i in range(0,len(s)-fr,fr)]); db=20*np.log10(e+1e-9)
    thr=max(np.percentile(db,20)+8,-45); act=db>thr; segs=[]; i=0
    while i<len(act):
        if act[i]:
            j=i; gap=0; k=i
            while k<len(act) and gap<8:
                if act[k]: j=k; gap=0
                else: gap+=1
                k+=1
            segs.append((i,j+1)); i=k
        else: i+=1
    print(f'== {p} {a}-{b}')
    for (i,j) in segs:
        if j-i<6: continue
        x=s[max(0,i*fr-1600):j*fr+1600]
        t=rec.create_stream(); t.accept_waveform(16000,x); rec.decode_stream(t)
        print(f'{a+i*0.02:7.2f}-{a+j*0.02:7.2f} {db[i:j].mean():6.1f} {t.result.text.strip()}')
