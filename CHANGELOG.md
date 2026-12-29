# Changelog

All notable changes to **InkSprout (墨芽亲子启蒙)** will be documented in this file.

## [1.2.0] - 2026-12-29
### Added & Changed
- **Unified Home Architecture**: Unified core subjects as 「语文启蒙 / 英语启蒙 / 数学启蒙」 on Row 1, and reorganized Row 2 into 「拓展乐园 / 成长看板 / 家庭设置」.
- **Explore Hub (`menu_explore`)**: Moved Safety & Science modules into 「拓展乐园」 alongside a dedicated hot-loadable `packs/` launcher so unlimited age-graded expansion packs can be added without cluttering the home screen.
- **On-Device Family Settings (`sync/profile.json`)**: Removed hardcoded child name and fixed timer text from rendered PNGs; parents can now directly customize child nickname, eye-care timer (`10/15/20/30 min` or Off), companion roles/nicknames (with 6 built-in family roles), and daily learning pace right on Kindle without needing Python.
- **Zero-Barrier Onboarding**: Added `scripts/kindle_doctor.py`, free self-service jailbreak/KOReader guide, and WorkBuddy AI collaboration SOP.

## [1.1.0] - 2026-12-29
### Added
- **Fullscreen Storybook UI & Non-Blocking Feedback**:
  - Replaced KOReader `ButtonDialog` home menu and `InfoMessage` quiz popups with a 600×800 fullscreen layered visual board (`SproutBoard`), featuring a 3×2 illustrated home grid, instant companion badge switching, subject category grids, browse/quiz dual modes, and overlay win/retry banners.
- **Original E-Ink Vector Illustration Engine (`scripts/illustrations.py`)**:
  - Added 2× supersampled 4-tone grayscale storybook illustrations for all Stage 1 Chinese & English cards, home icons, and graphical Math layouts (counting grids, side-by-side comparison cards, visual addition/subtraction, and icon pattern sequences).
  - Supports drop-in custom PNG overrides via `assets/illustrations/<card_id>.png`.
- **AI-Agent & Human Friendly Offline Release Packager (`scripts/build_release.sh`)**:
  - Builds a privacy-safe, zero-dependency offline ZIP package with pre-rendered public cards, `AI_INSTALL_GUIDE.md` (for desktop AI agents such as WorkBuddy), human quick-start instructions, and a cross-platform `install_to_kindle.py` installer.

## [1.0.0] - 2026-12-28
### Added
- **Kindle / KOReader Offline Plugin (`inksprout.koplugin`)**:
  - Top-level `tools` menu entry (`sorting_hint = "tools"`).
  - Leitner 5-box spaced repetition (SRS) scheduler (`1 → 3 → 7 → 15 → 30` days).
  - Configurable Monday–Sunday weekly rotation schedule with default companion assignment.
  - Offline mini-dashboard, 15-minute eye-care lock timer, and E-Ink geometric symbols.
  - Zero-dependency pure-Lua JSON codec (`json.lua`) writing to `sync/events.jsonl` and `sync/srs_state.json`.
- **Original Stage 1 Curriculum (110 cards / 185 600×800 E-Ink PNGs)**:
  - Chinese Literacy (`cn_stage1.csv`, 30 chars)
  - English Mission Cards (`en_stage1.csv`, 30 words + TPR phrases)
  - Early Math Engineering (`math_stage1.csv`, 20 cards)
  - Safety Sheriff (`safety_stage1.csv`, 15 scenarios)
  - Interest Science (`science_stage1.csv`, 15 cards)
- **Host Tooling & Analytics**:
  - `scripts/build_cards.py`: 600×800 grayscale PNG card builder + Lua data generator.
  - `scripts/srs_engine.py`: Event log merger, SRS calculator, weak-card & upgrade diagnostics.
  - `scripts/build_dashboard.py`: Self-contained interactive HTML growth dashboard.
  - `scripts/sync_kindle.sh`: One-command USB bidirectional sync script.
- **Brand Assets**:
  - Original vector logo (`assets/logo.svg`).
