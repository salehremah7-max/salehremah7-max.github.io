"""Add new Behance projects to projects.json, with their cover image.

Runs daily from GitHub Actions. Uses only the Python standard library.
"""
import html
import json
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime
from email.utils import parsedate_to_datetime
from pathlib import Path

USER = "salehremah"
FEED = f"https://www.behance.net/feeds/user?username={USER}"
ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "projects.json"
IMG = ROOT / "img"
UA = {"User-Agent": "Mozilla/5.0 (portfolio sync; +https://github.com)"}
COLORS = ["#0B7A6B", "#1F6F63", "#F28A3C", "#3A4FD8", "#C8102E", "#6B4FBB", "#0E6BA8"]


def get(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()


def gallery_id(url):
    m = re.search(r"/gallery/(\d+)", url or "")
    return m.group(1) if m else None


def text_of(desc):
    t = re.sub(r"<[^>]+>", " ", desc or "")
    t = html.unescape(re.sub(r"\s+", " ", t)).strip()
    return t


def guess_kind(title, desc):
    s = f"{title} {desc}".lower()
    if re.search(r"case study", s) and re.search(r"ui|ux|app|web", s):
        return "UI/UX case study"
    if re.search(r"\bui\b|\bux\b|ui/ux|app|website|web design|dashboard|landing", s):
        return "UI/UX design"
    return "Graphic design"


def clean_title(title):
    parts = [p.strip() for p in re.split(r"\s*\|\s*", title) if p.strip()]
    main = parts[0] if parts else title
    head = re.split(r"\s+[—–-]\s+", main, maxsplit=1)
    return head[0].strip(), (head[1].strip() if len(head) > 1 else "")


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:40] or "project"


def main():
    projects = json.loads(DATA.read_text(encoding="utf-8"))
    have = {gallery_id(p.get("url")) for p in projects}
    root = ET.fromstring(get(FEED))
    added = []
    for i, item in enumerate(root.iter("item")):
        link = (item.findtext("link") or "").strip()
        gid = gallery_id(link)
        if not gid or gid in have:
            continue
        raw_title = html.unescape((item.findtext("title") or "").strip())
        desc_html = item.findtext("description") or ""
        desc = text_of(desc_html)
        try:
            d = parsedate_to_datetime(item.findtext("pubDate"))
        except Exception:
            d = datetime.utcnow()
        title, sub = clean_title(raw_title)
        kind = guess_kind(raw_title, desc)
        entry = {
            "id": slug(title) + "-" + gid[-4:],
            "title": title,
            "subtitle": sub,
            "kind": kind,
            "year": str(d.year),
            "date": d.strftime("%Y-%m-%d"),
            "url": link,
            "summary": (desc[:220].rsplit(" ", 1)[0] + "…") if len(desc) > 220 else desc,
            "tags": [t for t in ["UI/UX" if "UI" in kind else "Graphic design"]],
            "color": COLORS[int(gid) % len(COLORS)],
        }
        m = re.search(r'<img[^>]+src="([^"]+)"', desc_html)
        if m:
            src = html.unescape(m.group(1))
            src = src.replace("/projects/404/", "/projects/808/")  # bigger cover when available
            for candidate in (src, html.unescape(m.group(1))):
                try:
                    data = get(candidate)
                    ext = ".png" if data[:4] == b"\x89PNG" else ".jpg"
                    name = f"behance-{gid}{ext}"
                    (IMG / name).write_bytes(data)
                    entry["image"] = f"img/{name}"
                    break
                except Exception as e:
                    print("cover download failed:", candidate, e, file=sys.stderr)
        projects.append(entry)
        have.add(gid)
        added.append(title)
    if not added:
        print("No new projects.")
        return
    projects.sort(key=lambda p: p.get("date", ""), reverse=True)
    DATA.write_text(json.dumps(projects, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("Added:", ", ".join(added))


if __name__ == "__main__":
    main()
