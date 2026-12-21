# A7R4 扩展菜单 · 终端注入工具箱

Sony A7R4（ILCE-7RM4，固件 1.20）的扩展菜单 addon：**免 SD 卡、免拆机**，Mac 终端一条命令通过 USB Service Mode 把 addon 注入相机内存并加载。

基于 [ma1co/Sony-PMCA-RE](https://github.com/ma1co/Sony-PMCA-RE)（MIT）的 USB 协议栈，并把 A7R3 `/tmp_bt` 内存扩展菜单的模块移植到 A7R4。

## 功能

- **拓展菜单 tab7**（相机菜单里新增一页）
  - 前 4 页：LUT 菜单（预览 / 切换）
  - 第 5 页：**焦点包围**
    - 张数 3–30、步长 小/中/大、方向 近→远 / 远→近
    - 自动完成「按快门拍照 → 步进镜头对焦 → 再拍」，每张焦点不同
    - 实现方式：直接调用 viewUnified2 的 `setFocusWaterHousing` → 模型命令 `0xb/0x19`（不依赖远程键码）
- 其它模块：menu_touch、gesture、pb_focus、frame_mask、dual_hud 等
- 景深合成：配套的 `dof_stack.py`（macOS，单独脚本）把焦点包围拍的照片合成为全景深

## 目录结构

```
a7r4.sh                  一键入口：push / crash / log / probe / remote
toolkit/
  tools/                 注入、探测、日志等 Python 工具
  profiles/              机型偏移配置（a7r4_v120.json、a7r3_v310.json）
  vendor/                第三方最小子集：pmca（MIT）、ram_loader
  build/
    addon_a7r4_stage2.so 预编译 addon（v14）
    a7r4_fl4.ko          内核模块（LUT 功能用）
addon/                    addon C 源码（stage1 / stage2）
  src/ core/ modules/ entries/
  tools/ build_addon.py 等（zig cc 交叉编译）
  kmod/                  a7r4_fl4 内核模块源码
docs/                    逆向笔记与开发进度
```

## 快速开始（macOS）

1. 相机开机，`MENU → 设置 → USB 连接` 设为 **大容量存储 (Mass Storage)**，USB 连 Mac
2. 终端执行：

```bash
cd A7R4终端注入
./a7r4.sh push          # 注入最新 addon 并打印日志（会弹管理员密码）
```

3. 相机进入 **MF** 状态，`MENU → 拓展菜单 tab7 → 焦点包围`：
   - 设张数（3–30）、步长（小/中/大）、方向（近→远 / 远→近）
   - 点「开始」→ 确认「立即开始」→ 按 `MENU` 回到拍摄界面
   - 等 5 秒后自动开始连拍
4. 查看日志：

```bash
./a7r4.sh log "A7R4_FBR"
```

其它命令：

| 命令 | 作用 |
|---|---|
| `./a7r4.sh push` | 注入 addon 并打印日志 |
| `./a7r4.sh crash` | 注入并把终端原始输出录到 `crash_capture.txt` |
| `./a7r4.sh log "关键词"` | 只看相机里的 addon 日志（可带过滤） |
| `./a7r4.sh probe` | 只读探测相机，抓 `/lib` 到 `toolkit/firmware/a7r4/lib/` |
| `./a7r4.sh remote smoke` | 远程按键自检 |

> 依赖：脚本默认用仓库目录下的 `python/` 便携 Python（含 pyusb / pycryptodome / libusb dylib，体积大未入库）。没有它时回退系统 `python3`，需自行安装：
> ```bash
> brew install libusb
> pip3 install pyusb pycryptodome
> ```

## 从源码构建 addon

需要先自行获取 A7R4 v1.20 固件并解包（固件版权归 Sony，本仓库不包含），得到 `lib/` 目录后：

```bash
export A7R4_FW_LIB=/path/to/nflasha15_unpacked/lib
python3 addon/tools/build_addon.py --stage 2
# 产物：addon/build/addon_a7r4_stage2.so
```

需要 zig（cc 交叉编译）。`kernel module` 见 `addon/tools/build_kmod.py`。

## 焦点包围步长说明

`步长` 档位到内部量值的映射（`addon/src/modules/a7r4_focus_bracket.c` 的 `fbr_abs_step`）：

| 档位 | 内部量值 |
|---|---|
| 小 | 2 |
| 中 | 3 |
| 大 | 5 |

该量值直接作为 `setFocusWaterHousing(arg0, arg1)` 的 `arg0`；`arg1 = 0` 为近、`1` 为远。不同镜头/焦距下等效跨度不同，按需选档。

## 免责声明

- 本项目为逆向工程/研究用途，与 Sony 官方无关；固件及相关商标版权归 Sony 所有。
- 修改相机运行内存存在风险（偶发崩溃重启等），使用后果自负；请先备份相机设置与存储卡。
- 仅适用于 ILCE-7RM4 固件 1.20，其他固件/机型地址不同，切勿直接套用。

## 致谢

- [ma1co/Sony-PMCA-RE](https://github.com/ma1co/Sony-PMCA-RE) — USB Service Mode 协议（MIT）
- 社区 A7R3 内存扩展菜单项目 — 模块移植基础
- PCIEARIA/A6400-Extra-Menu、gitchw/A7R4A-Extra-Menu — 参考