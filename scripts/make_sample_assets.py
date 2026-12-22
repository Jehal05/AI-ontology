"""Draws the sample pages and PDFs. Run only to change the samples.

Needs Pillow (in requirements-dev.txt). Word boxes come from where each word was
drawn, so highlights land exactly on the words. All content is invented.

    python scripts/make_sample_assets.py
"""

from __future__ import annotations

import hashlib
import json
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT = Path(__file__).resolve().parent.parent / "app" / "samples" / "assets"
WIDTH, HEIGHT = 1240, 1754  # A4 at 150 dpi
MARGIN = 110

# "# " starts a heading. Each inner list is one page.
DOCUMENTS = {
    "pump-unit5-2023": {
        "confidence": 0.97,
        "pages": [
            [
                "# Pump Inspection Report",
                "Unit 5",
                "Report date: 14 March 2023",
                "",
                "Equipment E-101 was inspected during the planned shutdown.",
                "The casing, seal and bearing housing were opened and cleaned.",
                "Pump E101 was returned to service on 16 March 2023.",
            ],
            [
                "# Finding",
                "Outboard bearing of E-101 shows wear on the inner race.",
                "Vibration was measured at 7.1 mm/s before the shutdown.",
                "",
                "# Recommended action",
                "Replace the outboard bearing of E-101 at the next shutdown.",
            ],
        ],
    },
    "exchanger-unit7-2024": {
        "confidence": 0.95,
        "pages": [
            [
                "# Heat Exchanger Inspection Report",
                "Unit 7",
                "Report date: 2 September 2024",
                "",
                "Exchanger E-101 was hydrotested and no leaks were seen.",
                "Tube bundle thickness was within the allowed limits.",
            ],
        ],
    },
    "maintenance-note-unit5": {
        "confidence": 0.62,
        "degraded": True,
        "pages": [
            [
                "# Maintenance Note",
                "Unit 5",
                "",
                "Checked E 101 after a noise complaint from the night shift.",
                "Coupling guard refitted. No further work needed.",
            ],
        ],
    },
}


def draw_page(lines: list[str], confidence: float, degraded: bool, rng: random.Random):
    image = Image.new("L", (WIDTH, HEIGHT), 250)
    draw = ImageDraw.Draw(image)
    words, y = [], 130
    for line in lines:
        heading = line.startswith("# ")
        size = 40 if heading else 28
        font = ImageFont.truetype("DejaVuSans-Bold.ttf" if heading else "DejaVuSans.ttf", size)
        x = MARGIN
        for word in line.removeprefix("# ").split():
            draw.text((x, y), word, font=font, fill=30)
            left, top, right, bottom = draw.textbbox((x, y), word, font=font)
            spread = 0.12 if degraded else 0.02
            words.append(
                {
                    "text": word,
                    "confidence": round(
                        min(0.99, max(0.05, confidence + rng.uniform(-spread, spread))), 2
                    ),
                    "x": round((left - 3) / WIDTH, 5),
                    "y": round((top - 3) / HEIGHT, 5),
                    "width": round((right - left + 6) / WIDTH, 5),
                    "height": round((bottom - top + 6) / HEIGHT, 5),
                }
            )
            x += draw.textlength(word + " ", font=font)
        y += size * 2
    if degraded:
        noise = Image.effect_noise((WIDTH, HEIGHT), 90)
        image = Image.blend(image.filter(ImageFilter.GaussianBlur(1.8)), noise, 0.35)
    return image, words


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    rng = random.Random(2026)
    manifest = {}
    for name, spec in DOCUMENTS.items():
        images, pages = [], []
        for number, lines in enumerate(spec["pages"], start=1):
            image, words = draw_page(lines, spec["confidence"], spec.get("degraded", False), rng)
            image_file = f"{name}-p{number}.png"
            image.save(OUT / image_file)
            images.append(image)
            pages.append(
                {
                    "text": "\n".join(line.removeprefix("# ") for line in lines),
                    "confidence": round(sum(w["confidence"] for w in words) / len(words), 2),
                    "image_file": image_file,
                    "width": WIDTH,
                    "height": HEIGHT,
                    "words": words,
                }
            )
        pdf = OUT / f"{name}.pdf"
        images[0].save(pdf, save_all=True, append_images=images[1:], resolution=150)
        manifest[name] = describe(pdf) | {"pages": pages}

    broken = OUT / "corrupt.pdf"
    broken.write_bytes(b"%PDF-1.4\n% deliberately cut short: a corrupt file for testing\n")
    manifest["corrupt"] = describe(broken) | {"pages": []}

    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")


def describe(path: Path) -> dict:
    data = path.read_bytes()
    return {
        "file": path.name,
        "sha256": hashlib.sha256(data).hexdigest(),
        "size_bytes": len(data),
    }


if __name__ == "__main__":
    main()
