"""Add new Behance projects to projects.json, with their cover image.

Runs every 6 hours from GitHub Actions, after test_sync.py. Uses only the Python standard library.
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


def garbled(t):
    """True when letters were lost (the feed replaces Arabic with '?')."""
    return "??" in (t or "")


def page_info(url):
    """Read the project page for a clean description and cover, when Behance allows it."""
    try:
        page = get(url).decode("utf-8", "replace")
    except Exception as e:
        print("page fetch failed:", e, file=sys.stderr)
        return {}
    out = {}
    for key in ("og:description", "og:image", "og:title"):
        m = re.search(r'<meta[^>]+property="%s"[^>]+content="([^"]*)"' % key, page)
        if m:
            out[key] = html.unescape(m.group(1)).strip()
    return out


def guess_kind(title, desc):
    s = f"{title} {desc}".lower()
    if re.search(r"case study", s) and re.search(r"\b(ui|ux|apps?|web(site)?)\b", s):
        return "UI/UX case study"
    if re.search(r"\b(ui|ux|apps?|website|web design|dashboard|landing)\b", s):
        return "UI/UX design"
    return "Graphic design"


def clean_title(title):
    # Behance's RSS turns non-Latin characters (like "—" or Arabic) into "?"
    title = re.sub(r"\s\?\s", " — ", title)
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
    if root.find(".//item") is None:
        sys.exit("The Behance feed came back with no projects.")
    added = []
    for i, item in enumerate(root.iter("item")):
        link = (item.findtext("link") or "").strip()
        gid = gallery_id(link)
        if not gid or gid in have:
            continue
        raw_title = html.unescape((item.findtext("title") or "").strip())
        # Behance puts raw <img> tags inside <description>, so read it as XML
        desc_el = item.find("description")
        desc_html = ""
        img_src = None
        if desc_el is not None:
            desc_html = "".join(desc_el.itertext())
            for im in desc_el.iter("img"):
                img_src = im.get("src")
                break
        if not img_src:
            m = re.search(r"""<img[^>]+src=["']([^"']+)["']""", desc_html)
            img_src = html.unescape(m.group(1)) if m else None
        desc = text_of(desc_html)
        try:
            d = parsedate_to_datetime(item.findtext("pubDate"))
        except Exception:
            d = datetime.now()
        info = {}
        if garbled(desc) or "?" in raw_title:
            info = page_info(link)
            if info.get("og:title") and not garbled(info["og:title"]):
                raw_title = re.sub(r"\s*::\s*Behance\s*$", "", info["og:title"])
            if info.get("og:description") and not garbled(info["og:description"]):
                desc = info["og:description"]
            elif garbled(desc):
                desc = ""
        if garbled(raw_title):
            print("title unreadable, not added:", link, file=sys.stderr)
            continue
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
        cover = img_src or info.get("og:image")
        if not cover:
            enc = item.find("enclosure")
            cover = enc.get("url") if enc is not None else None
        if cover:
            src = cover.replace("/projects/404/", "/projects/max_808_webp/")  # twice the size, and a light file
            for candidate in (src, cover):
                try:
                    data = get(candidate)
                    ext = {b"\xff\xd8": ".jpg", b"\x89P": ".png", b"RI": ".webp"}[data[:2]]  # KeyError: not a picture
                    name = f"behance-{gid}{ext}"
                    (IMG / name).write_bytes(data)
                    entry["image"] = f"img/{name}"
                    break
                except Exception as e:
                    print("cover download failed:", candidate, e, file=sys.stderr)
            if "image" not in entry and cover.startswith("https://mir-s3-cdn-cf.behance.net/"):
                entry["image"] = cover  # show it straight from Behance's CDN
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
