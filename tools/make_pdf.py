#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""lesson.md + translation.md  ->  英汉对照精读 PDF（同时产出可编辑 docx）

用法：
    python make_pdf.py <lesson.md> [--zh translation.md] [--outdir DIR] [--no-pdf]

约定：
    lesson.md      <!-- article-start --> 段内用 "### A" 分段落；<!-- vocab-start --> 段内
                   每行 "- **词** /音标/ 词性 释义 — *例句*"；句型库为 "1. **英文**" + 缩进中文行。
    translation.md 每段 "### A" 下写 "**导读**：…" 与 "**译文**：…"（英文不重复，避免版本漂移）。
"""
from __future__ import annotations

import argparse
import os
import re
import sys

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

EN_FONT = "Georgia"
ZH_FONT = "Microsoft YaHei"
MONO_FONT = "Consolas"

INK = RGBColor(0x1B, 0x1B, 0x1B)
GRAY = RGBColor(0x6E, 0x6E, 0x6E)
LIGHT = RGBColor(0x8A, 0x8A, 0x8A)
ACCENT = RGBColor(0x9C, 0x3F, 0x1E)      # 砖红，用于段落字母与强调
ACCENT_HEX = "9C3F1E"
RULE_HEX = "D8D4CE"
SHADE_ZH = "F5F3EF"                      # 译文底色
SHADE_HEAD = "EFEBE4"                    # 表头底色

A4_W, A4_H = Cm(21.0), Cm(29.7)


# ---------------------------------------------------------------- 基础排版工具

def set_run(run, *, size=10.5, bold=False, italic=False, color=INK,
            en=EN_FONT, zh=ZH_FONT, spacing=None):
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = color
    run.font.name = en
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    rfonts.set(qn("w:ascii"), en)
    rfonts.set(qn("w:hAnsi"), en)
    rfonts.set(qn("w:eastAsia"), zh)
    if spacing is not None:                      # 字距（磅），用于小标签
        sp = OxmlElement("w:spacing")
        sp.set(qn("w:val"), str(int(spacing * 20)))
        rpr.append(sp)
    return run


def clean_md(s):
    """去掉 markdown 残留标记（加粗、斜体、行内代码）。"""
    s = re.sub(r"\*\*(.+?)\*\*", r"\1", s)
    s = re.sub(r"\*(.+?)\*", r"\1", s)
    s = s.replace("*", "").replace("`", "")
    return s.strip()


def para(doc_or_cell, *, before=0, after=0, line=1.0, align=None, indent_first=None,
         indent_left=None, indent_right=None, keep_next=False):
    p = doc_or_cell.add_paragraph()
    pf = p.paragraph_format
    pf.space_before = Pt(before)
    pf.space_after = Pt(after)
    pf.line_spacing = line
    if align is not None:
        p.alignment = align
    if indent_first is not None:
        pf.first_line_indent = indent_first
    if indent_left is not None:
        pf.left_indent = indent_left
    if indent_right is not None:
        pf.right_indent = indent_right
    pf.keep_with_next = keep_next
    pf.widow_control = True
    return p


def add_border(p, *, edge="left", color=ACCENT_HEX, size=12, space=8):
    pPr = p._p.get_or_add_pPr()
    bdr = pPr.find(qn("w:pBdr"))
    if bdr is None:
        bdr = OxmlElement("w:pBdr")
        pPr.append(bdr)
    el = OxmlElement(f"w:{edge}")
    el.set(qn("w:val"), "single")
    el.set(qn("w:sz"), str(size))
    el.set(qn("w:space"), str(space))
    el.set(qn("w:color"), color)
    bdr.append(el)


def add_shading(p, hex_color):
    pPr = p._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_color)
    pPr.append(shd)


def add_rule(p, color=RULE_HEX, size=8, edge="bottom", space=1):
    add_border(p, edge=edge, color=color, size=size, space=space)


def field(paragraph, code, *, size=8.5, color=LIGHT, en=EN_FONT):
    run = paragraph.add_run()
    set_run(run, size=size, color=color, en=en)
    fld = OxmlElement("w:fldSimple")
    fld.set(qn("w:instr"), code)
    r = OxmlElement("w:r")
    rpr = OxmlElement("w:rPr")
    sz = OxmlElement("w:sz"); sz.set(qn("w:val"), str(int(size * 2))); rpr.append(sz)
    col = OxmlElement("w:color"); col.set(qn("w:val"), "8A8A8A"); rpr.append(col)
    r.append(rpr)
    t = OxmlElement("w:t"); t.text = "1"
    r.append(t)
    fld.append(r)
    paragraph._p.append(fld)


# ---------------------------------------------------------------- 解析

def parse_lesson(path):
    text = open(path, encoding="utf-8").read()
    title_line = next((l for l in text.splitlines() if l.startswith("# ")), "# Lesson")
    title = title_line[2:].strip()

    def block(marker):
        m = re.search(rf"<!--\s*{marker}-start\s*-->(.*?)<!--\s*{marker}-end\s*-->", text, re.S)
        return m.group(1) if m else ""

    paras = []
    for m in re.finditer(r"^### ([A-Z])\s*\n(.+?)(?=^### |\Z)", block("article"), re.S | re.M):
        body = " ".join(l.strip() for l in m.group(2).strip().splitlines() if l.strip())
        paras.append((m.group(1), body))

    vocab = []
    for line in block("vocab").splitlines():
        line = line.strip()
        if not line.startswith("-"):
            continue
        m = re.match(r"-\s*\*\*(.+?)\*\*\s*(.*?)\s*—\s*\*(.+?)\*\s*$", line)
        if not m:
            continue
        head, example = m.group(1).strip(), m.group(3).strip()
        middle = m.group(2).strip()
        ipa = ""
        mi = re.match(r"(/[^/]+/)\s*(.*)$", middle)
        if mi:
            ipa, middle = mi.group(1), mi.group(2)
        pos = ""
        mp = re.match(r"((?:n|v|adj|adv|prep|phr|conj)\.)\s*(.*)$", middle)
        if mp:
            pos, middle = mp.group(1), mp.group(2)
        vocab.append({"term": head, "ipa": ipa, "pos": pos, "cn": middle, "example": example})

    patterns = []
    lines = text.splitlines()
    for i, line in enumerate(lines):
        m = re.match(r"^(\d)\.\s+\*\*(.+?)\*\*\s*$", line.strip())
        if not m:
            continue
        nxt = lines[i + 1].strip() if i + 1 < len(lines) else ""
        if not nxt or nxt.startswith(">"):
            continue
        cn, _, usage = nxt.partition("→")
        patterns.append({"n": m.group(1), "en": m.group(2).strip(),
                         "cn": cn.strip(), "usage": usage.strip()})

    words = sum(len(b.split()) for _, b in paras)
    mt = re.search(r"题材[：:]\s*([^｜|\n]+)", text)
    topic = mt.group(1).strip() if mt else ""

    tasks = []
    msec = re.search(r"^##\s*今日输出任务.*?$(.*?)(?=^##\s|\Z)", text, re.S | re.M)
    if msec:
        for line in msec.group(1).splitlines():
            m = re.match(r"^-\s*\[[ xX]\]\s*(.+)$", line.strip())
            if not m:
                continue
            body = m.group(1)
            mlab = re.match(r"\*\*(.+?)\*\*\s*[：:]\s*(.*)$", body)
            if mlab:
                tasks.append((mlab.group(1).strip(), clean_md(mlab.group(2))))
            else:
                tasks.append(("", clean_md(body)))

    return {"title": title, "paras": paras, "vocab": vocab, "patterns": patterns,
            "words": words, "topic": topic, "tasks": tasks}


def parse_translation(path, letters):
    zh = {}
    if not path or not os.path.exists(path):
        return {k: {"read": "", "cn": ""} for k in letters}
    text = open(path, encoding="utf-8").read()
    for m in re.finditer(r"^### ([A-Z])\s*\n(.*?)(?=^### |\Z)", text, re.S | re.M):
        body = m.group(2)
        read = re.search(r"\*\*导读\*\*[：:]\s*(.+?)(?:\n\n|\Z)", body, re.S)
        cn = re.search(r"\*\*译文\*\*[：:]\s*(.+?)(?:\n\n|\Z)", body, re.S)
        zh[m.group(1)] = {
            "read": " ".join(read.group(1).split()) if read else "",
            "cn": " ".join(cn.group(1).split()) if cn else "",
        }
    return {k: zh.get(k, {"read": "", "cn": ""}) for k in letters}


# ---------------------------------------------------------------- 组装文档

def parse_cn_title(path):
    if not path or not os.path.exists(path):
        return ""
    for line in open(path, encoding="utf-8"):
        m = re.match(r"^>\s*中文标题[：:]\s*(.+)$", line.strip())
        if m:
            return m.group(1).strip()
    return ""


def build_docx(lesson, zh, out_path, cn_title=""):
    raw_title = lesson["title"]
    day = raw_title.split("·")[0].strip()
    title_en = raw_title.split("·")[-1].strip()

    doc = Document()
    st = doc.styles["Normal"]
    st.font.name = EN_FONT
    st.font.size = Pt(10.5)
    st.element.rPr.rFonts.set(qn("w:eastAsia"), ZH_FONT)

    sec = doc.sections[0]
    sec.page_width, sec.page_height = A4_W, A4_H
    sec.top_margin, sec.bottom_margin = Cm(2.0), Cm(2.0)
    sec.left_margin, sec.right_margin = Cm(2.2), Cm(2.2)
    sec.header_distance, sec.footer_distance = Cm(1.2), Cm(1.1)
    text_w = sec.page_width - sec.left_margin - sec.right_margin

    # 页脚：左标题 / 右页码（用无框表格，避开 Footer 样式自带的居中制表位）
    fp = sec.footer.paragraphs[0]
    fp.paragraph_format.space_before = Pt(0)
    fp.paragraph_format.space_after = Pt(0)
    fp.paragraph_format.line_spacing = Pt(1)
    set_run(fp.add_run(""), size=1)

    ftbl = sec.footer.add_table(rows=1, cols=2, width=text_w)
    ftbl.autofit = False
    tblPr = ftbl._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}")
        if edge == "top":
            el.set(qn("w:val"), "single"); el.set(qn("w:sz"), "6"); el.set(qn("w:color"), RULE_HEX)
        else:
            el.set(qn("w:val"), "nil")
        borders.append(el)
    tblPr.append(borders)

    left_c, right_c = ftbl.rows[0].cells
    left_c.width, right_c.width = text_w - Cm(4.6), Cm(4.6)
    lp = left_c.paragraphs[0]
    lp.paragraph_format.space_before = Pt(4)
    set_run(lp.add_run("IELTS · 每天一篇 · 英汉对照"), size=8, color=LIGHT)
    rp = right_c.paragraphs[0]
    rp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    rp.paragraph_format.space_before = Pt(4)
    set_run(rp.add_run(day + "　·　"), size=8, color=LIGHT)
    field(rp, " PAGE ", size=8)

    # ---------- 封面区
    p = para(doc, after=2)
    set_run(p.add_run("IELTS ACADEMIC  ·  每日精读精听计划"), size=8.5, color=ACCENT, spacing=1.4)

    title_en = lesson["title"].split("·")[-1].strip()
    day = lesson["title"].split("·")[0].strip()
    p = para(doc, before=6, after=0, line=1.05)
    set_run(p.add_run(title_en), size=25, bold=True)

    if cn_title:
        p = para(doc, before=2, after=6)
        set_run(p.add_run(cn_title), size=13.5, color=GRAY, zh=ZH_FONT)

    topic = lesson.get("topic") or "阅读精读"
    meta = f"{day}　·　{lesson['words']} 词　·　A–E {len(lesson['paras'])} 段　·　题材：{topic}"
    p = para(doc, after=10)
    set_run(p.add_run(meta), size=8.5, color=GRAY)
    add_rule(p, color="C9C4BC", size=10, space=6)

    # ---------- 用法说明
    p = para(doc, before=4, after=8, line=1.5, indent_left=Cm(0.35), indent_right=Cm(0.35))
    add_shading(p, "FAF8F4")
    add_border(p, edge="left", color=ACCENT_HEX, size=18, space=6)
    set_run(p.add_run("怎么用　"), size=8.5, bold=True, color=ACCENT)
    set_run(p.add_run("先读英文、卡住再看译文——别反过来。每段读两遍：第一遍只抓主旨，"
                      "第二遍抠词块。译文是参考，不是标准答案；理解只要在逻辑上说得通、"
                      "细节上对得上原文，就算过关。回译练习：遮住英文，按中文把段落写回英文，再对照差异。"),
            size=9, color=RGBColor(0x44, 0x44, 0x44))

    # ---------- 一、原文与翻译
    heading(doc, "一", "原文与翻译", f"Paragraph by paragraph　·　{len(lesson['paras'])} 段")

    for letter, body in lesson["paras"]:
        t = zh.get(letter, {})
        # 字母 + 英文
        p = para(doc, before=12, after=0, line=1.6, align=WD_ALIGN_PARAGRAPH.JUSTIFY,
                 indent_left=Cm(0.35))
        add_border(p, edge="left", color=ACCENT_HEX, size=14, space=10)
        set_run(p.add_run(letter), size=11, bold=True, color=ACCENT)
        set_run(p.add_run("　"), size=11, color=ACCENT)
        set_run(p.add_run(body), size=11, color=INK)
        # 译文
        if t.get("cn"):
            p = para(doc, before=4, after=0, line=1.45, align=WD_ALIGN_PARAGRAPH.JUSTIFY,
                     indent_left=Cm(0.35), indent_right=Cm(0.35), indent_first=Cm(0.74),
                     keep_next=bool(t.get("read")))
            add_shading(p, SHADE_ZH)
            add_border(p, edge="left", color="C9C4BC", size=8, space=10)
            set_run(p.add_run(t["cn"]), size=10, color=RGBColor(0x33, 0x33, 0x33))
        # 导读
        if t.get("read"):
            p = para(doc, before=3, after=2, line=1.35, indent_left=Cm(0.35))
            set_run(p.add_run("导读　"), size=8, bold=True, color=ACCENT)
            set_run(p.add_run(t["read"]), size=8.5, color=GRAY)

    # ---------- 二、词块
    heading(doc, "二", "核心词块", f"{len(lesson['vocab'])} 个　·　先盖住右两列回想，再对照例句")

    rows = lesson["vocab"]
    table = doc.add_table(rows=1, cols=3)
    table.alignment = WD_TABLE_ALIGNMENT.LEFT
    table.autofit = False
    widths = (Cm(4.3), Cm(6.3), Cm(6.0))
    style_table(table, widths)

    hdr = table.rows[0].cells
    for i, (txt, al) in enumerate((("词　块", WD_ALIGN_PARAGRAPH.LEFT),
                                   ("释义", WD_ALIGN_PARAGRAPH.LEFT),
                                   ("例句", WD_ALIGN_PARAGRAPH.LEFT))):
        cell_format(hdr[i], fill=SHADE_HEAD, borders={"top": 8, "bottom": 6})
        p = hdr[i].paragraphs[0]
        p.paragraph_format.space_before = Pt(3)
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.keep_with_next = True
        set_run(p.add_run(txt), size=8, bold=True, color=RGBColor(0x55, 0x4E, 0x45))

    for idx, v in enumerate(rows):
        cells = table.add_row().cells
        last = idx == len(rows) - 1
        for c in cells:
            cell_format(c, fill="FFFFFF" if idx % 2 else "FBFAF8",
                        borders={"bottom": 6 if last else 2})
            c.paragraphs[0].paragraph_format.space_before = Pt(2.5)
            c.paragraphs[0].paragraph_format.space_after = Pt(2.5)
            c.paragraphs[0].paragraph_format.line_spacing = 1.15
            # 除最后一行外都与下一行绑定：整表放不下时一起挪到下一页，而不是被劈开
            c.paragraphs[0].paragraph_format.keep_with_next = not last

        p = cells[0].paragraphs[0]
        set_run(p.add_run(v["term"]), size=9.5, bold=True)
        if v["ipa"]:
            set_run(p.add_run("  " + v["ipa"]), size=7.5, color=LIGHT, en=EN_FONT)

        p = cells[1].paragraphs[0]
        if v["pos"]:
            set_run(p.add_run(v["pos"] + "  "), size=8, color=ACCENT)
        set_run(p.add_run(v["cn"]), size=9, color=RGBColor(0x33, 0x33, 0x33))

        p = cells[2].paragraphs[0]
        set_run(p.add_run(v["example"]), size=8.5, italic=True, color=RGBColor(0x4A, 0x4A, 0x4A))

    # ---------- 三、句型
    p = para(doc, before=12, after=2, keep_next=True)
    set_run(p.add_run("三　可迁移句型"), size=13, bold=True, color=ACCENT)
    set_run(p.add_run("　　Sentence patterns for writing"), size=8, color=LIGHT, spacing=0.8)
    add_rule(p, color="C9C4BC", size=8, space=4)

    for pat in lesson["patterns"]:
        p = para(doc, before=5, after=1, line=1.4, indent_left=Cm(0.35), keep_next=True)
        add_border(p, edge="left", color=ACCENT_HEX, size=12, space=8)
        set_run(p.add_run(pat["n"] + "　"), size=9.5, bold=True, color=ACCENT)
        set_run(p.add_run(pat["en"]), size=10, bold=True)

        p = para(doc, before=1, after=0, line=1.5, indent_left=Cm(0.75), keep_next=True)
        set_run(p.add_run(clean_md(pat["cn"])), size=9.5, color=RGBColor(0x33, 0x33, 0x33))

        if pat["usage"]:
            p = para(doc, before=1, after=2, line=1.4, indent_left=Cm(0.75))
            set_run(p.add_run("用法　"), size=8, bold=True, color=ACCENT)
            set_run(p.add_run(clean_md(pat["usage"])), size=8.5, color=GRAY)

    # ---------- 四、今日操作清单
    if lesson.get("tasks"):
        p = para(doc, before=14, after=2, keep_next=True)
        set_run(p.add_run("四　今日操作清单"), size=13, bold=True, color=ACCENT)
        set_run(p.add_run("　　Daily checklist"), size=8, color=LIGHT, spacing=0.8)
        add_rule(p, color="C9C4BC", size=8, space=4)
        for label, body in lesson["tasks"]:
            p = para(doc, before=2, after=1, line=1.45, indent_left=Cm(0.62))
            p.paragraph_format.first_line_indent = Cm(-0.62)
            set_run(p.add_run("□"), size=9.5, color=ACCENT)
            set_run(p.add_run("　"), size=9.5)
            if label:
                set_run(p.add_run(label), size=9, bold=True)
                set_run(p.add_run("　"), size=9)
            set_run(p.add_run(body), size=9, color=RGBColor(0x33, 0x33, 0x33))

    # ---------- 尾注
    p = para(doc, before=10, after=0, line=1.4)
    add_rule(p, color=RULE_HEX, size=6, edge="top", space=4)
    set_run(p.add_run("本文为雅思风格教学文本，文中数字与年份仅作阅读训练设置，写作引用时请自行核实来源。"
                      "　听力音频与题目见 study.html。"), size=8, color=LIGHT)

    doc.core_properties.title = f"{day} {title_en} · 英汉对照"
    doc.core_properties.author = "IELTS daily reading plan"
    doc.save(out_path)
    return out_path


def heading(doc, num, cn, sub):
    p = para(doc, before=14, after=2, keep_next=True)
    set_run(p.add_run(f"{num}　"), size=13, bold=True, color=ACCENT)
    set_run(p.add_run(cn), size=13, bold=True)
    set_run(p.add_run("　　" + sub), size=8, color=LIGHT, spacing=0.6)
    add_rule(p, color="C9C4BC", size=8, space=4)


def style_table(table, widths):
    tbl = table._tbl
    tblPr = tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}")
        if edge in ("top", "bottom"):
            el.set(qn("w:val"), "single"); el.set(qn("w:sz"), "10"); el.set(qn("w:color"), "3A3A3A")
        else:
            el.set(qn("w:val"), "nil")
        borders.append(el)
    tblPr.append(borders)
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    tblPr.append(layout)
    for row in table.rows:
        for i, c in enumerate(row.cells):
            c.width = widths[i]
        # 行内不允许跨页断开（跨页时整行推到下一页）
        trPr = row._tr.get_or_add_trPr()
        cant = OxmlElement("w:cantSplit")
        trPr.append(cant)
    # 跨页时重复表头
    hdr_tr = table.rows[0]._tr
    hdrPr = hdr_tr.get_or_add_trPr()
    th = OxmlElement("w:tblHeader")
    hdrPr.append(th)


def cell_format(cell, *, fill="FFFFFF", borders=None):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto"); shd.set(qn("w:fill"), fill)
    tcPr.append(shd)
    if borders:
        b = OxmlElement("w:tcBorders")
        for edge, sz in borders.items():
            el = OxmlElement(f"w:{edge}")
            if sz:
                el.set(qn("w:val"), "single"); el.set(qn("w:sz"), str(sz)); el.set(qn("w:color"), "3A3A3A")
            else:
                el.set(qn("w:val"), "nil")
            b.append(el)
        tcPr.append(b)
    mar = OxmlElement("w:tcMar")
    for edge, w in (("left", 90), ("right", 90), ("top", 40), ("bottom", 40)):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:w"), str(w)); el.set(qn("w:type"), "dxa")
        mar.append(el)
    tcPr.append(mar)


# ---------------------------------------------------------------- 导出 PDF

def export_pdf(docx_path, pdf_path):
    import win32com.client as win32
    word = win32.DispatchEx("Word.Application")
    word.Visible = False
    word.DisplayAlerts = 0
    try:
        doc = word.Documents.Open(os.path.abspath(docx_path), ReadOnly=False,
                                  AddToRecentFiles=False, Visible=False)
        pages = doc.ComputeStatistics(2)
        doc.ExportAsFixedFormat(
            OutputFileName=os.path.abspath(pdf_path), ExportFormat=17,
            OpenAfterExport=False, OptimizeFor=0, Range=0, Item=0,
            IncludeDocProps=True, KeepIRM=True, CreateBookmarks=1,
            DocStructureTags=True, BitmapMissingFonts=True, UseISO19005_1=False)
        doc.Close(False)
    finally:
        try:
            word.Quit()
        except Exception:          # 某些 Word 版本在文档关闭后已释放 Quit
            pass
    return pages


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("lesson")
    ap.add_argument("--zh", default=None)
    ap.add_argument("--outdir", default=None)
    ap.add_argument("--no-pdf", action="store_true")
    a = ap.parse_args(argv)

    lesson_path = os.path.abspath(a.lesson)
    outdir = a.outdir or os.path.dirname(lesson_path)
    os.makedirs(outdir, exist_ok=True)

    lesson = parse_lesson(lesson_path)
    zh_path = a.zh or os.path.join(os.path.dirname(lesson_path), "translation.md")
    zh = parse_translation(zh_path, [l for l, _ in lesson["paras"]])
    cn_title = parse_cn_title(zh_path)
    missing = [l for l, t in zh.items() if not t["cn"]]
    if missing:
        print(f"[warn] 缺少译文段落：{', '.join(missing)}（译文将留空）")

    stem = os.path.splitext(os.path.basename(lesson_path))[0]
    docx_path = os.path.join(outdir, f"{stem}_bilingual.docx")
    build_docx(lesson, zh, docx_path, cn_title)
    print(f"[docx] {docx_path}")

    if not a.no_pdf:
        pdf_path = os.path.join(outdir, f"{stem}_bilingual.pdf")
        try:
            pages = export_pdf(docx_path, pdf_path)
            print(f"[pdf ] {pdf_path}  ({pages} pages)")
        except Exception as exc:                    # Word 不可用时保留 docx
            print(f"[pdf ] 导出失败：{exc!r}\n        Word 不可用时可先交付 docx，或用 Word 手动另存为 PDF")
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
