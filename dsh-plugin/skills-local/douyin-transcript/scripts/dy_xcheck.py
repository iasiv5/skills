"""SenseVoice 分段交叉核对：把 whisper 没把握的地方列出来，供人工裁决。

用法：python dy_xcheck.py <work_dir>      （读 audio16k.wav + asr.json，写 xcheck.json，stdout 打印报告）
做法：按停顿（ffmpeg silencedetect）把音频切成语句段，逐段用 SenseVoice 识别，与同时间段的 whisper 文本对比。
标出三类片段：latin（英文/型号/缩写两边不一致）、lowprob（whisper 对某个中文词把握不足）、missing（一边有字另一边没有）。
只报差异、不改文本：裁决结果写进 corrections.json 与 uncertain.json，再跑 dy build。
中文同音字错误不在这个报告的覆盖范围内。
"""
import json
import os
import re
import subprocess
import sys
import wave

import numpy as np

WORK = sys.argv[1] if len(sys.argv) > 1 else "."
MODELS = os.environ.get("DY_MODELS") or os.path.join(os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share"), "dy", "models")
SENSE_REPO = "csukuangfj/sherpa-onnx-sense-voice-zh-en-ja-ko-yue-2024-07-17"
SR = 16000
MAX_SPAN = 14.0  # 单段上限（秒），超过则等分
MIN_SPAN = 0.4  # 短于此的语音段忽略
LOW_PROB = 0.35  # whisper 词级置信度阈值
SHOW = 110  # 报告里每段文本的显示上限（字符）


def speech_spans(path):
    """用 ffmpeg 的静音检测反推出语音段。"""
    proc = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-af", "silencedetect=noise=-35dB:d=0.4", "-f", "null", "-"],
        capture_output=True,
        text=True,
        check=True,
    )
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path], capture_output=True, text=True).stdout.strip())
    silences, start = [], None
    for line in proc.stderr.splitlines():
        m = re.search(r"silence_start: ([\d.]+)", line)
        if m:
            start = float(m.group(1))
            continue
        m = re.search(r"silence_end: ([\d.]+)", line)
        if m and start is not None:
            silences.append((start, float(m.group(1))))
            start = None
    if start is not None:
        silences.append((start, dur))
    spans, t = [], 0.0
    for a, b in silences:
        if a - t >= MIN_SPAN:
            spans.append((t, a))
        t = max(t, b)
    if dur - t >= MIN_SPAN:
        spans.append((t, dur))
    out = []
    for a, b in spans:
        n = int((b - a - 0.01) // MAX_SPAN) + 1
        step = (b - a) / n
        out.extend((a + i * step, a + (i + 1) * step) for i in range(n))
    return out


def latin(text):
    return sorted({x.lower() for x in re.findall(r"[A-Za-z][A-Za-z0-9\-\.\+]+", text)})


def low_words(overl):
    """whisper 把握不足的中文词（至少两个字）；英文碎片交给 latin 差异去报。"""
    return sorted(
        {
            w["w"].strip()
            for s in overl
            for w in s.get("words", [])
            if w.get("p", 1.0) < LOW_PROB and len(w["w"].strip()) >= 2 and re.search(r"[一-鿿]", w["w"])
        }
    )


def mmss(t):
    return "%02d:%02d" % divmod(int(t), 60)


asr_path = os.path.join(WORK, "asr.json")
wav_path = os.path.join(WORK, "audio16k.wav")
for p in (asr_path, wav_path):
    if not os.path.exists(p):
        sys.exit(f"缺 {p}：先跑 dy asr")
segs = json.load(open(asr_path, encoding="utf-8"))["segments"]
with wave.open(wav_path, "rb") as w:
    pcm = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0

from huggingface_hub import hf_hub_download  # noqa: E402
import sherpa_onnx  # noqa: E402

model = hf_hub_download(SENSE_REPO, "model.int8.onnx", cache_dir=MODELS)
tokens = hf_hub_download(SENSE_REPO, "tokens.txt", cache_dir=MODELS)
rec = sherpa_onnx.OfflineRecognizer.from_sense_voice(model=model, tokens=tokens, num_threads=2, use_itn=True, language="zh")


def sense(a, b):
    s = rec.create_stream()
    s.accept_waveform(SR, pcm[int(a * SR) : int(b * SR)])
    rec.decode_stream(s)
    return s.result.text.strip()


rows = []
for a, b in speech_spans(wav_path):
    overl = [s for s in segs if s["end"] > a + 0.15 and s["start"] < b - 0.15]
    wt = "".join(s["text"] for s in overl).strip()
    st = sense(a, b)
    low = low_words(overl)
    reasons = []
    if latin(wt) != latin(st):
        reasons.append("latin")
    if low:
        reasons.append("lowprob")
    if (len(wt) >= 4) != (len(st) >= 4):
        reasons.append("missing")
    rows.append({"start": round(a, 2), "end": round(b, 2), "whisper": wt, "sensevoice": st, "lowprob": low, "reasons": reasons})

with open(os.path.join(WORK, "xcheck.json"), "w", encoding="utf-8") as f:
    json.dump(rows, f, ensure_ascii=False, indent=1)
flag = [r for r in rows if r["reasons"]]
print(f"xcheck: {len(rows)} 段，其中 {len(flag)} 段需裁决（whisper 共 {sum(len(r['whisper']) for r in rows)} 字，SenseVoice 共 {sum(len(r['sensevoice']) for r in rows)} 字）")
for r in flag:
    print(f"[{mmss(r['start'])}] {','.join(r['reasons'])}")
    print("   W: " + r["whisper"][:SHOW])
    if r["sensevoice"] != r["whisper"]:
        print("   S: " + r["sensevoice"][:SHOW])
    if "latin" in r["reasons"]:
        wl, sl = set(latin(r["whisper"])), set(latin(r["sensevoice"]))
        print(f"   ≠ 英文词: whisper 独有 {sorted(wl - sl)}｜SenseVoice 独有 {sorted(sl - wl)}")
    if r["lowprob"]:
        print("   ? 低置信: " + " ".join(r["lowprob"][:12]))
print("裁决结果写进 corrections.json / uncertain.json / overrides.json，然后 dy build")
