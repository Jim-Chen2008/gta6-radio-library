# -*- coding: utf-8 -*-
"""从 Radio_library_CHS.sqlite 导出 JSON 数据 + 单文件 HTML 播放器 + CSV 索引"""
import json, sqlite3, csv, os, collections, re, time

SRC = r"C:/Users/Jim/Downloads/Radio_library_CHS.sqlite"
OUT = os.path.dirname(os.path.abspath(__file__))

D_ROOT = r"D:/viaudio"
C_ROOT = r"C:/viaudio_video"

CAT_LABEL = {
    "speech":  ("台词 / 口播", "Speech"),
    "ident":   ("台标 / 呼号", "Station ID"),
    "banter":  ("闲聊 / 垫场", "Banter"),
    "talk":    ("谈话节目", "Talk"),
    "advert":  ("广告", "Advert"),
    "news":    ("新闻", "News"),
    "show":    ("栏目", "Show"),
    "podcast": ("播客", "Podcast"),
}


def build_audio_index(need_banks=None):
    """返回 {"bank|stream": 'D:相对路径'} 与 {bank: 'C:相对路径'}

    D 盘允许任意层级：<bank> <电台>/<stream>.opus、radio/<bank> <电台>/<bank>_<stream>_<标题>.opus 都能认。
    bank 优先取文件名前缀，取不到再看所在目录名。
    """
    d_idx, c_idx = {}, {}

    def scan_d(path, dir_bank):
        s, ext = os.path.splitext(os.path.basename(path))
        if ext.lower() not in (".opus", ".ogg"):
            return
        bank = dir_bank
        m = re.match(r"^([0-9a-f]{8,9})_", s, re.I)
        if m:
            bank = int(m.group(1), 16)
        if bank is None:
            return
        if need_banks and bank not in need_banks:
            return
        rel = os.path.relpath(path, D_ROOT).replace("\\", "/")
        for tok in re.findall(r"[0-9a-fA-F]{8}", s):
            d_idx.setdefault("%d|%s" % (bank, tok.lower()), "D:" + rel)
        d_idx.setdefault("%d|%s" % (bank, s.lower()), "D:" + rel)

    for entry in os.scandir(D_ROOT):
        if not entry.is_dir():
            continue
        m = re.match(r"^([0-9a-f]{8,9})\b", entry.name, re.I)
        dir_bank = int(m.group(1), 16) if m else None
        if dir_bank is not None and need_banks and dir_bank not in need_banks:
            continue
        for dp, dn, fn in os.walk(entry.path):
            for f in fn:
                scan_d(os.path.join(dp, f), dir_bank)

    for dp, dn, fn in os.walk(C_ROOT):
        if "_tmp" in dp:
            continue
        for f in fn:
            s, e = os.path.splitext(f)
            if e.lower() not in (".ogg", ".opus"):
                continue
            p0 = s.split("_")[0]
            if re.fullmatch(r"[0-9a-fA-F]{8,9}", p0):
                bank = int(p0, 16)
                if need_banks and bank not in need_banks:
                    continue
                c_idx.setdefault(bank, "C:" + os.path.relpath(os.path.join(dp, f), C_ROOT).replace("\\", "/"))
    return d_idx, c_idx


con = sqlite3.connect("file:" + SRC + "?mode=ro", uri=True)
cur = con.cursor()

tracks = []
station_count = collections.Counter()
cat_count = collections.Counter()
total_dur = 0.0

for n, tid, title, dur, info in cur.execute(
        "select n,id,title,duration,info from tracks order by n"):
    d = json.loads(info or "{}")
    refs = d.get("refs") or [{}]
    ref = refs[0]
    st = ref.get("station") or "Weazel News"
    pg = ref.get("program") or ""
    cats = d.get("categories") or []
    cat = cats[0] if cats else "other"
    ot = d.get("official_titles") or {}
    op = d.get("official_program_names") or {}
    q = (d.get("subtitle_edition") or {}).get("quality") or ""
    dur = dur or 0.0
    total_dur += dur
    station_count[st] += 1
    cat_count[cat] += 1
    tracks.append({
        "n": n, "t": title, "st": st, "pg": pg,
        "en": op.get("en") or st, "zh": op.get("zh-Hans") or st,
        "cat": cat, "dur": round(dur, 2), "cc": d.get("cue_count") or 0,
        "q": q, "tid": tid,
        "bank": d.get("bank") or d.get("bank_offset") or "",
        "sid": d.get("stream_id") or "",
        "stem": d.get("stem_id") or "",
        "parent": d.get("parent_stream_id") or "",
        "bsize": d.get("bank_size") or 0,
        "sidx": d.get("stream_index") if d.get("stream_index") is not None else "",
    })

D_IDX, C_IDX = build_audio_index({int(t["bank"], 16) for t in tracks if t["bank"]})

