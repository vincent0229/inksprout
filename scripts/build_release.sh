#!/usr/bin/env bash
set -euo pipefail

# InkSprout Offline Release Packager (AI-Agent & Human Friendly)
# Builds a privacy-safe, zero-dependency offline ZIP package for users who
# cannot access GitHub or want desktop AI agents (e.g., WorkBuddy) to install
# InkSprout onto their jailbroken Kindle automatically.

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VERSION="${1:-v1.1.0}"
PKG_DIR_NAME="InkSprout-${VERSION}"
DIST_DIR="$ROOT/dist"
STAGE_DIR="$DIST_DIR/$PKG_DIR_NAME"
ZIP_PATH="$DIST_DIR/InkSprout-墨芽亲子启蒙-${VERSION}-离线安装包.zip"

export COPYFILE_DISABLE=1

echo "=== [InkSprout Release] 1/4 清理并准备打包目录 ==="
rm -rf "$STAGE_DIR" "$ZIP_PATH"
mkdir -p "$STAGE_DIR/koreader/plugins/inksprout.koplugin" \
         "$STAGE_DIR/config" \
         "$STAGE_DIR/curriculum" \
         "$STAGE_DIR/scripts" \
         "$STAGE_DIR/docs" \
         "$STAGE_DIR/assets" \
         "$STAGE_DIR/data"

echo "=== [InkSprout Release] 2/4 复制插件源码并用公版配置渲染脱敏图卡 ==="
cp "$ROOT/koreader_plugin/inksprout.koplugin/_meta.lua" \
   "$ROOT/koreader_plugin/inksprout.koplugin/main.lua" \
   "$ROOT/koreader_plugin/inksprout.koplugin/json.lua" \
   "$STAGE_DIR/koreader/plugins/inksprout.koplugin/"

python3 "$ROOT/scripts/build_cards.py" \
    --public \
    --plugin-dir "$STAGE_DIR/koreader/plugins/inksprout.koplugin"

echo "=== [InkSprout Release] 3/4 复制开源源码并生成 AI 代装指南与跨平台安装器 ==="
cp "$ROOT/config/family.example.json" "$STAGE_DIR/config/"
cp "$ROOT/curriculum/"*.csv "$STAGE_DIR/curriculum/"
cp "$ROOT/scripts/build_cards.py" \
   "$ROOT/scripts/illustrations.py" \
   "$ROOT/scripts/srs_engine.py" \
   "$ROOT/scripts/build_dashboard.py" \
   "$ROOT/scripts/kindle_doctor.py" \
   "$ROOT/scripts/sync_kindle.sh" \
   "$STAGE_DIR/scripts/"
cp "$ROOT/docs/KINDLE_JAILBREAK_KOREADER_GUIDE.md" \
   "$ROOT/docs/AI_KINDLE_PREP_SOP.md" \
   "$STAGE_DIR/docs/"
cp "$ROOT/assets/logo.svg" "$STAGE_DIR/assets/"
cp "$ROOT/data/sample_events.jsonl" "$STAGE_DIR/data/"
cp "$ROOT/README.md" "$ROOT/CHANGELOG.md" "$ROOT/LICENSE" "$STAGE_DIR/"

# 1) Human-readable quick start (with copy-paste prompt for WorkBuddy / desktop AI)
cat > "$STAGE_DIR/安装说明-直接丢给AI也能帮你装.txt" <<EOF
================================================================
  InkSprout 墨芽亲子启蒙 (${VERSION}) · 离线免联网安装包
  适用于：已越狱并安装 KOReader 的触屏 Kindle 电子书阅读器
================================================================

【方法一：交给 AI 智能体（如 WorkBuddy / 桌面助手）一键代装（推荐小白）】
1. 用能传数据的 USB 线把 Kindle 连到电脑（先在 Kindle 上退出 KOReader）。
2. 把这个压缩包（或解压后的文件夹）直接拖给你的 AI 助手（例如 WorkBuddy）。
3. 复制下面这句话发给 AI 即可：

   - 如果你的 Kindle **已经装好 KOReader**：
     「请阅读包里的 AI_INSTALL_GUIDE.md，帮我把墨芽亲子启蒙安全安装到我连上电脑的 Kindle 里，注意保留我之前可能有的学习记录。」

   - 如果你的 Kindle **还没越狱 / 还没装 KOReader**：
     「请先阅读包里的 docs/AI_KINDLE_PREP_SOP.md，运行 scripts/kindle_doctor.py 体检我连上电脑的 Kindle，然后一步步协助我完成越狱、安装 KOReader 和墨芽亲子启蒙。」

   （也可以自己看包里的 docs/KINDLE_JAILBREAK_KOREADER_GUIDE.md 免费保姆级自助指南）

