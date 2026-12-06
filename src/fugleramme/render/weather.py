"""The forecast card and its landscape backdrop, shared by web and panel."""

from __future__ import annotations

from functools import cache

from PIL import Image, ImageDraw, ImageFont, ImageOps

from ..weather import Snapshot
from .fonts import FONTS_DIR
from .page import Edges

FOOTER_SHARE = 0.25
_PANEL = (18, 43, 27)
_EDGE = (218, 226, 188)
_TEXT = (250, 248, 235)
_GREEN = (102, 211, 93)
_YELLOW = (239, 190, 49)
_RED = (224, 83, 65)
_WEATHER_ASSETS = FONTS_DIR.parent / "weather"
_RAIN_CODES = {51, 53, 55, 56, 57, 61, 63, 65, 66, 67, 80, 81, 82}
_SNOW_CODES = {71, 73, 75, 77, 85, 86}
_STORM_CODES = {95, 96, 99}


def draw(page: Image.Image, weather: Snapshot, margin: Edges) -> Image.Image:
    width, height = page.size
    short = min(page.size)
    band = round(short * FOOTER_SHARE)
    top = height - band
    left = round(short * margin.left)
    right = width - round(short * margin.right)
    inset = max(3, round(short * 0.012))

    _landscape(page, top)
    box = (left + inset, top + round(band * 0.42), right - inset, height - inset)
    draw = ImageDraw.Draw(page)
    draw.rounded_rectangle(
        box,
        radius=round(band * 0.12),
        fill=_PANEL,
        outline=_EDGE,
        width=max(2, round(short / 450)),
    )

    card_left, card_top, card_right, card_bottom = box
    card_height = card_bottom - card_top
    items = (weather.current, *weather.forecast)
    slot_width = (card_right - card_left) / 6
    label_font = max(10, min(round(short * 0.018), round(slot_width * 0.15)))
    temp_font = max(13, min(round(short * 0.026), round(slot_width * 0.18)))
    icon_size = max(18, round(min(round(card_height * 0.33), round(slot_width * 0.58)) * 0.8))

    for index, item in enumerate(items):
        center = card_left + round(slot_width * (index + 0.5))
        _center(draw, center, card_top + round(card_height * 0.12), item.label, label_font, _TEXT)
        _icon(page, center, card_top + round(card_height * 0.49), icon_size, item.code, item.is_day)
        _temperature(
            draw,
            center,
            card_top + round(card_height * 0.70),
            f"{item.temperature:.0f}",
            "F",
            temp_font,
            _TEXT,
        )

    divider = card_left + round(slot_width * 5)
    draw.line(
        (
            divider,
            card_top + round(card_height * 0.15),
            divider,
            card_bottom - round(card_height * 0.15),
        ),
        fill=_EDGE,
        width=max(2, round(short / 450)),
    )
    cpu_center = card_left + round(slot_width * 5.5)
    _center(draw, cpu_center, card_top + round(card_height * 0.13), "BirdNET Pi", label_font, _TEXT)
    cpu = weather.cpu_celsius
    color = (
        _RED
        if cpu is not None and cpu >= 80
        else _YELLOW
        if cpu is not None and cpu >= 70
        else _GREEN
    )
    radius = max(4, round(icon_size * 0.18))
    dot_y = card_top + round(card_height * 0.49)
    draw.ellipse(
        (cpu_center - radius, dot_y - radius, cpu_center + radius, dot_y + radius), fill=color
    )
    _temperature(
        draw,
        cpu_center,
        card_top + round(card_height * 0.67),
        f"{cpu:.0f}" if cpu is not None else "--",
        "C",
        temp_font,
        _EDGE,
    )
    return page


def _landscape(page: Image.Image, top: int) -> None:
    width, height = page.size
    band = height - top
    background = ImageOps.fit(
        _landscape_asset(),
        (width, band),
        method=Image.Resampling.LANCZOS,
        centering=(0.5, 0.66),
    )
    fade = max(1, round(band * 0.16))
    ramp = Image.new("L", (1, band), 255)
    ramp_draw = ImageDraw.Draw(ramp)
    for y in range(fade):
        ramp_draw.point((0, y), fill=round(y * 255 / fade))
    page.paste(background, (0, top), ramp.resize((width, band), Image.Resampling.BILINEAR))


@cache
def _landscape_asset() -> Image.Image:
    return Image.open(_WEATHER_ASSETS / "landscape.webp").convert("RGB")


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


def _temperature(
    draw: ImageDraw.ImageDraw,
    center: int,
    y: int,
    value: str,
    unit: str,
    size: int,
    color: tuple[int, int, int],
) -> None:
    font = ImageFont.truetype(str(FONTS_DIR / "noto/NotoSansCJKsc-Regular.otf"), size)
    text = f"{value} {unit}"
    width = font.getlength(text)
    x = center - round(width / 2)
    draw.text((x, y), text, font=font, fill=color)
    degree_x = x + round(font.getlength(value) + font.getlength(" ") / 2)
    radius = max(3, round(size * 0.09))
    degree_y = y + round(size * 0.10)
    draw.ellipse(
        (degree_x - radius, degree_y - radius, degree_x + radius, degree_y + radius),
        outline=color,
        width=max(2, round(size * 0.05)),
    )


def _icon_name(code: int, is_day: bool) -> str:
    if code in _STORM_CODES:
        return "storm"
    if code in _SNOW_CODES:
        return "snow"
    if code in _RAIN_CODES:
        return "rain"
    if code in (45, 48):
        return "fog"
    if code == 3:
        return "cloudy"
    if code == 2:
        return "partly-cloudy" if is_day else "night"
    return "sunny" if is_day else "night"


def _icon(page: Image.Image, center: int, middle: int, size: int, code: int, is_day: bool) -> None:
    source = _weather_icon(_icon_name(code, is_day))
    side = round(size * 1.65)
    icon = ImageOps.contain(source, (side, side), method=Image.Resampling.LANCZOS)
    left, top = center - icon.width // 2, middle - icon.height // 2
    if page.mode == "RGBA":
        page.alpha_composite(icon, (left, top))
        return
    page.paste(icon.convert(page.mode), (left, top), icon.getchannel("A"))


@cache
def _weather_icon(name: str) -> Image.Image:
    return Image.open(_WEATHER_ASSETS / "icons" / f"{name}.png").convert("RGBA")
