#!/usr/bin/env python3
"""generate_card.py - Knowledge Card HTML Generator"""

import argparse, json, os
from datetime import datetime
from pathlib import Path

DEFAULT_OUTPUT_DIR = "/Users/zhaikeyu/.openclaw/workspace-taizi/output/cards/"
INDEX_FILE = "index.json"
SEGMENT_DURATION_MIN = 4
_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))


def get_css():
    """Return CSS from adjacent file."""
    p = os.path.join(_SCRIPT_DIR, "card_style.css")
    if os.path.exists(p):
        with open(p, "r", encoding="utf-8") as f:
            return f.read()
    return ""


def get_js():
    """Return JS from adjacent file."""
    p = os.path.join(_SCRIPT_DIR, "card_player.js")
    if os.path.exists(p):
        with open(p, "r", encoding="utf-8") as f:
            return f.read()
    return ""


def parse_args():
    parser = argparse.ArgumentParser(description="Generate HTML knowledge card")
    parser.add_argument("--json-path", required=True)
    parser.add_argument("--title", required=True)
    parser.add_argument("--output", default=DEFAULT_OUTPUT_DIR)
    parser.add_argument("--tags", default="")
    return parser.parse_args()


def load_transcript(json_path):
    with open(json_path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def segment_by_time(segments, duration_min=SEGMENT_DURATION_MIN):
    if not segments:
        return []
    duration_sec = duration_min * 60
    blocks = []
    current_block = {
        "block_index": 0,
        "start_s": segments[0].get("start_s", 0),
        "segments": []
    }
    for seg in segments:
        seg_start = seg.get("start_s", 0)
        block_start = current_block["start_s"]
        if seg_start - block_start >= duration_sec and current_block["segments"]:
            current_block["end_s"] = current_block["segments"][-1].get("end_s", seg_start)
            blocks.append(current_block)
            current_block = {
                "block_index": len(blocks),
                "start_s": seg_start,
                "segments": []
            }
        current_block["segments"].append(seg)
    if current_block["segments"]:
        current_block["end_s"] = current_block["segments"][-1].get("end_s", 0)
        blocks.append(current_block)
    return blocks


def format_ts(seconds):
    seconds = int(seconds)
    if seconds >= 3600:
        h = seconds // 3600
        m = (seconds % 3600) // 60
        s = seconds % 60
        return f"{h:02d}:{m:02d}:{s:02d}"
    m = seconds // 60
    s = seconds % 60
    return f"{m:02d}:{s:02d}"


def generate_prompt_context(title, blocks, tags):
    lines = []
    lines.append("# \u64ad\u5ba2\u5185\u5bb9\u6458\u8981\u51c6\u5907")
    lines.append("")
    lines.append(f"**\u6807\u9898**: {title}")
    if tags:
        lines.append(f"**\u6807\u7b7e**: {', '.join(tags)}")
    lines.append(f"**\u4e3b\u9898\u5757\u6570**: {len(blocks)}")
    lines.append("")
    lines.append("---")
    lines.append("")
    for block in blocks:
        st = format_ts(block["start_s"])
        et = format_ts(block["end_s"])
        idx = block["block_index"] + 1
        lines.append(f"## 主题块 {idx} [{st} - {et}]")
        lines.append("")
        for seg in block["segments"]:
            ts = format_ts(seg.get("start_s", 0))
            text = seg.get("text", "")
            lines.append(f"[{ts}] {text}")
        lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("\u8bf7\u63d0\u70bc: 1.\u603b\u7ed3 2.\u89c2\u70b9 3.\u6982\u5ff5\u8868 4.\u8981\u70b9 5.\u6807\u7b7e")
    return "\n".join(lines)


def get_related_cards(index_path, tags, current_title):
    if not os.path.exists(index_path):
        return []
    try:
        with open(index_path, "r", encoding="utf-8") as fh:
            index_data = json.load(fh)
    except (json.JSONDecodeError, IOError):
        return []
    related = []
    tag_set = set(t.lower().strip() for t in tags if t.strip())
    for card in index_data:
        if card.get("title") == current_title:
            continue
        card_tags = set(t.lower().strip() for t in card.get("tags", []))
        overlap = tag_set.intersection(card_tags)
        if tag_set and overlap:
            related.append(card)
    return related[:5]


def update_index(index_path, card_meta):
    if os.path.exists(index_path):
        try:
            with open(index_path, "r", encoding="utf-8") as fh:
                index_data = json.load(fh)
        except (json.JSONDecodeError, IOError):
            index_data = []
    else:
        index_data = []
    index_data = [
        c for c in index_data
        if c.get("title") != card_meta.get("title")
    ]
    index_data.append(card_meta)
    with open(index_path, "w", encoding="utf-8") as fh:
        json.dump(index_data, fh, ensure_ascii=False, indent=2)



def build_transcript_html(blocks):
    parts = []
    parts.append('<div class="transcript-container">')
    for block in blocks:
        st = format_ts(block["start_s"])
        et = format_ts(block["end_s"])
        idx = block["block_index"] + 1
        parts.append('  <div class="topic-block">')
        hdr = f'<h3 class="block-header">'
        hdr += f'\u4e3b\u9898\u5757 {idx} '
        hdr += f'<span class="block-time">'
        hdr += f'{st} \u2013 {et}</span></h3>'
        parts.append(f'    {hdr}')
        parts.append('    <div class="block-content">')
        for seg in block["segments"]:
            ss = seg.get("start_s", 0)
            ts = format_ts(ss)
            text = seg.get("text", "")
            sa = "seekAudi" + "o"
            lnk = '<a class="timestamp-link" href="#" '
            lnk += f'data-time="{ss}" '
            lnk += f'onclick="{sa}({ss}); return false;"'
            lnk += f'>[{ts}]</a>'
            parts.append(f'      <p>{lnk} {text}</p>')
        parts.append('    </div>')
        parts.append('  </div>')
    parts.append('</div>')
    return "\n".join(parts)



def build_tags_html(tags):
    if not tags:
        return ""
    items = ['<div class="tags" role="list">']
    for tag in tags:
        if tag.strip():
            items.append(f'  <span class="tag" role="listitem">#{tag.strip()}</span>')
    items.append('</div>')
    return "\n".join(items)


def build_related_html(related_cards):
    if not related_cards:
        return ""
    items = []
    items.append('<section class="related-cards">')
    items.append('  <h2>\u76f8\u5173\u5361\u7247</h2>')
    items.append('  <ul>')
    for card in related_cards:
        cf = card.get("file", "#")
        ct = card.get("title", "\u672a\u77e5")
        items.append(f'    <li><a href="{cf}">{ct}</a></li>')
    items.append('  </ul>')
    items.append('</section>')
    return "\n".join(items)



def generate_html(title, source_url, audio_url, blocks, tags, related_cards):
    css = get_css()
    js = get_js()
    transcript_html = build_transcript_html(blocks)
    tags_html = build_tags_html(tags)
    related_html = build_related_html(related_cards)
    date_str = datetime.now().strftime("%Y-%m-%d %H:%M")
    total_segs = sum(len(b["segments"]) for b in blocks)
    h = []
    h.append("<!DOCTYPE html>")
    h.append('<html lang="zh-CN">')
    h.append("<head>")
    h.append('    <meta charset="UTF-8">')
    h.append('    <meta name="viewport" content="width=device-width, initial-scale=1.0">')
    h.append(f"    <title>{title} - \u77e5\u8bc6\u5361\u7247</title>")
    h.append("    <style>")
    h.append(css)
    h.append("    </style>")
    h.append("</head>")
    h.append("<body>")
    h.append('    <audio id="podcast-audio" class="hidden-audio" preload="metadata">')
    h.append(f'        <source src="{audio_url}" type="audio/mpeg">')
    h.append("    </audio>")
    h.append('    <div class="container">')
    h.append('        <header class="header">')
    h.append(f"            <h1>{title}</h1>")
    src_link = f'<a class="source-link" href="{source_url}"'
    src_link += ' target="_blank" rel="noopener">'
    src_link += "\u539f\u59cb\u6765\u6e90 \u2197</a>"
    h.append(f"            {src_link}")
    h.append('            <div class="meta">')
    h.append(f"                <span>{date_str}</span>")
    h.append(f"                <span>{total_segs} \u6bb5</span>")
    h.append(f"                <span>{len(blocks)} \u4e3b\u9898</span>")
    h.append("            </div>")
    h.append(f"            {tags_html}")
    h.append("        </header>")
    return _build_html_body(h, transcript_html, related_html, js)



def _build_html_body(h, transcript_html, related_html, js):
    h.append('        <div class="audio-player">')
    h.append('            <div class="player-label">\u64ad\u653e\u5668</div>')
    h.append('            <div class="player-controls">')
    pb = '<button class="play-btn" id="play-btn" aria-label="\u64ad\u653e">'
    pb += '<svg viewBox="0 0 24 24"><polygon points="8,5 19,12 8,19"/></svg>'
    pb += '</button>'
    h.append(f"                {pb}")
    h.append('                <div class="player-progress">')
    h.append('                    <div class="progress-bar" id="progress-bar">')
    h.append('                        <div class="progress-fill" id="progress-fill"></div>')
    h.append('                    </div>')
    h.append('                    <div class="time-display">')
    h.append('                        <span id="current-time">00:00</span>')
    h.append('                        <span id="duration-time">00:00</span>')
    h.append('                    </div>')
    h.append('                </div>')
    h.append('                <button class="player-speed" id="speed-btn">1x</button>')
    h.append('            </div>')
    h.append('        </div>')
    h.append('        <section class="card-section">')
    h.append('            <h2>\u4e00\u53e5\u8bdd\u603b\u7ed3</h2>')
    h.append('            <p class="summary-text placeholder">[ AI \u63d0\u7ec3\u540e\u586b\u5145 ]</p>')
    h.append('        </section>')
    h.append('        <section class="card-section">')
    h.append('            <h2>\u6838\u5fc3\u89c2\u70b9</h2>')
    h.append('            <ul class="insight-list">')
    h.append('                <li><span class="placeholder">[ \u89c2\u70b9 - AI \u586b\u5145 ]</span></li>')
    h.append('            </ul>')
    h.append('        </section>')
    h.append('        <section class="card-section">')
    h.append('            <h2>\u5173\u952e\u6982\u5ff5</h2>')
    h.append('            <div class="concept-grid">')
    h.append('                <div class="concept-card">')
    h.append('                    <div class="concept-name placeholder">[ \u6982\u5ff5 ]</div>')
    h.append('                    <div class="concept-desc placeholder">[ \u89e3\u91ca ]</div>')
    h.append('                    <div class="concept-time placeholder">[ \u65f6\u95f4 ]</div>')
    h.append('                </div>')
    h.append('            </div>')
    h.append('        </section>')
    h.append('        <section class="card-section">')
    h.append('            <h2>\u53ef\u6267\u884c\u8981\u70b9</h2>')
    h.append('            <ul class="action-list">')
    h.append('                <li><span class="placeholder">[ \u8981\u70b9 - AI \u586b\u5145 ]</span></li>')
    h.append('            </ul>')
    h.append('        </section>')
    h.append('        <div class="divider"></div>')
    h.append('        <section class="card-section">')
    h.append('            <h2>\u8f6c\u5199\u5185\u5bb9</h2>')
    h.append(f"            {transcript_html}")
    h.append('        </section>')
    h.append(f"        {related_html}")
    h.append('    </div>')
    h.append("    <script>")
    h.append(js)
    h.append("    </script>")
    h.append("</body>")
    h.append("</html>")
    return "\n".join(h)



def main():
    args = parse_args()
    transcript = load_transcript(args.json_path)
    source_url = transcript.get("source_url", "")
    audio_url = transcript.get("audio_url", "")
    segments = transcript.get("segments", [])
    tags = []
    if args.tags:
        tags = [t.strip() for t in args.tags.split(",") if t.strip()]
    blocks = segment_by_time(segments)
    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)
    safe_title = "".join(
        c if c.isalnum() or c in "-_" else "_"
        for c in args.title
    )
    safe_title = safe_title[:60].strip("_")
    ts_str = datetime.now().strftime("%Y%m%d_%H%M%S")
    html_filename = f"{safe_title}_{ts_str}.html"
    html_path = output_dir / html_filename
    index_path = str(output_dir / INDEX_FILE)
    related_cards = get_related_cards(index_path, tags, args.title)
    html_content = generate_html(
        title=args.title,
        source_url=source_url,
        audio_url=audio_url,
        blocks=blocks,
        tags=tags,
        related_cards=related_cards,
    )
    with open(html_path, "w", encoding="utf-8") as fh:
        fh.write(html_content)
    prompt_filename = f"{safe_title}_prompt_context.txt"
    prompt_path = output_dir / prompt_filename
    prompt_text = generate_prompt_context(args.title, blocks, tags)
    with open(prompt_path, "w", encoding="utf-8") as fh:
        fh.write(prompt_text)
    card_meta = {
        "title": args.title,
        "file": html_filename,
        "tags": tags,
        "date": datetime.now().strftime("%Y-%m-%d"),
        "source_url": source_url,
    }
    update_index(index_path, card_meta)
    print(f"Card generated: {html_path}")
    print(f"Prompt context: {prompt_path}")
    print(f"Index updated: {index_path}")


if __name__ == "__main__":
    main()
