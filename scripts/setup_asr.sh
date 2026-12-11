#!/bin/bash
# 装语音识别（在能跑 ffmpeg 的那台机器上跑一次）。模型从 GitHub releases 下载（不依赖 huggingface）。
# 用法: bash setup_asr.sh <工作目录>     工作目录需要约 1.2GB 空间
set -e
W="${1:-$HOME/work}"; mkdir -p "$W"; cd "$W"
pip install -q --break-system-packages sherpa-onnx numpy 2>&1 | tail -1
B=https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models
[ -f silero_vad.onnx ] || curl -sL -o silero_vad.onnx $B/silero_vad.onnx
if [ ! -d sherpa-onnx-whisper-turbo ]; then
  curl -sL -o t.tar.bz2 $B/sherpa-onnx-whisper-turbo.tar.bz2 && tar xjf t.tar.bz2 && rm t.tar.bz2
  rm -f sherpa-onnx-whisper-turbo/turbo-encoder.onnx sherpa-onnx-whisper-turbo/turbo-decoder.onnx   # 只留 int8，省空间
fi
ls sherpa-onnx-whisper-turbo; echo "ASR ready in $W"
