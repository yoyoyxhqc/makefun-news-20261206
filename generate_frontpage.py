#!/usr/bin/env python3
"""Generate a 1024x1024 classic newspaper front page for Sunday, December 6, 2026."""

from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

# Canvas settings
WIDTH = 1024
HEIGHT = 1024
MARGIN_X = 38
CONTENT_WIDTH = WIDTH - 2 * MARGIN_X

# Classic broadsheet palette
BG_COLOR = (247, 243, 234)         # Warm off-white newsprint (#F7F3EA)
LEAD_TINT = (241, 235, 222)        # Subtle warm paper tint behind lead story
GLANCE_TINT = (239, 233, 219)      # Soft paper tint for AT A GLANCE box
INK_BLACK = (18, 18, 18)           # Deep ink black (#121212)
INK_BODY = (32, 32, 32)            # High-contrast readable body ink (#202020)
INK_MUTED = (72, 67, 60)           # Dateline / footer ink (#48433C)
RULE_DARK = (30, 28, 25)           # Primary broadsheet rules
RULE_MID = (146, 138, 126)         # Column and section dividers
RULE_HAIR = (210, 202, 190)        # Delicate hairline row separators
ACCENT_RED = (176, 24, 24)         # Classic crimson accent for lead story (#B01818)

# Muted editorial cartography palette (for Strait of Hormuz schematic)
MAP_WATER = (213, 223, 226)        # Muted slate-blue newspaper water
MAP_WATER_LINE = (196, 208, 212)   # Subtle bathymetry lines
MAP_LAND = (230, 220, 200)         # Warm parchment landmass
MAP_LAND_SHORE = (214, 201, 178)   # Subtle coastal shading
MAP_COAST = (92, 84, 73)           # Crisp ink coastline
MAP_HATCH = (215, 204, 183)        # Delicate topographic diagonal hatch
MAP_SILHOUETTE = (42, 40, 38)      # Dark charcoal tanker / jet silhouettes
MAP_FLAME = (196, 62, 34)          # Muted editorial orange-crimson flame
MAP_LABEL = (74, 68, 59)           # Subtle cartographic label ink

FONT_DIR = Path("/usr/share/fonts/truetype/dejavu")
SERIF_BOLD = FONT_DIR / "DejaVuSerif-Bold.ttf"
SERIF_REG = FONT_DIR / "DejaVuSerif.ttf"
SANS_BOLD = FONT_DIR / "DejaVuSans-Bold.ttf"
SANS_REG = FONT_DIR / "DejaVuSans.ttf"

# Verified content for Sunday, December 6, 2026 (kept verbatim)
MASTHEAD = "THE WORLD TODAY"
VOLUME_LINE = "Vol. I - No. 6"
DATELINE = "Sunday, December 6, 2026"
EDITION_LINE = "World Edition"

LEAD_HEADLINE = "F-16 GOES DOWN OVER THE STRAIT OF HORMUZ"
LEAD_SUMMARY = (
    "A US F-16 went down over the strait and a drone boat helped rescue the pilot, "
    "who is reported in great shape. Explosions and fires were reported aboard five "
    "oil tankers, and Iran says the strait will remain closed until the US meets its conditions."
)

SECOND_HEADLINE = "FORT HOOD GUNMAN EXECUTED BY FIRING SQUAD"
SECOND_SUMMARY = (
    "Nidal Hasan, the former Army psychiatrist who killed 13 people in 2009, was executed "
    "in Texas, the US military's first firing-squad execution since World War II. "
    "President Trump called it an act of justice."
)

THIRD_HEADLINE = "TRUMP DEFENDS FOREIGN POLICY AT REAGAN LIBRARY"
THIRD_SUMMARY = (
    "Amid electoral setbacks, the president defended his foreign policy in a Reagan Library "
    "speech and named UN Ambassador Mike Waltz as the next White House press secretary."
)

# AT A GLANCE items: (leading number, remaining phrase) -> forms exact key-number statements
AT_A_GLANCE_TITLE = "AT A GLANCE"
AT_A_GLANCE_ITEMS = [
    ("5", "oil tankers reported ablaze in the strait"),
    ("13", "lives lost in the 2009 Fort Hood attack"),
    ("1.5 million", "displaced in Haiti"),
]

BRIEFS_HEADING = "AROUND THE WORLD"
BRIEFS = [
    "Saudi-led coalition downs missile bound for Riyadh",
    "Russian missile attack kills two, injures at least 11 in Kyiv",
    "Kim Jong Un to visit China at Xi Jinping's invitation",
    "Record 1.5 million people displaced in Haiti, UN agency reports",
    "First Ebola vaccine trial doses given, UN health agencies say",
    "Brazil's Lula has cancerous skin lesion removed",
    "Nvidia chief Jensen Huang faces Congress: three big questions",
    "Flu surges across the US, fueled by holiday gatherings",
    "Corgis in Christmas jumpers stroll London for the late Queen",
]

FOOTER_LINE = "All the day's world news, on one page."


@dataclass(frozen=True)
class Rect:
    label: str
    x0: float
    y0: float
    x1: float
    y1: float

    def overlaps(self, other: Rect) -> bool:
        return not (
            self.x1 <= other.x0
            or other.x1 <= self.x0
            or self.y1 <= other.y0
            or other.y1 <= self.y0
        )


