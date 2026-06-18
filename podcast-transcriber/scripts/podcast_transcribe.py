#!/usr/bin/env python3
"""
Podcast Transcriber
- Extract audio URLs from podcast pages (Xiaoyuzhou etc.)
- Support DashScope cloud transcription or local Whisper
- Output timestamped structured JSON + plain text
"""

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.request

OUTPUT_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "transcripts"
)


def format_timestamp(seconds):
    """Convert seconds to MM:SS or HH:MM:SS."""
    seconds = int(seconds)
    if seconds >= 3600:
        h = seconds // 3600
        m = (seconds % 3600) // 60
        s = seconds % 60
        return f"{h}:{m:02d}:{s:02d}"
    m = seconds // 60
    s = seconds % 60
    return f"{m}:{s:02d}"


def extract_audio_url(page_url):
    """Extract audio URL from podcast page HTML."""
    print(f"[1/4] Extracting audio link: {page_url}")
    req = urllib.request.Request(page_url, headers={
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)"
    })
    with urllib.request.urlopen(req, timeout=30) as resp:
        html = resp.read().decode("utf-8", errors="ignore")

    # og:audio meta tag
    pat1 = r'og:audio["\s]*content="([^"]+)"'
    match = re.search(pat1, html)
    if match:
        url = match.group(1)
        print(f"    Found: {url[:80]}...")
        return url

    # JSON enclosure field
    pat2 = r'"enclosure":\s*\{\s*"url":\s*"([^"]+)"'
    match = re.search(pat2, html)
    if match:
        return match.group(1)

    # Direct mp3 link
    pat3 = r'(https?://[^\s"<>]+\.mp3[^\s"<>]*)'
    match = re.search(pat3, html)
    if match:
        return match.group(1)

    raise RuntimeError("Cannot extract audio URL. Use --audio-url.")


def download_audio(audio_url, output_path):
    """Download audio file."""
    print("[2/4] Downloading audio...")
    subprocess.run(
        ["curl", "-L", "-o", output_path, "--max-time", "300", audio_url],
        check=True, capture_output=True
    )
    size_mb = os.path.getsize(output_path) / 1024 / 1024
    print(f"    Done ({size_mb:.1f} MB)")
    return output_path


def transcribe_dashscope(audio_url, api_key):
    """DashScope cloud transcription with timestamps."""
    print("[3/4] DashScope cloud transcription...")

    payload = json.dumps({
        "model": "paraformer-v2",
        "parameters": {"language_hints": ["zh", "en"]},
        "input": {"file_urls": [audio_url]}
    }).encode("utf-8")

    req = urllib.request.Request(
        "https://dashscope.aliyuncs.com/api/v1/services/audio/asr/transcription",
        data=payload,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "X-DashScope-Async": "enable"
        }
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        result = json.loads(resp.read())

    task_id = result.get("output", {}).get("task_id")
    if not task_id:
        raise RuntimeError(f"DashScope no task_id: {result}")

    print(f"    Task submitted: {task_id}")

    # Poll for completion
    poll_url = f"https://dashscope.aliyuncs.com/api/v1/tasks/{task_id}"
    status_result = None
    for i in range(360):
        time.sleep(5)
        req = urllib.request.Request(
            poll_url,
            headers={"Authorization": f"Bearer {api_key}"}
        )
        with urllib.request.urlopen(req, timeout=30) as resp:
            status_result = json.loads(resp.read())

        status = status_result.get("output", {}).get("task_status", "")
        if status == "SUCCEEDED":
            print("    Transcription done")
            break
        elif status in ("FAILED", "CANCELED"):
            raise RuntimeError(f"DashScope failed: {status_result}")
        elif i % 6 == 0:
            print(f"    Waiting... ({status})")
    else:
        raise RuntimeError("DashScope timeout (30 min)")

    # Parse results with timestamps
    results = status_result.get("output", {}).get("results", [])
    segments = []
    texts = []

    for item in results:
        trans_url = item.get("transcription_url")
        if not trans_url:
            continue
        with urllib.request.urlopen(trans_url, timeout=30) as resp:
            trans_data = json.loads(resp.read())

        for t in trans_data.get("transcripts", []):
            sentences = t.get("sentences")
            if sentences:
                for s in sentences:
                    seg_text = s.get("text", "").strip()
                    if not seg_text:
                        continue
                    st_ms = s.get("begin_time", s.get("start", 0))
                    en_ms = s.get("end_time", s.get("end", 0))
                    st_s = st_ms / 1000.0
                    en_s = en_ms / 1000.0
                    segments.append({
                        "start_s": round(st_s, 2),
                        "end_s": round(en_s, 2),
                        "text": seg_text,
                        "timestamp": format_timestamp(st_s)
                    })
                    texts.append(seg_text)
            elif t.get("text"):
                seg_text = t["text"].strip()
                st_ms = t.get("begin_time", 0)
                en_ms = t.get("end_time", 0)
                st_s = st_ms / 1000.0
                en_s = en_ms / 1000.0
                segments.append({
                    "start_s": round(st_s, 2),
                    "end_s": round(en_s, 2),
                    "text": seg_text,
                    "timestamp": format_timestamp(st_s)
                })
                texts.append(seg_text)

    return {"text": "\n\n".join(texts), "segments": segments}


