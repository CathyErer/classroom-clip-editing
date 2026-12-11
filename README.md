# classroom-clip-editing 课堂切片剪辑

一个给 AI 编程助手（Claude、Codex 等支持 Agent Skills 的工具）用的 skill：把网课录屏剪成 1–2 分钟的横屏课堂切片短视频。

An agent skill that turns online-class screen recordings (Tencent Meeting / Zoom, interactive courseware + webcams) into 1–2 minute landscape highlight clips with bilingual subtitles, title cards, transitions, background music and cover images.

## 它做什么
- 看完一节课的所有录屏片段，语音转文字，挑出逻辑连贯、有师生互动、课件在动的片段
- 中英双语字幕、课件标题卡、画面动作提示、可选的贴纸配图
- 圆形展开转场、交叉淡化、代码合成的配乐（人声出现时自动让位）
- 导出成片（1920×1080）和横版 16:9、竖版 3:4 两张封面

## 安装
- **Claude**：把整个文件夹打包成 zip，在设置的 Skills 里上传；Claude Code 则放到 `~/.claude/skills/classroom-clip-editing/`。
- **其他工具**：放到该工具的 skills 目录，或让它先读 `SKILL.md`。

## 使用
对 AI 说：“剪一下这个文件夹里的课堂录屏，做成课堂切片”，并告诉它录屏在哪个文件夹。完整规则见 [SKILL.md](SKILL.md)。

## 环境
- ffmpeg、Python 3、Pillow、numpy
- 语音识别用 [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx) 的 Whisper turbo 模型，`scripts/setup_asr.sh` 会下载（约 1.2GB）
- 中文字体：Linux 需要 Noto Sans CJK；macOS、Windows 用系统自带黑体

## 目录
```
SKILL.md                      剪辑规则和工作流程
scripts/                      看素材、转文字、对时、配乐、合成、封面
references/plan-example.json  一条成片的完整 plan 示例
```

## 发布前请注意
课堂录屏里有未成年人。公开发布成片前，请确认每位学生的家长都同意露脸和发布。

## License
MIT © Cathy，见 [LICENSE](LICENSE)。
