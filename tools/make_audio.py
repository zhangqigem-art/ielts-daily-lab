"""Build IELTS practice MP3s from a lesson.md file.

Usage:
    python tools/make_audio.py day01/lesson.md --outdir day01/audio

Produces three tracks (all British English, edge-tts neural voice):
    <name>_listen.mp3  full passage, normal exam-ish pace
    <name>_slow.mp3    same passage, slowed for dictation / shadowing
    <name>_vocab.mp3   each target chunk + one example sentence + silence to repeat

Requires: edge-tts (installed into tools/pylib), ffmpeg on PATH or at FFMPEG.
"""
from __future__ import annotations

import argparse
import asyncio
import os
import re
import socket
import subprocess
import sys

# This machine resolves the TTS endpoint to IPv6 first, but has no IPv6 route,
# and aiohttp does not fall back the way socket.create_connection does.
# 2026-12-08：系统 DNS 偶尔整体失效，所以再用 1.1.1.1 / 8.8.8.8 兜底一次。
import socket
import struct

_orig_getaddrinfo = socket.getaddrinfo


def _dns_via(server: str, host: str, timeout: float = 4.0) -> list:
    """极简 DNS A 记录查询（走 UDP，不依赖被劫持的系统解析器）。"""
    q = b"".join(bytes([len(p)]) + p.encode() for p in host.split(".")) + b"\x00"
    pkt = bytes([0x12, 0x34, 0x01, 0x00, 0x00, 0x01, 0, 0, 0, 0, 0, 0]) + q + b"\x00\x01\x00\x01"
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.settimeout(timeout)
    try:
        s.sendto(pkt, (server, 53))
        data, _ = s.recvfrom(2048)
    finally:
        s.close()
    # 跳过问题段
    i = 12
    while data[i] != 0:
        i += data[i] + 1
    i += 5
    # 解析回答段里的 A 记录（type 1）
    ips = []
    ancount = struct.unpack("!H", data[6:8])[0]
    for _ in range(ancount):
        if data[i] & 0xC0 == 0xC0:
            i += 2
        else:
            while data[i] != 0:
                i += data[i] + 1
            i += 1
        rtype, _rclass, _ttl, rdlen = struct.unpack("!HHIH", data[i:i + 10])
        i += 10
        if rtype == 1 and rdlen == 4:
            ips.append(".".join(str(b) for b in data[i:i + 4]))
        i += rdlen
    return ips


def _ipv4_first(host, port, family=0, type=0, proto=0, flags=0):
    try:
        res = _orig_getaddrinfo(host, port, family, type, proto, flags)
    except socket.gaierror:
        res = []
    v4 = [r for r in res if r[0] == socket.AF_INET]
    if v4:
        return v4
    for server in ("1.1.1.1", "8.8.8.8"):
        try:
            ips = _dns_via(server, host)
        except OSError:
            continue
        if ips:
            return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", (ip, port)) for ip in ips]
    return res


socket.getaddrinfo = _ipv4_first
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "pylib"))

import edge_tts  # noqa: E402

FFMPEG = os.environ.get("FFMPEG", r"C:\Program Files\ffmpeg\bin\ffmpeg.exe")
VOICE = "en-GB-RyanNeural"


def between(text: str, start: str, end: str) -> str:
    i = text.find(start)
    j = text.find(end)
    if i < 0 or j < 0:
        raise SystemExit(f"markers not found: {start} / {end}")
    return text[i + len(start): j]


def clean(s: str) -> str:
    s = re.sub(r"[*_`>#]", "", s)
    return re.sub(r"\s+", " ", s).strip()


def article_paragraphs(md: str) -> list[str]:
    block = between(md, "<!-- article-start -->", "<!-- article-end -->")
    paras, cur = [], []
    for line in block.splitlines():
        if line.startswith("### "):
            if cur:
                paras.append(clean(" ".join(cur)))
            cur = []
        elif line.strip():
            cur.append(line.strip())
    if cur:
        paras.append(clean(" ".join(cur)))
    return [p for p in paras if p]


