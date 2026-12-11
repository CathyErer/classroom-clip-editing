"""整段录屏转文字（带时间戳）。先用 ffmpeg 把音频抽成 16k 单声道 mp3，再跑这个。
用法: python3 transcribe.py <工作目录> <音频文件> [更多音频...]
输出: 每行 "开始-结束  平均dB  文字"，并存 <音频>.json
注意: 孩子声音小、口音重，识别只是线索；学生的话要结合"正在讲话"标签和上下文判断，拿不准的列出来请老师确认。"""
import sys, os, json, subprocess, numpy as np, sherpa_onnx
W=sys.argv[1]; M=W+'/sherpa-onnx-whisper-turbo'
rec=sherpa_onnx.OfflineRecognizer.from_whisper(encoder=M+'/turbo-encoder.int8.onnx',decoder=M+'/turbo-decoder.int8.onnx',tokens=M+'/turbo-tokens.txt',num_threads=4,language='en',task='transcribe')
def load(p):
    raw=subprocess.run(['ffmpeg','-v','error','-i',p,'-f','s16le','-ac','1','-ar','16000','-'],capture_output=True).stdout
    return np.frombuffer(raw,np.int16).astype(np.float32)/32768
for path in sys.argv[2:]:
    s=load(path)
    c=sherpa_onnx.VadModelConfig(); c.silero_vad.model=W+'/silero_vad.onnx'; c.silero_vad.min_silence_duration=0.35
    c.silero_vad.min_speech_duration=0.2; c.silero_vad.max_speech_duration=12; c.silero_vad.threshold=0.35; c.sample_rate=16000
    vad=sherpa_onnx.VoiceActivityDetector(c,buffer_size_in_seconds=300); ws=c.silero_vad.window_size; res=[]
    def drain():
        while not vad.empty():
            seg=vad.front; st=seg.start/16000; x=np.array(seg.samples); vad.pop()
            t=rec.create_stream(); t.accept_waveform(16000,x); rec.decode_stream(t)
            db=20*np.log10(np.sqrt((x**2).mean())+1e-9)
            res.append(dict(s=round(st,2),e=round(st+len(x)/16000,2),db=round(float(db),1),t=t.result.text.strip()))
    for i in range(0,len(s)-ws,ws):
        vad.accept_waveform(s[i:i+ws]); drain()
    vad.flush(); drain()
    json.dump(res,open(path+'.json','w'),ensure_ascii=False,indent=0)
    print('===',path)
    for r in res: print(f"{r['s']:7.2f}-{r['e']:7.2f} {r['db']:6.1f} {r['t']}")
