---
name: podcast-transcriber
description: 将播客链接（小宇宙等）转为文字稿。自动提取音频直链，支持 DashScope 云端转写或本地 Whisper 转写。
---

# Podcast Transcriber

## 功能
- 输入小宇宙播客链接 → 自动提取音频 URL → 转写为中文文字稿

## 使用方式

```bash
# 完整流程：从播客链接到文字稿
python3 scripts/podcast_transcribe.py --url "https://www.xiaoyuzhoufm.com/episode/xxx"

# 如果已有音频直链
python3 scripts/podcast_transcribe.py --audio-url "https://media.xyzcdn.net/xxx.mp3"

# 指定输出路径
python3 scripts/podcast_transcribe.py --url "https://www.xiaoyuzhoufm.com/episode/xxx" --output /path/to/output.txt
```

## 环境变量

- `DASHSCOPE_API_KEY` — 配置后使用阿里云 DashScope 转写（更快更准）
- 未配置时 fallback 到本地 whisper（需要 `pip install openai-whisper`）

## 转写引擎优先级
1. DashScope paraformer-v2（有 key 时，云端，快，准）
2. 本地 whisper medium 模型（无 key 时，离线，较慢但可用）

## 输出
- 纯文本文字稿，简体中文，带段落分隔
- 默认保存到 `./transcripts/` 目录
