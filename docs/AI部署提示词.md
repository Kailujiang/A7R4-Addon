# AI 部署提示词（直接复制给另一台电脑上的 AI）

> 用法：把下面对应系统的整段文字复制给那台电脑上的 AI 助手（Claude Code / Codex / 豆包工作模式等能执行终端的 agent）。
> 原理与细节见 [`AI部署-Windows与Mac.md`](AI部署-Windows与Mac.md)。
> 前提（两个系统都一样）：ILCE-7RM4 固件 1.20、开机、MENU → 设置 → **USB 连接 → 大容量存储**、能传数据的 USB-C 线连电脑。

---

## macOS

```text
请在本机 macOS 上帮我部署 A7R4 扩展菜单（纯 RAM 注入，不写固件、不刷机）：
仓库：git clone https://github.com/Kailujiang/A7R4-Addon.git && cd 进去（目录名 A7R4-Addon，含 a7r4.sh 和 toolkit/）
1. 装依赖：python3 -m pip install --user pyusb pycryptodome keystone-engine；若报 "No backend available" 再 brew install libusb
2. 确认 toolkit/build/addon_a7r4_stage2.so 存在
3. 运行 ./a7r4.sh push（需 root，会弹密码框；不行就 sudo python3 toolkit/tools/quick_push.py --force）
4. 成功标志：输出里有 SDK_KMOD，无 Traceback；最后一步我会看相机屏幕是否出现第 7 类「拓展菜单」
5. 失败只做只读排查（连接/模式/依赖），把完整报错贴给我
前提：ILCE-7RM4 固件 1.20、开机、MENU→设置→USB连接→大容量存储、用能传数据的 USB-C 线连 Mac
```

---

## Windows

```text
请在本机 Windows 上帮我部署 A7R4 扩展菜单（纯 RAM 注入，不写固件、不刷机）：
仓库：git clone https://github.com/Kailujiang/A7R4-Addon.git && cd 进去
1. 装依赖（需 Python 3.10+ 在 PATH）：py -m pip install pyusb pycryptodome keystone-engine pywin32 comtypes libusb-package
2. 驱动：Windows 默认存储驱动发不了 vendor 请求，必须先给相机换 WinUSB。请指导我用 Zadig（https://zadig.akeo.ie/，管理员运行 → Options → List All Devices → 选 Sony 相机 Mass Storage/Interface 0 → Target 选 WinUSB → Replace Driver），装完相机盘符消失即成功，等我确认后再继续
3. 注入（管理员 PowerShell）：py toolkit\tools\quick_push.py --force
4. 成功标志：输出有 SDK_KMOD，相机屏幕出现第 7 类「拓展菜单」
5. 排错对照：报「被系统原生存储驱动占用」=Zadig 没生效；「No backend available」=确认 libusb-package 已装；「读不到机身型号」加 --force；只做只读排查，把报错贴给我
前提：ILCE-7RM4 固件 1.20、开机、MENU→设置→USB连接→大容量存储、数据线直连电脑
```