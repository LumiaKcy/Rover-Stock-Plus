TicWatch Pro 3 LTE（rover）｜RMRL.240228.002-Mod-261231V113
Android 11 / Wear OS 3.5 · Rover 系统更新基线 1.13 · 刷机脚本 R4

R4 只修订刷机入口、安全检查和回执判断，全部 20 个镜像与 R3、R2 及初版逐字节相同。已装好 1.13 且使用正常的用户无需为 R4 重刷。ZIP 不是手表 OTA 包，不能用 Recovery 安装。

先读风险
这是非官方固件。解锁 Bootloader 会清空数据，本包每次刷入也会清空数据和缓存，手表需重新配对。没有保数据模式。可能影响保修、支付、设备认证及部分应用。LTE、eSIM、双层屏、持久模式及 MCU 联动均未在本包刷入后实测。不要在必须依靠这块表接听重要来电时尝试。

作者已确认 1.13 在自己的手表上装好并正常使用。从原厂版本经本包完整刷入的流程未在真机验证。国行 Wear OS 2 跨版本全刷尤其危险，可能无法启动，甚至失去 Fastboot。

刷入会沿用 261212 的修改版 vbmeta（AVB flags=3，关闭哈希树和启动验证），系统完整性保护降低。另一个独立变化是 Recovery 在原厂更新证书外加入了作者的正式更新证书，手表会接受作者正式密钥签名且符合机型和基线条件的系统更新包。只从可信渠道取得包并核对摘要。不要重新上锁。

为什么一定要清空
部分系统文件的修改时间固定，系统指纹也沿用原厂值。保留 /data 可能让安卓沿用旧的应用登记，出现版本错乱、安装器打不开或开机失败。改镜像时间又会改变整个 system 的摘要，后续更新无法匹配。本包保留 1.13 原始字节，用清空数据来避免继承旧缓存。

一、准备
1. 确认设备确为 rover。先备份可导出的数据，完成健康数据同步，确认记得原账号密码，准备重新配对。向运营商确认 eSIM 恢复或补发方式，不保证套餐保留。事先准备本机型的完整原厂救援包和可靠的救援途径。
2. 必须已经解锁 Bootloader。脚本不执行解锁或上锁。不会进入 Fastboot、没有解锁或没有匹配的救援方案时，请先停止。
3. 建议充电至 70% 以上，使用能传数据的底座和稳定 USB 直连，关闭电脑休眠，拔掉其他安卓设备并关闭无线调试。Fastboot 脚本不能保证读到真实电量，请自行确认。
4. 按可信来源提供的 SHA-256 核对 ZIP。Windows 可用 certutil -hashfile 加文件名和 SHA256，macOS 可在同目录运行 shasum -a 256 -c 对应的 .sha256 文件。完整解压到全新本地目录，勿与旧脚本混放。建议留出至少 4 GiB 可用空间。
5. 自备 Python 3.9+ 和适合电脑的完整 Android SDK Platform Tools。工具不在包内。将整个 platform-tools 文件夹放在 rover.py 旁边或加入 PATH。保留 adb、fastboot、make_f2fs、mke2fs、mke2fs.conf、配套动态库和子目录。Windows 还要装好 USB 驱动，可用 py -3、python、python3 或旁边的 python\python.exe。不要只复制两个 exe。

Windows 注意事项
建议解压至 C:\Rover 这样的短路径。请用本地普通文件夹，避免网络共享、云盘占位文件和重解析点。脚本拒绝 UNC 和过长的根目录。请完整解压，勿从压缩软件预览中直接打开。路径可加引号，勿把命令中的引号写入文件名。原生 Windows 工具和驱动未真机验证。
BAT 先检查旁边的 python 文件夹，然后检查 PATH 中的 py -3、python、python3 和其他候选。它会实际执行 Python 3.9+ 测试，不再按目录名排除 Microsoft Store 解释器。仅打开商店的占位程序不能通过测试。若首个 py.exe 不可用，其他首选解释器也未通过，会在 PATH 中继续查找后续 py.exe 并逐个带 -3 试运行，再查找其他 python.exe 和 python3.exe。只在探测时回退，刷机脚本一旦启动就不会自动重试。若提示找不到解释器，请安装正式 Python 并检查 PATH。没有随包 Python，除非使用者自行放置。
在含空格或中文的路径中，Windows 版脚本给原生工具传递 ASCII 文件名，并把工作目录切到文件所在位置。如果 check 报找不到文件或动态库，请改用短路径、补全工具，再运行 check。

