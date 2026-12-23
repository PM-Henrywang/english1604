# -*- coding: utf-8 -*-
"""背单词 · 1604 —— 本地小服务（只用 Python 标准库）

用法：
    python server.py            # 默认 8765 端口
    python server.py 8800       # 指定端口

打开后：
    电脑   http://127.0.0.1:8765
    手机   http://<本机局域网IP>:8765   （需同一个 WiFi）

数据全部存在本目录 data/data.json；换电脑拷走这个文件夹即可。
"""
import json
import mimetypes
import os
import re
import socket
import sys
import threading
import time
from datetime import date, datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote, urlparse

ROOT = os.path.dirname(os.path.abspath(__file__))
WEB = os.path.join(ROOT, "web")
DATA_DIR = os.path.join(ROOT, "data")
PHOTO_DIR = os.path.join(DATA_DIR, "photos")
BACKUP_DIR = os.path.join(DATA_DIR, "backups")
DATA_FILE = os.path.join(DATA_DIR, "data.json")
LOG_FILE = os.path.join(DATA_DIR, "server.log")

LOCK = threading.Lock()

DEFAULT_SETTINGS = {"dailyNew": 15, "sample": 10, "reviewCap": 60, "reportDay": "周日 20:00"}


# ---------------------------------------------------------------- 数据
def blank():
    return {
        "meta": {"version": 1, "createdAt": date.today().isoformat()},
        "marks": {},
        "checkins": [],
        "quizzes": [],
        "daily": {},
        "settings": dict(DEFAULT_SETTINGS),
        "weekly": [],
        "quizWrong": [],
    }


def ensure_dirs():
    for d in (DATA_DIR, PHOTO_DIR, BACKUP_DIR):
        os.makedirs(d, exist_ok=True)


def load():
    if not os.path.exists(DATA_FILE):
        return blank()
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            d = json.load(f)
    except Exception:
        # 文件坏了：先把坏的留一份，再用空数据顶上
        try:
            os.replace(DATA_FILE, DATA_FILE + ".broken-" + datetime.now().strftime("%Y%m%d%H%M%S"))
        except OSError:
            pass
        return blank()
    base = blank()
    base.update({k: v for k, v in d.items() if k in base})
    base["settings"] = {**DEFAULT_SETTINGS, **(d.get("settings") or {})}
    return base


def save(data):
    ensure_dirs()
    # 每天第一次写盘前，留一份昨天的备份
    stamp = date.today().isoformat()
    bak = os.path.join(BACKUP_DIR, f"data-{stamp}.json")
    if os.path.exists(DATA_FILE) and not os.path.exists(bak):
        try:
            with open(DATA_FILE, "rb") as src, open(bak, "wb") as dst:
                dst.write(src.read())
        except OSError:
            pass
    tmp = DATA_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, DATA_FILE)
    prune_backups()


def prune_backups(keep=30):
    try:
        files = sorted(f for f in os.listdir(BACKUP_DIR) if f.startswith("data-") and f.endswith(".json"))
        for f in files[:-keep]:
            os.remove(os.path.join(BACKUP_DIR, f))
    except OSError:
        pass


