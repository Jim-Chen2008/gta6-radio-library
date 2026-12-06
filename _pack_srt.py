# -*- coding: utf-8 -*-
"""只打包字幕：music/ 与 blocks/<电台>/ 下同名 .srt（不含音频）"""
import json, os, sqlite3, zipfile, collections, hashlib

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, "GTA6_Radio_Library_subtitles.zip")
SRC_DB = r"C:/Users/Jim/Downloads/Radio_library_CHS.sqlite"


def ts(x):
    ms = int(round(x * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return "%02d:%02d:%02d,%03d" % (h, m, s, ms)


def main():
    h = open(os.path.join(BASE, "Radio_library_CHS_viewer.html"), encoding="utf-8").read()
    i = h.index("window.DATA=") + len("window.DATA=")
    j = h.index(";\nconst D", i)
    tracks = json.loads(h[i:j])["tracks"]

    con = sqlite3.connect("file:" + SRC_DB + "?mode=ro", uri=True)
    cues = collections.defaultdict(list)
    for n, a, b, src, zh in con.execute("select n,a,b,src,zh from cue order by n,a"):
        cues[n].append((a, b, src or "", zh or ""))

    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
        for t in tracks:
            pk = t.get("pk") or ""
            if not pk:
                continue
            body = []
            for k, (a, b, src, zh) in enumerate(cues.get(t["n"], []), 1):
                body += [str(k), "%s --> %s" % (ts(a), ts(b)), src, zh, ""]
            z.writestr(os.path.splitext(pk)[0] + ".srt", "\n".join(body).encode("utf-8-sig"))
    size = os.path.getsize(OUT)
    d = hashlib.sha256(open(OUT, "rb").read()).hexdigest()
    with zipfile.ZipFile(OUT) as z:
        n = len(z.namelist())
    print("完成 %s  %d 个 srt  %.1f MB" % (OUT, n, size / 2 ** 20))
    print("SHA256:", d)


if __name__ == "__main__":
    main()
