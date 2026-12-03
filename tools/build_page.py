"""Render dayNN/lesson.md into a standalone study page (dayNN/study.html).

    python tools/build_page.py day01/lesson.md

The page embeds the three MP3s from ./audio, keeps answers hidden behind a
toggle, and remembers checkbox progress in localStorage.
"""
from __future__ import annotations

import argparse
import html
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
"""

JS = """
const KEY='ielts30d:'+document.body.dataset.day;
document.querySelectorAll('ul.tasks input').forEach((el,i)=>{
  el.checked = localStorage.getItem(KEY+':'+i)==='1';
  el.addEventListener('change',()=>localStorage.setItem(KEY+':'+i, el.checked?'1':'0'));
});
const box=document.querySelector('.answers'), btn=document.querySelector('.toggle');
function setAns(on){
  box.classList.toggle('on',on);
  document.body.classList.toggle('showzh',on);
  btn.textContent=on?'隐藏答案':'显示答案 ✓';
  btn.title=on?'收起答案、原文译文与默写框':'展开答案、原文译文与默写框（快捷键 A）';
}
btn.addEventListener('click',()=>setAns(!box.classList.contains('on')));
const typing=el=>el.tagName==='INPUT'||el.tagName==='TEXTAREA';
document.addEventListener('keydown',e=>{
  if((e.key==='a'||e.key==='A')&&!typing(e.target)){setAns(!box.classList.contains('on'));}
});

/* ---- 每段抄写 / 默写框：自动保存 ---- */
document.querySelectorAll('textarea[data-copy]').forEach(t=>{
  const k='ielts30d:copy:'+document.body.dataset.day+':'+t.dataset.copy;
  try{t.value=localStorage.getItem(k)||'';}catch(e){}
  t.addEventListener('input',()=>{try{localStorage.setItem(k,t.value);}catch(e){}});
});
document.querySelectorAll('.copy-clr').forEach(b=>{
  b.addEventListener('click',()=>{
    const t=b.closest('.copy').querySelector('textarea');
    t.value='';
    try{localStorage.removeItem('ielts30d:copy:'+document.body.dataset.day+':'+t.dataset.copy);}catch(e){}
    t.focus();
  });
});

/* ---- 第一遍做题倒计时（快捷键 T） ---- */
(()=>{
  const box=document.getElementById('tWrap'); if(!box) return;
  const limit=(parseInt(box.dataset.limit,10)||1200)*1000;
  const clock=document.getElementById('tClock'), go=document.getElementById('tGo'),
        reset=document.getElementById('tReset'), hint=document.getElementById('tHint');
  const KEY2='ielts30d:timer:'+document.body.dataset.day;
  let endAt=0, left=limit, running=false, tid=null, beeped=false;

  const fmt=ms=>{const s=Math.max(0,Math.round(ms/1000));
    return String(Math.floor(s/60)).padStart(2,'0')+':'+String(s%60).padStart(2,'0');};

  function paint(){
    const ms = running ? endAt-Date.now() : left;
    clock.textContent=fmt(ms);
    box.classList.toggle('warn', ms<=300000 && ms>0);
    box.classList.toggle('done', ms<=0);
    if(ms<=0 && !beeped){beeped=true; if(running){clearInterval(tid);tid=null;running=false;left=0;
      go.textContent='已结束'; hint.textContent='时间到 · 停笔，对答案';} beep();}
  }
  function beep(){
    try{
      const C=window.AudioContext||window.webkitAudioContext; if(!C) return;
      const ctx=new C();
      [0,0.3,0.6].forEach((t,i)=>{
        const o=ctx.createOscillator(), g=ctx.createGain();
        o.type='sine'; o.frequency.value = i===2?1046:880;
        o.connect(g); g.connect(ctx.destination);
        const at=ctx.currentTime+t;
        g.gain.setValueAtTime(0.0001,at);
        g.gain.exponentialRampToValueAtTime(0.2,at+0.02);
        g.gain.exponentialRampToValueAtTime(0.0001,at+0.26);
        o.start(at); o.stop(at+0.28);
      });
      setTimeout(()=>{try{ctx.close();}catch(e){}},1600);
    }catch(e){}
  }
  function save(){
    try{localStorage.setItem(KEY2,JSON.stringify({left: running?endAt-Date.now():left, run:running, at:Date.now()}));}catch(e){}
  }
  function start(){
    if(running || left<=0) return;
    running=true; beeped=false; endAt=Date.now()+left;
    go.textContent='暂停'; hint.textContent='计时中 · 一次做完，不查词';
    clearInterval(tid); tid=setInterval(paint,250); paint(); save();
  }
  function pause(){
    if(!running) return;
    running=false; left=Math.max(0,endAt-Date.now());
    clearInterval(tid); tid=null;
    go.textContent = left>0 ? '继续' : '已结束';
    hint.textContent = left>0 ? '已暂停 · 按 T 或点继续' : '时间到 · 停笔，对答案';
    paint(); save();
  }
  function restore(){
    try{
      const raw=localStorage.getItem(KEY2); if(!raw) return;
      const s=JSON.parse(raw);
      if(s.run){
        const ms=s.left-(Date.now()-s.at);
        left=Math.max(0,ms);
        if(left>0){ running=true; beeped=false; endAt=Date.now()+left;
          go.textContent='暂停'; hint.textContent='计时中 · 一次做完，不查词';
          tid=setInterval(paint,250); }
        else { beeped=true; go.textContent='已结束'; hint.textContent='时间到 · 停笔，对答案'; }
      }else if(typeof s.left==='number'){
        left=s.left;
        go.textContent = left<=0 ? '已结束' : (left<limit ? '继续' : '开始');
        if(left<=0){ beeped=true; hint.textContent='时间到 · 停笔，对答案'; }
      }
      paint();
    }catch(e){}
  }
  go.addEventListener('click',()=> running?pause():start());
  reset.addEventListener('click',()=>{
    clearInterval(tid); tid=null; running=false; beeped=false; left=limit;
    go.textContent='开始'; hint.textContent='第一遍限时做题';
    try{localStorage.removeItem(KEY2);}catch(e){}
    paint();
  });
  document.addEventListener('keydown',e=>{
    if((e.key==='t'||e.key==='T') && !typing(e.target) && !e.metaKey && !e.ctrlKey){
      running?pause():start();
    }
  });
  paint(); restore();
})();
"""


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
<script>{JS}</script>
</body></html>
"""
    with open(out, "w", encoding="utf-8") as f:
        f.write(page)
    print("wrote", out, len(page), "bytes,", len(tracks), "tracks")


if __name__ == "__main__":
    main()
