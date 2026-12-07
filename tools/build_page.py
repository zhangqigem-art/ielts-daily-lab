"""Render dayNN/lesson.md into a standalone study page (dayNN/study.html).

    python tools/build_page.py day01/lesson.md

The page embeds the three MP3s from ./audio, keeps answers hidden behind a
toggle, and remembers checkbox progress in localStorage.
"""
from __future__ import annotations

import argparse
import html
import json
import os
import re

TRACKS = [
    ("listen", "正常语速", "盲听 + 精听"),
    ("slow", "慢速", "跟读 / 听写"),
    ("vocab", "词块", "跟读记忆"),
]

HEADINGS = [("题目", "questions"), ("答案", "answers"),
            ("词汇", "vocab"), ("句型", "patterns"), ("输出", "output")]


def inline(s: str) -> str:
    s = html.escape(s)
    s = re.sub("　{2,}", "<br>", s)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<![\w*])\*([^*\n]+)\*(?![\w*])", r"<em>\1</em>", s)
    return s


def parse_translation(path: str) -> dict[str, dict[str, str]]:
    """Read dayNN/translation.md -> {"A": {"read": 导读, "cn": 译文}, ...}."""
    out: dict[str, dict[str, str]] = {}
    if not os.path.exists(path):
        return out
    txt = open(path, encoding="utf-8").read()
    for m in re.finditer(r"^### ([A-E])\s*$(.*?)(?=^### |\Z)", txt, re.M | re.S):
        body = m.group(2)
        rd = re.search(r"\*\*导读\*\*[：:]\s*(.+?)(?=\n\n|\n\*\*|\Z)", body, re.S)
        cn = re.search(r"\*\*译文\*\*[：:]\s*(.+?)(?=\n\n|\Z)", body, re.S)
        out[m.group(1)] = {
            "read": " ".join(rd.group(1).split()) if rd else "",
            "cn": " ".join(cn.group(1).split()) if cn else "",
        }
    return out


def md_to_html(md: str, trans: dict[str, dict[str, str]] | None = None) -> tuple[str, str, str]:
    """Return (header_html, body_html, answers_html)."""
    trans = trans or {}
    body: list[str] = []
    answers: list[str] = []
    header: list[str] = []
    buf: list[str] = []
    in_answer = False
    in_header = True
    last_label = ""
    lines = md.splitlines()
    i = 0

    def flush_para() -> None:
        nonlocal buf, last_label
        if not buf:
            return
        text = " ".join(x.strip() for x in buf).strip()
        buf = []
        if not text:
            return
        is_para = bool(re.fullmatch(r"[A-E]", last_label))
        cls = ' class="para"' if is_para else ""
        target = answers if in_answer else body
        target.append(f"<p{cls}>{inline(text)}</p>")
        if is_para and not in_answer and last_label in trans:
            letter = last_label
            last_label = ""
            t = trans[letter]
            if t.get("cn"):
                body.append(f'<div class="zh">{inline(t["cn"])}</div>')
            if t.get("read"):
                body.append(f'<p class="zhread"><b>导读</b>{inline(t["read"])}</p>')
            body.append(
                '<details class="copy"><summary>抄写 / 默写这一段</summary>'
                f'<textarea data-copy="{letter}" rows="6" spellcheck="false" '
                'placeholder="看着上面的中文默写英文，或照着原文抄一遍；内容自动保存。">'
                "</textarea>"
                '<div class="copy-bar"><span>自动保存在本机浏览器，换设备不同步</span>'
                '<button class="copy-clr" type="button">清空</button></div></details>')

    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        if stripped.startswith("<!--"):
            if "answers-start" in stripped:
                flush_para()
                in_answer = True
            i += 1
            continue

        if stripped in ("---", "***"):
            flush_para()
            i += 1
            continue

        if stripped.startswith("# "):
            flush_para()
            header.append(f"<h1>{inline(stripped[2:].strip())}</h1>")
            i += 1
            continue

        if stripped.startswith("## "):
            flush_para()
            text = stripped[3:].strip()
            hid = ""
            if not in_answer:
                for key, ident in HEADINGS:
                    if key in text:
                        hid = f' id="{ident}"'
            (answers if in_answer else body).append(f"<h2{hid}>{inline(text)}</h2>")
            in_header = False
            i += 1
            continue

        if stripped.startswith("### "):
            flush_para()
            label = stripped[4:].strip()
            last_label = label
            target = answers if in_answer else body
            if re.fullmatch(r"[A-E]", label):
                target.append(f'<h3 class="plabel">{label}</h3>')
            else:
                target.append(f"<h3>{inline(label)}</h3>")
            i += 1
            continue

        if stripped.startswith("#### "):
            flush_para()
            target = answers if in_answer else body
            target.append(f"<h4>{inline(stripped[5:].strip())}</h4>")
            i += 1
            continue

        if stripped.startswith(">"):
            flush_para()
            quote = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                quote.append(lines[i].strip()[1:].strip())
                i += 1
            q = "<br>".join(inline(x) for x in quote if x)
            if in_header:
                header.append(f'<p class="lede">{q}</p>')
            else:
                (answers if in_answer else body).append(f"<blockquote>{q}</blockquote>")
            continue

        if stripped.startswith("|"):
            flush_para()
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-{2,}:?", c) for c in cells):
                    rows.append(cells)
                i += 1
            target = answers if in_answer else body
            out = ['<div class="tw"><table>']
            for n, row in enumerate(rows):
                tag = "th" if n == 0 else "td"
                out.append("<tr>" + "".join(f"<{tag}>{inline(c)}</{tag}>" for c in row) + "</tr>")
            out.append("</table></div>")
            target.append("".join(out))
            continue

        m = re.match(r"^(\d+)\.\s+(.*)$", stripped)
        if m:
            flush_para()
            items = []
            while i < len(lines):
                mm = re.match(r"^(\d+)\.\s+(.*)$", lines[i].strip())
                if not mm:
                    break
                items.append(mm.group(2))
                i += 1
            target = answers if in_answer else body
            target.append("<ol>" + "".join(f"<li>{inline(x)}</li>" for x in items) + "</ol>")
            continue

        if stripped.startswith("- "):
            flush_para()
            items = []
            while i < len(lines) and lines[i].strip().startswith("- "):
                items.append(lines[i].strip()[2:])
                i += 1
            target = answers if in_answer else body
            out = []
            for it in items:
                cm = re.match(r"^\[( |x|X)\]\s+(.*)$", it)
                if cm:
                    out.append(f'<li class="task"><label><input type="checkbox"> '
                               f'<span>{inline(cm.group(2))}</span></label></li>')
                else:
                    out.append(f"<li>{inline(it)}</li>")
            cls = "tasks" if any('class="task"' in o for o in out) else ""
            target.append(f'<ul class="{cls}">' + "".join(out) + "</ul>")
            continue

        if not stripped:
            flush_para()
            i += 1
            continue

        buf.append(line)
        i += 1

    flush_para()
    return "".join(header), "".join(body), "".join(answers)


