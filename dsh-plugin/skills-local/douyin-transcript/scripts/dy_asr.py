"""faster-whisper 转写（纯 CPU）。

用法：python dy_asr.py <model> <audio.wav> <out.json> [threads]
环境：DY_MODELS 模型缓存目录；DY_TERMS 逗号分隔的领域词，写进提示以提高专有名词命中率。
输出：逐段 JSON（含词级时间戳与置信度），边跑边落盘。
音频只接受 16kHz 单声道 16-bit WAV，用 wave 直接读——不经 PyAV（av 19 与 faster-whisper 1.2.1 不兼容）。
"""
import json
import os
import sys
import time
import wave

os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")
import numpy as np  # noqa: E402
from faster_whisper import WhisperModel  # noqa: E402

MODEL = sys.argv[1] if len(sys.argv) > 1 else "small"
AUDIO = sys.argv[2] if len(sys.argv) > 2 else "audio16k.wav"
OUT = sys.argv[3] if len(sys.argv) > 3 else "asr.json"
THREADS = int(sys.argv[4]) if len(sys.argv) > 4 else 2
MODELS_DIR = os.environ.get("DY_MODELS") or os.path.join(os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share"), "dy", "models")
# 提示词只做两件事：引导简体输出、给领域词加偏置；逐条校正留给 dy_build 的 corrections
_terms = [t.strip() for t in os.environ.get("DY_TERMS", "").replace("，", ",").split(",") if t.strip()]
PROMPT = "以下是普通话的句子。" + ("可能出现的词：" + "、".join(_terms) + "。" if _terms else "")


def load_audio(path: str):
    """16kHz 单声道 s16 WAV → float32 numpy。"""
    if path.lower().endswith(".wav"):
        with wave.open(path, "rb") as w:
            if (w.getframerate(), w.getnchannels(), w.getsampwidth()) != (16000, 1, 2):
                raise SystemExit("need 16kHz mono 16-bit wav")
            raw = w.readframes(w.getnframes())
        return np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    from faster_whisper.audio import decode_audio

    return decode_audio(path)


def fmt(t: float) -> str:
    m, s = divmod(max(t, 0.0), 60)
    return f"{int(m):02d}:{s:05.2f}"


t0 = time.time()
model = WhisperModel(MODEL, device="cpu", compute_type="int8", cpu_threads=THREADS, download_root=MODELS_DIR)
print(f"[load] {MODEL} ready in {time.time() - t0:.1f}s", flush=True)

audio = load_audio(AUDIO)
print(f"[audio] samples={len(audio)} ({len(audio) / 16000:.1f}s)", flush=True)
segments, info = model.transcribe(
    audio,
    language="zh",
    beam_size=5,
    vad_filter=True,
    vad_parameters=dict(min_silence_duration_ms=500),
    initial_prompt=PROMPT,
    condition_on_previous_text=False,
    word_timestamps=True,
)
print(f"[info] duration={info.duration:.1f}s lang={info.language} p={info.language_probability:.2f}", flush=True)

segs = []
for s in segments:
    words = [
        {"w": w.word, "s": round(w.start, 2), "e": round(w.end, 2), "p": round(w.probability, 2)}
        for w in (s.words or [])
    ]
    segs.append(
        {
            "start": round(s.start, 2),
            "end": round(s.end, 2),
            "text": s.text,
            "avg_logprob": round(s.avg_logprob, 3),
            "no_speech_prob": round(s.no_speech_prob, 3),
            "compression_ratio": round(s.compression_ratio, 2),
            "words": words,
        }
    )
    print(f"[{fmt(s.start)} -> {fmt(s.end)}] lp={s.avg_logprob:.2f} ns={s.no_speech_prob:.2f} {s.text}", flush=True)
    # 边跑边落盘，避免中途被打断丢结果
    json.dump({"model": MODEL, "duration": info.duration, "segments": segs}, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

chars = sum(len(s["text"].strip()) for s in segs)
print(f"[done] {len(segs)} segments, {chars} chars, wall={time.time() - t0:.1f}s -> {OUT}", flush=True)
