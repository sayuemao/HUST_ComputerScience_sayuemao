# Logisim .circ 离线探针工具链

> 用途：不打开 Logisim 图形界面，直接用 Java / Python 加载 `.circ`、跑仿真、逐拍追踪、
> 查网表、自动改电路。适合对电路做批量验证与自动化修改。
>
> **本目录只保留工具源码与脚本**（Java `.java` + Python `.py` + 一个依赖 jar）。
> 第三方 Logisim 类库与历史一次性脚本已移除，以保持仓库精简。需要实际运行时，
> 按下面「运行环境」自行准备对应的 Logisim 类库即可。

---

## 一、文件清单

### Java 探针源码（`_lx/*.java`，按用途分类）

| 类别 | 探针 | 用途 |
|---|---|---|
| 验收主力 | `VerifyHex` | 装 hex → 跑到停机 → 打印总周期数 / 输出 / 分支与气泡统计 |
| 逐拍追踪 | `PinTrace` / `T7Diag` / `Trace1` / `XTrace` / `XTraceB` | 逐拍打印顶层引脚与关键网值 |
| 输出序列 | `LedTrace` | 只在输出变化时打印一行 |
| 网表/连通性 | `NetAt` / `PinsAt` / `InstPorts` / `PortTrace` / `RegionDump` / `CompPins` / `CompDump` / `EndDump` / `AllPins2` / `FindVal` | 查某网被谁驱动、元件引脚坐标、悬空脚 |
| 流水线时序 | `BubFlush` / `PcStall` / `FetchSeq` / `BubSim` | 冲刷时序、停拍计数、取指序列、通用仿真 |
| 结构/病态 | `T8Err` / `CycleDetectAll` / `WatchdogInitTest` | 红网/悬空统计、组合环检测、卡死定位 |
| 仿真转储 | `DumpNets` / `MatchTick` | 停机后按标签转储、某拍匹配指定值 |

### Python 工具（顶层）

| 脚本 | 用途 |
|---|---|
| `set_rom_global.py` / `set_rom_at.py` / `set_rom.py` | 给 ROM 装程序镜像（保 CRLF） |
| `verify_all.py` / `run_cases.py` / `compare_all.py` | 跑官方用例 / 批量用例 / 两版对拍 |
| `rom_check.py` | 校验「嵌入式 ROM 内容 == 目标程序」（逐词 diff） |
| `trace_cmp.py` | 按列名对齐两份逐拍轨迹并给出差异（内置编码自适应） |
| `reorder_circuits.py` / `appear_dump.py` | 重排电路顺序 / 导出端口表 |
| `netprobe.py` | 网探测 |
| `gui_bubble.py` / `gui_run.py` / `make_gui_copy3.py` | 驱动图形界面跑仿真并截图 / 造调试副本 |
| `beauty_apply.py` / `beauty_geometry.py` / `beauty_grid.py` / `move_tunnel_safe.py` | 标签/布局美化辅助（只改显示属性或小步补线） |

`cs3410.jar` 是 Cornell CS3410 提供的依赖库；Logisim 核心类库需另行准备。

---

## 二、运行环境（需要实际跑探针时）

1. 准备 Java 与 Logisim 类库，把 Logisim 的 class 目录与 `cs3410.jar` 放进 classpath。
2. 编译含中文注释的源码：`javac -encoding UTF-8 -cp ".;cs3410.jar;<logisim库>" -d . Xxx.java`。
3. 运行时显式设置堆大小与 GC（如 `-Xmx700m -Xms64m -XX:+UseSerialGC`），避免默认堆 OOM。
4. Java 探针输出编码可能是 GBK，Python 调用子进程时按 `gbk` 解码。
5. Python 脚本用常见 3.x 环境即可；路径按你的实际工作目录调整（脚本内 `<WORKSPACE>` / `~` 为占位）。

---

## 三、方法要点（与具体项目无关）

1. **离线验证不依赖界面**：用探针直接加载电路文件跑仿真，可重复、可脚本化。
2. **交付前核验内嵌内容**：检查「电路内嵌的程序 == 目标程序」，别用外部镜像掩盖装错的问题。
3. **逐拍反查**：平台只报第一处差异时，用本机逐拍轨迹定位同一拍的指令与流水段。
4. **连通性以网表为准**：判悬空/驱动源用网表探针，别靠文本正则猜。
5. **美化只改显示属性**：标签朝向/文字位置零电气风险；移动元件高风险，必须小步、逐批复核。
6. **改电路字节级处理**：文本化电路文件一律按字节替换，保留原换行符；正则不要用 `\n` 跨 CRLF。
7. **导线正交**：斜线 / 共线重叠会让工具加载时陷入死循环，写盘后必查。
