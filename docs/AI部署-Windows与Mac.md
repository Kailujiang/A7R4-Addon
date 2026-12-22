# 用 AI 助手把 A7R4 扩展菜单部署到 Windows / macOS

> 一句话原理：**纯 RAM 注入**。电脑端的 Python 通过 USB Service Mode 把 `addon_a7r4_stage2.so`
> 传到相机 `/tmp_bt` 并 dlopen，**不写固件、不改 Flash**；相机关机/断电即完全消失，下次开机要重新 push。
> 固件要求：ILCE-7RM4，**FW 1.20**。

---

## 1. 通用准备（Win / Mac 相同）

| 项目 | 要求 |
|---|---|
| 相机设置 | 开机 → MENU → 设置 → **USB 连接 → 大容量存储 (Mass Storage)** |
| 线材 | 能传数据的 USB-C 线（只充电的线不行） |
| 电量 | ≥ 40%，注入过程别让相机休眠/断电 |
| 仓库 | `git clone https://github.com/Kailujiang/A7R4-Addon.git`（本地目录名可为 `A7R4终端注入`） |
| 构建产物 | 仓库已自带 `toolkit/build/addon_a7r4_stage2.so`（v18），不用自己编译 |

依赖（三端通用）：Python 3.10+、**pyusb**、**pycryptodome**、**keystone-engine**；USB 底层是 **libusb** 或系统原生驱动。

---

## 2. macOS 部署

```
cd A7R4终端注入
# 依赖（若仓库自带便携 python/ 且已装好可跳过；否则装到系统 python3）
python3 -m pip install --user pyusb pycryptodome keystone-engine
brew install libusb          # 报 "No backend available" 时补这一步

# 注入（会弹管理员密码框，因为 libusb 需要 root）
./a7r4.sh push
```

`a7r4.sh` 的行为：优先用仓库自带 `python/`（便携 Python 3.12），否则回退系统 `python3`；
非 root 自动用 `osascript` 提权；实际调用顺序为 `quick_push.py → quit_old_addon → inject_sd_loader.py → show_addon_log.py`。

其他子命令：

| 命令 | 作用 |
|---|---|
| `./a7r4.sh push` | 注入默认 addon（也是不带参数时的默认动作） |
| `./a7r4.sh push <本地.so 或 URL>` | 注入指定 addon（远程地址会先 curl 下载） |
| `./a7r4.sh log` | 只读，打印 `/tmp_bt/a7r4_addon.log` 过滤后的内容 |
| `./a7r4.sh probe` | 只读探测机身型号并抓 `/lib`（移植/排查用） |
| `./a7r4.sh crash` | 注入并录 16 秒终端原始输出（抓崩溃现场） |

**成功标志**：终端打印 `SDK_KMOD=...` 且相机屏幕菜单最下面出现第 7 类「**拓展菜单**」（5 页）。

---

## 3. Windows 部署

Windows 没有 `a7r4.sh`，直接用同一套 Python 脚本：`toolkit\tools\quick_push.py`。

### 第 1 步 装 Python
到 python.org 装 Python 3.10+（安装时勾选 **Add python.exe to PATH**）。

### 第 2 步 装依赖（PowerShell / CMD）

```
py -m pip install pyusb pycryptodome keystone-engine pywin32 comtypes libusb-package
```

- `pywin32 / comtypes`：给 `vendor/pmca/usb/driver/windows/msc.py` 用的（SCSI 枚举）
- `libusb-package`：自带 `libusb-1.0.dll`，避免 "No backend available"

### 第 3 步 换驱动（关键步骤，用 Zadig）

Windows 默认把相机当 U 盘（系统存储驱动占用），**发不了 Service Mode 需要的 vendor 控制请求**，
注入时会报「当前 Mass Storage 接口被系统原生存储驱动占用…」。解决办法：

1. 相机开大容量存储模式连电脑，资源管理器能看到相机盘符
2. 以管理员身份打开 **Zadig**（https://zadig.akeo.ie/）
3. 菜单 `Options → List All Devices`，下拉选 Sony 相机（Mass Storage，Interface 0）
4. Target 驱动选 **WinUSB**（备选 libusb-win32）→ 点 **Replace Driver**
5. 完成后相机不再出现盘符 → **正常**，说明已被 libusb 接管

