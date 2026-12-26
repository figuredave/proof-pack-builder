#!/usr/bin/env python3
"""PROOFPACK - the proof-pack builder. Part of The Jacket (David Morales, 2026).

Born from a simple law: a claim by itself is just words. Proof means
pictures of the actual thing - the live page itself, captured as it
stood, with its address and the time of capture printed on it.

Give it one or more public web addresses. It photographs each page in
full, stamps the address and the capture time across the top of every
photograph, and binds the set into one PDF: a cover page listing what
was captured and when, then one stamped page-capture per page.

Usage:
    proofpack.py <url> [<url> ...] --out <dir>

Requires: playwright with Firefox, and Pillow. In the sandbox city it
runs under the shots venv:
    ~/workspace/sandbox/shots-venv/bin/python proofpack.py <url> --out <dir>

Exit codes: 0 = every page captured. 2 = some pages failed (the pack
still builds from the ones that worked, and the failures are named on
the cover and in index.json). 1 = nothing captured or bad usage.
A pack that captured nothing is never dressed up as a success.
"""
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

VIEW_W = 1280
VIEW_H = 900
BAND_H = 76


def slugify(url: str, idx: int) -> str:
    parsed = urlparse(url)
    raw = (parsed.netloc + parsed.path).strip("/") or parsed.netloc or "page"
    slug = re.sub(r"[^A-Za-z0-9]+", "-", raw).strip("-")[:60] or "page"
    return f"{idx:02d}-{slug}"


def stamp(raw_png: Path, stamped_png: Path, url: str, final_url: str, when: str):
    """Print the page address and capture time on a band above the capture."""
    from PIL import Image, ImageDraw, ImageFont

    img = Image.open(raw_png).convert("RGB")
    band = Image.new("RGB", (img.width, BAND_H), (17, 24, 39))
    out = Image.new("RGB", (img.width, img.height + BAND_H), (17, 24, 39))
    out.paste(band, (0, 0))
    out.paste(img, (0, BAND_H))
    draw = ImageDraw.Draw(out)
    font = None
    for cand in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",):
        try:
            font = ImageFont.truetype(cand, 22)
            small = ImageFont.truetype(cand, 19)
            break
        except Exception:
            font = None
    if font is None:
        font = ImageFont.load_default()
        small = font
    draw.text((16, 8), url, fill=(255, 255, 255), font=font)
    line2 = f"Captured: {when}"
    if final_url != url:
        line2 += f"   (landed on: {final_url})"
    draw.text((16, 42), line2, fill=(190, 200, 214), font=small)
    out.save(stamped_png)


def cover_page(entries, failures, width=VIEW_W):
    """A plain cover sheet: what was captured, when, and what failed."""
    from PIL import Image, ImageDraw, ImageFont

    lines = ["PROOF PACK", ""]
    lines.append("Each page in this pack is a photograph of the live page itself,")
    lines.append("with its address and capture time printed across the top.")
    lines.append("")
    lines.append(f"Pack built: {datetime.now().astimezone().isoformat(timespec='seconds')}")
    lines.append("")
    lines.append("CAPTURED:")
    for entry in entries:
        lines.append(f"  {entry['file']}  {entry['url']}")
        lines.append(f"      captured {entry['captured_local']}  title: {entry['title'] or '(none)'}")
    if failures:
        lines.append("")
        lines.append("FAILED TO CAPTURE:")
        for failure in failures:
            lines.append(f"  {failure['url']}  --  {failure['error']}")
    height = 120 + 34 * len(lines)
    img = Image.new("RGB", (width, height), (255, 255, 255))
    draw = ImageDraw.Draw(img)
    try:
        title_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 40)
        body_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 21)
    except Exception:
        title_font = ImageFont.load_default()
        body_font = title_font
    y = 36
    for i, line in enumerate(lines):
        draw.text((36, y), line, fill=(10, 10, 10), font=title_font if i == 0 else body_font)
        y += 52 if i == 0 else 34
    return img


def main(argv):
    args = [a for a in argv[1:]]
    out_dir = None
    urls = []
    i = 0
    while i < len(args):
        if args[i] == "--out" and i + 1 >= len(args):
            print("usage: proofpack.py <url> [<url> ...] --out <dir>",
                  file=sys.stderr)
            return 1
        if args[i] == "--out":
            out_dir = Path(args[i + 1])
            i += 2
        elif args[i].startswith("--out="):
            out_dir = Path(args[i].split("=", 1)[1])
            i += 1
        else:
            urls.append(args[i])
            i += 1
    if not urls:
        print("usage: proofpack.py <url> [<url> ...] --out <dir>", file=sys.stderr)
        return 1
    out_dir = out_dir or Path("proof-pack")
    try:
        out_dir.mkdir(parents=True, exist_ok=True)
    except OSError as e:
        print(f"FAIL: the output folder {out_dir} could not be created "
              f"or used ({e})", file=sys.stderr)
        return 1

    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("FAIL: playwright not importable in this python. "
              "Run under the shots venv: ~/workspace/sandbox/shots-venv/bin/python",
              file=sys.stderr)
        return 1

    entries, failures = [], []
    with sync_playwright() as playwright:
        browser = playwright.firefox.launch()
        context = browser.new_context(
            viewport={"width": VIEW_W, "height": VIEW_H},
            ignore_https_errors=True,
        )
        for idx, url in enumerate(urls, 1):
            if not urlparse(url).scheme:
                url = "https://" + url
            slug = slugify(url, idx)
            raw = out_dir / f"{slug}.raw.png"
            page = context.new_page()
            try:
                page.goto(url, wait_until="networkidle", timeout=60000)
                page.wait_for_timeout(2500)  # let late graphics/charts settle
                page.screenshot(path=str(raw), full_page=True)
                when_local = datetime.now().astimezone()
                entries.append({
                    "url": url,
                    "final_url": page.url,
                    "title": page.title(),
                    "captured_local": when_local.isoformat(timespec="seconds"),
                    "captured_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                    "file": f"{slug}.png",
                    "raw": raw.name,
                })
            except Exception as e:
                failures.append({"url": url, "error": str(e)[:200]})
            finally:
                page.close()
        browser.close()

    if not entries:
        (out_dir / "index.json").write_text(json.dumps(
            {"entries": [], "failures": failures}, indent=1))
        print(f"RESULT: NOT-RUN - 0 of {len(urls)} pages captured; see index.json")
        return 1

    stamped_paths = []
    for entry in entries:
        stamped_path = out_dir / entry["file"]
        stamp(out_dir / entry["raw"], stamped_path, entry["url"],
              entry["final_url"], entry["captured_local"])
        stamped_paths.append(stamped_path)

    from PIL import Image
    pages = [cover_page(entries, failures)]
    for stamped_path in stamped_paths:
        pages.append(Image.open(stamped_path).convert("RGB"))
    pdf = out_dir / "proof-pack.pdf"
    pages[0].save(pdf, save_all=True, append_images=pages[1:], quality=82)

    (out_dir / "index.json").write_text(json.dumps(
        {"entries": entries, "failures": failures,
         "pdf": pdf.name}, indent=1))
    print(f"captured {len(entries)} of {len(urls)} pages -> {pdf}")
    for failure in failures:
        print(f"FAILED: {failure['url']} -- {failure['error']}")
    print("RESULT:", "CLEAN" if not failures else "PARTIAL")
    return 0 if not failures else 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
