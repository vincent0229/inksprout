# InkSprout（墨芽亲子启蒙）

> **Offline-First E-Ink Early Learning System for Kindle / KOReader**  
> 基于越狱 Kindle 墨水屏的离线优先亲子启蒙系统：Leitner 记忆曲线调度 + 家庭角色协同 + 离线轻看板 + USB 双向同步分析看板。

---

## 核心理念与架构

Kindle 长期处于**离线飞行模式**最省电、最稳定、也能避免固件自动升级破坏越狱环境；而电脑端（Mac/Linux）最适合做内容生产和成长数据分析。**InkSprout** 采用 **Offline-First + Sync-on-USB** 架构打通两端：

```mermaid
flowchart LR
    subgraph Kindle["Kindle 离线端（KOReader 插件）"]
        K1["墨芽启蒙 inksprout.koplugin"]
        K2["本地 Leitner 5盒记忆曲线调度"]
        K3["离线成长轻看板 + 15分钟护眼锁"]
        K4["sync/events.jsonl + srs_state.json"]
        K1 --> K2 --> K4
        K4 --> K3
    end

    subgraph Host["电脑仓库端（Python 零重依赖）"]
        M1["CSV 课程表 + 家庭角色配置"]
        M2["600×800 墨水屏制卡引擎"]
        M3["sync_kindle.sh 双向同步"]
        M4["单文件交互式 HTML 成长看板"]
        M1 --> M2 --> M3
        M3 --> M4
    end

    K4 -- "USB 插入：Pull 拉取日志归档" --> M3
    M3 -- "USB 同步：Push 新卡片 + 校准时钟与 SRS" --> K1
```

---

## 核心特性

- **100% 离线运行**：所有卡片预先渲染为 `600×800` 高对比度灰度 PNG，不依赖 Kindle 中文字体，零乱码、低功耗。
- **艾宾浩斯 / Leitner 5 盒记忆曲线**：自动按 `1 → 3 → 7 → 15 → 30 天` 间隔调度到期复习卡片，答对升级、答错回落 Box 1。
- **家庭角色协同陪伴**：支持自定义家庭角色（爸爸 / 妈妈 / 奶奶 / 爷爷等，可自由套用孩子喜爱的故事角色），每次学习记录陪伴人，月末生成家庭陪伴榜。
- **双端分层看板**：
  - **Kindle 离线轻看板**：随时查看已探索卡片、长期掌握徽章、今日待复习数，方便隔代带娃掌控进度。
  - **Mac 端最终可视化看板**：USB 同步后生成单文件离线 `dashboard/index.html`，呈现记忆曲线分布、14 天趋势、高频错题本及下阶段内容更新建议。
- **护眼定时锁**：默认单次使用满 15 分钟自动提醒休息。
- **独立插件、和平共存**：插件目录为 `inksprout.koplugin`，可与任意其他 KOReader 插件共存互不覆盖。

---

## 目录结构

```text
inksprout/
├── config/
│   ├── family.example.json          # 家庭角色与护眼参数模板（可复制为 family.local.json 自定义，已 gitignore）
├── curriculum/
│   ├── cn_stage1.csv                # 3–4 岁语文象形/生活高频识字库（30 字）
│   ├── en_stage1.csv                # 3–4 岁英语场景词卡与亲子动作短句（30 词）
│   └── math_stage1.csv              # 3–4 岁数感、比大小、5 以内分合与找规律（20 题）
├── scripts/
│   ├── build_cards.py               # Python + Pillow 墨水屏制卡引擎（输出 600×800 PNG + Lua 数据表）
│   ├── srs_engine.py                # Leitner 5 盒记忆曲线与诊断引擎
│   ├── build_dashboard.py           # 单文件交互式 HTML 看板生成器
│   └── sync_kindle.sh               # 一键 USB 双向同步脚本
├── koreader_plugin/
│   └── inksprout.koplugin/          # 独立 KOReader 离线插件（含零依赖纯 Lua JSON 编解码器）
└── data/
    └── sample_events.jsonl          # 演示日志（用于直接预览看板效果）
```

---

## 快速上手

### 1. 环境准备
- 已越狱并安装 **KOReader** 的触屏 Kindle
- macOS / Linux + Python 3 + Pillow：
  ```bash
  pip3 install pillow
  ```

