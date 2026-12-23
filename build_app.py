# -*- coding: utf-8 -*-
"""把设计稿模板改造成能连电脑服务的正式页面：web/app.html"""
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
TPL = os.path.join(HERE, "design", "index.template.html")
WORDS = os.path.join(HERE, "design_words.json")
OUT_DIR = os.path.join(HERE, "app", "web")
OUT = os.path.join(OUT_DIR, "app.html")

src = open(TPL, encoding="utf-8-sig").read()
css = src[src.find("<style>") + 7: src.find("</style>")]
js = src[src.find("<script>") + 8: src.find("</script>")]

words = json.load(open(WORDS, encoding="utf-8"))
payload = json.dumps([{"no": w["no"], "w": w["w"], "ph": w.get("ph", ""), "g": w["g"],
                       "tip": w.get("tip") or [], "ex": w.get("ex") or []} for w in words],
                     ensure_ascii=False, separators=(",", ":"))
js = js.replace("__WORDS__", payload)


def sub(old, new, count=1):
    global js
    if old not in js:
        raise SystemExit("补丁没匹配上：\n" + old[:120])
    js = js.replace(old, new, count)


# 1) 状态改成可整体替换
sub("const st = {", "let st = {")
sub("  play: null", "  play: null,\n  weekly: []")

# 2) 渲染后自动保存
sub("  renderTabs();\n}", "  renderTabs();\n  queueSave();\n}")

# 3) 照片：改成上传到电脑
sub("""  if(e.target.id==="photo" && e.target.files && e.target.files[0]){
    const f = e.target.files[0];
    const img = document.createElement("img");
    img.src = URL.createObjectURL(f);
    img.style.cssText = "width:100%;border-radius:10px;display:block";
    const box = screen.querySelector("#photothumb"); if(box){ box.innerHTML=""; box.appendChild(img); }
  }""",
    """  if(e.target.id==="photo" && e.target.files && e.target.files[0]){ uploadPhoto(e.target.files[0]); }""")

# 4) 自测记录带上照片路径
sub("""                   wrong:nos});""",
    """                   wrong:nos, photo:d.photo||""});""")

# 4b) 自测记录里能点开照片
sub("""      <div class="t"><b>${esc(q.title)}</b><span>${q.from}–${q.to} · ${q.mode} · ${q.at||"未完成"}</span></div>""",
    """      <div class="t"><b>${esc(q.title)}</b><span>${q.from}–${q.to} · ${q.mode} · ${q.at||"未完成"}${q.photo?` · <a href="/${q.photo}" target="_blank" rel="noopener" style="color:var(--brand2);text-decoration:none">📷 看照片</a>`:""}</span></div>""")

# 5) 周报页：往期周报（服务端每周结算后写入）
sub("""      <div style="display:grid;grid-template-columns:1fr 1fr;gap:9px;margin:4px 0 6px">
        <button class="btn ghost" data-act="print">打印这周报告</button>""",
    """      ${(st.weekly && st.weekly.length) ? `<section class="card">
        <h4>往期周报 <span class="hint">每周一自动结算</span></h4>
        ${st.weekly.slice(-6).reverse().map(w=>`<div class="goal"><div class="ic">${w.check}天</div>
          <div class="tx">第 ${w.week} 周 · ${w.from}–${w.to}
            <small>新词 ${w.nw} 个 · 复习 ${w.rev} 次 · 累计已会 ${w.learned} 个</small></div></div>`).join("")}
      </section>` : ""}

      <div style="display:grid;grid-template-columns:1fr 1fr;gap:9px;margin:4px 0 6px">
        <button class="btn ghost" data-act="print">打印这周报告</button>""")