CSS = """
:root{
  --paper:#f7f3ec; --card:#fffdf9; --ink:#1f1c18; --mid:#5d554b; --faint:#8d8478;
  --line:#e2d9cb; --accent:#9d4b2c; --accent-soft:#f2e4d9;
  --serif:"Georgia","Iowan Old Style","Songti SC","Times New Roman",serif;
  --sans:-apple-system,"Segoe UI","PingFang SC","Microsoft YaHei",sans-serif;
}
*{box-sizing:border-box}
body{margin:0;background:var(--paper);color:var(--ink);font-family:var(--sans);
  line-height:1.75;-webkit-font-smoothing:antialiased}
.wrap{max-width:820px;margin:0 auto;padding:0 22px 120px}
header.top{padding:52px 0 24px;border-bottom:1px solid var(--line)}
h1{font-family:var(--serif);font-size:1.95rem;line-height:1.3;margin:0 0 14px;letter-spacing:-.01em}
.lede{color:var(--mid);font-size:.9rem;margin:0;line-height:2.05}
nav{display:flex;gap:18px;flex-wrap:wrap;margin-top:22px;font-size:.82rem;letter-spacing:.06em}
nav a{color:var(--faint);text-decoration:none;border-bottom:1px solid transparent;padding-bottom:2px}
nav a:hover{color:var(--accent);border-color:var(--accent)}
h2{font-family:var(--serif);font-size:1.28rem;margin:56px 0 18px;padding-bottom:10px;
  border-bottom:1px solid var(--line)}
h3{font-size:.95rem;margin:28px 0 10px;color:var(--accent);letter-spacing:.04em}
h4{font-size:.9rem;margin:26px 0 10px;color:var(--mid);font-weight:600;letter-spacing:.02em}
p{margin:0 0 16px;font-size:1rem}
.article{font-family:var(--serif);font-size:1.085rem;line-height:1.95;margin-top:26px}
.plabel{font-family:var(--sans);font-size:.72rem;font-weight:700;color:#fff;background:var(--accent);
  width:22px;height:22px;line-height:22px;text-align:center;border-radius:3px;margin:34px 0 -4px}
.para{margin-bottom:14px}
.para:hover{background:linear-gradient(90deg,var(--accent-soft) 0,transparent 65%)}
blockquote{margin:20px 0;padding:14px 18px;background:var(--card);border-left:3px solid var(--accent);
  color:var(--mid);font-size:.92rem;border-radius:0 4px 4px 0}
code{background:#efe8dc;padding:1px 5px;border-radius:3px;font-size:.88em}
.tw{overflow-x:auto;margin:18px 0}
table{border-collapse:collapse;width:100%;font-size:.89rem;background:var(--card)}
th,td{border:1px solid var(--line);padding:9px 12px;text-align:left;vertical-align:top}
th{background:#f1e9dd;font-weight:600;color:var(--mid);white-space:nowrap}
ul,ol{padding-left:22px;margin:0 0 18px}
li{margin-bottom:8px;font-size:.97rem}
ul.tasks{list-style:none;padding-left:0}
ul.tasks li{margin-bottom:12px}
ul.tasks label{display:flex;gap:10px;align-items:flex-start;cursor:pointer;font-size:.97rem}
ul.tasks input{margin-top:6px;accent-color:var(--accent);width:16px;height:16px;flex:none}
ul.tasks input:checked+span{color:var(--faint);text-decoration:line-through}
.player{position:sticky;top:0;z-index:9;background:rgba(247,243,236,.95);
  backdrop-filter:blur(8px);border-bottom:1px solid var(--line);padding:10px 0}
.player .wrap{padding-bottom:0;max-width:none}
.tracks{display:flex;gap:12px;row-gap:10px;flex-wrap:wrap;align-items:center}
.track{flex:0 0 auto;display:flex;align-items:center;gap:9px;background:var(--card);border:1px solid var(--line);
  border-radius:999px;padding:5px 14px 5px 12px}
.track span{font-size:.76rem;color:var(--mid);white-space:nowrap}
.track b{font-size:.78rem;font-weight:600;white-space:nowrap}
audio{height:30px;width:180px;flex:none}
.answers{display:none}
.answers.on{display:block}
/* ---- 答案模式：原文下方补中文 + 抄写/默写框 ---- */
.zh,.zhread,.copy{display:none}
body.showzh .zh{display:block;margin:-2px 0 14px;padding:10px 14px;background:var(--card);
  border-left:2px solid var(--accent-soft);color:var(--mid);font-family:var(--sans);
  font-size:.93rem;line-height:1.85;border-radius:0 3px 3px 0}
body.showzh .zhread{display:block;margin:-6px 0 18px;color:var(--faint);font-size:.82rem;
  line-height:1.75}
body.showzh .zhread b{color:var(--accent);font-weight:600;margin-right:8px;letter-spacing:.08em}
body.showzh .copy{display:block;margin:0 0 26px}
.copy summary{cursor:pointer;font-size:.82rem;color:var(--faint);letter-spacing:.04em;
  list-style:none;padding:5px 0}
.copy summary::-webkit-details-marker{display:none}
.copy summary::before{content:"▸ ";color:var(--accent)}
.copy[open] summary::before{content:"▾ "}
.copy summary:hover{color:var(--accent)}
.copy textarea{display:block;width:100%;margin-top:8px;padding:12px 14px;font-family:var(--serif);
  font-size:1rem;line-height:2.05;color:var(--ink);border:1px solid var(--line);border-radius:4px;
  resize:vertical;min-height:132px;
  background:repeating-linear-gradient(var(--card) 0 40px,var(--line) 40px 41px)}
.copy textarea:focus{outline:none;border-color:var(--accent)}
.copy-bar{display:flex;justify-content:space-between;align-items:center;gap:12px;margin-top:7px;
  font-size:.74rem;color:var(--faint)}
.copy-clr{border:1px solid var(--line);background:transparent;color:var(--faint);border-radius:999px;
  padding:3px 12px;font-size:.74rem;cursor:pointer;font-family:var(--sans);white-space:nowrap}
.copy-clr:hover{color:var(--accent);border-color:var(--accent)}
.toggle{position:fixed;right:22px;bottom:22px;z-index:20;background:var(--accent);color:#fff;border:0;
  border-radius:999px;padding:12px 20px;font-size:.85rem;letter-spacing:.04em;cursor:pointer;
  box-shadow:0 6px 20px rgba(157,75,44,.28);font-family:var(--sans)}
.toggle:hover{background:#863d22}
/* ---- 第一遍做题倒计时 ---- */
.timer{margin-left:auto;display:flex;align-items:center;gap:9px;background:var(--card);
  border:1px solid var(--line);border-radius:999px;padding:5px 12px 5px 15px;
  transition:border-color .25s,background .25s}
.t-clock{font-family:var(--serif);font-size:1.06rem;line-height:1;color:var(--ink);
  font-variant-numeric:tabular-nums;letter-spacing:.02em;min-width:60px;text-align:center}
.timer.warn{border-color:#d9a273;background:#fdf5ec}
.timer.warn .t-clock{color:#b3541e}
.timer.done{border-color:#b23a2e;background:#fbeeec;animation:tick-pulse 1.05s ease-in-out 2}
.timer.done .t-clock{color:#b23a2e}
@keyframes tick-pulse{50%{transform:scale(1.035)}}
.t-btn{border:0;background:var(--accent);color:#fff;border-radius:999px;padding:6px 15px;
  font-size:.78rem;letter-spacing:.03em;cursor:pointer;font-family:var(--sans);white-space:nowrap}
.t-btn:hover{background:#863d22}
.t-btn.ghost{background:transparent;color:var(--faint);border:1px solid var(--line);padding:5px 12px}
.t-btn.ghost:hover{color:var(--accent);border-color:var(--accent);background:transparent}
.t-hint{font-size:.72rem;color:var(--faint);white-space:nowrap;padding-right:2px}
@media (max-width:700px){.track audio{width:132px}h1{font-size:1.5rem}.article{font-size:1rem}
  .t-hint{display:none}.timer{margin-left:0;width:100%;justify-content:space-between}}
@media print{.toggle,.player,nav,.copy{display:none}.answers{display:block}
  body.showzh .zh,body.showzh .zhread{display:block}}
/* ---- 划词标注 + 右侧生词本 ---- */
:root{--hl:rgba(217,161,60,.30);--hl-edge:rgba(181,124,26,.85)}
mark{background:var(--hl);color:inherit;border-bottom:1px solid var(--hl-edge);
  padding:0 1px;border-radius:2px;cursor:pointer;scroll-margin-top:96px}
mark.flash{animation:mk-flash 1.5s ease-out}
@keyframes mk-flash{0%,40%{background:rgba(157,75,44,.55)}100%{background:var(--hl)}}
mark.fresh{animation:mk-fresh .55s ease-out}
@keyframes mk-fresh{0%{background:rgba(157,75,44,.5)}100%{background:var(--hl)}}
body.dict-open .wrap{margin-right:344px}
/* 划词浮卡 */
.vpop{position:absolute;z-index:40;display:none;width:300px;background:var(--card);
  border:1px solid var(--line);border-radius:8px;box-shadow:0 12px 34px rgba(31,28,24,.16);
  padding:12px 13px 10px;font-size:.85rem;line-height:1.6;color:var(--ink)}
.vpop .phead{display:flex;align-items:baseline;gap:8px;border-bottom:1px solid var(--line);
  padding-bottom:7px;margin-bottom:2px}
.vpop .pw{font-family:var(--serif);font-size:1.08rem;font-weight:700;color:var(--accent)}
.vpop .pstat{font-size:.7rem;color:var(--ok,#3f6b4f);margin-left:auto;font-family:var(--sans)}
.vpop .ph,.vpop .lemma{font-family:var(--sans);font-size:.75rem;color:var(--faint)}
.vpop .lemma{font-size:.72rem;opacity:.85}
.vpop .sec{margin-top:7px}
.vpop .sec b{display:block;font-size:.64rem;letter-spacing:.1em;color:var(--faint);
  text-transform:uppercase;margin-bottom:2px}
.vpop .ln{font-size:.82rem;line-height:1.55}
.vpop .ln em{font-style:normal;color:var(--accent);margin-right:5px}
.vpop .ln.miss,.dcard .ln.miss{color:var(--faint);font-size:.78rem}
.vpop .ex{font-size:.78rem;color:var(--mid)}
.vpop .ex i{font-style:normal;display:block;color:var(--faint);font-size:.74rem}
.vpop.tall .ex{display:none}
.pacts{display:flex;gap:6px;margin-top:10px;align-items:center}
.pacts button{border:1px solid var(--line);background:transparent;color:var(--mid);border-radius:999px;
  padding:4px 11px;font-size:.74rem;font-family:var(--sans);cursor:pointer;white-space:nowrap}
.pacts .padd{background:#1f1c18;border-color:#1f1c18;color:#fff}
.pacts .padd:hover{background:var(--accent);border-color:var(--accent)}
.pacts .padd:disabled{background:transparent;color:var(--faint);border-color:var(--line);cursor:default}
.pacts .pother:hover,.pacts .pclose:hover{color:var(--accent);border-color:var(--accent)}
.pacts .pclose{margin-left:auto;border:0;font-size:1rem;line-height:1;padding:2px 6px;color:var(--faint)}
.dexp{border:1px solid var(--line);background:transparent;color:var(--mid);border-radius:999px;
  padding:4px 12px;margin-top:8px;font-size:.72rem;font-family:var(--sans);cursor:pointer}
.dexp:hover{color:var(--accent);border-color:var(--accent)}
.vfab{position:fixed;right:22px;bottom:78px;z-index:20;display:flex;flex-direction:column;gap:8px;align-items:flex-end}
.vfab button{border:1px solid var(--line);background:var(--card);color:var(--mid);border-radius:999px;
  padding:8px 15px;font-size:.8rem;cursor:pointer;font-family:var(--sans);white-space:nowrap;
  box-shadow:0 3px 12px rgba(31,28,24,.07)}
.vfab button:hover{color:var(--accent);border-color:var(--accent)}
.vfab .cnt{display:inline-block;min-width:18px;margin-left:5px;background:var(--accent);color:#fff;
  border-radius:999px;font-size:.7rem;line-height:18px;text-align:center;padding:0 5px}
.dict{position:fixed;top:0;right:0;width:332px;height:100vh;z-index:30;display:flex;flex-direction:column;
  background:var(--card);border-left:1px solid var(--line);box-shadow:-8px 0 28px rgba(31,28,24,.07);
  transform:translateX(104%);transition:transform .22s ease}
body.dict-open .dict{transform:none}
.dict h4{margin:0;padding:16px 18px 12px;font-family:var(--serif);font-size:1rem;color:var(--ink);
  border-bottom:1px solid var(--line);display:flex;justify-content:space-between;align-items:center}
.dict h4 span{font-family:var(--sans);font-size:.72rem;color:var(--faint);letter-spacing:.04em}
.dclose{border:0;background:transparent;color:var(--faint);font-size:1.1rem;cursor:pointer;line-height:1}
.dclose:hover{color:var(--accent)}
.dbody{flex:1;overflow-y:auto;padding:14px 18px 24px}
.dcard{border:1px solid var(--line);border-radius:6px;padding:12px 13px;margin-bottom:11px;background:#fffefb;
  scroll-margin-top:14px}
.dcard .dw{font-family:var(--serif);font-size:1.06rem;font-weight:700;color:var(--accent)}
.dcard .ph{font-family:var(--sans);font-size:.76rem;color:var(--faint);margin-left:8px}
.dcard .sec{margin-top:9px}
.dcard .sec b{display:block;font-size:.68rem;letter-spacing:.1em;color:var(--faint);font-weight:600;
  text-transform:uppercase;margin-bottom:3px}
.dcard .ln{font-size:.85rem;line-height:1.65;color:var(--ink)}
.dcard .ln em{font-style:normal;color:var(--accent);margin-right:5px;font-family:var(--sans);font-size:.78rem}
.dcard .ex{font-size:.82rem;line-height:1.6;color:var(--mid);margin-top:2px}
.dcard .ex i{color:var(--faint);font-style:normal;display:block;font-size:.78rem}
.dcard .ctx{font-size:.8rem;line-height:1.6;color:var(--mid);background:var(--accent-soft);
  border-radius:3px;padding:6px 8px;margin-top:9px}
.dcard .ctx mark{background:rgba(157,75,44,.22);border-bottom:0;cursor:auto}
.dcard .acts{display:flex;gap:7px;margin-top:10px;flex-wrap:wrap}
.dcard .acts button{border:1px solid var(--line);background:transparent;color:var(--faint);
  border-radius:999px;padding:3px 11px;font-size:.72rem;cursor:pointer;font-family:var(--sans)}
.dcard .acts button:hover{color:var(--accent);border-color:var(--accent)}
.dcard .acts button.del:hover{color:#b23a2e;border-color:#b23a2e}
.dsrc{font-size:.68rem;color:var(--faint);text-align:center;padding:6px 0 2px;line-height:1.6}
.dempty{position:fixed;right:0;top:0;width:332px;padding:64px 26px;font-size:.84rem;
  color:var(--faint);line-height:1.9;text-align:center;pointer-events:none}
.dempty b{display:block;color:var(--accent);font-size:.9rem;margin-bottom:6px}
@media (max-width:900px){
  body.dict-open .wrap{margin-right:0}
  .dict{width:100%;max-width:380px}
}
"""

