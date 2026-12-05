"""The bottom strip shared by the page's panel and web outputs."""

from __future__ import annotations

from PIL import Image, ImageDraw, ImageFont

from ..weather import Snapshot
from .fonts import FONTS_DIR
from .page import Edges
from .paper import PANEL_PAPER

FOOTER_SHARE = 0.17
_BLACK = (20, 20, 20)
_YELLOW = (230, 190, 35)
_BLUE = (68, 101, 153)
_GREEN = (0, 130, 0)
_RED = (190, 35, 35)


def draw(page: Image.Image, weather: Snapshot, margin: Edges) -> Image.Image:
    width, height = page.size
    short = min(page.size)
    band = round(short * FOOTER_SHARE)
    top = height - band
    draw = ImageDraw.Draw(page)
    left = round(short * margin.left)
    right = width - round(short * margin.right)
    draw.rectangle((left, top, right, height), fill=PANEL_PAPER)
    draw.line((left, top, right, top), fill=_BLACK, width=max(1, round(short / 800)))
    items = (weather.current, *weather.forecast)
    slots = 6
    slot_width = (right - left) / slots
    label_font = max(10, round(short * 0.019))
    temp_font = max(13, round(short * 0.035))
    icon_size = round(band * 0.36)
    for index, item in enumerate(items):
        item_left = left + round(slot_width * index)
        item_right = left + round(slot_width * (index + 1))
        center = (item_left + item_right) // 2
        _center(draw, center, top + round(band * 0.08), item.label, label_font, _BLACK)
        _icon(draw, center, top + round(band * 0.42), icon_size, item.code)
        _center(
            draw,
            center,
            top + round(band * 0.70),
            f"{item.temperature:.0f} F",
            temp_font,
            _BLACK,
        )
    cpu_center = left + round(slot_width * 5.5)
    _center(draw, cpu_center, top + round(band * 0.25), "BirdNET Pi", label_font, _BLACK)
    cpu = weather.cpu_celsius
    color = (
        _RED
        if cpu is not None and cpu >= 80
        else _YELLOW
        if cpu is not None and cpu >= 70
        else _GREEN
    )
    _center(
        draw,
        cpu_center,
        top + round(band * 0.58),
        f"{cpu:.0f} C" if cpu is not None else "-- C",
        temp_font,
        color,
    )
    return page


def _center(
    draw: ImageDraw.ImageDraw,
    x: int,
    y: int,
    text: str,
    size: int,
    color: tuple[int, int, int],
) -> None:
    font = ImageFont.truetype(str(FONTS_DIR / "noto/NotoSansCJKsc-Regular.otf"), size)
    box = draw.textbbox((0, 0), text, font=font)
    draw.text((x - (box[2] - box[0]) // 2, y), text, font=font, fill=color)


def _icon(draw: ImageDraw.ImageDraw, center: int, middle: int, size: int, code: int) -> None:
    radius = max(2, size // 5)
    if code in (0, 1):
        draw.ellipse(
            (center - radius, middle - radius, center + radius, middle + radius), fill=_YELLOW
        )
        for dx, dy in ((0, -1), (1, 0), (0, 1), (-1, 0)):
            draw.line(
                (
                    center + dx * radius * 2,
                    middle + dy * radius * 2,
                    center + dx * radius * 3,
                    middle + dy * radius * 3,
                ),
                fill=_YELLOW,
                width=max(1, size // 14),
            )
        return
    # Keep the cloud close to square; a wide oval reads as a stretched line at
    # the small sizes used in this strip.
    cloud = (center - size // 3, middle - size // 3, center + size // 3, middle + size // 4)
    draw.ellipse(cloud, outline=_BLUE, width=max(2, size // 10))
    if code in (51, 53, 55, 56, 57, 61, 63, 65, 66, 67, 80, 81, 82):
        for x in (center - size // 5, center, center + size // 5):
            draw.line(
                (x, middle + size // 4, x - size // 10, middle + size // 2),
                fill=_BLUE,
                width=max(2, size // 12),
            )
    elif code in (71, 73, 75, 77, 85, 86):
        for x in (center - size // 4, center, center + size // 4):
            y = middle + size // 3
            draw.line((x - 2, y, x + 2, y), fill=_BLUE, width=max(1, size // 14))
            draw.line((x, y - 2, x, y + 2), fill=_BLUE, width=max(1, size // 14))
