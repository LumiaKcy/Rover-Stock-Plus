# Rover Stock+

Rover Stock+ 是基于原厂 **Android 11 / Wear OS 3.5** 的非官方增强固件。你可以在首次开机时选择中国版或国际版配对，按表盘搭配系统主题色，在手表上管理后续更新。

**[下载 1.13 R4 和 SHA-256 校验文件](https://github.com/LumiaKcy/Rover-Stock-Plus/releases/tag/v261231V113-R4)** · [中文刷机指南](patches/flash-261231-r4/README.txt) · [工具源码与测试](patches/flash-261231-r4/) · [反馈问题](https://github.com/LumiaKcy/Rover-Stock-Plus/issues)

> [!WARNING]
> 本页的刷机指南针对 **TicWatch Pro 3 LTE（设备代号 `rover`）**。请核实设备代号和底层固件，勿仅凭商品名判断兼容性。
> 解锁和刷入都会清空数据。实验性 `flash-all` 会写入启动链和基带，可能导致永久变砖，甚至无法再进入 Fastboot。

## 界面预览

以下四组图片来自开发阶段，通知使用测试数据。模拟器画面和设计原型与 1.13 实机可能有细节差异。

**应用列表与三列网格** · 在 1.9 模拟器总览中，右上角是列表，左下角是网格。

![应用列表与网格、测试通知、充电、设置和媒体界面](docs/screenshots/app-list-grid.png)

**控制中心** · 下排展示下拉控制中心时音乐条的位置变化。上排左一为 Wear OS 7 模拟器参考，其余为模拟画面。

![控制中心下拉过程和不同主题下的音乐控件](docs/screenshots/control-center.png)

**通知** · 对比 1.9（上排）和 1.10（下排）模拟器中不同背景的应用图标，左列展示方形底色的修复效果。

![三种应用图标在通知卡片上的显示对比](docs/screenshots/notifications.png)

**充电界面** · 依次展示常规电量、低电量和充满电三种状态。中列为 Rover 改版原型，右列为 Wear OS 7 参考。

<img src="docs/screenshots/charging.png" width="520" alt="充电时钟、电量圆环和接通电源时的动画分帧对比">


**按表盘推荐主题色** · 上排显示表盘推荐的颜色，下排展示切换后的效果。以下为模拟器截图。

![五款表盘分别推荐青色、黄绿、青色、橙色和黄绿色主题](docs/screenshots/theme-colors.png)

**媒体控制** · 左侧为真机未播放状态，中间和右侧分别模拟播放与暂停时的控件变化。

![媒体播放器的空闲、播放和暂停三种状态](docs/screenshots/media-player.png)

## 1.13 有哪些变化？

| 功能 | 使用体验 |
| --- | --- |
| 配对方式 | 首次开机可选国际版或中国版。中国版兼容手机端旧版表盘、常亮和倾斜唤醒指令。切换版本需恢复出厂设置。 |
| 主题与界面 | 保留原版蓝，新增八种配色，可跟随表盘推荐。控制中心、通知、充电和设置等界面采用 Wear OS 7 风格，系统仍为 Wear OS 3.5。 |
| 应用列表 | 支持三列网格。长按空白处进入排序，拖动应用后双击空白处结束。 |
| 安装与更新 | 系统安装器保留来源授权和操作确认。内置 Rover 更新 2.3 和 Rover Recovery 1.0，可管理适配当前机型与基线的更新包。 |

## 应该下载哪个包？

- **正在正常使用 1.13** — 无需重刷。R4 改进了电脑端启动器、电量检查和分片写入结果校验，20 个分区镜像与 R3 相同，OTA 基线保持不变。
- **准备全新刷入** — 先读[完整指南](patches/flash-261231-r4/README.txt)。在 [R4 发布页](https://github.com/LumiaKcy/Rover-Stock-Plus/releases/tag/v261231V113-R4) 下载以 `fastboot-R4.zip` 结尾的完整包及对应的 `.sha256`，核验后解压到新目录。请勿用 Recovery 安装此 ZIP，也不要混用旧脚本。
- **仍在使用 261212** — 旧版的[中国版配对实验教程](cn-pairing/README.md)仅适用于 261212，未经真机验证且需要清空手表。1.13 已内置配对选择。

## 刷入前请确认

先同步健康数据、备份文件并确认 eSIM 恢复方式。准备好匹配的原厂救援方案、Python 3.9+ 和完整 Android SDK Platform Tools。确认电量至少 70%，先运行 `check` 离线检查，再按指南进入 Fastboot 运行 `diagnose`。无法确认底层固件匹配时请停止。

修改版 vbmeta 降低了启动完整性保护，Recovery 额外信任作者的更新证书。请勿重新上锁。若写入中断，保持供电并留在 Fastboot，不要重启或拔线。

**验证范围** · 已完成离线模拟和本机 Fastboot 回环测试。原生 Windows、从原厂完整刷入以及刷入后的 LTE、eSIM、双层屏、持久模式和配对尚未验证。

## 源码与许可

[R4 刷机工具](patches/flash-261231-r4/)中的自有脚本、测试和文档采用 [Apache-2.0](patches/flash-261231-r4/LICENSE)。[复现说明](patches/flash-261231-r4/复现说明.md)介绍如何用自行准备的 R3 包重打包和测试。GitHub 自动生成的 Source code 压缩包不含固件。Release 中的固件和第三方素材不在上述许可范围内。

## English

Rover Stock+ is an unofficial stock-based Wear OS 3.5 firmware project for the TicWatch Pro 3 LTE / Pro X / Pro 3 Ultra LTE family. The [R4 guide](patches/flash-261231-r4/README.txt) covers the **TicWatch Pro 3 LTE (`rover`)**. Check the device codename and firmware before flashing. Both flash modes erase all data, and `flash-all` can permanently brick the watch. If 1.13 already works for you, no reflash is needed.
