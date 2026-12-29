#!/usr/bin/env python3
"""
InkSprout Kindle Environment Doctor (Zero-Dependency, macOS / Windows / Linux)
Designed for both parents and desktop AI agents (e.g., WorkBuddy) to inspect
a USB-connected Kindle, detect firmware/jailbreak/KUAL/KOReader/InkSprout status,
flag risky pending OTA update files, and output the exact next step.
"""

import os
import platform
import shutil
import sys
from pathlib import Path


def find_kindle_volumes():
    found = []
    sys_name = platform.system()
    if sys_name == "Darwin":
        vol = Path("/Volumes")
        if vol.exists():
            for p in sorted(vol.iterdir()):
                if (p / "documents").is_dir() and (
                    "kindle" in p.name.lower()
                    or (p / "system").is_dir()
                    or (p / "koreader").is_dir()
                ):
                    found.append(p)
    elif sys_name == "Windows":
        import string
        for ch in string.ascii_uppercase:
            p = Path(f"{ch}:\\")
            if (p / "documents").is_dir() and ((p / "system").is_dir() or (p / "koreader").is_dir()):
                found.append(p)
    else:
        for base in [Path("/media"), Path("/mnt"), Path("/run/media")]:
            if not base.exists():
                continue
            for p in base.rglob("documents"):
                root = p.parent
                if (root / "system").is_dir() or (root / "koreader").is_dir():
                    found.append(root)
    return found


def recommend_jailbreak(fw_str: str):
    """Parse firmware string like '5.16.21' or '5.18.1' and recommend exploit + KOReader build."""
    try:
        parts = [int(x) for x in fw_str.strip().split(".")[:3]]
        while len(parts) < 3:
            parts.append(0)
        ver = tuple(parts)
    except Exception:
        return "无法解析固件号，请在 Kindle「设置 → 设备选项 → 设备信息」核对完整版本号。", "未知"

    ko_arch = "kindlehf（硬浮点版，适用于 >= 5.16.3）" if ver >= (5, 16, 3) else "kindlepw2（软浮点版，适用于 < 5.16.3）"

    if ver < (5, 18, 1):
        jb = "推荐方案：WinterBreak（社区标准方案，适用于 < 5.18.1；注意操作前务必开飞行模式防升级）"
    elif (5, 18, 1) <= ver <= (5, 18, 5):
        jb = "推荐方案：AdBreak（适用于 5.18.1–5.18.5.0.1，需开启广告/特惠模式；请对照 kindlemodding.org 确认具体机型）"
    else:
        jb = "当前固件版本较新（> 5.18.5），请先保持飞行模式，前往 kindlemodding.org 查询最新越狱兼容表，切勿升级。"

    return jb, ko_arch


