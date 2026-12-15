
from pathlib import Path
import shutil
import json
import os
import html
from urllib.parse import quote
from datetime import datetime, timezone

ROOT = Path(__file__).parent.resolve()
OUT = ROOT / "dist"
IMAGE_DIR = ROOT / "assets" / "images"

SITE_URL = os.environ.get(
    "SITE_URL",
    "https://ai-magnet.pages.dev"
).rstrip("/")

LICENSE = "CC0-1.0"
LICENSE_URL = "https://creativecommons.org/publicdomain/zero/1.0/"

EXTENSIONS = {
    ".jpg", ".jpeg", ".png", ".webp",
    ".gif", ".avif"
}

# Clean previous build
if OUT.exists():
    shutil.rmtree(OUT)

OUT.mkdir(parents=True)

# Copy website files, excluding generated files
EXCLUDED = {
    ".git", "dist", ".wrangler", "node_modules",
    "__pycache__", "dataset"
}

for item in ROOT.iterdir():
    if item.name in EXCLUDED:
        continue
    if item.is_dir():
        shutil.copytree(item, OUT / item.name)
    elif item.name != "build.py":
        shutil.copy2(item, OUT / item.name)

# Discover images
IMAGE_DIR.mkdir(parents=True, exist_ok=True)

images = sorted(
    p for p in IMAGE_DIR.rglob("*")
    if p.is_file() and p.suffix.lower() in EXTENSIONS
)

dataset = OUT / "dataset"
image_pages = dataset / "images"
image_pages.mkdir(parents=True)

records = []
urls = []

for number, path in enumerate(images, start=1):
    relative = path.relative_to(IMAGE_DIR).as_posix()
    title = path.stem.replace("_", " ").replace("-", " ")
    encoded = quote(relative, safe="/")
    image_url = SITE_URL + "/assets/images/" + encoded

    page_path = image_pages / path.stem / "index.html"
    page_path.parent.mkdir(parents=True, exist_ok=True)

    page_url = (
        SITE_URL + "/dataset/images/"
        + quote(path.stem, safe="") + "/"
    )

    record = {
        "id": f"AIM-{number:06d}",
        "title": title,
        "file": "/assets/images/" + encoded,
        "page": "/dataset/images/" + quote(path.stem, safe="") + "/",
        "description": (
            "Original creator-made illustration. "
            "The filename is used as its descriptive label."
        ),
        "media_type": (
            "image/jpeg" if path.suffix.lower() in [".jpg", ".jpeg"]
            else "image/png" if path.suffix.lower() == ".png"
            else "image/webp" if path.suffix.lower() == ".webp"
            else "image/gif" if path.suffix.lower() == ".gif"
            else "image/avif"
        ),
        "license": LICENSE,
        "license_url": LICENSE_URL,
        "creator": "AI MAGNET contributor"
    }

    records.append(record)
    urls.extend([page_url, image_url])

    safe_title = html.escape(title)
    safe_url = html.escape(image_url, quote=True)
    safe_desc = html.escape(record["description"])

    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{safe_title} — AI MAGNET</title>
<meta name="description" content="{safe_desc}">
<meta name="robots" content="index,follow">
<link rel="license" href="{LICENSE_URL}">
</head>
<body>
<h1>{safe_title}</h1>
<img src="{safe_url}" alt="{safe_title}" style="max-width:100%;height:auto">
<p>{safe_desc}</p>
<p>License: <a href="{LICENSE_URL}">CC0 1.0</a></p>
<p><a href="/dataset/manifest.json">Dataset manifest</a></p>
</body>
</html>"""

    page_path.write_text(page, encoding="utf-8")

# Machine-readable manifest
manifest = {
    "name": "AI MAGNET Visual Archive",
    "collection_id": "AIM-VISUAL-001",
    "version": "1.0",
    "generated_at": datetime.now(timezone.utc).isoformat(),
    "total_images": len(records),
    "license": LICENSE,
    "license_url": LICENSE_URL,
    "images": records
}

(dataset / "manifest.json").write_text(
    json.dumps(manifest, ensure_ascii=False, indent=2),
    encoding="utf-8"
)

# Simple machine-readable gallery
gallery = [
    "<!DOCTYPE html><html lang='en'><head>",
    "<meta charset='UTF-8'>",
    "<meta name='robots' content='index,follow'>",
    "<title>AI MAGNET Image Archive</title>",
    "</head><body>",
    "<h1>AI MAGNET Image Archive</h1>",
    f"<p>Total images: {len(records)}</p>",
    "<ul>"
]

for record in records:
    gallery.append(
        "<li><a href='"
        + html.escape(record["page"], quote=True)
        + "'>"
        + html.escape(record["title"])
        + "</a> — "
        + "<a href='"
        + html.escape(record["file"], quote=True)
        + "'>Original image</a></li>"
    )

gallery.extend([
    "</ul>",
    "<p><a href='/dataset/manifest.json'>JSON manifest</a></p>",
    "</body></html>"
])

(dataset / "index.html").write_text(
    "\n".join(gallery),
    encoding="utf-8"
)

# Generate robots.txt
(OUT / "robots.txt").write_text(
    "User-agent: *\n"
    "Allow: /\n\n"
    f"Sitemap: {SITE_URL}/sitemap.xml\n",
    encoding="utf-8"
)

# Generate sitemap with image references
sitemap = [
    '<?xml version="1.0" encoding="UTF-8"?>',
    '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
    'xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">'
]

page_urls = [
    SITE_URL + "/",
    SITE_URL + "/dataset/",
    SITE_URL + "/dataset/manifest.json"
]

for record in records:
    page_urls.append(
        SITE_URL + record["page"]
    )

for url in page_urls:
    sitemap.append("<url>")
    sitemap.append("<loc>" + html.escape(url) + "</loc>")

    matching = next(
        (r for r in records if SITE_URL + r["page"] == url),
        None
    )

    if matching:
        sitemap.append("<image:image>")
        sitemap.append(
            "<image:loc>"
            + html.escape(SITE_URL + matching["file"])
            + "</image:loc>"
        )
        sitemap.append(
            "<image:title>"
            + html.escape(matching["title"])
            + "</image:title>"
        )
        sitemap.append("</image:image>")

    sitemap.append("</url>")

sitemap.append("</urlset>")

(OUT / "sitemap.xml").write_text(
    "\n".join(sitemap),
    encoding="utf-8"
)

(dataset / "LICENSE.txt").write_text(
    """AI MAGNET IMAGE ARCHIVE

License: CC0 1.0 Universal

The original images in this archive are dedicated
to the public domain to the extent permitted by law.

Anyone may copy, modify, distribute and use these
images, including for commercial purposes and
machine learning, without requesting permission
or providing attribution.

Official license:
https://creativecommons.org/publicdomain/zero/1.0/

This dedication applies only to images for which
the archive contributor holds the necessary rights.
""",
    encoding="utf-8"
)

print(f"AI MAGNET build complete: {len(records)} images")
print(f"Output directory: {OUT}")
