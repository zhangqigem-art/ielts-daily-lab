#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""把一篇文章里的生词批量查成离线词典 JSON

用法：
    python make_dict.py <lesson.md> [--out dict.json]
    python make_dict.py --words accrete,nodule,plume --out dict.json

产出的 JSON 结构（study.html 直接内嵌，断网也能查）：
    {"accrete": {"w":"accrete","uk":"əˈkriːt","us":"əˈkriːt",
                 "pos":["v. （经积累或聚合而）生长；积聚为…"],
                 "en":[["v.","grow together (of plants and organs)"]],
                 "ex":[["The story accreted emotion","故事逐渐累积了情感"]]}}

数据源：有道 `dict.youdao.com/jsonapi`（ec / collins / ee / blng_sents_part）。
本机访问需走系统代理，脚本自动从注册表读代理端口；失败时尝试直连。
一次请求带多个词（`q=w1+w2+w3`），把 RTT 摊薄——逐词请求一个词要 3~4 秒。
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

STOPWORDS = set("""
a an the and or but if while of to in on at by for with from into onto over under
about as than then that this these those there their they them we our you your it its
is are was were be been being am do does did done have has had having will would shall
should can could may might must not no nor so such very more most much many some any
all each every both either neither one two three four five six seven eight nine ten
first second third also only just even still yet already now here where when what which
who whom whose how why he she him her his hers i me my mine us
""".split())

CHUNK = 20          # 一次请求带多少个词


# ---------------------------------------------------------------- 取词

def words_in_article(path: str) -> list[str]:
    md = open(path, encoding="utf-8").read()
    art = md.split("<!-- article-start -->")[1].split("<!-- article-end -->")[0]
    seen, out = set(), []
    for raw in re.findall(r"[A-Za-z][A-Za-z'’-]*", art):
        w = raw.strip("'-").lower().replace("’", "'")
        if w.endswith("'s"):
            w = w[:-2]
        if len(w) < 3 or w in STOPWORDS or w in seen:
            continue
        seen.add(w)
        out.append(w)
    for w in re.findall(r"^- \*\*([^*]+)\*\*", md, flags=re.M):
        w = w.strip().lower()
        if w and w not in seen:
            seen.add(w)
            out.append(w)
    return out


def candidates(word: str) -> list[str]:
    """查不到时的退路：复数/过去式/分词逐个剥，最后用有道自己的原型。"""
    out = [word]
    rules = [("ies", "y"), ("ied", "y"), ("es", ""), ("ed", ""), ("ed", "e"),
             ("ing", ""), ("ing", "e"), ("s", ""), ("ly", ""), ("er", ""),
             ("est", ""), ("d", ""), ("n", "")]
    for suf, rep in rules:
        if word.endswith(suf) and len(word) - len(suf) >= 3:
            out.append(word[: len(word) - len(suf)] + rep)
    for suf in ("ed", "ing", "es", "s"):
        if word.endswith(suf) and len(word) - len(suf) >= 3:
            stem = word[: len(word) - len(suf)]
            if len(stem) > 3 and stem[-1] == stem[-2]:
                out.append(stem[:-1])            # stopp-ed → stop
    return list(dict.fromkeys(out))


# ---------------------------------------------------------------- 网络

def _proxy() -> str:
    try:
        import winreg
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                             r"Software\Microsoft\Windows\CurrentVersion\Internet Settings")
        server, _ = winreg.QueryValueEx(key, "ProxyServer")
        return "http://" + server.split(";")[0].replace("http=", "")
    except Exception:                         # noqa: BLE001
        return ""


def query(q: str) -> dict | None:
    url = "https://dict.youdao.com/jsonapi?q=" + urllib.parse.quote(q)
    proxy = _proxy()
    handlers = [urllib.request.ProxyHandler({"http": proxy, "https": proxy})] if proxy else []
    handlers.append(urllib.request.ProxyHandler({}))          # 兜底：直连
    last = None
    for h in handlers:
        for attempt in range(3):
            try:
                opener = urllib.request.build_opener(h)
                req = urllib.request.Request(url, headers={
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
                    "Accept": "application/json",
                })
                with opener.open(req, timeout=25) as r:
                    return json.loads(r.read().decode("utf-8", "replace"))
            except Exception as e:            # noqa: BLE001
                last = e
                time.sleep(0.8 * (attempt + 1))
    print(f"  !! query {q[:60]}: {type(last).__name__}: {last}", file=sys.stderr)
    return None


# ---------------------------------------------------------------- 解析

def strp(s: str) -> str:
    return re.sub(r"<[^>]+>", "", s or "").strip()


def as_list(v):
    """有道返回的字段有时是 dict、有时是 list，统一成 list。"""
    if not v:
        return []
    return v if isinstance(v, list) else [v]


