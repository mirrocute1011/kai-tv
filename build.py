#!/usr/bin/env python3
"""Kai TV 週頁建置：把 weeks/<週一日期>.json 與 channels.json 注入 template.html → index.html

用法：
  python3 build.py 2026-11-09          # 產出 index.html（給發布用）與 dist/2026-11-09.html（存檔）
  python3 build.py                     # 自動取 weeks/ 最新一週
"""
import json, sys, pathlib, re

ROOT = pathlib.Path(__file__).parent
weeks = sorted((ROOT / "weeks").glob("*.json"))
if not weeks:
    sys.exit("weeks/ 內沒有週資料")
target = (ROOT / "weeks" / f"{sys.argv[1]}.json") if len(sys.argv) > 1 else weeks[-1]
week = json.loads(target.read_text(encoding="utf-8"))
channels = json.loads((ROOT / "channels.json").read_text(encoding="utf-8"))
phonics = json.loads((ROOT / "phonics.json").read_text(encoding="utf-8")) if (ROOT / "phonics.json").exists() else {"track": []}
weekend = json.loads((ROOT / "weekend.json").read_text(encoding="utf-8")) if (ROOT / "weekend.json").exists() else {"zhuyin": [], "maths": [], "taiwan": []}
for tr in ("zhuyin", "maths", "taiwan"):
    for st in weekend.get(tr, []):
        for key in ("main", "extra"):
            if key in st: assert re.fullmatch(r"[\w-]{11}", st[key]["id"]), f"weekend ID 錯誤：{st}"
for st in phonics["track"]:
    for key in ("main", "extra"):
        if key in st: assert re.fullmatch(r"[\w-]{11}", st[key]["id"]), f"phonics ID 錯誤：{st}"

# 基本檢查：ID 格式、日期順序、每天至少一部 core
ids = set()
for d in week["days"]:
    cores = [v for v in d["videos"] if v.get("core")]
    assert cores, f"{d['date']} 沒有任何今日任務影片"
    for v in d["videos"]:
        assert re.fullmatch(r"[\w-]{11}", v["id"]), f"影片 ID 格式錯誤：{v}"
        assert v["id"] not in ids, f"重複影片：{v['id']}"
        ids.add(v["id"])

# ---- 每日總片長上限（Mirro 2026/11/30：不超過 45 分鐘，含發音軌與延伸） ----
CAP_MIN = 45
from datetime import date, timedelta
def _sec(s):
    p = [int(x) for x in s.split(":")]
    return p[0]*60+p[1] if len(p) == 2 else p[0]*3600+p[1]*60+p[2]
def _school_day_index(iso):
    a = date.fromisoformat(phonics.get("startDate", "2099-01-01")); b = date.fromisoformat(iso)
    if b < a: return -1
    n, d = 0, a
    while d < b:
        if d.weekday() < 5: n += 1
        d += timedelta(days=1)
    return n
print(f"{'日期':<12}{'任務':>6}{'延伸':>6}{'合計':>6}  (上限 {CAP_MIN} 分)")
over = []
for d in week["days"]:
    core = sum(_sec(v["len"]) for v in d["videos"] if v.get("core") and v.get("len"))
    bonus = sum(_sec(v["len"]) for v in d["videos"] if not v.get("core") and v.get("len"))
    i = _school_day_index(d["date"])
    if 0 <= i < len(phonics["track"]):
        st = phonics["track"][i]; core += _sec(st["main"]["len"]); bonus += _sec(st["extra"]["len"]) if "extra" in st else 0
    tot = core + bonus
    flag = "  ← 超過上限" if tot > CAP_MIN*60 else ""
    if tot > CAP_MIN*60: over.append(d["date"])
    print(f"{d['date']:<12}{core//60:>5} 分{bonus//60:>5} 分{tot//60:>5} 分{flag}")
assert not over, f"以下日期總片長超過 {CAP_MIN} 分鐘，請把延伸縮短或改短片：{over}"

tpl = (ROOT / "template.html").read_text(encoding="utf-8")
safe = lambda o: json.dumps(o, ensure_ascii=False).replace("</", "<\\/")
html = tpl.replace("/*__WEEK__*/", safe(week)).replace("/*__CHANNELS__*/", safe(channels)).replace("/*__PHONICS__*/", safe(phonics)).replace("/*__WEEKEND__*/", safe(weekend))
(ROOT / "index.html").write_text(html, encoding="utf-8")
(ROOT / "dist").mkdir(exist_ok=True)
(ROOT / "dist" / f"{week['weekStart']}.html").write_text(html, encoding="utf-8")
print(f"OK  {target.name} → index.html / dist/{week['weekStart']}.html  ({len(ids)} 部影片)")