二、刷入
每次终端出现 Type [文字 六位数字]，请先看清风险，再输入这次方括号中的全部内容，包括中间的空格和末尾数字，不输入方括号。下文仅列口令文字。每一步都会清除排队输入并重新生成数字，前一步数字不能复用。禁止用管道或脚本预填，直接回车取消。请在本地交互终端运行。
每步 Windows 运行同名 .bat，macOS/Linux 在解压目录执行 sh 加对应文件名，如 sh check.sh。只使用本包入口。
1. check 离线核对 19 个镜像、救援镜像和工具，在电脑临时目录试制空分区。无需连接手表。必须看到 [READY OFFLINE]。通过不代表机型匹配。
2. 手动进入 Bootloader 的 Fastboot 模式，只连接这一块表。运行 diagnose，只读核对 product、解锁状态、启动器版本和容量，并询问电量状态。引导程序若明确报告电量不足或返回异常值，禁止刷入。仅当明确报告不支持或返回带字段名的空值时允许手动核实。完全无应答、USB 故障、重复或混合报错均停止，确认前后状态变化也会停止。“不支持”和“空字段”分别记录，两者之间切换也停止。电量不可用时 diagnose 返回警告码 3，请看中文提示，先在手表上核实至少 70%，无法确认就停止。即使状态正常，也不代表已达 70%。型号、锁状态、引导程序版本、分区容量的回复必须单一且完整，混有错误时停止。不要改脚本跳过。
3. 两种入口只选一种。
   flash-clean（首选）仅接受 rover-06.02.06.04.08。适合其余启动固件已匹配 RMRL.240228.002/374 的设备。只写 vbmeta、vendor、system、recovery，随后擦除并重新格式化 userdata 和 cache。脚本额外检查 boot、dtbo 的容量，无法证明其内容。仅在已确认底版正确时依次确认 MATCH 374、POWER 70、ERASE ROVER，每项都要加上本次六位数字。改过内核、混刷或来源不明请取消。
   flash-all（实验，高风险，未真机验证）只接受上述版本及国行 Wear OS 2 的 rover-03.02.35.03.16。国行该版本只能选这一项。会写入启动链、基带等 19 个分区，再清空并格式化 userdata 和 cache。首先写 sbl1。即使只写入一部分，断电或固件不兼容也可能导致永久变砖、无法再进 Fastboot。没有完整救援方案请停止。国行跨版本先单独确认 UNTESTED CN 及本次数字。所有全刷再依次确认 RISK PERMANENT BRICK、POWER 70、ERASE ALL ROVER。全刷不能保证修复既有分区改动，切勿把它当作常规重试手段。
4. 口令必须在终端手动输入，直接回车取消。确认后会重新核对同一块表与容量。写入时不要按 Ctrl+C、关窗口、拔线、休眠或操作手表。不要一次粘贴多行口令。全部写入报告成功后，按最后一次提示输入 REBOOT 加空格和新数字才重启，直接回车则留在 Fastboot。成功回执不能证明能开机或整分区读回一致。
5. 脚本将分片发送和写入成功回执逐对核对，要求分片从 1 连续到总数，最后必须有完成回执。每片报告的传输量必须大于零，累计大小必须与镜像数据相符，每片按独立文件头和 KB 取整计算最多能容纳的完整 4096 字节 RAW 块数，不能合并各片余量。总量另受镜像长度和分片开销限制。写入时仅接受已知旧引导程序对 super 探测返回的指定 unknown command 两行提示。其他探测错误（包括 USB 读失败、超时、断线）会停止后续操作。遇到不完整、乱序、超时或不认识的输出会停止，即使工具退出码为 0。工具回执不能代替刷后分区读回校验。请使用完整的官方 Platform Tools，未知版本输出格式可能被拒。
6. 日志位置见开头 Log 一行。退出码 0 表示该项完成，1 表示失败，2 表示取消，3 表示有警告。分享日志前仍请检查电脑路径等信息。