# 6) 与电脑上的服务通信（替换演示数据的启动逻辑）
API = r"""
/* ---------------- 与电脑上的服务通信 ---------------- */
let booted = false, saveTimer = null, saveChain = Promise.resolve(), lastSaved = "";
async function api(method, path, body, headers){
  const opt = {method, headers: Object.assign({}, headers || {})};
  if(body !== undefined) opt.body = body;
  const r = await fetch(path, opt);
  if(!r.ok) throw new Error(path + " -> " + r.status);
  const ct = r.headers.get("Content-Type") || "";
  return ct.includes("json") ? r.json() : null;
}
function hydrate(d){
  st.marks = new Map(Object.entries(d.marks || {}).map(([k,v]) => [+k, v]));
  st.checkins = new Set(d.checkins || []);
  st.quizzes = d.quizzes || [];
  st.daily = d.daily || {};
  st.weekly = d.weekly || [];
  st.quizWrong = d.quizWrong || [];
  Object.assign(st.settings, d.settings || {});
  const first = firstUnlearned();
  st.studyNo = first;
  lastSaved = JSON.stringify(serialize());
}
function serialize(){
  return {marks: Object.fromEntries(st.marks), checkins: [...st.checkins].sort(),
          quizzes: st.quizzes, daily: st.daily, settings: st.settings,
          quizWrong: st.quizWrong || []};
}
function queueSave(){
  if(!booted) return;
  clearTimeout(saveTimer);
  saveTimer = setTimeout(() => {
    const snap = JSON.stringify(serialize());
    if(snap === lastSaved) return;           // 没改动就不写盘
    saveChain = saveChain.then(() => api("PUT", "/api/data", snap,
      {"Content-Type": "application/json"})).then(() => { lastSaved = snap; })
      .catch(() => toast("没保存上：看一眼电脑上的窗口还开着没"));
  }, 300);
}
async function uploadPhoto(f){
  const box = screen.querySelector("#photothumb");
  const img = document.createElement("img");
  img.src = URL.createObjectURL(f);
  img.style.cssText = "width:100%;border-radius:10px;display:block";
  if(box){ box.innerHTML = ""; box.appendChild(img); }
  try{
    const r = await fetch("/api/photo", {method:"POST",
      headers:{"X-Filename": encodeURIComponent(f.name), "Content-Type": f.type || "application/octet-stream"},
      body: f});
    if(!r.ok) throw new Error(r.status);
    const j = await r.json();
    if(st.quizDraft) st.quizDraft.photo = j.path;
    toast("照片已存到电脑");
  }catch(err){
    toast("照片没传上，先存手机里也行");
  }
}
async function boot(){
  try{
    hydrate(await api("GET", "/api/data"));
  }catch(err){
    toast("连不上电脑上的程序，先离线记着（不会保存）");
  }
  booted = true; render();
}
const hash0 = location.hash.replace("#", "");
if(TABS.some(t => t.id === hash0)) st.tab = hash0;
if(hash0 === "settings") st.sheet = "settings";
boot();
"""

sub("""/* 初始化：预填一份演示进度，方便直接看效果；地址后加 #report / #quiz 可直达 */
seedDemo();
const hash0 = location.hash.replace("#","");
if(TABS.some(t=>t.id===hash0)) st.tab = hash0;
if(hash0==="settings") st.sheet = "settings";
render();""", API)

PROD_CSS = """/* ===== 正式版：整页就是应用，不再套手机壳 ===== */
html,body{height:100%;margin:0}
body.prod{background:#e7ecf5;display:block}
body.prod #screen{position:relative;width:100%;max-width:430px;height:100vh;height:100dvh;margin:0 auto;
  background:#f4f6fb;overflow:hidden;box-shadow:0 0 0 1px rgba(15,23,42,.05)}
@media (max-width:520px){
  body.prod{background:#f4f6fb}
  body.prod #screen{max-width:none;box-shadow:none}
}
body.prod .tabbar{padding-bottom:calc(12px + env(safe-area-inset-bottom))}
"""

# 兜底：脚本没跑起来时页面上要能看见原因，而不是一片空白
NOSCRIPT = ('<noscript><div style="padding:18px 16px;font:14px/1.7 sans-serif;background:#fff3f3;'
            'color:#7a2020">这个页面需要浏览器开着 JavaScript，请在设置里打开后刷新。</div></noscript>')

DIAG = """
<script>
(function(){
  function show(t){
    var d = document.createElement("div");
    d.style.cssText = "padding:14px 16px;font:13px/1.7 -apple-system,'Segoe UI',sans-serif;background:#fff3f3;color:#7a2020;border-bottom:1px solid #f0c9c9;word-break:break-all";
    d.textContent = t;
    document.body.insertBefore(d, document.body.firstChild);
  }
  window.addEventListener("error", function(e){
    show("加载出错：" + (e.message || "未知错误") + "（第 " + (e.lineno || "?") + " 行）· 浏览器：" + navigator.userAgent);
  });
  setTimeout(function(){
    var s = document.getElementById("screen");
    if(s && s.children.length === 0){ show("页面脚本没有跑起来 · 浏览器：" + navigator.userAgent); }
  }, 2500);
})();
</script>
"""

html = f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="theme-color" content="#1f3a8a">
<title>背单词 · 1604</title>
<style>{css}{PROD_CSS}</style>
</head>
<body class="prod">
<div id="screen"></div>
<div id="notes" hidden></div>
<div id="tabs" hidden></div>
{NOSCRIPT}
{DIAG}
<script>{js}</script>
</body>
</html>
"""

os.makedirs(OUT_DIR, exist_ok=True)
open(OUT, "w", encoding="utf-8").write(html)
print(f"wrote {OUT} {len(html.encode('utf-8'))} bytes, {len(words)} words")