JS = '/* ---- 划词查词 + 生词本 ----\n   在正文里选词/双击 -> 浮出小卡片（音标 + 中文释义 + 例句）-> 「记住它」\n   记住的词在全文高亮；右侧生词本按文章顺序收拢、可跳转、可导出\n   localStorage \'ielts30d:vocab:<day>\' = [{k, disp, at}]\n   window.__DICT__ = 内嵌离线词典（tools/make_dict.py 生成）                */\n(() => {\n  const day = document.body.dataset.day;\n  const KEYV = \'ielts30d:vocab:\' + day;\n  const dict = window.__DICT__ || {};\n  const article = document.getElementById(\'article\');\n  const panel = document.getElementById(\'vocabPanel\');\n  if (!article || !panel) return;\n\n  const listEl = document.getElementById(\'vList\'),\n        cntEl = document.getElementById(\'vCount\'),\n        emptyEl = document.getElementById(\'vEmpty\'),\n        btnOpen = document.getElementById(\'vOpen\');\n\n  /* ---------- 小工具 ---------- */\n  const esc = s => String(s).replace(/[&<>"]/g, c => ({\'&\':\'&amp;\',\'<\':\'&lt;\',\'>\':\'&gt;\',\'"\':\'&quot;\'}[c]));\n  const norm = s => (s || \'\').toLowerCase().replace(/[\\u2019\\u2018]/g, "\'")\n                    .replace(/^[^a-z]+|[^a-z\']+$/g, \'\');\n  const strip = w => norm(w).replace(/\'s$/, \'\');\n  const base = w => strip(w).replace(/ies$/, \'y\').replace(/([^s])s$/, \'$1\');\n  function lookup(k) {\n    const a = norm(k);\n    if (!a) return null;\n    return dict[a] || dict[strip(a)] || dict[base(a)] || null;\n  }\n  /* 只处理会出现在词里的符号；转义用的反斜杠靠 fromCharCode 造，免得被外层转义吃掉 */\n  const SPECIAL = [\'^\', \'$\', \'.\', \'*\', \'+\', \'?\', \'(\', \')\', \'[\', \']\', \'{\', \'}\', \'|\'];\n  function rx(word, flags) {\n    let out = \'\';\n    for (let i = 0; i < word.length; i++) {\n      const c = word.charAt(i);\n      out += SPECIAL.indexOf(c) >= 0 ? String.fromCharCode(92) + c : c;\n    }\n    return new RegExp(String.fromCharCode(92) + \'b\' + out + \'(s|es|ed|ing|d)?\' +\n                      String.fromCharCode(92) + \'b\', flags || \'gi\');\n  }\n\n  /* ---------- 生词表 ---------- */\n  let vocab = load();\n  function load() {\n    try {\n      const a = JSON.parse(localStorage.getItem(KEYV) || \'[]\');\n      return Array.isArray(a) ? a.filter(x => x && x.k) : [];\n    } catch (e) { return []; }\n  }\n  function save() { try { localStorage.setItem(KEYV, JSON.stringify(vocab)); } catch (e) {} }\n  const has = k => vocab.some(x => x.k === k);\n\n  /* ---------- 1. 在正文里标注 ---------- */\n  function markAll(word, fresh) {\n    const k = norm(word);\n    if (!k) return;\n    const re = rx(k);\n    const walker = document.createTreeWalker(article, NodeFilter.SHOW_TEXT, null);\n    const nodes = [];\n    while (walker.nextNode()) {\n      const n = walker.currentNode;\n      if (n.parentElement && n.parentElement.closest(\'mark, .zh, .zhread, textarea\')) continue;\n      re.lastIndex = 0;\n      if (re.test(n.nodeValue)) nodes.push(n);\n    }\n    nodes.forEach(n => {\n      const frag = document.createDocumentFragment();\n      let last = 0, m;\n      re.lastIndex = 0;\n      while ((m = re.exec(n.nodeValue)) !== null) {\n        if (m.index > last) frag.appendChild(document.createTextNode(n.nodeValue.slice(last, m.index)));\n        const mk = document.createElement(\'mark\');\n        mk.dataset.v = k;\n        mk.textContent = m[0];\n        if (fresh) mk.classList.add(\'fresh\');\n        frag.appendChild(mk);\n        last = m.index + m[0].length;\n      }\n      if (last < n.nodeValue.length) frag.appendChild(document.createTextNode(n.nodeValue.slice(last)));\n      n.parentNode.replaceChild(frag, n);\n    });\n  }\n  function unmark(k) {\n    article.querySelectorAll(\'mark[data-v="\' + k + \'"]\').forEach(m => m.replaceWith(document.createTextNode(m.textContent)));\n    article.normalize();\n  }\n\n  /* ---------- 2. 文中出处 ---------- */\n  function ctxOf(k) {\n    const mk = article.querySelector(\'mark[data-v="\' + k + \'"]\');\n    if (!mk) return \'\';\n    const p = mk.closest(\'p\') || mk.parentElement;\n    const t = p.textContent, w = mk.textContent, i = t.indexOf(w);\n    if (i < 0) return \'\';\n    const a = Math.max(0, i - 46), b = Math.min(t.length, i + w.length + 58);\n    return (a > 0 ? \'\\u2026\' : \'\') + t.slice(a, b).trim() + (b < t.length ? \'\\u2026\' : \'\');\n  }\n  const hiCtx = (s, word) => esc(s).replace(rx(norm(word)), m => \'<mark>\' + m + \'</mark>\');\n\n  /* ---------- 3. 词典块（卡片与面板共用） ---------- */\n  function dictBlock(k, full) {\n    const d = lookup(k);\n    if (!d) return \'<div class="sec"><div class="ln miss">离线词典里没有这一条 —— 换回原形再试，或重跑 make_dict.py 补上。</div></div>\';\n    let h = \'\';\n    const phone = d.us && d.us !== d.uk ? \'UK \' + d.uk + \' \\u00b7 US \' + d.us : (d.uk || \'\');\n    if (phone) h += \'<div class="ph">\' + esc(phone) + \'</div>\';\n    if (d.lemma && d.lemma !== k) h += \'<div class="lemma">原形 \' + esc(d.lemma) + \'</div>\';\n    const nPos = full ? (d.pos || []).length : Math.min(1, (d.pos || []).length);\n    if (nPos) h += \'<div class="sec"><b>释义</b>\' +\n      d.pos.slice(0, nPos).map(x => \'<div class="ln">\' + esc(x) + \'</div>\').join(\'\') + \'</div>\';\n    if (full && d.en && d.en.length)\n      h += \'<div class="sec"><b>English</b>\' +\n        d.en.slice(0, 2).map(x => \'<div class="ln"><em>\' + esc(x[0] || \'\') + \'</em>\' + esc(x[1]) + \'</div>\').join(\'\') + \'</div>\';\n    if (d.ex && d.ex.length)\n      h += \'<div class="sec"><b>例句</b>\' +\n        d.ex.slice(0, full ? 2 : 1).map(x => \'<div class="ex">\' + esc(x[0]) + \'<i>\' + esc(x[1]) + \'</i></div>\').join(\'\') + \'</div>\';\n    return h;\n  }\n\n  /* ---------- 4. 右侧生词本 ---------- */\n  function card(item) {\n    const k = item.k;\n    let h = \'<div class="dcard" data-k="\' + esc(k) + \'"><div><span class="dw">\' + esc(item.disp || k) + \'</span>\'\n          + \'<span class="dmiss"></span></div>\';\n    h += dictBlock(k, true);\n    const c = ctxOf(k);\n    if (c) h += \'<div class="ctx">文中出处：\' + hiCtx(c, k) + \'</div>\';\n    h += \'<div class="acts"><button data-act="jump">定位原文</button><button class="del" data-act="del">移除</button></div></div>\';\n    return h;\n  }\n  function render() {\n    cntEl.textContent = vocab.length;\n    cntEl.style.display = vocab.length ? \'\' : \'none\';\n    emptyEl.style.display = vocab.length ? \'none\' : \'block\';\n    listEl.innerHTML = vocab.map(card).join(\'\') +\n      \'<div class="dsrc">离线词典：有道 ec / Collins / WordNet<br>内嵌 \' + Object.keys(dict).length + \' 词\'\n      + (vocab.length ? \'<br><button class="dexp" id="vExp">导出今日生词 (CSV)</button>\' : \'\') + \'</div>\';\n    const ex = document.getElementById(\'vExp\');\n    if (ex) ex.addEventListener(\'click\', exportCsv);\n  }\n  function exportCsv() {\n    const q = s => \'"\' + String(s == null ? \'\' : s).replace(/"/g, \'""\') + \'"\';\n    const rows = [[\'word\', \'phonetic\', \'zh\', \'en\', \'example\', \'in_text\'].join(\',\')];\n    vocab.forEach(v => {\n      const d = lookup(v.k) || {};\n      rows.push([q(v.disp || v.k), q(d.uk || \'\'), q((d.pos || []).join(\' | \')),\n                 q(((d.en || [])[0] || [])[1] || \'\'), q(((d.ex || [])[0] || [])[0] || \'\'),\n                 q(ctxOf(v.k))].join(\',\'));\n    });\n    const blob = new Blob([\'\\ufeff\' + rows.join(\'\\r\\n\')], { type: \'text/csv;charset=utf-8\' });\n    const a = document.createElement(\'a\');\n    a.href = URL.createObjectURL(blob);\n    a.download = (document.body.dataset.day || \'ielts\') + \'_vocab.csv\';\n    document.body.appendChild(a); a.click(); a.remove();\n    setTimeout(() => URL.revokeObjectURL(a.href), 4000);\n  }\n  const openPanel = v => document.body.classList.toggle(\'dict-open\', v);\n  const isOpen = () => document.body.classList.contains(\'dict-open\');\n  document.getElementById(\'vClose\').addEventListener(\'click\', () => openPanel(false));\n  btnOpen.addEventListener(\'click\', () => openPanel(!isOpen()));\n  listEl.addEventListener(\'click\', e => {\n    const b = e.target.closest(\'button[data-act]\');\n    if (!b) return;\n    const k = b.closest(\'.dcard\').dataset.k;\n    if (b.dataset.act === \'del\') {\n      vocab = vocab.filter(x => x.k !== k);\n      save(); unmark(k); render(); return;\n    }\n    const mk = article.querySelector(\'mark[data-v="\' + k + \'"]\');\n    if (mk) {\n      mk.scrollIntoView({ block: \'center\', behavior: \'smooth\' });\n      mk.classList.remove(\'flash\'); void mk.offsetWidth; mk.classList.add(\'flash\');\n    }\n  });\n\n  /* ---------- 5. 划词浮卡 ---------- */\n  const pop = document.createElement(\'div\');\n  pop.className = \'vpop\';\n  pop.style.display = \'none\';\n  document.body.appendChild(pop);\n  let popWord = \'\';\n  const hidePop = () => { pop.style.display = \'none\'; popWord = \'\'; };\n\n  function showPop(raw) {\n    const k = norm(raw);\n    if (!k) { hidePop(); return; }\n    popWord = k;\n    const marked = has(k);\n    pop.innerHTML = \'<div class="phead"><span class="pw">\' + esc(raw.replace(/^[^A-Za-z]+|[^A-Za-z]+$/g, \'\') || k) + \'</span>\'\n      + \'<span class="pstat">\' + (marked ? \'\\u2713 已在生词本\' : \'\') + \'</span></div>\'\n      + dictBlock(k, false)\n      + \'<div class="pacts"><button type="button" class="padd"\' + (marked ? \' disabled\' : \'\') + \'>\'\n      + (marked ? \'已记住\' : \'\\u2713 记住它\') + \'</button>\'\n      + \'<button type="button" class="pother">换词…</button>\'\n      + \'<button type="button" class="pclose" title="关闭">\\u00d7</button></div>\';\n    pop.style.display = \'block\';\n    // 先放在选区下方，超出窗口再翻到上方\n    const r = selRect;\n    const h = pop.offsetHeight || 180;\n    pop.classList.toggle(\'tall\', h > 260);\n    let top = r.bottom + window.scrollY + 8;\n    if (r.bottom + h + 24 > window.innerHeight) top = Math.max(window.scrollY + 8, r.top + window.scrollY - h - 8);\n    pop.style.top = top + \'px\';\n    pop.style.left = Math.max(8, Math.min(window.innerWidth - 300, r.left + r.width / 2 - 150)) + \'px\';\n    const add = pop.querySelector(\'.padd\');\n    if (add && !marked) add.addEventListener(\'click\', () => { addWord(k, selText); hidePop(); });\n    pop.querySelector(\'.pother\').addEventListener(\'click\', () => {\n      const w = window.prompt(\'要查哪个词？（可输入原形或任意英文单词）\', k);\n      if (w && norm(w)) { selRect = selRect || popRect(); popWord = \'\'; showPop(w); }\n    });\n    pop.querySelector(\'.pclose\').addEventListener(\'click\', hidePop);\n  }\n  const popRect = () => pop.getBoundingClientRect();\n\n  let selRect = null, selText = \'\';\n  function readSelection() {\n    const sel = window.getSelection();\n    if (!sel || !sel.rangeCount || sel.isCollapsed) return false;\n    const raw = (sel.toString() || \'\').trim();\n    if (!raw || raw.length > 60 || !/[A-Za-z]/.test(raw)) return false;\n    if (!article.contains(sel.anchorNode)) return false;\n    const r = sel.getRangeAt(0).getBoundingClientRect();\n    if (!r.width && !r.height) return false;\n    selText = raw; selRect = r;\n    return true;\n  }\n\n  article.addEventListener(\'mouseup\', () => setTimeout(() => { if (readSelection()) showPop(selText); else hidePop(); }, 6));\n  article.addEventListener(\'dblclick\', e => setTimeout(() => {\n    if (readSelection()) { showPop(selText); return; }\n    // 双击没选中（点在空白处）就试一下光标下的单词\n    const t = (e.target.textContent || \'\').trim();\n    const m = t.match(/[A-Za-z][A-Za-z\'-]*/);\n    if (m) { selText = m[0]; selRect = (e.target.getBoundingClientRect ? e.target.getBoundingClientRect() : { left: e.clientX, top: e.clientY, bottom: e.clientY, width: 0 }); showPop(m[0]); }\n  }, 6));\n\n  document.addEventListener(\'mousedown\', e => {\n    if (e.target.closest && e.target.closest(\'.vpop\')) return;\n    hidePop();\n  });\n  document.addEventListener(\'keydown\', e => {\n    if (e.key === \'Escape\') { openPanel(false); hidePop(); }\n    const typing = el => el && (el.tagName === \'INPUT\' || el.tagName === \'TEXTAREA\');\n    if ((e.key === \'d\' || e.key === \'D\') && !typing(e.target) && !e.metaKey && !e.ctrlKey && !e.altKey)\n      openPanel(!isOpen());\n    if (e.key === \'Enter\' && pop.style.display === \'block\' && popWord && !has(popWord) && !typing(e.target)) {\n      e.preventDefault(); addWord(popWord, popWord); hidePop();\n    }\n  });\n\n  function addWord(k, disp) {\n    k = norm(k);\n    if (!k || has(k)) { render(); openPanel(true); return; }\n    vocab.push({ k: k, disp: (disp || k).replace(/^[^A-Za-z]+|[^A-Za-z]+$/g, \'\') || k, at: Date.now() });\n    vocab.sort((a, b) => {                       // 按在正文里第一次出现的顺序排\n      const pa = article.querySelector(\'mark[data-v="\' + a.k + \'"]\');\n      const pb = article.querySelector(\'mark[data-v="\' + b.k + \'"]\');\n      if (pa && pb) return (pa.compareDocumentPosition(pb) & 4) ? -1 : 1;\n      return (a.at || 0) - (b.at || 0);\n    });\n    save(); markAll(k, true); render(); openPanel(true);\n    const c = listEl.querySelector(\'.dcard[data-k="\' + k + \'"]\');\n    if (c) { c.style.transition = \'background .5s\'; c.style.background = \'var(--accent-soft)\'; setTimeout(() => { c.style.background = \'\'; }, 800); }\n  }\n\n  /* ---------- 6. 点正文里已标注的词 ---------- */\n  article.addEventListener(\'click\', e => {\n    const mk = e.target.closest(\'mark[data-v]\');\n    if (!mk) return;\n    hidePop(); openPanel(true);\n    const c = listEl.querySelector(\'.dcard[data-k="\' + mk.dataset.v + \'"]\');\n    if (c) {\n      c.scrollIntoView({ block: \'nearest\' });\n      c.style.transition = \'background .5s\'; c.style.background = \'var(--accent-soft)\';\n      setTimeout(() => { c.style.background = \'\'; }, 700);\n    }\n  });\n\n  vocab.forEach(v => markAll(v.k, false));\n  render();\n})();\n'



