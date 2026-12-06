# -*- coding: utf-8 -*-
"""撤销 2026-12-06 的批量改名：读 已改名_对照表.csv 把名字还原回去。
用法：
    python 撤销改名.py          只预览，不动文件
    python 撤销改名.py --go     真正执行还原
配套备份目录：_rename_backup（改名前的完整副本，按 D/C 分目录）
"""
import csv, os, sys

BASE = os.path.dirname(os.path.abspath(__file__))
MAP = os.path.join(BASE, "已改名_对照表.csv")


def main():
    go = "--go" in sys.argv
    if not os.path.exists(MAP):
        print("找不到对照表：", MAP)
        return
    rows = list(csv.DictReader(open(MAP, encoding="utf-8-sig")))
    todo = [r for r in rows if os.path.exists(r["新路径"]) and not os.path.exists(r["旧路径"])]
    miss = [r for r in rows if not os.path.exists(r["新路径"])]
    print("对照表 %d 条；可还原 %d 条；新名已不存在 %d 条" % (len(rows), len(todo), len(miss)))
    if not go:
        for r in todo[:10]:
            print("  %s\n    -> %s" % (os.path.basename(r["新路径"]), os.path.basename(r["旧路径"])))
        print("\n这是预览。确认无误后加 --go 执行。")
        return
    ok = bad = 0
    for r in todo:
        try:
            if os.path.exists(r["旧路径"]):
                raise OSError("旧名已被占用")
            os.rename(r["新路径"], r["旧路径"])
            ok += 1
        except Exception as e:
            bad += 1
            print("失败:", r["新路径"], e)
    print("还原完成 %d 条，失败 %d 条" % (ok, bad))
    print("如需从备份恢复（极端情况）：把 _rename_backup 里的 D/、C/ 内容拷回各自盘根目录")


if __name__ == "__main__":
    main()
