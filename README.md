# Rover Stock+

[简体中文](#简体中文) · [English](#english) · [界面预览 / Screenshots](#界面预览)

## 简体中文

Rover Stock+ 是基于原厂 **Android 11 / Wear OS 3.5** 的非官方增强固件。你可以在首次开机时选择中国版或国际版配对，按表盘搭配系统主题色，在手表上管理后续更新。

**语言支持** · 首次开机选择“中国版”或“国际版”决定配对方式。即使选择国际版或将系统语言设为英文，**主题颜色、Rover 更新等自制应用仍以中文为主**，部分按钮、确认提示和错误信息会显示中文。

**[下载 1.13 R4 和 SHA-256 校验文件](https://github.com/LumiaKcy/Rover-Stock-Plus/releases/tag/v261231V113-R4)** · [中文刷机指南](patches/flash-261231-r4/README.txt) · [工具源码与测试](patches/flash-261231-r4/) · [反馈问题](https://github.com/LumiaKcy/Rover-Stock-Plus/issues)

> [!WARNING]
> 本页的刷机指南针对 **TicWatch Pro 3 LTE（设备代号 `rover`）**。请核实设备代号和底层固件，勿仅凭商品名判断兼容性。
> 解锁和刷入都会清空数据。实验性 `flash-all` 会写入启动链和基带，可能导致永久变砖，甚至无法再进入 Fastboot。

[查看界面预览](#界面预览)

### 1.13 有哪些变化？

| 功能 | 使用体验 |
| --- | --- |
| 配对方式 | 首次开机可选国际版或中国版。中国版兼容手机端旧版表盘、常亮和倾斜唤醒指令。切换版本需恢复出厂设置。 |
| 主题与界面 | 保留原版蓝，新增八种配色，可跟随表盘推荐。控制中心、通知、充电和设置等界面采用 Wear OS 7 风格，系统仍为 Wear OS 3.5。 |
| 应用列表 | 支持三列网格。长按空白处进入排序，拖动应用后双击空白处结束。 |
| 安装与更新 | 系统安装器保留来源授权和操作确认。内置 Rover 更新 2.3 和 Rover Recovery 1.0，可管理适配当前机型与基线的更新包。 |

### 应该下载哪个包？

- **正在正常使用 1.13** — 无需重刷。R4 改进了电脑端启动器、电量检查和分片写入结果校验，20 个分区镜像与 R3 相同，OTA 基线保持不变。
- **准备全新刷入** — 先读[完整指南](patches/flash-261231-r4/README.txt)。在 [R4 发布页](https://github.com/LumiaKcy/Rover-Stock-Plus/releases/tag/v261231V113-R4) 下载以 `fastboot-R4.zip` 结尾的完整包及对应的 `.sha256`，核验后解压到新目录。请勿用 Recovery 安装此 ZIP，也不要混用旧脚本。
- **仍在使用 261212** — 旧版的[中国版配对实验教程](cn-pairing/README.md)仅适用于 261212，未经真机验证且需要清空手表。1.13 已内置配对选择。

### 刷入前请确认

先同步健康数据、备份文件并确认 eSIM 恢复方式。准备好匹配的原厂救援方案、Python 3.9+ 和完整 Android SDK Platform Tools。确认电量至少 70%，先运行 `check` 离线检查，再按指南进入 Fastboot 运行 `diagnose`。无法确认底层固件匹配时请停止。

修改版 vbmeta 降低了启动完整性保护，Recovery 额外信任作者的更新证书。请勿重新上锁。若写入中断，保持供电并留在 Fastboot，不要重启或拔线。

**验证范围** · 已完成离线模拟和本机 Fastboot 回环测试。原生 Windows、从原厂完整刷入以及刷入后的 LTE、eSIM、双层屏、持久模式和配对尚未验证。

### 源码与许可

[R4 刷机工具](patches/flash-261231-r4/)中的自有脚本、测试和文档采用 [Apache-2.0](patches/flash-261231-r4/LICENSE)。[复现说明](patches/flash-261231-r4/复现说明.md)介绍如何用自行准备的 R3 包重打包和测试。GitHub 自动生成的 Source code 压缩包不含固件。Release 中的固件和第三方素材不在上述许可范围内。

## English

Rover Stock+ is unofficial firmware based on stock **Android 11 / Wear OS 3.5**. Choose a pairing mode at first boot, match the system colors to your watch face and manage updates on your watch.

**Language support** · International and China modes control how the watch pairs with your phone. **Custom apps such as Theme Colors (主题颜色) and Rover Updater (Rover 更新) are still primarily in Chinese**, even with international pairing or English selected as the system language. Some buttons, confirmation prompts and error messages appear in Chinese.

**[Download 1.13 R4 and its SHA-256 checksum](https://github.com/LumiaKcy/Rover-Stock-Plus/releases/tag/v261231V113-R4)** · [Flashing guide (English quick guide at the end)](patches/flash-261231-r4/README.txt) · [Source and tests](patches/flash-261231-r4/) · [Report an issue](https://github.com/LumiaKcy/Rover-Stock-Plus/issues) · [Screenshots](#界面预览)

> [!WARNING]
> This guide covers the **TicWatch Pro 3 LTE (codename `rover`)**. Verify the codename and underlying firmware before relying on a product name.
> Unlocking the bootloader and flashing each erase all data. Experimental `flash-all` writes the boot chain and modem firmware. It can permanently brick the watch and leave Fastboot inaccessible.

### What's new in 1.13?

| Feature | What you can do |
| --- | --- |
| Pairing | Choose International or China at first boot. China mode accepts legacy phone commands for watch faces, always-on display and tilt-to-wake. Switching modes requires a factory reset. |
| Themes and interface | Keep the original blue or choose from eight additional colors, including watch face recommendations. Quick settings, notifications, charging and settings take inspiration from Wear OS 7. The OS remains Wear OS 3.5. |
| Apps | Use a three-column grid. Touch and hold an empty area to start reordering, drag apps into place, then double-tap an empty area to finish. |
| Installation and updates | The installer retains per-source permissions and confirmation prompts. Rover Updater 2.3 and Rover Recovery 1.0 support update packages that match your device and firmware baseline. |

### Which download do I need?

- **Already running 1.13 without problems?** No need to reflash. R4 improves desktop launchers, battery checks and verification of each chunk written by Fastboot. All 20 images match R3 and the OTA baseline is unchanged.
- **Installing from scratch?** Read the [guide](patches/flash-261231-r4/README.txt). Download the full ZIP ending in `fastboot-R4.zip` and its `.sha256` file from the [R4 release](https://github.com/LumiaKcy/Rover-Stock-Plus/releases/tag/v261231V113-R4). Verify the checksum and extract to a fresh folder. Never install this ZIP through Recovery or mix it with older scripts.
- **Still on 261212?** The [experimental China pairing guide](cn-pairing/README.md) applies only to 261212. It requires a wipe and has not been tested on hardware. Version 1.13 includes the pairing choice.

### Before flashing

Sync health data, back up files and confirm how to restore your eSIM. Have a recovery plan for your exact stock firmware, Python 3.9+ and the full Android SDK Platform Tools ready. Confirm at least 70% charge. Run `check` offline, then follow the guide to enter Fastboot and run `diagnose`. Stop if you cannot verify firmware compatibility.

Modified vbmeta reduces boot integrity protection. Recovery also trusts the author's update certificate. Never relock the bootloader. If a write is interrupted, keep the watch powered in Fastboot. Do not reboot or disconnect it.

**Testing** · Offline simulations and local Fastboot loopback tests are complete. Native Windows and a full installation from stock remain unverified, as do LTE, eSIM, the dual-layer display, Essential Mode and pairing after that installation.

### Source and license

The project's own [R4 flashing scripts, tests and documentation](patches/flash-261231-r4/) use [Apache-2.0](patches/flash-261231-r4/LICENSE). The [build and test notes (Chinese)](patches/flash-261231-r4/复现说明.md) explain how to repackage an R3 ZIP you supply. GitHub's automatic source archives contain no firmware. The license excludes release firmware and third-party assets.

## 界面预览

**Screenshots**

以下四组图片来自开发阶段，通知使用测试数据。模拟器画面和设计原型与 1.13 实机可能有细节差异。

These four previews show development builds and test notifications. The emulator screenshots and prototypes may differ from 1.13 on a physical watch.

**应用列表与三列网格** · 在 1.9 模拟器总览中，右上角是列表，左下角是网格。

**App list and three-column grid** · The 1.9 emulator overview shows the list at the top right and the grid at the bottom left.

![应用列表与网格、测试通知、充电、设置和媒体界面 / App list and grid](docs/screenshots/app-list-grid.png)

**控制中心** · 下排展示下拉控制中心时音乐条的位置变化。上排左一为 Wear OS 7 模拟器参考，其余为模拟画面。

**Quick settings** · The bottom row shows how the music bar moves as you swipe down. The top left is a Wear OS 7 emulator reference. The other views are simulations.

![控制中心下拉过程和不同主题下的音乐控件 / Quick settings and music bar](docs/screenshots/control-center.png)

**通知** · 对比 1.9（上排）和 1.10（下排）模拟器中不同背景的应用图标，左列展示方形底色的修复效果。

**Notifications** · Compare app icons in the 1.9 emulator (top) and 1.10 (bottom). The left column shows the fix for square icon backgrounds.

![三种应用图标在通知卡片上的显示对比 / Notification icons](docs/screenshots/notifications.png)

**充电界面** · 依次展示常规电量、低电量和充满电三种状态。中列为 Rover 改版原型，右列为 Wear OS 7 参考。

**Charging** · The rows show normal, low and full battery levels. The middle column shows the Rover prototype and the right column shows the Wear OS 7 reference.

<img src="docs/screenshots/charging.png" width="520" alt="充电时钟、电量圆环和接通电源时的动画分帧对比 / Charging screens and animation frames">


**按表盘推荐主题色** · 上排显示表盘推荐的颜色，下排展示切换后的效果。以下为模拟器截图。

**Watch face colors** · The top row shows the suggested colors for five watch faces. The bottom row shows the results in the emulator.

![五款表盘分别推荐青色、黄绿、青色、橙色和黄绿色主题 / Watch face color suggestions](docs/screenshots/theme-colors.png)

**媒体控制** · 左侧为真机未播放状态，中间和右侧分别模拟播放与暂停时的控件变化。

**Media controls** · The idle screen on the left is from a physical watch. The center and right views simulate playback and pause.

![媒体播放器的空闲、播放和暂停三种状态 / Media playback controls](docs/screenshots/media-player.png)

## 修改与二次开发 · Modification & Contributions

欢迎在 [Apache-2.0](patches/flash-261231-r4/LICENSE) 许可范围内 Fork、修改、移植、翻译和重新发布本项目采用该许可的开源组件。

- 欢迎提交 Pull Request，尤其是英文及其他语言的本地化适配、问题修复和新功能。
- 重新发布时，请附上许可文本，保留适用的原作者署名和版权声明，并在修改过的文件中明确标注改动。
- 请清楚标明第三方修改版，避免让用户误以为是本项目的官方发布。
- 第三方固件、应用和素材的权利归各自权利人所有。本说明不授予这些内容的修改或再分发权限。

**Modifications and contributions are welcome!**

Feel free to fork, modify, port, translate and redistribute the project's open-source components covered by the [Apache License 2.0](patches/flash-261231-r4/LICENSE) under its terms.

- We welcome pull requests, especially for English and other language translations, bug fixes and new features.
- When redistributing, include a copy of the license, retain applicable attribution and copyright notices, and clearly mark the changes in each modified file.
- Label unofficial builds clearly so users can distinguish them from official project releases.
- Rights to third-party firmware, applications and assets remain with their respective owners. This notice grants no permission to modify or redistribute those materials.
