# Podcast Knowledge Card

将播客链接转换为精美的交互式 HTML 知识卡片。

## 功能

- 🎙️ 播客自动转写（DashScope 云端 / 本地 Whisper）
- 📝 分段打标签，按时间切分主题块
- 🎨 生成暗色主题 HTML 知识卡片（内嵌播放器）
- ⏱️ 时间戳可点击跳转播放
- ⌨️ 键盘快捷键（空格播放/暂停，左右箭头±10秒）
- 🔗 卡片索引 + 相关卡片自动关联

## 目录结构

```
├── podcast-transcriber/     # 转写 Skill
│   ├── SKILL.md
│   └── scripts/
│       └── podcast_transcribe.py
├── knowledge-card/          # 卡片生成 Skill
│   ├── SKILL.md
│   └── scripts/
│       ├── generate_card.py
│       ├── card_style.css
│       └── card_player.js
```

## 快速开始

### 1. 转写播客

```bash
# 需要 DASHSCOPE_API_KEY 环境变量（或 fallback 到本地 Whisper）
export DASHSCOPE_API_KEY="your-key"

python3 podcast-transcriber/scripts/podcast_transcribe.py \
  --url "https://www.xiaoyuzhoufm.com/episode/xxx"
```

输出：`transcripts/xxx.txt` + `transcripts/xxx.json`

### 2. 生成知识卡片

```bash
python3 knowledge-card/scripts/generate_card.py \
  --json-path transcripts/xxx.json \
  --title "播客标题" \
  --tags "AI,产品"
```

输出：HTML 卡片 + prompt context 文件 + 索引更新

### 3. AI 提炼填充

将 `_prompt_context.txt` 交给 AI 提炼核心观点，填入卡片占位符区域。

## 环境要求

- Python 3.8+
- `DASHSCOPE_API_KEY`（阿里云 DashScope，推荐）
- 或本地 `openai-whisper` + `ffmpeg`（离线备选）

## 与 OpenClaw 配合使用

两个 skill 设计为 [OpenClaw](https://github.com/openclaw/openclaw) 的 skill，放入 `~/.openclaw/workspace/skills/` 即可被 Agent 自动调用。

## License

MIT