class LayoutTracker:
    """Draws text while verifying strict container containment and zero text overlap."""

    def __init__(self, draw: ImageDraw.ImageDraw) -> None:
        self.draw = draw
        self.boxes: list[Rect] = []

    def draw_text_in_box(
        self,
        label: str,
        x: float,
        y: float,
        text: str,
        font: ImageFont.FreeTypeFont,
        fill: tuple[int, int, int],
        container: tuple[float, float, float, float],
    ) -> Rect:
        self.draw.text((x, y), text, font=font, fill=fill)
        x0, y0, x1, y1 = self.draw.textbbox((x, y), text, font=font)
        cx0, cy0, cx1, cy1 = container
        eps = 0.5
        if x0 < cx0 - eps or y0 < cy0 - eps or x1 > cx1 + eps or y1 > cy1 + eps:
            raise ValueError(
                f"Text {label!r} ({text!r}) bbox {(x0, y0, x1, y1)} "
                f"overflows container {container}"
            )
        rect = Rect(label=label, x0=x0, y0=y0, x1=x1, y1=y1)
        self.boxes.append(rect)
        return rect

    def verify_no_overlaps(self) -> None:
        n = len(self.boxes)
        for i in range(n):
            for j in range(i + 1, n):
                if self.boxes[i].overlaps(self.boxes[j]):
                    raise ValueError(
                        f"Overlap detected between {self.boxes[i]} and {self.boxes[j]}"
                    )


def load_font(path: Path, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(path), size=size)


def ink_size(
    draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont
) -> tuple[float, float, float, float]:
    """Return (left_offset, top_offset, width, height) of the rendered ink."""
    x0, y0, x1, y1 = draw.textbbox((0, 0), text, font=font)
    return float(x0), float(y0), float(x1 - x0), float(y1 - y0)


def greedy_wrap(
    draw: ImageDraw.ImageDraw,
    text: str,
    font: ImageFont.FreeTypeFont,
    max_width: float,
) -> list[str]:
    words = text.split()
    lines: list[str] = []
    cur: list[str] = []
    for word in words:
        cand = " ".join(cur + [word])
        _, _, w, _ = ink_size(draw, cand, font)
        if not cur or w <= max_width:
            cur.append(word)
        else:
            lines.append(" ".join(cur))
            cur = [word]
    if cur:
        lines.append(" ".join(cur))
    return lines


def balanced_wrap(
    draw: ImageDraw.ImageDraw,
    text: str,
    font: ImageFont.FreeTypeFont,
    max_width: float,
) -> list[str]:
    """Optimal balanced word wrap minimizing sum of squared slack (no orphan words)."""
    words = text.split()
    n = len(words)
    if n == 0:
        return []

    widths: dict[tuple[int, int], float] = {}
    for i in range(n):
        for j in range(i + 1, n + 1):
            line = " ".join(words[i:j])
            _, _, w, _ = ink_size(draw, line, font)
            widths[(i, j)] = w

    min_lines = len(greedy_wrap(draw, text, font, max_width))

    inf = float("inf")
    dp: list[list[tuple[float, int]]] = [
        [(inf, -1) for _ in range(min_lines + 1)] for _ in range(n + 1)
    ]
    dp[n][0] = (0.0, -1)

    for lines_left in range(1, min_lines + 1):
        for i in range(n - 1, -1, -1):
            best = (inf, -1)
            for j in range(i + 1, n + 1):
                w = widths[(i, j)]
                if w > max_width:
                    break
                sub_cost = dp[j][lines_left - 1][0]
                if sub_cost == inf:
                    continue
                slack = max_width - w
                cost = slack * slack + sub_cost
                if cost < best[0]:
                    best = (cost, j)
            dp[i][lines_left] = best

    if dp[0][min_lines][0] == inf:
        return greedy_wrap(draw, text, font, max_width)

    lines: list[str] = []
    idx = 0
    rem = min_lines
    while idx < n and rem > 0:
        nxt = dp[idx][rem][1]
        lines.append(" ".join(words[idx:nxt]))
        idx = nxt
        rem -= 1
    return lines


def draw_lines_in_box(
    tracker: LayoutTracker,
    label_prefix: str,
    lines: list[str],
    x: float,
    y: float,
    font: ImageFont.FreeTypeFont,
    fill: tuple[int, int, int],
    line_step: int,
    container: tuple[float, float, float, float],
) -> int:
    """Draw pre-wrapped lines and return the bottom ink y-coordinate."""
    bottom_y = int(round(y))
    cursor_y = y
    for i, line in enumerate(lines):
        rect = tracker.draw_text_in_box(
            f"{label_prefix}[{i}]", x, cursor_y, line, font, fill, container
        )
        bottom_y = int(round(rect.y1))
        cursor_y += line_step
    return bottom_y


def draw_centered_ink(
    tracker: LayoutTracker,
    label: str,
    text: str,
    font: ImageFont.FreeTypeFont,
    fill: tuple[int, int, int],
    band_y0: float,
    band_y1: float,
    x_min: float = MARGIN_X,
    x_max: float = WIDTH - MARGIN_X,
) -> Rect:
    """Optically center text both horizontally and vertically inside [band_y0, band_y1]."""
    lox, loy, w, h = ink_size(tracker.draw, text, font)
    draw_x = (x_min + x_max - w) / 2.0 - lox
    draw_y = (band_y0 + band_y1 - h) / 2.0 - loy
    return tracker.draw_text_in_box(
        label, draw_x, draw_y, text, font, fill, (x_min, band_y0, x_max, band_y1)
    )


