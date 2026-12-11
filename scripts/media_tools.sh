#!/bin/bash
# 看素材和切片段用的几条 ffmpeg 命令。录屏是 4K 60fps，直接整段解码很慢：一律用 -ss 放在 -i 前面定位。
# source 这个文件后调用函数。

# 抽音频给语音识别:  audio <录屏> <输出.mp3>
audio(){ ffmpeg -v error -y -i "$1" -vn -ac 1 -ar 16000 -c:a libmp3lame -b:a 48k "$2"; }

# 缩略图总览（每 6 秒一张，带时间）:  sheet <录屏> <输出.jpg> <临时目录>
sheet(){ local d; d=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$1" | cut -d. -f1); mkdir -p "$3"
  for t in $(seq 1 6 "$d"); do ffmpeg -v error -y -ss $t -i "$1" -frames:v 1 -vf "scale=640:-2,drawtext=text='${t}s':x=6:y=6:fontsize=24:fontcolor=yellow:box=1:boxcolor=black@0.6" -q:v 5 "$3/$(printf %04d $t).jpg" </dev/null; done
  ffmpeg -v error -y -pattern_type glob -i "$3/*.jpg" -vf tile=5x6 -frames:v 1 -q:v 4 "$2"; }

# "正在讲话：XXX" 标签条（每秒 4 张，带时间）:  labels <录屏> <开始秒> <时长秒(整数)> <输出.jpg> <裁剪x:y> [裁剪高=70]
# 先导出一帧全图找到标签位置。3644 宽的课件分享画面，标签约在 3100:170；宫格视图（3804 宽）约在 3260:145。
labels(){ ffmpeg -v error -y -ss $2 -t $3 -i "$1" -vf "fps=4,crop=500:${6:-70}:$5,scale=400:-2,drawtext=text='%{eif\:($2*4+n)/4\:d}.%{eif\:mod(n\,4)*25\:d\:2}':x=2:y=2:fontsize=18:fontcolor=yellow:box=1:boxcolor=black,tile=4x$3" -frames:v 1 -q:v 3 "$4"; }
# 标签有约 0.5–1 秒延迟，而且会多挂一会儿，要和语音时间对着看。

# 切一个片段成 1800x900 中间文件:  cut <录屏> <开始秒> <时长秒> <输出.mov>
cut(){ ffmpeg -v error -y -ss $2 -t $3 -i "$1" -vf "fps=30,scale=1800:900:force_original_aspect_ratio=increase:flags=lanczos,crop=1800:900" -c:v libx264 -preset veryfast -crf 14 -pix_fmt yuv420p -c:a pcm_s16le -ar 48000 -ac 2 "$4"; }
