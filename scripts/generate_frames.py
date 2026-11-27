#!/usr/bin/env python3
"""
Generate 100 unique, high-craft SVG mirror frames (10 categories x 10 designs),
their dedicated mirror-sheen thumbnail SVGs, and metadata JSON for backend & frontend.

All frame SVGs use viewBox="0 0 1200 900" (4:3) with a 100% transparent center
aperture using evenodd cutouts so live camera feeds and captured photos align cleanly.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Callable

W, H = 1200, 900

ROOT = Path(__file__).resolve().parent.parent
PUBLIC_FRAMES = ROOT / "frontend" / "public" / "frames"
BACKEND_JSON = ROOT / "backend" / "data" / "frames.json"
FRONTEND_JSON = ROOT / "frontend" / "lib" / "frames-data.json"


# ---------------------------------------------------------------------------
# Geometry Helpers
# ---------------------------------------------------------------------------

def rect_cutout(x: float, y: float, w: float, h: float, r: float = 0) -> str:
    """Create a clockwise-outer, counter-clockwise-inner evenodd bezel path."""
    outer = f"M0 0 H{W} V{H} H0 Z"
    if r <= 0:
        inner = f"M{x} {y} H{x + w} V{y + h} H{x} Z"
    else:
        r = min(r, w / 2, h / 2)
        inner = (
            f"M{x + r} {y} "
            f"H{x + w - r} A{r} {r} 0 0 1 {x + w} {y + r} "
            f"V{y + h - r} A{r} {r} 0 0 1 {x + w - r} {y + h} "
            f"H{x + r} A{r} {r} 0 0 1 {x} {y + h - r} "
            f"V{y + r} A{r} {r} 0 0 1 {x + r} {y} Z"
        )
    return f"{outer} {inner}"


def arch_cutout(x: float, y: float, w: float, h: float, arch_r: float | None = None) -> str:
    outer = f"M0 0 H{W} V{H} H0 Z"
    rx = w / 2
    ry = arch_r if arch_r is not None else min(w * 0.42, h * 0.48)
    inner = (
        f"M{x} {y + ry} "
        f"A{rx} {ry} 0 0 1 {x + w} {y + ry} "
        f"V{y + h} H{x} Z"
    )
    return f"{outer} {inner}"


def oval_cutout(cx: float, cy: float, rx: float, ry: float) -> str:
    outer = f"M0 0 H{W} V{H} H0 Z"
    inner = (
        f"M{cx - rx} {cy} "
        f"A{rx} {ry} 0 1 0 {cx + rx} {cy} "
        f"A{rx} {ry} 0 1 0 {cx - rx} {cy} Z"
    )
    return f"{outer} {inner}"


def octagon_cutout(x: float, y: float, w: float, h: float, chamfer: float) -> str:
    outer = f"M0 0 H{W} V{H} H0 Z"
    c = chamfer
    inner = (
        f"M{x + c} {y} H{x + w - c} L{x + w} {y + c} "
        f"V{y + h - c} L{x + w - c} {y + h} H{x + c} "
        f"L{x} {y + h - c} V{y + c} Z"
    )
    return f"{outer} {inner}"


def scallop_cutout(x: float, y: float, w: float, h: float, nx: int = 10, ny: int = 8, depth: float = 18) -> str:
    outer = f"M0 0 H{W} V{H} H0 Z"
    pts: list[str] = [f"M{x} {y}"]
    dx = w / nx
    for i in range(nx):
        x1 = x + i * dx + dx / 2
        x2 = x + (i + 1) * dx
        pts.append(f"Q{x1:.1f} {y + depth:.1f} {x2:.1f} {y}")
    dy = h / ny
    for i in range(ny):
        y1 = y + i * dy + dy / 2
        y2 = y + (i + 1) * dy
        pts.append(f"Q{x + w - depth:.1f} {y1:.1f} {x + w} {y2:.1f}")
    for i in range(nx):
        x1 = x + w - i * dx - dx / 2
        x2 = x + w - (i + 1) * dx
        pts.append(f"Q{x1:.1f} {y + h - depth:.1f} {x2:.1f} {y + h}")
    for i in range(ny):
        y1 = y + h - i * dy - dy / 2
        y2 = y + h - (i + 1) * dy
        pts.append(f"Q{x + depth:.1f} {y1:.1f} {x} {y2:.1f}")
    pts.append("Z")
    return f"{outer} {' '.join(pts)}"


def inner_stroke_rect(x: float, y: float, w: float, h: float, r: float, stroke: str, sw: float, extra: str = "") -> str:
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="none" stroke="{stroke}" stroke-width="{sw}" {extra}/>'


def four_corners(snippet_fn: Callable[[float, float, int], str]) -> str:
    """Place a corner ornament at TL(0), TR(90), BR(180), BL(270)."""
    transforms = [
        (0, 0, 0),
        (W, 0, 90),
        (W, H, 180),
        (0, H, 270),
    ]
    out = []
    for idx, (tx, ty, rot) in enumerate(transforms):
        # Use mirror-symmetric scaling for clean corner alignment
        if idx == 0:
            t = ""
        elif idx == 1:
            t = f'transform="translate({W},0) scale(-1,1)"'
        elif idx == 2:
            t = f'transform="translate({W},{H}) scale(-1,-1)"'
        else:
            t = f'transform="translate(0,{H}) scale(1,-1)"'
        out.append(f'<g {t}>{snippet_fn(tx, ty, idx)}</g>')
    return "\n".join(out)


def blossom(cx: float, cy: float, r: float, petals: int, petal_color: str, center_color: str, rot: float = 0) -> str:
    parts = [f'<g transform="translate({cx:.1f},{cy:.1f}) rotate({rot:.1f})">']
    for i in range(petals):
        ang = (360 / petals) * i
        parts.append(
            f'<ellipse cx="0" cy="{-r * 0.58:.1f}" rx="{r * 0.34:.1f}" ry="{r * 0.55:.1f}" '
            f'fill="{petal_color}" transform="rotate({ang:.1f})"/>'
        )
    parts.append(f'<circle cx="0" cy="0" r="{r * 0.28:.1f}" fill="{center_color}"/>')
    parts.append("</g>")
    return "".join(parts)


def star_poly(cx: float, cy: float, r_outer: float, r_inner: float, points: int, fill: str, rot: float = -90) -> str:
    coords = []
    for i in range(points * 2):
        r = r_outer if i % 2 == 0 else r_inner
        a = math.radians(rot + i * (180 / points))
        coords.append(f"{cx + r * math.cos(a):.1f},{cy + r * math.sin(a):.1f}")
    return f'<polygon points="{" ".join(coords)}" fill="{fill}"/>'


def wrap_svg(defs: str, body: str, is_thumb: bool = False) -> str:
    thumb_bg = ""
    if is_thumb:
        thumb_bg = """
  <defs>
    <linearGradient id="__mirrorGlass" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#dfe6ec"/>
      <stop offset="45%" stop-color="#f7f5f0"/>
      <stop offset="65%" stop-color="#e5ebf0"/>
      <stop offset="100%" stop-color="#cfd8e0"/>
    </linearGradient>
  </defs>
  <rect width="1200" height="900" fill="url(#__mirrorGlass)"/>
  <path d="M180 0 L420 0 L120 900 L0 900 L0 640 Z" fill="#ffffff" opacity="0.45"/>
  <path d="M470 0 L540 0 L240 900 L170 900 Z" fill="#ffffff" opacity="0.32"/>
