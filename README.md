# 熔盐核聚变戴森发电堆

> **完全 AI 制作声明：本模组完全由 AI 制作（包括设计、代码、文本、贴图与预览图）。介意勿下。**

适用于 **RimWorld 1.7**。

- 模组版本：**2.0**
- 包名：`heindrichvonskalitz.solarmoltensalttower`
- 作者：**Heindrich von Skalitz**
- 强制前置：**Harmony**（`brrainz.harmony`）
- 许可证：**MITNC-1.0（MIT + NO CLAUDE）**，禁止 Anthropic 及其关联方使用；详见 [LICENSE](LICENSE)
- 实测版本：RimWorld **1.7.5041 rev1065**

![熔盐核聚变戴森发电堆预览](About/Preview.png)

## 名称与设定

- 简称：**熔盐核聚变戴森发电堆**
- 简介中的详细名：**熔盐核聚变戴森发电堆（熔盐太阳能电站）**
- 由斯卡里茨海因里希工业集团设计；正式型号 **114.514 型**。集团授权环世界殖民者建造使用。
- 游戏内简介采用核聚变驱动、先进外燃热机、全干式沙漠部署与逼近卡诺循环的设定，并保留温度微分方程与参数。预览图不写算法说明。

## 热力学与 163 kW 输出（v2.0）

| 项目 | 数值 / 行为 |
| --- | --- |
| 电网储能 | **0**：没有 `CompPowerBattery` |
| 输出 | NumPy 生成的 **0–1000 K 温差→功率表**：**≤100 K 为 0 W**；超过 100 K 后 **ReLU 截断线性**上升，1000 K 时 **163,000 W（163 kW）**。组件直接继承通用 `CompPowerPlant`，不继承、不修改原版 `CompPowerPlantSolar` |
| 温差 | **0 K（冷态）到 1000 K（满功率）**，忽略环境温度；由热力学效率线性映射 |
| 温度方程 | `dT/dt = k_h · S · (T_res − T) − k_c · T`；`k_h=3.0 d⁻¹`，`k_c=0.5 d⁻¹`，`T_res=1200 K`。`S` 为下节的季节×天气效率（0–1），`t` 以天计 |
| 温度更新 | 直接套用解析解，每 **100 游戏刻**用当前 `S` 计算一次：`A = k_h S + k_c`，`T_eq = k_h S T_res / A`，`T(t+Δt) = T_eq + (T−T_eq)·exp(−A·Δt)`，`Δt=100/60000 天` |
| 运行方式 | 不用 RK4/数值积分，也没有温度预计算表；`S` 每 100 刻由三角函数查表、日期与天气计算；功率按当前温差查 `ThermalLookup.cs` 表 |
| 建造成本 | **2500 钢铁 + 250 零部件**；无石材需求、无材料分类 |
| 研究解锁 | 原版太阳能科技 `SolarPanels` |
| 检查面板 | 显示 `当前功率: X kW · 当前温差: Y K`，下面一行显示 `天气效率 ×0.xx · 纬度季节效率 ×0.xx · 总加热效率 xx%` |
| 热力学曲线 | 按钮带 `T(t)` 图标；功率与温差共用 0–1000 K 归一化 Y 轴；每 1000 游戏刻取样一次，保存最近 10 天 |

功率表由 **Python 3.12 + NumPy** 生成：`Source/Data/thermal_power_table_0_1000K.csv` 有 1001 行（0…1000 K）；100 K 以下/等于 100 K 为 0 W，101 K 为 181 W，1000 K 为 163,000 W。运行时用生成的 `ThermalLookup.cs` 整数瓦特表。

## 天气、季节与纬度（v2.0）

天气和季节独立相乘得到太阳能/加热效率 `S`；该值进入上面的温度方程，使升温更慢或转为降温。

- **三角函数表**：用 Python 3.12 + NumPy 预生成 `Source/Data/trig_table_deg_m180_p180.csv`，覆盖 **-180°…180°、每 1° 一项**的 sin/cos（361 项）；`Source/Code/TrigTable.cs` 是同样数据的运行时数组，按相邻整数度线性插值查询。运行时不在每 tick 调 `Math.Sin/Math.Cos`。
- **季节（纬度 + 太阳高度角）**：一年 60 天，1-based `Jugust 1` 对应 **day-of-year 15**，`Decembary 1` 对应 **45**。太阳赤纬：
  `δ(d) = 23.5° · cos(2π(d − 15) / 60)`（Jugust 1 = +23.5°，Decembary 1 = −23.5°）。
  正午太阳高度角：`alt(d) = clamp(90° − |latitude − δ(d)|, 0°, 90°)`；季节系数：`seasonal(d) = max(0, sin(alt(d)))`（cos/sin 均查上表）。
  每日系数在每 100 刻更新时由三角函数表即时算出；运行时在相邻两天间按本地当天的天数比例 `GenLocalDate.DayPercent(map)` 线性插值。
