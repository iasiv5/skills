// CDP 直驱无头 Chrome：打开抖音分享页，抓取 <video> 播放地址、页面数据与详情接口响应。
// 用法：node dy_grab.mjs <url> <out.json>
import { spawn } from "node:child_process";
import { writeFileSync } from "node:fs";
import { setTimeout as sleep } from "node:timers/promises";

const [url, outFile] = process.argv.slice(2);
if (!url || !outFile) {
  console.error("usage: node dy_grab.mjs <url> <out.json>");
  process.exit(2);
}
const CHROME = process.env.DY_CHROME || `${process.env.XDG_DATA_HOME || `${process.env.HOME}/.local/share`}/dy/chrome/chrome`;
const PROFILE = process.env.DY_PROFILE || `${process.env.XDG_DATA_HOME || `${process.env.HOME}/.local/share`}/dy/chrome-profile`;
const PORT = 9333;
const MOBILE = process.env.MOBILE !== "0"; // MOBILE=0 时按桌面浏览器访问
const MOBILE_UA =
  "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1";
const DESKTOP_UA =
  "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/152.0.0.0 Safari/537.36";
const UA = process.env.UA || (MOBILE ? MOBILE_UA : DESKTOP_UA);
const NAV_SETTLE_MS = Number(process.env.SETTLE_MS || 12000);

const chrome = spawn(
  CHROME,
  [
    "--headless=new",
    "--no-sandbox",
    "--disable-gpu",
    "--disable-dev-shm-usage",
    "--no-first-run",
    ...(process.env.STEALTH === "1" ? ["--disable-blink-features=AutomationControlled"] : []),
    "--autoplay-policy=no-user-gesture-required",
    `--remote-debugging-port=${PORT}`,
    `--user-data-dir=${PROFILE}`,
    "--user-agent=" + UA,
    "about:blank",
  ],
  { stdio: ["ignore", "ignore", "pipe"] }
);
let stderrTail = "";
chrome.stderr.on("data", (d) => {
  stderrTail = (stderrTail + d.toString()).slice(-2000);
});

const result = { url, title: null, href: null, videos: [], pageUrls: [], router: null, bodyText: null, responses: [], requests: [], errors: [] };

function shutdown(code) {
  try {
    chrome.kill("SIGKILL");
  } catch {}
  process.exit(code);
}

process.on("SIGTERM", () => shutdown(143)); // 被 timeout 等外层终止时，连带收掉自己起的 Chrome
process.on("SIGINT", () => shutdown(130));

