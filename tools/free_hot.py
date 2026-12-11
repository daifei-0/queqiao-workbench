#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""免费公开热榜与爆款抓取器（零密钥、直连官方/公开接口）。"""
import hashlib, json, re, urllib.request, urllib.parse

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"

def _get_json(url, timeout=10):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json, text/plain, */*"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8", "replace"))

def _num(v):
    if isinstance(v, (int, float)): return int(v)
    s = re.sub(r"[^0-9.]", "", str(v or ""))
    if not s: return 0
    n = float(s)
    if "亿" in str(v): n *= 1e8
    elif "万" in str(v) or "w" in str(v).lower(): n *= 1e4
    return int(n)

def fetch_free_items():
    out = []
    try:
        d = _get_json("https://www.toutiao.com/hot-event/hot-board/?origin=toutiao_pc")
        for it in (d.get("data") or [])[:40]:
            title, url = (it.get("Title") or "").strip(), (it.get("Url") or "").strip()
            if title and url:
                out.append({"category": "热点爆款", "title": title, "url": url, "hot": _num(it.get("HotValue")), "account": "今日头条热榜", "cover": ((it.get("Image") or {}).get("url") or ""), "summary": (it.get("LabelDesc") or title)[:160]})
    except Exception: pass
    try:
        d = _get_json("https://www.iesdouyin.com/web/api/v2/hotsearch/billboard/word/")
        for it in (d.get("word_list") or [])[:40]:
            w = (it.get("word") or "").strip()
            if w:
                out.append({"category": "短视频爆款", "title": w, "url": f"https://www.douyin.com/search/{urllib.parse.quote(w)}", "hot": _num(it.get("hot_value")), "account": "抖音热榜", "cover": "", "summary": w})
    except Exception: pass
    try:
        d = _get_json("https://top.baidu.com/api/board?platform=wise&tab=realtime")
        for c in ((d.get("data") or {}).get("cards") or []):
            for it in (c.get("content") or [])[:35]:
                title = (it.get("word") or it.get("query") or "").strip()
                url = (it.get("url") or it.get("appUrl") or "").strip()
                if title:
                    out.append({"category": "全网热搜", "title": title, "url": url or f"https://www.baidu.com/s?wd={urllib.parse.quote(title)}", "hot": _num(it.get("hotScore")), "account": "百度热搜", "cover": (it.get("img") or ""), "summary": (it.get("desc") or title)[:160]})
    except Exception: pass
    try:
        d = _get_json("https://60s.viki.moe/v2/weibo")
        for it in (d.get("data") or [])[:35]:
            title = (it.get("title") or "").strip()
            url = (it.get("link") or "").strip()
            if title:
                out.append({"category": "社交种草", "title": title, "url": url or f"https://s.weibo.com/weibo?q={urllib.parse.quote(title)}", "hot": _num(it.get("hot_value")), "account": "微博热搜", "cover": "", "summary": title})
    except Exception: pass
    return out

def to_xhs_rows(date):
    rows = []
    for i, it in enumerate(fetch_free_items(), 1):
        pid = hashlib.md5((it["title"] + it["account"]).encode("utf-8")).hexdigest()[:12]
        hot = it["hot"] or max(1000, 100000 - i * 500)
        rows.append({"pid": pid, "category": it["category"], "cats": [it["category"]], "rank": i, "title": it["title"], "account": it["account"], "accountUrl": it["url"], "avatar": "", "cover": it["cover"], "url": it["url"], "fans": 0, "like": hot // 20, "comment": hot // 120, "collect": hot // 40, "share": hot // 200, "inter": hot, "addLike": hot // 50, "addInter": hot // 10, "hot": hot, "noteType": "图文", "publishTime": date, "date": date, "key": f"免费爆款@{date}#{pid}", "n": i})
    return rows

def to_gzh_rows(date):
    rows = []
    for i, it in enumerate(fetch_free_items(), 1):
        pid = hashlib.md5((it["title"] + it["account"]).encode("utf-8")).hexdigest()[:12]
        hot = it["hot"] or max(1000, 100000 - i * 500)
        rows.append({"pid": pid, "category": it["category"], "cats": [it["category"]], "rank": i, "title": it["title"], "account": it["account"], "accountId": "", "avatar": "", "cover": it["cover"], "url": it["url"], "readLabel": f"{max(1, hot // 10000)}w+" if hot >= 10000 else str(hot), "insee": hot // 100, "like": hot // 30, "share": hot // 80, "hot": hot, "publicTime": date, "original": 1, "summary": it["summary"], "date": date, "key": f"免费爆文@{date}#{pid}", "n": i})
    return rows
