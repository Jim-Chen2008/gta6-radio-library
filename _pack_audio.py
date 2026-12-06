# -*- coding: utf-8 -*-
"""把 5,056 个音频 + 对应 SRT 打包成 zip
music/  : 1,639 个音频，平铺；每个音频旁边同名 .srt
blocks/ : 20 个电台文件夹，3,417 个音频 + 同名 .srt
"""
import csv, json, os, sqlite3, zipfile, hashlib, collections, time

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, "GTA6_Radio_Library_audio+srt.zip")
SRC_DB = r"C:/Users/Jim/Downloads/Radio_library_CHS.sqlite"
ROOTS = {"D": r"D:/viaudio", "C": r"C:/viaudio_video"}


def load_tracks():
    h = open(os.path.join(BASE, "Radio_library_CHS_viewer.html"), encoding="utf-8").read()
    i = h.index("window.DATA=") + len("window.DATA=")
    j = h.index(";\nconst D", i)
    return json.loads(h[i:j])["tracks"]


def load_cues():
    con = sqlite3.connect("file:" + SRC_DB + "?mode=ro", uri=True)
    out = collections.defaultdict(list)
    for n, a, b, src, zh in con.execute("select n,a,b,src,zh from cue order by n,a"):
        out[n].append((a, b, src or "", zh or ""))
    return out


def ts(x):
    ms = int(round(x * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return "%02d:%02d:%02d,%03d" % (h, m, s, ms)


def srt_text(cues):
    lines = []
    for i, (a, b, src, zh) in enumerate(cues, 1):
        lines.append(str(i))
        lines.append("%s --> %s" % (ts(a), ts(b)))
        if src:
            lines.append(src)
        if zh:
            lines.append(zh)
        lines.append("")
    return "\n".join(lines)


def main():
    tracks = load_tracks()
    cues = load_cues()
    blocks = [t for t in tracks if t["part"] == "blocks"]
    music = [t for t in tracks if t["part"] == "music"]

    radio = os.path.join(ROOTS["D"], "radio")
    folders = [d for d in os.listdir(radio) if os.path.isdir(os.path.join(radio, d))]
    by_station = collections.defaultdict(list)
    for d in folders:
        by_station[d.split(" ", 1)[1].strip()].append(d)
    for k in by_station:
        by_station[k].sort(key=lambda d: -len(os.listdir(os.path.join(radio, d))))

    entries = []   # (源绝对路径, zip 内路径, 序号)
    for t in blocks:
        a = t["a"]
        full = os.path.join(ROOTS["D"], a[2:].replace("/", os.sep))
        folder = a.split("/")[1] if a.startswith("D:radio/") else by_station[t["st"]][0]
        entries.append((full, "blocks/%s/%s" % (folder, os.path.basename(full)), t["n"]))
    for t in music:
        full = os.path.join(ROOTS["C"], t["a"][2:].replace("/", os.sep))
        entries.append((full, "music/%s" % os.path.basename(full), t["n"]))

    dup = [k for k, v in collections.Counter(z for _, z, _ in entries).items() if v > 1]
    miss = [f for f, _, _ in entries if not os.path.exists(f)]
    no_srt = [n for _, _, n in entries if not cues.get(n)]
    print("条目 %d（blocks %d / music %d），重名 %d，缺失 %d，无字幕 %d"
          % (len(entries), len(blocks), len(music), len(dup), len(miss), len(no_srt)))
    if dup or miss:
        print("重名样例:", dup[:3], "缺失样例:", miss[:3])
        return

    man = os.path.join(BASE, "打包清单.csv")
    with open(man, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["zip内路径", "字幕文件", "序号", "分区", "电台", "分类", "标题",
                    "时长(秒)", "字幕条数", "bank", "stream", "字节"])
        for t in blocks + music:
            a = t["a"]
            full = os.path.join(ROOTS["D" if a[0] == "D" else "C"], a[2:].replace("/", os.sep))
            if t["part"] == "blocks":
                folder = a.split("/")[1] if a.startswith("D:radio/") else by_station[t["st"]][0]
                z = "blocks/%s/%s" % (folder, os.path.basename(full))
            else:
                z = "music/%s" % os.path.basename(full)
            w.writerow([z, os.path.splitext(z)[0] + ".srt", t["n"], t["part"], t["st"], t["cat"],
                        t["t"], t["dur"], len(cues.get(t["n"], [])), t.get("bank", ""), t.get("sid", ""),
                        os.path.getsize(full)])

    readme = """GTA VI · Vice City Radio Library — 音频 + 字幕包
================================================
music/   1,639 个音频，平铺
blocks/  20 个电台文件夹，3,417 个音频
每个音频旁边有同名 .srt 字幕（英文原文 + 简体中文），例如：
  music/1a0e21000_00000000_Honey FM · talk_night.ogg
  music/1a0e21000_00000000_Honey FM · talk_night.srt

音频命名：<bank>_<parent>_<标题>.<ext>
字幕：UTF-8（带 BOM），SRT 格式，可被 PotPlayer / VLC / 剪映 直接读取
打包清单.csv 列出每个文件的序号/电台/标题/字幕条数/bank/stream/大小

用法：把这个压缩包解压到 Radio_library_CHS_viewer.html 同一目录，
      得到 music/ 与 blocks/ 两个文件夹，再双击「开始播放.bat」，
      页面会自动识别包内音频（地址栏 127.0.0.1:8777）。
      直接把 html 拖进浏览器也能看字幕，但浏览器限制读本地音频。

播放器与字幕库：https://github.com/Jim-Chen2008/gta6-radio-library
音频版权归 Rockstar Games / Take-Two，仅供个人学习研究，请勿公开分发。
"""
    readme = readme.replace("20 个电台文件夹", "%d 个电台文件夹" % len(folders))
    rd = os.path.join(BASE, "_pack_readme.txt")
    open(rd, "w", encoding="utf-8").write(readme)

    t0 = time.time()
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_STORED, allowZip64=True) as z:
        z.write(man, "打包清单.csv")
        z.write(rd, "README.txt")
        for k, (full, arc, n) in enumerate(entries, 1):
            z.write(full, arc)
            if cues.get(n):
                z.writestr(os.path.splitext(arc)[0] + ".srt",
                           srt_text(cues[n]).encode("utf-8-sig"))
            if k % 500 == 0:
                print("  写入 %d/%d  %.0fs" % (k, len(entries), time.time() - t0), flush=True)
    os.remove(rd)

    size = os.path.getsize(OUT)
    h = hashlib.sha256()
    with open(OUT, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    with zipfile.ZipFile(OUT) as z:
        names = z.namelist()
    print("完成: %s  %.2f GB  条目 %d（音频 %d + 字幕 %d）耗时 %.1f 分钟"
          % (OUT, size / 2 ** 30, len(names),
             sum(1 for x in names if x.endswith((".ogg", ".opus"))),
             sum(1 for x in names if x.endswith(".srt")),
             (time.time() - t0) / 60))
    print("SHA256:", h.hexdigest())


if __name__ == "__main__":
    main()
