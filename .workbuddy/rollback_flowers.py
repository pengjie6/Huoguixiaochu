# -*- coding: utf-8 -*-
"""
回滚：把货架商品恢复成原始的超市商品模型
用法: python .workbuddy/rollback_flowers.py
"""
import os, glob, shutil, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)


def main():
    bak = '.workbuddy/backup_wares'
    if not os.path.isdir(bak):
        print('找不到备份目录', bak)
        return 1
    n = 0
    for d in sorted(os.listdir(bak)):
        src_dir = os.path.join(bak, d)
        dst_dir = os.path.join('Assets/Resources/Wares', d)
        if not os.path.isdir(src_dir):
            continue
        for f in os.listdir(src_dir):
            shutil.copy2(os.path.join(src_dir, f), os.path.join(dst_dir, f))
            n += 1
    print('已恢复 %d 个文件' % n)

    removed = 0
    for f in glob.glob('Assets/Mesh/Flower_*.asset') + glob.glob('Assets/Mesh/Flower_*.asset.meta'):
        os.remove(f)
        removed += 1
    if os.path.isdir('Assets/Textures/Flower'):
        shutil.rmtree('Assets/Textures/Flower')
        removed += 1
    m = 'Assets/Textures/Flower.meta'
    if os.path.exists(m):
        os.remove(m)
        removed += 1
    print('已删除 %d 个新增资源' % removed)
    print('回滚完成，Unity 重新导入即可')


if __name__ == '__main__':
    sys.exit(main())
