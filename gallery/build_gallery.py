#!/usr/bin/env python3
import argparse
import json
import re
from html import escape
from pathlib import Path

from PIL import Image, ImageOps


ROOT = Path(__file__).resolve().parent
MANIFEST = ROOT / "photos.json"
PAGE = ROOT / "gallery.html"
ASSETS = ROOT / "photos"
START = "            <!-- gallery photos:start -->"
END = "            <!-- gallery photos:end -->"
HANGS = {
    "lead": (12, 5),
    "opening": (10, 6),
    "return": (5, 13),
    "trio": (5, 9, 5),
    "solo": (14,),
}
MOBILE_HANGS = {"opening": (13, 7), "trio": (5, 13, 6)}


def encode_photo(source, name):
    with Image.open(source) as original:
        image = ImageOps.exif_transpose(original)
        profile = image.info.get("icc_profile") if image.mode in ("RGB", "RGBA") else None
        image = image.convert("RGBA" if image.has_transparency_data else "RGB")
        image.thumbnail((1800, 1800), Image.Resampling.LANCZOS)

    ASSETS.mkdir(exist_ok=True)
    color = {"icc_profile": profile} if profile else {}
    image.save(ASSETS / f"{name}-large.webp", quality=83, method=6, **color)
    for width in (480, 960):
        if width == 960 and image.width <= 480:
            break
        thumbnail = image.copy()
        thumbnail.thumbnail((width, image.height), Image.Resampling.LANCZOS)
        thumbnail.save(ASSETS / f"{name}-{width}.webp", quality=76, method=6, **color)


def render_photo(photo, number, span, mobile_span):
    name = photo["name"]
    alt = escape(photo.get("alt", "Tovah"), quote=True)
    caption = f'<span class="work-caption">{alt}</span>' if photo.get("alt") not in (None, "", "Tovah") else ""
    small = ASSETS / f"{name}-480.webp"
    large_thumb = ASSETS / f"{name}-960.webp"
    with Image.open(small) as image:
        width, height = image.size
    layout = f' work--{photo["layout"]}' if photo.get("layout") in ("wide", "tall", "tile") else ""
    sizes = (f"(max-width: 639px) calc((100vw - 40px) * {mobile_span} / 24), "
             f"(min-width: 1360px) {round(1064 * span / 24)}px, "
             f"(min-width: 1024px) calc((100vw - 296px) * {span} / 24), "
             f"calc((100vw - 40px) * {span} / 24)")
    srcset = f"photos/{small.name} {width}w"
    if large_thumb.exists():
        with Image.open(large_thumb) as image:
            srcset += f", photos/{large_thumb.name} {image.width}w"
    priority = 'loading="eager" fetchpriority="high"' if number <= 2 else 'loading="lazy"'
    return f"""                    <li class="work{layout}">
                        <a href="photos/{name}-large.webp" data-photo="{name}">
                            <img src="photos/{small.name}" srcset="{srcset}"
                                 sizes="{sizes}"
                                 width="{width}" height="{height}" alt="{alt}" class="gallery-img"
                                 {priority} decoding="async">
                        </a>
                        <p class="work-placard"><span class="work-number">{number:02}</span>{caption}</p>
                    </li>"""


def render_bay(photos, number, start):
    first = start
    hangs = []
    sequence = ("lead", "return", "trio") if number % 2 else ("return", "lead", "trio")
    while photos:
        if start == 1 and len(photos) >= 2:
            hang = "opening"
        elif photos[0].get("feature") or len(photos) == 1 or photos[1].get("feature"):
            hang = "solo"
        else:
            hang = sequence[len(hangs) % len(sequence)]
            if hang == "trio" and (len(photos) < 3 or photos[2].get("feature")):
                hang = "lead"
        spans = HANGS[hang]
        mobile_spans = MOBILE_HANGS.get(hang, spans)
        items = "\n".join(render_photo(photo, start + index, span, mobile_span)
                          for index, (photo, span, mobile_span) in enumerate(zip(photos, spans, mobile_spans)))
        hangs.append(f'                <ol class="hang hang--{hang}" start="{start}" role="list">\n{items}\n                </ol>')
        start += len(spans)
        photos = photos[len(spans):]
    content = "\n".join(hangs)
    return f"""            <section class="ramp-bay" id="ramp-{number:02}" aria-labelledby="ramp-label-{number:02}">
                <header class="ramp-label">
                    <h2 id="ramp-label-{number:02}">Ramp {number:02}</h2>
                    <span>{first:02}–{start - 1:02}</span>
                </header>
{content}
            </section>"""


def render_gallery(photos):
    page = PAGE.read_text(encoding="utf-8")
    start = page.index(START) + len(START)
    end = page.index(END, start)
    bay_count = min(6, len(photos))
    bays = []
    links = []
    offset = 0
    for index in range(bay_count):
        width = len(photos) // bay_count + (index < len(photos) % bay_count)
        number = index + 1
        bays.append(render_bay(photos[offset:offset + width], number, offset + 1))
        links.append(f'                    <li><a href="#ramp-{number:02}"><span class="map-track"></span><span>{number:02}</span></a></li>')
        offset += width
    content = ""
    if bays:
        link_markup = "\n".join(links)
        bay_markup = "\n".join(bays)
        content = f"""            <nav class="ramp-map" aria-label="Gallery ramps">
                <p>Rotunda</p>
                <ol role="list">
{link_markup}
                </ol>
            </nav>
{bay_markup}
"""
    page = f"{page[:start]}\n{content}{page[end:]}"
    metadata = f'{len(photos)} {"work" if len(photos) == 1 else "works"}'
    if bay_count:
        metadata += " · Ramp 01" + (f" — {bay_count:02}" if bay_count > 1 else "")
    page = re.sub(r'(<p class="gallery-meta">).*?(</p>)', rf'\g<1>{metadata}\g<2>', page)
    PAGE.write_text(page, encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description="Add a photo and update the static gallery.")
    parser.add_argument("photo", type=Path, nargs="?", help="path to a JPEG, PNG or WebP photo")
    parser.add_argument("--alt", help="short description of the photo", default="Tovah")
    args = parser.parse_args()
    photos = json.loads(MANIFEST.read_text(encoding="utf-8"))
    if args.photo:
        name = re.sub(r"[^a-zA-Z0-9_-]+", "-", args.photo.stem).strip("-_")
        if not name or any(name.casefold() == photo["name"].casefold() for photo in photos):
            parser.error("choose a photo with a unique filename containing letters or numbers")
        encode_photo(args.photo, name)
        photos.append({"name": name, "alt": args.alt})
        entries = ",\n".join(f"  {json.dumps(photo, ensure_ascii=False)}" for photo in photos)
        MANIFEST.write_text(f"[\n{entries}\n]\n", encoding="utf-8")
    render_gallery(photos)


if __name__ == "__main__":
    main()
