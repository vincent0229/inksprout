#!/usr/bin/env bash
set -euo pipefail

# InkSprout USB Bidirectional Sync Script
# 1. Pull offline learning logs (events.jsonl) from Kindle -> backup & merge into Mac repo
# 2. Recompute Leitner SRS state & generate Mac interactive HTML dashboard
# 3. Rebuild E-Ink cards from curriculum/*.csv + family config
# 4. Push updated plugin, cards, calibrated clock & SRS state back to Kindle

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
KINDLE_VOL="${1:-/Volumes/Kindle}"
KINDLE_PLUGIN="$KINDLE_VOL/koreader/plugins/inksprout.koplugin"
LOCAL_PLUGIN="$ROOT/koreader_plugin/inksprout.koplugin"
DATA_DIR="$ROOT/data"
BACKUP_DIR="$DATA_DIR/sync_backups"

mkdir -p "$DATA_DIR" "$BACKUP_DIR"

echo "=== [InkSprout] 1/4 检查 Kindle 挂载状态 ==="
if [ ! -d "$KINDLE_VOL/koreader/plugins" ]; then
    echo "错误：未检测到 $KINDLE_VOL/koreader/plugins"
    echo "请先将已安装 KOReader 的 Kindle 通过 USB 连接到 Mac，或传入挂载路径：./scripts/sync_kindle.sh /Volumes/YourKindle"
    exit 1
fi

echo "=== [InkSprout] 2/4 拉取并合并 Kindle 离线学习日志 ==="
KINDLE_EVENTS="$KINDLE_PLUGIN/sync/events.jsonl"
if [ -f "$KINDLE_EVENTS" ]; then
    TS="$(date +%Y%m%d_%H%M%S)"
    cp "$KINDLE_EVENTS" "$BACKUP_DIR/events_${TS}.jsonl"
    python3 - "$KINDLE_EVENTS" "$DATA_DIR/events.jsonl" <<'PYEOF'
import json, sys
from pathlib import Path

src, dst = Path(sys.argv[1]), Path(sys.argv[2])
seen = set()
merged = []
for p in (dst, src):
    if not p.exists():
        continue
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            ev = json.loads(line)
        except Exception:
            continue
        k = (ev.get("ts"), ev.get("date"), ev.get("card_id"), ev.get("result"), ev.get("companion"))
        if k not in seen:
            seen.add(k)
            merged.append(line)

dst.write_text("\n".join(merged) + ("\n" if merged else ""), encoding="utf-8")
print(f"[InkSprout] Merged {len(merged)} unique learning events -> {dst}")
PYEOF
else
    echo "[InkSprout] 首次同步，Kindle 上暂无离线日志。"
fi

export COPYFILE_DISABLE=1

echo "=== [InkSprout] 3/4 重算记忆曲线、生成看板并渲染墨水屏卡片 ==="
if [ -f "$DATA_DIR/events.jsonl" ]; then
    python3 "$ROOT/scripts/srs_engine.py"
fi
python3 "$ROOT/scripts/build_dashboard.py"
python3 "$ROOT/scripts/build_cards.py"

echo "=== [InkSprout] 4/4 同步插件、卡片、融合扩展包与校准状态至 Kindle ==="
mkdir -p "$KINDLE_PLUGIN/sync" "$KINDLE_PLUGIN/packs"

# If standalone sprout.koplugin exists on Kindle, migrate it into inksprout.koplugin/packs/sprout/ to keep a single menu
OLD_SPROUT="$KINDLE_VOL/koreader/plugins/sprout.koplugin"
PACK_SPROUT="$KINDLE_PLUGIN/packs/sprout"
if [ -d "$OLD_SPROUT" ] && [ ! -f "$PACK_SPROUT/data.lua" ]; then
    echo "[InkSprout] 迁移独立 sprout.koplugin 至统一扩展包目录 packs/sprout/（消除双菜单）..."
    rm -rf "$PACK_SPROUT"
    mv "$OLD_SPROUT" "$PACK_SPROUT"
elif [ -d "$OLD_SPROUT" ]; then
    echo "[InkSprout] 清理多余的独立 sprout.koplugin，保留唯一菜单入口..."
    rm -rf "$OLD_SPROUT"
fi

# If local zip exists and packs/sprout is still absent, unpack it into packs/sprout
SPROUT_ZIP="$(ls "$ROOT"/乖乖小乐园-*.zip 2>/dev/null | head -n 1 || true)"
if [ -n "$SPROUT_ZIP" ] && [ ! -f "$PACK_SPROUT/data.lua" ]; then
    echo "[InkSprout] 检测到本地扩展包 $(basename "$SPROUT_ZIP")，正在部署至 packs/sprout/..."
    TMP_PACK="$(mktemp -d)"
    unzip -qo "$SPROUT_ZIP" "koreader/plugins/sprout.koplugin/*" -d "$TMP_PACK"
    mkdir -p "$PACK_SPROUT"
    rsync -a "$TMP_PACK/koreader/plugins/sprout.koplugin/" "$PACK_SPROUT/"
    rm -rf "$TMP_PACK"
fi

rsync -av --delete \
    --exclude 'sync/' \
    --exclude 'packs/' \
    --exclude '._*' \
    "$LOCAL_PLUGIN/" "$KINDLE_PLUGIN/"

if [ -f "$DATA_DIR/events.jsonl" ] && [ -f "$DATA_DIR/srs_state.json" ]; then
    cp "$DATA_DIR/srs_state.json" "$KINDLE_PLUGIN/sync/srs_state.json"
elif [ ! -f "$KINDLE_PLUGIN/sync/srs_state.json" ]; then
    echo "{}" > "$KINDLE_PLUGIN/sync/srs_state.json"
fi

cat > "$KINDLE_PLUGIN/sync/clock.json" <<EOF
{"synced_date":"$(date +%Y-%m-%d)","synced_ts":$(date +%s)}
EOF
find "$KINDLE_PLUGIN" -name '._*' -delete 2>/dev/null || true

echo ""
echo "✅ 同步完成！"
echo "📊 Mac 最终看板已更新：$ROOT/dashboard/index.html"
echo "🔌 请在 Finder 中安全弹出 Kindle 后，再打开 KOReader → 更多工具 → 墨芽启蒙。"