4. 等 AI 提示安装完成后，在电脑上“安全弹出 Kindle”再拔线。
5. 在 Kindle 打开 KOReader → 点顶部菜单 → 工具图标 →「墨芽启蒙」即可开玩！

----------------------------------------------------------------

【方法二：手动安装（30 秒搞定，无需装 Python）】
1. 用 USB 线连接 Kindle，打开 Kindle 磁盘根目录，找到 koreader 文件夹。
2. 打开本压缩包里的 koreader/plugins/，复制里面的 inksprout.koplugin 整个文件夹。
3. 粘贴到 Kindle 磁盘的 koreader/plugins/ 目录中。
   ⚠️ 注意：只复制 inksprout.koplugin 文件夹，千万不要用本包的 koreader 覆盖整个 koreader 文件夹！
   ⚠️ 升级老版本时，请勿删除 Kindle 上原有的 inksprout.koplugin/sync 文件夹（里面存着学习进度）。
4. 安全弹出 Kindle 拔线，打开 KOReader → 顶部菜单 → 工具图标 →「墨芽启蒙」。

----------------------------------------------------------------

【进阶玩法（可选）】
本离线包内已完整包含开源源码（curriculum/、scripts/、config/family.example.json）：
- 想把宝宝名字、陪伴角色改成自家的：直接让 AI 帮你修改 config/family.local.json 并重新制卡同步。
- 想看电脑端成长数据看板：连接 Kindle 后运行 scripts/sync_kindle.sh 或让 AI 帮你执行同步。
EOF

# 2) Structured SOP for AI Agents (WorkBuddy, Cursor, Claude, etc.)
cat > "$STAGE_DIR/AI_INSTALL_GUIDE.md" <<EOF
# AI 智能体安装执行手册（InkSprout 墨芽亲子启蒙 ${VERSION}）