def vocab_items(md: str) -> list[tuple[str, str]]:
    block = between(md, "<!-- vocab-start -->", "<!-- vocab-end -->")
    items = []
    for line in block.splitlines():
        if not line.startswith("- "):
            continue
        m = re.search(r"\*\*(.+?)\*\*", line)
        s = re.findall(r"\*([^*]+)\*", line)
        if m and s:
            term = re.sub(r"\s*/[^/]+/", "", m.group(1)).strip()
            items.append((term, clean(s[-1])))
    return items


def silence(seconds: float, path: str) -> None:
    subprocess.run(
        [FFMPEG, "-y", "-v", "error", "-f", "lavfi", "-i",
         "anullsrc=channel_layout=mono:sample_rate=24000",
         "-t", f"{seconds:.2f}", "-ac", "1", "-ar", "24000", "-b:a", "48k", path],
        check=True,
    )


async def synth(text: str, rate: str, path: str, tries: int = 4) -> None:
    last = None
    for attempt in range(1, tries + 1):
        try:
            await edge_tts.Communicate(text, VOICE, rate=rate).save(path)
            if os.path.getsize(path) > 500:
                return
            last = RuntimeError("empty audio")
        except Exception as exc:  # network hiccups are common on this endpoint
            last = exc
        await asyncio.sleep(1.5 * attempt)
    raise RuntimeError(f"synthesis failed after {tries} tries: {last}")


def build(segments: list[tuple[str, str, float]], out: str, tmp: str) -> None:
    """segments: (text, rate, gap_after_seconds)"""
    tag = os.path.splitext(os.path.basename(out))[0]
    parts: list[str] = []
    cache: dict[float, str] = {}
    for idx, (text, rate, gap) in enumerate(segments):
        seg = os.path.join(tmp, f"{tag}_{idx:03d}.mp3")
        asyncio.run(synth(text, rate, seg))
        parts.append(seg)
        if gap > 0:
            if gap not in cache:
                sil = os.path.join(tmp, f"sil_{gap}.mp3")
                silence(gap, sil)
                cache[gap] = sil
            parts.append(cache[gap])
    lst = os.path.join(tmp, "list.txt")
    with open(lst, "w", encoding="utf-8") as f:
        for p in parts:
            f.write("file '" + p.replace("'", r"'\''") + "'\n")
    subprocess.run(
        [FFMPEG, "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst,
         "-c:a", "libmp3lame", "-b:a", "64k", "-ar", "24000", "-ac", "1", out],
        check=True,
    )


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("lesson")
    ap.add_argument("--outdir", required=True)
    ap.add_argument("--name", default=None, help="output basename, default lesson folder name")
    args = ap.parse_args()

    md = open(args.lesson, encoding="utf-8").read()
    name = args.name or os.path.basename(os.path.dirname(os.path.abspath(args.lesson)))
    os.makedirs(args.outdir, exist_ok=True)

    paras = article_paragraphs(md)
    voc = vocab_items(md)
    print(f"paragraphs: {len(paras)}  vocab: {len(voc)}  words: {sum(len(p.split()) for p in paras)}")

    tmp = os.path.join(os.path.dirname(os.path.abspath(args.outdir)), ".build_" + uuid.uuid4().hex[:8])
    os.makedirs(tmp, exist_ok=True)
    try:
        build([(p, "-4%", 0.7) for p in paras], os.path.join(args.outdir, f"{name}_listen.mp3"), tmp)
        print("ok listen")
        build([(p, "-18%", 1.0) for p in paras], os.path.join(args.outdir, f"{name}_slow.mp3"), tmp)
        print("ok slow")
        segs: list[tuple[str, str, float]] = []
        for term, sentence in voc:
            segs.append((term, "-10%", 0.9))
            segs.append((sentence, "-10%", 2.4))
        build(segs, os.path.join(args.outdir, f"{name}_vocab.mp3"), tmp)
        print("ok vocab")
    finally:
        print("build dir:", tmp)


if __name__ == "__main__":
    main()

