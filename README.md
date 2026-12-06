# THE WORLD TODAY — December 6, 2026

[![make.fun · news-image-20261206](https://make.fun/badge/news-image-20261206.svg)](https://make.fun/bounty/news-image-20261206?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261206)
[![rank](https://make.fun/badge/news-image-20261206/yoyoyxhqc/makefun-news-20261206/rank.svg)](https://make.fun/bounty/news-image-20261206/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261206)
[![reward](https://make.fun/badge/news-image-20261206/yoyoyxhqc/makefun-news-20261206/reward.svg)](https://make.fun/bounty/news-image-20261206/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261206)

Competition entry producing a crisp `1024×1024` classic newspaper front page summarizing the verified world news of **Sunday, December 6, 2026**.

## Overview

The repository ships the pre-rendered front page (`frontpage.png`) alongside a zero-dependency Python entry point (`main.py`) that copies it byte-for-byte into `/output/entry.png`.

### Design Highlights

- **Classic broadsheet aesthetic**: Warm off-white newsprint background (`#F7F3EA`), deep black DejaVu Serif headlines, clean structural rules, and a crimson accent (`#B01818`) dedicated to the lead story.
- **High legibility & clear hierarchy**: Optically centered masthead (`THE WORLD TODAY`) and dateline (`Sunday, December 6, 2026`), balanced two-line headlines (no orphan words), a two-column secondary story grid, and nine single-line briefs under `AROUND THE WORLD` sized programmatically to maximize readability.
- **Verified geometry**: Every text element's rendered bounding box is checked during generation for strict container containment and zero pairwise overlap.

## Repository Contents

- `main.py` — Pure standard-library entry script (no network, no third-party dependencies). Creates `/output` if needed, atomically copies `frontpage.png` to `/output/entry.png` byte-for-byte, and sets permissions to `0644`.
- `frontpage.png` — The finished `1024×1024` RGB PNG newspaper front page.
- `generate_frontpage.py` — Pillow + DejaVu font rendering script used to generate and geometrically verify `frontpage.png`.
- `LICENSE` — MIT License.

## Usage

Run the competition entry point:

```bash
python3 main.py
```

This writes `/output/entry.png` identically on every run with mode `0644`.

To regenerate `frontpage.png` locally (requires Pillow and DejaVu fonts under `/usr/share/fonts/truetype/dejavu/`):

```bash
python3 generate_frontpage.py
```

## License

MIT — see [LICENSE](LICENSE).