# 音频包内的相对路径：audio/music/ 与 audio/blocks/<电台文件夹>/
RADIO_DIR = os.path.join(D_ROOT, "radio")
FOLDER_BY_STATION = collections.defaultdict(list)
if os.path.isdir(RADIO_DIR):
    for _d in os.listdir(RADIO_DIR):
        if os.path.isdir(os.path.join(RADIO_DIR, _d)) and " " in _d:
            FOLDER_BY_STATION[_d.split(" ", 1)[1].strip()].append(_d)
    for _k in FOLDER_BY_STATION:
        FOLDER_BY_STATION[_k].sort(key=lambda x: -len(os.listdir(os.path.join(RADIO_DIR, x))))

have = 0
for t in tracks:
    b = t["bank"]
    s = t["stem"] if (t["stem"] and (not t["sid"] or t["sid"] == "00000000")) else t["sid"]
    p = ""
    if b and s:
        p = D_IDX.get("%d|%s" % (int(b, 16), s.lower()), "")
    if not p and b:
        p = C_IDX.get(int(b, 16), "")
    t["a"] = p
    t["esid"] = s
    t["src"] = "S" if p.startswith("D:") else ("B" if p else "")
    if not p:
        t["part"], t["fname"], t["pk"] = "", "", ""
    elif p.startswith("D:"):
        t["part"], t["fname"] = "blocks", os.path.basename(p[2:])
        rel = p[2:]
        if rel.startswith("radio/"):
            folder = rel.split("/")[1]
        else:
            cand = FOLDER_BY_STATION.get(t["st"]) or []
            folder = cand[0] if cand else "%s %s" % (b, t["st"])
        t["pk"] = "blocks/%s/%s" % (folder, os.path.basename(p))
    else:
        # C:\viaudio_video 下的导出（music_all 93h、weazel ok 等）全部来自 music 分区
        t["part"], t["fname"] = "music", os.path.basename(p[2:])
        t["pk"] = "music/%s" % os.path.basename(p)
    t["fsize"] = 0
    if p:
        abs_p = (D_ROOT if p.startswith("D:") else C_ROOT) + "/" + p[2:]
        try:
            t["fsize"] = os.path.getsize(abs_p)
        except OSError:
            pass
        have += 1

cues = collections.defaultdict(list)
for n, a, b, src, zh in cur.execute(
        "select n,a,b,src,zh from cue order by n,a"):
    cues[n].append([round(a, 2), round(b, 2), src or "", zh or ""])

stations = [{"k": k, "en": k, "zh": k, "c": v}
            for k, v in station_count.most_common()]
zh_of = {}
for t in tracks:
    if t["st"] and t["zh"] and t["st"] not in zh_of:
        zh_of[t["st"]] = t["zh"]
for s in stations:
    s["zh"] = zh_of.get(s["k"], s["k"])

cats = []
for k, v in cat_count.most_common():
    lab = CAT_LABEL.get(k, ("其他", "Other"))
    cats.append({"k": k, "zh": lab[0], "en": lab[1], "c": v})

payload = {
    "meta": {
        "file": os.path.basename(SRC),
        "tracks": len(tracks),
        "cues": sum(len(v) for v in cues.values()),
        "stations": len(stations),
        "hours": round(total_dur / 3600, 1),
        "withAudio": have,
        "streamAudio": sum(1 for t in tracks if t["src"] == "S"),
        "bankAudio": sum(1 for t in tracks if t["src"] == "B"),
        "edition": cur.execute("select value from meta where key='subtitle_edition'").fetchone()[0],
        "fingerprint": cur.execute("select value from meta where key='fingerprint'").fetchone()[0],
        "build": time.strftime("%Y-%m-%d %H:%M"),
    },
    "stations": stations,
    "cats": cats,
    "tracks": tracks,
    "cues": cues,
}

j = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")

with open(os.path.join(OUT, "Radio_library_CHS_tracks.csv"), "w",
          newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f)
    w.writerow(["序号", "电台/Station", "电台中文", "栏目/Program", "标题", "中文标题",
                "分类", "时长(秒)", "字幕条数", "字幕质量标注", "bank", "stream_id",
                "parent_stream", "bank_size", "audio_id", "分区", "源文件名", "音频路径"])
    for t in tracks:
        w.writerow([t["n"], t["st"], t["zh"], t["pg"], t["t"], t.get("zh"),
                    CAT_LABEL.get(t["cat"], ("其他",))[0], t["dur"], t["cc"], t["q"],
                    t["bank"], t.get("esid") or t["sid"], t["parent"], t["bsize"], t["tid"],
                    t["part"], t["fname"], t["a"]])

tpl = open(os.path.join(OUT, "_viewer_template.html"), encoding="utf-8").read()
html = tpl.replace("/*__DATA__*/", "window.DATA=" + j + ";")
with open(os.path.join(OUT, "Radio_library_CHS_viewer.html"), "w", encoding="utf-8") as f:
    f.write(html)

print("tracks:", len(tracks), "cues:", payload["meta"]["cues"],
      "hours:", payload["meta"]["hours"], "有音频:", have)
print("html MB:", round(os.path.getsize(os.path.join(OUT, "Radio_library_CHS_viewer.html")) / 1048576, 2))