def norm_keys(data):
    """把 marks 的键统一成字符串，checkins 去重排序。"""
    marks = {}
    for k, v in (data.get("marks") or {}).items():
        try:
            no = int(k)
        except (TypeError, ValueError):
            continue
        if 1 <= no <= 1604 and v in (1, 2, 3):
            marks[str(no)] = int(v)
    data["marks"] = marks
    data["checkins"] = sorted({c for c in (data.get("checkins") or []) if re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(c))})
    data["quizzes"] = [q for q in (data.get("quizzes") or []) if isinstance(q, dict)][-200:]
    data["daily"] = {k: v for k, v in (data.get("daily") or {}).items()
                     if re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(k)) and isinstance(v, dict)}
    data["settings"] = {**DEFAULT_SETTINGS, **(data.get("settings") or {})}
    data.setdefault("meta", {})["version"] = 1
    data["meta"]["updatedAt"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    return data


def settle_weeks(data):
    """新的一周开始时，把上一周结算成一条周报快照。"""
    today = date.today()
    this_mon = today - timedelta(days=today.weekday())
    prev_mon = this_mon - timedelta(days=7)
    prev_sun = this_mon - timedelta(days=1)
    y, w, _ = prev_mon.isocalendar()
    key = f"{y}-W{w:02d}"
    weekly = data.get("weekly") or []
    if any(item.get("week") == key for item in weekly):
        return data
    lo, hi = prev_mon.isoformat(), prev_sun.isoformat()
    check = sum(1 for c in data.get("checkins", []) if lo <= c <= hi)
    nw = sum(int(v.get("new", 0) or 0) for k, v in data.get("daily", {}).items() if lo <= k <= hi)
    rev = sum(int(v.get("rev", 0) or 0) for k, v in data.get("daily", {}).items() if lo <= k <= hi)
    if not (check or nw or rev):
        return data
    learned = sum(1 for v in data.get("marks", {}).values() if v == 1)
    weekly.append({
        "week": key,
        "from": f"{prev_mon.month}.{prev_mon.day}",
        "to": f"{prev_sun.month}.{prev_sun.day}",
        "check": check,
        "nw": nw,
        "rev": rev,
        "learned": learned,
    })
    data["weekly"] = weekly[-60:]
    return data


# ---------------------------------------------------------------- 工具
def lan_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except OSError:
        return "127.0.0.1"


def safe_name(name):
    name = unquote(name or "photo.jpg")
    name = os.path.basename(name)
    name = re.sub(r"[^\w.\-\u4e00-\u9fff]", "_", name)
    return name[:80] or "photo.jpg"


# ---------------------------------------------------------------- HTTP
class Handler(BaseHTTPRequestHandler):
    server_version = "Word1604/1.0"

    def log_message(self, fmt, *args):
        msg = fmt % args
        # 注意：pythonw 后台运行时 sys.stderr 是 None，直接写会抛异常，
        # 而 log_message 是在 send_response 里被调用的——一抛就整个响应发不出去，
        # 浏览器看到的就是 ERR_EMPTY_RESPONSE。所以这里只做"能写就写"。
        try:
            if sys.stderr is not None:
                sys.stderr.write("  %s  %s\n" % (datetime.now().strftime("%H:%M:%S"), msg))
        except Exception:
            pass
        # 同时写一份到 data/server.log：手机上打不开时，看这里就知道请求有没有到电脑
        try:
            ua = (self.headers.get("User-Agent") or "")[:140]
            line = "{}\t{}\t{}\n".format(
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                self.client_address[0], msg + "\t" + ua)
            ensure_dirs()
            if os.path.exists(LOG_FILE) and os.path.getsize(LOG_FILE) > 512 * 1024:
                os.replace(LOG_FILE, LOG_FILE + ".1")
            with open(LOG_FILE, "a", encoding="utf-8") as f:
                f.write(line)
        except Exception:
            pass

    # --- 小工具
    def _send(self, code, body=b"", ctype="text/plain; charset=utf-8", extra=None):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        if body:
            self.wfile.write(body)

    def _json(self, obj, code=200):
        self._send(code, json.dumps(obj, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

    def _read_body(self):
        n = int(self.headers.get("Content-Length") or 0)
        if n <= 0:
            return b""
        if n > 32 * 1024 * 1024:
            return b""
        return self.rfile.read(n)

    # --- 路由
    def do_GET(self):
        path = urlparse(self.path).path
        if path in ("/", "/index.html"):
            return self._serve_file(os.path.join(WEB, "app.html"), "text/html; charset=utf-8")
        if path.startswith("/api/"):
            pass
        else:
            # 其它静态文件（调试页、图标等）只允许落在 web 目录里
            rel = safe_name(path.lstrip("/"))
            candidate = os.path.join(WEB, rel)
            if os.path.isfile(candidate):
                return self._serve_file(candidate)
        if path == "/api/data":
            with LOCK:
                data = load()
                before = len(data.get("weekly") or [])
                settle_weeks(data)
                # 只有结算出新周报时才写盘，普通刷新不动文件
                if len(data.get("weekly") or []) != before:
                    save(data)
            return self._json(data)
        if path == "/ping":
            # 手机上先打开 http://<电脑IP>:8765/ping ，能看见 pong 说明网是通的
            return self._send(200, "pong".encode("ascii"), "text/plain; charset=utf-8")
        if path == "/api/info":
            return self._json({
                "lan": lan_ip(),
                "port": self.server.server_address[1],
                "dataFile": DATA_FILE,
                "logFile": LOG_FILE,
                "today": date.today().isoformat(),
            })
        if path.startswith("/photos/"):
            name = safe_name(path[len("/photos/"):])
            return self._serve_file(os.path.join(PHOTO_DIR, name))
        if path == "/favicon.ico":
            return self._send(204)
        return self._send(404, b"not found")

    def do_PUT(self):
        if urlparse(self.path).path != "/api/data":
            return self._send(404, b"not found")
        raw = self._read_body()
        try:
            incoming = json.loads(raw.decode("utf-8"))
            if not isinstance(incoming, dict):
                raise ValueError
        except Exception:
            return self._send(400, b"bad json")
        with LOCK:
            data = load()
            if self.headers.get("X-Replace") == "1":
                # 整份覆盖（清空重来、导入备份用）
                fresh = blank()
                fresh.update({k: v for k, v in incoming.items() if k != "meta"})
                data = fresh
            else:
                data.update({k: v for k, v in incoming.items() if k != "meta"})
            data = norm_keys(data)
            settle_weeks(data)
            save(data)
        return self._json({"ok": True, "savedAt": data["meta"]["updatedAt"]})

    def do_POST(self):
        if urlparse(self.path).path != "/api/photo":
            return self._send(404, b"not found")
        raw = self._read_body()
        if not raw:
            return self._send(400, b"empty")
        ensure_dirs()
        name = safe_name(self.headers.get("X-Filename"))
        stem, ext = os.path.splitext(name)
        if ext.lower() not in (".jpg", ".jpeg", ".png", ".webp", ".heic", ".gif"):
            ext = ".jpg"
        fname = f"{datetime.now().strftime('%Y%m%d-%H%M%S')}-{stem[:40]}{ext}"
        with open(os.path.join(PHOTO_DIR, fname), "wb") as f:
            f.write(raw)
        return self._json({"ok": True, "path": "photos/" + fname, "size": len(raw)})

    def _serve_file(self, full, ctype=None):
        if not os.path.isfile(full):
            return self._send(404, b"not found")
        ctype = ctype or mimetypes.guess_type(full)[0] or "application/octet-stream"
        with open(full, "rb") as f:
            body = f.read()
        self._send(200, body, ctype)


def pick_port(start):
    for p in range(start, start + 20):
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            s.bind(("0.0.0.0", p))
            s.close()
            return p
        except OSError:
            continue
    return start


def say(msg=""):
    """有控制台就打印；被 pythonw 后台启动（stdout 为 None）时写进 server.log。"""
    line = str(msg)
    try:
        if sys.stdout is not None:
            print(line, flush=True)
            return
    except Exception:
        pass
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except Exception:
        pass


def banner(port):
    ip = lan_ip()
    local = f"http://127.0.0.1:{port}"
    phone = f"http://{ip}:{port}"
    say()
    say("  背单词 · 1604  ——  已启动")
    say("  " + "-" * 46)
    say(f"  电脑上打开   {local}")
    say(f"  手机上打开   {phone}     （连同一个 WiFi）")
    say(f"  手机测连通   {phone}/ping   能看见 pong 就是通的")
    say(f"  数据存在     {DATA_FILE}")
    say(f"  访问日志     {LOG_FILE}")
    say("  " + "-" * 46)
    try:
        if sys.stdout is None:
            raise RuntimeError("no console")
        import segno  # 可选：装了就在终端打二维码，没装只显示网址
        qr = segno.make(phone)
        qr.terminal(compact=True, border=1)
    except Exception:
        say("  提示：手机直接输入上面的网址即可（或把网址发到手机）")
    say("  Ctrl + C 退出")
    say()


def main():
    import traceback

    # pythonw（无控制台）启动时 sys.stdout / sys.stderr 都是 None。
    # 库或异常回溯里任何一次直接写，都会把那次请求的响应打断，
    # 所以先把它们接进一个文件，兜住所有零散的 print / traceback。
    try:
        if sys.stdout is None or sys.stderr is None:
            ensure_dirs()
            null_sink = open(os.path.join(DATA_DIR, "console.log"), "a",
                             encoding="utf-8", buffering=1)
            if sys.stdout is None:
                sys.stdout = null_sink
            if sys.stderr is None:
                sys.stderr = null_sink
    except Exception:
        pass

    def _crash(exc_type, exc, tb):
        try:
            with open(os.path.join(DATA_DIR, "crash.log"), "a", encoding="utf-8") as f:
                f.write("".join(traceback.format_exception(exc_type, exc, tb)) + "\n")
        except Exception:
            pass

    sys.excepthook = _crash
    if hasattr(threading, "excepthook"):
        def _thread_crash(args):
            _crash(args.exc_type, args.exc_value, args.exc_traceback)
        threading.excepthook = _thread_crash

    port = 8765
    if len(sys.argv) > 1:
        try:
            port = int(sys.argv[1])
        except ValueError:
            pass
    # 已经有实例在跑就别起第二个（开机自启 + 手动双击会撞车）
    try:
        probe = socket.create_connection(("127.0.0.1", port), timeout=1.0)
        probe.settimeout(1.5)
        probe.sendall(b"GET /ping HTTP/1.0\r\nHost: 127.0.0.1\r\n\r\n")
        chunk = b""
        while len(chunk) < 4096:
            got = probe.recv(1024)
            if not got:
                break
            chunk += got
            if b"pong" in chunk:
                break
        probe.close()
        if b"pong" in chunk:
            say(f"  已经在运行了：http://127.0.0.1:{port}")
            return
    except OSError:
        pass
    port = pick_port(port)
    ensure_dirs()
    with LOCK:
        if not os.path.exists(DATA_FILE):
            save(blank())
    banner(port)
    httpd = ThreadingHTTPServer(("0.0.0.0", port), Handler)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        say("  已停止。数据都在 data 文件夹里，下次打开接着用。")
    finally:
        httpd.server_close()


if __name__ == "__main__":
    main()
