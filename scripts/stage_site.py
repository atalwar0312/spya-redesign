"""Stage SPYA's static site for publishing without changing source files.

HTML source lives in pages/. Published HTML, assets, CSS and JavaScript
are assembled at the root of dist/ to keep existing public URLs stable.
"""
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "pages"
DEST = ROOT / "dist"

if not SOURCE.is_dir():
    raise SystemExit("Missing pages/ source folder")
if not (SOURCE / "index.html").is_file():
    raise SystemExit("Missing pages/index.html")
if DEST.exists():
    shutil.rmtree(DEST)
DEST.mkdir()

for page in SOURCE.glob("*.html"):
    shutil.copy2(page, DEST / page.name)

for dirname in ("assets", "css", "js"):
    src = ROOT / dirname
    if not src.is_dir():
        raise SystemExit(f"Missing required directory: {dirname}")
    shutil.copytree(src, DEST / dirname)

# GitHub Pages should not use Jekyll processing.
(DEST / ".nojekyll").write_text("", encoding="utf-8")
print(f"Staged {len(list(SOURCE.glob('*.html')))} pages into {DEST.relative_to(ROOT)}/")

# Generate full Spanish mirrors after copying source HTML into dist/.
subprocess.run([sys.executable, str(ROOT / 'scripts' / 'build_spanish.py')], check=True)

# Label every published prototype page, including Spanish mirrors.
import re
for page in DEST.rglob("*.html"):
    document = page.read_text(encoding="utf-8")
    notice = "Student Prototype - Not the Official SPYA Website"
    if '<html lang="es"' in document:
        notice += " · Prototipo estudiantil - No es el sitio oficial de SPYA"
    banner = '<aside aria-label="Prototype notice" style="background:#172033;color:#fff;text-align:center;padding:12px 16px;font:600 14px/1.5 system-ui,sans-serif;">' + notice + '</aside>'
    document, count = re.subn(r"(<body(?:\s[^>]*)?>)", lambda m: m.group(1) + banner, document, count=1, flags=re.I)
    if count != 1:
        raise RuntimeError(f"Missing body in {page}")
    page.write_text(document, encoding="utf-8")