def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("lesson")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    md = open(args.lesson, encoding="utf-8").read()
    day_dir = os.path.dirname(os.path.abspath(args.lesson))
    day = os.path.basename(day_dir)
    out = args.out or os.path.join(day_dir, "study.html")

    trans = parse_translation(os.path.join(day_dir, "translation.md"))
    header, body, answers = md_to_html(md, trans)
    tracks = []
    for slug, label, desc in TRACKS:
        f = os.path.join(day_dir, "audio", f"{day}_{slug}.mp3")
        if os.path.exists(f):
            tracks.append(
                f'<div class="track"><b>{label}</b>'
                f'<audio controls preload="none" src="audio/{day}_{slug}.mp3"></audio>'
                f"<span>{desc}</span></div>")
    mm = re.search(r"限时\s*(\d+)\s*分钟", md)
    minutes = int(mm.group(1)) if mm else 20
    timer = (f'<div class="timer" id="tWrap" data-limit="{minutes * 60}" '
             f'title="快捷键 T：开始 / 暂停">'
             f'<span class="t-clock" id="tClock">{minutes:02d}:00</span>'
             f'<button class="t-btn" id="tGo">开始</button>'
             f'<button class="t-btn ghost" id="tReset">重置</button>'
             f'<span class="t-hint" id="tHint">第一遍限时做题</span></div>')
    player = ('<div class="player"><div class="wrap"><div class="tracks">'
              + "".join(tracks) + timer + "</div></div></div>")

    dict_path = os.path.join(day_dir, "dict.json")
    dict_js = "{}"
    n_dict = 0
    if os.path.exists(dict_path):
        raw = open(dict_path, encoding="utf-8-sig").read()
        try:
            n_dict = len(json.loads(raw))
            # 内嵌进 <script> 前把 `</` 拆开，避免 </script> 提前闭合；正则转义符号交给 JSON
            dict_js = json.dumps(json.loads(raw), ensure_ascii=False,
                                 separators=(",", ":")).replace("</", "<" + "\\/")
        except Exception as e:                  # noqa: BLE001
            print("!! dict.json 读取失败:", type(e).__name__, e)
            dict_js = "{}"

    page = f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(day)} · IELTS 精读听力</title>