def draw_aligned_ink(
    tracker: LayoutTracker,
    label: str,
    text: str,
    font: ImageFont.FreeTypeFont,
    fill: tuple[int, int, int],
    band_y0: float,
    band_y1: float,
    x_min: float,
    x_max: float,
    align: str,
) -> Rect:
    """Optically center text vertically and left/right align horizontally."""
    lox, loy, w, h = ink_size(tracker.draw, text, font)
    if align == "left":
        draw_x = x_min - lox
    elif align == "right":
        draw_x = x_max - w - lox
    else:
        draw_x = (x_min + x_max - w) / 2.0 - lox
    draw_y = (band_y0 + band_y1 - h) / 2.0 - loy
    return tracker.draw_text_in_box(
        label, draw_x, draw_y, text, font, fill, (x_min - 1, band_y0, x_max + 1, band_y1)
    )


def fit_single_line_size(
    draw: ImageDraw.ImageDraw,
    items: list[str],
    font_path: Path,
    max_width: float,
    min_size: int = 15,
    max_size: int = 20,
) -> int:
    """Return the largest integer font size where every item fits cleanly on one line."""
    for size in range(max_size, min_size - 1, -1):
        font = load_font(font_path, size)
        if all(ink_size(draw, item, font)[2] <= max_width for item in items):
            return size
    raise ValueError(f"Could not fit all briefs on one line even at {min_size}px")


def _draw_tanker(
    d: ImageDraw.ImageDraw, cx: float, cy: float, scale: float, angle_deg: float, aflame: bool = True
) -> None:
    """Draw a tiny stylized oil tanker silhouette with an optional muted crimson flame."""
    rad = math.radians(angle_deg)
    ca, sa = math.cos(rad), math.sin(rad)

    def rot(px: float, py: float) -> tuple[float, float]:
        rx = px * ca - py * sa
        ry = px * sa + py * ca
        return (cx + rx * scale, cy + ry * scale)

    # Low tanker hull
    hull = [rot(-7.5, -1.6), rot(5.5, -1.6), rot(8.0, 0.0), rot(5.5, 1.8), rot(-7.5, 1.8)]
    d.polygon(hull, fill=MAP_SILHOUETTE)
    # Aft bridge superstructure
    bridge = [rot(-6.2, -1.6), rot(-3.2, -1.6), rot(-3.2, -4.0), rot(-6.2, -4.0)]
    d.polygon(bridge, fill=MAP_SILHOUETTE)

    if aflame:
        # Tasteful editorial fire/smoke plume rising slightly from midships
        flame_outer = [
            rot(-1.0, -1.5),
            rot(0.5, -5.8),
            rot(2.0, -3.5),
            rot(3.0, -6.5),
            rot(3.8, -1.5),
        ]
        d.polygon(flame_outer, fill=MAP_FLAME)
        # Subtle dark smoke wisp
        d.ellipse(
            [
                cx + 1.5 * scale - 2.0 * scale,
                cy - 8.2 * scale - 1.5 * scale,
                cx + 1.5 * scale + 2.5 * scale,
                cy - 8.2 * scale + 1.5 * scale,
            ],
            fill=(118, 108, 98),
        )


def _draw_f16_jet(
    d: ImageDraw.ImageDraw, cx: float, cy: float, scale: float, angle_deg: float
) -> None:
    """Draw a clean stylized F-16 fighter jet silhouette pointing along angle_deg."""
    rad = math.radians(angle_deg)
    ca, sa = math.cos(rad), math.sin(rad)

    def rot(px: float, py: float) -> tuple[float, float]:
        rx = px * ca - py * sa
        ry = px * sa + py * ca
        return (cx + rx * scale, cy + ry * scale)

    # Sleek F-16 top-down silhouette: pointed nose, cropped delta wings, horizontal stabilizers
    pts = [
        rot(12.0, 0.0),    # Nose cone
        rot(5.0, -1.6),    # Forward fuselage left
        rot(2.5, -2.0),    # Wing root leading
        rot(-3.5, -9.0),   # Left wingtip leading
        rot(-5.8, -9.0),   # Left wingtip trailing
        rot(-4.8, -2.2),   # Wing root trailing
        rot(-8.2, -2.0),   # Tailplane leading
        rot(-10.5, -5.0),  # Left stabilizer tip
        rot(-11.8, -4.6),  # Left stabilizer back
        rot(-10.2, -1.2),  # Exhaust nozzle left
        rot(-11.4, 0.0),   # Afterburner center
        rot(-10.2, 1.2),   # Exhaust nozzle right
        rot(-11.8, 4.6),   # Right stabilizer back
        rot(-10.5, 5.0),   # Right stabilizer tip
        rot(-8.2, 2.0),    # Tailplane leading
        rot(-4.8, 2.2),    # Right wing root trailing
        rot(-5.8, 9.0),    # Right wingtip trailing
        rot(-3.5, 9.0),    # Right wingtip leading
        rot(2.5, 2.0),     # Right wing root leading
        rot(5.0, 1.6),     # Forward fuselage right
    ]
    d.polygon(pts, fill=MAP_SILHOUETTE)


