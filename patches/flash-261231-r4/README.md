# Rover Stock+ 刷机工具 R4

适用于 TicWatch Pro 3 LTE（rover），RMRL.240228.002-Mod-261231V113。R4 仅修订工具和说明，20 个镜像与 R3 相同，保留 OTA 1.13 基线。

**解锁和刷入均清空数据。flash-all 可能永久变砖。** 请先读[完整中文指南](README.txt)。使用 [Release](https://github.com/LumiaKcy/Rover-Stock-Plus/releases/tag/v261231V113-R4) 的完整 Fastboot ZIP，核对 SHA-256 后解压到新目录。GitHub 自动生成的源码压缩包不含固件。

## 源码和测试

- rover.py 负责设备检查、刷写与回执校验。package.py 从 launcher.bat.in 和内置 Shell 模板生成入口。
- [打包与离线测试](复现说明.md)需要自行准备指定的 R3 成品。这里提供从 R3 重打包的方法，未提供从 Android 源码编译固件的流程。
- 离线测试覆盖异常回执、模拟设备和本机 Fastboot 回环。原生 Windows、从原厂完整刷入、刷后 LTE、eSIM、双层屏和配对均未验证。

本目录的自有脚本、测试与文档采用 [Apache License 2.0](LICENSE)。许可不涵盖 Release 固件、第三方程序、图形、字体、音频、镜像或 Android SDK。固件含 Google、Mobvoi、Qualcomm 等厂商组件及 Pixel Watch 图形，各自权利归原权利人所有。