def transcribe_whisper(audio_path, model_name="medium"):
    """Local Whisper transcription with timestamps."""
    print(f"[3/4] Local Whisper ({model_name}) transcription...")
    print("    This may take 10-30 min for long podcasts...")

    import whisper
    model = whisper.load_model(model_name)

    # Convert to 16kHz wav
    wav_path = audio_path + ".16k.wav"
    subprocess.run(
        ["ffmpeg", "-y", "-i", audio_path, "-ar", "16000", "-ac", "1", wav_path],
        check=True, capture_output=True
    )

    result = model.transcribe(wav_path, language="zh", fp16=False, verbose=False)

    raw_segs = result.get("segments", [])
    segments = []
    paragraphs = []
    cur_texts = []
    cur_start = 0.0
    cur_end = 0.0

    for seg in raw_segs:
        text = seg["text"].strip()
        if not text:
            continue
        if not cur_texts:
            cur_start = seg["start"]
        cur_end = seg["end"]
        cur_texts.append(text)

        if cur_end - cur_start > 30 or len(cur_texts) > 5:
            merged = "".join(cur_texts)
            segments.append({
                "start_s": round(cur_start, 2),
                "end_s": round(cur_end, 2),
                "text": merged,
                "timestamp": format_timestamp(cur_start)
            })
            paragraphs.append(merged)
            cur_texts = []

    if cur_texts:
        merged = "".join(cur_texts)
        segments.append({
            "start_s": round(cur_start, 2),
            "end_s": round(cur_end, 2),
            "text": merged,
            "timestamp": format_timestamp(cur_start)
        })
        paragraphs.append(merged)

    if os.path.exists(wav_path):
        os.remove(wav_path)

    return {"text": "\n\n".join(paragraphs), "segments": segments}


def to_simplified(text):
    """Traditional to simplified Chinese (if opencc available)."""
    try:
        import opencc
        converter = opencc.OpenCC("t2s.json")
        return converter.convert(text)
    except ImportError:
        return text


def main():
    parser = argparse.ArgumentParser(description="Podcast to transcript")
    parser.add_argument("--url", help="Podcast page URL")
    parser.add_argument("--audio-url", help="Direct audio URL")
    parser.add_argument("--output", help="Output file path")
    parser.add_argument("--model", default="medium",
                        help="Whisper model (base/medium/large)")
    parser.add_argument("--no-simplify", action="store_true",
                        help="Skip traditional-to-simplified")
    args = parser.parse_args()

    if not args.url and not args.audio_url:
        parser.error("Please provide --url or --audio-url")

    # Step 1: Get audio URL
    if args.audio_url:
        audio_url = args.audio_url
    else:
        audio_url = extract_audio_url(args.url)

    # Step 2: Transcribe
    api_key = os.environ.get("DASHSCOPE_API_KEY")
    if not api_key:
        api_key = os.environ.get("ASR_DASHSCOPE_API_KEY")

    if api_key:
        result = transcribe_dashscope(audio_url, api_key)
    else:
        print("    No DASHSCOPE_API_KEY, using local Whisper")
        tmp_dir = tempfile.mkdtemp()
        audio_path = os.path.join(tmp_dir, "audio.mp3")
        download_audio(audio_url, audio_path)
        result = transcribe_whisper(audio_path, args.model)
        if os.path.exists(audio_path):
            os.remove(audio_path)
        if os.path.exists(tmp_dir):
            os.rmdir(tmp_dir)

    text = result["text"]
    segments = result["segments"]

    # Step 3: Traditional to simplified
    if not args.no_simplify:
        text = to_simplified(text)
        for seg in segments:
            seg["text"] = to_simplified(seg["text"])

    # Step 4: Output
    print("[4/4] Saving transcript...")
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    source = args.url or args.audio_url
    slug = re.sub(r"[^\w]", "_", source.split("/")[-1])[:50]

    if args.output:
        out_path = args.output
    else:
        out_path = os.path.join(OUTPUT_DIR, f"{slug}.txt")

    os.makedirs(os.path.dirname(out_path), exist_ok=True)

    # Save plain text
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(text)

    # Save timestamped JSON
    json_path = out_path.rsplit(".", 1)[0] + ".json"
    json_output = {
        "source_url": args.url or args.audio_url,
        "audio_url": audio_url,
        "total_segments": len(segments),
        "segments": segments
    }
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(json_output, f, ensure_ascii=False, indent=2)

    print(f"    Transcript saved: {out_path}")
    print(f"    Timestamped JSON: {json_path}")
    print(f"    Characters: {len(text)} | Segments: {len(segments)}")
    return out_path


if __name__ == "__main__":
    main()

