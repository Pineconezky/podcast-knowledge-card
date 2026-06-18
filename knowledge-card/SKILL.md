---
name: knowledge-card
description: |
  将播客链接或博客/文章链接转换为带时间戳的 HTML 知识卡片。
  播客场景：自动转写 → 分段打标签 → AI提炼 → 生成可交互HTML卡片（内嵌播放器，时间戳可点击跳转）。
  文章场景：抓取内容 → AI提炼 → 生成知识卡片。
  触发条件：用户发送播客链接、文章URL并要求总结/提炼/做卡片/做笔记时使用。
---

# Knowledge Card Skill

将播客/文章内容浓缩为结构化、可交互的 HTML 知识卡片。

## 工作流程

### 播客场景（完整链路）

```
播客链接 → 转写(带时间戳) → 分段打标签 → AI提炼 → HTML卡片(嵌播放器)
```

**Step 1: 转写**
```bash
python3 skills/podcast-transcriber/scripts/podcast_transcribe.py \
  --url "https://www.xiaoyuzhoufm.com/episode/xxx"
```
输出：`transcripts/xxx.txt`（纯文本）+ `transcripts/xxx.json`（带时间戳）

**Step 2: 生成卡片骨架 + prompt context**
```bash
python3 skills/knowledge-card/scripts/generate_card.py \
  --json-path transcripts/xxx.json \
  --title "播客标题" \
  --tags "标签1,标签2"
```
输出：
- `output/cards/xxx.html` — 带播放器的 HTML 卡片（含转写内容+占位符）
- `output/cards/xxx_prompt_context.txt` — 分段标记的提炼上下文
- `output/cards/index.json` — 更新索引

**Step 3: AI 提炼填充**
读取 `_prompt_context.txt`，基于分段标签做全文提炼，然后将结果填入 HTML 卡片的占位符区域：
- 一句话总结
- 核心观点（每条带时间戳锚点）
- 关键概念表格
- 可执行要点

### 文章场景

1. 用 `web_fetch` 抓取 URL 内容
2. 直接提炼核心信息
3. 输出 Markdown 格式知识卡片（无播放器）

## 提炼原则

1. **分段感知** — 基于时间分段标签，确保每个主题块都被覆盖，不丢后半段
2. **观点优先于事实** — 提取独特见解，而非常识
3. **可执行优先于理论** — 优先提取"怎么做"
4. **保留原文精华** — 金句用原文
5. **时间锚定** — 每个核心观点标注对应时间戳，格式 `[MM:SS]`
6. **标注不确定性** — 论证薄弱时指出

## HTML 卡片特性

- 暗色主题，紫色调
- 顶部嵌入 `<audio>` 播放器（音频直链）
- 时间戳可点击，点击跳转到对应位置播放
- 键盘快捷键：空格暂停/播放，左右箭头前后跳10秒
- 响应式布局，移动端友好
- 底部自动显示"相关卡片"（基于标签匹配 index.json）

## 卡片索引与关联

- 每张卡片生成时自动更新 `output/cards/index.json`
- 索引存储：`{title, file, tags, date, source_url}`
- 新卡片与已有卡片按标签匹配，自动在底部生成"相关卡片"链接
- 最多显示5张相关卡片

## 异常处理

- 转写失败 → 检查 DASHSCOPE_API_KEY 是否配置，音频链接是否可访问
- 音频链接提取失败 → 建议用户手动提供 `--audio-url`
- 内容太短（<200字）→ 直接给一句话总结，不做完整卡片
- 付费墙/登录墙 → 告知用户内容受限，基于能抓到的部分生成

## 文件结构

```
skills/
├── knowledge-card/
│   ├── SKILL.md          # 本文件
│   └── scripts/
│       └── generate_card.py   # 卡片生成脚本
├── podcast-transcriber/
│   ├── SKILL.md
│   ├── scripts/
│   │   └── podcast_transcribe.py  # 转写脚本
│   └── transcripts/       # 转写输出目录
output/
└── cards/                 # 卡片输出目录
    ├── index.json         # 卡片索引
    ├── xxx.html           # HTML 卡片
    └── xxx_prompt_context.txt  # 提炼用上下文
```
