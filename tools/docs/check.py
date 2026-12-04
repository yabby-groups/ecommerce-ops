"""Check built local links, chapter coverage and PDF accessibility."""

from html.parser import HTMLParser
from pathlib import Path
import re
import unicodedata
from urllib.parse import unquote, urljoin, urlsplit

from pypdf import PdfReader


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.ids = set()
        self.links = []
        self.feed(path.read_text(encoding="utf-8"))

    def handle_starttag(self, tag, attrs):
        data = dict(attrs)
        if "id" in data:
            self.ids.add(data["id"])
        for key in ("href", "src"):
            if data.get(key):
                self.links.append(data[key])


site = Path(".runtime/docs/site").resolve()
pages = {path: Page(path) for path in site.rglob("*.html")}
errors = []
for path, page in pages.items():
    origin = "http://local.invalid/" + path.relative_to(site).as_posix()
    for link in page.links:
        url = urlsplit(urljoin(origin, link))
        if url.netloc != "local.invalid" or url.scheme not in {"http", "https"}:
            continue
        target = site / unquote(url.path.lstrip("/"))
        if target.is_dir():
            target /= "index.html"
        if not target.is_file():
            errors.append(f"{path.relative_to(site)}: {link}")
        elif url.fragment and target in pages and unquote(url.fragment) not in pages[target].ids:
            errors.append(f"{path.relative_to(site)}: {link} has no matching anchor")

chapters = []
for name in ("principles/index", "architecture/index", "workflows/index", "product/value",
             "cases/index", "guide/index", "deployment/index"):
    chapters.extend(map(int, re.findall(r"^## (\d{2})\b", Path(f"docs/{name}.md").read_text(), re.M)))
if chapters != list(range(1, 57)):
    errors.append(f"Chapter sequence: {chapters}")

for file in ("whitepaper.pdf", "user-manual.pdf"):
    reader = PdfReader(site / "downloads" / file)
    contents = [page.extract_text() for page in reader.pages]
    if "目录" not in unicodedata.normalize("NFKC", "".join(contents)) or not reader.outline:
        errors.append(f"{file}: missing readable contents or bookmarks")
    if any(not re.search(rf"\b{index}\s*/\s*{len(contents)}\b", page) for index, page in enumerate(contents, 1)):
        errors.append(f"{file}: missing page number")
    print(f"{file}: {len(contents)} pages")
if errors:
    raise SystemExit("\n".join(errors))
print(f"{len(pages)} HTML pages and 56 chapters checked")
