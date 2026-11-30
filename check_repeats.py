#!/usr/bin/env python3
"""跨週重播檢查：列出在多週出現的影片，避免無意間重複排同一支。
用法：python3 check_repeats.py [新一週的週一日期]
  給日期 → 只檢查該週有哪幾支是舊週看過的（排片時用這個）。
  不給   → 列出所有跨週重複。
複習週／考試週刻意重播是可以的，但新單元週應該為 0。"""
import json, glob, sys, collections

weeks = {}
for f in sorted(glob.glob('weeks/*.json')):
    w = json.load(open(f, encoding='utf-8'))
    weeks[w['weekStart']] = {v['id']: f"{v['subject']}｜{v['title'][:40]}" for d in w['days'] for v in d['videos']}

target = sys.argv[1] if len(sys.argv) > 1 else None
if target:
    cur = weeks.get(target)
    if not cur: sys.exit(f'找不到 weeks/{target}.json')
    hits = []
    for vid, t in cur.items():
        prev = [wk for wk, vs in weeks.items() if wk < target and vid in vs]
        if prev: hits.append((t, prev))
    print(f'{target} 共 {len(cur)} 支，其中 {len(hits)} 支在舊週出現過：')
    for t, prev in hits: print(f'  {t:<48} ← {"、".join(prev)}')
    if not hits: print('  （無重複）')
else:
    seen = collections.defaultdict(list); title = {}
    for wk, vs in weeks.items():
        for vid, t in vs.items(): seen[vid].append(wk); title[vid] = t
    rep = {i: ws for i, ws in seen.items() if len(ws) > 1}
    print(f'影片總數 {len(seen)} 支，跨週重複 {len(rep)} 支')
    for i, ws in sorted(rep.items(), key=lambda x: -len(x[1])):
        print(f'  {len(ws)} 週 | {title[i]:<48} | {"、".join(ws)}')