def render_strait_map(width: int, height: int) -> Image.Image:
    """Render a 3x-supersampled editorial schematic of the Strait of Hormuz."""
    ss = 3
    W, H = width * ss, height * ss
    canvas = Image.new("RGB", (W, H), MAP_WATER)
    d = ImageDraw.Draw(canvas)

    # Subtle horizontal water lines for classic newspaper print texture
    for wy in range(10 * ss, H, 10 * ss):
        d.line([(0, wy), (W, wy)], fill=MAP_WATER_LINE, width=ss)

    # Top landmass: Iran coastline sweeping down to form the northern wall of the strait
    iran_poly = [
        (0, 0),
        (W, 0),
        (W, int(H * 0.44)),
        (int(W * 0.87), int(H * 0.42)),
        (int(W * 0.74), int(H * 0.34)),
        (int(W * 0.62), int(H * 0.27)),
        (int(W * 0.50), int(H * 0.26)),
        (int(W * 0.39), int(H * 0.32)),
        (int(W * 0.27), int(H * 0.39)),
        (int(W * 0.14), int(H * 0.37)),
        (0, int(H * 0.32)),
    ]

    # Small island (Qeshm-like) tucked off northern shore for geographical authenticity
    qeshm_poly = [
        (int(W * 0.36), int(H * 0.37)),
        (int(W * 0.47), int(H * 0.31)),
        (int(W * 0.49), int(H * 0.34)),
        (int(W * 0.38), int(H * 0.41)),
    ]

    # Bottom landmass: Musandam Peninsula (Oman / UAE) jutting north into the strait
    oman_poly = [
        (0, H),
        (0, int(H * 0.78)),
        (int(W * 0.14), int(H * 0.82)),
        (int(W * 0.29), int(H * 0.76)),
        (int(W * 0.41), int(H * 0.66)),
        (int(W * 0.49), int(H * 0.53)),
        (int(W * 0.54), int(H * 0.49)),  # Tip of Musandam peninsula
        (int(W * 0.59), int(H * 0.54)),
        (int(W * 0.61), int(H * 0.68)),
        (int(W * 0.67), int(H * 0.82)),
        (int(W * 0.76), H),
    ]

    # Subtle coastal shadow offset under landmasses
    for poly in (iran_poly, oman_poly, qeshm_poly):
        shifted = [(px, py + 2 * ss) for px, py in poly]
        d.polygon(shifted, fill=MAP_WATER_LINE)

    # Fill landmasses
    for poly in (iran_poly, oman_poly, qeshm_poly):
        d.polygon(poly, fill=MAP_LAND)

    # Delicate diagonal topographic hatch clipped via mask onto land
    land_mask = Image.new("L", (W, H), 0)
    md = ImageDraw.Draw(land_mask)
    for poly in (iran_poly, oman_poly, qeshm_poly):
        md.polygon(poly, fill=255)

    hatch_layer = Image.new("RGB", (W, H), MAP_LAND)
    hd = ImageDraw.Draw(hatch_layer)
    step = 9 * ss
    for offset in range(-H, W + H, step):
        hd.line([(offset, 0), (offset - H, H)], fill=MAP_HATCH, width=ss)
    canvas.paste(hatch_layer, (0, 0), land_mask)

    # Crisp coastline outlines
    for poly in (iran_poly, oman_poly, qeshm_poly):
        d.line(poly + [poly[0]], fill=MAP_COAST, width=int(1.6 * ss), joint="curve")

    # Subtle dashed shipping channel centerline through the strait
    channel_pts = [
        (int(W * 0.06), int(H * 0.63)),
        (int(W * 0.22), int(H * 0.60)),
        (int(W * 0.37), int(H * 0.53)),
        (int(W * 0.52), int(H * 0.41)),
        (int(W * 0.68), int(H * 0.49)),
        (int(W * 0.84), int(H * 0.62)),
        (int(W * 0.96), int(H * 0.70)),
    ]
    for i in range(len(channel_pts) - 1):
        x0, y0 = channel_pts[i]
        x1, y1 = channel_pts[i + 1]
        dist = math.hypot(x1 - x0, y1 - y0)
        segs = max(2, int(dist / (7 * ss)))
        for s in range(0, segs, 2):
            t0 = s / segs
            t1 = min(1.0, (s + 0.55) / segs)
            d.line(
                [
                    (x0 + (x1 - x0) * t0, y0 + (y1 - y0) * t0),
                    (x0 + (x1 - x0) * t1, y0 + (y1 - y0) * t1),
                ],
                fill=(136, 152, 160),
                width=ss,
            )

    # 5 oil tanker silhouettes with crimson flame plumes cleanly in open channel water
    tankers = [
        (0.14, 0.63, -5),
        (0.27, 0.59, -12),
        (0.41, 0.52, -20),
        (0.65, 0.50, 22),
        (0.78, 0.61, 24),
    ]
    for tx, ty, ang in tankers:
        _draw_tanker(d, W * tx, H * ty, scale=1.50 * ss, angle_deg=ang, aflame=True)

    # Dashed descent arc & F-16 silhouette over the eastern strait
    arc_pts = [
        (W * 0.72, H * 0.16),
        (W * 0.77, H * 0.24),
        (W * 0.82, H * 0.34),
        (W * 0.86, H * 0.45),
    ]
    for i in range(len(arc_pts) - 1):
        x0, y0 = arc_pts[i]
        x1, y1 = arc_pts[i + 1]
        for s in range(0, 4, 2):
            t0, t1 = s / 4.0, (s + 0.55) / 4.0
            d.line(
                [
                    (x0 + (x1 - x0) * t0, y0 + (y1 - y0) * t0),
                    (x0 + (x1 - x0) * t1, y0 + (y1 - y0) * t1),
                ],
                fill=ACCENT_RED,
                width=int(1.2 * ss),
            )

    # Crimson impact / splashdown marker ring
    ix, iy = W * 0.87, H * 0.48
    r_out = 5.5 * ss
    d.ellipse([ix - r_out, iy - r_out, ix + r_out, iy + r_out], outline=ACCENT_RED, width=int(1.4 * ss))
    r_in = 2.0 * ss
    d.ellipse([ix - r_in, iy - r_in, ix + r_in, iy + r_in], fill=ACCENT_RED)

    # F-16 jet silhouette along the upper portion of the track
    _draw_f16_jet(d, W * 0.79, H * 0.28, scale=1.50 * ss, angle_deg=56)

    # Minimal compass rose (north needle) in bottom-right water
    nx, ny = W * 0.935, H * 0.85
    d.polygon(
        [(nx, ny - 7 * ss), (nx - 3 * ss, ny + 4 * ss), (nx, ny + 1 * ss)],
        fill=MAP_COAST,
    )
    d.polygon(
        [(nx, ny - 7 * ss), (nx + 3 * ss, ny + 4 * ss), (nx, ny + 1 * ss)],
        fill=MAP_LAND,
        outline=MAP_COAST,
    )

    # Downsample cleanly for razor-sharp anti-aliased lines and silhouettes
    return canvas.resize((width, height), Image.Resampling.LANCZOS)


