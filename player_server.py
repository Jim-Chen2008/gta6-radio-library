# -*- coding: utf-8 -*-
"""本地播放服务：把字幕页 + D/C 两处的音频一起供出去（只监听 127.0.0.1）"""
import os, sys, re, json, webbrowser, threading, urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

BASE = os.path.dirname(os.path.abspath(__file__))
ROOTS = {"D": r"D:\viaudio", "C": r"C:\viaudio_video"}
PAGE = "Radio_library_CHS_viewer.html"
MIME = {".html": "text/html; charset=utf-8", ".ogg": "audio/ogg", ".opus": "audio/ogg",
        ".js": "text/javascript", ".css": "text/css", ".csv": "text/csv; charset=utf-8"}
CHUNK = 1 << 16


def resolve(param):
    """D:相对路径 / C:相对路径 → 本地绝对路径；P:包内相对路径 → 页面同目录。越界返回 None"""
    if not param or len(param) < 3 or param[1] != ":":
        return None
    rel = param[2:].replace("\\", "/").lstrip("/")
    if param[0].upper() == "P":
        # 音频包解压到页面同目录时的相对路径：music/... 或 blocks/...
        full = os.path.normpath(os.path.join(BASE, rel))
        base_n = os.path.normpath(BASE).lower() + os.sep
        if not full.lower().startswith(base_n):
            return None
        if not (full.startswith(os.path.join(BASE, "music")) or full.startswith(os.path.join(BASE, "blocks"))):
            return None
        return full
    root = ROOTS.get(param[0].upper())
    if not root:
        return None
    full = os.path.normpath(os.path.join(root, rel))
    if not full.lower().startswith(os.path.normpath(root).lower() + os.sep):
        return None
    return full


def portable():
    """音频包是否就放在页面同目录（music/ + blocks/）"""
    return os.path.isdir(os.path.join(BASE, "music")) and os.path.isdir(os.path.join(BASE, "blocks"))


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        pass

    def do_GET(self):
        path = urllib.parse.urlparse(self.path).path
        query = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)

        if path in ("/", "/index.html", "/" + PAGE):
            return self.send_file(os.path.join(BASE, PAGE))
        if path == "/ping":
            body = json.dumps({"ok": True, "portable": portable()}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if path == "/audio":
            fp = resolve((query.get("p") or [""])[0])
            if not fp or not os.path.isfile(fp):
                return self.fail(404, "audio not found")
            return self.send_file(fp, transcode_ext=True)
        return self.fail(404, "not found")

    def fail(self, code, msg):
        body = msg.encode()
        self.send_response(code)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def send_file(self, fp, transcode_ext=False):
        try:
            size = os.path.getsize(fp)
        except OSError:
            return self.fail(404, "missing")
        ext = os.path.splitext(fp)[1].lower()
        ctype = MIME.get(ext, "application/octet-stream")

        start, end = 0, size - 1
        rng = self.headers.get("Range")
        partial = False
        if rng and size:
            m = re.match(r"bytes=(\d*)-(\d*)", rng)
            if m:
                if m.group(1):
                    start = int(m.group(1))
                    if m.group(2):
                        end = min(int(m.group(2)), size - 1)
                elif m.group(2):
                    start = max(0, size - int(m.group(2)))
                if start <= end and start < size:
                    partial = True
                else:
                    self.send_response(416)
                    self.send_header("Content-Range", "bytes */%d" % size)
                    self.send_header("Content-Length", "0")
                    self.end_headers()
                    return

        self.send_response(206 if partial else 200)
        self.send_header("Content-Type", ctype)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Cache-Control", "no-store")
        if partial:
            self.send_header("Content-Range", "bytes %d-%d/%d" % (start, end, size))
        self.send_header("Content-Length", str(end - start + 1))
        self.end_headers()
        if self.command == "HEAD":
            return
        with open(fp, "rb") as f:
            f.seek(start)
            left = end - start + 1
            while left > 0:
                buf = f.read(min(CHUNK, left))
                if not buf:
                    break
                try:
                    self.wfile.write(buf)
                except (BrokenPipeError, ConnectionResetError):
                    return
                left -= len(buf)


class Server(ThreadingHTTPServer):
    # 关掉地址复用：Windows 上默认允许两个进程同时绑同一端口，
    # 会导致旧实例继续抢占 8777，页面看起来永远是旧的。
    allow_reuse_address = False
    daemon_threads = True


def main():
    for port in range(8777, 8790):
        try:
            httpd = Server(("127.0.0.1", port), Handler)
            break
        except OSError:
            continue
    else:
        print("端口 8777-8789 都被占用，先关掉占用程序再试")
        input("按回车退出…")
        return

    url = "http://127.0.0.1:%d/%s" % (port, PAGE)
    page_path = os.path.join(BASE, PAGE)
    print("字幕播放器已启动：", url)
    print("页面目录：", BASE)
    try:
        print("页面文件：%s（%s 字节）" % (page_path, format(os.path.getsize(page_path), ",")))
    except OSError:
        print("页面文件缺失：", page_path)
    print("音频来源： D:\\viaudio   +   C:\\viaudio_video")
    print("关掉这个窗口即停止服务。\n")
    if not os.environ.get("NO_BROWSER"):
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
