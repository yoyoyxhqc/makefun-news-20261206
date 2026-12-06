#!/usr/bin/env python3
"""Generate a 1024x1024 classic newspaper front page for Sunday, December 6, 2026."""

from __future__ import annotations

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
LEAD_TINT = (242, 236, 224)        # Subtle warm paper tint behind lead story
INK_BLACK = (18, 18, 18)           # Deep ink black (#121212)
INK_BODY = (32, 32, 32)            # High-contrast readable body ink (#202020)
INK_MUTED = (72, 67, 60)           # Dateline / footer ink (#48433C)
RULE_DARK = (30, 28, 25)           # Primary broadsheet rules
RULE_MID = (150, 142, 130)         # Column and section dividers
RULE_HAIR = (212, 205, 193)        # Delicate hairline row separators
ACCENT_RED = (176, 24, 24)         # Classic crimson accent for lead story (#B01818)

FONT_DIR = Path("/usr/share/fonts/truetype/dejavu")
SERIF_BOLD = FONT_DIR / "DejaVuSerif-Bold.ttf"
SERIF_REG = FONT_DIR / "DejaVuSerif.ttf"
SANS_BOLD = FONT_DIR / "DejaVuSans-Bold.ttf"

# Verified content for Sunday, December 6, 2026
MASTHEAD = "THE WORLD TODAY"
DATELINE = "Sunday, December 6, 2026"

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


def ink_size(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont) -> tuple[float, float, float, float]:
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

    # Precompute width of words[i:j]
    widths: dict[tuple[int, int], float] = {}
    for i in range(n):
        for j in range(i + 1, n + 1):
            line = " ".join(words[i:j])
            _, _, w, _ = ink_size(draw, line, font)
            widths[(i, j)] = w

    # First find minimum number of lines needed
    min_lines = len(greedy_wrap(draw, text, font, max_width))

    # DP over (index, lines_used) -> (cost, next_index)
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
                # Penalize uneven lines equally across all lines (including last) for headlines
                cost = slack * slack + sub_cost
                if cost < best[0]:
                    best = (cost, j)
            dp[i][lines_left] = best

    # Fallback if exact min_lines DP failed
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
    x: int,
    y: int,
    font: ImageFont.FreeTypeFont,
    fill: tuple[int, int, int],
    line_step: int,
    container: tuple[float, float, float, float],
) -> int:
    """Draw pre-wrapped lines and return the bottom ink y-coordinate."""
    bottom_y = y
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
    band_y0: int,
    band_y1: int,
    x_min: int = MARGIN_X,
    x_max: int = WIDTH - MARGIN_X,
) -> Rect:
    """Optically center text both horizontally and vertically inside [band_y0, band_y1]."""
    lox, loy, w, h = ink_size(tracker.draw, text, font)
    draw_x = (x_min + x_max - w) / 2.0 - lox
    draw_y = (band_y0 + band_y1 - h) / 2.0 - loy
    return tracker.draw_text_in_box(
        label, draw_x, draw_y, text, font, fill, (x_min, band_y0, x_max, band_y1)
    )


def fit_single_line_size(
    draw: ImageDraw.ImageDraw,
    items: list[str],
    font_path: Path,
    max_width: float,
    min_size: int = 14,
    max_size: int = 21,
) -> int:
    """Return the largest integer font size where every item fits cleanly on one line."""
    for size in range(max_size, min_size - 1, -1):
        font = load_font(font_path, size)
        if all(ink_size(draw, item, font)[2] <= max_width for item in items):
            return size
    raise ValueError(f"Could not fit all briefs on one line even at {min_size}px")