"""
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" fill="none">
{thumb_bg}
  <defs>
{defs}
  </defs>
{body}
</svg>
'''


# ---------------------------------------------------------------------------
# Category 1: Classic Wooden Frames (10)
# ---------------------------------------------------------------------------

def make_classic_frames() -> list[dict]:
    items = []

    # 1. Cathedral Arch Walnut
    items.append((
        "classic-01", "Cathedral Arch Walnut", "#5C3A21", "Arched Hardwood",
        "Deep American walnut frame featuring a graceful cathedral arch cutout and brass inlay.",
        """
        <linearGradient id="w1" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stop-color="#6B4426"/><stop offset="50%" stop-color="#4A2D18"/><stop offset="100%" stop-color="#331D0E"/>
        </linearGradient>
        <pattern id="g1" width="120" height="40" patternUnits="userSpaceOnUse">
          <path d="M0 10 Q30 4 60 12 T120 10 M0 28 Q40 34 80 24 T120 28" stroke="#281408" stroke-width="1.6" opacity="0.28" fill="none"/>
        </pattern>""",
        f"""
        <path d="{arch_cutout(92, 74, 1016, 762, 230)}" fill="url(#w1)" fill-rule="evenodd"/>
        <path d="{arch_cutout(92, 74, 1016, 762, 230)}" fill="url(#g1)" fill-rule="evenodd"/>
        <path d="M92 304 A508 230 0 0 1 1108 304 V836 H92 Z" stroke="#C5A46D" stroke-width="4" fill="none"/>
        <path d="M72 292 A528 248 0 0 1 1128 292 V854 H72 Z" stroke="#2A160B" stroke-width="6" fill="none" opacity="0.55"/>
        <rect x="20" y="20" width="1160" height="860" stroke="#8C5D38" stroke-width="3" fill="none" opacity="0.5"/>"""
    ))

    # 2. Stepped Shaker Oak
    items.append((
        "classic-02", "Stepped Shaker Oak", "#B5895A", "Craftsman Joinery",
        "Warm honey oak with stepped mitered molding and pegged mortise corners.",
        """
        <linearGradient id="w2" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="#CAA06E"/><stop offset="50%" stop-color="#B0814E"/><stop offset="100%" stop-color="#8C6235"/>
        </linearGradient>""",
        f"""
        <path d="{rect_cutout(88, 76, 1024, 748, 6)}" fill="url(#w2)" fill-rule="evenodd"/>
        <path d="M0 0 L88 76 M1200 0 L1112 76 M0 900 L88 824 M1200 900 L1112 824" stroke="#5A3C1E" stroke-width="3" opacity="0.6"/>
        {inner_stroke_rect(34, 30, 1132, 840, 4, "#DFBC8E", 3)}
        {inner_stroke_rect(64, 56, 1072, 788, 4, "#6F4B26", 5)}
        {inner_stroke_rect(88, 76, 1024, 748, 6, "#4A2E14", 4)}
        <circle cx="48" cy="44" r="6" fill="#5A3C1E"/><circle cx="1152" cy="44" r="6" fill="#5A3C1E"/>
        <circle cx="48" cy="856" r="6" fill="#5A3C1E"/><circle cx="1152" cy="856" r="6" fill="#5A3C1E"/>"""
    ))

    # 3. Bamboo Lattice Teak
    bamboo_nodes = []
    for x in range(110, 1120, 140):
        bamboo_nodes.append(f'<rect x="{x}" y="18" width="8" height="44" rx="3" fill="#6D4B22"/>')
        bamboo_nodes.append(f'<rect x="{x}" y="838" width="8" height="44" rx="3" fill="#6D4B22"/>')
    for y in range(120, 800, 140):
        bamboo_nodes.append(f'<rect x="18" y="{y}" width="44" height="8" rx="3" fill="#6D4B22"/>')
        bamboo_nodes.append(f'<rect x="1138" y="{y}" width="44" height="8" rx="3" fill="#6D4B22"/>')
    items.append((
        "classic-03", "Bamboo Lattice Teak", "#A67B43", "Tropical Wood",
        "Hand-lashed golden teak bamboo stalks with carved joint rings and woven corner ties.",
        """
        <linearGradient id="w3h" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="#D4AE6E"/><stop offset="50%" stop-color="#B08446"/><stop offset="100%" stop-color="#7B5624"/>
        </linearGradient>
        <linearGradient id="w3v" x1="0" y1="0" x2="1" y2="0">
          <stop offset="0%" stop-color="#D4AE6E"/><stop offset="50%" stop-color="#B08446"/><stop offset="100%" stop-color="#7B5624"/>
        </linearGradient>""",
        f"""
        <path d="{rect_cutout(78, 72, 1044, 756, 20)}" fill="url(#w3h)" fill-rule="evenodd" opacity="0.25"/>
        <rect x="14" y="18" width="1172" height="44" rx="22" fill="url(#w3h)" stroke="#5B3D1A" stroke-width="3"/>
        <rect x="14" y="838" width="1172" height="44" rx="22" fill="url(#w3h)" stroke="#5B3D1A" stroke-width="3"/>
        <rect x="18" y="14" width="44" height="872" rx="22" fill="url(#w3v)" stroke="#5B3D1A" stroke-width="3"/>
        <rect x="1138" y="14" width="44" height="872" rx="22" fill="url(#w3v)" stroke="#5B3D1A" stroke-width="3"/>
        {''.join(bamboo_nodes)}
        {four_corners(lambda x, y, i: '<path d="M12 68 L68 12 M18 76 L76 18 M24 84 L84 24" stroke="#4D3316" stroke-width="6" stroke-linecap="round"/>')}"""
    ))

    # 4. Herringbone Parquet Cedar
    items.append((
        "classic-04", "Herringbone Parquet Cedar", "#945434", "Parquet Inlay",
        "Rich red cedar arranged in an intricate geometric herringbone parquet border.",
        """
        <pattern id="herring" width="48" height="48" patternUnits="userSpaceOnUse">
          <rect width="48" height="48" fill="#8B4D2F"/>
          <path d="M0 0 L24 24 L0 48 Z" fill="#A6613E"/>
          <path d="M48 0 L24 24 L48 48 Z" fill="#733B20"/>
          <path d="M0 0 L48 0 L24 24 Z" fill="#B5724E"/>
          <path d="M0 48 L48 48 L24 24 Z" fill="#633219"/>
        </pattern>""",
        f"""
        <path d="{rect_cutout(90, 78, 1020, 744, 10)}" fill="url(#herring)" fill-rule="evenodd"/>
        {inner_stroke_rect(90, 78, 1020, 744, 10, "#E0B98C", 5)}
        {inner_stroke_rect(12, 12, 1176, 876, 8, "#4A2411", 6)}"""
    ))

    # 5. Carved Rope Mahogany
    rope_dots = []
    for x in range(44, 1160, 28):
        rope_dots.append(f'<ellipse cx="{x}" cy="38" rx="12" ry="7" transform="rotate(32 {x} 38)" fill="#9E5238" stroke="#3F150B" stroke-width="2"/>')
        rope_dots.append(f'<ellipse cx="{x}" cy="862" rx="12" ry="7" transform="rotate(32 {x} 862)" fill="#9E5238" stroke="#3F150B" stroke-width="2"/>')
    for y in range(48, 860, 28):
        rope_dots.append(f'<ellipse cx="42" cy="{y}" rx="7" ry="12" transform="rotate(32 42 {y})" fill="#9E5238" stroke="#3F150B" stroke-width="2"/>')
        rope_dots.append(f'<ellipse cx="1158" cy="{y}" rx="7" ry="12" transform="rotate(32 1158 {y})" fill="#9E5238" stroke="#3F150B" stroke-width="2"/>')
    items.append((
        "classic-05", "Carved Rope Mahogany", "#6B2416", "Turned Carving",
        "Lustrous Cuban mahogany bordered by continuous hand-turned rope relief.",
        """
        <linearGradient id="w5" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stop-color="#7B2D1D"/><stop offset="100%" stop-color="#45130A"/>
        </linearGradient>""",
        f"""
        <path d="{rect_cutout(86, 74, 1028, 752, 18)}" fill="url(#w5)" fill-rule="evenodd"/>
        {''.join(rope_dots)}
        {inner_stroke_rect(86, 74, 1028, 752, 18, "#C68B59", 4)}"""
    ))

    # 6. Mid-Century Rounded Ash
    items.append((
        "classic-06", "Mid-Century Rounded Ash", "#D5B88E", "Scandi Modern",
        "Pale blonde ash wood with generous pill-curved corners and subtle walnut spline keys.",
        """
        <linearGradient id="w6" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stop-color="#E6CFA8"/><stop offset="50%" stop-color="#CFAF7E"/><stop offset="100%" stop-color="#B8935F"/>
        </linearGradient>""",
        f"""
        <path d="{rect_cutout(84, 72, 1032, 756, 95)}" fill="url(#w6)" fill-rule="evenodd"/>
        {inner_stroke_rect(84, 72, 1032, 756, 95, "#9A7544", 5)}
        {inner_stroke_rect(14, 14, 1172, 872, 120, "#EBD8B7", 4)}
        {four_corners(lambda x, y, i: '<path d="M46 92 L92 46" stroke="#5D3D22" stroke-width="9" stroke-linecap="round"/>')}"""
    ))

    # 7. Double-Bevel Cherry
    items.append((
        "classic-07", "Double-Bevel Cherry", "#8B3624", "Gallery Bevel",
        "Warm satin cherry wood with dual angled bevels and a crisp cream slip liner.",
        """
        <linearGradient id="w7a" x1="0" y1="0" x2="1" y2="0">
          <stop offset="0%" stop-color="#9E422B"/><stop offset="50%" stop-color="#762A19"/><stop offset="100%" stop-color="#9E422B"/>
        </linearGradient>""",
        f"""
        <path d="{rect_cutout(94, 80, 1012, 740, 4)}" fill="url(#w7a)" fill-rule="evenodd"/>
        {inner_stroke_rect(28, 24, 1144, 852, 2, "#C97558", 4)}
        {inner_stroke_rect(54, 46, 1092, 808, 2, "#4F190E", 5)}
        {inner_stroke_rect(82, 68, 1036, 764, 4, "#F2E9DA", 12)}
        {inner_stroke_rect(94, 80, 1012, 740, 4, "#B59C7A", 2)}"""
    ))

    # 8. Rustic Driftwood Plank
    planks = []
    for y in [0, 32, 845, 875]:
        planks.append(f'<rect x="0" y="{y}" width="1200" height="28" fill="#8E8173" stroke="#5A4F44" stroke-width="2"/>')
    items.append((
        "classic-08", "Rustic Driftwood Plank", "#8F8273", "Coastal Timber",
        "Weathered coastal driftwood boards with iron nail heads and organic grain splits.",
        """
        <linearGradient id="w8" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stop-color="#ACA090"/><stop offset="50%" stop-color="#877A6B"/><stop offset="100%" stop-color="#6B6053"/>
        </linearGradient>""",
        f"""
        <path d="{rect_cutout(88, 76, 1024, 748, 4)}" fill="url(#w8)" fill-rule="evenodd"/>
        <path d="M0 38 H1200 M0 862 H1200 M44 0 V900 M1156 0 V900" stroke="#4D4339" stroke-width="3" opacity="0.65"/>
        <path d="M180 18 Q360 28 540 16 M680 882 Q880 870 1050 884 M20 220 Q34 400 18 580 M1180 280 Q1166 460 1182 640" stroke="#4A4036" stroke-width="2" opacity="0.5"/>
        {four_corners(lambda x, y, i: '<circle cx="24" cy="24" r="5" fill="#3B3530"/><circle cx="62" cy="24" r="5" fill="#3B3530"/><circle cx="24" cy="60" r="5" fill="#3B3530"/>')}
        {inner_stroke_rect(88, 76, 1024, 748, 4, "#3E362E", 5)}"""
    ))

    # 9. Scalloped Maple
    items.append((
        "classic-09", "Scalloped Maple", "#D7AE74", "Carved Scallop",
        "Silky birdseye maple carved into a playful scalloped inner aperture.",
        """
        <linearGradient id="w9" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="#EAC993"/><stop offset="100%" stop-color="#BD8E4F"/>
        </linearGradient>""",
        f"""
        <path d="{scallop_cutout(82, 70, 1036, 760, 12, 9, 18)}" fill="url(#w9)" fill-rule="evenodd"/>
        <path d="{scallop_cutout(82, 70, 1036, 760, 12, 9, 18).split('Z ', 1)[1]}" stroke="#7A5427" stroke-width="5" fill="none"/>
        {inner_stroke_rect(22, 20, 1156, 860, 14, "#F4DBB0", 3)}"""
    ))

    # 10. Fluted Pilaster Ebony
    flutes = []
    for y in range(60, 850, 22):
        flutes.append(f'<line x1="20" y1="{y}" x2="72" y2="{y}" stroke="#3B3B3B" stroke-width="4"/>')
        flutes.append(f'<line x1="1128" y1="{y}" x2="1180" y2="{y}" stroke="#3B3B3B" stroke-width="4"/>')
    items.append((
        "classic-10", "Fluted Pilaster Ebony", "#272421", "Architectural Wood",
        "Matte ebonized oak columns with carved horizontal fluting and warm brass capitals.",
        """
        <linearGradient id="w10" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stop-color="#35312D"/><stop offset="100%" stop-color="#191715"/>
        </linearGradient>""",
        f"""
        <path d="{rect_cutout(88, 72, 1024, 756, 2)}" fill="url(#w10)" fill-rule="evenodd"/>
        {''.join(flutes)}
        <rect x="14" y="14" width="66" height="44" fill="#B5935B" stroke="#6B532A" stroke-width="2"/>
        <rect x="1120" y="14" width="66" height="44" fill="#B5935B" stroke="#6B532A" stroke-width="2"/>
        <rect x="14" y="842" width="66" height="44" fill="#B5935B" stroke="#6B532A" stroke-width="2"/>
        <rect x="1120" y="842" width="66" height="44" fill="#B5935B" stroke="#6B532A" stroke-width="2"/>
        {inner_stroke_rect(88, 72, 1024, 756, 2, "#C5A46D", 3)}"""
    ))

    return [{"cat": "classic", "catLabel": "Classic Wooden", "id": a, "name": b, "accent": c, "tag": d, "desc": e, "defs": f, "body": g} for a, b, c, d, e, f, g in items]


# ---------------------------------------------------------------------------
# Category 2: Luxury Gold Frames (10)
# ---------------------------------------------------------------------------

def make_luxury_frames() -> list[dict]:
    items = []
    gold_grad = """
        <linearGradient id="goldMain" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stop-color="#F6E3A6"/><stop offset="28%" stop-color="#C99E48"/>
          <stop offset="52%" stop-color="#FFF0BC"/><stop offset="76%" stop-color="#A67B28"/><stop offset="100%" stop-color="#E8C975"/>
        </linearGradient>"""

    # 1. Art Deco Sunburst Brass
    rays = []
    # Draw crisp Art Deco sunburst rays strictly inside the outer bezel band
    for i in range(0, 1201, 48):
        rays.append(f'<line x1="{i}" y1="0" x2="{600 + (i - 600) * 0.85:.1f}" y2="74" stroke="#FFF6D6" stroke-width="2" opacity="0.5"/>')
        rays.append(f'<line x1="{i}" y1="900" x2="{600 + (i - 600) * 0.85:.1f}" y2="826" stroke="#FFF6D6" stroke-width="2" opacity="0.5"/>')
    for j in range(0, 901, 45):
        rays.append(f'<line x1="0" y1="{j}" x2="88" y2="{450 + (j - 450) * 0.85:.1f}" stroke="#FFF6D6" stroke-width="2" opacity="0.5"/>')
        rays.append(f'<line x1="1200" y1="{j}" x2="1112" y2="{450 + (j - 450) * 0.85:.1f}" stroke="#FFF6D6" stroke-width="2" opacity="0.5"/>')
    items.append((
        "luxury-01", "Art Deco Sunburst Brass", "#D4AF37", "Art Deco",
        "1920s Gatsby-inspired stepped brass frame radiating geometric sunburst rays.",
        gold_grad,
        f"""
        <path d="{octagon_cutout(88, 74, 1024, 752, 52)}" fill="url(#goldMain)" fill-rule="evenodd"/>
        <g>{''.join(rays)}</g>
        <path d="M140 74 H1060 L1112 126 V774 L1060 826 H140 L88 774 V126 Z" stroke="#5A4010" stroke-width="5" fill="none"/>
        <path d="M126 52 H1074 L1144 122 V778 L1074 848 H126 L56 778 V122 Z" stroke="#FFF6D6" stroke-width="3" fill="none"/>"""
    ))

    # 2. Versailles Filigree Gold
    scroll_corner = '<path d="M16 110 C16 40 40 16 110 16 C70 28 52 46 44 82 C68 62 94 56 128 56 C78 72 60 94 54 134 Z" fill="#FFF3C4" stroke="#7E5918" stroke-width="2.5"/>'
    items.append((
        "luxury-02", "Versailles Filigree Gold", "#C5A46D", "French Gilt",
        "Opulent gilded molding crowned with sculpted baroque corner filigree.",
        gold_grad,
        f"""
        <path d="{rect_cutout(92, 78, 1016, 744, 18)}" fill="url(#goldMain)" fill-rule="evenodd"/>
        {inner_stroke_rect(30, 26, 1140, 848, 14, "#7C5818", 5)}
        {inner_stroke_rect(64, 54, 1072, 792, 16, "#FFF2C2", 3)}
        {inner_stroke_rect(92, 78, 1016, 744, 18, "#6E4C12", 4)}
        {four_corners(lambda x, y, i: scroll_corner)}"""
    ))

    # 3. Brutalist Hammered Gold
    hammer = []
    for x in range(20, 1190, 34):
        hammer.append(f'<circle cx="{x}" cy="34" r="14" fill="#E3BE62" stroke="#8C651D" stroke-width="1.5" opacity="0.65"/>')
        hammer.append(f'<circle cx="{x}" cy="866" r="14" fill="#E3BE62" stroke="#8C651D" stroke-width="1.5" opacity="0.65"/>')
    for y in range(60, 840, 34):
        hammer.append(f'<circle cx="38" cy="{y}" r="14" fill="#E3BE62" stroke="#8C651D" stroke-width="1.5" opacity="0.65"/>')
        hammer.append(f'<circle cx="1162" cy="{y}" r="14" fill="#E3BE62" stroke="#8C651D" stroke-width="1.5" opacity="0.65"/>')
    items.append((
        "luxury-03", "Brutalist Hammered Gold", "#B88C32", "Sculptural Metal",
        "Hand-forged hammered gold relief border with organic textured facets.",
        gold_grad,
        f"""
        <path d="{rect_cutout(82, 72, 1036, 756, 8)}" fill="url(#goldMain)" fill-rule="evenodd"/>
        {''.join(hammer)}
        {inner_stroke_rect(82, 72, 1036, 756, 8, "#69490F", 5)}"""
    ))

    # 4. Double Hairline Champagne
    items.append((
        "luxury-04", "Double Hairline Champagne", "#C5A46D", "Quiet Luxury",
        "Ultra-refined champagne gold double-wire frame on a whisper-thin satin rim.",
        gold_grad,
        f"""
        <path d="{rect_cutout(62, 54, 1076, 792, 28)}" fill="url(#goldMain)" fill-rule="evenodd" opacity="0.92"/>
        <path d="{rect_cutout(46, 40, 1108, 820, 34)}" fill="#FBF8F1" fill-rule="evenodd" opacity="0.3"/>
        {inner_stroke_rect(26, 22, 1148, 856, 38, "#C5A46D", 5)}
        {inner_stroke_rect(44, 38, 1112, 824, 32, "#FFF3D2", 2.5)}
        {inner_stroke_rect(62, 54, 1076, 792, 28, "#8F6D2B", 3)}"""
    ))

    # 5. Pearl-Beaded Gilt
    beads = []
    for x in range(60, 1150, 26):
        beads.append(f'<circle cx="{x}" cy="58" r="8" fill="#FAF4E6" stroke="#A17929" stroke-width="2"/>')
        beads.append(f'<circle cx="{x}" cy="842" r="8" fill="#FAF4E6" stroke="#A17929" stroke-width="2"/>')
    for y in range(84, 820, 26):
        beads.append(f'<circle cx="70" cy="{y}" r="8" fill="#FAF4E6" stroke="#A17929" stroke-width="2"/>')
        beads.append(f'<circle cx="1130" cy="{y}" r="8" fill="#FAF4E6" stroke="#A17929" stroke-width="2"/>')
    items.append((
        "luxury-05", "Pearl-Beaded Gilt", "#DFBE6F", "Couture Pearl",
        "Luminous 24k gold trim lined with a continuous string of ivory cabochon pearls.",
        gold_grad,
        f"""
        <path d="{rect_cutout(90, 76, 1020, 748, 22)}" fill="url(#goldMain)" fill-rule="evenodd"/>
        {''.join(beads)}
        {inner_stroke_rect(90, 76, 1020, 748, 22, "#7A5816", 4)}"""
    ))

    # 6. Octagonal Mirror-Cut Gold
    items.append((
        "luxury-06", "Octagonal Mirror-Cut Gold", "#CFA546", "Faceted Cut",
        "Precision-faceted octagonal gold bezel inspired by emerald-cut fine jewelry.",
        gold_grad,
        f"""
        <path d="{octagon_cutout(92, 74, 1016, 752, 110)}" fill="url(#goldMain)" fill-rule="evenodd"/>
        <path d="M202 74 L998 74 L1108 184 L1108 716 L998 826 L202 826 L92 716 L92 184 Z" stroke="#6E4C14" stroke-width="5" fill="none"/>
        <path d="M180 40 L1020 40 L1148 168 L1148 732 L1020 860 L180 860 L52 732 L52 168 Z" stroke="#FFF4C9" stroke-width="3" fill="none"/>"""
    ))

    # 7. Ribbon-Tied Medallion Gold
    items.append((
        "luxury-07", "Ribbon-Tied Medallion Gold", "#C9A14A", "Marie Antoinette",
        "Oval dressing-table gold mirror crowned with a sculpted Louis XVI bow crest.",
        gold_grad,
        f"""
        <path d="{oval_cutout(600, 465, 480, 365)}" fill="url(#goldMain)" fill-rule="evenodd"/>
        <ellipse cx="600" cy="465" rx="480" ry="365" stroke="#6E4D14" stroke-width="6" fill="none"/>
        <ellipse cx="600" cy="465" rx="506" ry="388" stroke="#FFF4C8" stroke-width="3" fill="none"/>
        <g transform="translate(600,72)">
          <path d="M0 0 C-70 -48 -140 -26 -110 18 C-80 54 -24 22 0 10 C24 22 80 54 110 18 C140 -26 70 -48 0 0 Z" fill="url(#goldMain)" stroke="#6E4D14" stroke-width="4"/>
          <circle cx="0" cy="6" r="18" fill="#FFF2BF" stroke="#6E4D14" stroke-width="4"/>
        </g>"""
    ))

    # 8. Greek Key Meander Gold
    meander = []
    for x in range(40, 1140, 60):
        meander.append(f'<path d="M{x} 52 H{x+42} V20 H{x+14} V40 H{x+28} V30" stroke="#5B3E0B" stroke-width="4" fill="none"/>')
        meander.append(f'<path d="M{x} 848 H{x+42} V880 H{x+14} V860 H{x+28} V870" stroke="#5B3E0B" stroke-width="4" fill="none"/>')
    for y in range(80, 800, 60):
        meander.append(f'<path d="M52 {y} V{y+42} H20 V{y+14} H40 V{y+28} H30" stroke="#5B3E0B" stroke-width="4" fill="none"/>')
        meander.append(f'<path d="M1148 {y} V{y+42} H1180 V{y+14} H1160 V{y+28} H1170" stroke="#5B3E0B" stroke-width="4" fill="none"/>')
    items.append((
        "luxury-08", "Greek Key Meander Gold", "#D1A948", "Neoclassical",
        "Classical Greek key fretwork engraved across brushed 18k gold channels.",
        gold_grad,
        f"""
        <path d="{rect_cutout(86, 74, 1028, 752, 4)}" fill="url(#goldMain)" fill-rule="evenodd"/>
        {''.join(meander)}
        {inner_stroke_rect(86, 74, 1028, 752, 4, "#FFF5CE", 3)}"""
    ))

    # 9. Starburst Halo Gilt
    stars = []
    for i in range(28):
        ang = i * (360 / 28)
        rad = math.radians(ang)
        sx = 600 + 540 * math.cos(rad)
        sy = 450 + 405 * math.sin(rad)
        stars.append(star_poly(sx, sy, 22, 8, 8, "#FFF6D4", rot=ang))
    items.append((
        "luxury-09", "Starburst Halo Gilt", "#DFB750", "Celestial Gold",
        "Radiant gold halo studded with eight-pointed celestial star medallions.",
        gold_grad,
        f"""
        <path d="{oval_cutout(600, 450, 465, 355)}" fill="url(#goldMain)" fill-rule="evenodd"/>
        <ellipse cx="600" cy="450" rx="465" ry="355" stroke="#6E4E12" stroke-width="6" fill="none"/>
        {''.join(stars)}"""
    ))

    # 10. Fluted Empire Column Gold
    items.append((
        "luxury-10", "Fluted Empire Column Gold", "#C2993D", "Empire Style",
        "Architectural gold mirror with vertical column fluting and stepped cornice lintel.",
        gold_grad,
        f"""
        <path d="{rect_cutout(94, 82, 1012, 736, 0)}" fill="url(#goldMain)" fill-rule="evenodd"/>
        <rect x="0" y="0" width="1200" height="44" fill="url(#goldMain)" stroke="#6B4B11" stroke-width="3"/>
        <rect x="18" y="44" width="60" height="812" fill="url(#goldMain)" stroke="#6B4B11" stroke-width="3"/>
        <rect x="1122" y="44" width="60" height="812" fill="url(#goldMain)" stroke="#6B4B11" stroke-width="3"/>
        <line x1="34" y1="68" x2="34" y2="832" stroke="#7A5616" stroke-width="3"/>
        <line x1="48" y1="68" x2="48" y2="832" stroke="#FFF2C2" stroke-width="2"/>
        <line x1="62" y1="68" x2="62" y2="832" stroke="#7A5616" stroke-width="3"/>
        <line x1="1138" y1="68" x2="1138" y2="832" stroke="#7A5616" stroke-width="3"/>
        <line x1="1152" y1="68" x2="1152" y2="832" stroke="#FFF2C2" stroke-width="2"/>
        <line x1="1166" y1="68" x2="1166" y2="832" stroke="#7A5616" stroke-width="3"/>
        {inner_stroke_rect(94, 82, 1012, 736, 0, "#593C0A", 4)}"""
    ))

    return [{"cat": "luxury", "catLabel": "Luxury Gold", "id": a, "name": b, "accent": c, "tag": d, "desc": e, "defs": f, "body": g} for a, b, c, d, e, f, g in items]


# ---------------------------------------------------------------------------
# Category 3: Minimal Modern Frames (10)
# ---------------------------------------------------------------------------

def make_modern_frames() -> list[dict]:
    items = []

    # 1. Floating Glass Dual-Line
    items.append((
        "modern-01", "Floating Glass Dual-Line", "#242424", "Ultra Minimal",
        "Crisp obsidian hairline border suspended inside a translucent architectural mat.",
        "",
        f"""
        <path d="{rect_cutout(68, 56, 1064, 788, 24)}" fill="#FFFFFF" fill-opacity="0.72" fill-rule="evenodd"/>
        {inner_stroke_rect(68, 56, 1064, 788, 24, "#242424", 4)}
        {inner_stroke_rect(34, 28, 1132, 844, 34, "#242424", 1.5, 'opacity="0.35"')}"""
    ))

    # 2. Chamfered Slate Bezel
    items.append((
        "modern-02", "Chamfered Slate Bezel", "#4A5568", "Industrial",
        "Matte slate-grey anodized aluminum bezel with clean 45-degree chamfered corners.",
        """
        <linearGradient id="m2" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stop-color="#4A525D"/><stop offset="100%" stop-color="#262B32"/>
        </linearGradient>""",
        f"""
        <path d="{octagon_cutout(78, 64, 1044, 772, 46)}" fill="url(#m2)" fill-rule="evenodd"/>
        <path d="M124 64 H1076 L1122 110 V790 L1076 836 H124 L78 790 V110 Z" stroke="#9AA5B1" stroke-width="2.5" fill="none"/>"""
    ))

    # 3. Pill-Arch Matte Black
    items.append((
        "modern-03", "Pill-Arch Matte Black", "#1F1F1F", "Architectural Arch",
        "Sculpted matte-black vanity arch mirror with soft editorial studio edges.",
        "",
        f"""
        <path d="{arch_cutout(86, 62, 1028, 782, 240)}" fill="#1E1E1E" fill-rule="evenodd"/>
        <path d="M86 302 A514 240 0 0 1 1114 302 V844 H86 Z" stroke="#525252" stroke-width="3" fill="none"/>"""
    ))

    # 4. Asymmetrical Editorial Grid
    items.append((
        "modern-04", "Asymmetrical Editorial Grid", "#C5A46D", "Swiss Grid",
        "Gallery-inspired cream border with asymmetric Swiss typography guide lines.",
        "",
        f"""
        <path d="{rect_cutout(92, 64, 1016, 740, 0)}" fill="#F4EFE6" fill-rule="evenodd"/>
        <line x1="92" y1="0" x2="92" y2="900" stroke="#242424" stroke-width="2"/>
        <line x1="1108" y1="0" x2="1108" y2="900" stroke="#242424" stroke-width="2"/>
        <line x1="0" y1="64" x2="1200" y2="64" stroke="#242424" stroke-width="2"/>
        <line x1="0" y1="804" x2="1200" y2="804" stroke="#242424" stroke-width="2"/>
        <rect x="92" y="828" width="140" height="8" fill="#C5A46D"/>
        <circle cx="1096" cy="832" r="7" fill="#242424"/>"""
    ))

    # 5. Terrazzo Speckled Border
    chips = []
    palette = ["#C5A46D", "#D98A6C", "#7C9A92", "#3B3B3B", "#E2C290"]
    for i in range(85):
        ang = i * 2.39996
        if i % 4 == 0:
            x, y = (i * 47) % 1160 + 20, (i * 13) % 52 + 12
        elif i % 4 == 1:
            x, y = (i * 53) % 1160 + 20, 845 + (i * 11) % 42
        elif i % 4 == 2:
            x, y = (i * 17) % 56 + 14, (i * 43) % 860 + 20
        else:
            x, y = 1130 + (i * 19) % 54, (i * 41) % 860 + 20
        col = palette[i % len(palette)]
        chips.append(f'<polygon points="{x},{y} {x+14},{y+5} {x+8},{y+16}" fill="{col}" transform="rotate({(i*37)%360} {x+7} {y+7})"/>')
    items.append((
        "modern-05", "Terrazzo Speckled Border", "#7C9A92", "Terrazzo Stone",
        "Smooth warm-stone terrazzo slab embedded with muted mineral chips.",
        "",
        f"""
        <path d="{rect_cutout(80, 68, 1040, 764, 24)}" fill="#EFECE6" fill-rule="evenodd"/>
        {''.join(chips)}
        {inner_stroke_rect(80, 68, 1040, 764, 24, "#D4CCC0", 3)}"""
    ))

    # 6. Frosted Acrylic Halo
    items.append((
        "modern-06", "Frosted Acrylic Halo", "#94A3B8", "Translucent Glass",
        "Backlit frosted acrylic edge giving a soft luminous halo around the reflection.",
        """
        <linearGradient id="m6" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stop-color="#FFFFFF" stop-opacity="0.88"/>
          <stop offset="50%" stop-color="#E8EEF4" stop-opacity="0.68"/>
          <stop offset="100%" stop-color="#FFFFFF" stop-opacity="0.85"/>
        </linearGradient>""",
        f"""
        <path d="{rect_cutout(74, 62, 1052, 776, 44)}" fill="url(#m6)" fill-rule="evenodd"/>
        {inner_stroke_rect(74, 62, 1052, 776, 44, "#FFFFFF", 4)}
        {inner_stroke_rect(22, 20, 1156, 860, 60, "#CBD5E1", 2, 'opacity="0.8"')}"""
    ))

    # 7. Fine Hairline Brass-on-Stone
    items.append((
        "modern-07", "Brass-on-Travertine", "#C5A46D", "Travertine",
        "Warm travertine stone surround inlaid with a razor-sharp brushed brass line.",
        """
        <linearGradient id="m7" x1="0" y1="0" x2="1" y2="0">
          <stop offset="0%" stop-color="#E5DDD0"/><stop offset="50%" stop-color="#D7CEC0"/><stop offset="100%" stop-color="#E8E1D5"/>
        </linearGradient>""",
        f"""
        <path d="{rect_cutout(86, 72, 1028, 756, 12)}" fill="url(#m7)" fill-rule="evenodd"/>
        {inner_stroke_rect(44, 38, 1112, 824, 16, "#C5A46D", 4)}
        {inner_stroke_rect(86, 72, 1028, 756, 12, "#B39359", 3)}"""
    ))

    # 8. Bauhaus Geometric Blocks
    items.append((
        "modern-08", "Bauhaus Geometric Blocks", "#D95D39", "Bauhaus",
        "Balanced primary Bauhaus blocks in terracotta, cobalt, and ochre on crisp ivory.",
        "",
        f"""
        <path d="{rect_cutout(86, 74, 1028, 752, 0)}" fill="#F6F3EC" fill-rule="evenodd"/>
        <rect x="0" y="0" width="280" height="74" fill="#D95D39"/>
        <rect x="920" y="0" width="280" height="74" fill="#2B59C3"/>
        <rect x="0" y="700" width="86" height="200" fill="#E8B931"/>
        <circle cx="1156" cy="852" r="34" fill="#242424"/>
        {inner_stroke_rect(86, 74, 1028, 752, 0, "#242424", 4)}"""
    ))

    # 9. Curved Corner Bracket Frame
    items.append((
        "modern-09", "Curved Corner Brackets", "#2D3748", "Viewfinder",
        "Open-edge minimal mirror with precision machined corner brackets.",
        "",
        f"""
        <path d="{rect_cutout(52, 46, 1096, 808, 30)}" fill="#FFFFFF" fill-opacity="0.32" fill-rule="evenodd"/>
        {four_corners(lambda x, y, i: '<path d="M24 170 V42 Q24 24 42 24 H170" stroke="#242424" stroke-width="14" stroke-linecap="round" fill="none"/><path d="M46 130 V54 Q46 46 54 46 H130" stroke="#C5A46D" stroke-width="4" stroke-linecap="round" fill="none"/>')}"""
    ))

    # 10. Soft Shadow Gallery Mat
    items.append((
        "modern-10", "Soft Shadow Gallery Mat", "#EAE4D9", "Gallery Mat",
        "Museum-grade warm archival passe-partout mat with a crisp 45-degree white core bevel.",
        "",
        f"""
        <path d="{rect_cutout(94, 80, 1012, 740, 6)}" fill="#EAE4D9" fill-rule="evenodd"/>
        {inner_stroke_rect(94, 80, 1012, 740, 6, "#FFFFFF", 7)}
        {inner_stroke_rect(10, 10, 1180, 880, 4, "#242424", 10)}"""
    ))

    return [{"cat": "modern", "catLabel": "Minimal Modern", "id": a, "name": b, "accent": c, "tag": d, "desc": e, "defs": f, "body": g} for a, b, c, d, e, f, g in items]


# ---------------------------------------------------------------------------
# Category 4: Floral Frames (10)
# ---------------------------------------------------------------------------

def make_floral_frames() -> list[dict]:
    items = []

    # 1. Cherry Blossom Branch
    sakura_corners = (
        '<path d="M0 150 Q90 120 175 42 Q210 12 275 0" stroke="#5C3A2E" stroke-width="7" stroke-linecap="round" fill="none"/>'
        '<path d="M90 120 Q130 140 165 110" stroke="#5C3A2E" stroke-width="4" stroke-linecap="round" fill="none"/>'
        + blossom(88, 118, 28, 5, "#F9C5D1", "#D96B84", 12)
        + blossom(156, 58, 34, 5, "#FDE2E8", "#E07A94", 35)
        + blossom(220, 32, 24, 5, "#F7B2C4", "#C95A75", 5)
        + blossom(42, 168, 22, 5, "#FDE2E8", "#E07A94", 48)
    )
    items.append((
        "floral-01", "Cherry Blossom Branch", "#E88FA6", "Sakura Spring",
        "Delicate pink sakura blossoms drifting across warm timber branches.",
        "",
        f"""
        <path d="{rect_cutout(68, 58, 1064, 784, 24)}" fill="#FDF6F7" fill-opacity="0.82" fill-rule="evenodd"/>
        {inner_stroke_rect(68, 58, 1064, 784, 24, "#D49B9E", 3)}
        {four_corners(lambda x, y, i: sakura_corners)}"""
    ))

    # 2. Botanical Fern & Ivy
    ferns = []
    for x in range(120, 1100, 120):
        ferns.append(f'<ellipse cx="{x}" cy="34" rx="22" ry="11" transform="rotate(-22 {x} 34)" fill="#4D7C55"/>')
        ferns.append(f'<ellipse cx="{x+36}" cy="38" rx="18" ry="9" transform="rotate(24 {x+36} 38)" fill="#6FA377"/>')
        ferns.append(f'<ellipse cx="{x}" cy="866" rx="22" ry="11" transform="rotate(22 {x} 866)" fill="#4D7C55"/>')
        ferns.append(f'<ellipse cx="{x+36}" cy="862" rx="18" ry="9" transform="rotate(-24 {x+36} 862)" fill="#6FA377"/>')
    for y in range(110, 810, 120):
        ferns.append(f'<ellipse cx="36" cy="{y}" rx="11" ry="22" transform="rotate(-20 36 {y})" fill="#4D7C55"/>')
        ferns.append(f'<ellipse cx="1164" cy="{y}" rx="11" ry="22" transform="rotate(20 1164 {y})" fill="#6FA377"/>')
    items.append((
        "floral-02", "Botanical Fern & Ivy", "#4D7C55", "Greenhouse",
        "Trailing emerald ivy and forest fern fronds encircling a sunlit conservatory frame.",
        "",
        f"""
        <path d="{rect_cutout(76, 64, 1048, 772, 22)}" fill="#EEF4EE" fill-opacity="0.85" fill-rule="evenodd"/>
        {inner_stroke_rect(76, 64, 1048, 772, 22, "#3C6343", 4)}
        <path d="M36 34 H1164 V866 H36 Z" stroke="#2F5235" stroke-width="3" fill="none"/>
        {''.join(ferns)}"""
    ))

    # 3. Sunflower Meadow Corners
    sf_corner = (
        '<ellipse cx="110" cy="48" rx="24" ry="12" fill="#5D8742" transform="rotate(20 110 48)"/>'
        '<ellipse cx="48" cy="112" rx="12" ry="24" fill="#5D8742" transform="rotate(-20 48 112)"/>'
        + blossom(58, 58, 46, 12, "#F4B41A", "#5A3316", 15)
        + blossom(126, 36, 26, 10, "#FFD147", "#6B3D1B", 0)
        + blossom(36, 128, 26, 10, "#FFD147", "#6B3D1B", 20)
    )
    items.append((
        "floral-03", "Sunflower Meadow", "#E5A01D", "Summer Bloom",
        "Radiant golden sunflowers with lush meadow leaves in all four corners.",
        "",
        f"""
        <path d="{rect_cutout(76, 64, 1048, 772, 26)}" fill="#FFF9EA" fill-opacity="0.85" fill-rule="evenodd"/>
        {inner_stroke_rect(76, 64, 1048, 772, 26, "#D89A2B", 4)}
        {four_corners(lambda x, y, i: sf_corner)}"""
    ))

    # 4. Pressed Lavender Garland
    lav = []
    for x in range(130, 1080, 95):
        lav.append(f'<line x1="{x-24}" y1="36" x2="{x+24}" y2="36" stroke="#6B8560" stroke-width="2.5"/>')
        for dx in (-12, 0, 12):
            lav.append(f'<ellipse cx="{x+dx}" cy="30" rx="6" ry="9" fill="#9B7EC8"/>')
            lav.append(f'<ellipse cx="{x+dx}" cy="870" rx="6" ry="9" fill="#9B7EC8"/>')
    for y in range(120, 790, 95):
        for dy in (-10, 0, 10):
            lav.append(f'<ellipse cx="38" cy="{y+dy}" rx="9" ry="6" fill="#8A6BB8"/>')
            lav.append(f'<ellipse cx="1162" cy="{y+dy}" rx="9" ry="6" fill="#8A6BB8"/>')
    items.append((
        "floral-04", "Pressed Lavender Garland", "#8A6BB8", "Provence",
        "Fragrant Provence lavender sprigs pressed onto linen-textured parchment.",
        "",
        f"""
        <path d="{rect_cutout(80, 68, 1040, 764, 18)}" fill="#F6F2FA" fill-opacity="0.9" fill-rule="evenodd"/>
        {inner_stroke_rect(80, 68, 1040, 764, 18, "#8A6BB8", 3)}
        {''.join(lav)}"""
    ))

    # 5. Tropical Monstera & Hibiscus
    hib_corner = (
        '<path d="M12 18 C85 10 135 55 110 120 C75 112 35 125 18 90 Z" fill="#2E6F4E"/>'
        '<path d="M12 18 C45 55 75 75 95 95" stroke="#1E4D35" stroke-width="3"/>'
        + blossom(52, 54, 34, 5, "#FF5E78", "#FFD166", 18)
        + blossom(116, 40, 22, 5, "#FF8FA3", "#FFE066", 40)
    )
    items.append((
        "floral-05", "Tropical Monstera & Hibiscus", "#2E6F4E", "Botanical Tropics",
        "Vibrant coral hibiscus flowers nestled among deep emerald monstera leaves.",
        "",
        f"""
        <path d="{rect_cutout(76, 64, 1048, 772, 24)}" fill="#F2F8F4" fill-opacity="0.82" fill-rule="evenodd"/>
        {inner_stroke_rect(76, 64, 1048, 772, 24, "#2E6F4E", 5)}
        {four_corners(lambda x, y, i: hib_corner)}"""
    ))

    # 6. Wild Rose Vine Arch
    rose_pts = [(160, 220), (260, 125), (420, 75), (600, 56), (780, 75), (940, 125), (1040, 220)]
    roses = [blossom(rx, ry, 24, 6, "#D85C72" if i % 2 == 0 else "#F2A7B5", "#FCE38A", i * 20) for i, (rx, ry) in enumerate(rose_pts)]
    items.append((
        "floral-06", "Wild Rose Vine Arch", "#D85C72", "English Garden",
        "Romantic arched rose trellis woven with climbing garden roses and buds.",
        "",
        f"""
        <path d="{arch_cutout(88, 72, 1024, 760, 220)}" fill="#FBF4F5" fill-opacity="0.88" fill-rule="evenodd"/>
        <path d="M88 292 A512 220 0 0 1 1112 292 V832 H88 Z" stroke="#537A5A" stroke-width="5" fill="none"/>
        <path d="M120 260 Q600 -20 1080 260" stroke="#456B4C" stroke-width="4" fill="none"/>
        {''.join(roses)}"""
    ))

    # 7. Lotus & Lilypad Pond
    lotus_c = (
        '<circle cx="72" cy="72" r="46" fill="#5A9367"/>'
        '<path d="M72 72 L114 54 L106 86 Z" fill="#E6F2EE"/>'
        + blossom(68, 68, 28, 8, "#F8BBD0", "#FBC02D", 10)
    )
    items.append((
        "floral-07", "Lotus & Lilypad Pond", "#5A9367", "Serene Water",
        "Tranquil pond-inspired oval frame accented with floating lilypads and pink lotus blooms.",
        "",
        f"""
        <path d="{oval_cutout(600, 450, 480, 365)}" fill="#E7F3F0" fill-opacity="0.85" fill-rule="evenodd"/>
        <ellipse cx="600" cy="450" rx="480" ry="365" stroke="#4D8576" stroke-width="5" fill="none"/>
        {four_corners(lambda x, y, i: lotus_c)}"""
    ))

    # 8. Eucalyptus & Olive Wreath
    euc = []
    for i in range(32):
        a = i * (360 / 32)
        rad = math.radians(a)
        cx = 600 + 508 * math.cos(rad)
        cy = 450 + 382 * math.sin(rad)
        euc.append(f'<ellipse cx="{cx:.1f}" cy="{cy:.1f}" rx="20" ry="12" transform="rotate({a + 35:.1f} {cx:.1f} {cy:.1f})" fill="{"#6C8E74" if i % 2 == 0 else "#89A88E"}"/>')
    items.append((
        "floral-08", "Eucalyptus & Olive Wreath", "#6C8E74", "Organic Wreath",
        "Minimalist oval wreath of silver-dollar eucalyptus and olive leaves.",
        "",
        f"""
        <path d="{oval_cutout(600, 450, 470, 355)}" fill="#F6F5F0" fill-opacity="0.86" fill-rule="evenodd"/>
        <ellipse cx="600" cy="450" rx="505" ry="380" stroke="#536E59" stroke-width="3" fill="none"/>
        {''.join(euc)}"""
    ))

    # 9. Daisy Chain Meadow
    daisies = []
    for x in range(80, 1150, 88):
        daisies.append(blossom(x, 38, 22, 8, "#FFFFFF", "#F6C945", x % 45))
        daisies.append(blossom(x, 862, 22, 8, "#FFFFFF", "#F6C945", (x + 20) % 45))
    for y in range(110, 810, 95):
        daisies.append(blossom(42, y, 22, 8, "#FFFFFF", "#F6C945", y % 45))
        daisies.append(blossom(1158, y, 22, 8, "#FFFFFF", "#F6C945", (y + 15) % 45))
    items.append((
        "floral-09", "Daisy Chain Meadow", "#7FA865", "Fresh Meadow",
        "Cheerful white field daisies woven around a fresh spring-green pasture border.",
        "",
        f"""
        <path d="{rect_cutout(82, 70, 1036, 760, 28)}" fill="#CFE3BE" fill-opacity="0.9" fill-rule="evenodd"/>
        {inner_stroke_rect(82, 70, 1036, 760, 28, "#6E9853", 4)}
        {''.join(daisies)}"""
    ))

    # 10. Autumn Maple Leaf Border
    leaf = '<path d="M54 24 L68 42 L92 36 L76 58 L98 72 L70 76 L62 102 L54 76 L26 72 L46 56 L30 36 L52 44 Z" fill="#C85A2B" stroke="#7A2E10" stroke-width="2"/>'
    items.append((
        "floral-10", "Autumn Maple Border", "#C85A2B", "Harvest Foliage",
        "Crisp burnt-sienna and amber maple leaves framing a cozy autumn palette.",
        "",
        f"""
        <path d="{rect_cutout(80, 68, 1040, 764, 18)}" fill="#F6EBDC" fill-opacity="0.88" fill-rule="evenodd"/>
        {inner_stroke_rect(80, 68, 1040, 764, 18, "#A6471E", 4)}
        {four_corners(lambda x, y, i: leaf)}"""
    ))

    return [{"cat": "floral", "catLabel": "Floral", "id": a, "name": b, "accent": c, "tag": d, "desc": e, "defs": f, "body": g} for a, b, c, d, e, f, g in items]


# ---------------------------------------------------------------------------
# Category 5: Vintage Frames (10)
# ---------------------------------------------------------------------------

def make_vintage_frames() -> list[dict]:
    items = []

    # 1. Victorian Cameo Oval
    items.append((
        "vintage-01", "Victorian Cameo Oval", "#7A5B47", "1890s Cameo",
        "Deep antique bronze oval mirror ringed with classical Victorian beading.",
        """
        <radialGradient id="v1" cx="50%" cy="50%" r="65%">
          <stop offset="65%" stop-color="#5E4638"/><stop offset="100%" stop-color="#2E2018"/>
        </radialGradient>""",
        f"""
        <path d="{oval_cutout(600, 450, 475, 360)}" fill="url(#v1)" fill-rule="evenodd"/>
        <ellipse cx="600" cy="450" rx="475" ry="360" stroke="#D4B483" stroke-width="6" fill="none"/>
        <ellipse cx="600" cy="450" rx="498" ry="380" stroke="#D4B483" stroke-width="4" stroke-dasharray="6 14" fill="none"/>
        <ellipse cx="600" cy="450" rx="524" ry="402" stroke="#9D7D56" stroke-width="3" fill="none"/>"""
    ))

    # 2. Retro 70s Groovy Wave
    items.append((
        "vintage-02", "Retro 70s Groovy Wave", "#D97236", "1970s Retro",
        "Warm avocado, burnt orange, and mustard stripes flowing around rounded retro corners.",
        "",
        f"""
        <path d="{rect_cutout(88, 76, 1024, 748, 86)}" fill="#E5A93B" fill-rule="evenodd"/>
        {inner_stroke_rect(22, 20, 1156, 860, 110, "#5F7840", 16)}
        {inner_stroke_rect(48, 42, 1104, 816, 98, "#D96B27", 16)}
        {inner_stroke_rect(74, 64, 1052, 772, 88, "#F7E7C4", 10)}"""
    ))

    # 3. Instant Polaroid Film Frame
    items.append((
        "vintage-03", "Instant Polaroid Frame", "#E5E0D5", "Analog Instant",
        "Iconic warm-white instant film print border with a generous bottom caption margin.",
        "",
        f"""
        <path d="{rect_cutout(86, 52, 1028, 704, 6)}" fill="#FAF8F3" fill-rule="evenodd"/>
        {inner_stroke_rect(86, 52, 1028, 704, 6, "#DCD6CA", 3)}
        <rect x="460" y="806" width="280" height="4" rx="2" fill="#C8C0B4"/>
        <text x="600" y="852" text-anchor="middle" font-family="Georgia, serif" font-style="italic" font-size="24" fill="#6F685F">Mirror Studio · Analog</text>"""
    ))

    # 4. Sepia Postage Stamp
    stamp_holes = []
    for x in range(30, 1180, 42):
        stamp_holes.append(f'<circle cx="{x}" cy="18" r="10" fill="#242424" opacity="0.22"/>')
        stamp_holes.append(f'<circle cx="{x}" cy="882" r="10" fill="#242424" opacity="0.22"/>')
    for y in range(42, 865, 42):
        stamp_holes.append(f'<circle cx="18" cy="{y}" r="10" fill="#242424" opacity="0.22"/>')
        stamp_holes.append(f'<circle cx="1182" cy="{y}" r="10" fill="#242424" opacity="0.22"/>')
    items.append((
        "vintage-04", "Sepia Postage Stamp", "#9E7E5D", "Philatelic",
        "Perforated archival postage-stamp border with vintage ink postmark rings.",
        "",
        f"""
        <path d="{rect_cutout(84, 72, 1032, 756, 4)}" fill="#F1E5CE" fill-rule="evenodd"/>
        {''.join(stamp_holes)}
        {inner_stroke_rect(64, 54, 1072, 792, 4, "#8C6D4D", 2.5, 'stroke-dasharray="10 6"')}
        {inner_stroke_rect(84, 72, 1032, 756, 4, "#6E5236", 3)}
        <circle cx="1065" cy="95" r="42" stroke="#7A5D41" stroke-width="2" opacity="0.55" fill="none"/>
        <circle cx="1065" cy="95" r="30" stroke="#7A5D41" stroke-width="1.5" opacity="0.55" fill="none"/>"""
    ))

    # 5. Art Nouveau Whip-Lash Arch
    items.append((
        "vintage-05", "Art Nouveau Whip-Lash", "#6C8B74", "1900s Nouveau",
        "Flowing organic Art Nouveau sage-green curves crowned with twin botanical finials.",
        "",
        f"""
        <path d="{arch_cutout(92, 76, 1016, 756, 220)}" fill="#5E7A66" fill-rule="evenodd"/>
        <path d="M92 296 A508 220 0 0 1 1108 296 V832 H92 Z" stroke="#D9C382" stroke-width="5" fill="none"/>
        <path d="M52 864 C40 480 42 220 200 100 C360 -20 840 -20 1000 100 C1158 220 1160 480 1148 864" stroke="#D9C382" stroke-width="4" fill="none"/>
        <circle cx="600" cy="40" r="18" fill="#D9C382"/>"""
    ))

    # 6. Brass Porthole Rivets
    rivets = []
    for i in range(24):
        a = math.radians(i * 15)
        rx = 600 + 506 * math.cos(a)
        ry = 450 + 388 * math.sin(a)
        rivets.append(f'<circle cx="{rx:.1f}" cy="{ry:.1f}" r="9" fill="#E3C070" stroke="#5E4518" stroke-width="2"/>')
    items.append((
        "vintage-06", "Brass Porthole Rivets", "#9F7B38", "Nautical Brass",
        "Heavy riveted ship-cabin brass porthole bezel with weathered patina.",
        """
        <linearGradient id="v6" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stop-color="#B99144"/><stop offset="50%" stop-color="#785923"/><stop offset="100%" stop-color="#A68038"/>
        </linearGradient>""",
        f"""
        <path d="{oval_cutout(600, 450, 465, 355)}" fill="url(#v6)" fill-rule="evenodd"/>
        <ellipse cx="600" cy="450" rx="465" ry="355" stroke="#453312" stroke-width="7" fill="none"/>
        <ellipse cx="600" cy="450" rx="535" ry="412" stroke="#453312" stroke-width="4" fill="none"/>
        {''.join(rivets)}"""
    ))

    # 7. Antique Lace Doily Edge
    lace = []
    for x in range(95, 1110, 32):
        lace.append(f'<circle cx="{x}" cy="70" r="14" fill="none" stroke="#FFFFFF" stroke-width="3"/>')
        lace.append(f'<circle cx="{x}" cy="830" r="14" fill="none" stroke="#FFFFFF" stroke-width="3"/>')
    for y in range(95, 810, 32):
        lace.append(f'<circle cx="84" cy="{y}" r="14" fill="none" stroke="#FFFFFF" stroke-width="3"/>')
        lace.append(f'<circle cx="1116" cy="{y}" r="14" fill="none" stroke="#FFFFFF" stroke-width="3"/>')
    items.append((
        "vintage-07", "Antique Lace Doily", "#D6C8B8", "Heirloom Lace",
        "Delicate ivory tatting lace loops over a soft dusty-taupe heirloom mat.",
        "",
        f"""
        <path d="{rect_cutout(86, 72, 1028, 756, 18)}" fill="#DFD5C8" fill-opacity="0.92" fill-rule="evenodd"/>
        {''.join(lace)}
        {inner_stroke_rect(40, 34, 1120, 832, 20, "#FFFFFF", 3, 'stroke-dasharray="4 8"')}"""
    ))

    # 8. Classic Cinema Film Reel
    sprockets = []
    for x in range(44, 1165, 58):
        sprockets.append(f'<rect x="{x}" y="18" width="28" height="32" rx="5" fill="#F8F6F2" opacity="0.88"/>')
        sprockets.append(f'<rect x="{x}" y="850" width="28" height="32" rx="5" fill="#F8F6F2" opacity="0.88"/>')
    items.append((
        "vintage-08", "Classic Cinema Film Reel", "#2B2B2B", "35mm Celluloid",
        "Authentic 35mm celluloid film frame with top and bottom sprocket perforations.",
        "",
        f"""
        <path d="{rect_cutout(68, 72, 1064, 756, 10)}" fill="#1E1E1E" fill-rule="evenodd"/>
        {''.join(sprockets)}
        {inner_stroke_rect(68, 72, 1064, 756, 10, "#555555", 2)}"""
    ))

    # 9. Distressed Shabby Chic Pane
    items.append((
        "vintage-09", "Shabby Chic Chalk Pane", "#C9C0B3", "French Farmhouse",
        "Chalk-painted cream cottage mirror with gentle distressed corner wear.",
        "",
        f"""
        <path d="{rect_cutout(84, 72, 1032, 756, 6)}" fill="#EFECE4" fill-rule="evenodd"/>
        {inner_stroke_rect(34, 28, 1132, 844, 4, "#B5AA99", 4)}
        {inner_stroke_rect(64, 54, 1072, 792, 4, "#9A8F7E", 2)}
        {inner_stroke_rect(84, 72, 1032, 756, 6, "#837868", 4)}
        {four_corners(lambda x, y, i: '<path d="M10 10 L58 10 L10 58 Z" fill="#A18E77" opacity="0.35"/>')}"""
    ))

    # 10. Retro CRT Console Bezel
    items.append((
        "vintage-10", "Retro CRT Console", "#7D5236", "Mid-Century TV",
        "Walnut-clad 1960s television cabinet bezel with brushed chrome inner trim and dials.",
        "",
        f"""
        <path d="{rect_cutout(74, 68, 974, 764, 64)}" fill="#7B4F33" fill-rule="evenodd"/>
        {inner_stroke_rect(74, 68, 974, 764, 64, "#D6D8DC", 8)}
        <rect x="1074" y="88" width="96" height="724" rx="16" fill="#2A2623" stroke="#C5A46D" stroke-width="3"/>
        <circle cx="1122" cy="190" r="28" fill="#B8BDC4" stroke="#4D4D4D" stroke-width="4"/>
        <circle cx="1122" cy="285" r="28" fill="#B8BDC4" stroke="#4D4D4D" stroke-width="4"/>
        <line x1="1092" y1="400" x2="1152" y2="400" stroke="#8C7E6A" stroke-width="5"/>
        <line x1="1092" y1="422" x2="1152" y2="422" stroke="#8C7E6A" stroke-width="5"/>
        <line x1="1092" y1="444" x2="1152" y2="444" stroke="#8C7E6A" stroke-width="5"/>"""
    ))

    return [{"cat": "vintage", "catLabel": "Vintage", "id": a, "name": b, "accent": c, "tag": d, "desc": e, "defs": f, "body": g} for a, b, c, d, e, f, g in items]


# ---------------------------------------------------------------------------
# Category 6: Royal Ornamental Frames (10)
# ---------------------------------------------------------------------------

def make_royal_frames() -> list[dict]:
    items = []
    royal_gold = """
        <linearGradient id="rGold" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stop-color="#F8E7A8"/><stop offset="45%" stop-color="#C29438"/><stop offset="100%" stop-color="#8B6318"/>
        </linearGradient>"""

    # 1. Crowned Crest Baroque
    items.append((
        "royal-01", "Crowned Crest Baroque", "#C59B38", "Sovereign Crest",
        "Regal velvet-burgundy and 24k gold baroque frame topped with a jeweled crown.",
        royal_gold,
        f"""
        <path d="{oval_cutout(600, 465, 470, 355)}" fill="#4A1520" fill-rule="evenodd"/>
        <ellipse cx="600" cy="465" rx="470" ry="355" stroke="url(#rGold)" stroke-width="18" fill="none"/>
        <ellipse cx="600" cy="465" rx="500" ry="380" stroke="#F8E7A8" stroke-width="3" fill="none"/>
        <g transform="translate(600,66)">
          <path d="M-76 32 L-92 -22 L-40 4 L0 -38 L40 4 L92 -22 L76 32 Z" fill="url(#rGold)" stroke="#4A1520" stroke-width="3"/>
          <circle cx="0" cy="-12" r="8" fill="#B91C1C"/><circle cx="-46" cy="8" r="6" fill="#1D4ED8"/><circle cx="46" cy="8" r="6" fill="#1D4ED8"/>
        </g>"""
    ))

    # 2. Fleur-de-Lis Lattice
    fleur = '<path d="M50 18 C58 32 58 48 50 62 C42 48 42 32 50 18 Z M26 42 C38 36 46 46 48 58 C34 56 26 50 26 42 Z M74 42 C62 36 54 46 52 58 C66 56 74 50 74 42 Z M36 62 H64" stroke="#F5DF9A" stroke-width="3" fill="#E3BE62"/>'
    items.append((
        "royal-02", "Fleur-de-Lis Lattice", "#23395B", "French Royal",
        "Deep royal-navy enamel border decorated with golden fleur-de-lis emblems.",
        royal_gold,
        f"""
        <path d="{rect_cutout(88, 74, 1024, 752, 16)}" fill="#1D2E4C" fill-rule="evenodd"/>
        {inner_stroke_rect(88, 74, 1024, 752, 16, "url(#rGold)", 8)}
        {inner_stroke_rect(20, 18, 1160, 864, 22, "url(#rGold)", 4)}
        {four_corners(lambda x, y, i: fleur)}"""
    ))

    # 3. Mughal Jharokha Arch
    cusps = []
    # Scalloped royal Mughal arch inner edge
    cx0, cy0 = 96, 300
    items.append((
        "royal-03", "Mughal Jharokha Arch", "#B88930", "Palace Arch",
        "Sandstone-and-gold Mughal palace jharokha arch with scalloped cusps and lotus finials.",
        royal_gold,
        f"""
        <path d="{arch_cutout(94, 78, 1012, 752, 230)}" fill="#5E2328" fill-rule="evenodd"/>
        <path d="M94 308 A506 230 0 0 1 1106 308 V830 H94 Z" stroke="url(#rGold)" stroke-width="14" fill="none"/>
        <path d="M134 295 Q230 160 360 120 Q480 65 600 88 Q720 65 840 120 Q970 160 1066 295" stroke="#F8E7A8" stroke-width="4" fill="none"/>
        <circle cx="600" cy="46" r="14" fill="url(#rGold)"/>
        {inner_stroke_rect(20, 18, 1160, 864, 8, "url(#rGold)", 5)}"""
    ))

    # 4. Venetian Masquerade Scroll
    items.append((
        "royal-04", "Venetian Masquerade Scroll", "#7C3AED", "Venetian Velvet",
        "Royal plum velvet accented with theatrical gold scrollwork and diamond studs.",
        royal_gold,
        f"""
        <path d="{rect_cutout(90, 76, 1020, 748, 36)}" fill="#4C1D57" fill-rule="evenodd"/>
        {inner_stroke_rect(90, 76, 1020, 748, 36, "url(#rGold)", 10)}
        {four_corners(lambda x, y, i: '<path d="M18 140 C18 40 40 18 140 18 C95 45 75 75 70 110 C105 75 130 60 170 60" stroke="#F8E7A8" stroke-width="5" fill="none"/><polygon points="36,36 48,24 60,36 48,48" fill="#FFF3C4"/>')}"""
    ))

    # 5. Imperial Emerald Signet
    items.append((
        "royal-05", "Imperial Emerald Signet", "#1B5E43", "Crown Jewels",
        "Rich emerald-green lacquer inlay framed by bezel-set gold bands.",
        royal_gold,
        f"""
        <path d="{octagon_cutout(88, 74, 1024, 752, 64)}" fill="#164E38" fill-rule="evenodd"/>
        <path d="M152 74 H1048 L1112 138 V762 L1048 826 H152 L88 762 V138 Z" stroke="url(#rGold)" stroke-width="12" fill="none"/>
        <path d="M132 34 H1068 L1164 130 V770 L1068 866 H132 L36 770 V130 Z" stroke="#F8E7A8" stroke-width="3" fill="none"/>
        <polygon points="600,20 622,38 600,56 578,38" fill="#22C55E" stroke="#FFF3C4" stroke-width="3"/>
        <polygon points="600,844 622,862 600,880 578,862" fill="#22C55E" stroke="#FFF3C4" stroke-width="3"/>"""
    ))

    # 6. Gothic Rose Tracery
    items.append((
        "royal-06", "Gothic Rose Tracery", "#4A433D", "Cathedral Stone",
        "Pointed gothic stone tracery with trefoil corner arches and gilded trim.",
        royal_gold,
        f"""
        <path d="{arch_cutout(92, 74, 1016, 756, 250)}" fill="#3A3531" fill-rule="evenodd"/>
        <path d="M92 324 A508 250 0 0 1 1108 324 V830 H92 Z" stroke="url(#rGold)" stroke-width="8" fill="none"/>
        {four_corners(lambda x, y, i: '<circle cx="52" cy="52" r="28" stroke="#D9BA73" stroke-width="4" fill="none"/><circle cx="52" cy="52" r="12" stroke="#D9BA73" stroke-width="3" fill="none"/>')}"""
    ))

    # 7. Regency Laurel Crest
    laurel = []
    for i in range(10):
        lx = 160 + i * 38
        laurel.append(f'<ellipse cx="{lx}" cy="40" rx="14" ry="7" transform="rotate(-25 {lx} 40)" fill="#E3C16E"/>')
        laurel.append(f'<ellipse cx="{1200 - lx}" cy="40" rx="14" ry="7" transform="rotate(25 {1200 - lx} 40)" fill="#E3C16E"/>')
    items.append((
        "royal-07", "Regency Laurel Crest", "#9D7B36", "Regency Gold",
        "Classical Regency cream-and-gold mirror topped by symmetrical victory laurels.",
        royal_gold,
        f"""
        <path d="{rect_cutout(86, 76, 1028, 748, 12)}" fill="#F6F0E4" fill-rule="evenodd"/>
        {inner_stroke_rect(86, 76, 1028, 748, 12, "url(#rGold)", 10)}
        {''.join(laurel)}
        <circle cx="600" cy="40" r="18" fill="url(#rGold)" stroke="#6B4D14" stroke-width="3"/>"""
    ))

    # 8. Byzantine Mosaic Border
    tiles = []
    cols = ["#C59B38", "#9E2A2B", "#1D4E89", "#E0B95B"]
    for i, x in enumerate(range(16, 1184, 38)):
        tiles.append(f'<rect x="{x}" y="14" width="30" height="30" rx="3" fill="{cols[i % 4]}" stroke="#3A280A" stroke-width="2"/>')
        tiles.append(f'<rect x="{x}" y="856" width="30" height="30" rx="3" fill="{cols[(i+2) % 4]}" stroke="#3A280A" stroke-width="2"/>')
    for j, y in enumerate(range(54, 850, 38)):
        tiles.append(f'<rect x="16" y="{y}" width="30" height="30" rx="3" fill="{cols[j % 4]}" stroke="#3A280A" stroke-width="2"/>')
        tiles.append(f'<rect x="1154" y="{y}" width="30" height="30" rx="3" fill="{cols[(j+1) % 4]}" stroke="#3A280A" stroke-width="2"/>')
    items.append((
        "royal-08", "Byzantine Mosaic Border", "#C59B38", "Imperial Tesserae",
        "Jewel-toned Byzantine mosaic tesserae framed in antique burnished gold.",
        royal_gold,
        f"""
        <path d="{rect_cutout(84, 72, 1032, 756, 8)}" fill="#3D2B10" fill-rule="evenodd"/>
        {''.join(tiles)}
        {inner_stroke_rect(84, 72, 1032, 756, 8, "url(#rGold)", 8)}"""
    ))

    # 9. Tudor Rose Crest
    items.append((
        "royal-09", "Tudor Rose Crest", "#8C2D38", "Tudor Velvet",
        "Crimson-and-ivory Tudor rose corner medallions anchored on carved dark oak.",
        royal_gold,
        f"""
        <path d="{rect_cutout(86, 74, 1028, 752, 10)}" fill="#38221A" fill-rule="evenodd"/>
        {inner_stroke_rect(86, 74, 1028, 752, 10, "url(#rGold)", 8)}
        {four_corners(lambda x, y, i: blossom(54, 54, 34, 5, "#B91C1C", "#FDE68A") + blossom(54, 54, 18, 5, "#FFFFFF", "#F59E0B", 36))}"""
    ))

    # 10. Peacock Plume Filigree
    plume = (
        '<ellipse cx="52" cy="52" rx="34" ry="22" transform="rotate(-45 52 52)" fill="#0F766E" stroke="#F8E7A8" stroke-width="2.5"/>'
        '<ellipse cx="52" cy="52" rx="18" ry="11" transform="rotate(-45 52 52)" fill="#1D4ED8"/>'
        '<circle cx="52" cy="52" r="6" fill="#FDE047"/>'
    )
    items.append((
        "royal-10", "Peacock Plume Filigree", "#0F766E", "Maharaja Plume",
        "Teal-and-sapphire peacock feather motifs nested inside a regal gold filigree border.",
        royal_gold,
        f"""
        <path d="{rect_cutout(86, 72, 1028, 756, 26)}" fill="#0D4F4B" fill-rule="evenodd"/>
        {inner_stroke_rect(86, 72, 1028, 756, 26, "url(#rGold)", 8)}
        {four_corners(lambda x, y, i: plume)}"""
    ))

    return [{"cat": "royal", "catLabel": "Royal Ornamental", "id": a, "name": b, "accent": c, "tag": d, "desc": e, "defs": f, "body": g} for a, b, c, d, e, f, g in items]


# ---------------------------------------------------------------------------
# Category 7: Neon Frames (10)
# ---------------------------------------------------------------------------

def make_neon_frames() -> list[dict]:
    items = []
    glow_filter = """
        <filter id="neonGlow" x="-20%" y="-20%" width="140%" height="140%">
          <feGaussianBlur stdDeviation="5" result="blur"/>
          <feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>
        </filter>"""

    # 1. Synthwave Laser Grid
    items.append((
        "neon-01", "Synthwave Laser Grid", "#FF2E93", "Synthwave",
        "Electric magenta and cyan neon laser rails over an 80s dark twilight matte.",
        glow_filter,
        f"""
        <path d="{rect_cutout(80, 68, 1040, 764, 18)}" fill="#13091F" fill-opacity="0.88" fill-rule="evenodd"/>
        {inner_stroke_rect(32, 26, 1136, 848, 26, "#00F5D4", 5, 'filter="url(#neonGlow)"')}
        {inner_stroke_rect(72, 62, 1056, 776, 18, "#FF2E93", 6, 'filter="url(#neonGlow)"')}
        {inner_stroke_rect(72, 62, 1056, 776, 18, "#FFFFFF", 2)}"""
    ))

    # 2. Cyberpunk HUD Brackets
    items.append((
        "neon-02", "Cyberpunk HUD Brackets", "#00F0FF", "Cyber HUD",
        "Futuristic augmented-reality optic scanner brackets in glowing electric cyan.",
        glow_filter,
        f"""
        <path d="{octagon_cutout(68, 58, 1064, 784, 54)}" fill="#07131A" fill-opacity="0.72" fill-rule="evenodd"/>
        {four_corners(lambda x, y, i: '<path d="M26 190 V58 L58 26 H190" stroke="#00F0FF" stroke-width="8" fill="none" filter="url(#neonGlow)"/><path d="M46 150 V70 L70 46 H150" stroke="#FFE600" stroke-width="3" fill="none"/>')}
        <text x="600" y="38" text-anchor="middle" font-family="monospace" font-size="18" fill="#00F0FF" letter-spacing="6">REC // STUDIO_OPTIC_02</text>"""
    ))

    # 3. Double Neon Pink-Cyan Tube
    items.append((
        "neon-03", "Pink-Cyan Neon Tube", "#FF49DB", "Studio Sign",
        "Bent glass neon sign tubes glowing in hot pink and ice cyan.",
        glow_filter + """
        <linearGradient id="n3" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stop-color="#FF3CAC"/><stop offset="50%" stop-color="#784BA0"/><stop offset="100%" stop-color="#2B86C5"/>
        </linearGradient>""",
        f"""
        <path d="{rect_cutout(74, 62, 1052, 776, 46)}" fill="#160E24" fill-opacity="0.78" fill-rule="evenodd"/>
        {inner_stroke_rect(54, 44, 1092, 812, 54, "url(#n3)", 12, 'filter="url(#neonGlow)"')}
        {inner_stroke_rect(54, 44, 1092, 812, 54, "#FFFFFF", 3)}"""
    ))

    # 4. Electric Lightning Border
    bolts = (
        '<polygon points="40,18 68,18 52,52 78,52 34,108 46,66 24,66" fill="#FFE600" filter="url(#neonGlow)"/>'
    )
    items.append((
        "neon-04", "Electric Volt Lightning", "#FACC15", "High Voltage",
        "Crackling high-voltage lemon-yellow neon rails charged with corner lightning bolts.",
        glow_filter,
        f"""
        <path d="{rect_cutout(76, 64, 1048, 772, 14)}" fill="#0E1018" fill-opacity="0.82" fill-rule="evenodd"/>
        {inner_stroke_rect(76, 64, 1048, 772, 14, "#FACC15", 6, 'filter="url(#neonGlow)"')}
        {inner_stroke_rect(76, 64, 1048, 772, 14, "#FFFFFF", 2)}
        {four_corners(lambda x, y, i: bolts)}"""
    ))

    # 5. Vaporwave Sunset Rim
    items.append((
        "neon-05", "Vaporwave Sunset Rim", "#FF71CE", "Vaporwave",
        "Dreamy pastel-neon sunset gradient arch with retro horizon scanlines.",
        glow_filter + """
        <linearGradient id="n5" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="#FF71CE"/><stop offset="50%" stop-color="#B967FF"/><stop offset="100%" stop-color="#01CDFE"/>
        </linearGradient>""",
        f"""
        <path d="{arch_cutout(86, 68, 1028, 764, 240)}" fill="#1B0E2E" fill-opacity="0.82" fill-rule="evenodd"/>
        <path d="M86 308 A514 240 0 0 1 1114 308 V832 H86 Z" stroke="url(#n5)" stroke-width="10" fill="none" filter="url(#neonGlow)"/>
        <path d="M86 308 A514 240 0 0 1 1114 308 V832 H86 Z" stroke="#FFFFFF" stroke-width="2.5" fill="none"/>"""
    ))

    # 6. Retro Arcade Pixel Glow
    px = []
    for x in range(36, 1170, 44):
        px.append(f'<rect x="{x}" y="20" width="22" height="22" fill="#39FF14" filter="url(#neonGlow)"/>')
        px.append(f'<rect x="{x}" y="858" width="22" height="22" fill="#39FF14" filter="url(#neonGlow)"/>')
    items.append((
        "neon-06", "Arcade Pixel Glow", "#39FF14", "8-Bit Neon",
        "Phosphor-green 8-bit arcade pixel blocks framing an electric retro stage.",
        glow_filter,
        f"""
        <path d="{rect_cutout(80, 68, 1040, 764, 0)}" fill="#07120A" fill-opacity="0.85" fill-rule="evenodd"/>
        {inner_stroke_rect(80, 68, 1040, 764, 0, "#39FF14", 6, 'filter="url(#neonGlow)"')}
        {''.join(px)}"""
    ))

    # 7. Matrix Circuit Trace
    traces = (
        '<path d="M20 120 H56 L78 98 V20 M20 160 H74 L110 124 V70 H160" stroke="#00FF9C" stroke-width="4" fill="none" filter="url(#neonGlow)"/>'
        '<circle cx="160" cy="70" r="7" fill="#00FF9C"/><circle cx="78" cy="20" r="7" fill="#00FF9C"/>'
    )
    items.append((
        "neon-07", "Circuit Trace Neon", "#00FF9C", "Tech Matrix",
        "Illuminated emerald PCB circuit traces and solder nodes in glowing precision.",
        glow_filter,
        f"""
        <path d="{rect_cutout(78, 66, 1044, 768, 12)}" fill="#041512" fill-opacity="0.86" fill-rule="evenodd"/>
        {inner_stroke_rect(78, 66, 1044, 768, 12, "#00FF9C", 4, 'filter="url(#neonGlow)"')}
        {four_corners(lambda x, y, i: traces)}"""
    ))

    # 8. Glowing Heart-Pulse Neon
    items.append((
        "neon-08", "Heart-Pulse Neon", "#FF2A6D", "Club Glow",
        "Vibrant crimson-pink neon halo with glowing equalizer pulse lines.",
        glow_filter,
        f"""
        <path d="{rect_cutout(78, 66, 1044, 768, 42)}" fill="#190812" fill-opacity="0.82" fill-rule="evenodd"/>
        {inner_stroke_rect(78, 66, 1044, 768, 42, "#FF2A6D", 8, 'filter="url(#neonGlow)"')}
        {inner_stroke_rect(78, 66, 1044, 768, 42, "#FFC2D4", 2)}
        <path d="M480 36 H545 L560 14 L578 54 L596 20 L612 46 L628 36 H720" stroke="#FF2A6D" stroke-width="5" fill="none" filter="url(#neonGlow)"/>"""
    ))

    # 9. Ultraviolet Ring Halo
    items.append((
        "neon-09", "Ultraviolet Ring Halo", "#A855F7", "UV Ring Light",
        "Studio beauty ring-light mirror bathed in ultraviolet and magenta neon.",
        glow_filter,
        f"""
        <path d="{oval_cutout(600, 450, 475, 360)}" fill="#120822" fill-opacity="0.84" fill-rule="evenodd"/>
        <ellipse cx="600" cy="450" rx="488" ry="372" stroke="#A855F7" stroke-width="14" fill="none" filter="url(#neonGlow)"/>
        <ellipse cx="600" cy="450" rx="488" ry="372" stroke="#F5D0FE" stroke-width="4" fill="none"/>"""
    ))

    # 10. Holographic Prism Tube
    items.append((
        "neon-10", "Holographic Prism Tube", "#38BDF8", "Iridescent",
        "Full-spectrum rainbow neon prism border shifting smoothly from coral to cyan.",
        glow_filter + """
        <linearGradient id="n10" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stop-color="#FF5E7E"/><stop offset="25%" stop-color="#FFD166"/>
          <stop offset="50%" stop-color="#06D6A0"/><stop offset="75%" stop-color="#38BDF8"/><stop offset="100%" stop-color="#C084FC"/>
        </linearGradient>""",
        f"""
        <path d="{rect_cutout(74, 62, 1052, 776, 32)}" fill="#0D101B" fill-opacity="0.78" fill-rule="evenodd"/>
        {inner_stroke_rect(54, 46, 1092, 808, 38, "url(#n10)", 12, 'filter="url(#neonGlow)"')}
        {inner_stroke_rect(54, 46, 1092, 808, 38, "#FFFFFF", 2.5)}"""
    ))

    return [{"cat": "neon", "catLabel": "Neon", "id": a, "name": b, "accent": c, "tag": d, "desc": e, "defs": f, "body": g} for a, b, c, d, e, f, g in items]


