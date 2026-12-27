"""Checks for sync_behance.py. The workflow runs them before every sync: if one fails, nothing is published."""
import json
import tempfile
from pathlib import Path

import sync_behance as s


def sync(title=None, text="", cover=b"\xff\xd8", projects=()):
    """Run the real job on a made-up feed of one project, with its Behance page blocked."""
    item = f"<item><title>{title}</title><link>https://www.behance.net/gallery/1/x</link><description>{text}</description></item>"

    def get(url):
        if url == s.FEED:
            return f"<rss>{item if title else ''}</rss>".encode()
        if "/gallery/" in url:
            raise OSError("blocked")
        return cover

    with tempfile.TemporaryDirectory() as d:
        s.get, s.IMG, s.DATA = get, Path(d), Path(d, "projects.json")
        s.DATA.write_text(json.dumps(projects))
        s.main()
        return json.loads(s.DATA.read_text(encoding="utf-8"))


# Arabic arrives as "????": a project with no readable title waits, an unreadable text is left out
assert sync("???? ???") == []
assert sync("Rose ? Flower shop", "A shop called ???? ???")[0]["summary"] == ""
# Whole words only: "Happy" is not an app and "Fruit" is not UI
for title, kind in {
    "Happy Ramadan poster": "Graphic design",
    "Fruit juice brand, case study": "Graphic design",
    "Bank app": "UI/UX design",
    "Shop website, case study": "UI/UX case study",
}.items():
    assert s.guess_kind(title, "") == kind, title
# A web page is not a cover
img = '<img src="https://example.com/cover.jpg"/>'
assert sync("Tea", img, cover=b"RIFF")[0]["image"] == "img/behance-1.webp"
assert "image" not in sync("Tea", img, cover=b"<html>")[0]
# A project hidden by hand does not come back
hidden = [{"url": "https://www.behance.net/gallery/1/x", "hidden": True}]
assert sync("Tea", projects=hidden) == hidden
# An empty feed stops the job instead of looking like "nothing new"
try:
    sync()
except SystemExit:
    print("All sync checks passed.")
else:
    raise AssertionError("an empty feed must stop the job")
