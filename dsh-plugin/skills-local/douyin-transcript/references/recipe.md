# 取数路线与坑

抓取失败、结果异常，或用户问「为什么不用官方 CLI」时读。

## 取数路线

抖音网页端对机房 IP 做风控，curl 和 yt-dlp 这类直接请求拿不到数据：

- 分享页（iesdouyin.com）返回空壳，或「抱歉出错了，请尝试在抖音内观看」；`aweme/v1/web/aweme/detail/` 返回空响应并转入验证码中心。
- 可行的入口是精选页弹窗 `https://www.douyin.com/jingxuan?modal_id=<作品ID>`：服务端把整份作品数据渲染进 `RENDER_DATA` 的 `app.videoDetail`。
- 出数据需要三个条件同时满足，`scripts/dy_grab.mjs` 已内置：真实浏览器（无头的 Chrome for Testing）、去掉自动化特征（`--disable-blink-features=AutomationControlled`）、带着回访 cookie（同一个 profile 从第二次访问起才出数据，所以 `dy grab` 失败会自动重试，最多三次）。
- `--dump-dom` 在 Chrome 152 的无头模式下不可靠：等不到 load 事件，加 `--timeout` 也不出结果。所以走 CDP，Node 22+ 自带 WebSocket，不需要 puppeteer。
- 媒体取 `video.bitRateAudioList` 里的独立音频流，体积约为视频的七分之一，转写只需要音频；拿不到时回退到码率最低的 mp4。

排查顺序：看 `<工作目录>/grab.err` → 看 `grab.json` 的 `requests` 里有没有 `verifycenter/captcha`（有则仍被风控）→ 稍后重试，或请用户下载视频后走 `--media`。

Chrome 由脚本按 PID 回收，外层由 `timeout` 限时。需要手工清理残留时，先 `pgrep -af chrome-profile` 拿到 PID，再 `kill <PID>`。

## 官方 CLI 实测

`douyin-open-cli`（抖音开放平台的官方命令行）取不了别人的视频文案。以下是 2026-12 在本机账号上的实测：

- `video text` 对非原创作品一律返回 `28001007`：别人的视频、转发到日常的条目、分享类条目都一样。「转发到日常」会生成一个新作品 ID，但归属仍是原作者。
- `video list` 只列原创投稿；转发、分享类条目只出现在 `FilterReason` 里。
- 登录态约 6 小时，到期自动续期一次；程序每 24 小时静默自升级，关不掉。

所以本技能对别人的作品走抓取加本地识别；官方 CLI 留给用户自己的原创视频。

## 依赖与漂移

`scripts/requirements.txt` 钉的是本机验证通过的版本。下面两处上游漂移已经踩过，`dy doctor` 会检查对应的 API 形状：

- `av` 19 移除了 `open(metadata_errors=…)`，faster-whisper 1.2.1 的 `decode_audio` 随之报错；`av<15` 在 Python 3.12 上没有预编译 wheel。`dy_asr.py` 用 `wave` 加 numpy 直读 WAV。
- `huggingface_hub` 2.x 移除了 `download_root`，改用 `cache_dir`。

## 工作目录

`dy` 把一个视频的全部产物放在同一个目录，默认 `~/tmp/douyin-<作品ID>/`：

| 文件 | 内容 |
| --- | --- |
| `grab.json` | 页面抓取的原始结果，含短期有效的播放令牌；留在工作目录，随临时文件一起清理 |
| `aweme_detail.json` | 作品元数据：标题、简介、统计、平台 AI 章节 |
| `audio.m4a` / `audio16k.wav` | 下载到的音频流 / 转换后的 16kHz 单声道 |
| `asr.json` | whisper 逐段结果，含词级时间戳与置信度 |
| `xcheck.json` | SenseVoice 逐段结果与差异标记 |
| `corrections.json`、`uncertain.json`、`overrides.json` | 裁决结果，人工写入 |
| `article.md` | 成品 |

`dy archive` 归档 `article.md`、`raw-aweme-detail.json`、`raw-asr-whisper-small.json`，与 `x-article-archive` 的完整档是同一套约定。

## 资源与耗时

- 运行时目录默认在 `$XDG_DATA_HOME/dy`（通常是 `~/.local/share/dy`）：`asr-venv`（Python 依赖）、`models`（whisper small 约 480MB，SenseVoice int8 约 230MB）、`chrome-profile`（回访 cookie）。本机布局不同时，把各项环境变量写进 `~/.config/dy/rc`，`dy` 启动时会加载它；变量表见 `scripts/dy` 头注。
- Chrome for Testing 需另行准备，`dy setup` 不代下；路径用 `DY_CHROME` 指定。宿主若有资源门禁脚本，用 `DY_RESOURCE_GATE` 指定，转写前会先过门禁。
- 在一台 2 核 / 3.6GB 的云主机上实测：抓取一次约 25 秒；whisper small（int8，CPU）的转写耗时约为音频时长的 0.6 倍；SenseVoice 核对 5 分钟音频约 30 秒。