三、首次开机
清空后先显示“选择配对版本”。选定后必须再次恢复出厂才能更改。
国际版　安卓手机需完整谷歌服务和 Mobvoi Health。iPhone 参考 Health Copilot（iOS 16 以上，本包未验证）。
中国版　选择后可能自动重启一次。手机使用 Wear OS 中国版，名称为“Wear OS by Google 谷歌”。主要支持消息、日程和通话同步。谷歌服务受限，钱包、Play 商店和天气隐藏。
开机稳定后先看触摸、按键、双层屏和充电，再检查配对、LTE、eSIM、持久模式和闹钟。需要电脑核对时重新打开开发者选项和 USB 调试，在手表上授权，运行 verify-adb。该入口只读，检查版本登记、应用、覆盖层文件、MCU 进程和挂载等。无法证明 Recovery 已启动或 OTA 一定成功。

四、失败时
中断请求　按错 Ctrl+C 时请保持窗口打开，等待当前 fastboot 命令结束。脚本收到可处理的中断信号后会停止后续操作，不能撤销已写的内容。当前命令可能包含多片，等待期间没有自动超时。若仍在运行，绝不能再开一个刷机进程。断电、USB 掉线、任务管理器强制结束、关闭窗口或系统关机不受保证。
未开始写入就报错　保留日志，检查摘要、驱动、线材、工具和版本。不要强刷。
已有写入或无法确定进度　不要重启、断开、重新上锁或恢复出厂。保持供电，留在 Fastboot，记录最后成功项与失败项。断线后若仍在 Fastboot，恢复稳定连接，只先做 diagnose。启动链写入中断后不要自行重试或切换入口，请交给熟悉该机型救援的人处理。
仅主入口中断且仍能稳定进入 Fastboot　排除原因后重新核对完整包和同一设备；确认其他启动分区仍匹配且接受再次清空时，才可从头重跑 flash-clean。不会续传。无法进入 Fastboot 时这套脚本无效。
rescue/Rover-Recovery-stock.img 只供匹配的原厂恢复流程使用，任何入口都不会刷它。单独换回原厂 Recovery 无法撤销 system、vendor、vbmeta 或全刷写入，也会失去作者更新包的验签能力。恢复原厂须使用机型和版本匹配的完整方案，本文未验证回退。不要混刷旧版单分区，不要上锁。
后续系统更新中断　保持供电，留在 Recovery，按该次更新包的专用救援说明操作。勿将本 Fastboot ZIP 用于 sideload，勿用本包尝试保数据救援。

English quick guide
Unofficial rover firmware. Unlocking and BOTH flash modes wipe data. Back up first. Modified vbmeta reduces verified boot protection. Recovery also trusts the author's release OTA certificate. Never relock. Warranty, payments and apps may be affected. Stock-to-mod flashing is unverified.
Provide Python 3.9+ and complete Android Platform Tools. Run check offline, enter Fastboot manually, then run diagnose with one unlocked USB watch. Prefer flash-clean on rover-06.02.06.04.08 with matching firmware. Experimental flash-all also accepts rover-03.02.35.03.16 and writes boot firmware. Only reboot after complete success. On interruption stay powered in Fastboot and do not reboot. Choose international or China pairing on first boot. Switching requires another factory reset. Run verify-adb after USB authorization.

R4 changes only the flashing tools and instructions. Do not reflash an installed 1.13 just for R4. Confirm matching boot firmware and 70% charge manually. Full flash can permanently disable Fastboot. Never close the terminal during writes. A handled interrupt requests a stop after the current command. Missing or inconsistent transfer receipts stop the sequence. Windows execution has not been verified on a native machine.

R4 confirmations require the fresh six-digit code shown after each phrase, including REBOOT. Do not include the brackets. Mixed battery errors and implausible sparse byte totals stop the operation. Use a local interactive console.

R4 validates whole RAW blocks per piece and rejects mixed device replies. Only the known unsupported super probe is allowed. Diagnostic exit 3 can mean battery status unavailable. Check 70% on the watch before continuing. Stop if uncertain.