def inspect_kindle(root: Path, fw_hint: str = ""):
    print("=" * 64)
    print("  InkSprout Kindle 环境体检报告 (Kindle Doctor)")
    print("=" * 64)
    print(f"Kindle 挂载路径 : {root}")

    try:
        usage = shutil.disk_usage(root)
        free_mb = usage.free // (1024 * 1024)
        total_mb = usage.total // (1024 * 1024)
        print(f"存储空间状态    : 可用 {free_mb} MB / 总计 {total_mb} MB")
    except OSError:
        free_mb = -1
        print("存储空间状态    : 无法读取")

    # Detect pending OTA update files in root
    ota_files = [p.name for p in root.glob("update*.bin*")]
    if ota_files:
        print(f"⚠️ 警告：发现待安装固件包 : {', '.join(ota_files)}")
        print("   -> 强烈建议立即删除以上文件并开启飞行模式，避免重启自动升级封堵越狱！")
    else:
        print("OTA 残留更新包  : 未发现（安全）")

    has_mrpi = (root / "extensions" / "MRInstaller").is_dir() or (root / "mrpackages").is_dir()
    has_kual = any(
        (root / "documents").glob("*KUAL*")
    ) or (root / "extensions").is_dir()
    has_koreader = (root / "koreader" / "plugins").is_dir()
    has_inksprout = (root / "koreader" / "plugins" / "inksprout.koplugin" / "main.lua").is_file()
    has_sync = (root / "koreader" / "plugins" / "inksprout.koplugin" / "sync" / "events.jsonl").is_file()
    packs_dir = root / "koreader" / "plugins" / "inksprout.koplugin" / "packs"
    pack_count = len([p for p in packs_dir.iterdir() if p.is_dir()]) if packs_dir.is_dir() else 0

    print("-" * 64)
    print(f"[1] KUAL / 扩展目录 (extensions) : {'已存在' if has_kual else '未检测到'}")
    print(f"[2] MRPI 包管理器 (mrpackages)   : {'已存在' if has_mrpi else '未检测到'}")
    print(f"[3] KOReader 阅读器              : {'✅ 已安装' if has_koreader else '❌ 未安装'}")
    print(f"[4] 墨芽启蒙插件 (inksprout)     : {'✅ 已安装' if has_inksprout else '未安装'}")
    if has_inksprout:
        print(f"    - 已有学习记录 (sync/)       : {'是（升级时必须保留）' if has_sync else '暂无'}")
        print(f"    - 已安装外挂扩展包 (packs/)  : {pack_count} 个")

    if fw_hint:
        jb_msg, ko_arch = recommend_jailbreak(fw_hint)
        print("-" * 64)
        print(f"用户输入固件版本 : {fw_hint}")
        print(f"越狱路线建议     : {jb_msg}")
        print(f"KOReader 架构包  : {ko_arch}")

    print("-" * 64)
    print("【下一步精准行动建议】")
    if has_koreader and not has_inksprout:
        print("-> STAGE_READY_FOR_INKSPROUT: KOReader 已就绪！可直接运行 python3 install_to_kindle.py 一键安装墨芽启蒙。")
    elif has_koreader and has_inksprout:
        print("-> STAGE_UPGRADE_INKSPROUT: 已安装墨芽启蒙，可运行 python3 install_to_kindle.py 安全升级（保留 sync/ 与 packs/）。")
    elif has_kual or has_mrpi:
        print("-> STAGE_INSTALL_KOREADER: 已检测到 KUAL/MRPI，请按文档安装对应架构的 KOReader（5.16.3+ 选 kindlehf，旧版选 kindlepw2）。")
    else:
        print("-> STAGE_NEED_JAILBREAK: 尚未检测到越狱与 KOReader。请先让用户在 Kindle「设置 → 设备选项 → 设备信息」查看固件号，再传入 --fw <版本号> 获取匹配越狱方案。")
    print("=" * 64)


def main():
    args = sys.argv[1:]
    fw_hint = ""
    target_path = None

    i = 0
    while i < len(args):
        if args[i] == "--fw" and i + 1 < len(args):
            fw_hint = args[i + 1]
            i += 2
        else:
            target_path = Path(args[i]).expanduser().resolve()
            i += 1

    if target_path:
        if not target_path.exists():
            print(f"[错误] 路径不存在：{target_path}")
            sys.exit(1)
        inspect_kindle(target_path, fw_hint)
        return

    vols = find_kindle_volumes()
    if not vols:
        print("[未检测到 Kindle] 未自动找到已挂载的 Kindle 磁盘。")
        if fw_hint:
            jb_msg, ko_arch = recommend_jailbreak(fw_hint)
            print(f"固件 {fw_hint} 离线预判：{jb_msg}")
            print(f"对应 KOReader 架构：{ko_arch}")
        print("请确认：1) 使用可传数据的 USB 线连接电脑；2) Kindle 上已退出 KOReader；3) 或手动传入路径。")
        sys.exit(1)

    inspect_kindle(vols[0], fw_hint)


if __name__ == "__main__":
    main()
