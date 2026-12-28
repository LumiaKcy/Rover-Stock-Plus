# 中国版配对（实验性，未经真机测试）

让运行 Rover Stock+ 261212 的 TicWatch Pro 3 LTE，用手机上的“Wear OS by Google 中国版”配对。手机不需要完整的谷歌服务，也不需要 Mobvoi Health。

> [!WARNING]
> **这是实验性方法，配对前必须清空手表。**
> 同样的改动已在一块手表上配对成功，但那次用的是另一个 261212 衍生版本。**本脚本做出的这个镜像还没有在真机上刷过。** 不能接受手表清空或无法开机，请不要尝试。

**English:** Experimental, not yet tested on real hardware. A script that turns the Rover Stock+ 261212 system image you downloaded yourself into one that pairs with the China edition of the Wear OS phone app. It contains no firmware. The same change paired successfully on one watch, but the exact image built here has not been flashed on real hardware yet. Pairing requires a factory reset.

## 适用范围

| 项目 | 要求 |
|---|---|
| 手表 | TicWatch Pro 3 LTE，代号必须是 `rover` |
| 手表系统 | 已正常运行 Rover Stock+ 261212（`RMRL.240228.002-Mod-261212`） |
| Bootloader | 已解锁，并保持解锁 |
| 手机 | 能安装“Wear OS by Google 中国版”（`com.google.android.wearable.app.cn`）的安卓手机 |
| 电脑 | Python 3.9 或更新版、Android SDK Platform Tools、约 3.5 GB 空间，以及能传数据的充电线或底座 |

- **代号不是 `rover` 的手表都不能用**，包括 Pro 3 GPS（`rubyfish`）和 Pro 5（`dace`）。
- 官方原版系统、其他改版系统也不能用，脚本会拒绝。
- 已知成功的手机只有一台：小米 15 Pro 中国版，HyperOS 4，Android 17。不支持 iPhone。

## 原理

**为什么手机不需要完整的谷歌服务：** 国际版配对依赖手机上谷歌服务里的手表连接模块。国行手机带有区域标志，这个模块检测到后会自动停用，所以装了谷歌服务也可能配不上。Wear OS 中国版应用自带一套连接通道，不依赖这个模块，但它只接受中国版身份的手表。

**手表要改什么：** 手表系统里本来就有中国版流程，由系统标志 `cn.google` 控制。脚本只改 `system` 分区里的两处文字：

1. 在 `/system/etc/sysconfig/clockwork.xml` 中加入 `cn.google` 和 `com.google.android.feature.services_updater`。
2. 在 `/system/etc/prop.default` 中注释掉 `ro.oem.companion_package` 和 `ro.oem.companion_digest`。它们指定手表用 Mobvoi Health 配对。去掉后，手表改认默认的 Wear OS 应用，配套数据也不再发给 Mobvoi Health。

首次开机时，系统按标志写入“中国版身份”，手机应用会检查它。所以**刷入后必须恢复出厂，配对才会生效**。

修改是原位等长的，不增删文件，不改任何应用，也不改其他分区。与原版 `system` 相比只有 162 个字节不同。

**依据：**

- **代码分析：** 标志、属性和身份检查的作用，来自对手表固件和手机应用的分析。
- **推断：** 手机端模块自动停用，是根据手表里同一产品的代码推断的，没有逐个机型验证。
- **实测：** 同样的改动在一块手表上配对成功，用的是另一个 261212 衍生版本，见“测试情况”。

## 会失去什么

| 项目 | 变化 |
|---|---|
| Mobvoi Health | 不能再用它配对，健康数据可能无法同步到手机 |
| 谷歌账号 | 设置里的入口会隐藏，Play 商店、Google 钱包等可能无法使用 |
| 天气 | 数据来自谷歌服务器，连不上时没有内容 |
| 隐私 | 至少一个手表系统服务（`TicMcuService`）不再等待 Mobvoi 隐私授权，按已同意处理 |
| 耗电 | 运动自动识别默认开启，个别情况下会打开后台心率，可能更耗电 |
| 手机应用 | 需要同意谷歌条款和百度定位条款，后者会把位置发给百度 |

这些变化主要来自代码分析，没有逐项在真机上确认。

## 第一步：制作镜像