try {
  // 1. 等待调试端口就绪
  let version = null;
  for (let i = 0; i < 40 && !version; i++) {
    try {
      const r = await fetch(`http://127.0.0.1:${PORT}/json/version`);
      if (r.ok) version = await r.json();
    } catch {}
    if (!version) await sleep(500);
  }
  if (!version) throw new Error("devtools port not ready: " + stderrTail.slice(-300));

  // 2. 新建页面 target
  const t = await fetch(`http://127.0.0.1:${PORT}/json/new?about:blank`, { method: "PUT" });
  const target = await t.json();

  // 3. 连接 WebSocket，简易 CDP 客户端
  const ws = new WebSocket(target.webSocketDebuggerUrl);
  await new Promise((res, rej) => {
    ws.onopen = res;
    ws.onerror = (e) => rej(new Error("ws error"));
  });
  let seq = 0;
  const pending = new Map();
  const events = [];
  const jsonReqIds = new Map(); // requestId -> url (JSON 响应)
  ws.onmessage = (m) => {
    const msg = JSON.parse(m.data);
    if (msg.id && pending.has(msg.id)) {
      const { res, rej } = pending.get(msg.id);
      pending.delete(msg.id);
      msg.error ? rej(new Error(msg.error.message)) : res(msg.result);
      return;
    }
    if (msg.method === "Network.requestWillBeSent") {
      const u = msg.params.request.url;
      if (/^https?:/.test(u)) result.requests.push({ type: msg.params.type, url: u });
    } else if (msg.method === "Network.responseReceived") {
      const { url: u, mimeType } = msg.params.response;
      if (/json|javascript|text/.test(mimeType) && /aweme|iteminfo|detail|related|user|profile|api/.test(u)) {
        jsonReqIds.set(msg.params.requestId, { url: u, mimeType, status: msg.params.response.status });
      }
    } else if (msg.method) {
      events.push(msg.method);
    }
  };
  const send = (method, params = {}) =>
    new Promise((res, rej) => {
      const id = ++seq;
      pending.set(id, { res, rej });
      ws.send(JSON.stringify({ id, method, params }));
    });

  // 4. 伪装移动端并导航
  await send("Network.enable");
  await send("Page.enable");
  await send("Runtime.enable");
  if (MOBILE) {
    await send("Emulation.setUserAgentOverride", { userAgent: UA, acceptLanguage: "zh-CN,zh;q=0.9" });
    await send("Emulation.setDeviceMetricsOverride", { width: 390, height: 844, deviceScaleFactor: 3, mobile: true });
  } else {
    await send("Emulation.setDeviceMetricsOverride", { width: 1366, height: 900, deviceScaleFactor: 1, mobile: false });
  }
  await send("Page.navigate", { url });

  // 等 load 事件，最多等 NAV_SETTLE_MS；到点后再让页面多跑一会儿
  const loaded = await Promise.race([
    new Promise((res) => {
      const h = setInterval(() => {
        if (events.includes("Page.loadEventFired")) {
          clearInterval(h);
          res(true);
        }
      }, 200);
    }),
    sleep(NAV_SETTLE_MS).then(() => false),
  ]);
  result.loaded = loaded;
  await sleep(6000);

  // 5. 页面内取数
  const expr = `(() => {
    const vids = [...document.querySelectorAll('video')].map(v => ({
      src: v.src, currentSrc: v.currentSrc, duration: v.duration, readyState: v.readyState,
      poster: v.poster, paused: v.paused,
      sources: [...v.querySelectorAll('source')].map(s => ({ src: s.src, type: s.type }))
    }));
    const html = document.documentElement.outerHTML;
    const urls = [...new Set((html.match(/https?:[^"'\\s<>\\\\]+/g) || []))]
      .filter(u => /play|video|aweme|douyin|\\.mp4|bytecdn|douyinvod|zjcdn/.test(u)).slice(0, 80);
    let router = null;
    try { router = JSON.stringify(window._ROUTER_DATA || null); } catch (e) { router = 'ERR ' + e; }
    let renderData = null;
    try { const el = document.getElementById('RENDER_DATA'); renderData = el ? decodeURIComponent(el.textContent).slice(0, 400000) : null; } catch (e) { renderData = 'ERR ' + e; }
    return { title: document.title, href: location.href, vids, urls, router, renderData, htmlLen: html.length,
             bodyText: (document.body && document.body.innerText || '').slice(0, 1500) };
  })()`;
  const ev = await send("Runtime.evaluate", { expression: expr, returnByValue: true });
  const v = ev.result.value || {};
  result.title = v.title;
  result.href = v.href;
  result.videos = v.vids || [];
  result.pageUrls = v.urls || [];
  result.router = v.router ? String(v.router).slice(0, 400000) : null;
  result.renderData = v.renderData ? String(v.renderData) : null;
  result.htmlLen = v.htmlLen;
  result.bodyText = v.bodyText;

  // 6. 抓取已记录的 JSON/JS 响应体
  for (const [requestId, meta] of jsonReqIds) {
    try {
      const body = await send("Network.getResponseBody", { requestId });
      result.responses.push({ ...meta, body: (body.body || "").slice(0, 300000), base64: body.base64Encoded });
    } catch (e) {
      result.responses.push({ ...meta, error: String(e.message || e) });
    }
  }
  ws.close();
} catch (e) {
  result.errors.push(String(e.stack || e));
}
result.stderrTail = stderrTail.slice(-800);
writeFileSync(outFile, JSON.stringify(result, null, 1));

// 摘要
// 摘要：一行 JSON 结论；正文解析交给 dy 的后续步骤
let detail = null;
try {
  detail = JSON.parse(result.renderData || "{}").app.videoDetail || null;
} catch {}
const grabOk = !!detail && result.errors.length === 0;
console.log(JSON.stringify({ ok: grabOk, awemeId: detail?.awemeId || null, title: detail?.itemTitle || null, errors: result.errors.map(String).slice(0, 200) }));
shutdown(grabOk ? 0 : 2);
