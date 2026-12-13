"""Validate the standalone Persian field guide without third-party dependencies."""
from html.parser import HTMLParser
from pathlib import Path
import subprocess
import tempfile

class Guide(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ids = []
        self.fragments = []
        self.sections = 0
        self.scripts = []
        self.in_script = False
        self.html_attrs = {}
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "html":
            self.html_attrs = attrs
        if tag == "section":
            self.sections += 1
        if "id" in attrs:
            self.ids.append(attrs["id"])
        if tag == "a" and attrs.get("href", "").startswith("#"):
            self.fragments.append(attrs["href"][1:])
        if tag == "script":
            assert "src" not in attrs, "External script breaks offline support"
            self.in_script = True
    def handle_endtag(self, tag):
        if tag == "script":
            self.in_script = False
    def handle_data(self, data):
        if self.in_script:
            self.scripts.append(data)

root = Path(__file__).resolve().parents[1]
html = (root / "index.html").read_text(encoding="utf-8")
guide = Guide()
guide.feed(html)
assert guide.html_attrs.get("lang") == "fa"
assert guide.html_attrs.get("dir") == "rtl"
assert guide.sections == 24, guide.sections
assert len(guide.ids) == len(set(guide.ids)), "Duplicate IDs"
assert set(filter(None, guide.fragments)) <= set(guide.ids), "Broken anchors"
assert {"q", "clear", "theme", "print", "favorites", "progress", "progress-label", "empty-state"} <= set(guide.ids)
assert "AminAskariX.ir" in html and "github.com/AminAskariX" in html
assert "PERSIAN ROOTS. DIGITAL FUTURE." in html
assert guide.scripts, "Missing interactive script"
for name in ("README.md", "COPYRIGHT.md", "CHANGELOG.md", "CONTRIBUTING.md", ".nojekyll"):
    assert (root / name).is_file(), name
with tempfile.TemporaryDirectory() as temp:
    js = Path(temp) / "guide.js"
    js.write_text("\n".join(guide.scripts), encoding="utf-8")
    subprocess.run(["node", "--check", str(js)], check=True)
print("OK: 24 chapters, RTL, anchors, attribution, study controls, project files and JavaScript syntax.")