def parse(d: dict, word: str) -> dict | None:
    rec = {"w": word, "uk": "", "us": "", "pos": [], "en": [], "ex": []}

    for w in as_list((d.get("ec") or {}).get("word")):
        if not isinstance(w, dict):
            continue
        rec["uk"] = rec["uk"] or (w.get("ukphone") or "")
        rec["us"] = rec["us"] or (w.get("usphone") or "")
        for tr in as_list(w.get("trs")):
            if not isinstance(tr, dict):
                continue
            for item in as_list(tr.get("tr")):
                line = "".join(item.get("l", {}).get("i", "") or "")
                if line and line not in rec["pos"]:
                    rec["pos"].append(line)
    if not rec["uk"]:
        for w in as_list((d.get("simple") or {}).get("word")):
            if isinstance(w, dict):
                rec["uk"] = rec["uk"] or (w.get("ukphone") or "")
                rec["us"] = rec["us"] or (w.get("usphone") or "")

    col = d.get("collins") or {}
    for entry in as_list(col.get("collins_entries"))[:1]:
        if not isinstance(entry, dict):
            continue
        for te in as_list((entry.get("entries") or {}).get("entry"))[:3]:
            for t in as_list(te.get("tran_entry")):
                pos = (t.get("pos_entry") or {}).get("pos", "")
                tr = strp(t.get("tran", ""))
                if tr and not tr.isdigit():
                    rec["en"].append([pos.lower(), tr])

    if not rec["en"]:
        for w in as_list((d.get("ee") or {}).get("word"))[:1]:
            if not isinstance(w, dict):
                continue
            for tr in as_list(w.get("trs"))[:3]:
                for item in as_list(tr.get("tr"))[:2]:
                    line = strp(item.get("l", {}).get("i", ""))
                    if line:
                        rec["en"].append([tr.get("pos", ""), line])

    for pair in as_list((d.get("blng_sents_part") or {}).get("sentence-pair"))[:2]:
        if not isinstance(pair, dict):
            continue
        en = strp(pair.get("sentence", ""))
        zh = strp(pair.get("sentence-translation", ""))
        if en and zh:
            rec["ex"].append([en, zh])

    if not (rec["pos"] or rec["en"]):
        return None
    if not rec["w"]:
        rec["w"] = word
    return rec


def base_of(word: str) -> str:
    """最保守的一层词尾剥离，和前端 base() 保持一致。"""
    w = word
    if w.endswith("ies"):
        w = w[:-3] + "y"
    elif w.endswith("s") and not w.endswith("ss"):
        w = w[:-1]
    return w


def lemma_of(d: dict) -> str:
    for w in as_list((d.get("ec") or {}).get("word")):
        if isinstance(w, dict):
            p = w.get("prototype")
            if p:
                return p.lower()
    return ""


# ---------------------------------------------------------------- 主流程

def _flush(path: str, db: dict, resolved: dict) -> None:
    out = dict(db)
    out.update(resolved)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump({k: out[k] for k in sorted(out)}, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, path)
    print(f"    已写入 {path}  {len(out)} 词")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("lesson", nargs="?", default=None)
    ap.add_argument("--words", default="")
    ap.add_argument("--out", required=True)
    ap.add_argument("--workers", type=int, default=8)
    args = ap.parse_args()

    words = [w.strip().lower() for w in args.words.split(",") if w.strip()]
    if args.lesson:
        words += words_in_article(args.lesson)

    seen, queue = set(), []
    for w in words:
        if w not in seen:
            seen.add(w)
            queue.append(w)

    old = {}
    if os.path.exists(args.out):
        try:
            old = json.load(open(args.out, encoding="utf-8"))
        except Exception:                     # noqa: BLE001
            old = {}

    db = dict(old)
    todo = [w for w in queue if w not in db]
    print(f"共 {len(queue)} 词，已有 {len(queue) - len(todo)}，待查 {len(todo)}")

    # 有道对 `q=a+b` 只返回 meta（等于没查），只能逐词；多开线程把 3~4 秒的 RTT 叠起来
    from concurrent.futures import ThreadPoolExecutor

    resolved = {}

    def work(w: str) -> tuple[str, dict | None]:
        for cand in candidates(w):
            data = query(cand)
            rec = parse(data, w) if data else None
            if rec:
                rec["w"] = w
                lemma = lemma_of(data)
                if lemma and lemma != w:
                    rec["lemma"] = lemma
                elif cand != w and cand != base_of(w):
                    rec["lemma"] = cand          # 靠剥词尾查到的，记下查到的那个原形
                return w, rec
        return w, None

    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        for n, (w, rec) in enumerate(pool.map(work, todo), 1):
            if rec:
                resolved[w] = rec
            print(f"[{n}/{len(todo)}] {w}  " + (f"{len(rec['pos'])} 义 {len(rec['ex'])} 例句"
                                                if rec else "-- 无结果"))
            if n % 20 == 0:
                _flush(args.out, db, resolved)

    miss = [w for w in queue if w not in db and w not in resolved]
    _flush(args.out, db, resolved)
    print(f"未查到：{', '.join(miss)}" if miss else "全部查到")


if __name__ == "__main__":
    main()