<style>{CSS}</style></head>
<body data-day="{html.escape(day)}">
{player}
<div class="wrap">
<header class="top">
{header}
<nav><a href="#article">文章</a><a href="#questions">做题</a><a href="#answers">解析</a>
<a href="#vocab">词块</a><a href="#patterns">句型</a><a href="#output">今日输出</a></nav>
</header>
<main>
<article class="article" id="article">{body}</article>
</main>
<div class="answers" id="answers">{answers}</div>
</div>
<button class="toggle" title="展开答案、原文译文与默写框（快捷键 A）">显示答案 ✓</button>

<aside class="dict" id="vocabPanel" aria-label="生词本">
  <h4>生词本 <span>划词或双击查词 · 快捷键 D</span>
    <button class="dclose" id="vClose" title="收起（Esc）">×</button></h4>
  <div class="dbody" id="vList"></div>
</aside>
<div class="dempty" id="vEmpty" style="display:none"><b>还没有生词</b>
  在左边文章里拖动选中一个单词（或双击它），浮出的小卡片上点「✓ 记住它」，这个词就会在全文高亮并收进这里。</div>
<div class="vfab">
  <button id="vOpen">生词本 <span class="cnt" id="vCount" style="display:none">0</span></button>
</div>
<script>window.__DICT__={dict_js};</script>
<script>{JS}</script>
</body></html>
"""
    with open(out, "w", encoding="utf-8") as f:
        f.write(page)
    print("wrote", out, len(page), "bytes,", len(tracks), "tracks,", n_dict, "dict entries")


if __name__ == "__main__":
    main()