# ---------------------------------------------------------------------------
# Category 8: Cute and Pastel Frames (10)
# ---------------------------------------------------------------------------

def make_pastel_frames() -> list[dict]:
    items = []

    # 1. Fluffy Cloud & Rainbow
    cloud = '<circle cx="48" cy="48" r="24" fill="#FFFFFF"/><circle cx="78" cy="42" r="28" fill="#FFFFFF"/><circle cx="106" cy="50" r="22" fill="#FFFFFF"/><rect x="30" y="48" width="90" height="24" rx="12" fill="#FFFFFF"/>'
    items.append((
        "pastel-01", "Fluffy Cloud & Rainbow", "#93C5FD", "Daydream",
        "Soft sky-blue pastel frame kissed by fluffy white corner clouds and rainbow arcs.",
        "",
        f"""
        <path d="{rect_cutout(78, 66, 1044, 768, 36)}" fill="#DBEAFE" fill-opacity="0.9" fill-rule="evenodd"/>
        {inner_stroke_rect(78, 66, 1044, 768, 36, "#FFFFFF", 6)}
        <path d="M510 56 A90 50 0 0 1 690 56" stroke="#FCA5A5" stroke-width="8" fill="none"/>
        <path d="M522 56 A78 40 0 0 1 678 56" stroke="#FDE68A" stroke-width="8" fill="none"/>
        <path d="M534 56 A66 30 0 0 1 666 56" stroke="#A7F3D0" stroke-width="8" fill="none"/>
        {four_corners(lambda x, y, i: cloud)}"""
    ))

    # 2. Strawberry Milk Gingham
    items.append((
        "pastel-02", "Strawberry Milk Gingham", "#F472B6", "Sweet Gingham",
        "Playful strawberry-pink gingham picnic border with miniature berry charms.",
        """
        <pattern id="gingham" width="44" height="44" patternUnits="userSpaceOnUse">
          <rect width="44" height="44" fill="#FFF0F5"/>
          <rect width="22" height="44" fill="#FBCFE8" opacity="0.65"/>
          <rect width="44" height="22" fill="#F9A8D4" opacity="0.45"/>
        </pattern>""",
        f"""
        <path d="{rect_cutout(82, 70, 1036, 760, 24)}" fill="url(#gingham)" fill-rule="evenodd"/>
        {inner_stroke_rect(82, 70, 1036, 760, 24, "#F472B6", 6)}
        {four_corners(lambda x, y, i: '<ellipse cx="48" cy="54" rx="16" ry="20" fill="#FB7185"/><path d="M34 38 Q48 26 62 38 Z" fill="#4ADE80"/>')}"""
    ))

    # 3. Kawaii Cat Ears & Whiskers
    items.append((
        "pastel-03", "Kawaii Cat Ears", "#F9A8D4", "Kawaii Purr",
        "Playful pastel-lilac mirror topped with adorable rounded kitty ears and whiskers.",
        "",
        f"""
        <path d="{rect_cutout(84, 78, 1032, 748, 60)}" fill="#F3E8FF" fill-opacity="0.92" fill-rule="evenodd"/>
        <path d="M220 82 L270 12 L345 78 Z" fill="#E9D5FF" stroke="#C084FC" stroke-width="5"/>
        <path d="M242 74 L272 28 L322 72 Z" fill="#FBCFE8"/>
        <path d="M980 82 L930 12 L855 78 Z" fill="#E9D5FF" stroke="#C084FC" stroke-width="5"/>
        <path d="M958 74 L928 28 L878 72 Z" fill="#FBCFE8"/>
        {inner_stroke_rect(84, 78, 1032, 748, 60, "#C084FC", 6)}
        <path d="M20 420 L66 432 M20 450 L66 450 M20 480 L66 468" stroke="#A855F7" stroke-width="4" stroke-linecap="round"/>
        <path d="M1180 420 L1134 432 M1180 450 L1134 450 M1180 480 L1134 468" stroke="#A855F7" stroke-width="4" stroke-linecap="round"/>"""
    ))

    # 4. Pastel Starlight Confetti
    stars = []
    scols = ["#FDE047", "#F9A8D4", "#93C5FD", "#A7F3D0", "#DDD6FE"]
    for i in range(44):
        if i % 2 == 0:
            sx, sy = 40 + (i * 53) % 1120, 28 if i % 4 == 0 else 872
        else:
            sx, sy = 36 if i % 4 == 1 else 1164, 50 + (i * 47) % 800
        stars.append(star_poly(sx, sy, 15, 7, 5, scols[i % len(scols)], rot=i * 17))
    items.append((
        "pastel-04", "Pastel Starlight Confetti", "#FBBF24", "Starry Sweet",
        "Creamy butter-yellow frame sprinkled with candy-colored twinkling stars.",
        "",
        f"""
        <path d="{rect_cutout(78, 66, 1044, 768, 28)}" fill="#FEF9C3" fill-opacity="0.9" fill-rule="evenodd"/>
        {inner_stroke_rect(78, 66, 1044, 768, 28, "#FCD34D", 5)}
        {''.join(stars)}"""
    ))

    # 5. Mint Macaron Scallop
    items.append((
        "pastel-05", "Mint Macaron Scallop", "#6EE7B7", "Patisserie",
        "Mint-pistachio patisserie border with piped cream-white scalloped piping.",
        "",
        f"""
        <path d="{scallop_cutout(84, 72, 1032, 756, 14, 10, 16)}" fill="#D1FAE5" fill-rule="evenodd"/>
        <path d="{scallop_cutout(84, 72, 1032, 756, 14, 10, 16).split('Z ', 1)[1]}" stroke="#FFFFFF" stroke-width="8" fill="none"/>
        {inner_stroke_rect(20, 18, 1160, 864, 24, "#6EE7B7", 5)}"""
    ))

    # 6. Cozy Bear Ears & Ribbons
    items.append((
        "pastel-06", "Cozy Bear & Ribbons", "#D6A87C", "Teddy Bear",
        "Warm oat-latte frame topped with round teddy bear ears and satin ribbon bows.",
        "",
        f"""
        <path d="{rect_cutout(84, 78, 1032, 748, 52)}" fill="#F5E6D3" fill-rule="evenodd"/>
        <circle cx="240" cy="48" r="46" fill="#E6CCB2" stroke="#C89F7A" stroke-width="5"/>
        <circle cx="240" cy="52" r="24" fill="#FBCFE8"/>
        <circle cx="960" cy="48" r="46" fill="#E6CCB2" stroke="#C89F7A" stroke-width="5"/>
        <circle cx="960" cy="52" r="24" fill="#FBCFE8"/>
        {inner_stroke_rect(84, 78, 1032, 748, 52, "#C89F7A", 6)}"""
    ))

    # 7. Cotton Candy Swirl
    items.append((
        "pastel-07", "Cotton Candy Swirl", "#F0ABFC", "Dreamy Swirl",
        "Whipped pastel pink, lavender, and baby-blue gradient border with pearl accents.",
        """
        <linearGradient id="p7" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stop-color="#FBCFE8"/><stop offset="50%" stop-color="#E9D5FF"/><stop offset="100%" stop-color="#BAE6FD"/>
        </linearGradient>""",
        f"""
        <path d="{rect_cutout(78, 66, 1044, 768, 44)}" fill="url(#p7)" fill-rule="evenodd"/>
        {inner_stroke_rect(78, 66, 1044, 768, 44, "#FFFFFF", 6)}
        {inner_stroke_rect(34, 28, 1132, 844, 54, "#FFFFFF", 2.5, 'stroke-dasharray="10 10"')}"""
    ))

    # 8. Butterfly Meadow Pastel
    bfly = (
        '<ellipse cx="42" cy="44" rx="18" ry="14" transform="rotate(-30 42 44)" fill="#C4B5FD"/>'
        '<ellipse cx="64" cy="44" rx="18" ry="14" transform="rotate(30 64 44)" fill="#F9A8D4"/>'
        '<ellipse cx="44" cy="64" rx="13" ry="10" transform="rotate(20 44 64)" fill="#DDD6FE"/>'
        '<ellipse cx="62" cy="64" rx="13" ry="10" transform="rotate(-20 62 64)" fill="#FBCFE8"/>'
        '<rect x="51" y="38" width="4" height="32" rx="2" fill="#6D28D9"/>'
    )
    items.append((
        "pastel-08", "Butterfly Meadow Pastel", "#A78BFA", "Spring Flutter",
        "Soft sage-and-lavender pastel frame visited by delicate pastel butterflies.",
        "",
        f"""
        <path d="{rect_cutout(80, 68, 1040, 764, 30)}" fill="#EDE9FE" fill-opacity="0.9" fill-rule="evenodd"/>
        {inner_stroke_rect(80, 68, 1040, 764, 30, "#C4B5FD", 5)}
        {four_corners(lambda x, y, i: bfly)}"""
    ))

    # 9. Checkered Lavender Picnic
    checks = []
    for x in range(0, 1200, 40):
        c1 = "#DDD6FE" if (x // 40) % 2 == 0 else "#FFFFFF"
        c2 = "#FFFFFF" if (x // 40) % 2 == 0 else "#DDD6FE"
        checks.append(f'<rect x="{x}" y="0" width="40" height="34" fill="{c1}"/>')
        checks.append(f'<rect x="{x}" y="34" width="40" height="34" fill="{c2}"/>')
        checks.append(f'<rect x="{x}" y="832" width="40" height="34" fill="{c1}"/>')
        checks.append(f'<rect x="{x}" y="866" width="40" height="34" fill="{c2}"/>')
    items.append((
        "pastel-09", "Checkered Lavender", "#A78BFA", "Y2K Pastel",
        "Trendy Y2K lavender-and-cream checkerboard border with soft rounded interior.",
        "",
        f"""
        <path d="{rect_cutout(80, 68, 1040, 764, 24)}" fill="#EDE9FE" fill-rule="evenodd"/>
        <clipPath id="p9clip"><path d="{rect_cutout(80, 68, 1040, 764, 24)}" clip-rule="evenodd"/></clipPath>
        <g clip-path="url(#p9clip)">{''.join(checks)}</g>
        {inner_stroke_rect(80, 68, 1040, 764, 24, "#8B5CF6", 4)}"""
    ))

    # 10. Peach Sparkle Bubble
    bubbles = []
    for i in range(28):
        bx = 40 + (i * 89) % 1120
        by = 34 if i % 2 == 0 else 866
        if i % 3 == 0:
            bx = 38 if i % 2 == 0 else 1162
            by = 60 + (i * 57) % 780
        bubbles.append(f'<circle cx="{bx}" cy="{by}" r="{10 + (i % 3) * 5}" fill="#FFFFFF" opacity="0.72"/>')
    items.append((
        "pastel-10", "Peach Sparkle Bubble", "#FDBA74", "Peachy Cream",
        "Warm peach-sorbet frame dotted with translucent pearl soap bubbles.",
        "",
        f"""
        <path d="{rect_cutout(78, 66, 1044, 768, 38)}" fill="#FFEDD5" fill-opacity="0.92" fill-rule="evenodd"/>
        {inner_stroke_rect(78, 66, 1044, 768, 38, "#FDBA74", 5)}
        {''.join(bubbles)}"""
    ))

    return [{"cat": "pastel", "catLabel": "Cute & Pastel", "id": a, "name": b, "accent": c, "tag": d, "desc": e, "defs": f, "body": g} for a, b, c, d, e, f, g in items]


# ---------------------------------------------------------------------------
# Category 9: Festive Frames (10)
# ---------------------------------------------------------------------------

def make_festive_frames() -> list[dict]:
    items = []

    # 1. Diwali Diya & Marigold Toran
    marigolds = []
    for x in range(90, 1120, 64):
        marigolds.append(f'<circle cx="{x}" cy="34" r="20" fill="#F59E0B" stroke="#D97706" stroke-width="3"/>')
        marigolds.append(f'<circle cx="{x}" cy="34" r="10" fill="#FDE047"/>')
    diyas = (
        '<path d="M30 854 Q58 886 86 854 Z" fill="#B45309" stroke="#FCD34D" stroke-width="2"/>'
        '<path d="M58 820 Q70 838 58 852 Q46 838 58 820 Z" fill="#FDE047"/>'
    )
    items.append((
        "festive-01", "Marigold & Diya Toran", "#F59E0B", "Diwali Lights",
        "Festive marigold garland canopy with warm glowing brass diyas at the corners.",
        "",
        f"""
        <path d="{rect_cutout(82, 68, 1036, 764, 16)}" fill="#4C1D1B" fill-rule="evenodd"/>
        {inner_stroke_rect(82, 68, 1036, 764, 16, "#FBBF24", 6)}
        {''.join(marigolds)}
        {diyas}
        <g transform="translate(1084,0)">{diyas}</g>"""
    ))

    # 2. Golden Sparkle Fireworks
    bursts = []
    for cx, cy in [(52, 52), (1148, 52), (52, 848), (1148, 848), (600, 34), (600, 866)]:
        for k in range(12):
            a = math.radians(k * 30)
            bursts.append(f'<line x1="{cx}" y1="{cy}" x2="{cx + 34*math.cos(a):.1f}" y2="{cy + 34*math.sin(a):.1f}" stroke="#FDE047" stroke-width="2.5"/>')
            bursts.append(f'<circle cx="{cx + 36*math.cos(a):.1f}" cy="{cy + 36*math.sin(a):.1f}" r="3" fill="#FFFBEB"/>')
    items.append((
        "festive-02", "Golden Fireworks Burst", "#FBBF24", "New Year Eve",
        "Midnight-velvet frame illuminated by sparkling golden starburst fireworks.",
        "",
        f"""
        <path d="{rect_cutout(82, 68, 1036, 764, 20)}" fill="#111827" fill-rule="evenodd"/>
        {inner_stroke_rect(82, 68, 1036, 764, 20, "#FBBF24", 5)}
        {''.join(bursts)}"""
    ))

    # 3. Fairy String Lights Garland
    bulbs = []
    for i, x in enumerate(range(60, 1150, 72)):
        y_top = 34 + (14 if i % 2 == 0 else 4)
        bulbs.append(f'<circle cx="{x}" cy="{y_top}" r="11" fill="#FEF08A" stroke="#F59E0B" stroke-width="3"/>')
        bulbs.append(f'<circle cx="{x}" cy="866" r="10" fill="#FDE68A" stroke="#D97706" stroke-width="2.5"/>')
    items.append((
        "festive-03", "Warm Fairy String Lights", "#FDE047", "Cozy Glow",
        "Warm glowing bistro fairy-light bulbs strung across a charcoal studio frame.",
        "",
        f"""
        <path d="{rect_cutout(76, 66, 1048, 768, 22)}" fill="#272421" fill-rule="evenodd"/>
        <path d="M20 30 Q300 54 600 30 T1180 30" stroke="#78716C" stroke-width="3" fill="none"/>
        {''.join(bulbs)}
        {inner_stroke_rect(76, 66, 1048, 768, 22, "#D6B77A", 3)}"""
    ))

    # 4. Holiday Holly & Pine
    holly = (
        '<ellipse cx="52" cy="48" rx="28" ry="12" transform="rotate(-25 52 48)" fill="#15803D"/>'
        '<ellipse cx="58" cy="68" rx="28" ry="12" transform="rotate(35 58 68)" fill="#166534"/>'
        '<circle cx="40" cy="56" r="7" fill="#DC2626"/><circle cx="52" cy="46" r="7" fill="#DC2626"/><circle cx="52" cy="64" r="7" fill="#DC2626"/>'
    )
    items.append((
        "festive-04", "Holiday Holly & Pine", "#15803D", "Winter Holiday",
        "Evergreen pine boughs accented with bright crimson holly berries and gold trim.",
        "",
        f"""
        <path d="{rect_cutout(82, 70, 1036, 760, 16)}" fill="#14452F" fill-rule="evenodd"/>
        {inner_stroke_rect(82, 70, 1036, 760, 16, "#D4AF37", 6)}
        {four_corners(lambda x, y, i: holly)}"""
    ))

    # 5. Confetti Party Streamers
    conf = []
    ccols = ["#F43F5E", "#3B82F6", "#FBBF24", "#10B981", "#A855F7"]
    for i in range(60):
        cx = 24 + (i * 73) % 1152
        cy = 18 + (i * 19) % 44 if i % 2 == 0 else 838 + (i * 17) % 44
        conf.append(f'<rect x="{cx}" y="{cy}" width="18" height="8" rx="3" transform="rotate({(i*41)%180} {cx} {cy})" fill="{ccols[i%5]}"/>')
    items.append((
        "festive-05", "Confetti Party Streamers", "#F43F5E", "Celebration",
        "Crisp celebration border bursting with colorful party confetti.",
        "",
        f"""
        <path d="{rect_cutout(78, 66, 1044, 768, 24)}" fill="#FFFDF9" fill-rule="evenodd"/>
        {inner_stroke_rect(78, 66, 1044, 768, 24, "#F43F5E", 5)}
        {''.join(conf)}"""
    ))

    # 6. Lunar Lantern Festival
    lantern = (
        '<line x1="62" y1="0" x2="62" y2="28" stroke="#FBBF24" stroke-width="3"/>'
        '<ellipse cx="62" cy="64" rx="28" ry="34" fill="#DC2626" stroke="#FBBF24" stroke-width="3"/>'
        '<line x1="62" y1="30" x2="62" y2="98" stroke="#FBBF24" stroke-width="2"/>'
        '<line x1="62" y1="98" x2="62" y2="124" stroke="#FBBF24" stroke-width="4"/>'
    )
    items.append((
        "festive-06", "Lunar Lantern Festival", "#DC2626", "Lunar New Year",
        "Vermilion-and-gold lacquer border hung with glowing festive silk lanterns.",
        "",
        f"""
        <path d="{rect_cutout(86, 72, 1028, 756, 12)}" fill="#991B1B" fill-rule="evenodd"/>
        {inner_stroke_rect(86, 72, 1028, 756, 12, "#FBBF24", 6)}
        <g transform="translate(0,0)">{lantern}</g>
        <g transform="translate(1076,0)">{lantern}</g>"""
    ))

    # 7. Autumn Harvest Wreath
    items.append((
        "festive-07", "Autumn Harvest Wreath", "#D97706", "Harvest Gold",
        "Warm pumpkin-spice and golden wheat accents celebrating cozy harvest gatherings.",
        "",
        f"""
        <path d="{rect_cutout(82, 68, 1036, 764, 24)}" fill="#78350F" fill-rule="evenodd"/>
        {inner_stroke_rect(82, 68, 1036, 764, 24, "#F59E0B", 6)}
        {four_corners(lambda x, y, i: '<ellipse cx="52" cy="54" rx="26" ry="20" fill="#EA580C" stroke="#FDBA74" stroke-width="2"/><rect x="49" y="28" width="6" height="10" fill="#65A30D"/>')}"""
    ))

    # 8. Champagne Toast Bubbles
    champ = []
    for i in range(42):
        bx = 30 + (i * 61) % 1140
        by = 20 + (i * 11) % 44 if i % 2 == 0 else 840 + (i * 13) % 42
        champ.append(f'<circle cx="{bx}" cy="{by}" r="{6 + (i % 4) * 3}" fill="#FDE68A" stroke="#FFFFFF" stroke-width="1.5" opacity="0.8"/>')
    items.append((
        "festive-08", "Champagne Celebration", "#D4AF37", "Toast & Fizz",
        "Effervescent champagne-gold bubbles rising along a celebratory ivory bezel.",
        "",
        f"""
        <path d="{rect_cutout(78, 66, 1044, 768, 30)}" fill="#FAF3E3" fill-rule="evenodd"/>
        {inner_stroke_rect(78, 66, 1044, 768, 30, "#C5A46D", 5)}
        {''.join(champ)}"""
    ))

    # 9. Carnival Bunting Flags
    flags = []
    fcols = ["#EF4444", "#F59E0B", "#10B981", "#3B82F6", "#EC4899"]
    for i, x in enumerate(range(40, 1140, 56)):
        flags.append(f'<polygon points="{x},12 {x+44},12 {x+22},54" fill="{fcols[i % 5]}"/>')
    items.append((
        "festive-09", "Carnival Bunting Flags", "#3B82F6", "Festival",
        "Joyful triangular carnival pennants fluttering across a bright festive frame.",
        "",
        f"""
        <path d="{rect_cutout(76, 66, 1048, 768, 20)}" fill="#FEF3C7" fill-opacity="0.92" fill-rule="evenodd"/>
        <line x1="20" y1="12" x2="1180" y2="12" stroke="#92400E" stroke-width="4"/>
        {''.join(flags)}
        {inner_stroke_rect(76, 66, 1048, 768, 20, "#F59E0B", 4)}"""
    ))

    # 10. Winter Snowflake Crystal
    flakes = []
    for cx, cy in [(50, 50), (1150, 50), (50, 850), (1150, 850)]:
        for k in range(6):
            a = math.radians(k * 60)
            flakes.append(f'<line x1="{cx}" y1="{cy}" x2="{cx + 26*math.cos(a):.1f}" y2="{cy + 26*math.sin(a):.1f}" stroke="#FFFFFF" stroke-width="3"/>')
    items.append((
        "festive-10", "Winter Snowflake Crystal", "#60A5FA", "Frost Crystal",
        "Crisp glacial-blue winter mirror adorned with geometric crystalline snowflakes.",
        "",
        f"""
        <path d="{rect_cutout(80, 68, 1040, 764, 24)}" fill="#DBEAFE" fill-opacity="0.9" fill-rule="evenodd"/>
        {inner_stroke_rect(80, 68, 1040, 764, 24, "#60A5FA", 5)}
        {''.join(flakes)}"""
    ))

    return [{"cat": "festive", "catLabel": "Festive", "id": a, "name": b, "accent": c, "tag": d, "desc": e, "defs": f, "body": g} for a, b, c, d, e, f, g in items]


# ---------------------------------------------------------------------------
# Category 10: Creative Artistic Frames (10)
# ---------------------------------------------------------------------------

def make_artistic_frames() -> list[dict]:
    items = []

    # 1. Impressionist Brushstroke
    strokes = []
    bcols = ["#2563EB", "#F59E0B", "#10B981", "#E11D48", "#FACC15"]
    for i in range(48):
        if i % 2 == 0:
            x, y = 20 + (i * 51) % 1130, 14 + (i * 7) % 36 if i % 4 == 0 else 842 + (i * 9) % 36
            strokes.append(f'<rect x="{x}" y="{y}" width="52" height="14" rx="7" transform="rotate({(i*13)%18-9} {x} {y})" fill="{bcols[i%5]}" opacity="0.88"/>')
        else:
            x, y = 14 + (i * 7) % 36 if i % 4 == 1 else 1136 + (i * 7) % 36, 30 + (i * 41) % 810
            strokes.append(f'<rect x="{x}" y="{y}" width="14" height="52" rx="7" transform="rotate({(i*11)%18-9} {x} {y})" fill="{bcols[i%5]}" opacity="0.88"/>')
    items.append((
        "artistic-01", "Impressionist Brushstroke", "#2563EB", "Painterly",
        "Expressive impasto oil brushstrokes layered around an artist's linen canvas.",
        "",
        f"""
        <path d="{rect_cutout(82, 70, 1036, 760, 14)}" fill="#FAF6EE" fill-rule="evenodd"/>
        {''.join(strokes)}
        {inner_stroke_rect(82, 70, 1036, 760, 14, "#242424", 3)}"""
    ))

    # 2. Origami Folded Paper
    items.append((
        "artistic-02", "Origami Folded Paper", "#E07A5F", "Paper Craft",
        "Faceted geometric origami folds casting crisp architectural paper shadows.",
        "",
        f"""
        <path d="{octagon_cutout(88, 72, 1024, 756, 72)}" fill="#F4EFE6" fill-rule="evenodd"/>
        <polygon points="0,0 600,0 160,72 88,144" fill="#E07A5F" opacity="0.85"/>
        <polygon points="1200,0 600,0 1040,72 1112,144" fill="#3D405B" opacity="0.85"/>
        <polygon points="0,900 600,900 160,828 88,756" fill="#81B29A" opacity="0.85"/>
        <polygon points="1200,900 600,900 1040,828 1112,756" fill="#F2CC8F" opacity="0.9"/>"""
    ))

    # 3. Stained Glass Cathedral
    glass_pieces = []
    gcols = ["#DC2626", "#2563EB", "#F59E0B", "#059669", "#7C3AED"]
    for i, x in enumerate(range(0, 1200, 75)):
        glass_pieces.append(f'<rect x="{x}" y="0" width="75" height="66" fill="{gcols[i%5]}" stroke="#1F2937" stroke-width="5"/>')
        glass_pieces.append(f'<rect x="{x}" y="834" width="75" height="66" fill="{gcols[(i+2)%5]}" stroke="#1F2937" stroke-width="5"/>')
    for j, y in enumerate(range(66, 834, 64)):
        glass_pieces.append(f'<rect x="0" y="{y}" width="82" height="64" fill="{gcols[j%5]}" stroke="#1F2937" stroke-width="5"/>')
        glass_pieces.append(f'<rect x="1118" y="{y}" width="82" height="64" fill="{gcols[(j+3)%5]}" stroke="#1F2937" stroke-width="5"/>')
    items.append((
        "artistic-03", "Stained Glass Mosaic", "#2563EB", "Leadlight Glass",
        "Luminous jewel-toned stained glass panes joined by heavy lead came channels.",
        "",
        f"""
        <clipPath id="a3c"><path d="{rect_cutout(82, 66, 1036, 768, 12)}" clip-rule="evenodd"/></clipPath>
        <g clip-path="url(#a3c)">{''.join(glass_pieces)}</g>
        {inner_stroke_rect(82, 66, 1036, 768, 12, "#111827", 6)}"""
    ))

    # 4. Comic Halftone Pop-Art
    items.append((
        "artistic-04", "Pop-Art Comic Halftone", "#EF4444", "Pop Art",
        "Bold Ben-Day halftone dots with crisp comic ink outlines and speech-bubble energy.",
        """
        <pattern id="halftone" width="20" height="20" patternUnits="userSpaceOnUse">
          <rect width="20" height="20" fill="#FACC15"/>
          <circle cx="10" cy="10" r="5" fill="#EF4444"/>
        </pattern>""",
        f"""
        <path d="{rect_cutout(82, 70, 1036, 760, 8)}" fill="url(#halftone)" fill-rule="evenodd"/>
        {inner_stroke_rect(82, 70, 1036, 760, 8, "#111111", 8)}
        {inner_stroke_rect(12, 12, 1176, 876, 8, "#111111", 8)}
        <polygon points="1050,18 1175,38 1140,86 1020,66" fill="#3B82F6" stroke="#111111" stroke-width="4"/>
        <text x="1098" y="60" text-anchor="middle" font-family="sans-serif" font-weight="900" font-size="22" fill="#FFFFFF">SNAP!</text>"""
    ))

    # 5. Watercolor Wash Splash
    items.append((
        "artistic-05", "Watercolor Wash Splash", "#38BDF8", "Aquarelle",
        "Softly bleeding cyan, rose, and amber watercolor washes on cold-press paper.",
        """
        <radialGradient id="wc1" cx="15%" cy="15%" r="45%"><stop offset="0%" stop-color="#F472B6" stop-opacity="0.7"/><stop offset="100%" stop-color="#F472B6" stop-opacity="0"/></radialGradient>
        <radialGradient id="wc2" cx="85%" cy="85%" r="45%"><stop offset="0%" stop-color="#38BDF8" stop-opacity="0.7"/><stop offset="100%" stop-color="#38BDF8" stop-opacity="0"/></radialGradient>
        <radialGradient id="wc3" cx="85%" cy="15%" r="40%"><stop offset="0%" stop-color="#FBBF24" stop-opacity="0.6"/><stop offset="100%" stop-color="#FBBF24" stop-opacity="0"/></radialGradient>""",
        f"""
        <path d="{rect_cutout(78, 66, 1044, 768, 22)}" fill="#FCFBF7" fill-rule="evenodd"/>
        <path d="{rect_cutout(78, 66, 1044, 768, 22)}" fill="url(#wc1)" fill-rule="evenodd"/>
        <path d="{rect_cutout(78, 66, 1044, 768, 22)}" fill="url(#wc2)" fill-rule="evenodd"/>
        <path d="{rect_cutout(78, 66, 1044, 768, 22)}" fill="url(#wc3)" fill-rule="evenodd"/>
        {inner_stroke_rect(78, 66, 1044, 768, 22, "#94A3B8", 2)}"""
    ))

    # 6. Kintsugi Gold-Seam Ceramic
    items.append((
        "artistic-06", "Kintsugi Gold-Seam", "#C5A46D", "Kintsugi",
        "Matte obsidian ceramic repaired with luminous organic veins of liquid gold.",
        "",
        f"""
        <path d="{rect_cutout(86, 72, 1028, 756, 16)}" fill="#1F2428" fill-rule="evenodd"/>
        <path d="M0 180 L48 140 L86 168 M280 0 L310 42 L292 72 M900 0 L875 46 L915 72 M1114 540 L1158 512 L1200 538 M420 828 L452 862 L435 900" stroke="#EAB308" stroke-width="5" fill="none" stroke-linecap="round"/>
        {inner_stroke_rect(86, 72, 1028, 756, 16, "#EAB308", 4)}"""
    ))

    # 7. Celestial Moon Phases
    moons = [
        '<circle cx="440" cy="34" r="16" fill="#FDE68A"/>',
        '<path d="M520 18 A16 16 0 1 0 520 50 A12 16 0 1 1 520 18 Z" fill="#FDE68A"/>',
        '<circle cx="600" cy="34" r="18" fill="#FEF3C7" stroke="#F59E0B" stroke-width="2"/>',
        '<path d="M680 18 A16 16 0 1 1 680 50 A12 16 0 1 0 680 18 Z" fill="#FDE68A"/>',
        '<circle cx="760" cy="34" r="16" fill="#FDE68A"/>',
    ]
    items.append((
        "artistic-07", "Celestial Moon Phases", "#6366F1", "Astronomy",
        "Deep indigo night-sky mirror charted with golden lunar phases and constellations.",
        "",
        f"""
        <path d="{rect_cutout(82, 68, 1036, 764, 24)}" fill="#1E1B4B" fill-rule="evenodd"/>
        {''.join(moons)}
        <path d="M40 120 L60 80 L45 45 L100 32" stroke="#C7D2FE" stroke-width="1.5" fill="none"/>
        <circle cx="40" cy="120" r="3" fill="#FFF"/><circle cx="60" cy="80" r="3" fill="#FFF"/><circle cx="45" cy="45" r="3" fill="#FFF"/><circle cx="100" cy="32" r="3" fill="#FFF"/>
        {inner_stroke_rect(82, 68, 1036, 764, 24, "#C5A46D", 3)}"""
    ))

    # 8. Abstract Memphis Squiggles
    items.append((
        "artistic-08", "Memphis 80s Squiggles", "#EC4899", "Memphis Design",
        "Playful postmodern Memphis geometry with squiggles, dots, and bold shapes.",
        "",
        f"""
        <path d="{rect_cutout(82, 68, 1036, 764, 14)}" fill="#F5F3FF" fill-rule="evenodd"/>
        <path d="M60 36 Q80 16 100 36 T140 36 T180 36" stroke="#EC4899" stroke-width="6" fill="none"/>
        <path d="M1020 864 Q1040 844 1060 864 T1100 864 T1140 864" stroke="#06B6D4" stroke-width="6" fill="none"/>
        <polygon points="1110,20 1165,56 1090,62" fill="#FACC15" stroke="#111" stroke-width="3"/>
        <circle cx="46" cy="848" r="24" fill="#34D399" stroke="#111" stroke-width="3"/>
        {inner_stroke_rect(82, 68, 1036, 764, 14, "#111111", 5)}"""
    ))

    # 9. Blueprint Technical Schematic
    items.append((
        "artistic-09", "Technical Blueprint", "#1D4ED8", "Architectural CAD",
        "Cyanotype architectural blueprint border complete with dimension ticks and crosshairs.",
        "",
        f"""
        <path d="{rect_cutout(82, 68, 1036, 764, 0)}" fill="#1E3A8A" fill-rule="evenodd"/>
        {inner_stroke_rect(20, 20, 1160, 860, 0, "#93C5FD", 2)}
        {inner_stroke_rect(82, 68, 1036, 764, 0, "#FFFFFF", 3)}
        <line x1="600" y1="0" x2="600" y2="68" stroke="#93C5FD" stroke-width="2"/>
        <line x1="600" y1="832" x2="600" y2="900" stroke="#93C5FD" stroke-width="2"/>
        <line x1="0" y1="450" x2="82" y2="450" stroke="#93C5FD" stroke-width="2"/>
        <line x1="1118" y1="450" x2="1200" y2="450" stroke="#93C5FD" stroke-width="2"/>
        <text x="1080" y="866" text-anchor="end" font-family="monospace" font-size="16" fill="#BFDBFE">SCALE 1:1 // 1200x900</text>"""
    ))

    # 10. Torn Collage Paper Edge
    items.append((
        "artistic-10", "Torn Collage Paper", "#B5836B", "Mixed Media",
        "Layered torn kraft, cream, and sage archival paper strips taped at the corners.",
        "",
        f"""
        <path d="{rect_cutout(84, 70, 1032, 760, 4)}" fill="#D8C3A5" fill-rule="evenodd"/>
        <rect x="16" y="14" width="160" height="34" transform="rotate(-24 60 30)" fill="#8E9AAF" opacity="0.82"/>
        <rect x="1024" y="14" width="160" height="34" transform="rotate(24 1140 30)" fill="#CBC0D3" opacity="0.82"/>
        <rect x="16" y="852" width="160" height="34" transform="rotate(24 60 868)" fill="#E29578" opacity="0.82"/>
        <rect x="1024" y="852" width="160" height="34" transform="rotate(-24 1140 868)" fill="#83C5BE" opacity="0.82"/>
        {inner_stroke_rect(84, 70, 1032, 760, 4, "#6D594B", 3, 'stroke-dasharray="14 6"')}"""
    ))

    return [{"cat": "artistic", "catLabel": "Creative Artistic", "id": a, "name": b, "accent": c, "tag": d, "desc": e, "defs": f, "body": g} for a, b, c, d, e, f, g in items]


# ---------------------------------------------------------------------------
# Category 11: Anime Inspired Frames (10)
# ---------------------------------------------------------------------------

def make_anime_frames() -> list[dict]:
    items = []

    # 1. Anime Open Window (Inspired by rustic anime countryside window with curtain & casement shutters)
    plank_lines = []
    for px in range(60, 1200, 95):
        plank_lines.append(f'<line x1="{px}" y1="0" x2="{px}" y2="76" stroke="#3B2B1E" stroke-width="3" opacity="0.75"/>')
        plank_lines.append(f'<line x1="{px}" y1="824" x2="{px}" y2="900" stroke="#3B2B1E" stroke-width="3" opacity="0.75"/>')
    for py in range(110, 820, 110):
        plank_lines.append(f'<line x1="0" y1="{py}" x2="90" y2="{py}" stroke="#3B2B1E" stroke-width="2.5" opacity="0.55"/>')
        plank_lines.append(f'<line x1="1110" y1="{py}" x2="1200" y2="{py}" stroke="#3B2B1E" stroke-width="2.5" opacity="0.55"/>')

    rings = []
    for rx in (78, 108, 138, 168, 198):
        rings.append(f'<ellipse cx="{rx}" cy="34" rx="7" ry="11" fill="none" stroke="#4A453E" stroke-width="3.5"/>')

    items.append((
        "anime-01", "Anime Open Window", "#8C6F52", "Slice of Life",
        "Warm wooden countryside anime window with open casement panes, iron rod, and breezy white curtain.",
        """
        <linearGradient id="winWall" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="#6E553F"/><stop offset="50%" stop-color="#584331"/><stop offset="100%" stop-color="#443324"/>
        </linearGradient>
        <linearGradient id="winWood" x1="0" y1="0" x2="1" y2="0">
          <stop offset="0%" stop-color="#B99873"/><stop offset="55%" stop-color="#967756"/><stop offset="100%" stop-color="#74583D"/>
        </linearGradient>
        <linearGradient id="curtainCloth" x1="0" y1="0" x2="1" y2="0">
          <stop offset="0%" stop-color="#F9F6EE"/><stop offset="45%" stop-color="#E7E1D3"/><stop offset="100%" stop-color="#CFC7B6"/>
        </linearGradient>
        <linearGradient id="rodMetal" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="#CFCAC0"/><stop offset="50%" stop-color="#8A8378"/><stop offset="100%" stop-color="#4F4941"/>
        </linearGradient>""",
        f"""
        <!-- Outer wooden plank cabin wall -->
        <path d="{rect_cutout(90, 76, 1020, 748, 0)}" fill="url(#winWall)" fill-rule="evenodd"/>
        {''.join(plank_lines)}

        <!-- Recessed wooden window frame casing -->
        {inner_stroke_rect(90, 76, 1020, 748, 0, "#3D2B1D", 8)}
        <rect x="64" y="48" width="1072" height="28" fill="url(#winWood)" stroke="#3B2B1E" stroke-width="3"/>

        <!-- Left open casement window wing in perspective -->
        <polygon points="94,82 162,118 162,784 94,820" fill="url(#winWood)" stroke="#3B2B1E" stroke-width="3"/>
        <polygon points="108,108 148,128 148,320 108,312" fill="#DCEEFF" fill-opacity="0.28" stroke="#4D3725" stroke-width="2.5"/>
        <polygon points="108,334 148,340 148,548 108,554" fill="#DCEEFF" fill-opacity="0.28" stroke="#4D3725" stroke-width="2.5"/>
        <polygon points="108,576 148,568 148,762 108,790" fill="#DCEEFF" fill-opacity="0.28" stroke="#4D3725" stroke-width="2.5"/>
        <!-- Left hinges & handle -->
        <rect x="92" y="160" width="12" height="32" rx="2" fill="#5A554E" stroke="#24201C" stroke-width="2"/>
        <rect x="92" y="700" width="12" height="32" rx="2" fill="#5A554E" stroke="#24201C" stroke-width="2"/>
        <path d="M156 426 Q172 444 156 462" stroke="#4A453E" stroke-width="4" fill="none" stroke-linecap="round"/>

        <!-- Right open casement window wing in perspective -->
        <polygon points="1106,82 1038,118 1038,784 1106,820" fill="url(#winWood)" stroke="#3B2B1E" stroke-width="3"/>
        <polygon points="1092,108 1052,128 1052,320 1092,312" fill="#DCEEFF" fill-opacity="0.28" stroke="#4D3725" stroke-width="2.5"/>
        <polygon points="1092,334 1052,340 1052,548 1092,554" fill="#DCEEFF" fill-opacity="0.28" stroke="#4D3725" stroke-width="2.5"/>
        <polygon points="1092,576 1052,568 1052,762 1092,790" fill="#DCEEFF" fill-opacity="0.28" stroke="#4D3725" stroke-width="2.5"/>
        <!-- Right hinges & handle -->
        <rect x="1096" y="160" width="12" height="32" rx="2" fill="#5A554E" stroke="#24201C" stroke-width="2"/>
        <rect x="1096" y="700" width="12" height="32" rx="2" fill="#5A554E" stroke="#24201C" stroke-width="2"/>
        <path d="M1044 426 Q1028 444 1044 462" stroke="#4A453E" stroke-width="4" fill="none" stroke-linecap="round"/>

        <!-- Chunky Wooden Sill at bottom -->
        <rect x="48" y="820" width="1104" height="38" rx="3" fill="url(#winWood)" stroke="#3B2B1E" stroke-width="3"/>
        <line x1="52" y1="826" x2="1148" y2="826" stroke="#D2B694" stroke-width="2.5" opacity="0.7"/>
        <rect x="64" y="858" width="1072" height="14" fill="#2A1D13" opacity="0.45"/>

        <!-- Curtain Rod & Finials across top -->
        <rect x="38" y="28" width="1124" height="12" rx="6" fill="url(#rodMetal)" stroke="#322E29" stroke-width="2"/>
        <circle cx="32" cy="34" r="14" fill="url(#rodMetal)" stroke="#322E29" stroke-width="2.5"/>
        <circle cx="1168" cy="34" r="14" fill="url(#rodMetal)" stroke="#322E29" stroke-width="2.5"/>
        <rect x="78" y="34" width="12" height="22" fill="#5A534B" stroke="#2B2723" stroke-width="2"/>
        <rect x="1110" y="34" width="12" height="22" fill="#5A534B" stroke="#2B2723" stroke-width="2"/>

        <!-- Flowing sheer white curtain on left side -->
        <path d="M62 42 Q132 46 212 42 C188 220 158 380 132 540 C112 650 118 735 124 810 Q74 824 22 800 C36 560 44 290 62 42 Z" fill="url(#curtainCloth)" stroke="#9A9284" stroke-width="2.5"/>
        <path d="M92 44 C82 260 66 540 52 806" stroke="#B6AEA0" stroke-width="3" fill="none"/>
        <path d="M134 44 C122 250 100 500 84 812" stroke="#C5BEB0" stroke-width="3" fill="none"/>
        <path d="M174 44 C156 210 134 390 108 610" stroke="#FFFFFF" stroke-width="2.5" opacity="0.8" fill="none"/>
        {''.join(rings)}"""
    ))

    # 2. Shonen Power Aura (kept as anime-11 so all previous designs remain available)
    spikes = []
    for x in range(80, 1140, 70):
        spikes.append(f'<polygon points="{x-28},68 {x},14 {x+28},68" fill="#FACC15" stroke="#EA580C" stroke-width="2"/>')
        spikes.append(f'<polygon points="{x-28},832 {x},886 {x+28},832" fill="#FACC15" stroke="#EA580C" stroke-width="2"/>')
    for y in range(110, 810, 70):
        spikes.append(f'<polygon points="78,{y-26} 16,{y} 78,{y+26}" fill="#FACC15" stroke="#EA580C" stroke-width="2"/>')
        spikes.append(f'<polygon points="1122,{y-26} 1184,{y} 1122,{y+26}" fill="#FACC15" stroke="#EA580C" stroke-width="2"/>')
    items.append((
        "anime-11", "Shonen Power Aura", "#FACC15", "Super Aura",
        "Blazing golden shonen power-up aura spikes radiating around an intense dark bezel.",
        """
        <linearGradient id="an1" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stop-color="#FEF08A"/><stop offset="50%" stop-color="#F59E0B"/><stop offset="100%" stop-color="#EA580C"/>
        </linearGradient>""",
        f"""
        <path d="{rect_cutout(78, 68, 1044, 764, 16)}" fill="#18121E" fill-opacity="0.86" fill-rule="evenodd"/>
        {''.join(spikes)}
        {inner_stroke_rect(78, 68, 1044, 764, 16, "url(#an1)", 6)}"""
    ))

    # 2. Manga Ink Panels
    items.append((
        "anime-02", "Manga Ink Panels", "#18181B", "Shonen Manga",
        "Classic black-and-white manga page border with Ben-Day halftone screentone and action corners.",
        """
        <pattern id="mangaDots" width="12" height="12" patternUnits="userSpaceOnUse">
          <rect width="12" height="12" fill="#FFFFFF"/>
          <circle cx="6" cy="6" r="2.2" fill="#18181B" opacity="0.4"/>
        </pattern>""",
        f"""
        <path d="{rect_cutout(86, 72, 1028, 756, 2)}" fill="url(#mangaDots)" fill-rule="evenodd"/>
        {inner_stroke_rect(86, 72, 1028, 756, 2, "#18181B", 8)}
        {inner_stroke_rect(14, 14, 1172, 872, 2, "#18181B", 6)}
        <rect x="34" y="24" width="150" height="36" fill="#FFFFFF" stroke="#18181B" stroke-width="3"/>
        <text x="109" y="48" text-anchor="middle" font-family="sans-serif" font-weight="800" font-size="16" fill="#18181B">CHAPTER 01</text>"""
    ))

    # 3. Mecha Cockpit HUD
    items.append((
        "anime-03", "Mecha Cockpit HUD", "#EF4444", "Mecha Pilot",
        "Crimson-and-amber mecha pilot cockpit visor with tactical angle ticks and unit insignia.",
        "",
        f"""
        <path d="{octagon_cutout(80, 68, 1040, 764, 62)}" fill="#1E1B24" fill-opacity="0.88" fill-rule="evenodd"/>
        <path d="M142 68 H1058 L1120 130 V770 L1058 832 H142 L80 770 V130 Z" stroke="#EF4444" stroke-width="6" fill="none"/>
        <path d="M126 36 H1074 L1152 114 V786 L1074 864 H126 L48 786 V114 Z" stroke="#F59E0B" stroke-width="3" fill="none"/>
        <text x="600" y="34" text-anchor="middle" font-family="monospace" font-weight="700" font-size="16" fill="#FDE047" letter-spacing="4">UNIT-01 // SYNC 100%</text>"""
    ))

    # 4. Magical Girl Crescent
    items.append((
        "anime-04", "Magical Girl Crescent", "#EC4899", "Shojo Magic",
        "Pastel rose-gold shojo transformation mirror crowned with a glowing crescent moon and wings.",
        "",
        f"""
        <path d="{oval_cutout(600, 460, 472, 358)}" fill="#FDF2F8" fill-opacity="0.9" fill-rule="evenodd"/>
        <ellipse cx="600" cy="460" rx="472" ry="358" stroke="#EC4899" stroke-width="8" fill="none"/>
        <ellipse cx="600" cy="460" rx="496" ry="378" stroke="#FDE047" stroke-width="4" fill="none"/>
        <g transform="translate(600,64)">
          <path d="M-24 -20 A28 28 0 1 0 24 20 A22 22 0 1 1 -24 -20 Z" fill="#FACC15" stroke="#DB2777" stroke-width="2.5"/>
          <circle cx="0" cy="-6" r="7" fill="#F43F5E"/>
        </g>
        {four_corners(lambda x, y, i: star_poly(46, 46, 18, 7, 4, "#FACC15"))}"""
    ))

    # 5. Ninja Scroll & Headband
    items.append((
        "anime-05", "Shinobi Ninja Scroll", "#B45309", "Shinobi",
        "Aged shinobi scroll parchment with brushed steel headband plate and corner shuriken.",
        "",
        f"""
        <path d="{rect_cutout(86, 74, 1028, 752, 10)}" fill="#EDE0C8" fill-rule="evenodd"/>
        {inner_stroke_rect(86, 74, 1028, 752, 10, "#374151", 6)}
        <rect x="490" y="16" width="220" height="44" rx="8" fill="#9CA3AF" stroke="#1F2937" stroke-width="4"/>
        <circle cx="512" cy="38" r="4" fill="#1F2937"/><circle cx="688" cy="38" r="4" fill="#1F2937"/>
        <path d="M575 38 C590 22 615 26 615 38 C615 50 595 52 595 40 C595 32 606 32 606 38" stroke="#1F2937" stroke-width="3" fill="none"/>
        {four_corners(lambda x, y, i: star_poly(46, 46, 22, 6, 4, "#4B5563", rot=20))}"""
    ))

    # 6. Spirit Torii Gate
    items.append((
        "anime-06", "Spirit Torii Shrine", "#DC2626", "Shrine Fantasy",
        "Vermilion shrine torii beam arch with glowing cyan spirit wisps.",
        "",
        f"""
        <path d="{rect_cutout(86, 78, 1028, 748, 8)}" fill="#1F1619" fill-opacity="0.88" fill-rule="evenodd"/>
        <path d="M0 10 Q600 44 1200 10 L1185 48 H15 Z" fill="#DC2626" stroke="#111" stroke-width="3"/>
        <rect x="26" y="48" width="54" height="852" fill="#B91C1C"/>
        <rect x="1120" y="48" width="54" height="852" fill="#B91C1C"/>
        <circle cx="140" cy="48" r="10" fill="#38BDF8"/><circle cx="1060" cy="48" r="10" fill="#38BDF8"/>
        {inner_stroke_rect(86, 78, 1028, 748, 8, "#F87171", 3)}"""
    ))

    # 7. Cyber Tokyo Kanji
    items.append((
        "anime-07", "Neo-Tokyo Cyber", "#06B6D4", "Cyber Anime",
        "Rain-slicked Neo-Tokyo neon billboard frame with futuristic emerald & magenta signage.",
        "",
        f"""
        <path d="{rect_cutout(84, 70, 1032, 760, 12)}" fill="#0B1020" fill-opacity="0.88" fill-rule="evenodd"/>
        {inner_stroke_rect(84, 70, 1032, 760, 12, "#06B6D4", 5)}
        <rect x="16" y="120" width="52" height="220" rx="8" fill="#1E1B4B" stroke="#EC4899" stroke-width="3"/>
        <text x="42" y="175" text-anchor="middle" font-family="sans-serif" font-weight="700" font-size="22" fill="#F472B6">ネ</text>
        <text x="42" y="215" text-anchor="middle" font-family="sans-serif" font-weight="700" font-size="22" fill="#F472B6">オ</text>
        <text x="42" y="255" text-anchor="middle" font-family="sans-serif" font-weight="700" font-size="22" fill="#38BDF8">東</text>
        <text x="42" y="295" text-anchor="middle" font-family="sans-serif" font-weight="700" font-size="22" fill="#38BDF8">京</text>
        <rect x="1132" y="560" width="52" height="200" rx="8" fill="#1E1B4B" stroke="#06B6D4" stroke-width="3"/>
        <text x="1158" y="625" text-anchor="middle" font-family="sans-serif" font-weight="700" font-size="22" fill="#67E8F9">鏡</text>
        <text x="1158" y="675" text-anchor="middle" font-family="sans-serif" font-weight="700" font-size="22" fill="#67E8F9">写</text>"""
    ))

    # 8. Alchemy Transmutation Seal
    items.append((
        "anime-08", "Alchemy Seal", "#DC2626", "Dark Fantasy",
        "Intricate crimson-gold alchemical transmutation glyphs set around an obsidian ring.",
        "",
        f"""
        <path d="{oval_cutout(600, 450, 470, 355)}" fill="#1C1917" fill-opacity="0.9" fill-rule="evenodd"/>
        <ellipse cx="600" cy="450" rx="470" ry="355" stroke="#DC2626" stroke-width="6" fill="none"/>
        <ellipse cx="600" cy="450" rx="505" ry="382" stroke="#F59E0B" stroke-width="3" stroke-dasharray="18 10" fill="none"/>
        {four_corners(lambda x, y, i: '<circle cx="62" cy="62" r="32" stroke="#DC2626" stroke-width="3" fill="none"/><polygon points="62,32 88,78 36,78" stroke="#F59E0B" stroke-width="2.5" fill="none"/>')}"""
    ))

    # 9. Chibi Sparkle Blush
    items.append((
        "anime-09", "Chibi Sparkle Blush", "#FB7185", "Chibi Cute",
        "Adorable chibi anime border with rosy cheek blush hatches and 4-point manga sparkles.",
        "",
        f"""
        <path d="{rect_cutout(80, 68, 1040, 764, 44)}" fill="#FFF1F2" fill-opacity="0.92" fill-rule="evenodd"/>
        {inner_stroke_rect(80, 68, 1040, 764, 44, "#FB7185", 5)}
        <path d="M24 440 L48 415 M36 452 L60 427 M48 464 L72 439" stroke="#FB7185" stroke-width="5" stroke-linecap="round"/>
        <path d="M1128 440 L1152 415 M1140 452 L1164 427 M1152 464 L1176 439" stroke="#FB7185" stroke-width="5" stroke-linecap="round"/>
        {four_corners(lambda x, y, i: star_poly(52, 52, 22, 6, 4, "#FACC15"))}"""
    ))

    # 10. Cherry Katana Dojo
    items.append((
        "anime-10", "Katana Dojo Lattice", "#881337", "Samurai Dojo",
        "Traditional Japanese shoji lattice wood frame with samurai crest medallions.",
        "",
        f"""
        <path d="{rect_cutout(86, 72, 1028, 756, 4)}" fill="#451A14" fill-rule="evenodd"/>
        {inner_stroke_rect(86, 72, 1028, 756, 4, "#D6B77A", 5)}
        <path d="M20 20 H1180 V880 H20 Z" stroke="#D6B77A" stroke-width="3" fill="none"/>
        {four_corners(lambda x, y, i: '<circle cx="52" cy="52" r="24" fill="#9F1239" stroke="#FDE68A" stroke-width="3"/><line x1="34" y1="70" x2="70" y2="34" stroke="#FDE68A" stroke-width="4"/>')}"""
    ))

    return [{"cat": "anime", "catLabel": "Anime", "id": a, "name": b, "accent": c, "tag": d, "desc": e, "defs": f, "body": g} for a, b, c, d, e, f, g in items]


# ---------------------------------------------------------------------------
# Category 12: Cartoon Classics (10)
# ---------------------------------------------------------------------------

def make_cartoon_frames() -> list[dict]:
    items = []

    # 1. Looney Concentric Rings
    items.append((
        "cartoon-01", "Looney Target Rings", "#DC2626", "Classic Toon",
        "Iconic concentric crimson, amber, and warm-orange retro cartoon rings.",
        "",
        f"""
        <path d="{oval_cutout(600, 450, 468, 355)}" fill="#7F1D1D" fill-rule="evenodd"/>
        <ellipse cx="600" cy="450" rx="545" ry="418" stroke="#EA580C" stroke-width="26" fill="none"/>
        <ellipse cx="600" cy="450" rx="512" ry="390" stroke="#FACC15" stroke-width="22" fill="none"/>
        <ellipse cx="600" cy="450" rx="480" ry="364" stroke="#DC2626" stroke-width="20" fill="none"/>"""
    ))

    # 2. Rubber-Hose Ink
    items.append((
        "cartoon-02", "Rubber-Hose 1930s Ink", "#18181B", "Vintage Toon",
        "Bouncy 1930s black-and-cream ink cartoon border with crisp white glove-style corners.",
        "",
        f"""
        <path d="{rect_cutout(84, 70, 1032, 760, 40)}" fill="#F5F0E1" fill-rule="evenodd"/>
        {inner_stroke_rect(84, 70, 1032, 760, 40, "#18181B", 12)}
        {inner_stroke_rect(14, 14, 1172, 872, 50, "#18181B", 10)}
        {four_corners(lambda x, y, i: '<circle cx="50" cy="50" r="24" fill="#FFFFFF" stroke="#18181B" stroke-width="5"/><line x1="42" y1="36" x2="42" y2="54" stroke="#18181B" stroke-width="3"/><line x1="58" y1="36" x2="58" y2="54" stroke="#18181B" stroke-width="3"/>')}"""
    ))

    # 3. Comic Pow! Kaboom
    items.append((
        "cartoon-03", "Comic POW! Action", "#EAB308", "Action Toon",
        "High-energy cartoon action frame bursting with 'POW!' and 'BAM!' speech badges.",
        "",
        f"""
        <path d="{rect_cutout(82, 70, 1036, 760, 16)}" fill="#FEF08A" fill-rule="evenodd"/>
        {inner_stroke_rect(82, 70, 1036, 760, 16, "#18181B", 8)}
        <polygon points="18,22 140,12 126,64 28,74" fill="#EF4444" stroke="#18181B" stroke-width="4"/>
        <text x="80" y="54" text-anchor="middle" font-family="sans-serif" font-weight="900" font-size="24" fill="#FFFFFF">POW!</text>
        <polygon points="1056,826 1178,816 1168,880 1044,872" fill="#3B82F6" stroke="#18181B" stroke-width="4"/>
        <text x="1112" y="860" text-anchor="middle" font-family="sans-serif" font-weight="900" font-size="24" fill="#FFFFFF">BAM!</text>"""
    ))

    # 4. Saturday Morning Dots
    dots = []
    dcols = ["#06B6D4", "#EC4899", "#FACC15", "#22C55E"]
    for i, x in enumerate(range(45, 1170, 56)):
        dots.append(f'<circle cx="{x}" cy="34" r="14" fill="{dcols[i%4]}" stroke="#18181B" stroke-width="3"/>')
        dots.append(f'<circle cx="{x}" cy="866" r="14" fill="{dcols[(i+2)%4]}" stroke="#18181B" stroke-width="3"/>')
    items.append((
        "cartoon-04", "Saturday Morning Dots", "#06B6D4", "90s Toon",
        "Playful Saturday-morning cartoon polka dots outlined in thick comic black ink.",
        "",
        f"""
        <path d="{rect_cutout(78, 66, 1044, 768, 28)}" fill="#FFFFFF" fill-rule="evenodd"/>
        {inner_stroke_rect(78, 66, 1044, 768, 28, "#18181B", 7)}
        {''.join(dots)}"""
    ))

    # 5. Toon Town Picket
    items.append((
        "cartoon-05", "Toon Town Sky & Clouds", "#38BDF8", "Sunny Toon",
        "Cheerful sky-blue cartoon world border with puffy ink-outlined toon clouds.",
        "",
        f"""
        <path d="{rect_cutout(82, 68, 1036, 764, 34)}" fill="#7DD3FC" fill-rule="evenodd"/>
        {inner_stroke_rect(82, 68, 1036, 764, 34, "#0284C7", 6)}
        {four_corners(lambda x, y, i: '<circle cx="48" cy="46" r="22" fill="#FFFFFF" stroke="#0369A1" stroke-width="4"/><circle cx="76" cy="44" r="26" fill="#FFFFFF" stroke="#0369A1" stroke-width="4"/><rect x="30" y="46" width="66" height="22" rx="10" fill="#FFFFFF"/>')}"""
    ))

    # 6. Slapstick Acme Crate
    items.append((
        "cartoon-06", "Slapstick Wooden Crate", "#B45309", "Slapstick",
        "Cartoon slapstick wooden shipping crate stenciled with bold dark ink planks.",
        "",
        f"""
        <path d="{rect_cutout(86, 72, 1028, 756, 4)}" fill="#D97706" fill-rule="evenodd"/>
        {inner_stroke_rect(86, 72, 1028, 756, 4, "#451A03", 7)}
        {inner_stroke_rect(12, 12, 1176, 876, 4, "#451A03", 7)}
        <line x1="0" y1="36" x2="1200" y2="36" stroke="#78350F" stroke-width="4"/>
        <line x1="0" y1="864" x2="1200" y2="864" stroke="#78350F" stroke-width="4"/>
        <text x="600" y="54" text-anchor="middle" font-family="monospace" font-weight="900" font-size="24" fill="#451A03" letter-spacing="8">ACME STUDIO</text>"""
    ))

    # 7. Bubblegum Pop Cel
    items.append((
        "cartoon-07", "Bubblegum Pop Cel", "#EC4899", "Pop Cel",
        "Glossy hot-pink cel-shaded cartoon frame with crisp specular highlights.",
        "",
        f"""
        <path d="{rect_cutout(80, 68, 1040, 764, 52)}" fill="#F472B6" fill-rule="evenodd"/>
        {inner_stroke_rect(80, 68, 1040, 764, 52, "#18181B", 8)}
        {inner_stroke_rect(20, 18, 1160, 864, 64, "#18181B", 6)}
        <path d="M90 32 H260" stroke="#FFFFFF" stroke-width="8" stroke-linecap="round"/>
        <path d="M290 32 H330" stroke="#FFFFFF" stroke-width="8" stroke-linecap="round"/>"""
    ))

    # 8. Mystery Van Retro
    items.append((
        "cartoon-08", "Mystery Van Groove", "#14B8A6", "70s Cartoon",
        "Groovy teal-and-lime mystery-solving cartoon van palette with flower decals.",
        "",
        f"""
        <path d="{rect_cutout(82, 68, 1036, 764, 24)}" fill="#0D9488" fill-rule="evenodd"/>
        <path d="M0 32 Q300 58 600 32 T1200 32" stroke="#A3E635" stroke-width="14" fill="none"/>
        <path d="M0 868 Q300 842 600 868 T1200 868" stroke="#A3E635" stroke-width="14" fill="none"/>
        {inner_stroke_rect(82, 68, 1036, 764, 24, "#111827", 6)}
        {four_corners(lambda x, y, i: blossom(52, 52, 24, 5, "#FB923C", "#FEF08A"))}"""
    ))

    # 9. Cartoon Cheese Wedges
    holes = []
    for hx, hy, hr in [(160, 32, 16), (340, 42, 12), (820, 30, 18), (1010, 44, 11), (220, 866, 17), (580, 860, 13), (920, 868, 16), (42, 240, 15), (46, 620, 18), (1158, 340, 16), (1154, 700, 14)]:
        holes.append(f'<circle cx="{hx}" cy="{hy}" r="{hr}" fill="#D97706" stroke="#78350F" stroke-width="3"/>')
    items.append((
        "cartoon-09", "Cartoon Swiss Cheese", "#FACC15", "Playful Food",
        "Cheerful golden cartoon Swiss-cheese frame dotted with comic crater holes.",
        "",
        f"""
        <path d="{rect_cutout(80, 68, 1040, 764, 26)}" fill="#FDE047" fill-rule="evenodd"/>
        {''.join(holes)}
        {inner_stroke_rect(80, 68, 1040, 764, 26, "#78350F", 6)}"""
    ))

    # 10. Chalkboard Doodle
    items.append((
        "cartoon-10", "Chalkboard Doodle", "#334155", "Sketch Toon",
        "Slate classroom chalkboard frame covered in playful white chalk doodle loops.",
        "",
        f"""
        <path d="{rect_cutout(84, 70, 1032, 760, 14)}" fill="#1E293B" fill-rule="evenodd"/>
        {inner_stroke_rect(84, 70, 1032, 760, 14, "#F8FAFC", 4, 'stroke-dasharray="16 8"')}
        {inner_stroke_rect(14, 14, 1172, 872, 14, "#A16207", 14)}
        {four_corners(lambda x, y, i: star_poly(52, 52, 20, 8, 5, "#FFFFFF"))}"""
    ))

    return [{"cat": "cartoon", "catLabel": "Cartoon", "id": a, "name": b, "accent": c, "tag": d, "desc": e, "defs": f, "body": g} for a, b, c, d, e, f, g in items]


# ---------------------------------------------------------------------------
# Category 13: TV Shows Inspired Frames (10)
# ---------------------------------------------------------------------------

def make_tvshows_frames() -> list[dict]:
    items = []

    # 1. 90s Sitcom Peephole
    items.append((
        "tvshows-01", "Sitcom Gold Peephole", "#9333EA", "90s Sitcom",
        "Iconic lavender apartment door surround framing the famous ornate yellow peephole mirror!",
        "",
        f"""
        <path d="{rect_cutout(92, 76, 1016, 748, 22)}" fill="#7E57C2" fill-rule="evenodd"/>
        {inner_stroke_rect(92, 76, 1016, 748, 22, "#FACC15", 16)}
        {inner_stroke_rect(76, 60, 1048, 780, 26, "#CA8A04", 4)}
        {four_corners(lambda x, y, i: '<path d="M36 90 C36 36 36 36 90 36" stroke="#FDE047" stroke-width="8" stroke-linecap="round" fill="none"/>')}"""
    ))

    # 2. Upside-Down Neon
    items.append((
        "tvshows-02", "80s Sci-Fi Crimson", "#DC2626", "80s Mystery",
        "Retro 1980s mystery thriller crimson neon outline paired with glowing alphabet wall bulbs.",
        "",
        f"""
        <path d="{rect_cutout(80, 68, 1040, 764, 14)}" fill="#0F0A12" fill-opacity="0.9" fill-rule="evenodd"/>
        {inner_stroke_rect(80, 68, 1040, 764, 14, "#EF4444", 6)}
        {inner_stroke_rect(26, 22, 1148, 856, 18, "#B91C1C", 3)}
        <circle cx="240" cy="34" r="9" fill="#FACC15"/><circle cx="360" cy="34" r="9" fill="#38BDF8"/>
        <circle cx="480" cy="34" r="9" fill="#EF4444"/><circle cx="720" cy="34" r="9" fill="#22C55E"/>
        <circle cx="840" cy="34" r="9" fill="#EC4899"/><circle cx="960" cy="34" r="9" fill="#FACC15"/>"""
    ))

    # 3. Sci-Fi Police Box
    items.append((
        "tvshows-03", "Time-Travel Police Box", "#1D4ED8", "British Sci-Fi",
        "Deep cobalt blue time-traveling phone booth paneling with illuminated top signage.",
        "",
        f"""
        <path d="{rect_cutout(86, 76, 1028, 748, 6)}" fill="#1E3A8A" fill-rule="evenodd"/>
        <rect x="340" y="16" width="520" height="44" fill="#111827" stroke="#FFFFFF" stroke-width="3"/>
        <text x="600" y="45" text-anchor="middle" font-family="sans-serif" font-weight="700" font-size="20" fill="#FFFFFF" letter-spacing="5">TIME STUDIO BOX</text>
        {inner_stroke_rect(86, 76, 1028, 748, 6, "#93C5FD", 5)}
        {inner_stroke_rect(14, 12, 1172, 876, 4, "#172554", 8)}"""
    ))

    # 4. Central Coffee House
    items.append((
        "tvshows-04", "Central Cafe Brick", "#9A3412", "Cafe Sitcom",
        "Cozy exposed-brick coffee-house frame with warm espresso steam accents.",
        """
        <pattern id="brick" width="60" height="30" patternUnits="userSpaceOnUse">
          <rect width="60" height="30" fill="#7C2D12"/>
          <rect x="2" y="2" width="26" height="11" fill="#9A3412"/>
          <rect x="32" y="2" width="26" height="11" fill="#B45309" opacity="0.6"/>
          <rect x="16" y="16" width="28" height="11" fill="#9A3412"/>
        </pattern>""",
        f"""
        <path d="{rect_cutout(84, 70, 1032, 760, 12)}" fill="url(#brick)" fill-rule="evenodd"/>
        {inner_stroke_rect(84, 70, 1032, 760, 12, "#FDE68A", 5)}
        <rect x="440" y="840" width="320" height="44" rx="22" fill="#14532D" stroke="#FDE68A" stroke-width="3"/>
        <text x="600" y="869" text-anchor="middle" font-family="Georgia, serif" font-weight="700" font-size="20" fill="#FEF3C7">CENTRAL STUDIO</text>"""
    ))

    # 5. Chemistry Lab Periodic
    items.append((
        "tvshows-05", "Chemistry Periodic Tile", "#15803D", "Crime Drama",
        "Crisp emerald periodic-table element badges set against a sleek desert-noir border.",
        "",
        f"""
        <path d="{rect_cutout(86, 72, 1028, 756, 8)}" fill="#18181B" fill-rule="evenodd"/>
        <rect x="24" y="14" width="56" height="52" fill="#166534" stroke="#86EFAC" stroke-width="3"/>
        <text x="52" y="48" text-anchor="middle" font-family="sans-serif" font-weight="800" font-size="22" fill="#FFFFFF">Mi</text>
        <rect x="1120" y="834" width="56" height="52" fill="#166534" stroke="#86EFAC" stroke-width="3"/>
        <text x="1148" y="868" text-anchor="middle" font-family="sans-serif" font-weight="800" font-size="22" fill="#FFFFFF">St</text>
        {inner_stroke_rect(86, 72, 1028, 756, 8, "#22C55E", 4)}"""
    ))

    # 6. Late Night Talk Show
    bulbs = []
    for x in range(60, 1160, 60):
        bulbs.append(f'<circle cx="{x}" cy="34" r="8" fill="#FEF08A"/>')
        bulbs.append(f'<circle cx="{x}" cy="866" r="8" fill="#FEF08A"/>')
    items.append((
        "tvshows-06", "Late Night Marquee", "#1E3A8A", "Talk Show",
        "Midnight-blue broadcast studio marquee lined with glowing warm stage bulbs.",
        "",
        f"""
        <path d="{rect_cutout(82, 68, 1036, 764, 14)}" fill="#0F172A" fill-rule="evenodd"/>
        {''.join(bulbs)}
        {inner_stroke_rect(82, 68, 1036, 764, 14, "#F59E0B", 5)}"""
    ))

    # 7. Retro VHS Broadcast
    items.append((
        "tvshows-07", "Retro Broadcast OSD", "#3B82F6", "90s Broadcast",
        "Classic camcorder & broadcast TV on-screen display with PLAY indicator and timecode.",
        "",
        f"""
        <path d="{rect_cutout(68, 58, 1064, 784, 8)}" fill="#111827" fill-opacity="0.72" fill-rule="evenodd"/>
        <text x="96" y="42" font-family="monospace" font-weight="700" font-size="22" fill="#22C55E">PLAY ▶</text>
        <text x="1104" y="42" text-anchor="end" font-family="monospace" font-weight="700" font-size="20" fill="#FFFFFF">CH-03 · SP</text>
        <text x="96" y="874" font-family="monospace" font-size="18" fill="#E5E7EB">00:12:48:04</text>
        {four_corners(lambda x, y, i: '<path d="M24 90 V24 H90" stroke="#FFFFFF" stroke-width="5" fill="none"/>')}"""
    ))

    # 8. Crown Drama Throne
    items.append((
        "tvshows-08", "Iron Throne Crest", "#64748B", "Epic Drama",
        "Forged charcoal steel border studded with crossed medieval blades and a silver crown.",
        "",
        f"""
        <path d="{rect_cutout(86, 74, 1028, 752, 8)}" fill="#1F2937" fill-rule="evenodd"/>
        {inner_stroke_rect(86, 74, 1028, 752, 8, "#94A3B8", 6)}
        <path d="M540 52 L560 18 L600 38 L640 18 L660 52 Z" fill="#CBD5E1" stroke="#334155" stroke-width="3"/>
        {four_corners(lambda x, y, i: '<line x1="22" y1="78" x2="78" y2="22" stroke="#E2E8F0" stroke-width="6"/><line x1="22" y1="22" x2="78" y2="78" stroke="#94A3B8" stroke-width="6"/>')}"""
    ))

    # 9. Game Show Spotlight
    items.append((
        "tvshows-09", "Quiz Show Spotlight", "#EAB308", "Game Show",
        "Glossy royal-purple and gold stage frame built for primetime studio spotlights.",
        "",
        f"""
        <path d="{rect_cutout(84, 70, 1032, 760, 24)}" fill="#3B0764" fill-rule="evenodd"/>
        {inner_stroke_rect(84, 70, 1032, 760, 24, "#FACC15", 8)}
        {inner_stroke_rect(26, 22, 1148, 856, 30, "#C084FC", 4)}"""
    ))

    # 10. Mockumentary Studio
    items.append((
        "tvshows-10", "Studio Tally Frame", "#0284C7", "Sitcom Studio",
        "Clean documentary-style studio camera tally frame with crisp red ON AIR badge.",
        "",
        f"""
        <path d="{rect_cutout(74, 62, 1052, 776, 10)}" fill="#E2E8F0" fill-opacity="0.88" fill-rule="evenodd"/>
        {inner_stroke_rect(74, 62, 1052, 776, 10, "#334155", 4)}
        <rect x="520" y="14" width="160" height="34" rx="17" fill="#DC2626"/>
        <circle cx="550" cy="31" r="6" fill="#FFFFFF"/>
        <text x="612" y="37" text-anchor="middle" font-family="sans-serif" font-weight="700" font-size="16" fill="#FFFFFF">ON AIR</text>"""
    ))

    return [{"cat": "tvshows", "catLabel": "TV Shows", "id": a, "name": b, "accent": c, "tag": d, "desc": e, "defs": f, "body": g} for a, b, c, d, e, f, g in items]


# ---------------------------------------------------------------------------
# Category 14: Marvel & Superhero Frames (10)
# ---------------------------------------------------------------------------

def make_marvel_frames() -> list[dict]:
    items = []

    # 1. Arc Reactor Armor
    items.append((
        "marvel-01", "Arc Reactor Armor", "#B91C1C", "Iron Armor",
        "Hot-rod crimson & gold titanium armor plating crowned with a glowing cyan arc core.",
        "",
        f"""
        <path d="{octagon_cutout(82, 70, 1036, 760, 48)}" fill="#991B1B" fill-rule="evenodd"/>
        <path d="M130 70 H1070 L1118 118 V782 L1070 830 H130 L82 782 V118 Z" stroke="#FACC15" stroke-width="10" fill="none"/>
        <circle cx="600" cy="36" r="24" fill="#0F172A" stroke="#FACC15" stroke-width="4"/>
        <circle cx="600" cy="36" r="14" fill="#38BDF8" stroke="#E0F2FE" stroke-width="3"/>"""
    ))

    # 2. Vibranium Panther Claws
    items.append((
        "marvel-02", "Vibranium Panther Claws", "#7E22CE", "Wakanda Tech",
        "Matte obsidian vibranium weave energized with glowing violet kinetic claw marks.",
        "",
        f"""
        <path d="{octagon_cutout(82, 68, 1036, 764, 54)}" fill="#111116" fill-rule="evenodd"/>
        <path d="M136 68 H1064 L1118 122 V778 L1064 832 H136 L82 778 V122 Z" stroke="#A855F7" stroke-width="6" fill="none"/>
        <path d="M28 24 L82 68 M46 18 L100 62 M64 12 L118 56" stroke="#C084FC" stroke-width="5" stroke-linecap="round"/>
        <path d="M1172 876 L1118 832 M1154 882 L1100 838 M1136 888 L1082 844" stroke="#C084FC" stroke-width="5" stroke-linecap="round"/>"""
    ))

    # 3. Star Shield Striker
    items.append((
        "marvel-03", "Star Shield Striker", "#1D4ED8", "First Avenger",
        "Brushed crimson, silver, and cobalt concentric rings topped by a heroic silver star.",
        "",
        f"""
        <path d="{oval_cutout(600, 450, 470, 355)}" fill="#1E3A8A" fill-rule="evenodd"/>
        <ellipse cx="600" cy="450" rx="540" ry="412" stroke="#DC2626" stroke-width="24" fill="none"/>
        <ellipse cx="600" cy="450" rx="510" ry="388" stroke="#E2E8F0" stroke-width="20" fill="none"/>
        <ellipse cx="600" cy="450" rx="480" ry="364" stroke="#DC2626" stroke-width="18" fill="none"/>
        {star_poly(600, 44, 28, 11, 5, "#FFFFFF")}"""
    ))

    # 4. Web-Slinger Skyline
    web = (
        '<path d="M0 0 L110 70 M0 0 L70 110 M0 0 L130 20 M0 0 L20 130" stroke="#F8FAFC" stroke-width="2.5"/>'
        '<path d="M35 0 Q30 30 0 35 M70 0 Q60 60 0 70 M105 0 Q88 88 0 105" stroke="#F8FAFC" stroke-width="2" fill="none"/>'
    )
    items.append((
        "marvel-04", "Web-Slinger Corner Web", "#DC2626", "Spider Hero",
        "Crimson-and-royal-blue suit border spun with crisp white corner spiderwebs.",
        "",
        f"""
        <path d="{rect_cutout(82, 68, 1036, 764, 18)}" fill="#B91C1C" fill-rule="evenodd"/>
        {inner_stroke_rect(82, 68, 1036, 764, 18, "#1D4ED8", 12)}
        {four_corners(lambda x, y, i: web)}"""
    ))

    # 5. Asgardian Thunder Rune
    items.append((
        "marvel-05", "Asgardian Thunder Rune", "#0EA5E9", "Thunder God",
        "Forged Uru storm-silver frame crackling with bright cyan bifrost lightning.",
        "",
        f"""
        <path d="{rect_cutout(82, 68, 1036, 764, 10)}" fill="#334155" fill-rule="evenodd"/>
        {inner_stroke_rect(82, 68, 1036, 764, 10, "#38BDF8", 6)}
        {four_corners(lambda x, y, i: '<polygon points="36,16 64,16 48,48 72,48 30,96 44,58 24,58" fill="#7DD3FC"/>')}"""
    ))

    # 6. Mystic Sanctum Mandala
    sparks = []
    for i in range(24):
        a = math.radians(i * 15)
        x1 = 600 + 485 * math.cos(a)
        y1 = 450 + 370 * math.sin(a)
        x2 = 600 + 525 * math.cos(a)
        y2 = 450 + 400 * math.sin(a)
        sparks.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="#FB923C" stroke-width="4" stroke-linecap="round"/>')
    items.append((
        "marvel-06", "Mystic Sanctum Mandala", "#F97316", "Sorcerer",
        "Spinning amber-orange eldritch spell mandala framing a mystic portal mirror.",
        "",
        f"""
        <path d="{oval_cutout(600, 450, 470, 355)}" fill="#1C120C" fill-opacity="0.86" fill-rule="evenodd"/>
        <ellipse cx="600" cy="450" rx="475" ry="360" stroke="#F97316" stroke-width="7" fill="none"/>
        <ellipse cx="600" cy="450" rx="512" ry="390" stroke="#FDBA74" stroke-width="3" stroke-dasharray="14 8" fill="none"/>
        {''.join(sparks)}"""
    ))

    # 7. Gamma Smash Cracks
    items.append((
        "marvel-07", "Gamma Smash Stone", "#16A34A", "Gamma Power",
        "Shattered charcoal concrete rim glowing with radioactive gamma-green cracks.",
        "",
        f"""
        <path d="{rect_cutout(82, 68, 1036, 764, 6)}" fill="#1F2937" fill-rule="evenodd"/>
        {inner_stroke_rect(82, 68, 1036, 764, 6, "#22C55E", 8)}
        <path d="M0 160 L54 130 L82 154 M1200 220 L1148 190 L1118 214 M320 0 L345 48 L322 68 M860 900 L832 854 L868 832" stroke="#4ADE80" stroke-width="6" fill="none" stroke-linecap="round"/>"""
    ))

    # 8. Cosmic Infinity Gems
    gems = [
        (350, 36, "#A855F7"), (450, 36, "#3B82F6"), (550, 36, "#EF4444"),
        (650, 36, "#F97316"), (750, 36, "#22C55E"), (850, 36, "#FACC15"),
    ]
    gem_els = [f'<ellipse cx="{gx}" cy="{gy}" rx="18" ry="13" fill="{gc}" stroke="#FFFBEB" stroke-width="3"/>' for gx, gy, gc in gems]
    items.append((
        "marvel-08", "Cosmic Gauntlet Gems", "#CA8A04", "Cosmic Gold",
        "Burnished cosmic-gold gauntlet frame inlaid with six glowing infinity gems.",
        """
        <linearGradient id="mGold" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stop-color="#FDE047"/><stop offset="50%" stop-color="#CA8A04"/><stop offset="100%" stop-color="#854D0E"/>
        </linearGradient>""",
        f"""
        <path d="{rect_cutout(84, 72, 1032, 756, 16)}" fill="url(#mGold)" fill-rule="evenodd"/>
        {inner_stroke_rect(84, 72, 1032, 756, 16, "#422006", 5)}
        {''.join(gem_els)}"""
    ))

    # 9. Stark HUD Visor
    items.append((
        "marvel-09", "Hero Helmet HUD", "#0284C7", "Tech Visor",
        "Translucent holographic blue-and-gold hero helmet telemetry display.",
        "",
        f"""
        <path d="{octagon_cutout(76, 62, 1048, 776, 68)}" fill="#082F49" fill-opacity="0.72" fill-rule="evenodd"/>
        <path d="M144 62 H1056 L1124 130 V770 L1056 838 H144 L76 770 V130 Z" stroke="#38BDF8" stroke-width="4" fill="none"/>
        <text x="160" y="40" font-family="monospace" font-size="16" fill="#7DD3FC">SYS // MARK_VII_ONLINE</text>
        <text x="1040" y="40" text-anchor="end" font-family="monospace" font-size="16" fill="#FDE047">PWR 99%</text>"""
    ))

    # 10. Comic Issue Cover
    items.append((
        "marvel-10", "Hero Comic Cover", "#EF4444", "Comic Issue",
        "Classic superhero comic-book cover border complete with issue price box and corner seal.",
        "",
        f"""
        <path d="{rect_cutout(84, 78, 1032, 748, 4)}" fill="#F8FAFC" fill-rule="evenodd"/>
        <rect x="0" y="0" width="1200" height="78" fill="#DC2626"/>
        <rect x="20" y="12" width="110" height="54" fill="#FACC15" stroke="#111111" stroke-width="4"/>
        <text x="75" y="47" text-anchor="middle" font-family="sans-serif" font-weight="900" font-size="22" fill="#111111">25¢</text>
        <text x="600" y="52" text-anchor="middle" font-family="sans-serif" font-weight="900" font-size="34" fill="#FFFFFF" letter-spacing="4">HERO STUDIO COMICS</text>
        {inner_stroke_rect(84, 78, 1032, 748, 4, "#111111", 6)}"""
    ))

    return [{"cat": "marvel", "catLabel": "Marvel & Hero", "id": a, "name": b, "accent": c, "tag": d, "desc": e, "defs": f, "body": g} for a, b, c, d, e, f, g in items]


# ---------------------------------------------------------------------------
# Category 15: Social Media Frames (12)
# ---------------------------------------------------------------------------

def make_social_frames() -> list[dict]:
    items = []

    # 1. Instagram Post Card
    items.append((
        "social-01", "Instagram Post Card", "#E1306C", "IG Feed",
        "Clean Instagram feed post frame with gradient story ring, location tag, and engagement bar.",
        """
        <linearGradient id="igGrad" x1="0" y1="1" x2="1" y2="0">
          <stop offset="0%" stop-color="#FCAF45"/><stop offset="45%" stop-color="#E1306C"/><stop offset="100%" stop-color="#833AB4"/>
        </linearGradient>""",
        f"""
        <path d="{rect_cutout(72, 92, 1056, 706, 10)}" fill="#FFFFFF" fill-rule="evenodd"/>
        {inner_stroke_rect(72, 92, 1056, 706, 10, "#E5E7EB", 2)}
        <!-- Top IG Header -->
        <circle cx="104" cy="46" r="24" fill="none" stroke="url(#igGrad)" stroke-width="5"/>
        <circle cx="104" cy="46" r="17" fill="#18181B"/>
        <text x="142" y="42" font-family="sans-serif" font-weight="700" font-size="20" fill="#111827">mirror.studio</text>
        <text x="142" y="64" font-family="sans-serif" font-size="14" fill="#6B7280">Photo Booth · Live</text>
        <circle cx="1102" cy="46" r="3" fill="#111827"/><circle cx="1114" cy="46" r="3" fill="#111827"/><circle cx="1126" cy="46" r="3" fill="#111827"/>
        <!-- Bottom Engagement Bar -->
        <path d="M88 836 C82 824 68 826 68 838 C68 850 88 864 88 864 C88 864 108 850 108 838 C108 826 94 824 88 836 Z" fill="#EF4444"/>
        <circle cx="144" cy="844" r="14" stroke="#111827" stroke-width="3.5" fill="none"/>
        <polygon points="184,832 214,844 188,860 192,846" stroke="#111827" stroke-width="3.5" fill="none"/>
        <path d="M1102 828 H1128 V864 L1115 852 L1102 864 Z" stroke="#111827" stroke-width="3.5" fill="none"/>
        <text x="242" y="852" font-family="sans-serif" font-weight="700" font-size="18" fill="#111827">12,480 likes · #MirrorStudio</text>"""
    ))

    # 2. Instagram Story Live
    items.append((
        "social-02", "Instagram Story Live", "#C13584", "IG Live",
        "Gradient-framed Instagram Live story overlay with top progress bars and LIVE badge.",
        """
        <linearGradient id="igStory" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stop-color="#833AB4"/><stop offset="50%" stop-color="#FD1D1D"/><stop offset="100%" stop-color="#FCB045"/>
        </linearGradient>""",
        f"""
        <path d="{rect_cutout(56, 78, 1088, 750, 26)}" fill="#111827" fill-opacity="0.88" fill-rule="evenodd"/>
        {inner_stroke_rect(56, 78, 1088, 750, 26, "url(#igStory)", 8)}
        <rect x="76" y="20" width="330" height="6" rx="3" fill="#FFFFFF"/>
        <rect x="422" y="20" width="330" height="6" rx="3" fill="#FFFFFF" opacity="0.45"/>
        <rect x="768" y="20" width="330" height="6" rx="3" fill="#FFFFFF" opacity="0.45"/>
        <rect x="980" y="34" width="76" height="30" rx="8" fill="url(#igStory)"/>
        <text x="1018" y="55" text-anchor="middle" font-family="sans-serif" font-weight="800" font-size="15" fill="#FFFFFF">LIVE</text>
        <rect x="1068" y="34" width="76" height="30" rx="8" fill="#374151"/>
        <text x="1106" y="55" text-anchor="middle" font-family="sans-serif" font-weight="700" font-size="15" fill="#FFFFFF">1.4K</text>
        <text x="90" y="56" font-family="sans-serif" font-weight="700" font-size="18" fill="#FFFFFF">@mirror.studio</text>"""
    ))

    # 3. TikTok For You HUD
    items.append((
        "social-03", "TikTok For You HUD", "#00F2EA", "Short Video",
        "Sleek TikTok dark overlay with cyan-magenta split accent, music disc, and right-rail icons.",
        "",
        f"""
        <path d="{rect_cutout(62, 62, 1020, 770, 18)}" fill="#09090B" fill-opacity="0.86" fill-rule="evenodd"/>
        {inner_stroke_rect(62, 62, 1020, 770, 18, "#00F2EA", 4)}
        <text x="600" y="42" text-anchor="middle" font-family="sans-serif" font-weight="700" font-size="20" fill="#FFFFFF">Following  |  For You</text>
        <rect x="598" y="48" width="84" height="4" rx="2" fill="#FFFFFF"/>
        <!-- Right side TikTok rail -->
        <circle cx="1140" cy="360" r="26" fill="#FF0050" stroke="#FFFFFF" stroke-width="3"/>
        <circle cx="1140" cy="450" r="20" fill="#27272A"/><text x="1140" y="457" text-anchor="middle" font-size="20" fill="#FF0050">♥</text>
        <circle cx="1140" cy="530" r="20" fill="#27272A"/><text x="1140" y="537" text-anchor="middle" font-size="18" fill="#FFFFFF">💬</text>
        <circle cx="1140" cy="610" r="20" fill="#27272A"/><text x="1140" y="617" text-anchor="middle" font-size="18" fill="#FACC15">★</text>
        <circle cx="1140" cy="705" r="26" fill="#18181B" stroke="#00F2EA" stroke-width="4"/>
        <text x="80" y="872" font-family="sans-serif" font-weight="700" font-size="18" fill="#FFFFFF">@mirrorstudio · ♪ Original Sound - Studio Vibes</text>"""
    ))

    # 4. YouTube Studio Player
    items.append((
        "social-04", "YouTube Video Player", "#FF0000", "Video Player",
        "Authentic YouTube player chrome with crimson scrub bar, HD badge, and Subscribe button.",
        "",
        f"""
        <path d="{rect_cutout(68, 66, 1064, 740, 12)}" fill="#0F0F0F" fill-rule="evenodd"/>
        <rect x="74" y="14" width="52" height="36" rx="10" fill="#FF0000"/>
        <polygon points="94,23 94,41 110,32" fill="#FFFFFF"/>
        <text x="142" y="40" font-family="sans-serif" font-weight="800" font-size="22" fill="#FFFFFF">YouTube Studio</text>
        <rect x="970" y="14" width="160" height="36" rx="18" fill="#FFFFFF"/>
        <text x="1050" y="38" text-anchor="middle" font-family="sans-serif" font-weight="800" font-size="15" fill="#0F0F0F">SUBSCRIBE</text>
        <!-- Scrubber bar at bottom -->
        <rect x="68" y="824" width="1064" height="6" rx="3" fill="#3F3F46"/>
        <rect x="68" y="824" width="740" height="6" rx="3" fill="#FF0000"/>
        <circle cx="808" cy="827" r="10" fill="#FF0000"/>
        <polygon points="80,846 80,874 104,860" fill="#FFFFFF"/>
        <text x="128" y="867" font-family="monospace" font-size="16" fill="#E4E4E7">04:12 / 06:00</text>
        <rect x="1066" y="844" width="64" height="28" rx="6" fill="#27272A" stroke="#52525B" stroke-width="1.5"/>
        <text x="1098" y="864" text-anchor="middle" font-family="sans-serif" font-weight="800" font-size="14" fill="#FFFFFF">4K</text>"""
    ))

    # 5. X / Twitter Post Card
    items.append((
        "social-05", "X / Social Post Card", "#1D9BF0", "Microblog",
        "Crisp dark social post card with verified blue badge, handle, and reply-repost-like metrics.",
        "",
        f"""
        <path d="{rect_cutout(78, 86, 1044, 720, 20)}" fill="#000000" fill-rule="evenodd"/>
        {inner_stroke_rect(78, 86, 1044, 720, 20, "#2F3336", 3)}
        <circle cx="110" cy="44" r="22" fill="#1D9BF0"/>
        <text x="144" y="42" font-family="sans-serif" font-weight="800" font-size="20" fill="#FFFFFF">Mirror Studio</text>
        <circle cx="288" cy="36" r="10" fill="#1D9BF0"/>
        <text x="288" y="40" text-anchor="middle" font-family="sans-serif" font-weight="900" font-size="12" fill="#FFFFFF">✓</text>
        <text x="144" y="64" font-family="sans-serif" font-size="15" fill="#71767B">@mirrorstudio · Just now</text>
        <text x="1100" y="50" text-anchor="end" font-family="sans-serif" font-weight="900" font-size="24" fill="#FFFFFF">𝕏</text>
        <text x="140" y="858" font-family="sans-serif" font-size="18" fill="#71767B">💬 428      ↻ 1.9K      ♥ 18.2K      📊 94K</text>"""
    ))

    # 6. Snapchat Snap Bar
    items.append((
        "social-06", "Snapchat Snap Bar", "#FFFC00", "Snap Story",
        "Iconic bright yellow Snapchat border with streak badge and classic translucent caption bar.",
        "",
        f"""
        <path d="{rect_cutout(68, 64, 1064, 772, 28)}" fill="#FFFC00" fill-rule="evenodd"/>
        {inner_stroke_rect(68, 64, 1064, 772, 28, "#111111", 5)}
        <rect x="86" y="16" width="170" height="36" rx="18" fill="#111111"/>
        <text x="171" y="40" text-anchor="middle" font-family="sans-serif" font-weight="800" font-size="16" fill="#FFFC00">🔥 365 STREAK</text>
        <rect x="930" y="16" width="184" height="36" rx="18" fill="#FFFFFF" stroke="#111111" stroke-width="3"/>
        <text x="1022" y="40" text-anchor="middle" font-family="sans-serif" font-weight="800" font-size="16" fill="#111111">SNAP · 2s</text>
        <rect x="0" y="726" width="1200" height="58" fill="#111111" opacity="0.0"/>
        <text x="600" y="876" text-anchor="middle" font-family="sans-serif" font-weight="900" font-size="22" fill="#111111">Feeling Iconic Today ✨</text>"""
    ))

    # 7. Pinterest Aesthetic Pin
    items.append((
        "social-07", "Pinterest Aesthetic Pin", "#E60023", "Moodboard Pin",
        "Warm editorial Pinterest card topped with a bold crimson Save pill and board tag.",
        "",
        f"""
        <path d="{rect_cutout(76, 82, 1048, 734, 28)}" fill="#FAF8F5" fill-rule="evenodd"/>
        {inner_stroke_rect(76, 82, 1048, 734, 28, "#E5E0D8", 3)}
        <rect x="984" y="20" width="136" height="44" rx="22" fill="#E60023"/>
        <text x="1052" y="49" text-anchor="middle" font-family="sans-serif" font-weight="800" font-size="18" fill="#FFFFFF">Save</text>
        <text x="86" y="50" font-family="sans-serif" font-weight="800" font-size="22" fill="#111827">📌 Mirror Aesthetic Board</text>
        <text x="86" y="864" font-family="sans-serif" font-weight="600" font-size="18" fill="#4B5563">Saved to: Studio Inspiration · 14.2k pins</text>"""
    ))

    # 8. Twitch Streamer Overlay
    items.append((
        "social-08", "Twitch Streamer HUD", "#9146FF", "Live Stream",
        "Electric Twitch-purple gaming webcam overlay with LIVE badge, viewer count, and stream alerts.",
        "",
        f"""
        <path d="{octagon_cutout(74, 68, 1052, 764, 34)}" fill="#18181B" fill-opacity="0.9" fill-rule="evenodd"/>
        <path d="M108 68 H1092 L1126 102 V798 L1092 832 H108 L74 798 V102 Z" stroke="#9146FF" stroke-width="8" fill="none"/>
        <rect x="88" y="18" width="90" height="34" rx="8" fill="#EB0400"/>
        <text x="133" y="41" text-anchor="middle" font-family="sans-serif" font-weight="900" font-size="16" fill="#FFFFFF">● LIVE</text>
        <rect x="192" y="18" width="170" height="34" rx="8" fill="#27272A" stroke="#9146FF" stroke-width="2"/>
        <text x="277" y="41" text-anchor="middle" font-family="monospace" font-weight="700" font-size="15" fill="#E9D5FF">👁 4,820 VIEWERS</text>
        <text x="1112" y="874" text-anchor="end" font-family="monospace" font-weight="700" font-size="17" fill="#C4B5FD">NEW SUB: @PIXEL_FAN ★</text>"""
    ))

    # 9. LinkedIn Spotlight
    items.append((
        "social-09", "LinkedIn Spotlight", "#0A66C2", "Creator Pro",
        "Clean LinkedIn creator portrait frame with #OpenToCreate ring accent and engagement bar.",
        "",
        f"""
        <path d="{rect_cutout(78, 86, 1044, 728, 16)}" fill="#FFFFFF" fill-rule="evenodd"/>
        {inner_stroke_rect(78, 86, 1044, 728, 16, "#D1D5DB", 2)}
        <rect x="78" y="20" width="44" height="44" rx="8" fill="#0A66C2"/>
        <text x="100" y="51" text-anchor="middle" font-family="sans-serif" font-weight="900" font-size="26" fill="#FFFFFF">in</text>
        <text x="138" y="42" font-family="sans-serif" font-weight="700" font-size="20" fill="#111827">Creator Spotlight</text>
        <text x="138" y="64" font-family="sans-serif" font-size="14" fill="#6B7280">Creative Technologist · 1st</text>
        <rect x="920" y="24" width="202" height="36" rx="18" fill="#057642"/>
        <text x="1021" y="48" text-anchor="middle" font-family="sans-serif" font-weight="700" font-size="14" fill="#FFFFFF">#OPENTOCREATE</text>
        <text x="600" y="862" text-anchor="middle" font-family="sans-serif" font-weight="600" font-size="18" fill="#4B5563">👍 Like   👏 Celebrate   💡 Insightful   ↗ Share</text>"""
    ))

    # 10. Threads Minimal Post
    items.append((
        "social-10", "Threads Minimal Post", "#101010", "Threads",
        "Minimalist monochrome Threads post border with vertical thread line and clean icons.",
        "",
        f"""
        <path d="{rect_cutout(86, 82, 1028, 736, 24)}" fill="#101010" fill-rule="evenodd"/>
        {inner_stroke_rect(86, 82, 1028, 736, 24, "#2E2E2E", 3)}
        <text x="600" y="48" text-anchor="middle" font-family="sans-serif" font-weight="800" font-size="26" fill="#FFFFFF">@</text>
        <text x="92" y="50" font-family="sans-serif" font-weight="700" font-size="18" fill="#F4F4F5">mirror.studio</text>
        <line x1="44" y1="90" x2="44" y2="810" stroke="#3F3F46" stroke-width="4" stroke-linecap="round"/>
        <text x="92" y="864" font-family="sans-serif" font-size="18" fill="#A1A1AA">♡ 2.1K   💬 184   ↻ 312   ✈ Share</text>"""
    ))

    # 11. BeReal Dual-Snap
    items.append((
        "social-11", "BeReal Snapshot", "#18181B", "BeReal",
        "Bold matte-black BeReal snapshot frame with timestamp badge and RealMoji corner pill.",
        "",
        f"""
        <path d="{rect_cutout(68, 76, 1064, 748, 28)}" fill="#09090B" fill-rule="evenodd"/>
        {inner_stroke_rect(68, 76, 1064, 748, 28, "#27272A", 3)}
        <text x="600" y="48" text-anchor="middle" font-family="sans-serif" font-weight="900" font-size="26" fill="#FFFFFF">BeReal.</text>
        <rect x="86" y="20" width="134" height="36" rx="18" fill="#27272A"/>
        <text x="153" y="44" text-anchor="middle" font-family="monospace" font-weight="700" font-size="14" fill="#FFFFFF">00:42 LEFT</text>
        <text x="600" y="868" text-anchor="middle" font-family="sans-serif" font-weight="600" font-size="17" fill="#A1A1AA">Posted on time · Front &amp; Studio Cam</text>"""
    ))

    # 12. Reels & Shorts Audio Wave
    bars = []
    heights = [16, 28, 38, 22, 42, 30, 18, 34, 24]
    for idx, bh in enumerate(heights):
        bx = 440 + idx * 38
        by = 856 - bh // 2
        bars.append(f'<rect x="{bx}" y="{by}" width="14" height="{bh}" rx="7" fill="url(#reelGrad)"/>')
    items.append((
        "social-12", "Reels & Shorts Wave", "#F97316", "Reels Audio",
        "Vibrant sunset-magenta Reels & Shorts frame featuring bottom audio waveform equalizer bars.",
        """
        <linearGradient id="reelGrad" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stop-color="#F97316"/><stop offset="50%" stop-color="#EC4899"/><stop offset="100%" stop-color="#8B5CF6"/>
        </linearGradient>""",
        f"""
        <path d="{rect_cutout(70, 66, 1060, 748, 28)}" fill="#14111A" fill-opacity="0.88" fill-rule="evenodd"/>
        {inner_stroke_rect(70, 66, 1060, 748, 28, "url(#reelGrad)", 7)}
        <rect x="515" y="18" width="170" height="34" rx="17" fill="url(#reelGrad)"/>
        <text x="600" y="41" text-anchor="middle" font-family="sans-serif" font-weight="800" font-size="15" fill="#FFFFFF">REELS · TRENDING</text>
        {''.join(bars)}"""
    ))

    return [{"cat": "social", "catLabel": "Social Media", "id": a, "name": b, "accent": c, "tag": d, "desc": e, "defs": f, "body": g} for a, b, c, d, e, f, g in items]


def main() -> None:
    all_frames = (
        make_social_frames()
        + make_classic_frames()
        + make_luxury_frames()
        + make_modern_frames()
        + make_floral_frames()
        + make_vintage_frames()
        + make_royal_frames()
        + make_neon_frames()
        + make_pastel_frames()
        + make_festive_frames()
        + make_artistic_frames()
        + make_anime_frames()
        + make_cartoon_frames()
        + make_tvshows_frames()
        + make_marvel_frames()
    )
    assert len(all_frames) == 153, f"Expected 153 frames, got {len(all_frames)}"

    metadata: list[dict[str, str]] = []

    for frame in all_frames:
        cat = frame["cat"]
        fid = frame["id"]
        cat_dir = PUBLIC_FRAMES / cat
        cat_dir.mkdir(parents=True, exist_ok=True)

        asset_file = cat_dir / f"{fid}.svg"
        thumb_file = cat_dir / f"{fid}-thumb.svg"

        asset_svg = wrap_svg(frame["defs"], frame["body"], is_thumb=False)
        thumb_svg = wrap_svg(frame["defs"], frame["body"], is_thumb=True)

        asset_file.write_text(asset_svg, encoding="utf-8")
        thumb_file.write_text(thumb_svg, encoding="utf-8")

        metadata.append(
            {
                "id": fid,
                "name": frame["name"],
                "category": cat,
                "categoryLabel": frame["catLabel"],
                "assetPath": f"/frames/{cat}/{fid}.svg",
                "thumbnailPath": f"/frames/{cat}/{fid}-thumb.svg",
                "description": frame["desc"],
                "accentColor": frame["accent"],
                "styleTag": frame["tag"],
            }
        )

    BACKEND_JSON.parent.mkdir(parents=True, exist_ok=True)
    FRONTEND_JSON.parent.mkdir(parents=True, exist_ok=True)

    payload = json.dumps(metadata, indent=2)
    BACKEND_JSON.write_text(payload, encoding="utf-8")
    FRONTEND_JSON.write_text(payload, encoding="utf-8")

    print(f"Generated {len(metadata)} frames and thumbnails across 14 categories.")


if __name__ == "__main__":
    main()
