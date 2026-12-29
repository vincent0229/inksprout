<p align="center">
  <img src="./assets/logo.svg" width="110" alt="InkSprout Logo" />
</p>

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

- **100% 离线全屏绘本体验**：所有首页、科目分类网格与卡片预先渲染为 `600×800` 高对比度灰度 PNG（内置原创 2× 超采样矢量简笔画引擎，支持放入 `assets/illustrations/<card_id>.png` 自动覆盖），无弹窗叠层反馈，不依赖 Kindle 中文字体，零乱码、低功耗。
- **艾宾浩斯 / Leitner 5 盒记忆曲线**：自动按 `1 → 3 → 7 → 15 → 30 天` 间隔调度到期复习卡片，答对升级、答错回落 Box 1。
- **主题双模式学习**：语/英支持按主题「自由翻看（上一张/下一张）」与「看图闯关（计入记忆曲线）」双模式；数学支持点数认数、比大小、加减法、找规律图形化分类小站。
- **热插拔扩展包底座（`packs/`）**：支持将独立分龄课程包或扩展模块直接拖入 `inksprout.koplugin/packs/<pack_id>/` 自动识别加载，升级核心引擎时不覆盖已装扩展包与 `sync/` 学习记录。
- **家庭角色协同陪伴**：支持首页一键切换陪伴角色（爸爸 / 妈妈 / 奶奶 / 爷爷等），每次学习记录陪伴人，月末生成家庭陪伴榜。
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

### 1. 环境准备（还没越狱或未装 KOReader？）
- 需要一台已越狱并安装 **KOReader** 的触屏 Kindle。
- **免费保姆自助指南**：如果你手里是还没越狱的吃灰 Kindle，请直接阅读 [Kindle 越狱与 KOReader 保姆级自助指南](./docs/KINDLE_JAILBREAK_KOREADER_GUIDE.md)，或直接把离线包丢给 WorkBuddy 等桌面智能体按 [AI 人机协作安装 SOP](./docs/AI_KINDLE_PREP_SOP.md)（配合 `scripts/kindle_doctor.py` 一键体检）协助完成。
- macOS / Linux + Python 3 + Pillow（仅自行修改 CSV 重新制卡时需要；直接用离线成品包可免装 Python）：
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

### 5. 生成免联网离线安装包（支持丢给 AI 智能体一键代装）
为无法访问 GitHub 或不熟悉 Python 的家长提供纯净脱敏离线包（自动使用 `family.example.json`，内含 `AI_INSTALL_GUIDE.md` 与跨平台零依赖 `install_to_kindle.py`）：
```bash
./scripts/build_release.sh v1.1.0
```
生成的离线压缩包位于 `dist/InkSprout-墨芽亲子启蒙-v1.1.0-离线安装包.zip`。

---

## 如何扩展自己的内容库？

- **方式一（CSV 源码扩展）**：在 `curriculum/` 目录下按模板编辑或新增 `cn_*.csv`、`en_*.csv`、`math_*.csv`、`safety_*.csv`、`science_*.csv`，运行 `./scripts/sync_kindle.sh` 自动渲染并增量同步。
- **方式二（`packs/` 热插拔扩展包）**：将独立的课程包目录（包含 `pack.lua` 与 `art/*.png`）直接放入 Kindle 的 `koreader/plugins/inksprout.koplugin/packs/<pack_id>/`，重启 KOReader 即可自动合并进记忆曲线与科目题库，核心升级时自动保留。

---

## 社区开源版 vs 增值内容与定制服务（Open-Core）

**InkSprout** 的核心引擎、KOReader 插件、记忆曲线调度、星期轮换课表与 Mac 成长看板均以 **MIT 协议永久开源免费**；同时为不熟悉代码环境或希望持续获取精品插画词库的家庭提供可选增值服务：

| 对比项 | 开源社区版（本仓库 · 免费） | 增值内容包 & 家庭定制（可选） |
| :--- | :--- | :--- |
| **核心引擎与插件** | 完整开源（含 SRS、护眼锁、周课表、看板） | 与社区版完全一致 |
| **内置课程内容** | 5 大模块 110 张 Stage 1 体验卡（语/数/英/安全/科普） | 3–6 岁分龄进阶包（300–800 字、短句阅读、自然拼读、专题科普 + 原创黑白简笔画插画） |
| **部署与上手方式** | 自行运行脚本，或使用免费离线包 + 保姆自助指南 / AI 辅助安装器 | 原则上不提供 1v1 代装；周末/节假日视档期开放极少量高价 VIP 远程预约 |
| **家庭专属定制** | 通过编辑 `family.local.json` 自助配置 | 1v1 定制宝宝专属称呼、鼓励语及家庭照片四格看图说话卡 |

> 如需获取免折腾成品包、分龄进阶词库或家庭专属定制，欢迎关注小红书账号：**「墨芽亲子启蒙」**（筹备上线中，后续更新主页链接）。

---

## 来源灵感与致谢（Inspiration & Credits）

本项目在 Kindle 墨水屏上采用 `600×800` 预渲染静态图卡 + 触控热点交互的离线设计思路，受启发于优秀的 Kindle 亲子插件 **「乖乖小乐园（Sprout）」**，特此向原作者致谢。

本仓库中的所有插件源码、制卡引擎、Leitner 记忆曲线算法、星期轮换课表、Mac 成长看板及 5 大模块课程内容均为 **100% 独立原创设计**，以 MIT 协议完全开源，不依赖任何第三方私有资源包，开箱即用。

---

## License

[MIT License](./LICENSE)
