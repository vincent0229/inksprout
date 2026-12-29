# AI 智能体人机协作 SOP：辅助用户完成 Kindle 越狱、KOReader 与墨芽安装

> **适用智能体**：WorkBuddy、豆包桌面端、Cursor、Claude Code 及任意具备本地文件/终端能力的桌面 AI 助手。  
> **核心理念**：AI 负责「自动化体检 + 固件分流 + 精确文件拷贝与防误操作校验」，人类只负责「在 Kindle 屏幕上点按与重启」。**严格执行每一步的暂停点（Human-in-the-Loop），绝不跳步、绝不乱删系统文件。**

---

## 0. 安全红线（必须严格遵守）
1. **禁止覆盖整个 `koreader/` 或 `system/` 目录**：操作任何插件时仅合并目标子目录。
2. **保护升级数据**：只要发现 Kindle 上已存在 `koreader/plugins/inksprout.koplugin/sync/` 或 `packs/`，**绝对禁止删除**。
3. **防静默升级铁律**：在任何阶段只要检测到 Kindle 根目录存在 `update*.bin*` 残留文件，立即提醒用户并征得同意后删除，并反复确认 Kindle 已开启飞行模式。
4. **架构零容错**：安装 KOReader 前必须确认固件版本：`>= 5.16.3` 必须使用 **`kindlehf`**，`< 5.16.3` 使用 **`kindlepw2`**。

---

## 1. 标准 5 步执行状态机

### Step 0：一键环境体检（必做第一步）
请先引导用户用数据线将 Kindle 连接电脑（若已在 KOReader 中需先退出回 Kindle 主页），然后运行本包自带的零依赖体检脚本：

```bash
python3 scripts/kindle_doctor.py
# 如果用户已报出固件号（例如 5.16.21），直接传入：
python3 scripts/kindle_doctor.py --fw 5.16.21
```

根据脚本输出的 `STAGE_*` 状态码自动分流：
- **`STAGE_READY_FOR_INKSPROUT` / `STAGE_UPGRADE_INKSPROUT`**：Kindle 已有 KOReader！直接跳至 **Step 4** 一键安装墨芽，全程不超过 1 分钟。
- **`STAGE_INSTALL_KOREADER`**：已越狱且有 KUAL/MRPI，直接跳至 **Step 3** 安装 KOReader。
- **`STAGE_NEED_JAILBREAK`**：尚未越狱，进入 **Step 1**。

---

### Step 1：确认固件版本与匹配越狱路线（暂停等用户回复）
如果用户尚未提供固件版本，请用大白话发出**唯一指令**：
> 「请先在 Kindle 上打开**飞行模式**，然后点右上角 `三个点 → 设置 → 设备选项 → 设备信息`，把屏幕上显示的**固件版本**（比如 `5.16.21`）和**机型**发给我。」

拿到固件号后，再次运行 `python3 scripts/kindle_doctor.py --fw <固件号>`，按结果告知用户：
- `< 5.18.1`：走 **WinterBreak** 方案（参考 `kindlemodding.org`）；
- `5.18.1 ~ 5.18.5.0.1`：走 **AdBreak** 方案（需确认设备可开启广告/特惠模式）；
- `> 5.18.5`：告知用户当前固件暂不可越狱，务必保持飞行模式等待社区更新，**立刻终止流程，不要尝试强行越狱**。

---

### Step 2：辅助越狱、Hotfix 与 MRPI/KUAL 文件拷贝
当用户从社区下载好对应的压缩包（越狱包、Hotfix、MRPI、KUAL）后，**AI 自动接管所有容易出错的电脑端文件操作**：
1. 校验用户下载的压缩包是否完整（不要在 Kindle 里直接放 `.zip` 文件，必须在电脑端解压后拷贝内部对应目录）。
2. 自动清理 macOS 产生的 `._*` 隐藏垃圾文件。
3. 按阶段分别拷贝：
   - **越狱文件** → 拷贝到 Kindle 根目录 → **暂停，提示用户安全弹出并在 Kindle 触发越狱**；
   - **Hotfix（`Update_hotfix_*.bin`）** → 拷贝到 Kindle 根目录 → **暂停，提示用户在 Kindle「设置 → 更新您的 Kindle」完成打补丁**；
   - **MRPI + KUAL** → 将 `extensions/` 和 `mrpackages/` 拷入 Kindle 根目录，并将 `Update_KUALBooklet_*_install.bin` 放入 `mrpackages/` → **暂停，提示用户安全弹出并在 Kindle 主页搜索框输入 `;log mrpi` 回车安装**。

---

### Step 3：自动化安装 KOReader（核对架构！）
1. 检查用户下载的 KOReader 压缩包文件名是否与 Step 1 的架构匹配：
   - 固件 `>= 5.16.3`：文件名必须包含 `kindlehf`；
   - 固件 `< 5.16.3`：文件名必须包含 `kindlepw2`。
   - **如果不匹配，立即拦截并提醒用户重新下载正确版本**。
2. 在电脑端解压后：
   - 将 `koreader/` 文件夹复制到 `<KindleRoot>/koreader/`；
   - 将 `extensions/koreader/` 复制到 `<KindleRoot>/extensions/koreader/`（**合并复制，切勿删除原有 `extensions/` 下的 MRInstaller 等目录**）；
   - 清理 `._*` 隐藏文件。
3. **暂停并校验**：提示用户安全弹出 Kindle，在书库点开 **KUAL → KOReader → Start KOReader**。确认能进入 KOReader 文件管理器后，再退出 KOReader 重连电脑进入 Step 4。

---

### Step 4：一键安装「墨芽亲子启蒙」
Kindle 重连电脑后，直接执行本包根目录的零依赖安装器：

```bash
python3 install_to_kindle.py
```

校验输出 `✅ 安装成功` 后，提醒用户安全弹出 Kindle，打开 **KOReader → 顶部菜单 → 工具图标 → 墨芽启蒙** 即可开始使用！
