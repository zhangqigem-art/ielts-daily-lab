# -*- coding: utf-8 -*-
"""通用质检：PDF 逐页文本+坐标、译文完整性、study.html 内嵌要素与字典条数。"""
import json
import os
import re
import sys

import fitz

sys.stdout.reconfigure(encoding="utf-8")
day = sys.argv[1] if len(sys.argv) > 1 else "day08"
p = rf"D:\笔记\02_学习与课程\IELTS\ielts-daily-lab\{day}"
pdf = fitz.open(os.path.join(p, "lesson_bilingual.pdf"))
print("pages", pdf.page_count)

txt_all = ""
problems = []
for i, pg in enumerate(pdf):
    bl = [b for b in pg.get_text("blocks") if b[4].strip()]
    txt = pg.get_text()
    txt_all += txt
    head = bl[0][4].strip().replace("\n", " ")
    foot = bl[-1][4].strip().replace("\n", " ") if bl else ""
    over = [b[4][:25] for b in bl if b[2] > pg.rect.width - 36 or b[1] < 40]
    if f"· {day.upper().replace('DAY', 'Day ')} · {i + 1}" not in head:
        problems.append((i + 1, "header", head[:40]))
    if "\ufffd" in txt:
        problems.append((i + 1, "FFFD"))
    if over:
        problems.append((i + 1, "overflow", over))
    print(f"  p{i + 1}: head={head[:34]!r} tail={foot[:40]!r} over={over}")

lesson = open(os.path.join(p, "lesson.md"), encoding="utf-8").read()
art = lesson.split("<!-- article-start -->")[1].split("<!-- article-end -->")[0]
paras = re.split(r"^### ([A-E])\s*$", art, flags=re.M)
en = {paras[i]: paras[i + 1] for i in range(1, len(paras), 2)}

tr = open(os.path.join(p, "translation.md"), encoding="utf-8").read()
trs = re.split(r"^### ([A-E])\s*$", tr, flags=re.M)
zh = {trs[i]: trs[i + 1] for i in range(1, len(trs), 2)}

flat = re.sub(r"\s+", "", txt_all)
for L in "ABCDE":
    e = re.sub(r"\s+", "", en.get(L, ""))
    t = zh.get(L, "")
    z = re.search(r"\*\*译文\*\*：\s*(.+?)(?=\n\n|\Z)", t, re.S)
    d = re.search(r"\*\*导读\*\*：\s*(.+?)(?=\n\n|\Z)", t, re.S)
    for tag, body in (("EN", e), ("ZH", re.sub(r"\s+", "", z.group(1)) if z else ""),
                      ("RD", re.sub(r"\s+", "", d.group(1)) if d else "")):
        ok = body and flat.find(body[:30]) >= 0 and flat.find(body[-30:]) >= 0
        if not ok:
            problems.append((L, tag))
    print(f"  {L}: en={len(en.get(L, '').split())}w zh={'✓' if z else '✗'} dao={'✓' if d else '✗'}")

words = sum(len(v.split()) for v in en.values())
print("words", words)

d = json.load(open(os.path.join(p, "dict.json"), encoding="utf-8"))
html = open(os.path.join(p, "study.html"), encoding="utf-8").read()
print("dict", len(d), "zh", html.count('class="zh"'), "copy", html.count("data-copy"),
      "audio", html.count("<audio"), "limit", html.count("data-limit"))
if len(d) == 0 or html.count("<audio") != 3 or html.count('class="zh"') != 5:
    problems.append("html-elements")

print("PROBLEMS:", problems or "none")