1. 从 [261212 发布页](https://github.com/LumiaKcy/Rover-Stock-Plus/releases/tag/v261212)下载固件 `Rover_11_RMRL.240228.002_PerfMod-261212_fastboot.zip`。
2. 下载本文件夹里的 `make_cn_image.py`，与固件放在一起。
3. 在那个文件夹打开终端，运行下面的命令。Windows 如果找不到 `python`，改用 `py -3`。

```bash
python make_cn_image.py Rover_11_RMRL.240228.002_PerfMod-261212_fastboot.zip cn-output
```

看到“[完成]”后，`cn-output` 里会有：

| 文件 | 用途 |
|---|---|
| `system-cn.img` | 要刷入的中国版镜像 |
| `system-261212-original.img` | 恢复用的原版镜像，**不要删** |
| `SHA256SUMS.txt` | 两个镜像的校验值 |

脚本会核对固件和结果。所有人做出的 `system-cn.img` 都应是：

```text
38ecfddabe0cc5d60e1d82a374079d081aa2a9643546a48ccd6a0643da62972a
```

脚本报“[失败]”就停下，不要改脚本绕过检查。

## 第二步：刷入前确认

- [ ] 手机已装好 Wear OS 中国版，能打开并走到搜索手表的页面。
- [ ] 重要数据已同步，或接受全部丢失。
- [ ] 登录过谷歌账号的，先在手表上移除，避免恢复出厂后要求验证旧账号。
- [ ] 在用 eSIM 的，先问运营商能否重新下载。恢复出厂时不要选择清除 eSIM。
- [ ] 电量 70% 以上，数据线稳定，电脑只连接这一块手表。
- [ ] `cn-output` 里的两个镜像都在。

手表正常开机并授权 USB 调试后，运行：

```bash
adb shell getprop ro.product.device
```

```bash
adb shell getprop ro.build.display.id
```

结果必须是 `rover` 和 `RMRL.240228.002-Mod-261212`。然后进入 Fastboot：

```bash
adb reboot bootloader
```

```bash
fastboot getvar product
```

```bash
fastboot getvar unlocked
```

```bash
fastboot getvar partition-size:system
```

应分别看到 `rover`、`yes` 和 `0x60000000`（前面的 `0x` 可能省略）。**任何一项不符或读不到，就运行 `fastboot reboot` 返回系统，不要继续。** 到这里还没有写入任何内容。

## 第三步：刷入

只写 `system` 一个分区：

```bash
fastboot flash system cn-output/system-cn.img
```

每一段都应显示 `OKAY`，最后显示 `Finished`。

新版 fastboot 可能先提示 `Fetching super … FAILED` 和 `Failed to fetch … super partition`。这块表没有 `super` 分区，**只有这一条探测提示可以忽略**，后面的写入仍须全部成功。

写入成功后重启：

```bash
fastboot reboot
```

先确认手表能正常开机，触摸、双层屏、按键、Wi-Fi 和充电正常。此时身份还是旧的，**先不要测试配对**。有异常就按“恢复”一节写回。

## 第四步：恢复出厂并配对

1. 在手表设置里恢复出厂。**这会清空手表。**
2. 首次开机选简体中文。
3. 手表仍可能提示下载 Mobvoi Health，并显示二维码。**不要扫**，继续走到显示手表名称的页面。
4. 在手机的 Wear OS 中国版里选择同名手表，核对两边的配对码。
5. 等手机完成设置。手表可能在“在手机上完成设置”停留一会儿。

出现以下情况就停止，不要反复清数据：应用提示版本不符或主动解除配对；向导卡住，重试一次仍不行；屏幕、充电或移动网络异常。

## 恢复

**写入中断或失败：** 不要重启手表，不要重新上锁。保持充电并留在 Fastboot，先解决连接问题，再写回原版：

```bash
fastboot flash system cn-output/system-261212-original.img
```

**刷入后不能开机：** 让手表进入 Fastboot，执行同一条命令，再运行 `fastboot reboot`。

**配对过中国版，想改回国际版：** 写回原版并开机后，**还要再恢复出厂一次**。否则手表会留着中国版身份，Mobvoi Health 配对可能出错。

- **进不了 Fastboot 时，以上办法都无效。**
- 不要重新锁定 Bootloader，改过的系统可能因此无法开机。
- 不要用固件包里的 `flash-all` 来恢复，它还会重写 Bootloader 等分区，并清空数据。

## 测试情况

| 项目 | 状态 |
|---|---|
| 本脚本镜像的文件系统和改动范围 | 电脑上已核对 |
| 本脚本镜像的标志、相关规则和属性，与下面配对成功的镜像一致 | 电脑上已核对 |
| 本脚本镜像在真机上刷入、开机、配对 | **未测试** |
| 同样的改动用于另一个 261212 衍生版本：开机、恢复出厂、蓝牙配对 | 一块手表成功 |
| 同上：中文通知、来电界面 | 一块手表正常 |
| 手表上实际接听、断线重连、移动网络、24 小时续航 | **未测试** |

## 反馈

请写明手表代号、系统版本、手机型号和系统、手机应用版本，以及停在哪一步。**截图和日志里的序列号、IMEI、电话号码、账号和本机路径请先遮住。**

## 运行自测

不需要固件：

```bash
python -B -m unittest discover -s tests
```

## 许可证与声明

本文件夹中的脚本和文档使用 [Apache-2.0](LICENSE) 许可证，它不适用于固件和厂商软件。本文件夹不含固件，请不要在反馈中上传系统镜像或厂商安装包。

这是非官方项目，与 Google、Mobvoi、小米和百度无关，也未获它们认可。Wear OS by Google、TicWatch 等名称归各自所有者，这里只用来说明兼容性。

部分代码和文档由 AI 协助编写。刷机可能导致数据丢失或设备损坏，风险由使用者承担。