> 想恢复成 U 盘：设备管理器找到该设备 → 右键**卸载设备** → 勾"删除驱动软件" → 重新插拔。
> 备注：仓库里还保留一条 fallback —— `pmca.usb.driver.windows.msc.MscContext`（走 `\\.\X:` SCSI_PASS_THROUGH_DIRECT），
> 但它没有 `vendorRequestOut`，所以实际注入仍必须走 Zadig + libusb 这条路径（与 Sony-PMCA-RE 的 Windows 说明一致；Windows 侧未在本仓库实机跑过，首次用请照 §4 让 AI 逐步验证）。

### 第 4 步 注入（管理员终端）

```
cd A7R4终端注入
py toolkit\tools\quick_push.py --force
```

等价命令（想只注入不读日志）：`py toolkit\tools\inject_sd_loader.py --profile toolkit\profiles\a7r4_v120.json --force --loader toolkit\build\addon_a7r4_stage2.so`

| 用途 | 命令 |
|---|---|
| 注入 | `py toolkit\tools\quick_push.py --force` |
| 只看日志 | `py toolkit\tools\show_addon_log.py` |
| 探测机身 | `py toolkit\tools\probe_camera.py --force --no-download` |

**成功标志**：同 Mac —— `SDK_KMOD=...` + 相机屏幕出现「拓展菜单」。

### 常见报错对照

| 报错 | 原因 / 处理 |
|---|---|
| 找不到 Sony 设备 | 检查 USB 线、模式是否为 Mass Storage、换 USB 口（优先直连主板） |
| 「当前 Mass Storage 接口被系统原生存储驱动占用」 | 第 3 步 Zadig 没做/没生效 |
| 「相机处于 MTP 模式」 | 相机里改回 Mass Storage |
| `No backend available` | Windows：装 `libusb-package`；Mac：`brew install libusb` |
| keystone 缺失 / 加载 DLL 失败 | `py -m pip install keystone-engine`（x86 而非 arm 版 Python） |
| 「读不到机身型号」 | 确认是 ILCE-7RM4，加 `--force` 跳过型号校验 |

---

## 4. 让 AI 助手代劳的标准话术

把下面这段直接丢给能执行终端的 AI（Claude Code / Codex / 豆包工作模式等），把 `<路径>` 换成仓库位置：

```
仓库在 <路径>，目标：把 A7R4 扩展菜单 addon 注入相机（纯 RAM，不写固件，不刷机）。
请按顺序做，并把关键输出贴给我：
1) 检查 Python 及依赖（pyusb / pycryptodome / keystone-engine；Windows 还要 pywin32、comtypes、libusb-package）；
2) 只读探测一次相机（确认识别到 ILCE-7RM4）；
3) 注入：macOS = sudo ./a7r4.sh push；Windows = py toolkit\tools\quick_push.py --force；
4) 把日志里的 SDK_KMOD / 结果行贴给我；
5) 报错只做只读排查（驱动/模式/线材），不要写 flash、不要动固件。
```

AI 端执行顺序（也是验收清单）：

1. 环境自检：python 版本、4 个依赖、`toolkit/build/addon_a7r4_stage2.so` 存在
2. 相机自检：probe 识别到 ILCE-7RM4（USB 已切大容量存储）
3. push → 日志出现 `SDK_KMOD=...`
4. 相机屏幕确认第 7 类「拓展菜单」5 页可翻动
5. 需要 LUT 时再到第 4 页开「LUT 内核模块」开关（**默认关**，v18 已修崩溃）
6. 收工：关机即消失，不留痕迹

---

## 5. 不装驱动的替代方案：SD 卡启动（Win / Mac 通用）

不想折腾 Zadig / root 时，用同一个 Python 脚本做 SD 卡启动卡：

```
python toolkit/tools/make_sd_card.py --out <SD卡路径> --payload toolkit/build/addon_a7r4_stage2.so
python toolkit/tools/make_sd_card.py --out <SD卡路径> --verify
```

会在 SD 卡生成 `A7R4_SD/addon.so` + `manifest.txt`（含字节数与 FNV-1a 校验），插卡后按 `toolkit` 说明用相机的 SD 卡加载方式启动，不连电脑。

（另有 Android 端一键注入 APK，不在本文范围。）

---

## 6. 注意事项

- 只写 RAM，不写 Flash；关机/拔电池即失效，**不会留在相机里**。
- 注入时不要同时开照片 App / Finder 抢设备（Mac 上可先关「照片」）。
- 每次更新 addon（.so）重复一次 push 即可，脚本会先发 `addon_quit` 让旧实例自卸。
- v18 起「LUT 内核模块」默认不加载，菜单第 4 页有开关；打开后只是不再崩溃，LUT 颜色效果待真机继续验证。