> 本文档专供桌面 AI 智能体（如 WorkBuddy、本地编程助手等）阅读执行。请严格按以下安全步骤帮用户将本离线包安装到 Kindle，**全程无需访问互联网或 GitHub**。
>
> **前置判断**：如果不确定用户的 Kindle 是否已完成越狱并安装 KOReader，请先执行 \`python3 scripts/kindle_doctor.py\` 进行体检；若尚未越狱或未装 KOReader，请转入 \`docs/AI_KINDLE_PREP_SOP.md\` 按 5 步人机协作 SOP 辅助用户完成前置环境准备。

## 1. 包内预置成品说明
本包已经用公版配置预渲染好全部 199 张 \`600×800\` 墨水屏图卡与插件文件，位于：
\`./koreader/plugins/inksprout.koplugin/\`

因此**即使目标电脑未安装 Python 或 Pillow，也可以直接完成安装**。

## 2. 推荐一键安装（优先使用）
如果本机有 Python 3（macOS / Linux / Windows 均可，**零第三方依赖**），直接在本目录执行：

\`\`\`bash
python3 install_to_kindle.py
# Windows 若无 python3 命令可运行：
python install_to_kindle.py
\`\`\`

脚本会自动完成：
1. 扫描所有挂载盘（macOS \`/Volumes/*\`、Windows \`D:\\\`–\`Z:\\\`、Linux \`/media/*\` / \`/mnt/*\`），定位包含 \`koreader/plugins\` 的 Kindle 磁盘；
2. **保护升级数据**：完整保留 Kindle 上原有的 \`inksprout.koplugin/sync/\` 学习日志与 \`inksprout.koplugin/packs/\` 已安装扩展内容包；
3. 安全同步插件代码与 \`art/\` 图卡，自动清理 macOS \`._*\` 隐藏文件；
4. 写入当前日期校准文件 \`sync/clock.json\`（若无 \`srs_state.json\` 则初始化为 \`{}\`）；
5. 校验核心文件完整性并输出清晰结果。

> 若需要手动指定 Kindle 路径，可传参：\`python3 install_to_kindle.py "/Volumes/Kindle"\` 或 \`python install_to_kindle.py "E:\\"\`。

## 3. 无 Python 环境时的手动/命令安装规范
如果目标电脑没有 Python，请直接用系统文件操作完成以下步骤：

1. **定位 Kindle 磁盘**：查找存在 \`<KindleRoot>/koreader/plugins/\` 的可移动磁盘。
   - 若未找到磁盘：请提示用户使用**可传输数据的 USB 线**连接 Kindle，并在 Kindle 上先退出 KOReader。
   - 若磁盘里没有 \`koreader/plugins\`：请提示用户该插件需要**已越狱并安装 KOReader** 的触屏 Kindle，不要强行创建或覆盖系统目录。
2. **严禁覆盖整个 \`koreader\` 文件夹**：仅操作 \`<KindleRoot>/koreader/plugins/inksprout.koplugin/\`。
3. **保留学习进度与扩展包**：如果目标目录已有 \`sync/\` 或 \`packs/\` 文件夹，**切勿删除**。
4. **复制文件**：将本包 \`koreader/plugins/inksprout.koplugin/\` 下的 \`_meta.lua\`、\`main.lua\`、\`json.lua\`、\`deck_data.lua\`、\`family_config.lua\` 以及整个 \`art/\` 目录复制到目标 \`inksprout.koplugin/\`。
5. **写入时钟校准**：确保 \`<KindleRoot>/koreader/plugins/inksprout.koplugin/sync/\` 存在，并写入 \`clock.json\`：
   \`{"synced_date":"YYYY-MM-DD","synced_ts":UNIX_TIMESTAMP}\`
6. **安装后校验**：确认以下 3 个文件均存在且非空：
   - \`<KindleRoot>/koreader/plugins/inksprout.koplugin/main.lua\`
   - \`<KindleRoot>/koreader/plugins/inksprout.koplugin/deck_data.lua\`
   - \`<KindleRoot>/koreader/plugins/inksprout.koplugin/art/ui_home.png\`
7. **提示用户下一步**：提醒用户在操作系统中**安全弹出 Kindle** 后再拔数据线，打开 **KOReader → 顶部菜单 → 工具图标 → 墨芽启蒙**。

## 4. 进阶个性化定制（仅当用户主动要求时）
如果用户要求修改宝宝昵称、陪伴角色名称、护眼时长或新增词卡（需要 Python 3 + Pillow）：
1. 复制 \`config/family.example.json\` 为 \`config/family.local.json\` 并按用户要求修改；
2. 运行 \`python3 scripts/build_cards.py --plugin-dir ./koreader/plugins/inksprout.koplugin\` 重新渲染图卡；
3. 再次运行 \`python3 install_to_kindle.py\` 同步到 Kindle。
EOF

# 3) Zero-dependency cross-platform Python installer
cat > "$STAGE_DIR/install_to_kindle.py" <<'PYEOF'
#!/usr/bin/env python3
"""
InkSprout Zero-Dependency Cross-Platform Kindle Installer (macOS / Windows / Linux)
Safely installs or upgrades inksprout.koplugin on a connected Kindle without
overwriting existing learning progress in sync/.
"""

import json
import os
import platform
import shutil
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC_PLUGIN = ROOT / "koreader" / "plugins" / "inksprout.koplugin"


def find_kindle_roots():
    candidates = []
    sys_name = platform.system()
    if sys_name == "Darwin":
        vol = Path("/Volumes")
        if vol.exists():
            for p in sorted(vol.iterdir()):
                if (p / "koreader" / "plugins").is_dir():
                    candidates.append(p)
    elif sys_name == "Windows":
        import string
        for ch in string.ascii_uppercase:
            p = Path(f"{ch}:\\")
            if (p / "koreader" / "plugins").is_dir():
                candidates.append(p)
    else:
        for base in [Path("/media"), Path("/mnt"), Path("/run/media")]:
            if not base.exists():
                continue
            for p in base.rglob("koreader"):
                if (p / "plugins").is_dir():
                    candidates.append(p.parent)
    return candidates


def clean_appledouble(directory: Path):
    for p in directory.rglob("._*"):
        try:
            p.unlink()
        except OSError:
            pass


def install_to(kindle_root: Path):
    plugins_dir = kindle_root / "koreader" / "plugins"
    if not plugins_dir.is_dir():
        print(f"[错误] 未在 {kindle_root} 下找到 koreader/plugins 目录。")
        print("请确认您的 Kindle 已越狱并正确安装了 KOReader。")
        return 1

    if not (SRC_PLUGIN / "main.lua").exists() or not (SRC_PLUGIN / "art" / "ui_home.png").exists():
        print(f"[错误] 离线包内插件文件不完整：{SRC_PLUGIN}")
        return 1

    dst_plugin = plugins_dir / "inksprout.koplugin"
    dst_plugin.mkdir(parents=True, exist_ok=True)
    dst_sync = dst_plugin / "sync"
    dst_sync.mkdir(parents=True, exist_ok=True)
    (dst_plugin / "packs").mkdir(parents=True, exist_ok=True)

    print(f"[InkSprout] 目标 Kindle 路径：{kindle_root}")
    print("[InkSprout] 正在安装/升级 inksprout.koplugin（保留原有 sync/ 与 packs/）...")

    # Copy top-level Lua files
    for fname in ["_meta.lua", "main.lua", "json.lua", "deck_data.lua", "family_config.lua"]:
        src_f = SRC_PLUGIN / fname
        if src_f.exists():
            shutil.copy2(src_f, dst_plugin / fname)

    # Sync art/ directory cleanly
    dst_art = dst_plugin / "art"
    if dst_art.exists():
        shutil.rmtree(dst_art)
    shutil.copytree(SRC_PLUGIN / "art", dst_art)

    # Ensure srs_state.json exists without overwriting existing progress
    srs_file = dst_sync / "srs_state.json"
    if not srs_file.exists():
        srs_file.write_text("{}\n", encoding="utf-8")

    # Write calibrated clock.json
    clock_payload = {
        "synced_date": datetime.now().strftime("%Y-%m-%d"),
        "synced_ts": int(time.time()),
    }
    (dst_sync / "clock.json").write_text(json.dumps(clock_payload, ensure_ascii=False) + "\n", encoding="utf-8")

    clean_appledouble(dst_plugin)

    # Verify installation
    required = [
        dst_plugin / "main.lua",
        dst_plugin / "deck_data.lua",
        dst_plugin / "family_config.lua",
        dst_plugin / "art" / "ui_home.png",
    ]
    missing = [str(p) for p in required if not p.exists()]
    if missing:
        print("[错误] 安装校验失败，缺少文件：", missing)
        return 1

    png_count = len(list(dst_art.glob("*.png")))
    print("")
    print(f"✅ 安装成功！已写入 {png_count} 张墨水屏图卡与全屏插件。")
    print(f"📂 安装位置：{dst_plugin}")
    print("🔌 请在电脑中「安全弹出 Kindle」后再拔掉数据线。")
    print("📖 在 Kindle 打开 KOReader → 点顶部菜单 → 工具图标 →「墨芽启蒙」即可开始使用！")
    return 0


def main():
    if len(sys.argv) > 1:
        target = Path(sys.argv[1]).expanduser().resolve()
        sys.exit(install_to(target))

    roots = find_kindle_roots()
    if not roots:
        print("[未检测到 Kindle] 未自动找到包含 koreader/plugins 的设备磁盘。")
        print("请检查：")
        print("  1. 是否使用支持数据传输的 USB 线连接 Kindle；")
        print("  2. Kindle 上是否已先退出 KOReader；")
        print("  3. 或者手动传入路径，例如：python3 install_to_kindle.py /Volumes/Kindle")
        sys.exit(1)

    if len(roots) > 1:
        print("检测到多个可用磁盘，默认选择第一个：", roots[0])
    sys.exit(install_to(roots[0]))


if __name__ == "__main__":
    main()
PYEOF
chmod +x "$STAGE_DIR/install_to_kindle.py" "$STAGE_DIR/scripts/sync_kindle.sh"

echo "=== [InkSprout Release] 4/4 清理隐藏文件并打包 ZIP ==="
find "$STAGE_DIR" -name '.DS_Store' -delete
find "$STAGE_DIR" -name '._*' -delete
(cd "$DIST_DIR" && zip -qr "$ZIP_PATH" "$PKG_DIR_NAME")

ZIP_SIZE="$(du -sh "$ZIP_PATH" | awk '{print $1}')"
echo ""
echo "✅ 离线包构建完成！"
echo "📦 文件位置：$ZIP_PATH ($ZIP_SIZE)"
