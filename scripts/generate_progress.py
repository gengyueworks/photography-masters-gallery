#!/usr/bin/env python3
"""Regenerate PROGRESS.md from disk truth and fix index.html counts.

2026-11-29 适配远端 klein blue 改版：
  - index.html 数据源由 `const photographers = [...]` 改为 `const MASTERS_DATA = [...]`
  - 图片目录由 `photographers/<slug>/images` 改为 `masters/<dir_name>/images`
  - 计数字段由 `count` 改为 `high_res_count`
  - 3 位大师（tim-walker / annie-leibovitz / vivian-maier）图片托管在
    raw.githubusercontent.com 独立仓库，本地无目录 → 保留记录值，不归零

用法：
    python3 scripts/generate_progress.py            # 正式写入
    DRY_RUN=1 python3 scripts/generate_progress.py  # 只打印，不写文件
"""
import json
import os
import re
import sys
from datetime import date

BASE = "/Volumes/拓展坞 1T2022/2 Codex-Workspace/Codex-Workspace-Main/32-AI高质量阅读库/摄影大师画廊"
DRY = os.environ.get("DRY_RUN") == "1"

master_json = os.path.join(BASE, "curated_masters.json")
idx_path = os.path.join(BASE, "index.html")

if not os.path.isfile(master_json):
    print(f"ERROR: curated_masters.json not found at {master_json}")
    sys.exit(1)

with open(master_json, encoding="utf-8") as f:
    data = json.load(f)

masters_root = os.path.join(BASE, "masters")
real_dirs = {}
if os.path.isdir(masters_root):
    real_dirs = {d.lower(): d for d in os.listdir(masters_root)
                 if os.path.isdir(os.path.join(masters_root, d))}

rows, remote_only = [], []
counts = {}          # dir_name -> 实际图片数（仅本地有目录的）
for m in data:
    dn = (m.get("dir_name") or "").strip()
    name = m.get("name_zh") or m.get("name_en") or dn
    if not dn:
        continue
    real = real_dirs.get(dn.lower())
    if real:
        imd = os.path.join(masters_root, real, "images")
        n = len(os.listdir(imd)) if os.path.isdir(imd) else 0
        counts[dn] = n
        rows.append((name, dn, n))
    else:
        n = int(m.get("high_res_count") or 0)
        remote_only.append((name, dn, n))
        rows.append((name, dn, n))

# ── 校准 index.html 的 high_res_count（只改本地有目录的条目）──
fixed = 0
if os.path.isfile(idx_path):
    with open(idx_path, encoding="utf-8") as f:
        idx = f.read()
    if "MASTERS_DATA" not in idx:
        print("WARN: MASTERS_DATA array not found in index.html（结构可能再次变化，跳过计数校准）")
    else:
        for dn, n in counts.items():
            pat = re.compile(r'("dir_name":\s*"' + re.escape(dn) + r'".{0,4000}?"high_res_count":\s*)(\d+)', re.S)
            def _sub(mo):
                global fixed
                if int(mo.group(2)) != n:
                    fixed += 1
                    return mo.group(1) + str(n)
                return mo.group(0)
            idx = pat.sub(_sub, idx, count=1)
    if fixed and not DRY:
        with open(idx_path, "w", encoding="utf-8") as f:
            f.write(idx)
    print(f"{'[DRY] 将' if DRY else '已'}校准 index.html 计数: {fixed} 处")

rows.sort(key=lambda x: -x[2])
total = sum(r[2] for r in rows)
today = date.today().isoformat()

lines = [
    "# 摄影大师画廊 · 进度总览",
    "",
    f"> 自动生成：`python3 scripts/generate_progress.py` ｜ 最近更新：{today}",
    "> 数据源：`curated_masters.json` + `masters/<dir>/images` 实际文件数",
    "",
    "## 当前状态",
    "",
    "| 指标 | 数值 |",
    "|------|------|",
    f"| 摄影师总数 | **{len(rows)}** |",
    f"| 作品图总数 | **{total}** |",
    f"| 本地有图片目录 | **{len(counts)}** 位 |",
    f"| 图床托管（本地无目录） | **{len(remote_only)}** 位 |",
    "| 数据存放 | 本地移动硬盘（约 6.3G），GitHub 只存代码/文档/进度 |",
    "",
    "## 全部摄影师（按作品数排序）",
    "",
    "| # | 摄影师 | 作品数 | 来源 |",
    "|---|--------|--------|------|",
]
for i, (n, s, c) in enumerate(rows, 1):
    src = "本地 masters/" if s in counts else "GitHub 图床"
    lines.append(f"| {i} | {n} | {c} | {src} |")

out = os.path.join(BASE, "PROGRESS.md")
if DRY:
    print("[DRY] PROGRESS.md 预览：")
    print("\n".join(lines))
else:
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"PROGRESS.md updated: {len(rows)} photographers, {total} images")
print(f"OK {len(rows)} photographers / {total} images / local={len(counts)} remote={len(remote_only)}")
