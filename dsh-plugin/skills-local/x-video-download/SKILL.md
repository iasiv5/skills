---
name: x-video-download
description: >-
  下载 X/Twitter 推文的视频或音频到本地：yt-dlp 选档、验证、长视频后台下载。
  触发词：下载推文视频、下载这个视频、yt-dlp、download video。要留下正文或档案 →
  用 x-article-archive。
---

# X Video Download

要留下档案/文本 → 用 x-article-archive。

本文格式 ID（`http-*` / `hls-*` / `hls-audio-128000-Audio`）、PEP 668、X CDN 与 guest token 行为均为 **2026-12-04 实测**；yt-dlp 与 X 会变，跑 `-j` 以当日输出为准。

## 流程

1. **磁盘预检先于一切**：`df -h "$HOME"` + `yt-dlp -j <url>` 一次拿全——JSON 里同时含 formats 数组（体积/码率）与推文正文 `description`（归档命名用），省掉 `-F`/`--get-title` 的重复 guest token 往返（429 面）；要人工看格式表才补 `-F`。X 长视频的 1080p 档可达十几 GB。
2. **yt-dlp 就位**（pip 被 PEP 668 挡，用独立二进制）：先 `command -v yt-dlp`，缺了才装——
   `mkdir -p ~/.local/bin && curl -sL -o ~/.local/bin/yt-dlp https://github.com/yt-dlp/yt-dlp/releases/latest/download/yt-dlp && chmod +x ~/.local/bin/yt-dlp`；自更新 `yt-dlp -U`。
3. **格式选择**：`http-*` 是整档 https 下载（音视频合一，优先选最高的）；`hls-*` 是 m3u8 分段（仅视频，需并 `hls-audio-*` 合并）：
   `yt-dlp --no-playlist -f 'hls-<最高可用画质>+hls-audio-128000-Audio' --merge-output-format mp4 -o '<作者>-<推文ID>.mp4' <url>`
4. **后台下载**：跨境到 X CDN 的多 GB 下载耗时 20 分钟以上，前台必超时——用宿主的后台任务通道（如 `run_in_background` / `nohup`）。下载目录按宿主临时文件纪律选（DSH 会话见 `~/.dsh/AGENTS.md`「临时文件纪律」条）。
5. **验证**：`ffprobe` 查时长/分辨率/音轨码率（应与所选格式一致）；全片 `ffmpeg -v error -f null -` 解码校验按需，>1h 的只能后台跑。
6. 清理同目录旧残留（`.part`、旧日期的孤立 mp4）。

## 偏好约定

音频轨必须完整/原始质量：压缩或降档时永远选最高音频流（X 上即 `hls-audio-128000-Audio`），视频可降画质但音频不动。

## 陷阱

- 预检返回的 `≈FILESIZE`/`filesize_approx` 是码率标签不是实际体积——标 1.76GiB 的档实下可能只有 281MB，别因体积拒下。
- 内部 media ID 可能与推文 ID 不同：用 yt-dlp 解析后打印的 resolved ID 命名/对账。
- X 的 guest token 偶发限流，`-j` 预检或下载报 429/403 时重试一次，仍败再报，不换野路子源。
- 下载目录里此前会话的半成品（无扩展名或 `.part`）勿当本次成果，验证后清掉。
