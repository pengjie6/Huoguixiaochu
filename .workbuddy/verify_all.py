# -*- coding: utf-8 -*-
import subprocess, io, json, os
from PIL import Image

BS = chr(92)
used = [p.replace(BS, '/') for p in json.load(open('.workbuddy/used_images_full.json', encoding='utf-8'))]
ads = ['AdSDK(1)/Resources/' + n for n in
       ['侧边栏 (2).png', '侧边栏底板.png', '修改侧边栏按钮图标 (1).png',
        '修改侧边栏按钮图标.png', '领取按钮.png', '按钮.png']]
allp = used + ads
bad, same, miss = [], [], []
for rel in allp:
    p = 'Assets/' + rel
    if not os.path.exists(p):
        miss.append(rel)
        continue
    old = subprocess.run(['git', 'show', 'HEAD:' + p], capture_output=True).stdout
    if not old:
        miss.append(rel + ' (HEAD missing)')
        continue
    if old == open(p, 'rb').read():
        same.append(rel)
    a = Image.open(io.BytesIO(old)); b = Image.open(p)
    if a.size != b.size or a.mode != b.mode:
        bad.append((rel, a.size, b.size, a.mode, b.mode))
print('checked:', len(allp))
print('size/mode mismatch:', len(bad), bad[:3])
print('identical to old:', len(same), same[:3])
print('missing:', len(miss), miss[:3])