def render_frontpage(output_path: Path) -> dict[str, object]:
    img = Image.new("RGB", (WIDTH, HEIGHT), BG_COLOR)
    draw = ImageDraw.Draw(img)
    tracker = LayoutTracker(draw)

    # Typography hierarchy (all headline & story sizes preserved at full crispness)
    f_masthead = load_font(SERIF_BOLD, 56)
    f_dateline = load_font(SERIF_REG, 16)
    f_dateline_side = load_font(SERIF_REG, 14)
    f_kicker = load_font(SANS_BOLD, 13)
    f_lead_head = load_font(SERIF_BOLD, 43)
    f_lead_body = load_font(SERIF_REG, 18)
    f_sec_head = load_font(SERIF_BOLD, 22)
    f_sec_body = load_font(SERIF_REG, 16)
    f_glance_head = load_font(SANS_BOLD, 12)
    f_glance_num = load_font(SERIF_BOLD, 26)
    f_glance_num_wide = load_font(SERIF_BOLD, 21)
    f_glance_text = load_font(SERIF_REG, 15)
    f_briefs_head = load_font(SERIF_BOLD, 19)
    f_footer = load_font(SERIF_REG, 16)
    f_map_label = load_font(SANS_BOLD, 10)
    f_map_caption = load_font(SANS_BOLD, 10)

    # --- 1. STRENGTHENED MASTHEAD & DATELINE BAND ---
    y = 20
    draw.line([(MARGIN_X, y), (WIDTH - MARGIN_X, y)], fill=RULE_DARK, width=3)
    y += 5
    draw.line([(MARGIN_X, y), (WIDTH - MARGIN_X, y)], fill=RULE_DARK, width=1)

    masthead_top = y + 5
    masthead_bottom = masthead_top + 56
    draw_centered_ink(
        tracker, "masthead", MASTHEAD, f_masthead, INK_BLACK, masthead_top, masthead_bottom
    )

    y = masthead_bottom + 5
    draw.line([(MARGIN_X, y), (WIDTH - MARGIN_X, y)], fill=RULE_MID, width=1)

    dateline_top = y + 2
    dateline_bottom = dateline_top + 25
    # Left: volume/edition; Center: date; Right: edition label
    vol_rect = draw_aligned_ink(
        tracker, "volume_line", VOLUME_LINE, f_dateline_side, INK_MUTED,
        dateline_top, dateline_bottom, MARGIN_X + 2, WIDTH * 0.33, align="left"
    )
    date_rect = draw_centered_ink(
        tracker, "dateline", DATELINE, f_dateline, INK_BLACK,
        dateline_top, dateline_bottom, WIDTH * 0.30, WIDTH * 0.70
    )
    ed_rect = draw_aligned_ink(
        tracker, "edition_line", EDITION_LINE, f_dateline_side, INK_MUTED,
        dateline_top, dateline_bottom, WIDTH * 0.67, WIDTH - MARGIN_X - 2, align="right"
    )

    # Subtle classic newspaper diamond ornaments flanking the date
    mid_dl_y = (dateline_top + dateline_bottom) / 2.0
    for dx in (
        (vol_rect.x1 + date_rect.x0) / 2.0,
        (date_rect.x1 + ed_rect.x0) / 2.0,
    ):
        draw.polygon(
            [(dx, mid_dl_y - 3), (dx + 3, mid_dl_y), (dx, mid_dl_y + 3), (dx - 3, mid_dl_y)],
            fill=RULE_MID,
        )

    y = dateline_bottom + 3
    draw.line([(MARGIN_X, y), (WIDTH - MARGIN_X, y)], fill=RULE_DARK, width=2)
    y += 4
    draw.line([(MARGIN_X, y), (WIDTH - MARGIN_X, y)], fill=RULE_DARK, width=1)
    y += 12

    # --- 2. LEAD STORY (FULL-WIDTH HEADLINE + SUMMARY & SCHEMATIC MAP) ---
    lead_box_top = y
    pad_left = 16
    pad_right = 14
    pad_top = 10
    pad_bottom = 12
    lead_text_x = MARGIN_X + 6 + pad_left
    lead_full_w = (WIDTH - MARGIN_X - pad_right) - lead_text_x

    # Split lower band: summary left, Strait of Hormuz schematic right
    map_w = 326
    map_gap = 18
    summary_w = lead_full_w - map_w - map_gap

    lead_head_lines = balanced_wrap(draw, LEAD_HEADLINE, f_lead_head, lead_full_w)
    lead_body_lines = greedy_wrap(draw, LEAD_SUMMARY, f_lead_body, summary_w)

    lead_head_step = 48
    lead_body_step = 24

    # Measure exact y-coordinates using true ink bboxes (no height guessing)
    kicker_x0, kicker_y0_off, kicker_x1_off, kicker_y1_off = draw.textbbox((0, 0), "LEAD STORY", font=f_kicker)
    kicker_draw_y = lead_box_top + pad_top - kicker_y0_off
    kicker_ink_y1 = kicker_draw_y + kicker_y1_off

    hl_start_y = int(round(kicker_ink_y1)) + 7
    hl_last_bbox = draw.textbbox(
        (lead_text_x, hl_start_y + (len(lead_head_lines) - 1) * lead_head_step),
        lead_head_lines[-1],
        font=f_lead_head,
    )
    hl_exact_bottom = int(round(hl_last_bbox[3]))

    lower_y0 = hl_exact_bottom + 12
    sum_last_bbox = draw.textbbox(
        (lead_text_x, lower_y0 + (len(lead_body_lines) - 1) * lead_body_step),
        lead_body_lines[-1],
        font=f_lead_body,
    )
    sum_exact_bottom = int(round(sum_last_bbox[3]))

    # Align map top optically with the first summary line's ascender and match summary bottom
    sum_first_bbox = draw.textbbox((lead_text_x, lower_y0), lead_body_lines[0], font=f_lead_body)
    map_y0 = int(round(sum_first_bbox[1]))
    caption_h = 18
    map_panel_bottom = max(sum_exact_bottom, map_y0 + 114)
    map_img_h = map_panel_bottom - map_y0 - caption_h

    lead_box_bottom = max(sum_exact_bottom, map_panel_bottom) + pad_bottom

    # Subtle newsprint tint card + bold crimson accent bar on left
    draw.rectangle(
        [(MARGIN_X, lead_box_top), (WIDTH - MARGIN_X, lead_box_bottom)],
        fill=LEAD_TINT,
    )
    draw.rectangle(
        [(MARGIN_X, lead_box_top), (MARGIN_X + 6, lead_box_bottom)],
        fill=ACCENT_RED,
    )

    lead_container = (lead_text_x - 2, lead_box_top, WIDTH - MARGIN_X - pad_right + 2, lead_box_bottom)

    # Red kicker + flanking red rule
    kicker_rect = tracker.draw_text_in_box(
        "lead_kicker", lead_text_x, kicker_draw_y, "LEAD STORY", f_kicker, ACCENT_RED, lead_container
    )
    kicker_mid_y = int(round((kicker_rect.y0 + kicker_rect.y1) / 2))
    draw.line(
        [(int(kicker_rect.x1) + 10, kicker_mid_y), (WIDTH - MARGIN_X - pad_right, kicker_mid_y)],
        fill=ACCENT_RED,
        width=1,
    )

    # Full-width balanced 43px Lead Headline
    hl_bottom = draw_lines_in_box(
        tracker,
        "lead_headline",
        lead_head_lines,
        lead_text_x,
        hl_start_y,
        f_lead_head,
        INK_BLACK,
        lead_head_step,
        lead_container,
    )

    # Lower band: Lead Summary on left, Strait of Hormuz map panel on right
    summary_container = (lead_text_x - 2, lower_y0 - 2, lead_text_x + summary_w + 2, lead_box_bottom)
    sum_bottom = draw_lines_in_box(
        tracker,
        "lead_summary",
        lead_body_lines,
        lead_text_x,
        lower_y0,
        f_lead_body,
        INK_BODY,
        lead_body_step,
        summary_container,
    )

    # Paste supersampled Strait of Hormuz schematic map
    map_x0 = lead_text_x + summary_w + map_gap
    map_x1 = map_x0 + map_w

    strait_img = render_strait_map(map_w, map_img_h)
    img.paste(strait_img, (map_x0, map_y0))

    # Crisp cartographic labels drawn at 1x over map (verified by tracker)
    map_inner = (map_x0 + 2, map_y0 + 2, map_x1 - 2, map_y0 + map_img_h - 2)
    tracker.draw_text_in_box(
        "map_iran", map_x0 + 16, map_y0 + 10, "IRAN", f_map_label, MAP_LABEL, map_inner
    )
    tracker.draw_text_in_box(
        "map_oman", map_x0 + 148, map_y0 + map_img_h - 20, "OMAN", f_map_label, MAP_LABEL, map_inner
    )
    n_lox, _, n_w, _ = ink_size(draw, "N", f_map_label)
    n_center_x = map_x0 + map_w * 0.935 - n_w / 2.0 - n_lox
    tracker.draw_text_in_box(
        "map_north", n_center_x, map_y0 + map_img_h - 33, "N", f_map_label, MAP_COAST, map_inner
    )

    # Map caption strip at bottom of frame
    cap_y0 = map_y0 + map_img_h
    draw.rectangle([(map_x0, cap_y0), (map_x1, map_panel_bottom)], fill=BG_COLOR)
    draw.line([(map_x0, cap_y0), (map_x1, cap_y0)], fill=RULE_MID, width=1)
    draw_centered_ink(
        tracker,
        "map_caption",
        "STRAIT OF HORMUZ  ·  5 TANKERS & F-16",
        f_map_caption,
        INK_MUTED,
        cap_y0 + 1,
        map_panel_bottom - 1,
        map_x0 + 2,
        map_x1 - 2,
    )
    # Thin newspaper border around the entire map panel
    draw.rectangle([(map_x0, map_y0), (map_x1, map_panel_bottom)], outline=RULE_MID, width=1)

    assert sum_bottom <= lead_box_bottom - 4, f"Lead summary overflow: {sum_bottom} > {lead_box_bottom - 4}"
    assert map_panel_bottom <= lead_box_bottom - 4, f"Map panel overflow: {map_panel_bottom} > {lead_box_bottom - 4}"

    y = lead_box_bottom + 12
    draw.line([(MARGIN_X, y), (WIDTH - MARGIN_X, y)], fill=RULE_DARK, width=1)
    y += 12

    # --- 3. SECONDARY STORIES (TWO BALANCED COLUMNS) ---
    col_gap = 34
    col_width = (CONTENT_WIDTH - col_gap) // 2
    left_x = MARGIN_X
    right_x = MARGIN_X + col_width + col_gap
    divider_x = MARGIN_X + col_width + col_gap // 2

    sec_top = y
    sec_head_step = 26
    sec_body_step = 21

    s2_head_lines = balanced_wrap(draw, SECOND_HEADLINE, f_sec_head, col_width)
    s2_body_lines = greedy_wrap(draw, SECOND_SUMMARY, f_sec_body, col_width)

    s3_head_lines = balanced_wrap(draw, THIRD_HEADLINE, f_sec_head, col_width)
    s3_body_lines = greedy_wrap(draw, THIRD_SUMMARY, f_sec_body, col_width)

    left_container = (left_x - 1, sec_top - 1, left_x + col_width + 1, HEIGHT)
    right_container = (right_x - 1, sec_top - 1, right_x + col_width + 1, HEIGHT)

    l_hl_bottom = draw_lines_in_box(
        tracker, "story2_head", s2_head_lines, left_x, sec_top, f_sec_head, INK_BLACK, sec_head_step, left_container
    )
    l_bottom = draw_lines_in_box(
        tracker, "story2_body", s2_body_lines, left_x, l_hl_bottom + 9, f_sec_body, INK_BODY, sec_body_step, left_container
    )

    r_hl_bottom = draw_lines_in_box(
        tracker, "story3_head", s3_head_lines, right_x, sec_top, f_sec_head, INK_BLACK, sec_head_step, right_container
    )
    r_bottom = draw_lines_in_box(
        tracker, "story3_body", s3_body_lines, right_x, r_hl_bottom + 9, f_sec_body, INK_BODY, sec_body_step, right_container
    )

    sec_bottom = max(l_bottom, r_bottom)
    draw.line([(divider_x, sec_top + 2), (divider_x, sec_bottom)], fill=RULE_MID, width=1)

    y = sec_bottom + 14

    # --- 4. AT A GLANCE KEY-NUMBERS BOX ---
    glance_top = y
    glance_header_h = 22
    glance_body_h = 54
    glance_bottom = glance_top + glance_header_h + glance_body_h

    draw.rectangle([(MARGIN_X, glance_top), (WIDTH - MARGIN_X, glance_bottom)], fill=GLANCE_TINT)
    # Classic newspaper box frame: bold top rule + thin side/bottom rules
    draw.rectangle([(MARGIN_X, glance_top), (WIDTH - MARGIN_X, glance_bottom)], outline=RULE_MID, width=1)
    draw.line([(MARGIN_X, glance_top), (WIDTH - MARGIN_X, glance_top)], fill=RULE_DARK, width=2)

    # Header bar inside AT A GLANCE box (dark ink so crimson stays exclusive to Lead Story)
    g_title_rect = draw_aligned_ink(
        tracker,
        "glance_title",
        AT_A_GLANCE_TITLE,
        f_glance_head,
        INK_BLACK,
        glance_top + 2,
        glance_top + glance_header_h,
        MARGIN_X + 12,
        WIDTH - MARGIN_X - 12,
        align="left",
    )
    g_mid_y = int(round((g_title_rect.y0 + g_title_rect.y1) / 2))
    draw.line(
        [(int(g_title_rect.x1) + 10, g_mid_y), (WIDTH - MARGIN_X - 12, g_mid_y)],
        fill=RULE_MID,
        width=1,
    )

    # Three equal columns for the 3 key numbers (horizontally centered inside each cell)
    num_cols = len(AT_A_GLANCE_ITEMS)
    cell_w = CONTENT_WIDTH / num_cols
    body_y0 = glance_top + glance_header_h
    body_y1 = glance_bottom - 2

    for idx, (num_str, desc_str) in enumerate(AT_A_GLANCE_ITEMS):
        cx0 = MARGIN_X + idx * cell_w
        cx1 = MARGIN_X + (idx + 1) * cell_w

        if idx > 0:
            draw.line([(int(round(cx0)), body_y0 + 4), (int(round(cx0)), body_y1 - 6)], fill=RULE_MID, width=1)

        pad_c = 12
        inner_gap = 10
        num_font = f_glance_num_wide if len(num_str) > 3 else f_glance_num
        num_lox, num_loy, num_w, num_h = ink_size(draw, num_str, num_font)

        desc_avail_w = (cx1 - cx0) - 2 * pad_c - num_w - inner_gap
        desc_lines = balanced_wrap(draw, desc_str, f_glance_text, desc_avail_w)
        desc_block_w = max(ink_size(draw, ln, f_glance_text)[2] for ln in desc_lines)

        # Center the combined (numeral + gap + description) unit inside the cell
        group_w = num_w + inner_gap + desc_block_w
        group_x0 = (cx0 + cx1 - group_w) / 2.0

        num_draw_x = group_x0 - num_lox
        num_draw_y = (body_y0 + body_y1 - num_h) / 2.0 - num_loy - 1
        num_rect = tracker.draw_text_in_box(
            f"glance_num[{idx}]",
            num_draw_x,
            num_draw_y,
            num_str,
            num_font,
            INK_BLACK,
            (cx0 + 4, body_y0, cx1 - 4, body_y1),
        )

        desc_x = num_rect.x1 + inner_gap
        desc_step = 18
        if len(desc_lines) == 1:
            d_lox, d_loy, _, d_h = ink_size(draw, desc_lines[0], f_glance_text)
            desc_start_y = (body_y0 + body_y1 - d_h) / 2.0 - d_loy - 1
            tracker.draw_text_in_box(
                f"glance_desc[{idx}][0]",
                desc_x - d_lox,
                desc_start_y,
                desc_lines[0],
                f_glance_text,
                INK_BODY,
                (desc_x - 2, body_y0, cx1 - 4, body_y1),
            )
        else:
            _, d_loy_first, _, _ = ink_size(draw, desc_lines[0], f_glance_text)
            _, d_loy_last, _, d_h_last = ink_size(draw, desc_lines[-1], f_glance_text)
            total_desc_h = (len(desc_lines) - 1) * desc_step + (d_loy_last + d_h_last - d_loy_first)
            desc_start_y = (body_y0 + body_y1 - total_desc_h) / 2.0 - d_loy_first - 1
            draw_lines_in_box(
                tracker,
                f"glance_desc[{idx}]",
                desc_lines,
                desc_x,
                desc_start_y,
                f_glance_text,
                INK_BODY,
                desc_step,
                (desc_x - 2, body_y0, cx1 - 4, body_y1),
            )

    y = glance_bottom + 14
    draw.line([(MARGIN_X, y), (WIDTH - MARGIN_X, y)], fill=RULE_DARK, width=2)
    y += 10

    # --- 5. AROUND THE WORLD (9 SINGLE-LINE BRIEFS) ---
    bh_rect = tracker.draw_text_in_box(
        "briefs_heading",
        MARGIN_X,
        y,
        BRIEFS_HEADING,
        f_briefs_head,
        INK_BLACK,
        (MARGIN_X - 1, y - 1, WIDTH - MARGIN_X + 1, HEIGHT),
    )
    y = int(round(bh_rect.y1)) + 7
    draw.line([(MARGIN_X, y), (WIDTH - MARGIN_X, y)], fill=RULE_MID, width=1)
    briefs_start_y = y + 3

    # --- 6. FOOTER RESERVATION ---
    footer_bottom_margin = 16
    footer_band_h = 28
    footer_band_y1 = HEIGHT - footer_bottom_margin
    footer_band_y0 = footer_band_y1 - footer_band_h
    footer_rule_y = footer_band_y0 - 4

    briefs_area_bottom = footer_rule_y - 3
    total_briefs_h = briefs_area_bottom - briefs_start_y
    row_h = total_briefs_h / len(BRIEFS)

    bullet_indent = 22
    brief_max_w = CONTENT_WIDTH - bullet_indent - 14
    # Fit largest crisp single-line size that leaves >= 8px vertical breathing room per row
    max_brief_pt = 21 if row_h >= 30.0 else 19
    brief_font_size = fit_single_line_size(
        draw, BRIEFS, SERIF_REG, brief_max_w, min_size=15, max_size=max_brief_pt
    )
    f_brief = load_font(SERIF_REG, brief_font_size)

    _, ref_top, _, ref_h = ink_size(draw, "Ag", f_brief)
    _, x_top, _, x_h = ink_size(draw, "x", f_brief)

    longest_brief_px = 0.0
    for idx, item in enumerate(BRIEFS):
        row_y0 = briefs_start_y + idx * row_h
        row_y1 = briefs_start_y + (idx + 1) * row_h

        _, _, item_w, _ = ink_size(draw, item, f_brief)
        longest_brief_px = max(longest_brief_px, item_w)

        text_draw_y = (row_y0 + row_y1 - ref_h) / 2.0 - ref_top
        text_draw_x = MARGIN_X + bullet_indent

        bullet_mid_y = text_draw_y + x_top + x_h / 2.0
        draw.rectangle(
            [
                (MARGIN_X + 4, int(round(bullet_mid_y - 2.5))),
                (MARGIN_X + 9, int(round(bullet_mid_y + 2.5))),
            ],
            fill=INK_BLACK,
        )

        tracker.draw_text_in_box(
            f"brief[{idx}]",
            text_draw_x,
            text_draw_y,
            item,
            f_brief,
            INK_BODY,
            (text_draw_x - 2, row_y0, WIDTH - MARGIN_X, row_y1),
        )

        if idx < len(BRIEFS) - 1:
            sep_y = int(round(row_y1))
            draw.line([(MARGIN_X, sep_y), (WIDTH - MARGIN_X, sep_y)], fill=RULE_HAIR, width=1)

    # --- DRAW FOOTER ---
    draw.line([(MARGIN_X, footer_rule_y), (WIDTH - MARGIN_X, footer_rule_y)], fill=RULE_DARK, width=1)
    draw_centered_ink(
        tracker, "footer", FOOTER_LINE, f_footer, INK_MUTED, footer_band_y0, footer_band_y1
    )

    # Final geometric verification across every single text box on the page
    tracker.verify_no_overlaps()

    output_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(output_path, format="PNG", optimize=True)

    return {
        "lead_head_lines": lead_head_lines,
        "lead_summary_lines": len(lead_body_lines),
        "map_size": f"{map_w}x{map_img_h} (+{caption_h}px caption)",
        "story2_head_lines": s2_head_lines,
        "story3_head_lines": s3_head_lines,
        "glance_box_y": f"{glance_top}..{glance_bottom}",
        "brief_font_size": brief_font_size,
        "longest_brief_px": round(longest_brief_px, 1),
        "brief_max_w": brief_max_w,
        "row_h": round(row_h, 2),
        "verified_text_boxes": len(tracker.boxes),
    }


if __name__ == "__main__":
    repo_root = Path(__file__).resolve().parent
    out = repo_root / "frontpage.png"
    stats = render_frontpage(out)
    print(f"Wrote {out}")
    for k, v in stats.items():
        print(f"  {k}: {v}")
