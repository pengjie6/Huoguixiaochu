# -*- coding: utf-8 -*-
"""回滚贴图压缩设置：从最近一次备份目录还原 .meta"""
import os, sys, shutil

ROOT = r"D:/unitystudy/project/huoguixiaochu"
BACKUP = os.path.join(ROOT, ".workbuddy/backup_meta_compress")


def latest():
    dirs = [os.path.join(BACKUP, d) for d in os.listdir(BACKUP)
            if os.path.isdir(os.path.join(BACKUP, d))]
    return max(dirs, key=os.path.getmtime) if dirs else None


def main():
    b = sys.argv[1] if len(sys.argv) > 1 else latest()
    if not b or not os.path.isdir(b):
        print("没有找到备份目录")
        return
    n = 0
    for dp, dn, fn in os.walk(b):
        for f in fn:
            if not f.endswith(".meta"):
                continue
            src = os.path.join(dp, f)
            rel = os.path.relpath(src, b)
            dst = os.path.join(ROOT, rel)
            if os.path.exists(dst):
                shutil.copy2(src, dst)
                n += 1
    print("已还原 %d 个 meta（来自 %s）" % (n, os.path.relpath(b, ROOT)))


if __name__ == "__main__":
    main()