def render_frontpage(output_path: Path) -> dict[str, object]:
    img = Image.new("RGB", (WIDTH, HEIGHT), BG_COLOR)
    draw = ImageDraw.Draw(img)
    tracker = LayoutTracker(draw)

    # Typography hierarchy
    f_masthead = load_font(SERIF_BOLD, 56)
    f_dateline = load_font(SERIF_REG, 17)
    f_kicker = load_font(SANS_BOLD, 13)
    f_lead_head = load_font(SERIF_BOLD, 43)
    f_lead_body = load_font(SERIF_REG, 18)
    f_sec_head = load_font(SERIF_BOLD, 22)
    f_sec_body = load_font(SERIF_REG, 16)
    f_briefs_head = load_font(SERIF_BOLD, 19)
    f_footer = load_font(SERIF_REG, 16)

    # Compute largest crisp font size for single-line briefs (with >=14px right breathing room)
    bullet_indent = 22
    brief_max_w = CONTENT_WIDTH - bullet_indent - 14
    brief_font_size = fit_single_line_size(
        draw, BRIEFS, SERIF_REG, brief_max_w, min_size=15, max_size=21
    )
    f_brief = load_font(SERIF_REG, brief_font_size)

    # --- 1. MASTHEAD & DATELINE ---
    y = 22
    draw.line([(MARGIN_X, y), (WIDTH - MARGIN_X, y)], fill=RULE_DARK, width=3)
    y += 5
    draw.line([(MARGIN_X, y), (WIDTH - MARGIN_X, y)], fill=RULE_DARK, width=1)

    masthead_top = y + 6
    masthead_bottom = masthead_top + 60
    draw_centered_ink(
        tracker, "masthead", MASTHEAD, f_masthead, INK_BLACK, masthead_top, masthead_bottom
    )

    y = masthead_bottom + 6
    draw.line([(MARGIN_X, y), (WIDTH - MARGIN_X, y)], fill=RULE_MID, width=1)

    dateline_top = y + 3
    dateline_bottom = dateline_top + 26
    draw_centered_ink(
        tracker, "dateline", DATELINE, f_dateline, INK_MUTED, dateline_top, dateline_bottom
    )

    y = dateline_bottom + 4
    draw.line([(MARGIN_X, y), (WIDTH - MARGIN_X, y)], fill=RULE_DARK, width=2)
    y += 4
    draw.line([(MARGIN_X, y), (WIDTH - MARGIN_X, y)], fill=RULE_DARK, width=1)
    y += 14

    # --- 2. LEAD STORY (FULL WIDTH WITH RED ACCENT) ---
    lead_box_top = y
    pad_x = 18
    pad_top = 12
    pad_bottom = 14
    lead_text_x = MARGIN_X + 6 + pad_x
    lead_text_w = (WIDTH - MARGIN_X - 14) - lead_text_x

    # Pre-wrap lead headline (balanced!) and lead summary so we know exact card height
    lead_head_lines = balanced_wrap(draw, LEAD_HEADLINE, f_lead_head, lead_text_w)
    lead_body_lines = greedy_wrap(draw, LEAD_SUMMARY, f_lead_body, lead_text_w)

    lead_head_step = 49
    lead_body_step = 26
    kicker_h = int(round(ink_size(draw, "LEAD STORY", f_kicker)[3]))

    # Compute exact card height before drawing tint & red bar
    lead_head_h = (len(lead_head_lines) - 1) * lead_head_step + int(
        round(ink_size(draw, lead_head_lines[-1], f_lead_head)[3])
    )
    lead_body_h = (len(lead_body_lines) - 1) * lead_body_step + int(
        round(ink_size(draw, lead_body_lines[-1], f_lead_body)[3])
    )

    # Account for top glyph bearing on first line by rendering into measured card
    card_content_h = kicker_h + 10 + lead_head_h + 16 + lead_body_h + 8
    lead_box_bottom = lead_box_top + pad_top + card_content_h + pad_bottom

    # Subtle newsprint tint card + bold crimson accent bar on left
    draw.rectangle(
        [(MARGIN_X, lead_box_top), (WIDTH - MARGIN_X, lead_box_bottom)],
        fill=LEAD_TINT,
    )
    draw.rectangle(
        [(MARGIN_X, lead_box_top), (MARGIN_X + 6, lead_box_bottom)],
        fill=ACCENT_RED,
    )

    lead_container = (lead_text_x - 2, lead_box_top, WIDTH - MARGIN_X - 10, lead_box_bottom)

    # Red kicker + flanking subtle red hairline
    kicker_y = lead_box_top + pad_top
    kicker_rect = tracker.draw_text_in_box(
        "lead_kicker", lead_text_x, kicker_y, "LEAD STORY", f_kicker, ACCENT_RED, lead_container
    )
    kicker_mid_y = int(round((kicker_rect.y0 + kicker_rect.y1) / 2))
    draw.line(
        [(int(kicker_rect.x1) + 10, kicker_mid_y), (WIDTH - MARGIN_X - 14, kicker_mid_y)],
        fill=ACCENT_RED,
        width=1,
    )

    # Lead headline (black serif bold, balanced lines)
    hl_start_y = int(round(kicker_rect.y1)) + 8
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

    # Lead summary
    sum_start_y = hl_bottom + 12
    sum_bottom = draw_lines_in_box(
        tracker,
        "lead_summary",
        lead_body_lines,
        lead_text_x,
        sum_start_y,
        f_lead_body,
        INK_BODY,
        lead_body_step,
        lead_container,
    )

    # Tighten card bottom slightly if unused slack? Keep verified card bottom >= sum_bottom + 10
    assert sum_bottom <= lead_box_bottom - 6, f"Lead summary too close to bottom: {sum_bottom} vs {lead_box_bottom}"

    y = lead_box_bottom + 16
    draw.line([(MARGIN_X, y), (WIDTH - MARGIN_X, y)], fill=RULE_DARK, width=1)
    y += 15

    # --- 3. SECONDARY STORIES (TWO BALANCED COLUMNS) ---
    col_gap = 34
    col_width = (CONTENT_WIDTH - col_gap) // 2
    left_x = MARGIN_X
    right_x = MARGIN_X + col_width + col_gap
    divider_x = MARGIN_X + col_width + col_gap // 2

    sec_top = y
    sec_head_step = 27
    sec_body_step = 23

    # Balanced headline wrapping for both secondary stories
    s2_head_lines = balanced_wrap(draw, SECOND_HEADLINE, f_sec_head, col_width)
    s2_body_lines = greedy_wrap(draw, SECOND_SUMMARY, f_sec_body, col_width)

    s3_head_lines = balanced_wrap(draw, THIRD_HEADLINE, f_sec_head, col_width)
    s3_body_lines = greedy_wrap(draw, THIRD_SUMMARY, f_sec_body, col_width)

    # Generous provisional container bottom; exact bottom computed after drawing
    left_container = (left_x - 1, sec_top - 1, left_x + col_width + 1, HEIGHT)
    right_container = (right_x - 1, sec_top - 1, right_x + col_width + 1, HEIGHT)

    # Left column: Story 2
    l_hl_bottom = draw_lines_in_box(
        tracker, "story2_head", s2_head_lines, left_x, sec_top, f_sec_head, INK_BLACK, sec_head_step, left_container
    )
    l_bottom = draw_lines_in_box(
        tracker, "story2_body", s2_body_lines, left_x, l_hl_bottom + 11, f_sec_body, INK_BODY, sec_body_step, left_container
    )

    # Right column: Story 3
    r_hl_bottom = draw_lines_in_box(
        tracker, "story3_head", s3_head_lines, right_x, sec_top, f_sec_head, INK_BLACK, sec_head_step, right_container
    )
    r_bottom = draw_lines_in_box(
        tracker, "story3_body", s3_body_lines, right_x, r_hl_bottom + 11, f_sec_body, INK_BODY, sec_body_step, right_container
    )

    sec_bottom = max(l_bottom, r_bottom)
    draw.line([(divider_x, sec_top + 2), (divider_x, sec_bottom)], fill=RULE_MID, width=1)

    y = sec_bottom + 18
    draw.line([(MARGIN_X, y), (WIDTH - MARGIN_X, y)], fill=RULE_DARK, width=2)
    y += 12

    # --- 4. AROUND THE WORLD (SINGLE-LINE BRIEFS) ---
    bh_rect = tracker.draw_text_in_box(
        "briefs_heading",
        MARGIN_X,
        y,
        BRIEFS_HEADING,
        f_briefs_head,
        INK_BLACK,
        (MARGIN_X - 1, y - 1, WIDTH - MARGIN_X + 1, HEIGHT),
    )
    y = int(round(bh_rect.y1)) + 8
    draw.line([(MARGIN_X, y), (WIDTH - MARGIN_X, y)], fill=RULE_MID, width=1)
    briefs_start_y = y + 4

    # --- 5. FOOTER RESERVATION ---
    footer_bottom_margin = 18
    footer_band_h = 30
    footer_band_y1 = HEIGHT - footer_bottom_margin
    footer_band_y0 = footer_band_y1 - footer_band_h
    footer_rule_y = footer_band_y0 - 4

    # Evenly distribute 9 brief rows between briefs_start_y and footer_rule_y - 4
    briefs_area_bottom = footer_rule_y - 4
    total_briefs_h = briefs_area_bottom - briefs_start_y
    row_h = total_briefs_h / len(BRIEFS)

    # Reference lowercase x-height for consistent vertical centering of each row & bullet
    _, ref_top, _, ref_h = ink_size(draw, "Ag", f_brief)
    _, x_top, _, x_h = ink_size(draw, "x", f_brief)

    longest_brief_px = 0.0
    for idx, item in enumerate(BRIEFS):
        row_y0 = briefs_start_y + idx * row_h
        row_y1 = briefs_start_y + (idx + 1) * row_h

        _, _, item_w, _ = ink_size(draw, item, f_brief)
        longest_brief_px = max(longest_brief_px, item_w)

        # Center baseline optically using reference ascender/descender height "Ag"
        text_draw_y = (row_y0 + row_y1 - ref_h) / 2.0 - ref_top
        text_draw_x = MARGIN_X + bullet_indent

        # Optically center a 5x5 square bullet on lowercase 'x' midline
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

        # Subtle hairline divider between briefs (except after last item)
        if idx < len(BRIEFS) - 1:
            sep_y = int(round(row_y1))
            draw.line([(MARGIN_X, sep_y), (WIDTH - MARGIN_X, sep_y)], fill=RULE_HAIR, width=1)

    # --- DRAW FOOTER ---
    draw.line([(MARGIN_X, footer_rule_y), (WIDTH - MARGIN_X, footer_rule_y)], fill=RULE_DARK, width=1)
    draw_centered_ink(
        tracker, "footer", FOOTER_LINE, f_footer, INK_MUTED, footer_band_y0, footer_band_y1
    )

    # Final geometric verification across every text box on the page
    tracker.verify_no_overlaps()

    output_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(output_path, format="PNG", optimize=True)

    return {
        "lead_head_lines": lead_head_lines,
        "story2_head_lines": s2_head_lines,
        "story3_head_lines": s3_head_lines,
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
