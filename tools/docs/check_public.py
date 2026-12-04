"""Check the public payload and report only file names and finding classes."""

from html import unescape
import json
from pathlib import Path
import re
from urllib.parse import unquote

from pypdf import PdfReader

ROOT = Path(".runtime/docs")
SITE = ROOT / "site"
patterns = {
    "local path": r"(?:/Users/|/home/)[\w.-]+/",
    "internal address": r"(?<![\d.])(?:127|10|192\.168|172\.(?:1[6-9]|2\d|3[01]))\.\d+\.\d+(?:\.\d+)?(?::\d+|/)",
    "private key": r"-----BEGIN (?:[A-Z]+ )?PRIVATE KEY-----",
    "recognized credential": r"\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}|AKIA[A-Z0-9]{16}|sk-[A-Za-z0-9_-]{24,})\b",
    "credential assignment": r"""(?i)\b(?:api[_-]?key|access[_-]?token|password|authorization|cookie)\s*[:=]\s*["']?(?:Bearer\s+)?[A-Za-z0-9_+/=-]{24,}""",
}
allowed = set(Path("tools/docs/public-files.txt").read_text().splitlines())
sources = json.loads((ROOT / "sources.json").read_text())
approved_html = {SITE / path / "index.html" for path in sources}
approved_html.add(SITE / "404.html")
approved_downloads = {"whitepaper.pdf", "user-manual.pdf", "version.json"}
errors = []

for path in SITE.rglob("*"):
    if not path.is_file():
        continue
    relative = path.relative_to(SITE).as_posix()
    suffix = path.suffix
    if path.is_symlink() or any(part.startswith(".") for part in path.relative_to(SITE).parts):
        errors.append(f"{relative}: unexpected hidden file or symlink")
    if suffix == ".html" and path not in approved_html:
        errors.append(f"{relative}: unexpected page")
    if relative.startswith("downloads/") and path.name not in approved_downloads | {"index.html"}:
        errors.append(f"{relative}: unexpected download")
    if relative.startswith("assets/screenshots/") and relative not in allowed:
        errors.append(f"{relative}: unreviewed screenshot")
    if suffix not in {".html", ".css", ".js", ".mjs", ".map", ".json", ".svg", ".png",
                      ".xml", ".gz", ".txt", ".pdf", ".woff2", ""}:
        errors.append(f"{relative}: unexpected extension")
    if suffix == ".pdf":
        pdf = PdfReader(path)
        parts = [str(pdf.metadata)]
        for page in pdf.pages:
            parts.append(page.extract_text())
            for annotation in page.get("/Annots") or []:
                action = annotation.get_object().get("/A")
                if action:
                    parts.append(str(action.get("/URI", "")))
        content = "\n".join(parts)
    elif suffix in {".html", ".svg", ".xml", ".json", ".mjs"}:
        content = path.read_text(encoding="utf-8")
    else:
        continue
    normalized = unescape(unquote(content))
    for category, pattern in patterns.items():
        if re.search(pattern, normalized):
            errors.append(f"{relative}: {category}")

if set(sources.values()) != {name for name in allowed if name.endswith(".md")}:
    errors.append("The generated page inventory differs from the reviewed allowlist")
if errors:
    raise SystemExit("\n".join(errors))
print("Public payload check passed for HTML, SVG, search index and PDF text/links")