### 2. 自定义家庭角色（可选）
复制模板文件为本地私有配置（已被 `.gitignore` 忽略，不会泄露隐私）：
```bash
cp config/family.example.json config/family.local.json
```
编辑 `config/family.local.json`，修改宝宝昵称、生日、陪伴角色名称、鼓励语和单次护眼时长。

### 3. 本地生成卡片与预览看板
```bash
python3 scripts/build_cards.py
python3 scripts/build_dashboard.py --sample
open dashboard/index.html
```

### 4. 连接 Kindle 一键双向同步
用 USB 数据线连接 Kindle（确保挂载在 `/Volumes/Kindle`）后运行：
```bash
chmod +x scripts/sync_kindle.sh
./scripts/sync_kindle.sh
```
安全弹出 Kindle 后，打开 **KOReader → 工具菜单 → 更多工具 → 墨芽启蒙** 即可开始每日任务。

---

## 如何扩展自己的内容库？

只需在 `curriculum/` 目录下按模板编辑或新增 `cn_*.csv`、`en_*.csv`、`math_*.csv`、`safety_*.csv`、`science_*.csv`，再次运行 `./scripts/sync_kindle.sh` 即可自动渲染新卡片并增量同步到 Kindle，已有的学习进度与记忆曲线状态完全保留。

---

## 社区开源版 vs 增值内容与定制服务（Open-Core）

**InkSprout** 的核心引擎、KOReader 插件、记忆曲线调度、星期轮换课表与 Mac 成长看板均以 **MIT 协议永久开源免费**；同时为不熟悉代码环境或希望持续获取精品插画词库的家庭提供可选增值服务：

| 对比项 | 开源社区版（本仓库 · 免费） | 增值内容包 & 家庭定制（可选） |
| :--- | :--- | :--- |
| **核心引擎与插件** | 完整开源（含 SRS、护眼锁、周课表、看板） | 与社区版完全一致 |
| **内置课程内容** | 5 大模块 110 张 Stage 1 体验卡（语/数/英/安全/科普） | 3–6 岁分龄进阶包（300–800 字、短句阅读、自然拼读、专题科普 + 原创黑白简笔画插画） |
| **部署方式** | 自行运行 Python 脚本生成并同步 | 提供**开箱即用成品包**（免装 Python，直接拖进 Kindle）及远程部署指导 |
| **家庭专属定制** | 通过编辑 `family.local.json` 自助配置 | 1v1 定制宝宝专属称呼、鼓励语及家庭照片四格看图说话卡 |

> 如需获取免折腾成品包、分龄进阶词库或家庭专属定制，欢迎关注小红书账号：**「墨芽亲子启蒙」**（筹备上线中，后续更新主页链接）。

---

## 来源说明与致谢（Credits & Attribution）

本项目的 Kindle 离线墨水屏交互思路与 `600×800` 预渲染图卡架构，受启发于优秀的 Kindle 越狱亲子插件 **「乖乖小乐园（Sprout，v3.1.0）」**，特此向原作者致谢！

- **单入口无缝融合**：`InkSprout（inksprout.koplugin）` 作为唯一 KOReader 菜单入口，支持通过可选本地扩展包目录 `packs/sprout/` 无缝挂载「乖乖小乐园」的全部 13 大板块（国学读本、数独、迷宫、记忆翻牌、逻辑小侦探等），统一护眼计时、统一返回墨芽主菜单，并将闯关记录打通至 `sync/events.jsonl` 与 Mac 看板；同时彻底移除重复菜单。
- **开源合规说明**：原版「乖乖小乐园」安装包内的国学底本、汉字笔顺及部分图库素材带有各自许可声明（含“限家庭自用”条款），且压缩包体积超过 100MB。因此本开源仓库**不包含**原版「乖乖小乐园」的任何代码或图片素材；如果你已通过其官方渠道获取原版安装包，只需将压缩包放在仓库根目录后运行 `./scripts/sync_kindle.sh`，脚本会自动将其融合挂载到 Kindle 的 `inksprout.koplugin/packs/sprout/` 目录。

---

## License

[MIT License](./LICENSE)
