# A7R4 扩展菜单 · 终端注入工具箱

Sony A7R4（ILCE-7RM4，固件 1.20）的扩展菜单 addon：**免 SD 卡、免拆机**，Mac 终端一条命令通过 USB Service Mode 把 addon 注入相机内存并加载。

基于 [ma1co/Sony-PMCA-RE](https://github.com/ma1co/Sony-PMCA-RE)（MIT）的 USB 协议栈，并把 A7R3 `/tmp_bt` 内存扩展菜单的模块移植到 A7R4。

## 功能清单

### 相机内「拓展菜单」（第 7 个原生标签页，共 5 页）

**第 1 页 · 增强开关**
| 菜单项 | 功能 |
|---|---|
| 屏蔽曝光补偿波轮 | 把机身物理曝光补偿拨盘的输入固定为 0，防止误触 |
| 水平仪与直方图同显 | 电子水平仪模式下同步叠加显示实时直方图 |
| 相册显示焦点位置 | 回放照片时在画面上叠加标注对焦点（小 / 大两种样式） |
| 菜单触摸控制 | 菜单触屏操作、左右滑动翻页、回放双指缩放 |
| 快门自定义音效 | 关闭 / 机械快门启用 / 电子快门启用 / 均启用 |
| 快门音效音量 | 低 / 中 / 高 |

**第 2 页 · 快门音效 + 画幅遮罩**
| 菜单项 | 功能 |
|---|---|
| 选择快门音效 | 从内置音效或 SD 卡 `/SHUTTER_SFX/` 目录的 PCM WAV 里选 |
| 试听当前快门音效 | 通过机身扬声器立即试听 |
| 刷新SD卡音效列表 | 重新扫描卡 1 / 卡 2 的 `/SHUTTER_SFX/` |
| 实时取景画幅遮罩 | 4:3 / 1:1 / 2.35:1 构图遮罩 |
| 遮罩显示样式 | 半透明 / 纯黑 / 仅框线 |
| 恢复全部默认设置 | 所有开关与音效选项恢复默认 |

**第 3 页 · LUT（一）**
| 菜单项 | 功能 |
|---|---|
| 选择 LUT | `.zplook` / `.bin` LUT（0 = 关闭），最多 65 条 |
| LUT 强度 | 10%–200% |
| LUT 对比度 | −6 … +6（两档步进） |
| LUT 饱和度 | −6 … +6（两档步进） |
| 选择 LUT 包 | SD 卡 `/LUT` 或 `/ZVC` 下的 LUT 包（最多 16 包） |
| 刷新SD卡 LUT 列表 | 重新扫描卡 1 / 卡 2 的 `.zplook` / `.bin` |

**第 4 页 · LUT（二）**
| 菜单项 | 功能 |
|---|---|
| LUT 褪色 | 提升暗部黑位 0 … 9 |
| LUT 高光 | −6 … +6（两档步进） |
| LUT 阴影 | −6 … +6（两档步进） |
| LUT 工作模式 | 经典 / 相对 / PP 叠加 / PP 日志 |
| LUT 内核模块 | 关闭 / 打开（默认关闭，v17）| 切换是否加载 `fl4.ko`（v18 已修复崩溃：photo gamma 跳板 cave 从 av-cam 的 .bss 0x640ac000 移到 .text 对齐填充 0x639bf89c）；关闭即停用 LUT、恢复稳定 |

> LUT 实时预览由 addon 内嵌的 `a7r4_fl4.ko` 内核模块实现（构建进 `addon.so`，无需 SD 卡；也支持从 SD 卡 `A7R4EXT\FL4.KO` 回退加载）。
> 
> ⚠️ **v16 起 LUT 默认不加载**（实测 `fl4.ko` 内核模块会导致相机不扣电池时关机再开机偶发自动重启）。需要 LUT 时在 `/tmp_bt/a7r4_opts` 里加 `lut=1` 再注入；不写则跳过，日志出现 `A7R4_LUT_SKIP=1`。

**第 5 页 · 焦点包围（v14 实机验证）**
| 菜单项 | 功能 |
|---|---|
| 焦点包围张数 | 3 – 30 张 |
| 焦点包围步长 | 小 / 中 / 大（内部对焦量值 2 / 3 / 5） |
| 焦点包围方向 | 近→远 / 远→近 |
| 开始焦点包围 | 二级确认「立即开始 / 取消」；按 MENU 回拍摄界面，5 秒后自动开拍 |
| 停止焦点包围 | 随时中止，并自动释放仍按住的快门键 |

实现原理：自动注入 S1/S2 触发拍照 → 每张拍完后调用 viewUnified2 的 `setFocusWaterHousing(arg0, arg1)`（模型命令 `0xb/0x19`，arg1: 0=近 1=远）步进镜头对焦 → 等 0.6s 稳定后拍下一张。需相机在 **MF** 模式。时序已放宽（拍后 2s、开始前 5s）以避免偶发重启。

### Mac 端工具链
| 工具 | 功能 |
|---|---|
| `./a7r4.sh push` | USB Service Mode 注入 addon 到相机 `/tmp_bt` 并 dlopen（免 SD 卡、免拔电池），打印日志 |
| `./a7r4.sh crash` | 同上，并把终端原始输出录到 `crash_capture.txt`（抓崩溃现场） |
| `./a7r4.sh log "关键词"` | 读取相机里 `/tmp_bt/a7r4_addon.log`（可带过滤关键词） |
| `./a7r4.sh probe` | 只读探测相机，抓取 `/lib` 等 |
| `./a7r4.sh remote` | 远程按键注入 / 自检 |
| `toolkit/tools/make_sd_card.py` | 备选方案：制作 SD 卡 addon 启动卡（不连电脑） |
| `toolkit/tools/analyze_libs.py` 等 | 固件 / 库分析与构建辅助脚本 |

### 配套（不在本仓库）
- `dof_stack.py`（macOS）：把焦点包围拍的照片合成为全景深。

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
docs/                    逆向笔记、开发进度与 AI 部署指南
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

## 用 AI 部署（Windows / macOS）

把 [`docs/AI部署提示词.md`](docs/AI部署提示词.md) 里对应系统的一整段文字复制给另一台电脑上的 AI 助手即可代劳部署；
完整步骤、报错对照见 [`docs/AI部署-Windows与Mac.md`](docs/AI部署-Windows与Mac.md)。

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