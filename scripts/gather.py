#!/usr/bin/env python3
"""TrendPulse phase 2 source gather. Python stdlib only, no dependencies.

Pulls the starter source set (AP, LivenewsNow, RealClearPolitics Congress),
flags military-involvement stories, and writes data/latest.json for the app.
AP sits behind Cloudflare for plain HTTP, so it is attempted and honestly
marked blocked when refused; the browser route fills it at gather time.
"""
import json, os, re, sys, urllib.request, urllib.error
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126.0 Safari/537.36")

MILITARY_WORDS = [
    "military", "troops", "war", "strike", "strikes", "pentagon", "defense",
    "defence", "drone", "drones", "missile", "nato", "navy", "army",
    "marines", "air force", "soldier", "soldiers", "ceasefire", "ukraine",
    "gaza", "israel", "iran", "taliban", "terror", "invasion", "airstrike",
    "air strike", "conflict", "veteran", "weapon", "nuclear",
]

def fetch(url, timeout=25):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "ignore")

def is_military(text):
    t = text.lower()
    return any(w in t for w in MILITARY_WORDS)

def links_in(html_text, pattern):
    out, seen = [], set()
    for url, txt in re.findall(pattern, html_text, re.S):
        t = re.sub(r"<[^>]+>", " ", txt)
        t = html_unescape(re.sub(r"\s+", " ", t)).strip()
        if t and len(t) > 24 and (url, t) not in seen:
            seen.add((url, t))
            out.append({"title": t, "url": url, "military": is_military(t)})
    return out

def html_unescape(s):
    import html as _h
    return _h.unescape(s)

RCP_EXCLUDE = ("realclearscience", "realcleareducation", "realclearmarkets",
               "realclearworld", "realclearsports", "hoopshq", "insidehook",
               "realcleartech", "realclearpolicy")

def gather_rcp():
    html_text = fetch("https://www.realclearpolitics.com/index.html?page=congress")
    raw = re.findall(r'href="(https?://[^"]+)"[^>]*>([^<]{25,160})</a>', html_text)
    stories, seen = [], set()
    for url, txt in raw:
        t = html_unescape(re.sub(r"\s+", " ", txt)).strip()
        low = url.lower()
        if any(d in low for d in RCP_EXCLUDE):
            continue
        if t and len(t) > 24 and (t, url) not in seen:
            seen.add((t, url))
            stories.append({"title": t, "url": url, "military": is_military(t)})
    return stories[:14]

def gather_lnn():
    html_text = fetch("https://www.livenewsnow.com/")
    pat = r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>'
    raw = re.findall(pat, html_text, re.S)
    stories, seen = [], set()
    for url, txt in raw:
        t = html_unescape(re.sub(r"<[^>]+>", " ", txt))
        t = re.sub(r"\s+", " ", t).strip()
        if not t or len(t) < 25:
            continue
        if url.startswith("/"):
            url = "https://www.livenewsnow.com" + url
        if "livenewsnow.com/updates/" not in url and "livenewsnow.com/american/" not in url:
            continue
        if (t, url) in seen:
            continue
        seen.add((t, url))
        stories.append({"title": t, "url": url, "military": is_military(t)})
    return stories[:12]

def gather_ap():
    try:
        fetch("https://apnews.com/index.rss")
        return {"status": "ok", "error": None, "stories": []}
    except urllib.error.HTTPError as e:
        return {"status": "blocked", "error": "AP blocks plain HTTP fetches (%s). The gather needs the browser route for AP." % e.code, "stories": []}
    except Exception as e:
        return {"status": "error", "error": str(e), "stories": []}

def main():
    ap_override = None
    for i, a in enumerate(sys.argv):
        if a == "--ap-override" and i + 1 < len(sys.argv):
            with open(sys.argv[i + 1]) as f:
                ap_override = json.load(f)
    result = {
        "gathered_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "sources": [],
    }
    ap = gather_ap()
    if ap_override:
        ap = {"status": "ok", "error": None, "stories": ap_override}
    result["sources"].append({"id": "ap", "name": "Associated Press", **ap})
    try:
        result["sources"].append({"id": "livenewsnow", "name": "LivenewsNow", "status": "ok",
                                  "error": None, "stories": gather_lnn(),
                                  "note": "Article list runs years stale; verify dates before picking."})
    except Exception as e:
        result["sources"].append({"id": "livenewsnow", "name": "LivenewsNow", "status": "error",
                                  "error": str(e), "stories": []})
    try:
        result["sources"].append({"id": "rcp_congress", "name": "RealClearPolitics, Congress", "status": "ok",
                                  "error": None, "stories": gather_rcp()})
    except Exception as e:
        result["sources"].append({"id": "rcp_congress", "name": "RealClearPolitics, Congress", "status": "error",
                                  "error": str(e), "stories": []})
    result["totals"] = {
        "stories": sum(len(s["stories"]) for s in result["sources"]),
        "military": sum(1 for s in result["sources"] for x in s["stories"] if x["military"]),
    }
    out = os.path.join(ROOT, "data", "latest.json")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w") as f:
        json.dump(result, f, indent=2)
    print(json.dumps(result["totals"]), "written to", out)

if __name__ == "__main__":
    main()
