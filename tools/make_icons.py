#!/usr/bin/env python3
"""페이스노트 앱 아이콘 생성기 (192 / 512 PNG).

색은 앱의 다크 테마 팔레트를 그대로 씁니다.
  배경  #07090b ~ #12181d   /  포인트 #ccf000 (volt)  /  레드 #ff3b52  /  잉크 #eef3f6

사용법:
  python3 tools/make_icons.py            # icons/icon-192.png, icons/icon-512.png 생성
  python3 tools/make_icons.py --preview  # 미리보기 후보 3종을 icons/preview/ 에 저장
"""
from __future__ import annotations

import math
import os
import sys

from PIL import Image, ImageDraw, ImageFilter

S = 2048          # 작업 해상도 (4x supersampling)
OUT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "icons")

BG_TOP = (18, 24, 29)
BG_BOTTOM = (5, 7, 10)
VOLT = (204, 240, 0)
RED = (255, 59, 82)
INK = (238, 243, 246)
GRID = (255, 255, 255, 14)


def vertical_gradient(size: int) -> Image.Image:
    img = Image.new("RGB", (1, size))
    for y in range(size):
        t = y / (size - 1)
        # 중앙이 살짝 밝은 아주 완만한 그라데이션
        ease = 1 - abs(t - 0.28) / 0.72 if t < 1 else 0
        ease = max(0.0, min(1.0, ease))
        mix = 0.55 * ease + 0.45 * (1 - t)
        img.putpixel((0, y), tuple(round(BG_BOTTOM[i] + (BG_TOP[i] - BG_BOTTOM[i]) * mix) for i in range(3)))
    return img.resize((size, size), Image.BICUBIC)


def base_canvas() -> Image.Image:
    img = vertical_gradient(S).convert("RGBA")
    grid = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(grid)
    step = S // 16
    for x in range(0, S + 1, step):
        d.line([(x, 0), (x, S)], fill=GRID, width=max(1, S // 1024))
    for y in range(0, S + 1, step):
        d.line([(0, y), (S, y)], fill=GRID, width=max(1, S // 1024))
    return Image.alpha_composite(img, grid)


def arc_ring(d: ImageDraw.ImageDraw, box, start, end, color, width):
    d.arc(box, start=start, end=end, fill=color, width=width)


def rounded_bar(d: ImageDraw.ImageDraw, x0, y0, x1, y1, color, radius):
    d.rounded_rectangle([x0, y0, x1, y1], radius=radius, fill=color)


def design_ring_bars() -> Image.Image:
    """러닝 트랙 링 + 상승하는 스플릿 바."""
    img = base_canvas()
    d = ImageDraw.Draw(img)
    cx, cy = S / 2, S / 2 + S * 0.01
    r = S * 0.315
    w = S * 0.052
    arc_ring(d, [cx - r, cy - r, cx + r, cy + r], start=118, end=430, color=VOLT, width=int(w))
    # 레드 점: 링이 끊긴 지점
    ang = math.radians(430 - 360)
    dot = S * 0.036
    dx, dy = cx + r * math.cos(ang), cy + r * math.sin(ang)
    d.ellipse([dx - dot, dy - dot, dx + dot, dy + dot], fill=RED)
    # 내부 상승 바
    bx = cx - S * 0.135
    heights = [0.085, 0.125, 0.165]
    widths = [0.115, 0.16, 0.205]
    base_y = cy + S * 0.105
    bar_h = S * 0.042
    for i in range(3):
        y1 = base_y - (len(heights) - 1 - i) * (bar_h + S * 0.026)
        color = VOLT if i == 2 else INK
        rounded_bar(d, bx, y1 - bar_h, bx + S * widths[i], y1, color, int(bar_h / 2 * 0.55))
    return img


def design_ring_chevron() -> Image.Image:
    """러닝 트랙 링 + 앞으로 나가는 더블 셰브론."""
    img = base_canvas()
    d = ImageDraw.Draw(img)
    cx, cy = S / 2, S / 2 + S * 0.01
    r = S * 0.325
    w = S * 0.05
    arc_ring(d, [cx - r, cy - r, cx + r, cy + r], start=125, end=435, color=VOLT, width=int(w))
    # 셰브론 두 개
    for k, off in enumerate([-S * 0.085, S * 0.075]):
        x = cx + off
        top = cy - S * 0.145
        bot = cy + S * 0.145
        mid = x + S * 0.115
        d.line([(x, top), (mid, cy), (x, bot)], fill=INK, width=int(S * 0.058), joint="curve")
    return img


def design_stopwatch() -> Image.Image:
    """스톱워치 — 링 + 바늘 + 크라운 (기본 아이콘)."""
    img = base_canvas()
    cx, cy = S / 2, S / 2 + S * 0.035
    r = S * 0.315
    w = int(S * 0.055)

    # 링 뒤의 은은한 광원
    glow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse([cx - r, cy - r, cx + r, cy + r], outline=VOLT + (90,), width=int(S * 0.10))
    glow = glow.filter(ImageFilter.GaussianBlur(S * 0.035))
    img = Image.alpha_composite(img, glow)

    d = ImageDraw.Draw(img)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=VOLT, width=w)

    # 크라운
    crown_w = S * 0.052
    rounded_bar(d, cx - crown_w, cy - r - S * 0.085, cx + crown_w, cy - r + S * 0.008, VOLT, int(S * 0.022))

    # 바늘 (2시 방향)
    ang = math.radians(-58)
    d.line([(cx, cy), (cx + r * 0.70 * math.cos(ang), cy + r * 0.70 * math.sin(ang))],
           fill=INK, width=int(S * 0.040))
    d.ellipse([cx - S * 0.048, cy - S * 0.048, cx + S * 0.048, cy + S * 0.048], fill=INK)

    # 레드 팁
    tx, ty = cx + r * 0.755 * math.cos(ang), cy + r * 0.755 * math.sin(ang)
    d.ellipse([tx - S * 0.030, ty - S * 0.030, tx + S * 0.030, ty + S * 0.030], fill=RED)
    return img


DESIGNS = {
    "A_ring_bars": design_ring_bars,
    "B_ring_chevron": design_ring_chevron,
    "C_stopwatch": design_stopwatch,
}


def save(img: Image.Image, path: str, size: int) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    img.resize((size, size), Image.LANCZOS).convert("RGB").save(path, "PNG", optimize=True)
    print("wrote", path)


def main() -> None:
    if "--preview" in sys.argv:
        for name, fn in DESIGNS.items():
            save(fn(), os.path.join(OUT_DIR, "preview", name + ".png"), 512)
        return
    choice = os.environ.get("PACENOTE_ICON", "C_stopwatch")
    img = DESIGNS[choice]()
    save(img, os.path.join(OUT_DIR, "icon-192.png"), 192)
    save(img, os.path.join(OUT_DIR, "icon-512.png"), 512)


if __name__ == "__main__":
    main()