- **天气系数**（多个效果叠加时取最低）：
  - 晴 **1.0**；雨 **0.7**；雾 **0.5**；雪 **0.7**（含暴雪）；闪电风暴/雷暴 **0.9**
  - 迷雾 **0.1**；阴天 **0.5**；暴雨 **0.5**；毒雨 **0.5**；沙暴 **0.3**
  - 夜晚 **0**；日蚀 **0**
  - 复合天气取最低：雾雨 `FoggyRain = min(雾 0.5, 雨 0.7) = 0.5`；雷雨 `RainyThunderstorm = min(雨 0.7, 雷暴 0.9) = 0.7`。
- **频率**：`S` 与温度每 **100 刻**才计算/更新一次，不需要殖民地效率预计算表，也不使用 RK4/微分方程数值积分。每日插值仍然保留。
- 2026-12-27 隔离实例（开发者模式、无袭击）用**实际电站检查面板截图**：把当前殖民地的地块移动到 0°、±10°、+20°、+40°、+60°、+89.691° 并选中电站；检查面板显示 `天气效率 ×1.00 · 纬度季节效率 ×0.xx · 总加热效率 xx%` 以及 `纬度：xx.x°`。测试世界的默认覆盖率 `planetCoverage=0.3` 只生成 −17.977°…+89.691°，所以 −20°、−40°、−60°、−90° 用只在 SMSTLiveTest 中的 Harmony 纬度注入补齐。11 张实际截图在 `docs/screenshots/latitude_*.png`；说明（含 7 个真实地块纬度 + 4 个注入纬度）见 `docs/latitude_inspection_report_1.7.5041.txt`。

## 无用水需求与石焚器背包

- **没有用水需求**；没有任何 DBH 联动或管道组件。安装/启用 DBH 不会影响本塔。
- 新增研究「石焚器背包」：`baseCost = 1`（1 科技点，集团附赠），坐标 `researchViewX = 1.00`、`researchViewY = 5.60`；保留安装版的独立研究设定（无前置）。
- 可穿戴的 **石焚器背包**：简介为超级地球/管理式民主宣传腔；穿戴后有引爆按钮，在同一位置引爆 **100 枚反粒子弹头**；穿戴者死亡时也会自动引爆。制造配方在机械加工台：20 钢铁、1 零部件、20 化学燃料。
- 主塔不消耗水；旧用水组件、管道补丁、石块成本/材料分类补丁已删除。

## R-2124“宪法”民主步枪

- 新增武器 **R-2124“宪法”**（`SMST_R2124Constitution`），超级地球/管理式民主宣传腔简介六语同步。
- 沿用原版栓动步枪的制作资源：60 钢铁 + 3 工业零部件，WorkToMake 12000，Crafting 5，Gunsmithing，机械加工台；图标复用原版栓动步枪。
- 最终定义以安装版的修改为准：四档精度统一 **1.0**；预热 **0.15 s**，冷却 **0.05 s**；射程 **100**；弹丸伤害 **25**、弹速 **700**、穿甲 **10**。
- 该武器研究前置已按安装版移除。

## 本地化

| 语言 | 目录 |
| --- | --- |
| 简体中文 | `Languages/ChineseSimplified` |
| 繁体中文 | `Languages/ChineseTraditional`（简体原文逐字转繁体，不做港台用语本地化） |
| 英语 | 基础 `Defs` + `Languages/English`（DefInjected 与 Keyed 均为英文） |
| 法语 | `Languages/French` |
| 德语 | `Languages/German` |
| 俄语 | `Languages/Russian` |

六种语言都覆盖塔、背包、研究、R-2124“宪法”、按钮与曲线窗口文本。Keyed 均有 15 项（包括天气/纬度/总加热效率显示与石焚器按钮）；英语曾缺的两个背包按钮键已补齐。

## 安装

1. 启用 Harmony。
2. 解压 `SolarMoltenSaltTower-2.0-RimWorld-1.7.zip`，将 `SolarMoltenSaltTower` 文件夹放入 RimWorld 的 `Mods` 目录。建议先删除旧文件夹再解压，避免旧文件残留。
3. 启用「熔盐核聚变戴森发电堆」。

## 文件结构

```text
SolarMoltenSaltTower/
├─ About/                  About.xml、Preview.png、ModIcon.png
├─ Assemblies/             SMST.dll
├─ Defs/                   Tower、Stoneburner backpack、research、R-2124
├─ Languages/              ChineseSimplified、ChineseTraditional、English、French、German、Russian
├─ Textures/               底图、64 张热力学状态图、背包图标、引爆按钮图标
├─ Source/                 程序化画图脚本、C# 源码、NumPy 生成的三角函数表与功率表
├─ docs/                   验证说明、手动测试报告
└─ README.md、CHANGELOG.md、LICENSE
```
