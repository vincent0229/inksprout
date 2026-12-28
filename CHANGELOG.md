# Changelog

All notable changes to **InkSprout (墨芽亲子启蒙)** will be documented in this file.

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
