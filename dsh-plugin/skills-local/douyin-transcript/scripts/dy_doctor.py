"""dy 环境自检：开跑前秒级发现缺件与依赖漂移。

用法：python dy_doctor.py [--download-models] [--smoke]
退出码：0 全绿；1 有红项（每项带修复提示）。
检查项：node / ffmpeg / curl / Chrome、venv 依赖导入、上游 API 形状、WAV 解码、模型缓存。
--download-models 预下载两个模型；--smoke 追加一次真实识别（whisper 与 SenseVoice 各 1 秒音频）。
"""
import glob
import importlib
import inspect
import math
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import wave

MODELS = os.environ.get("DY_MODELS") or os.path.join(os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share"), "dy", "models")
CHROME = os.environ.get("DY_CHROME") or os.path.join(os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share"), "dy", "chrome", "chrome")
WHISPER_REPO = "Systran/faster-whisper-small"
SENSE_REPO = "csukuangfj/sherpa-onnx-sense-voice-zh-en-ja-ko-yue-2024-07-17"
SMOKE = "--smoke" in sys.argv
FETCH = "--download-models" in sys.argv
SR = 16000
fails = []


def check(name, ok, hint=""):
    print(("✓ " if ok else "✗ ") + name + ("" if ok else "  → " + hint), flush=True)
    if not ok:
        fails.append(name)
    return ok


def snapshot_file(repo, filename):
    """模型缓存里已就位的文件路径；没有则 None。"""
    hits = glob.glob(os.path.join(MODELS, "models--" + repo.replace("/", "--"), "snapshots", "*", filename))
    return hits[0] if hits else None


# --- 外部命令 ---
try:
    major = int(subprocess.run(["node", "--version"], capture_output=True, text=True).stdout.strip().lstrip("v").split(".")[0])
except Exception:
    major = 0
check(f"node ≥ 22（当前 {major or '缺失'}）", major >= 22, "dy_grab.mjs 依赖内置 WebSocket：装 Node 22+")
for tool in ("ffmpeg", "ffprobe", "curl"):
    check(f"{tool} 在 PATH", bool(shutil.which(tool)), f"apt install {tool}")
check("Chrome for Testing 可执行", os.access(CHROME, os.X_OK), f"缺 {CHROME}：装 Chrome for Testing，或用 DY_CHROME 指定路径")

# --- Python 依赖与上游 API 形状 ---
try:
    from faster_whisper import WhisperModel

    importlib.import_module("ctranslate2")
    importlib.import_module("onnxruntime")
    sherpa = importlib.import_module("sherpa_onnx")
    import numpy

    check("venv 依赖可导入（faster-whisper / ctranslate2 / onnxruntime / sherpa_onnx / numpy）", True)
    check(
        "WhisperModel 仍接受 download_root",
        "download_root" in inspect.signature(WhisperModel.__init__).parameters,
        "faster-whisper 改了模型加载参数：同步 dy_asr.py",
    )
    check("sherpa_onnx 提供 OfflineRecognizer.from_sense_voice", hasattr(sherpa.OfflineRecognizer, "from_sense_voice"), "同步 dy_xcheck.py")
except Exception as e:  # noqa: BLE001
    check("venv 依赖可导入（faster-whisper / ctranslate2 / onnxruntime / sherpa_onnx / numpy）", False, f"{type(e).__name__}: {e}；跑 dy setup")
    WhisperModel = None
try:
    from huggingface_hub import hf_hub_download

    check(
        "hf_hub_download 接受 cache_dir",
        "cache_dir" in inspect.signature(hf_hub_download).parameters,
        "huggingface_hub 改了参数名：同步 dy_xcheck.py / dy_doctor.py",
    )
except Exception as e:  # noqa: BLE001
    check("huggingface_hub 可导入", False, f"{type(e).__name__}: {e}；跑 dy setup")
    hf_hub_download = None
try:
    import av

    print(f"  · av {av.__version__}（dy 不经 PyAV 解码，仅记录版本）")
except Exception:  # noqa: BLE001
    print("  · av 未安装（dy 不需要）")

# --- WAV 解码路径（dy_asr 的 wave + numpy 直读） ---
try:
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
        tmp = f.name
    with wave.open(tmp, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(b"".join(struct.pack("<h", int(8000 * math.sin(2 * math.pi * 440 * i / SR))) for i in range(SR)))
    with wave.open(tmp, "rb") as w:
        pcm = numpy.frombuffer(w.readframes(w.getnframes()), dtype=numpy.int16).astype(numpy.float32) / 32768.0
    check("16kHz 单声道 WAV 解码（wave + numpy）", len(pcm) == SR, "numpy 缺失或 wave 模块异常")
finally:
    os.unlink(tmp)

# --- dy 内嵌的 Python（bash -n 不解析 heredoc，漏个引号要到运行时才炸） ---
def embedded_python(src):
    """抽出 shell 里 <<'PY' … PY 之间的脚本。"""
    out, i = [], 0
    while (k := src.find("<<'PY'", i)) >= 0:
        start = src.index("\n", k) + 1
        end = src.index("\nPY\n", start)
        out.append(src[start:end])
        i = end + 4
    return out


try:
    dy_src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "dy"), encoding="utf-8").read()
    blocks = embedded_python(dy_src)
    for n, block in enumerate(blocks, 1):
        compile(block, f"dy<<'PY'#{n}", "exec")
    check(f"dy 内嵌 Python 可编译（{len(blocks)} 段）", len(blocks) >= 1, "dy 里应有且仅有一段 <<'PY' 内嵌脚本")
except SyntaxError as e:
    check("dy 内嵌 Python 可编译", False, f"{e.msg}：{e.text!r}（第 {e.lineno} 行）")
except Exception as e:  # noqa: BLE001
    check("dy 内嵌 Python 可编译", False, f"{type(e).__name__}: {e}")

# --- 模型缓存 ---
wfile = snapshot_file(WHISPER_REPO, "model.bin")
sfile = snapshot_file(SENSE_REPO, "model.int8.onnx")
tfile = snapshot_file(SENSE_REPO, "tokens.txt")
if FETCH and WhisperModel is not None and hf_hub_download is not None:
    try:
        WhisperModel("small", device="cpu", compute_type="int8", cpu_threads=2, download_root=MODELS)
        hf_hub_download(SENSE_REPO, "model.int8.onnx", cache_dir=MODELS)
        hf_hub_download(SENSE_REPO, "tokens.txt", cache_dir=MODELS)
        print("  · 模型已预下载")
    except Exception as e:  # noqa: BLE001
        check("模型预下载", False, f"{type(e).__name__}: {e}")
    wfile, sfile, tfile = snapshot_file(WHISPER_REPO, "model.bin"), snapshot_file(SENSE_REPO, "model.int8.onnx"), snapshot_file(SENSE_REPO, "tokens.txt")
check("whisper small 模型已缓存", bool(wfile), "跑 dy setup（或 dy_doctor.py --download-models）")
check("SenseVoice int8 模型与词表已缓存", bool(sfile and tfile), "跑 dy setup（或 dy_doctor.py --download-models）")

# --- 真实识别冒烟 ---
if SMOKE and not fails:
    try:
        model = WhisperModel("small", device="cpu", compute_type="int8", cpu_threads=2, download_root=MODELS)
        list(model.transcribe(pcm, language="zh", vad_filter=False)[0])
        check("whisper 识别 1 秒音频", True)
    except Exception as e:  # noqa: BLE001
        check("whisper 识别 1 秒音频", False, f"{type(e).__name__}: {e}")
    try:
        rec = sherpa.OfflineRecognizer.from_sense_voice(model=sfile, tokens=tfile, num_threads=2, use_itn=True, language="zh")
        s = rec.create_stream()
        s.accept_waveform(SR, pcm)
        rec.decode_stream(s)
        check("SenseVoice 识别 1 秒音频", True)
    except Exception as e:  # noqa: BLE001
        check("SenseVoice 识别 1 秒音频", False, f"{type(e).__name__}: {e}")
elif SMOKE:
    print("  · 跳过识别冒烟：先修上面的红项")

print("doctor: " + ("全绿" if not fails else f"{len(fails)} 项红 —— " + "；".join(fails)))
sys.exit(1 if fails else 0)
